"""Auditable Naver relay collector. Standard-library only; never appends to legacy CSVs.

completion means all expected inning responses and independent team pitch counts pass,
not that every scoring/runner event has been validated.
"""
import argparse, collections as C, csv, datetime as dt, hashlib, json, re, time
import urllib.request, urllib.parse
import urllib.error
from pathlib import Path
from validate_raw_games import ROOT, OUT
from reconstruct_pa import official_pitchers

VERSION='relay-v2.0'
BASE=OUT/'recollection'
API='https://api-gw.sports.naver.com/schedule/games'

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()

def atomic(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(path)

def request_json(url,path,attempts=3):
    errors=[]
    for attempt in range(attempts):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=25) as r:
                body=r.read();status=r.status
            # Retain every response even when malformed or result is empty.
            raw=path.with_name(path.stem+f'.attempt-{attempt+1}.body')
            raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(body)
            data=json.loads(body.decode('utf-8-sig'))
            atomic(path,{'url':url,'fetched_at':now(),'http_status':status,'body_sha256':hashlib.sha256(body).hexdigest(),'data':data})
            if data.get('success') is False or data.get('code') not in (200,'200',None):
                raise ValueError('API returned an unsuccessful response')
            if not isinstance(data.get('result'),dict):raise ValueError('Missing result object')
            return data
        except Exception as exc:
            if isinstance(exc,urllib.error.HTTPError):
                raw=path.with_name(path.stem+f'.attempt-{attempt+1}.error-body')
                raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(exc.read())
            errors.append({'attempt':attempt+1,'error':str(exc),'time':now()})
            atomic(path.with_suffix('.errors.json'),errors)
            if attempt+1<attempts:time.sleep(2**attempt)
    raise RuntimeError(f'{url}: exhausted {attempts} attempts: {errors[-1]["error"]}')

def player_names(obj,names):
    if isinstance(obj,dict):
        if obj.get('pcode') is not None and obj.get('name'):
            names[str(obj['pcode'])].add(str(obj['name']))
        for value in obj.values():player_names(value,names)
    elif isinstance(obj,list):
        for value in obj:player_names(value,names)

def valid_inning(data,gid,inning):
    relay=(data.get('result') or {}).get('textRelayData') or {}
    rows=relay.get('textRelays')
    return relay.get('gameId')==gid and isinstance(rows,list) and bool(rows) and all(str(r.get('inn'))==str(inning) for r in rows)

