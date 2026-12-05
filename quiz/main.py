from fastapi import FastAPI,Depends,HTTPException,Header,Body
from pydantic import BaseModel
from shared.config import validate_llm_config
validate_llm_config()
from shared.security import from_gateway, INTERNAL_SECRET
from shared.recorder import CALLS
from quiz.engine import new_game,next_round,answer,view,GAMES
app=FastAPI(title='Quiz Showdown - Google ADK')
class NewGame(BaseModel): topic:str='General knowledge'
class Answer(BaseModel): choice:int
@app.get('/health')
def health():
    from shared.config import llm_settings
    cfg=llm_settings(); return {'status':'ok','game':'quiz','framework':'Google ADK','provider':cfg['LLM_PROVIDER'],'model':cfg['LLM_MODEL']}
@app.post('/games')
def create(body:NewGame=Body(default=NewGame()),player=Depends(from_gateway),player_key:str=Header(default='',alias='x-player-model-key')):
    try: return new_game(player,body.topic,player_key or None)
    except ValueError as e: raise HTTPException(400,str(e))
@app.post('/games/{gid}/round')
def round_(gid,player=Depends(from_gateway)):
    try: return next_round(gid,player)
    except KeyError: raise HTTPException(404,'Game not found.')
    except ValueError as e: raise HTTPException(400,str(e))
@app.post('/games/{gid}/answer')
def submit(gid,body:Answer,player=Depends(from_gateway)):
    try: return answer(gid,player,body.choice)
    except KeyError: raise HTTPException(404,'Game not found.')
    except ValueError as e: raise HTTPException(400,str(e))
@app.get('/games/{gid}')
def get(gid,player=Depends(from_gateway)):
    try: return view(GAMES[gid]) if GAMES[gid]['player_id']==player else (_ for _ in ()).throw(KeyError())
    except KeyError: raise HTTPException(404,'Game not found.')


@app.get('/internal/metrics/calls')
def internal_metrics(x_internal_secret:str=Header(default='')):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    return CALLS
