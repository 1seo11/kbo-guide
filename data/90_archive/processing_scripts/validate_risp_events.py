"""Validate RISP situations using full relay events and independent KBO boxscores.
No post-pitch snapshot is silently used as a pre-pitch base/out state.
"""
import argparse,collections as C,gzip,hashlib,json,re
from pathlib import Path
from validate_raw_games import OUT,dump
from reconstruct_pa import clean,box_outcome,terminal
from build_identity_stage import uid

DEST=OUT/'risp-validation';CACHE=OUT/'identity-stage/review-event-cache'
HITS={'1B','2B','3B','HR'}
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def state(o):
    s=o.get('currentGameState') or {}
    try:
        outs=int(s['out']);home=int(s['homeScore']);away=int(s['awayScore']);bases=tuple(int(s['base'+str(i)]) for i in (1,2,3))
        if not 0<=outs<=3 or min(home,away)<0 or any(not 0<=b<=9 for b in bases):return None
        return {'outs':outs,'home':home,'away':away,'bases':list(bases)}
    except (KeyError,ValueError,TypeError):return None
def same_state(a,b):
    if not a or not b:return False
    return a['outs']==b['outs'] and a['home']==b['home'] and a['away']==b['away'] and (a['outs']==3 or a['bases']==b['bases'])
def is_risp(s):return bool(s and (s['bases'][1] or s['bases'][2]))
def crisis_success(outcome,before,after,runs,error):
    if error:return None
    return outcome in {'OUT','SO','SH','SF'} and after['outs']>before['outs'] and runs==0
def normalized(outcome):return 'OUT' if outcome=='REACH_OTHER' else outcome
def batting_stats(outcome):
    d=C.Counter(PA=1,AB=int(outcome not in {'BB','HBP','SH','SF','CI'}),H=int(outcome in HITS),HR=int(outcome=='HR'),BB_HBP=int(outcome in {'BB','HBP'}),SO=int(outcome=='SO'))
    return d

def scoring_rbi(outcome,runs,play_text,before):
    """Conservative scoring-event RBI candidate, later reconciled per official batter/game."""
    if runs is None or runs<0:return None
    if runs==0:return 0
    if any(t in play_text for t in ('실책','폭투','포일','보크','도루','견제')):return None
    if outcome=='SO' or '병살' in play_text or '삼중' in play_text:return 0
    if outcome in {'BB','HBP','CI'}:return runs if before and all(before['bases']) and runs==1 else None
    if outcome in HITS or outcome in {'OUT','SH','SF','REACH_OTHER'}:return runs
    return None

def context():
    aliases={r['source_player_id']:r for r in read(OUT/'identity-stage/verified_aliases.json') if r['status']=='verified_id_and_birth'}
    names=C.defaultdict(set)
    for line in (OUT/'identity-stage/rosters.jsonl').open(encoding='utf-8'):
        r=json.loads(line);a=aliases.get(r['source_player_id']);name=a['official_name'] if a and str(r['birth'])==a['birth'] else r['name']
        names[(r['game_id'],r['side'],r['role'],name)].add(r['player_id'])
    homonyms={(r['game_id'],r['side'],r['official_name'],r['batting_order'],r['AB'],r['H']):r['player_id'] for r in read(OUT/'curated-pa-v2/official_homonym_batter_links.json')}
    plinks=C.defaultdict(list)
    for r in read(OUT/'curated-pa-v2/official_pitcher_links.json'):plinks[(r['game_id'],r['official']['side'])].append(r)
    bad={r['game_id'] for r in read(OUT/'player-master/game_analysis_policy.json') if not r['pitch_analysis_allowed']}
    return names,homonyms,plinks,bad