def parse_responses(gid,responses):
    names=C.defaultdict(set);events=[];pitches=[];problems=[];seen={};duplicates=[]
    for _,data in responses:player_names(data,names)
    for requested_inning,data in responses:
        relays=data['result']['textRelayData']['textRelays']
        for relay in sorted(relays,key=lambda r:int(r['no'])):
            inning=relay.get('inn');half=str(relay.get('homeOrAway'))
            if half not in ('0','1'):
                problems.append({'rule':'unknown_half','inning':inning,'relay_no':relay.get('no')})
            label=f'{inning}회'+({'0':'초','1':'말'}.get(half,''))
            options=relay.get('textOptions')
            if not isinstance(options,list):
                problems.append({'rule':'missing_options','relay_no':relay.get('no')});continue
            # Preserve upstream order; seqno is retained and checked, never guessed from prose.
            last_seq=None
            for position,opt in enumerate(options):
                state=opt.get('currentGameState') or {};seq=opt.get('seqno')
                occurrence=f'{gid}:{inning}:{half}:{relay.get("no")}:{seq}:{position}'
                if seq is None:problems.append({'rule':'missing_seqno','occurrence_id':occurrence})
                if isinstance(seq,int) and isinstance(last_seq,int) and seq<last_seq:
                    problems.append({'rule':'option_order_regression','occurrence_id':occurrence})
                last_seq=seq
                pcode=str(state['pitcher']) if state.get('pitcher') is not None else None
                bcode=str(state['batter']) if state.get('batter') is not None else None
                event={'occurrence_id':occurrence,'game_id':gid,'requested_inning':requested_inning,
                    'inning':inning,'half':half,'inning_label':label,'relay_no':relay.get('no'),
                    'seqno':seq,'option_index':position,'event_type':opt.get('type'),'text':opt.get('text'),
                    'pitcher_source_id':pcode,'batter_source_id':bcode,'state_snapshot':state,
                    'state_timing':'upstream_snapshot_not_assumed_pre_pitch',
                    'source_namespace':'naver','source_pitch_id':opt.get('ptsPitchId')}
                events.append(event)
                if str(opt.get('type'))!='1':continue
                raw_speed=opt.get('speed')
                try:speed=float(raw_speed) if raw_speed not in (None,'') else None
                except (ValueError,TypeError):speed=None
                if speed==0:speed=None
                outcomes=[]
                for following in options[position+1:]:
                    if str(following.get('type')) in ('1','8'):break
                    fs=following.get('currentGameState') or {}
                    if str(following.get('type'))=='13' and bcode and str(fs.get('batter'))==bcode:
                        outcomes.append({'seqno':following.get('seqno'),'text':following.get('text')})
                pitch=dict(event,pitch_number=opt.get('pitchNum'),pitch_result_code=opt.get('pitchResult'),
                    speed_raw=raw_speed,speed_kmh=speed,pitch_type=opt.get('stuff'),
                    pitcher_names=sorted(names.get(pcode,[])),batter_names=sorted(names.get(bcode,[])),
                    outcome_events=outcomes,pa_candidate_id=f'{gid}:{inning}:{half}:{relay.get("no")}')
                if not pcode or not bcode:problems.append({'rule':'missing_player_id','occurrence_id':occurrence})
                if not opt.get('pitchNum'):problems.append({'rule':'missing_pitch_number','occurrence_id':occurrence})
                source_id=opt.get('ptsPitchId')
                identity=f'{gid}:pitch:{source_id}' if source_id else f'{gid}:event:{inning}:{half}:{seq}' if seq is not None else occurrence
                pitch['pitch_key']=identity
                signature=(inning,half,pcode,bcode,opt.get('pitchNum'),opt.get('pitchResult'),opt.get('text'),raw_speed,opt.get('stuff'))
                if identity in seen:
                    previous,old_signature=seen[identity]
                    if signature==old_signature:
                        duplicates.append({'pitch_key':identity,'kept':previous['occurrence_id'],'repeated':occurrence})
                        continue
                    problems.append({'rule':'conflicting_pitch_identity','pitch_key':identity,'occurrence_id':occurrence})
                else:seen[identity]=(pitch,signature)
                pitches.append(pitch)
    return {'events':events,'pitches':pitches,'players':{k:sorted(v) for k,v in names.items()},'problems':problems,'duplicate_occurrences':duplicates}

def assess(parsed,expected,errors,ended,received,expected_innings):
    actual=[0,0]
    for p in parsed['pitches']:
        if p['half'] in ('0','1'):actual[1-int(p['half'])]+=1
    integrity=not parsed['problems']
    all_innings=set(received)==set(range(1,expected_innings+1))
    if ended and all_innings and not errors and integrity and actual==expected:state='complete'
    elif received:state='partial'
    else:state='failed'
    return {'state':state,'all_expected_innings_received':all_innings,'official_pitch_counts':expected,
        'collected_pitch_counts':actual,'pitch_count_match':actual==expected,'ended':ended,
        'errors':errors,'problems':parsed['problems'],'completion_scope':'ended game, inning responses, stable identity checks, and team pitch counts only'}

def save_jsonl(path,items):
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        for item in items:f.write(json.dumps(item,ensure_ascii=False)+'\n')
    tmp.replace(path)

def can_skip(previous):
    if previous.get('state')!='complete' or previous.get('collector_version')!=VERSION:return False
    try:
        run=(BASE/previous['output_run']).resolve()
        if not run.is_relative_to(BASE.resolve()):return False
        hashes=previous.get('artifact_sha256',{})
        if not all(n in hashes for n in ('pitches.jsonl','events.jsonl','players.json')):return False
        for name,digest in hashes.items():
            path=(run/name).resolve()
            if not path.is_relative_to(run) or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:return False
        return True
    except (KeyError,OSError,ValueError):return False

