"""Fetch only innings with unresolved/no-pitch/changed-pitcher segments."""
import concurrent.futures,gzip,hashlib,json,time,urllib.request
from validate_raw_games import OUT,dump
from collect_relay_v2 import valid_inning,parse_responses
import datetime as dt
DEST=OUT/'identity-stage/review-event-cache'

def fetch(task):
    gid,inning=task;p=DEST/f'{gid}-{inning:02}.json.gz'
    if p.exists():return True
    # Reuse full responses already collected, including first-inning roster snapshots.
    src=OUT/'recollection/games'/gid/'state.json'
    if src.exists():
        state=json.loads(src.read_text(encoding='utf-8'));q=OUT/'recollection'/state['output_run']/f'inning-{inning:02}.json'
        if q.exists():
            env=json.loads(q.read_text(encoding='utf-8'))
            if valid_inning(env['data'],gid,inning):p.write_bytes(gzip.compress(json.dumps(env,ensure_ascii=False).encode()));return True
    if inning==1:
        q=OUT/'identity-stage/roster-cache'/f'{gid}.json.gz'
        if q.exists():
            data=json.loads(gzip.decompress(q.read_bytes()))
            if valid_inning(data,gid,inning):
                meta=json.loads(q.with_name(gid+'.meta.json').read_text(encoding='utf-8'));p.write_bytes(gzip.compress(json.dumps(dict(meta,data=data),ensure_ascii=False).encode()));return True
    url=f'https://api-gw.sports.naver.com/schedule/games/{gid}/relay?inning={inning}'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as r:raw=r.read()
            data=json.loads(raw.decode('utf-8-sig'))
            if not valid_inning(data,gid,inning):raise ValueError('Wrong or empty inning')
            env={'url':url,'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(),'body_sha256':hashlib.sha256(raw).hexdigest(),'data':data}
            p.write_bytes(gzip.compress(json.dumps(env,ensure_ascii=False).encode()));time.sleep(.15);return True
        except Exception as exc:
            if attempt==2:return {'game_id':gid,'inning':inning,'error':str(exc)}
            time.sleep(attempt+1)

def main():
    DEST.mkdir(parents=True,exist_ok=True)
    missing=json.loads((OUT/'pa-validation/official_events_without_source_segments.json').read_text(encoding='utf-8'))
    review=json.loads((OUT/'pa-validation/review_segments.json').read_text(encoding='utf-8'))
    rows=missing+[r for r in review if 'pitcher_changed_mid_count' in r['flags'] or r['outcome']=='UNRESOLVED']
    import re
    tasks=sorted({(r['game_id'],int(re.match(r'\d+',r['inning'])[0])) for r in rows if re.match(r'\d+',r['inning'])})
    errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for i,result in enumerate(pool.map(fetch,tasks),1):
            if result is not True:errors.append(result)
            if i%50==0:print('review innings',i,'/',len(tasks),flush=True)
    extracted=[]
    for gid,inning in tasks:
        p=DEST/f'{gid}-{inning:02}.json.gz'
        if not p.exists():continue
        env=json.loads(gzip.decompress(p.read_bytes()));parsed=parse_responses(gid,[(inning,env['data'])])
        for e in parsed['events']:
            if str(e['event_type'])=='13':
                e['provenance']=p.name;e['source_url']=env.get('url');e['pitcher_responsibility']='recorded_event_pitcher_not_official_charge'
                extracted.append(e)
    with (DEST.parent/'supplemental_result_events.jsonl').open('w',encoding='utf-8') as f:
        for e in extracted:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    dump(DEST.parent/'review_event_collection.json',{'requested_innings':len(tasks),'errors':errors,'result_events':len(extracted)})

if __name__=='__main__':main()
