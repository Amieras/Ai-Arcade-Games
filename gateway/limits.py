import time, threading
from datetime import date,datetime,timezone,timedelta
from fastapi import HTTPException
from gateway.config import LIMITS
from shared.config import setting
_LOCK=threading.Lock(); LOCAL={}
try:
 import redis
 client=redis.Redis.from_url(setting('REDIS_URL','redis://127.0.0.1:6379/0'),decode_responses=True); client.ping(); REDIS=True
except Exception:
 client=None; REDIS=False

def take(rule,who):
    maximum,window=LIMITS[rule]; key=f'arcade:{rule}:{who}'
    if REDIS:
        pipe=client.pipeline(); pipe.incr(key); pipe.ttl(key); count,ttl=pipe.execute()
        if ttl<0: client.expire(key,window); ttl=window
    else:
        now=time.time()
        with _LOCK:
            count,expiry=LOCAL.get(key,(0,now+window))
            if now>=expiry: count,expiry=0,now+window
            count+=1; LOCAL[key]=(count,expiry); ttl=max(1,int(expiry-now))
    if count>maximum: raise HTTPException(429,'Too many requests. Please wait.',headers={'Retry-After':str(max(1,int(ttl)))})

def take_daily_model_action(player_id,tokens=0):
    key=f'arcade:tokens:{player_id}:{datetime.now(timezone.utc).date().isoformat()}'; budget=int(setting('DAILY_MODEL_TOKEN_BUDGET','50000'))
    if REDIS:
        count=client.incrby(key,tokens)
        if count==tokens:
            tomorrow=datetime.now(timezone.utc).date()+timedelta(days=1)
            seconds=max(1,int((datetime.combine(tomorrow,datetime.min.time(),tzinfo=timezone.utc)-datetime.now(timezone.utc)).total_seconds()))
            client.expire(key,seconds)
    else:
        with _LOCK:
            current,expiry=LOCAL.get(key,(0,0))
            if expiry and time.time()>=expiry: current=0
            count=current+tokens
            tomorrow=datetime.now(timezone.utc).date()+timedelta(days=1)
            expiry=(datetime.combine(tomorrow,datetime.min.time(),tzinfo=timezone.utc)-datetime.now(timezone.utc)).total_seconds()
            LOCAL[key]=(count,time.time()+max(1,expiry))
    if count>budget: raise HTTPException(429,'Daily model token budget reached.',headers={'Retry-After':'3600'})


def check_daily_model_budget(player_id):
    key=f'arcade:tokens:{player_id}:{datetime.now(timezone.utc).date().isoformat()}'; budget=int(setting('DAILY_MODEL_TOKEN_BUDGET','50000'))
    if REDIS: count=int(client.get(key) or 0)
    else:
        count,expiry=LOCAL.get(key,(0,0))
        if expiry and time.time()>=expiry: count=0
    if count>=budget: raise HTTPException(429,'Daily model token budget reached.',headers={'Retry-After':'3600'})
