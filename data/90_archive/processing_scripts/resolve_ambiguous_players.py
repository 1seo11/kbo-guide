"""Resolve homonyms only with matching source pitch fields and a unique ID pair."""
import collections as C,concurrent.futures,csv,gzip,json,re,hashlib
from validate_raw_games import ROOT,OUT,dump
from collect_review_events import fetch,DEST
from collect_relay_v2 import parse_responses
from build_identity_stage import uid

def match_ids(row,pitches):
    candidates=[]
    for p in pitches:
        if p['inning_label']!=row['이닝']:continue
        if p['pitch_number'] is None or str(p['pitch_number'])+'구'!=row['구수']:continue
        if row['타자'] not in p['batter_names'] or row['투수'] not in p['pitcher_names']:continue
        if str(p['speed_raw'])!=row['구속'] or (p['pitch_type'] or '-')!=row['구종']:continue
        candidates.append(p)
    pairs={(p['batter_source_id'],p['pitcher_source_id']) for p in candidates if p['batter_source_id'] and p['pitcher_source_id']}
    return (next(iter(pairs)),[p['occurrence_id'] for p in candidates]) if len(pairs)==1 else (None,[])

def main():
    stage=OUT/'identity-stage';issues=json.loads((stage/'unresolved_pitch_players.json').read_text(encoding='utf-8'))
    wanted={(x['source_file'],x['source_line']) for x in issues};rows=[]
    for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
        with path.open(encoding='utf-8-sig',newline='') as f:
            for line,row in enumerate(csv.DictReader(f),2):
                if (path.name,line) in wanted:rows.append((path.name,line,row))
    tasks=sorted({(r['gameId'],int(re.match(r'\d+',r['이닝'])[0])) for _,_,r in rows})
    errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for i,result in enumerate(pool.map(fetch,tasks),1):
            if result is not True:errors.append(result)
            if i%30==0:print('identity innings',i,'/',len(tasks),flush=True)
    parsed={};resolved=[];unresolved=[]
    for source_file,line,row in rows:
        key=(row['gameId'],int(re.match(r'\d+',row['이닝'])[0]));path=DEST/f'{key[0]}-{key[1]:02}.json.gz'
        if key not in parsed:
            parsed[key]=parse_responses(key[0],[(key[1],json.loads(gzip.decompress(path.read_bytes()))['data'])])['pitches'] if path.exists() else []
        pair,evidence=match_ids(row,parsed[key])
        record={'source_file':source_file,'source_line':line,'game_id':key[0]}
        if pair:resolved.append(dict(record,batter_player_id=uid(pair[0]),pitcher_player_id=uid(pair[1]),source_batter_id=pair[0],source_pitcher_id=pair[1],method='unique_source_id_pair_matching_inning_names_pitch_number_speed_type',evidence=evidence,cache_file=path.name))
        else:unresolved.append(record)
    dump(stage/'verified_pitch_identity_overrides.json',resolved);dump(stage/'homonym_resolution.json',{'requested_rows':len(rows),'resolved':len(resolved),'unresolved':unresolved,'request_errors':errors})
    dump(stage/'identity_override_source_hashes.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*_pitch_by_pitch_ALL_*.csv')})

if __name__=='__main__':main()
