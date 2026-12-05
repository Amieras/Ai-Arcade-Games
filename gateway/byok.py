from cryptography.fernet import Fernet,InvalidToken
from shared.config import setting
from gateway.db import PlayerSettings

def _fernet():
    key=setting('ARCADE_ENCRYPTION_KEY','')
    if not key: raise RuntimeError('ARCADE_ENCRYPTION_KEY is required to save BYOK keys. Generate one with Fernet.generate_key().decode().')
    return Fernet(key.encode())
def save_key(db,user_id,key,provider='openai',model='gpt-4.1-mini'):
    if not key or len(key)>500: raise ValueError('Enter a valid API key.')
    row=db.get(PlayerSettings,user_id) or PlayerSettings(user_id=user_id)
    row.encrypted_key=_fernet().encrypt(key.encode()).decode(); row.provider=provider; row.model=model; db.add(row); db.commit()
def get_key(db,user_id):
    row=db.get(PlayerSettings,user_id)
    if not row or not row.encrypted_key: return None
    try: return _fernet().decrypt(row.encrypted_key.encode()).decode()
    except InvalidToken: return None
def remove_key(db,user_id):
    row=db.get(PlayerSettings,user_id)
    if row: row.encrypted_key=None; db.commit()


def get_model(db,user_id):
    row=db.get(PlayerSettings,user_id)
    return row.model if row else None

def get_provider(db,user_id):
    row=db.get(PlayerSettings,user_id)
    return row.provider if row else 'openai'