def official(gid,box,ctx):
    names,homonyms,plinks,_=ctx;events=C.defaultdict(list);bat={};pitch={};team_runs=[0,0]
    for side,obj in enumerate(box['arrHitter']):
        nr=json.loads(obj['table1'])['rows'];sr=json.loads(obj['table3'])['rows'];table=json.loads(obj['table2']);headers=[clean(c['Text']) for c in table['headers'][0]['row']]
        for n,s,e in zip(nr,sr,table['rows']):
            name=clean(n['row'][-1]['Text']);vals=[clean(c['Text']) for c in s['row']];team_runs[side]+=int(vals[3])
            ids=names[(gid,side,'batter',name)];key=(gid,side,name,clean(n['row'][0]['Text']),vals[0],vals[1])
            pid=next(iter(ids)) if len(ids)==1 else homonyms.get(key)
            if not pid:
                if any(clean(c['Text']) for h,c in zip(headers,e['row']) if h.isdigit()):raise ValueError('Unlinked official batter with events')
                continue
            b=bat.setdefault(pid,{'AB':0,'H':0,'RBI':0,'R':0,'PA':0})
            for k,v in zip(('AB','H','RBI','R'),vals):b[k]+=int(v)
            for head,cell in zip(headers,e['row']):
                if not head.isdigit():continue
                for txt in re.split(r'<br\s*/?>\s*/?\s*',cell['Text']):
                    txt=clean(txt).lstrip('/').strip()
                    if txt:
                        outcome=box_outcome(txt)
                        if outcome is None:raise ValueError('Unknown official outcome '+txt)
                        events[(int(head),side,pid)].append(outcome);b['PA']+=1
    for side in (0,1):
        for row in plinks[(gid,side)]:pitch[row['player_id']]=row['official']
    return events,bat,pitch,team_runs

