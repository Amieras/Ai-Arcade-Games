"""Measure the three running game services without merging their Python environments."""
import argparse,csv,json,os,statistics,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx
from shared.config import setting
ROOT=Path(__file__).parent; REPORTS=ROOT/'reports'; RUNS_PER_GAME=20
SPENDING_LIMIT_USD=float(setting('SPENDING_LIMIT_USD','5.0'))
PRICE_INPUT_PER_M=float(setting('PRICE_INPUT_PER_M','0')); PRICE_OUTPUT_PER_M=float(setting('PRICE_OUTPUT_PER_M','0'))
SERVICES={'mystery':setting('MYSTERY_URL','http://127.0.0.1:8301'),'kitchen':setting('KITCHEN_URL','http://127.0.0.1:8302'),'quiz':setting('QUIZ_URL','http://127.0.0.1:8303')}
SECRET=os.environ.get('INTERNAL_SECRET','').strip()
PLAYER_ID='999999999'; PLAYER_GAME_ID='AR-REPORT'

def percentile(values,share):
    if not values:return 0.0
    vals=sorted(values); index=max(0,min(len(vals)-1,int(round((len(vals)-1)*share))))
    return float(vals[index])
def cost(call): return (int(call.get('input_tokens',0))*PRICE_INPUT_PER_M+int(call.get('output_tokens',0))*PRICE_OUTPUT_PER_M)/1_000_000

def client_for(game):
    if len(SECRET.encode())<32 or SECRET.startswith('replace-with') or SECRET.startswith('local-dev'): raise RuntimeError('Run scripts/setup.sh first to generate INTERNAL_SECRET in .env.')
    return httpx.Client(base_url=SERVICES[game],timeout=90,headers={'x-internal-secret':SECRET,'x-player-id':PLAYER_ID,'x-player-game-id':PLAYER_GAME_ID,'x-request-id':'req_report_'+uuid.uuid4().hex[:10]})
def call(client,method,path,body=None):
    client.headers['x-request-id']='req_report_'+uuid.uuid4().hex[:10]
    segments=path.strip('/').split('/')
    client.headers['x-game-id']=segments[1] if len(segments)>1 and segments[0] in ('games','orders') else ''
    response=client.request(method,path,json=body)
    if response.status_code>=400: raise RuntimeError(f'{path} failed ({response.status_code}): {response.text[:200]}')
    return response.json()
def service_calls(client): return call(client,'GET','/internal/metrics/calls')

def play_one(game,run):
    action_times=[]; started=time.perf_counter()
    with client_for(game) as client:
        before=len(service_calls(client))
        def timed(method,path,body=None):
            t=time.perf_counter(); result=call(client,method,path,body); action_times.append(time.perf_counter()-t); return result
        if game=='mystery':
            created=timed('POST','/games',{}); gid=created['game_id']
            for suspect,question in [('s1','Where were you?'),('s2','What did you hear?'),('s3','Who had the key?')]:
                timed('POST',f'/games/{gid}/action',{'action':'interrogate','suspect':suspect,'question':question})
            timed('POST',f'/games/{gid}/action',{'action':'search_room','room':'r1'})
            timed('POST',f'/games/{gid}/action',{'action':'consult_files','query':'medical observations'})
            timed('POST',f'/games/{gid}/action',{'action':'accuse','suspect':'s2','weapon':'w1'})
            timed('POST',f'/games/{gid}/action',{'action':'confirm_accusation'})
        elif game=='kitchen':
            job_start=time.perf_counter(); draft=call(client,'POST','/games',{}); created=call(client,'POST',f"/games/{draft['job_id']}/cook",{'ingredients':['rice','tomato','spinach','garlic','olive oil'],'allergies':[]}); job_id=created['job_id']
            deadline=time.time()+90
            while time.time()<deadline:
                result=call(client,'GET',f'/games/{job_id}')
                if result['status'] in ('completed','refused','failed'): break
                time.sleep(.2)
            else: raise TimeoutError('Kitchen job exceeded 90 seconds.')
            action_times.append(time.perf_counter()-job_start)
        else:
            created=timed('POST','/games',{'topic':'Space exploration'}); gid=created['id']
            for _ in range(5):
                question=timed('POST',f'/games/{gid}/round',{})
                if question.get('current'): timed('POST',f'/games/{gid}/answer',{'choice':0})
        duration=time.perf_counter()-started
        after=service_calls(client)
        rows=[item for item in after[before:] if str(item.get('player_id'))==PLAYER_ID]
    clean=[]
    for item in rows:
        row={k:v for k,v in item.items() if k not in ('call_id','player_id')}
        row['game']=game;row['run']=run;row['cost_usd']=cost(row);clean.append(row)
    return clean,duration,action_times

