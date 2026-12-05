from fastapi import FastAPI,Depends,HTTPException,Header
from pydantic import BaseModel,Field
from shared.config import validate_llm_config,llm_settings
validate_llm_config()
from shared.security import from_gateway,INTERNAL_SECRET,player_model_key
from shared.recorder import CALLS
from kitchen.engine import create_job,create_draft,start_job,get_job
app=FastAPI(title='Fridge Wars - CrewAI')

class OrderBody(BaseModel):
    ingredients:list[str]=Field(min_length=1,max_length=120)
    allergies:list[str]=Field(default_factory=list,max_length=30)

@app.get('/health')
def health():
    cfg=llm_settings()
    return {'status':'ok','game':'kitchen','framework':'CrewAI','provider':cfg['LLM_PROVIDER'],'model':cfg['LLM_MODEL']}

@app.post('/games')
def new_game(player=Depends(from_gateway)):
    try: return create_draft(str(player))
    except RuntimeError as e: raise HTTPException(409,str(e))

@app.post('/games/{job_id}/cook')
def cook(job_id:str,body:OrderBody,player=Depends(from_gateway),player_key=Depends(player_model_key)):
    try: return start_job(job_id,str(player),body.ingredients,body.allergies,player_key)
    except KeyError: raise HTTPException(404,'Cooking job not found.')
    except (ValueError,RuntimeError) as e: raise HTTPException(409,str(e))

@app.get('/games/{job_id}')
def game(job_id:str,player=Depends(from_gateway)):
    try: return get_job(job_id,str(player))
    except KeyError: raise HTTPException(404,'Cooking job not found.')

@app.post('/orders')
def order(body:OrderBody,player=Depends(from_gateway),player_key=Depends(player_model_key)):
    try: return create_job(str(player),body.ingredients,body.allergies,player_key)
    except (ValueError,RuntimeError) as e: raise HTTPException(400,str(e))

@app.get('/orders/{job_id}')
def job(job_id:str,player=Depends(from_gateway)):
    try: return get_job(job_id,str(player))
    except KeyError: raise HTTPException(404,'Job not found.')

@app.get('/internal/metrics/calls')
def internal_metrics(x_internal_secret:str=Header(default='')):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    return CALLS
