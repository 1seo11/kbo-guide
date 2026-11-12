"""Cache game rosters with provider IDs, link legacy pitches conservatively,
and create provenance-aware staging data. Original CSVs are read-only.
"""
import argparse, collections as C, concurrent.futures, csv, datetime as dt, gzip, hashlib, json, re, time, uuid
import urllib.request
from pathlib import Path
from validate_raw_games import ROOT,OUT,dump
from reconstruct_pa import official_pitchers,clean,official_batting_events

DEST=OUT/'identity-stage'
CACHE=DEST/'roster-cache'
NS=uuid.UUID('ac705a11-43bd-4dd8-bcd7-6fbecb95560d')

def uid(code):return str(uuid.uuid5(NS,'naver:'+str(code)))

def resolve_official_pitcher(rs,official,verified):
    candidates=[x for x in rs if x['role']=='pitcher' and x['side']==official['side'] and x['name']==official['name']]
    method='same_game_side_role_unique_name'
    if not candidates:
        candidates=[x for x in rs if x['role']=='pitcher' and x['side']==official['side'] and x['source_player_id'] in verified
            and verified[x['source_player_id']]['official_name']==official['name'] and str(x['birth'])==verified[x['source_player_id']]['birth']]
        method='verified_kbo_id_birth_alias'
    return candidates,method

def resolve_source(lookup,gid,side,role,name):
    codes=lookup.get((gid,side,role,name),set()) if side is not None else set().union(*(lookup.get((gid,s,role,name),set()) for s in (0,1)))
    return next(iter(codes)) if len(codes)==1 else None

def validate(data,gid):
    r=(data.get('result') or {}).get('textRelayData') or {}
    if r.get('gameId')!=gid:raise ValueError('Wrong game returned')
    for side in ('away','home'):
        for role in ('batter','pitcher'):
            if not isinstance((r.get(side+'Lineup') or {}).get(role),list):raise ValueError('Missing lineup')
    return r

