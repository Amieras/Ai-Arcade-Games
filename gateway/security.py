import uuid,hashlib,secrets
from datetime import timedelta,datetime,timezone
import jwt
from fastapi import HTTPException,Request
from gateway.db import RefreshSession,User,now
from gateway.config import ACCESS_MINUTES,REFRESH_DAYS
from shared.config import setting
SECRET=setting('JWT_SECRET',required=True)
if len(SECRET.encode()) < 32 or SECRET.startswith('replace-with') or SECRET.startswith('local-dev'): raise RuntimeError('JWT_SECRET must be a generated secret of at least 32 bytes. Run scripts/setup.sh.')
ALGORITHM='HS256'
def digest(v): return hashlib.sha256(v.encode()).hexdigest()
def make_access_token(user):
    t=now(); claims={'sub':str(user.id),'iat':t,'exp':t+timedelta(minutes=ACCESS_MINUTES),'jti':uuid.uuid4().hex,'role':user.role,'ver':user.token_version}
    return jwt.encode(claims,SECRET,algorithm=ALGORITHM)
def read_token(token):
    try: return jwt.decode(token,SECRET,algorithms=[ALGORITHM],options={'require':['exp','sub','jti']})
    except jwt.InvalidTokenError: raise HTTPException(401,'Please sign in again.')
def make_refresh_token(db,user,family=None):
    token=secrets.token_urlsafe(48); db.add(RefreshSession(token_hash=digest(token),user_id=user.id,family=family or uuid.uuid4().hex,expires_at=now()+timedelta(days=REFRESH_DAYS))); db.commit(); return token

def rotate_refresh_token(db,token):
    row=db.get(RefreshSession,digest(token))
    if not row: raise HTTPException(401,'Refresh session is invalid.')
    if row.used_at:
        db.query(RefreshSession).filter(RefreshSession.family==row.family).delete(); revoke_player(db,row.user_id); raise HTTPException(401,'Refresh token reuse detected. Sign in again.')
    if (row.expires_at.replace(tzinfo=timezone.utc) if row.expires_at.tzinfo is None else row.expires_at)<now(): raise HTTPException(401,'Refresh session expired.')
    row.used_at=now(); user=db.get(User,row.user_id); new=make_refresh_token(db,user,row.family); db.commit(); return user,new

def revoke_player(db,user_id):
    user=db.get(User,user_id)
    if user: user.token_version+=1; db.query(RefreshSession).filter(RefreshSession.user_id==user_id).delete(); db.commit()

def current_player(request,db):
    token=request.cookies.get('arcade_access')
    if not token: raise HTTPException(401,'Sign in required.')
    claims=read_token(token); user=db.get(User,int(claims['sub']))
    if not user or user.token_version!=claims.get('ver'): raise HTTPException(401,'Please sign in again.')
    return user
