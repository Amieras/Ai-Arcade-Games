"""CrewAI agents and isolated, sequential task pipelines for Fridge Wars."""
from datetime import datetime,timezone
from shared.config import setting
from shared.model import current_model,check_model_budget,record_external_usage
try:
    from crewai import Agent, Task, Crew, Process, LLM
    CREWAI_AVAILABLE=True
except Exception:
    CREWAI_AVAILABLE=False
    Agent=Task=Crew=Process=LLM=None

def build_crew(player_key=None,model=None):
    if not CREWAI_AVAILABLE: return None
    llm=LLM(model=f"openai/{model or current_model()}",api_key=player_key or setting('LLM_API_KEY',''),base_url=setting('LLM_BASE_URL','https://api.openai.com/v1'))
    return {
      'pantry':Agent(role='Pantry Inspector',goal='Check that the supplied items are plausible food ingredients.',backstory='A careful food-safety assistant.',llm=llm,verbose=False,allow_delegation=False),
      'chef':Agent(role='Creative Chef',goal='Create a practical recipe from the safe ingredients.',backstory='A resourceful home chef.',llm=llm,verbose=False,allow_delegation=False),
      'nutritionist':Agent(role='Nutritionist',goal='Review the recipe for balance and clarity.',backstory='A cautious nutrition professional.',llm=llm,verbose=False,allow_delegation=False),
      'critic':Agent(role='Food Critic',goal='Score the finished recipe fairly from 1 to 10.',backstory='A concise culinary critic.',llm=llm,verbose=False,allow_delegation=False)}

def _usage(crew):
    usage=getattr(crew,'usage_metrics',None)
    return int(getattr(usage,'prompt_tokens',0) or 0),int(getattr(usage,'completion_tokens',0) or 0)

def _run_tracked(game,step,model,crew,inputs):
    check_model_budget(); started=datetime.now(timezone.utc)
    try:
        result=crew.kickoff(inputs=inputs); input_tokens,output_tokens=_usage(crew)
        record_external_usage(game,step,started,model,input_tokens,output_tokens,'ok'); return result
    except Exception:
        input_tokens,output_tokens=_usage(crew)
        record_external_usage(game,step,started,model,input_tokens,output_tokens,'error'); raise

def _last_raw(result):
    outputs=getattr(result,'tasks_output',[])
    return getattr(outputs[-1],'raw',str(result)) if outputs else str(result)

def _parse(raw):
    import json
    return json.loads(raw) if isinstance(raw,str) else raw

def run_crewai_pantry(ingredients,player_key=None):
    if not CREWAI_AVAILABLE: raise RuntimeError('CrewAI is not installed in this service environment.')
    model=current_model(); agent=build_crew(player_key,model)['pantry']
    task=Task(description='Inspect only these normalized food ingredient names: {ingredients}. Return JSON with is_food (boolean), safe_items (list) and reason.',expected_output='JSON pantry inspection.',agent=agent)
    crew=Crew(agents=[agent],tasks=[task],process=Process.sequential,verbose=False)
    return _parse(_last_raw(_run_tracked('kitchen','crewai_pantry',model,crew,{'ingredients':ingredients})))

def run_crewai_recipe(ingredients,allergies,player_key=None):
    if not CREWAI_AVAILABLE: raise RuntimeError('CrewAI is not installed in this service environment.')
    model=current_model(); agents=build_crew(player_key,model)
    chef_task=Task(description='Create a recipe using only {ingredients}; avoid these allergies: {allergies}. Return JSON with title, ingredients, steps, critic_score and reason.',expected_output='JSON recipe.',agent=agents['chef'])
    nutrition_task=Task(description='Review only the chef task result for balance and clarity. Return JSON with approved (boolean) and notes (string).',expected_output='JSON nutrition review.',agent=agents['nutritionist'],context=[chef_task])
    crew=Crew(agents=[agents['chef'],agents['nutritionist']],tasks=[chef_task,nutrition_task],process=Process.sequential,verbose=False)
    result=_run_tracked('kitchen','crewai_chef_nutritionist',model,crew,{'ingredients':ingredients,'allergies':allergies})
    outputs=getattr(result,'tasks_output',[])
    recipe=_parse(getattr(outputs[0],'raw',str(result))) if outputs else _parse(str(result))
    nutrition=_parse(getattr(outputs[1],'raw','{}')) if len(outputs)>1 else {}
    if not isinstance(recipe,dict) or not isinstance(nutrition,dict) or not isinstance(nutrition.get('approved'),bool) or not isinstance(nutrition.get('notes'),str): raise ValueError('CrewAI chef/nutritionist returned invalid structured output.')
    recipe['nutrition_review']={'approved':nutrition['approved'],'notes':nutrition['notes'][:300]}
    return recipe

def run_crewai_critic(recipe,player_key=None):
    if not CREWAI_AVAILABLE: raise RuntimeError('CrewAI is not installed in this service environment.')
    model=current_model(); critic=build_crew(player_key,model)['critic']
    task=Task(description='Score only this finished recipe from 1 to 10 and give one short reason. Recipe: {recipe}. Return JSON with score and reason.',expected_output='JSON with score and reason.',agent=critic)
    crew=Crew(agents=[critic],tasks=[task],process=Process.sequential,verbose=False)
    return _parse(_last_raw(_run_tracked('kitchen','crewai_critic',model,crew,{'recipe':recipe})))
