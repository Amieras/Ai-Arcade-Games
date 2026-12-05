import json, logging, re, sys, uuid, os
from contextvars import ContextVar
from datetime import datetime, timezone
SERVICE_NAME = os.getenv('SERVICE_NAME','arcade')
_REQUEST_ID = ContextVar('arcade_log_request_id', default='req_local')
def set_request_id(value): return _REQUEST_ID.set(value)
def current_request_id(): return _REQUEST_ID.get()
SENSITIVE_KEY_PARTS=('password','api_key','secret','cookie','authorization','prompt','answer_key','solution','email')
SENSITIVE_TOKEN_KEYS={'token','access_token','refresh_token','session_token','reset_token'}
MAX_FIELD_LENGTH = 300
_SECRET_PATTERNS = [re.compile(r'(?i)(sk-[A-Za-z0-9_-]{12,})'), re.compile(r'(?i)(bearer\s+)[A-Za-z0-9._-]+')]

def new_request_id(): return 'req_' + uuid.uuid4().hex[:12]
def clean_fields(fields):
    clean = {}
    for key, value in fields.items():
        name=key.lower()
        if name in SENSITIVE_TOKEN_KEYS or any(word in name for word in SENSITIVE_KEY_PARTS): continue
        if value is None or isinstance(value,(int,float,bool)):
            clean[key]=value
            continue
        text = str(value)[:MAX_FIELD_LENGTH]
        for pattern in _SECRET_PATTERNS: text = pattern.sub('[REDACTED]', text)
        clean[key] = text
    return clean

def log_event(level, event, request_id, **fields):
    payload = {'time': datetime.now(timezone.utc).isoformat(), 'service': SERVICE_NAME, 'level': level.upper(),
               'event': event, 'request_id': request_id, **clean_fields(fields)}
    print(json.dumps(payload, ensure_ascii=False), file=sys.stdout, flush=True)