def extract(gid,relays,expected,bat_expected,pitch_expected,team_runs):
    records=[];last_record={};record_errors=set();pitch_stats=C.defaultdict(C.Counter);actual_groups=C.defaultdict(list)
    previous={};seen_pitches={};problems=[];last_score=None
    for relay in sorted(relays,key=lambda r:int(r['no'])):
        inning=int(relay['inn']);side=int(relay['homeOrAway']);half=(inning,side);options=[]
        for opt in relay['textOptions']:
            if opt.get('type')==1:
                s=opt.get('currentGameState') or {};key=opt.get('ptsPitchId') or (inning,side,opt.get('seqno'))
                sig=(s.get('pitcher'),s.get('batter'),opt.get('pitchNum'),opt.get('text'),opt.get('speed'),opt.get('stuff'))
                if key in seen_pitches:
                    if sig==seen_pitches[key]:continue
                    problems.append('conflicting_pitch_id')
                else:seen_pitches[key]=sig
                if s.get('pitcher'):pitch_stats[uid(s['pitcher'])]['pitches']+=1
            options.append(opt)
        if not options:continue
        first_state=state(options[0]);end_state=next((state(o) for o in reversed(options) if state(o)),None)
        continuity=half not in previous or same_state(previous[half],first_state)
        if half not in previous and first_state and (first_state['outs']!=0 or any(first_state['bases'])):continuity=False
        previous[half]=end_state
        if end_state:last_score=end_state
        results=[(i,o) for i,o in enumerate(options) if o.get('type') in (13,23) and re.match(r'^.+?\s*:\s*',o.get('text',''))]
        if not results:continue
        if len(results)!=1:problems.append('multiple_batter_results_in_relay');continue
        result_index,result=results[0];s=result.get('currentGameState') or {};bcode=s.get('batter');pcode=s.get('pitcher')
        if not bcode or not pcode:problems.append('missing_player_ids');continue
        pid=uid(bcode);pitcher=uid(pcode);text=result['text'];outcome=terminal(text,0,0,False)[0]
        if outcome is None:problems.append('unparsed_result');continue
        pitches=[(i,o) for i,o in enumerate(options[:result_index+1]) if o.get('type')==1]
        # The state immediately preceding the terminal pitch is the pre-play state.
        start_index=pitches[-1][0] if pitches else result_index
        before=state(options[start_index-1]) if start_index>0 else None
        after=end_state;score_key='away' if side==0 else 'home'
        runs=after[score_key]-before[score_key] if before and after else None
        state_ok=bool(before and after and before['outs']<3 and 0<=after['outs']-before['outs']<=3 and 0<=runs<=4 and continuity)
        if before and after and before['home' if side==0 else 'away']!=after['home' if side==0 else 'away']:state_ok=False
        all_pitchers={str(o.get('currentGameState',{}).get('pitcher')) for _,o in pitches}
        all_batters={str(o.get('currentGameState',{}).get('batter')) for _,o in pitches}
        single_pitcher=bool(pitches and all_pitchers=={str(pcode)})
        single_batter=bool(pitches and all_batters=={str(bcode)})
        headers=[o.get('batterRecord') for o in options if o.get('type')==8 and o.get('batterRecord') and str(o['batterRecord'].get('pcode'))==str(bcode)]
        current=headers[0] if len(headers)==1 else None;rbi=None
        if current:
            prev=last_record.get(pid,{'pa':0,'ab':0,'hit':0,'rbi':0})
            if current.get('pa',-1)-prev.get('pa',0)==1 and all(current.get(k,-1)>=prev.get(k,0) for k in ('ab','hit','rbi')):
                rbi=current['rbi']-prev.get('rbi',0)
            else:record_errors.add(pid)
            last_record[pid]=current
        else:record_errors.add(pid)
        record={'event_id':f'{gid}:{inning}:{side}:{relay["no"]}','game_id':gid,'season':gid[-4:],'inning':inning,'batting_side':side,
            'batter_player_id':pid,'event_pitcher_id':pitcher,'before':before,'after':after,'runs_during_play':runs,'relay_outcome':outcome,
            'official_outcome':None,'rbi_delta':rbi,'source_result_text':text,'source_result_seqno':result.get('seqno'),
            'source_pre_state_seqno':options[start_index-1].get('seqno') if start_index>0 else None,
            'source_post_state_seqno':options[-1].get('seqno'),'state_valid':state_ok,'single_pitcher':single_pitcher,'single_batter':single_batter,
            'has_error':any('실책' in o.get('text','') for o in options[start_index:]),'source_inning_file':f'{gid}-{inning:02}.json.gz'}
        record['rbi_snapshot_delta']=rbi
        record['rbi_delta']=scoring_rbi(outcome,runs,' '.join(o.get('text','') for o in options[start_index:]),before)
        record['rbi_method']='scoring_events_candidate'
        records.append(record);actual_groups[(inning,side,pid)].append(record)
        pitch_stats[pitcher].update(batting_stats(outcome))
    for key,group in actual_groups.items():
        ref=expected.get(key,[])
        if len(group)==len(ref):
            for r,o in zip(group,ref):
                r['official_outcome']=o
                # Hit type corrections do not alter hit/RBI classification, but retain both texts.
                r['outcome_verified']=normalized(o)==normalized(r['relay_outcome']) or (o in HITS and r['relay_outcome'] in HITS)
        else:
            for r in group:r['outcome_verified']=False
    official_complete=all(len(actual_groups.get(k,[]))==len(v) for k,v in expected.items()) and all(k in expected for k in actual_groups)
    rbi_valid={};by_batter=C.defaultdict(list)
    for r in records:by_batter[r['batter_player_id']].append(r)
    for pid,b in bat_expected.items():
        group=by_batter[pid];unknown=[r for r in group if r['rbi_delta'] is None];known=sum(r['rbi_delta'] for r in group if r['rbi_delta'] is not None);remaining=b['RBI']-known
        complete=len(group)==b['PA'] and all(r['outcome_verified'] and r['state_valid'] for r in group)
        if complete and unknown and remaining==0:
            for r in unknown:r['rbi_delta']=0;r['rbi_method']='official_game_RBI_zero_residual'
        elif complete and len(unknown)==1 and remaining>=0 and unknown[0]['runs_during_play'] is not None and remaining<=unknown[0]['runs_during_play']:
            unknown[0]['rbi_delta']=remaining;unknown[0]['rbi_method']='official_game_RBI_unique_residual'
        rbi_valid[pid]=complete and all(r['rbi_delta'] is not None for r in group) and sum(r['rbi_delta'] for r in group)==b['RBI']
    pitcher_valid={pid:all(pitch_stats[pid][m]==ref[m] for m in ('pitches','PA','AB','H','HR','BB_HBP','SO')) for pid,ref in pitch_expected.items()}
    score_valid=bool(last_score and last_score['away']==team_runs[0] and last_score['home']==team_runs[1])
    pitch_counts_valid=all(pitch_stats[pid]['pitches']==ref['pitches'] for pid,ref in pitch_expected.items()) and all(pid in pitch_expected for pid in pitch_stats)
    for r in records:
        r['risp']=is_risp(r['before']) if r['state_valid'] else None
        common=score_valid and pitch_counts_valid and r['state_valid'] and r['outcome_verified'] and r['single_batter'] and '고의' not in r['source_result_text']
        r['rbi_verified']=rbi_valid.get(r['batter_player_id'],False) and r['rbi_delta'] is not None and r['runs_during_play'] is not None and 0<=r['rbi_delta']<=r['runs_during_play']
        r['batter_eligible']=bool(common and r['rbi_verified'])
        r['rbi_hit_success']=bool(r['official_outcome'] in HITS and r['rbi_delta']>0) if r['batter_eligible'] and r['risp'] else None
        r['pitcher_PA_charge_verified']=bool(r['single_pitcher'] and pitcher_valid.get(r['event_pitcher_id'],False))
        r['pitcher_eligible']=bool(common and r['pitcher_PA_charge_verified'] and not r['has_error'] and '고의' not in r['source_result_text'])
        r['crisis_success']=crisis_success(r['official_outcome'],r['before'],r['after'],r['runs_during_play'],r['has_error']) if r['pitcher_eligible'] and r['risp'] else None
        r['inherited_runner_earned_run_charge']='not_used; score_is_current_pitcher_PA_outcome_not_earned_runs'
    return {'game_id':gid,'official_PA_groups_complete':official_complete,'final_score_matches_official':score_valid,'pitch_counts_match':pitch_counts_valid,
        'batter_RBI_verified':sum(rbi_valid.values()),'batter_RBI_total':len(rbi_valid),'pitchers_verified':sum(pitcher_valid.values()),'pitchers_total':len(pitcher_valid),
        'problems':problems,'events':records}

