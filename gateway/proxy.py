import httpx
from shared.logs import new_request_id,log_event,current_request_id
from fastapi import HTTPException
from shared.config import setting
SERVICES={'mystery':setting('MYSTERY_URL','http://127.0.0.1:8301'),'kitchen':setting('KITCHEN_URL','http://127.0.0.1:8302'),'quiz':setting('QUIZ_URL','http://127.0.0.1:8303')}
SECRET=setting('INTERNAL_SECRET',required=True)
if len(SECRET.encode()) < 32 or SECRET.startswith('replace-with') or SECRET.startswith('local-dev'): raise RuntimeError('INTERNAL_SECRET must be a generated secret of at least 32 bytes. Run scripts/setup.sh.')
ALLOWED={'mystery':('case','games','games/{id}','games/{id}/action'),'kitchen':('games','games/{id}','games/{id}/cook','orders','orders/{id}'),'quiz':('games','games/{id}','games/{id}/round','games/{id}/answer')}
def allowed(game,path):
    parts=path.strip('/').split('/')
    for pattern in ALLOWED.get(game,()):
        p=pattern.split('/')
        if len(p)==len(parts) and all(a==b or a=='{id}' for a,b in zip(p,parts)): return True
    return False
async def forward(game,path,method,player,body=None,player_key=None,player_model=None):
    if game not in SERVICES or not allowed(game,path): raise HTTPException(404,'Game route not found.')
    request_id=current_request_id() or new_request_id()
    segments=path.strip('/').split('/')
    game_ref=segments[1] if len(segments)>1 and segments[0] in ('games','orders') else ''
    headers={'x-internal-secret':SECRET,'x-player-id':str(player.id),'x-player-game-id':player.game_id,'x-request-id':request_id,'x-game-id':game_ref}
    if player_key: headers['x-player-model-key']=player_key
    if player_model: headers['x-player-model']=player_model
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response=await client.request(method,SERVICES[game]+'/'+path.lstrip('/'),json=body,headers=headers)
        log_event('INFO' if response.status_code<400 else 'WARN','game_forward',request_id,player_id=player.game_id,game=game,step=path,outcome=response.status_code)
        if response.status_code>=500:
            raise HTTPException(502,'The game service could not complete this request. Please try again.')
        if response.status_code>=400:
            try: detail=response.json().get('detail','The game could not complete this action.')
            except Exception: detail='The game could not complete this action.'
            headers={}
            if response.headers.get('Retry-After'): headers['Retry-After']=response.headers['Retry-After']
            raise HTTPException(response.status_code,detail,headers=headers or None)
        return response.json()
    except httpx.TimeoutException: raise HTTPException(504,'The game is taking too long. Please try again.')
    except httpx.ConnectError: raise HTTPException(503,'This game service is not running.')
