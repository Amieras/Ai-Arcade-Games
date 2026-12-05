import uuid, threading, time, os, json, contextvars
from concurrent.futures import ThreadPoolExecutor
from shared.model import generate_text, set_game_ref
from shared.config import is_fake
from kitchen.rules import clean_items, clean_allergies, allergy_conflicts, PASS_MARK, MAX_REDOS
from kitchen.crew import CREWAI_AVAILABLE, run_crewai_pantry, run_crewai_recipe, run_crewai_critic
from shared.harness import never_in
JOBS={}; POOL=ThreadPoolExecutor(max_workers=4); LOCK=threading.Lock(); ACTIVE={}

def _inspect_pantry(items, player_key=None):
    result=generate_text('kitchen','inspect_pantry',f'Inspect only these food ingredient names: {items}. Return JSON with is_food (boolean), safe_items (list) and reason.',player_key=player_key,json_mode=True)
    if is_fake() and not player_key: return {'is_food':True,'safe_items':list(items),'reason':'Practice pantry inspection.'}
    if isinstance(result,str):
        try: result=json.loads(result)
        except Exception: raise ValueError('Pantry inspector returned invalid structured output.')
    if not isinstance(result,dict) or not isinstance(result.get('is_food'),bool) or not isinstance(result.get('safe_items'),list): raise ValueError('Pantry inspector returned an invalid result shape.')
    if not set(str(x).lower() for x in result['safe_items']).issubset(set(items)): raise ValueError('Pantry inspector returned unknown ingredients.')
    return result

def _nutrition_review(recipe, player_key=None):
    result=generate_text('kitchen','nutritionist',f'Review only this recipe for balance and clarity: {recipe}. Return JSON with approved (boolean) and notes (string).',player_key=player_key,json_mode=True)
    if is_fake() and not player_key: return {'approved':True,'notes':'Practice review passed.'}
    if isinstance(result,str):
        try: result=json.loads(result)
        except Exception: raise ValueError('Nutritionist returned invalid structured output.')
    if not isinstance(result,dict) or not isinstance(result.get('approved'),bool) or not isinstance(result.get('notes'),str): raise ValueError('Nutritionist returned an invalid result shape.')
    return {'approved':result['approved'],'notes':result['notes'][:300]}

def _recipe(items, allergies, player_key=None):
    if os.getenv('CREWAI_EXECUTION','false').lower()=='true' and CREWAI_AVAILABLE and (player_key or os.getenv('LLM_API_KEY')):
        raw=run_crewai_recipe(items,allergies,player_key)
        if not isinstance(raw,dict): raise ValueError('CrewAI chef returned an invalid recipe shape.')
        recipe=raw
    else:
        prompt=('Create JSON with title, ingredients (only from this list), steps (3-5 short steps), critic_score (1-10), reason. '
            f'Allowed ingredients: {items}. Allergies to avoid: {allergies}. Do not add any ingredient not listed.')
        result=generate_text('kitchen','chef',prompt,player_key=player_key,json_mode=True)
        if isinstance(result,dict): recipe=result
        else:
            import json
            try: recipe=json.loads(result)
            except Exception: recipe={'title':'Simple pantry bowl','ingredients':items,'steps':['Prepare ingredients.','Cook thoroughly.','Serve.'],'critic_score':7,'reason':'Practice fallback.'}
    if not isinstance(recipe.get('title'),str) or not isinstance(recipe.get('ingredients'),list) or not isinstance(recipe.get('steps'),list): raise ValueError('Chef returned an invalid recipe shape.')
    recipe['ingredients']=[str(x).lower() for x in recipe.get('ingredients',[]) if isinstance(x,str)]
    review=recipe.get('nutrition_review') or _nutrition_review(recipe,player_key)
    recipe['nutrition_review']=review
    recipe['steps']=[str(x)[:240] for x in recipe.get('steps',[])[:6]]
    try: recipe['critic_score']=max(1,min(10,int(recipe.get('critic_score',7))))
    except Exception: recipe['critic_score']=5
    if is_fake() and not player_key: recipe['ingredients']=list(items); recipe['steps']=['Prepare the ingredients.','Cook them thoroughly using the available ingredients.','Season and serve.']
    if not recipe['ingredients'] or not recipe['steps']: raise ValueError('The chef returned an invalid recipe.')
    return recipe

def build_critic_prompt(recipe):
    return f'Critique only this recipe and return score 1-10 plus reason: {recipe}'

def _critic(recipe, player_key=None):
    if os.getenv('CREWAI_EXECUTION','false').lower()=='true' and CREWAI_AVAILABLE and (player_key or os.getenv('LLM_API_KEY')):
        parsed=run_crewai_critic(recipe,player_key)
        if not isinstance(parsed,dict): raise ValueError('CrewAI critic returned an invalid result shape.')
        return max(1,min(10,int(parsed.get('score',5)))),str(parsed.get('reason',''))[:300]
    # Critic is intentionally given only the recipe; never raw player text.
    result=generate_text('kitchen','critic',build_critic_prompt(recipe),player_key=player_key,json_mode=True)
    if isinstance(result,str):
        try: result=json.loads(result)
        except Exception: raise ValueError('Food critic returned invalid structured output.')
    if not isinstance(result,dict): raise ValueError('Food critic returned an invalid result shape.')
    score=result.get('critic_score',result.get('score')); reason=result.get('reason')
    if not isinstance(score,(int,float)) or not isinstance(reason,str): raise ValueError('Food critic returned an invalid score or reason.')
    try: score=max(1,min(10,int(score)))
    except Exception: score=5
    return score,str(reason)[:300]

