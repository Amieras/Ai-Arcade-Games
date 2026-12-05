"""Opt-in, developer-only local traces; ordinary JSON logs never contain prompts or replies."""
import json,os,threading
from datetime import datetime,timezone,timedelta
from pathlib import Path
from shared.config import setting
_LOCK=threading.Lock()

def record_trace(*,game,step,request_id,player_id,game_id,model,prompt,response,outcome):
    if setting('TRACE_ENABLED','false').lower()!='true': return False
    try:
        directory=Path(setting('TRACE_DIR','logs/traces'))/game
        directory.mkdir(parents=True,exist_ok=True,mode=0o700)
        try: os.chmod(directory,0o700)
        except OSError: pass
        now=datetime.now(timezone.utc); retention=max(1,int(setting('TRACE_RETENTION_DAYS','7')))
        cutoff=now-timedelta(days=retention)
        with _LOCK:
            for old in directory.glob('trace-*.jsonl'):
                try:
                    if datetime.fromtimestamp(old.stat().st_mtime,timezone.utc)<cutoff: old.unlink()
                except OSError: pass
            path=directory/f'trace-{now.date().isoformat()}.jsonl'
            row={'time':now.isoformat(),'game':game,'game_id':game_id,'step':step,'request_id':request_id,'player_id':player_id,'model':model,'outcome':outcome,'prompt':prompt,'response':response}
            with path.open('a',encoding='utf-8') as f:
                f.write(json.dumps(row,ensure_ascii=False)+'\n')
            try: os.chmod(path,0o600)
            except OSError: pass
        return True
    except Exception:
        return False