def fetch(g):
    gid=g['game_id'];p=CACHE/(gid+'.json.gz');meta=CACHE/(gid+'.meta.json')
    if p.exists() and meta.exists():return True
    source=OUT/'recollection/games'/gid/'state.json'
    if source.exists():
        s=json.loads(source.read_text(encoding='utf-8'));existing=OUT/'recollection'/s['output_run']/'inning-01.json'
        if existing.exists():
            env=json.loads(existing.read_text(encoding='utf-8'));data=env['data'];validate(data,gid)
            raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
            p.write_bytes(gzip.compress(raw));dump(meta,{'url':env['url'],'fetched_at':env['fetched_at'],'sha256':hashlib.sha256(raw).hexdigest(),'copied_from':str(existing.relative_to(OUT))})
            return True
    url=f'https://api-gw.sports.naver.com/schedule/games/{gid}/relay?inning=1'
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=25) as response:raw=response.read()
            data=json.loads(raw.decode('utf-8-sig'));validate(data,gid)
            p.write_bytes(gzip.compress(raw));dump(meta,{'url':url,'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(),'sha256':hashlib.sha256(raw).hexdigest()})
            time.sleep(.15);return True
        except Exception as exc:
            if attempt==2:return {'game_id':gid,'error':str(exc)}
            time.sleep(attempt+1)

def roster_rows(g,r):
    for side,label in enumerate(('away','home')):
        for role in ('batter','pitcher'):
            for d in r[label+'Lineup'][role]:
                if not d.get('pcode'):continue
                yield {'game_id':g['game_id'],'season':g['season'],'side':side,'team':g['game_id'][8+side*2:10+side*2],
                    'role':role,'source_player_id':str(d['pcode']),'player_id':uid(d['pcode']),
                    'name':d.get('name'),'birth':d.get('birth'),'source_stats':d}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--fetch',action='store_true');args=ap.parse_args()
    CACHE.mkdir(parents=True,exist_ok=True)
    games=[g for g in json.loads((OUT/'games.json').read_text(encoding='utf-8')) if g['competition']=='regular' and g['schedule_status']=='official_completed']
    if args.fetch:
        errors=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for i,result in enumerate(pool.map(fetch,games),1):
                if result is not True:errors.append(result)
                if i%100==0:print('rosters',i,'/',len(games),flush=True)
        dump(DEST/'fetch_errors.json',errors)
    alias_path=DEST/'verified_aliases.json'
    aliases=json.loads(alias_path.read_text(encoding='utf-8')) if alias_path.exists() else []
    verified={a['source_player_id']:a for a in aliases if a['status']=='verified_id_and_birth'}
    override_path=DEST/'verified_pitch_identity_overrides.json'
    overrides={(x['source_file'],x['source_line']):x for x in json.loads(override_path.read_text(encoding='utf-8'))} if override_path.exists() else {}
    if overrides:
        hashes=json.loads((DEST/'identity_override_source_hashes.json').read_text(encoding='utf-8'))
        for filename in {key[0] for key in overrides}:
            if hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()!=hashes[filename]:
                raise ValueError('Identity override input file changed; rerun resolution')
    players={};rosters=[];lookup=C.defaultdict(set);official_links=[];alias_candidates=[];missing=[]
    for g in games:
        cache=CACHE/(g['game_id']+'.json.gz')
        if not cache.exists():missing.append(g['game_id']);continue
        raw=gzip.decompress(cache.read_bytes());meta=json.loads(cache.with_name(g['game_id']+'.meta.json').read_text(encoding='utf-8'))
        if hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('Roster cache hash mismatch')
        r=validate(json.loads(raw.decode('utf-8-sig')),g['game_id']);rs=list(roster_rows(g,r));rosters.extend(rs)
        for row in rs:
            code=row['source_player_id'];p=players.setdefault(code,{'player_id':uid(code),'source_namespace':'naver','source_player_id':code,'names':set(),'births':set(),'seasons':set()})
            if row['name']:p['names'].add(row['name'])
            if row['birth']:p['births'].add(str(row['birth']))
            p['seasons'].add(row['season'])
            lookup[(g['game_id'],row['side'],row['role'],row['name'])].add(code)
        box=json.loads((OUT/'boxscore-cache'/(g['official_game_id']+'.json')).read_text(encoding='utf-8'))['data']
        for official in official_pitchers(box):
            candidates,method=resolve_official_pitcher(rs,official,verified)
            if len(candidates)==1:
                official_links.append(dict(game_id=g['game_id'],player_id=candidates[0]['player_id'],source_player_id=candidates[0]['source_player_id'],method=method,official=official))
            else:
                # Candidate only: no automatic ID linkage from coincident statistics.
                matches=[x for x in rs if x['role']=='pitcher' and x['side']==official['side'] and all(x['source_stats'].get(k)==official[v] for k,v in [('ballCount','pitches'),('hit','H'),('hr','HR'),('kk','SO')])]
                alias_candidates.append({'game_id':g['game_id'],'official_name':official['name'],'official_side':official['side'],
                    'candidates':[{'source_player_id':x['source_player_id'],'source_name':x['name'],'birth':x['birth']} for x in matches],
                    'status':'unconfirmed_cross_provider_identity'})
    packed=[]
    for p in players.values():
        packed.append({k:sorted(v) if isinstance(v,set) else v for k,v in p.items()})
    dump(DEST/'players.json',packed);dump(DEST/'official_pitcher_links.json',official_links);dump(DEST/'alias_candidates.json',alias_candidates)
    with (DEST/'rosters.jsonl').open('w',encoding='utf-8') as f:
        for row in rosters:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    gameids={g['game_id'] for g in games};totals=C.Counter();unresolved=[]
    with (DEST/'pitch_player_links.jsonl').open('w',encoding='utf-8') as out:
        for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
            with path.open(encoding='utf-8-sig',newline='') as f:
                for line,row in enumerate(csv.DictReader(f),2):
                    gid=row['gameId']
                    if gid not in gameids:continue
                    batting=0 if row['이닝'].endswith('초') else 1 if row['이닝'].endswith('말') else None
                    ids={}
                    for role,col,side in [('batter','타자',batting),('pitcher','투수',1-batting if batting is not None else None)]:
                        code=resolve_source(lookup,gid,side,role,row[col])
                        ids[role+'_player_id']=uid(code) if code else None
                    status='linked' if all(ids.values()) else 'unresolved'
                    override=overrides.get((path.name,line))
                    method='same_game_side_role_unique_name'
                    if status=='unresolved' and override and override['game_id']==gid:
                        if any(value and value!=override[key] for key,value in ids.items()):
                            raise ValueError('Conflicting pitch identity override')
                        ids={key:override[key] for key in ids}
                        status='linked';method=override['method']
                    totals[(path.name[:4],status)]+=1
                    result=dict(source_file=path.name,source_line=line,game_id=gid,status=status,method=method,**ids)
                    out.write(json.dumps(result,ensure_ascii=False)+'\n')
                    if status=='unresolved':unresolved.append(dict(result,batter=row['타자'],pitcher=row['투수']))
    dump(DEST/'unresolved_pitch_players.json',unresolved)
    summary={'games':len(games),'cached_rosters':len(games)-len(missing),'missing_rosters':missing,'players':len(players),
        'birth_conflicts':[p for p in packed if len(p['births'])>1],
        'pitch_links':{f'{year}_{status}':count for (year,status),count in totals.items()},'alias_candidate_records':len(alias_candidates)}
    dump(DEST/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
