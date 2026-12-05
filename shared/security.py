import hmac, os
from fastapi import Header, HTTPException
from shared.config import setting
INTERNAL_SECRET=setting('INTERNAL_SECRET',required=True)
if len(INTERNAL_SECRET.encode()) < 32 or INTERNAL_SECRET.startswith('replace-with') or INTERNAL_SECRET.startswith('local-dev'): raise RuntimeError('INTERNAL_SECRET must be a generated secret of at least 32 bytes. Run scripts/setup.sh.')
from shared.model import set_request_context,set_player_key
from shared.logs import new_request_id

def from_gateway(x_internal_secret: str = Header(default=''), x_player_id: str = Header(default=''), x_player_game_id: str = Header(default=''), x_request_id: str = Header(default=''), x_player_model: str = Header(default=''), x_game_id: str = Header(default=''), x_player_model_key: str = Header(default='')):
    expected=INTERNAL_SECRET
    if not hmac.compare_digest(x_internal_secret, expected) or not x_player_id:
        raise HTTPException(403, 'Only the gateway may call this.')
    set_request_context(x_player_id, x_player_game_id or 'unknown', x_request_id or new_request_id(), x_player_model or None, x_game_id or None)
    set_player_key(x_player_model_key or None)
    return x_player_id

def player_model_key(x_player_model_key: str = Header(default='')):
    set_player_key(x_player_model_key or None)
    return x_player_model_key or None