def summarise(rows,game_times,action_times):
    lat=[float(r['latency_s']) for r in rows]; costs={}
    for r in rows: costs[r['run']]=costs.get(r['run'],0)+r['cost_usd']
    steps={step:sum(r['cost_usd'] for r in rows if r['step']==step) for step in {r['step'] for r in rows}}
    return {'runs':RUNS_PER_GAME,'calls_avg':len(rows)/RUNS_PER_GAME,'calls_max':max((sum(x['run']==n for x in rows) for n in range(1,RUNS_PER_GAME+1)),default=0),
      'latency_call_avg':statistics.mean(lat) if lat else 0,'latency_call_p50':percentile(lat,.5),'latency_call_p95':percentile(lat,.95),
      'latency_game_avg':statistics.mean(game_times) if game_times else 0,'latency_game_p95':percentile(game_times,.95),
      'latency_action_p50':percentile(action_times,.5),'latency_action_p95':percentile(action_times,.95),
      'tokens_in_avg':statistics.mean([int(r['input_tokens']) for r in rows]) if rows else 0,
      'tokens_out_avg':statistics.mean([int(r['output_tokens']) for r in rows]) if rows else 0,
      'cost_game_avg':statistics.mean(list(costs.values())) if costs else 0,'cost_game_max':max(costs.values(),default=0),
      'error_rate':sum(r['outcome']!='ok' for r in rows)/len(rows) if rows else 0,
      'retry_rate':sum(int(r.get('retries',0))>0 for r in rows)/len(rows) if rows else 0,
      'most_expensive_step':max(steps.items(),key=lambda x:x[1])[0] if steps else 'none'}

def write_report(all_rows,summaries,model,provider):
    REPORTS.mkdir(exist_ok=True); day=datetime.now(timezone.utc).date().isoformat()
    csv_path=REPORTS/f'cost_report_{day}.csv'; fields=['game','run','step','started_at','ended_at','latency_s','input_tokens','output_tokens','cost_usd','outcome','retries','model']
    with csv_path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for r in all_rows: writer.writerow({k:r.get(k,'') for k in fields})
    summary={'price_input_per_m':PRICE_INPUT_PER_M,'price_output_per_m':PRICE_OUTPUT_PER_M,'model':model,'provider':provider,'date':day,'games':summaries}
    (REPORTS/'summary.json').write_text(json.dumps(summary,indent=2))
    lines=[f'# AI Arcade cost and latency report — {day}',f'Provider: `{provider}` · Model: `{model}`. Runs: 20 per game after one discarded warm-up.',f'Input price: ${PRICE_INPUT_PER_M}/M tokens · Output price: ${PRICE_OUTPUT_PER_M}/M tokens.']
    for game,s in summaries.items():
        lines += [f'## {game.title()}',f"- Model calls/game: avg {s['calls_avg']:.2f}, max {s['calls_max']}",f"- Call latency: avg {s['latency_call_avg']:.3f}s, p50 {s['latency_call_p50']:.3f}s, p95 {s['latency_call_p95']:.3f}s",f"- Player-action latency: p50 {s['latency_action_p50']:.3f}s, p95 {s['latency_action_p95']:.3f}s",f"- Whole game: avg {s['latency_game_avg']:.3f}s, p95 {s['latency_game_p95']:.3f}s",f"- Tokens/game: input avg {s['tokens_in_avg']:.1f}, output avg {s['tokens_out_avg']:.1f}",f"- Cost/game: avg ${s['cost_game_avg']:.6f}, maximum ${s['cost_game_max']:.6f}",f"- Error rate: {s['error_rate']:.1%}; retry rate: {s['retry_rate']:.1%}",f"- Most expensive step: {s['most_expensive_step']}"]
    lines += ['## Arcade estimate']
    for game,s in summaries.items(): lines += [f"- {game}: ${s['cost_game_avg']*100:.4f} per 100 games; ${s['cost_game_avg']*1000:.4f} per 1,000 games."]
    lines += ['','The most expensive step is identified per game from summed recorded call costs. To validate a cost reduction, change one prompt or model setting, rerun the same 20-game script, and compare the new CSV and summary with this baseline.','']
    (REPORTS/f'cost_report_{day}.md').write_text('\n'.join(lines));print(f'Wrote {csv_path}, reports/summary.json and reports/cost_report_{day}.md')

def main():
    p=argparse.ArgumentParser();p.add_argument('--runs',type=int,default=20);p.add_argument('--yes',action='store_true');args=p.parse_args()
    if args.runs!=20: print('The submission report must contain exactly 20 counted runs per game.');return 2
    if os.getenv('CREWAI_EXECUTION','false').lower()=='true' or os.getenv('ADK_EXECUTION','false').lower()=='true':
        print('Disable CREWAI_EXECUTION and ADK_EXECUTION for this recorder-based baseline; native framework calls aggregate usage differently from the per-call baseline.');return 2
    configs={}
    for game in SERVICES:
        with client_for(game) as health_client: configs[game]=call(health_client,'GET','/health')
    pairs={(c.get('provider'),c.get('model')) for c in configs.values()}
    if len(pairs)!=1: print('The three services are not using the same provider/model configuration.'); return 2
    provider,model=next(iter(pairs)); print(f'Provider: {provider} · Model: {model}')
    expected={'mystery':3,'kitchen':4,'quiz':20};print('Expected baseline model calls per game before warm-up and 20 counted runs: '+', '.join(f'{g}: {n*(args.runs+1)}' for g,n in expected.items()))
    if not args.yes and input('Continue? (y/n) ').strip().lower()!='y': return 0
    all_rows=[]; summaries={}
    for game in ('mystery','kitchen','quiz'):
        print(f'Warm-up: {game}');play_one(game,0)
        rows=[];times=[];actions=[]
        for run in range(1,args.runs+1):
            batch,duration,action_times=play_one(game,run);rows.extend(batch);times.append(duration);actions.extend(action_times)
            running=sum(x['cost_usd'] for x in all_rows+rows)
            if running>SPENDING_LIMIT_USD: print('Spending limit reached; stopping before the next game.');return 3
        all_rows.extend(rows);summaries[game]=summarise(rows,times,actions)
    write_report(all_rows,summaries,model,provider);return 0
if __name__=='__main__':sys.exit(main())