def process_game(g,ctx,version):
    gid=g['game_id'];box=read(OUT/'boxscore-cache'/(gid[:13]+'.json'))['data'];count=int(box['realMaxInning']);paths=[CACHE/f'{gid}-{n:02}.json.gz' for n in range(1,count+1)]
    if not all(p.exists() for p in paths):return None
    blobs=[p.read_bytes() for p in paths];hashes=[hashlib.sha256(b).hexdigest() for b in blobs];out=DEST/'games'/(gid+'.json')
    if out.exists():
        saved=read(out)
        if saved.get('parser_sha256')==version and saved.get('inning_sha256')==hashes:return saved
    relays=[]
    for n,blob in enumerate(blobs,1):
        env=json.loads(gzip.decompress(blob));r=env['data']['result']['textRelayData']
        if r['gameId']!=gid or any(int(x['inn'])!=n for x in r['textRelays']):raise ValueError('Invalid cached inning')
        relays.extend(r['textRelays'])
    expected,bat,pitch,runs=official(gid,box,ctx);result=extract(gid,relays,expected,bat,pitch,runs)
    if gid in ctx[3]:
        for r in result['events']:r['batter_eligible']=r['pitcher_eligible']=False;r['rbi_hit_success']=r['crisis_success']=None
        result['restricted_game']=True
    result.update(parser_sha256=version,inning_sha256=hashes);dump(out,result);return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);args=ap.parse_args();(DEST/'games').mkdir(parents=True,exist_ok=True);ctx=context();version=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    games=read(OUT/'curated-pa-v2/games.json');summary=C.Counter();missing=[];checks=[]
    with (DEST/'events.jsonl').open('w',encoding='utf-8') as out:
        for g in games:
            result=process_game(g,ctx,version)
            if result is None:missing.append(g['game_id']);continue
            summary['processed_games']+=1
            checks.append({k:v for k,v in result.items() if k not in ('events','inning_sha256','parser_sha256')})
            for r in result['events']:
                out.write(json.dumps(r,ensure_ascii=False)+'\n');summary['PA_events']+=1
                summary['state_valid']+=r['state_valid'];summary['batter_eligible_PA']+=r['batter_eligible'];summary['pitcher_eligible_PA']+=r['pitcher_eligible']
                if r['risp']:
                    summary['RISP_observed']+=1;summary['batter_RISP_opportunities']+=r['batter_eligible'];summary['pitcher_RISP_opportunities']+=r['pitcher_eligible']
                    summary['RISP_RBI_hits']+=bool(r['rbi_hit_success']);summary['crisis_successes']+=bool(r['crisis_success'])
            if summary['processed_games']%100==0:print('validated',summary['processed_games'],flush=True)
            if args.limit and summary['processed_games']>=args.limit:break
    dump(DEST/'game_checks.json',checks);dump(DEST/'summary.json',dict(summary,missing_games=missing,expected_games=len(games),parser_sha256=version));print(json.dumps(dict(summary),ensure_ascii=False))

if __name__=='__main__':main()
