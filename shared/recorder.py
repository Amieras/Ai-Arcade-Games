from __future__ import annotations
from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4

CALLS = []
_LOCK = Lock()

def record(game, step, started_at, ended_at, input_tokens=0, output_tokens=0, model='fake', outcome='ok', retries=0, run=0, player_id=None, game_id=None):
    row = {'game': game, 'run': run, 'step': step, 'started_at': started_at, 'ended_at': ended_at,
           'latency_s': max(0.0, (ended_at-started_at).total_seconds()), 'input_tokens': int(input_tokens),
           'output_tokens': int(output_tokens), 'model': model, 'outcome': outcome, 'retries': retries,
           'player_id': player_id, 'game_id': game_id, 'call_id': uuid4().hex}
    with _LOCK:
        CALLS.append(row)
    return row

def now():
    return datetime.now(timezone.utc)