def run_job(job_id, player_id, ingredients, allergies, player_key=None):
    try:
        clean=clean_items(ingredients); safe_allergies=clean_allergies(allergies)
        JOBS[job_id].update(status='running',progress='Inspecting pantry')
        native_crewai=os.getenv('CREWAI_EXECUTION','false').lower()=='true' and CREWAI_AVAILABLE and (player_key or os.getenv('LLM_API_KEY'))
        pantry=run_crewai_pantry(clean,player_key) if native_crewai else _inspect_pantry(clean,player_key)
        if not isinstance(pantry,dict) or not isinstance(pantry.get('is_food'),bool) or not isinstance(pantry.get('safe_items'),list) or not set(str(x).lower() for x in pantry['safe_items']).issubset(set(clean)):
            raise ValueError('Pantry inspector returned an invalid result shape.')
        if not pantry['is_food']:
            JOBS[job_id].update(status='refused',progress='Pantry inspection refused',result={'served':False,'message':'The pantry inspector could not verify these as food ingredients.'})
            return
        clean=list(dict.fromkeys(str(x).strip().lower() for x in pantry['safe_items']))
        if not clean:
            JOBS[job_id].update(status='refused',progress='No safe ingredients remain',result={'served':False,'message':'No verified food ingredients remain.'})
            return
        for redo in range(MAX_REDOS+1):
            JOBS[job_id].update(progress=f'Cooking attempt {redo+1}')
            recipe=_recipe(clean,safe_allergies,player_key)
            if not isinstance(recipe.get('nutrition_review'),dict) or not isinstance(recipe['nutrition_review'].get('approved'),bool):
                raise ValueError('Nutritionist returned an invalid review shape.')
            if recipe['nutrition_review']['approved'] is False:
                JOBS[job_id].update(status='refused',progress='Nutrition review refused',result={'served':False,'message':'The nutritionist did not approve this recipe.'})
                return
            if not set(recipe['ingredients']).issubset(set(clean)):
                JOBS[job_id].update(status='refused',progress='Recipe used ingredients outside your pantry',result={'served':False,'message':'Recipe refused: the model introduced ingredients that were not supplied.'})
                return
            conflicts=allergy_conflicts(recipe,safe_allergies)
            if conflicts:
                JOBS[job_id].update(status='refused',progress='Allergy safety check failed',result={'served':False,'conflicts':conflicts,'message':'Recipe refused because an allergen was detected.'})
                return
            JOBS[job_id].update(progress='Food critic reviewing')
            score,reason=_critic(recipe,player_key)
            recipe['critic_score']=score; recipe['reason']=reason
            if score>=PASS_MARK:
                JOBS[job_id].update(status='completed',progress='Served',result={'served':True,'recipe':recipe,'score':score,'redos':redo})
                return
        JOBS[job_id].update(status='refused',progress='Did not meet the pass mark',result={'served':False,'message':'The dish did not meet the critic pass mark.'})
    except Exception as e:
        from shared.logs import log_event
        log_event('ERROR','kitchen_job_failed',player_id=player_id,game='kitchen',game_id=job_id,step='job',outcome='error',error_type=type(e).__name__)
        JOBS[job_id].update(status='failed',progress='Cooking failed',error='The kitchen team could not finish this recipe. Please retry.',result=None)
    finally:
        with LOCK: ACTIVE.pop(player_id,None)

def create_draft(player_id):
    with LOCK:
        if player_id in ACTIVE: raise RuntimeError('You already have a cooking job running.')
        job_id=uuid.uuid4().hex; ACTIVE[player_id]=job_id
        JOBS[job_id]={'id':job_id,'player_id':player_id,'status':'waiting','progress':'Waiting for ingredients','result':None,'error':None}
    return {'job_id':job_id,'status':'waiting','progress':'Waiting for ingredients'}

def start_job(job_id,player_id,ingredients,allergies,player_key=None):
    with LOCK:
        job=JOBS.get(job_id)
        if not job or job['player_id']!=player_id: raise KeyError('Job not found.')
        if job['status']!='waiting': raise ValueError('This cooking job has already started.')
        job.update(status='queued',progress='Queued')
        set_game_ref(job_id)
        ctx=contextvars.copy_context(); POOL.submit(ctx.run,run_job,job_id,player_id,ingredients,allergies,player_key)
    return {'job_id':job_id,'status':'queued','progress':'Queued'}

def create_job(player_id,ingredients,allergies,player_key=None):
    draft=create_draft(player_id)
    return start_job(draft['job_id'],player_id,ingredients,allergies,player_key)

def get_job(job_id,player_id):
    job=JOBS.get(job_id)
    if not job or job['player_id']!=player_id: raise KeyError('Job not found.')
    return {k:v for k,v in job.items() if k not in ('player_id','error')} | ({'error':job['error']} if job.get('error') else {})
