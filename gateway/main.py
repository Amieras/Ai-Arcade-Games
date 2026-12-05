from contextlib import asynccontextmanager
from datetime import timedelta
from fastapi import FastAPI, Body, Depends, HTTPException, Request, Response, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel,EmailStr,Field
from typing import Literal
from sqlalchemy.orm import Session
from sqlalchemy import select
from gateway.db import Base,engine,SessionLocal,User,now
from gateway.accounts import register,login,request_reset,reset_password,AccountError
from gateway.security import make_access_token,make_refresh_token,current_player,rotate_refresh_token,revoke_player
from gateway.limits import take,take_daily_model_action,check_daily_model_budget
from gateway.proxy import forward,SERVICES
from gateway.results import board,record_result,GAMES
from gateway.byok import save_key,get_key,get_model,get_provider,remove_key,_fernet
_fernet()
from shared.logs import log_event,new_request_id,set_request_id
from shared.config import setting
from shared.config import validate_llm_config
validate_llm_config()
import httpx

Base.metadata.create_all(bind=engine)
@asynccontextmanager
async def lifespan(app): yield
app=FastAPI(title='AI Arcade Gateway',lifespan=lifespan)
def db_dep():
    db=SessionLocal()
    try: yield db
    finally: db.close()
def ip(request): return request.client.host if request.client else 'unknown'
def set_cookies(response,user,db):
    secure=setting('COOKIE_SECURE','false').lower()=='true'
    response.set_cookie('arcade_access',make_access_token(user),httponly=True,secure=secure,samesite='lax',max_age=900,path='/')
    response.set_cookie('arcade_refresh',make_refresh_token(db,user),httponly=True,secure=secure,samesite='strict',max_age=604800,path='/')
def clear_cookies(response):
    response.delete_cookie('arcade_access',path='/'); response.delete_cookie('arcade_refresh',path='/')
def player_dep(request:Request,db:Session=Depends(db_dep)): return current_player(request,db)
def key_for(db,user): return get_key(db,user.id)
def model_for(db,user): return get_model(db,user.id)
class RegisterBody(BaseModel): email:EmailStr; username:str; password:str; password_again:str
class LoginBody(BaseModel): email:str; password:str
class ForgotBody(BaseModel): email:str
class ResetBody(BaseModel): token:str; password:str
class KeyBody(BaseModel): api_key:str=Field(min_length=10,max_length=500); provider:Literal['openai']='openai'; model:str=Field(default='gpt-4.1-mini',min_length=1,max_length=100)
class PasswordBody(BaseModel): current_password:str; new_password:str
class UsernameBody(BaseModel): current_password:str; username:str
class DeleteAccountBody(BaseModel): password:str

@app.middleware('http')
async def privacy_headers(request,call_next):
    rid=request.headers.get('x-request-id') or new_request_id()
    set_request_id(rid)
    response=await call_next(request); response.headers['x-request-id']=rid
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'; response.headers['Referrer-Policy']='no-referrer'
    return response
@app.get('/health')
async def health():
    statuses={}
    async with httpx.AsyncClient(timeout=2) as client:
        for game,url in SERVICES.items():
            try:
                response=await client.get(url+'/health'); statuses[game]='ok' if response.status_code==200 else 'unhealthy'
            except Exception: statuses[game]='unavailable'
    return {'status':'ok' if all(v=='ok' for v in statuses.values()) else 'degraded','games':statuses}

@app.post('/auth/register')
def register_route(body:RegisterBody,request:Request,response:Response,db:Session=Depends(db_dep)):
    take('register',ip(request))
    try: user=register(db,body.email,body.username,body.password,body.password_again)
    except AccountError as e: raise HTTPException(e.status,e.message)
    set_cookies(response,user,db); return {'id':user.id,'username':user.username,'game_id':user.game_id}
@app.post('/auth/login')
def login_route(body:LoginBody,request:Request,response:Response,db:Session=Depends(db_dep)):
    try: user=login(db,body.email,body.password)
    except AccountError as e:
        take('login',ip(request)+'|'+body.email.strip().lower())
        raise HTTPException(e.status,e.message)
    set_cookies(response,user,db); log_event('INFO','login_success',new_request_id(),player_id=user.game_id); return {'username':user.username,'game_id':user.game_id}
@app.post('/auth/logout')
def logout(user=Depends(player_dep),db:Session=Depends(db_dep)):
    revoke_player(db,user.id); response=JSONResponse({'ok':True}); clear_cookies(response); return response
