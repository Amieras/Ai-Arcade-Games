import hashlib,secrets,re
from datetime import timezone
from datetime import timedelta
from argon2 import PasswordHasher,exceptions
from email_validator import validate_email,EmailNotValidError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from gateway.db import User,ResetToken,RefreshSession,now
from gateway import config
from shared.config import setting
hasher=PasswordHasher(); DUMMY_HASH=hasher.hash(secrets.token_urlsafe(24))
class AccountError(Exception):
    def __init__(self,message,status=400): self.message=message; self.status=status

def digest(value): return hashlib.sha256(value.encode()).hexdigest()
def clean_email(email):
    try: return validate_email(email.strip(),check_deliverability=False).normalized.lower()
    except (EmailNotValidError,AttributeError): raise AccountError('Type a valid email address.')
def check_username(username):
    username=username.strip()
    if not re.fullmatch(config.USERNAME_PATTERN,username): raise AccountError('Username must be 3–20 letters, numbers or underscores.')
    if username.lower() in config.RESERVED_NAMES: raise AccountError('That username is reserved.')
    return username

def check_password(password,email,username):
    if not config.MIN_PASSWORD<=len(password)<=config.MAX_PASSWORD: raise AccountError('Password must be 10–256 characters.')
    if password.lower() in config.COMMON_PASSWORDS: raise AccountError('Choose a less common password.')
    if password.lower() in {email.lower(),username.lower()}: raise AccountError('Password cannot equal your email or username.')

def register(db,email,username,password,again):
    email=clean_email(email); username=check_username(username); check_password(password,email,username)
    if password!=again: raise AccountError('Passwords do not match.')
    user=User(email=email,username=username,password_hash=hasher.hash(password),game_id='AR-'+secrets.token_hex(4).upper())
    db.add(user)
    try: db.commit(); db.refresh(user)
    except IntegrityError: db.rollback(); raise AccountError('That email or username is taken.',409)
    return user

def login(db,email,password):
    try: email=clean_email(email)
    except AccountError: email=(email or '').strip().lower()
    user=db.scalar(select(User).where(func_lower(User.email)==email))
    try: valid=hasher.verify(user.password_hash if user else DUMMY_HASH,password)
    except Exception: valid=False
    if not user or not valid: raise AccountError('Email or password is wrong.',401)
    return user

def func_lower(col):
    from sqlalchemy import func
    return func.lower(col)

def request_reset(db,email):
    try: normalized=clean_email(email)
    except AccountError: return None
    user=db.scalar(select(User).where(func_lower(User.email)==normalized))
    if not user: return None
    token=secrets.token_urlsafe(32); db.add(ResetToken(token_hash=digest(token),user_id=user.id,expires_at=now()+timedelta(minutes=config.RESET_MINUTES))); db.commit()
    return user,token

def reset_password(db,token,new_password):
    row=db.get(ResetToken,digest(token));
    if not row or row.used_at or (row.expires_at.replace(tzinfo=timezone.utc) if row.expires_at.tzinfo is None else row.expires_at)<now(): raise AccountError('This reset link is invalid or expired.')
    user=db.get(User,row.user_id); check_password(new_password,user.email,user.username)
    user.password_hash=hasher.hash(new_password); user.token_version+=1; row.used_at=now(); db.query(RefreshSession).filter(RefreshSession.user_id==user.id).delete(); db.commit(); return user