def collect(game,force=False):
    gid=game['game_id'];folder=BASE/'games'/gid;folder.mkdir(parents=True,exist_ok=True)
    state_path=folder/'state.json'
    if state_path.exists() and not force:
        previous=json.loads(state_path.read_text(encoding='utf-8'))
        if can_skip(previous):
            return previous
    run_id=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    run=folder/'runs'/run_id;run.mkdir(parents=True)
    status={'game_id':gid,'state':'running','collector_version':VERSION,'run_id':run_id,'started_at':now()}
    atomic(state_path,status)
    responses=[];errors=[];ended=False;innings=0;expected=[]
    try:
        boxpath=OUT/'boxscore-cache'/(game['official_game_id']+'.json')
        box=json.loads(boxpath.read_text(encoding='utf-8'))['data']
        innings=int(box['realMaxInning'])
        if not 1<=innings<=30:raise ValueError('Invalid official max inning')
        ps=official_pitchers(box);expected=[sum(p['pitches'] for p in ps if p['side']==side) for side in (0,1)]
        date=dt.datetime.strptime(game['official_game_id'][:8],'%Y%m%d').strftime('%Y-%m-%d')
        schedule=request_json(API+'?'+urllib.parse.urlencode({'categoryId':'kbo','fromDate':date,'toDate':date}),run/'schedule.json')
        matches=[g for g in schedule['result'].get('games',[]) if g.get('gameId')==gid]
        if len(matches)!=1:raise ValueError('Game not uniquely found in refreshed daily schedule')
        ended=matches[0].get('statusCode')=='RESULT'
        if not ended:raise ValueError(f'Game is not final: {matches[0].get("statusCode")}')
        for inning in range(1,innings+1):
            ok=False
            for param in ('inning','inningNo'):
                try:
                    data=request_json(f'{API}/{gid}/relay?{param}={inning}',run/f'{param}-{inning:02}.json')
                    if not valid_inning(data,gid,inning):raise ValueError('Wrong or empty inning response')
                    responses.append((inning,data));ok=True;break
                except Exception as exc:
                    atomic(run/f'{param}-{inning:02}.validation-error.json',{'error':str(exc),'time':now()})
            if not ok:errors.append({'inning':inning,'error':'Both inning queries failed validation'})
            time.sleep(.25)
    except Exception as exc:errors.append({'error':str(exc)})
    try:
        parsed=parse_responses(gid,responses)
    except Exception as exc:
        errors.append({'error':'Parser failure: '+str(exc)})
        parsed={'events':[],'pitches':[],'players':{},'problems':[{'rule':'parser_failure'}],'duplicate_occurrences':[]}
    result=assess(parsed,expected,errors,ended,[i for i,_ in responses],innings)
    result.update({k:v for k,v in status.items() if k!='state'})
    result.update(finished_at=now(),pitch_rows=len(parsed['pitches']),event_rows=len(parsed['events']),
                  duplicate_occurrences=len(parsed['duplicate_occurrences']),output_run=str(run.relative_to(BASE)),
                  official_reference=str((OUT/'boxscore-cache'/(game['official_game_id']+'.json')).relative_to(OUT)))
    save_jsonl(run/'pitches.jsonl',parsed['pitches']);save_jsonl(run/'events.jsonl',parsed['events'])
    atomic(run/'players.json',parsed['players']);atomic(run/'duplicate_occurrences.json',parsed['duplicate_occurrences'])
    result['artifact_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(run.iterdir()) if p.is_file()}
    atomic(run/'result.json',result);atomic(state_path,result)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-id',action='append',default=[])
    parser.add_argument('--audit-mismatches',action='store_true',help='Select 2024/2026 team pitch-count mismatches')
    parser.add_argument('--force',action='store_true',help='New versioned attempt even for complete games')
    args=parser.parse_args()
    games=json.loads((OUT/'games.json').read_text(encoding='utf-8'));wanted=set(args.game_id)
    if args.audit_mismatches:
        audit=json.loads((OUT/'pa-validation/game_comparisons.json').read_text(encoding='utf-8'))
        wanted.update(g['game_id'] for g in audit if g['season'] in ('2024','2026') and not g['team_pitch_counts_match'])
    if not wanted:parser.error('Specify --game-id or --audit-mismatches; no implicit full-season crawl')
    selected=[g for g in games if g['game_id'] in wanted and g['competition']=='regular' and g['schedule_status']=='official_completed']
    if len(selected)!=len(wanted):parser.error('Some requested games are absent or not completed regular-season games in the audit')
    results=[]
    for game in selected:
        result=collect(game,args.force);results.append(result)
        print(game['game_id'],result['state'],result['collected_pitch_counts'],result['official_pitch_counts'],flush=True)
    atomic(BASE/'latest_batch.json',results)

if __name__=='__main__':main()