@app.post('/auth/refresh')
def refresh(request:Request,response:Response,db:Session=Depends(db_dep)):
    token=request.cookies.get('arcade_refresh')
    if not token: raise HTTPException(401,'Sign in again.')
    user,new=rotate_refresh_token(db,token); response.set_cookie('arcade_access',make_access_token(user),httponly=True,secure=setting('COOKIE_SECURE','false').lower()=='true',samesite='lax',max_age=900,path='/'); response.set_cookie('arcade_refresh',new,httponly=True,secure=setting('COOKIE_SECURE','false').lower()=='true',samesite='strict',max_age=604800,path='/'); return {'ok':True}
@app.get('/me')
def me(user=Depends(player_dep)): return {'username':user.username,'game_id':user.game_id}
@app.post('/auth/forgot')
def forgot(body:ForgotBody,request:Request,db:Session=Depends(db_dep)):
    take('forgot',ip(request)+'|'+body.email.strip().lower()); result=request_reset(db,body.email)
    if result:
        user,token=result
        # The reset token is delivered only through the configured local mail transport.
        from gateway.mailer import send_reset_email
        send_reset_email(user.email,user.username,token)
    return {'message':'If that email has an account, a link is on its way.'}
@app.post('/auth/reset')
def reset(body:ResetBody,db:Session=Depends(db_dep)):
    try: reset_password(db,body.token,body.password)
    except AccountError as e: raise HTTPException(e.status,e.message)
    return {'ok':True,'message':'Password reset. Please sign in again.'}
@app.put('/auth/change-password')
def change_password(body:PasswordBody,user=Depends(player_dep),db:Session=Depends(db_dep)):
    from gateway.accounts import hasher,check_password
    try: valid=hasher.verify(user.password_hash,body.current_password)
    except Exception: valid=False
    if not valid: raise HTTPException(400,'Current password is wrong.')
    try: check_password(body.new_password,user.email,user.username)
    except AccountError as e: raise HTTPException(e.status,e.message)
    user.password_hash=hasher.hash(body.new_password); revoke_player(db,user.id); return {'ok':True}
@app.put('/auth/username')
def change_username(body:UsernameBody,user=Depends(player_dep),db:Session=Depends(db_dep)):
    from gateway.accounts import hasher,check_username
    try: valid=hasher.verify(user.password_hash,body.current_password)
    except Exception: valid=False
    if not valid: raise HTTPException(400,'Current password is wrong.')
    try: user.username=check_username(body.username)
    except AccountError as e: raise HTTPException(e.status,e.message)
    try: db.commit()
    except Exception: db.rollback(); raise HTTPException(409,'That username is taken.')
    return {'username':user.username}
@app.delete('/auth/account')
def delete_account(body:DeleteAccountBody,user=Depends(player_dep),db:Session=Depends(db_dep)):
    from gateway.accounts import hasher
    try: valid=hasher.verify(user.password_hash,body.password)
    except Exception: valid=False
    if not valid: raise HTTPException(400,'Password is wrong.')
    db.delete(user); db.commit(); response=JSONResponse({'ok':True}); clear_cookies(response); return response
@app.post('/settings/byok')
def set_byok(body:KeyBody,user=Depends(player_dep),db:Session=Depends(db_dep)):
    take('action',str(user.id))
    try: save_key(db,user.id,body.api_key,body.provider,body.model)
    except Exception as e: raise HTTPException(400,str(e))
    return {'configured':True,'provider':body.provider,'model':body.model}
@app.post('/settings/byok/test')
def test_byok(body:KeyBody,user=Depends(player_dep)):
    take('action',str(user.id))
    try:
        from shared.model import generate_text,set_request_context
        set_request_context(str(user.id),user.game_id,new_request_id(),body.model)
        result=generate_text('mystery','byok_test','Reply with exactly OK.',player_key=body.api_key)
        return {'ok':True,'message':'The key reached the model successfully.'}
    except HTTPException: raise
    except Exception as e: raise HTTPException(400,'The key test failed. Check the key, provider endpoint and model settings.')
@app.get('/settings/byok')
def get_byok_status(user=Depends(player_dep),db:Session=Depends(db_dep)):
    return {'configured':bool(get_key(db,user.id)),'provider':get_provider(db,user.id),'model':get_model(db,user.id) or 'gpt-4.1-mini'}
@app.delete('/settings/byok')
def delete_byok(user=Depends(player_dep),db:Session=Depends(db_dep)):
    remove_key(db,user.id); return {'configured':False}

