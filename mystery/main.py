from fastapi import FastAPI, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from shared.config import validate_llm_config
validate_llm_config()
from shared.security import from_gateway, INTERNAL_SECRET
from shared.recorder import CALLS
from mystery.engine import new_game, act, view, GAMES, public_case
app=FastAPI(title='Midnight Mansion - LangGraph')
class Action(BaseModel): action:str; suspect:str|None=None; question:str|None=None; room:str|None=None; query:str|None=None; weapon:str|None=None
@app.get('/health')
def health():
    from shared.config import llm_settings
    cfg=llm_settings(); return {'status':'ok','game':'mystery','framework':'LangChain + LangGraph','provider':cfg['LLM_PROVIDER'],'model':cfg['LLM_MODEL']}
@app.get('/case')
def case(player=Depends(from_gateway)): return public_case()
@app.post('/games')
def create(player=Depends(from_gateway)): return new_game(player)
@app.get('/games/{game_id}')
def get_game(game_id,player=Depends(from_gateway)):
    s=GAMES.get(game_id)
    if not s or s['player_id']!=player: raise HTTPException(404,'Game not found.')
    return view(s)
@app.post('/games/{game_id}/action')
def action(game_id,body:Action,player=Depends(from_gateway),player_key:str=Header(default='',alias='x-player-model-key')):
    try: return act(game_id,player,body.action,player_key=player_key or None,**body.model_dump(exclude={'action'}))
    except KeyError: raise HTTPException(404,'Game not found.')
    except ValueError as e: raise HTTPException(400,str(e))


@app.get('/internal/metrics/calls')
def internal_metrics(x_internal_secret:str=Header(default='')):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    return CALLS