def record_if_finished(game,data,user,db):
    if not isinstance(data,dict): return
    if game=='mystery' and data.get('finished'):
        record_result(db,user.id,game,data.get('game_id'), 'won' if data.get('won') else 'lost',1 if data.get('won') else 0,int(data.get('questions_used',0)))
    elif game=='kitchen' and data.get('status') in ('completed','refused'):
        result=data.get('result') or {}; record_result(db,user.id,game,data.get('id'),'served' if result.get('served') else 'refused',int(result.get('score',0)),int(result.get('redos',0)))
    elif game=='quiz' and data.get('status')=='finished':
        record_result(db,user.id,game,data.get('id'),'finished',int((data.get('score') or {}).get('player',0)),int(data.get('round',0)))

async def game_call(game,path,method,body,user,db):
    if method.upper() in ('POST','PUT','PATCH'): take('action',str(user.id))
    data=await forward(game,path,method,user,body,key_for(db,user),model_for(db,user)); record_if_finished(game,data,user,db); return data
@app.get('/games/mystery/case')
async def mystery_case(user=Depends(player_dep),db=Depends(db_dep)): return await game_call('mystery','case','GET',None,user,db)
@app.post('/games/mystery/games')
async def mystery_new(user=Depends(player_dep),db=Depends(db_dep)): take('new_game',str(user.id)); return await forward('mystery','games','POST',user,{},key_for(db,user),model_for(db,user))
@app.get('/games/mystery/games/{gid}')
async def mystery_get(gid,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('mystery',f'games/{gid}','GET',None,user,db)
@app.post('/games/mystery/games/{gid}/action')
async def mystery_action(gid,body:dict,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('mystery',f'games/{gid}/action','POST',body,user,db)

@app.post('/games/kitchen/games')
async def kitchen_new(user=Depends(player_dep),db:Session=Depends(db_dep)):
    take('new_game',str(user.id)); return await forward('kitchen','games','POST',user,{},key_for(db,user),model_for(db,user))

@app.post('/games/kitchen/games/{game_id}/cook')
async def kitchen_cook(game_id:str,body:dict=Body(...),user=Depends(player_dep),db:Session=Depends(db_dep)):
    return await game_call('kitchen',f'games/{game_id}/cook','POST',body,user,db)

@app.get('/games/kitchen/games/{game_id}')
async def kitchen_game(game_id:str,user=Depends(player_dep),db:Session=Depends(db_dep)):
    return await game_call('kitchen',f'games/{game_id}','GET',None,user,db)

@app.post('/games/kitchen/orders')
async def kitchen_order(body:dict,user=Depends(player_dep),db=Depends(db_dep)): take('new_game',str(user.id)); return await forward('kitchen','orders','POST',user,body,key_for(db,user),model_for(db,user))
@app.get('/games/kitchen/orders/{job_id}')
async def kitchen_job(job_id,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('kitchen',f'orders/{job_id}','GET',None,user,db)
@app.post('/games/quiz/games')
async def quiz_new(body:dict,user=Depends(player_dep),db=Depends(db_dep)): take('new_game',str(user.id)); return await forward('quiz','games','POST',user,body,key_for(db,user),model_for(db,user))
@app.get('/games/quiz/games/{gid}')
async def quiz_get(gid,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('quiz',f'games/{gid}','GET',None,user,db)
@app.post('/games/quiz/games/{gid}/round')
async def quiz_round(gid,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('quiz',f'games/{gid}/round','POST',{},user,db)
@app.post('/games/quiz/games/{gid}/answer')
async def quiz_answer(gid,body:dict,user=Depends(player_dep),db=Depends(db_dep)): return await game_call('quiz',f'games/{gid}/answer','POST',body,user,db)
@app.get('/leaderboard/{game}')
def leaderboard(game,user=Depends(player_dep),db=Depends(db_dep)):
    if game not in GAMES: raise HTTPException(404,'Leaderboard not found.')
    take('leaderboard',str(user.id)); return board(db,game,user.id)
@app.post('/internal/results')
def internal_result(body:dict,x_internal_secret:str=Header(default=''),db:Session=Depends(db_dep)):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    record_result(db,int(body['user_id']),body['game'],body['game_ref'],body['outcome'],int(body.get('points',0)),int(body.get('effort',0))); return {'ok':True}


class UsageCheck(BaseModel): player_id:int
class UsageRecord(BaseModel): player_id:int; tokens:int
@app.post('/internal/usage/check')
def usage_check(body:UsageCheck,x_internal_secret:str=Header(default='')):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    check_daily_model_budget(body.player_id); return {'ok':True}
@app.post('/internal/usage')
def usage_record(body:UsageRecord,x_internal_secret:str=Header(default='')):
    import hmac
    if not hmac.compare_digest(x_internal_secret,INTERNAL_SECRET): raise HTTPException(403,'Forbidden')
    take_daily_model_action(body.player_id,body.tokens); return {'ok':True}
