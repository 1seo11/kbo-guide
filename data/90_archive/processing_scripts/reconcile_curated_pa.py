"""Versioned derived PA dataset; original input and earlier audit stay unchanged."""
import collections as C,csv,hashlib,json
from validate_raw_games import ROOT,OUT,dump
from reconstruct_pa import reconstruct,correct_inning,enrich,official_batting_events,official_pitchers,clean
from build_identity_stage import resolve_official_pitcher,uid
from collect_relay_v2 import BASE,can_skip

DEST=OUT/'curated-pa-v2'
METRICS=('PA','AB','H','HR','BB','HBP','SO','SF','SH')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):
    with p.open(encoding='utf-8') as f:
        for line in f:yield json.loads(line)
def metrics(outcome):
    d=C.Counter()
    if not outcome or outcome in ('UNRESOLVED','INCOMPLETE_NO_PA'):return d
    d['PA']=1
    d['AB']=int(outcome not in ('BB','HBP','SF','SH','CI'))
    d['H']=int(outcome in ('1B','2B','3B','HR'))
    for key in ('HR','BB','HBP','SO','SF','SH'):d[key]=int(outcome==key)
    return d

def select_pitcher(rs,official,verified,order):
    candidates,method=resolve_official_pitcher(rs,official,verified)
    if len(candidates)>1:
        candidates=[r for r in candidates if r['source_stats'].get('seqno')==order
            and all(r['source_stats'].get(k)==official[v] for k,v in [('ballCount','pitches'),('hit','H'),('hr','HR'),('kk','SO')])
            and r['source_stats'].get('bb',0)+r['source_stats'].get('hbp',0)==official['BB_HBP']]
        method='same_name_side_appearance_order_and_five_stats'
    return (candidates[0] if len(candidates)==1 else None),method

def main():
    DEST.mkdir(exist_ok=True);stage=OUT/'identity-stage'
    input_hashes=read(stage/'identity_override_source_hashes.json')
    for filename,digest in input_hashes.items():
        if hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()!=digest:raise ValueError('Original input changed; rebuild identity links')
    aliases={a['source_player_id']:a for a in read(stage/'verified_aliases.json') if a['status']=='verified_id_and_birth'}
    roster=C.defaultdict(list);names={};nameids=C.defaultdict(set)
    for r in lines(stage/'rosters.jsonl'):
        a=aliases.get(r['source_player_id']);r['canonical_name']=a['official_name'] if a and str(r['birth'])==a['birth'] else r['name']
        roster[r['game_id']].append(r);names[(r['game_id'],r['player_id'])]=r['canonical_name']
        nameids[(r['game_id'],r['side'],r['role'],r['canonical_name'])].add(r['player_id'])
    # Disambiguate hitter display keys only when source IDs differ within a team.
    for gid,rs in roster.items():
        for r in rs:
            if r['role']=='batter' and len(nameids[(gid,r['side'],'batter',r['canonical_name'])])>1:
                tag=r['canonical_name']+' ['+r['source_player_id']+']'
                names[(gid,r['player_id'])]=tag
                nameids[(gid,r['side'],'batter',tag)].add(r['player_id'])
    links={(r['source_file'],r['source_line']):r for r in lines(stage/'pitch_player_links.jsonl')}
    games={g['game_id']:g for g in read(OUT/'games.json') if g['competition']=='regular' and g['schedule_status']=='official_completed'}
    replacements={}
    for p in (BASE/'games').glob('*/state.json'):
        s=read(p)
        if can_skip(s):replacements[s['game_id']]=s
    relay=C.defaultdict(list)
    for e in lines(stage/'supplemental_result_events.jsonl'):
        relay[(e['game_id'],e['inning_label'],uid(e['batter_source_id']))].append(e)
    missing_all=[];diffs=[];pitcher_links=[];pitcher_pending=[];summaries=[];season=C.defaultdict(lambda:[C.Counter(),C.Counter()]);reviews=[];hitter_identity_links=[]
    with (DEST/'plate_appearances.jsonl').open('w',encoding='utf-8') as out:
      for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
        grouped=C.defaultdict(list)
        with path.open(encoding='utf-8-sig',newline='') as f:
            for n,row in enumerate(csv.DictReader(f),2):
                if row['gameId'] in games:grouped[row['gameId']].append((n,row))
        for gid,rawrows in grouped.items():
            game=games[gid];box=read(OUT/'boxscore-cache'/(game['official_game_id']+'.json'))['data'];refs={};source=path.name
            for side,obj in enumerate(box['arrHitter']):
                table=json.loads(obj['table1']);stats=json.loads(obj['table3'])['rows']
                for nr,sr in zip(table['rows'],stats):
                    official_name=clean(nr['row'][-1]['Text'])
                    if len(nameids[(gid,side,'batter',official_name)])<=1:continue
                    order=clean(nr['row'][0]['Text']);ab=clean(sr['row'][0]['Text']);hits=clean(sr['row'][1]['Text'])
                    candidates=[r for r in roster[gid] if r['role']=='batter' and r['side']==side and r['canonical_name']==official_name
                        and str(r['source_stats'].get('batOrder'))==order and str(r['source_stats'].get('ab'))==ab and str(r['source_stats'].get('hit'))==hits]
                    if len(candidates)==1:
                        r=candidates[0];nr['row'][-1]['Text']=names[(gid,r['player_id'])]
                        hitter_identity_links.append(dict(game_id=gid,side=side,official_name=official_name,player_id=r['player_id'],batting_order=order,AB=ab,H=hits,method='unique_same_name_side_batting_order_AB_H'))
                obj['table1']=json.dumps(table,ensure_ascii=False)
            if gid in replacements:
                s=replacements[gid];source=str((BASE/s['output_run']/'pitches.jsonl').relative_to(OUT));rows=[]
                for n,p in enumerate(lines(OUT/source),1):
                    b=uid(p['batter_source_id']);t=uid(p['pitcher_source_id']);refs[n]={'batter_player_id':b,'pitcher_player_id':t}
                    texts=[x['text'] if isinstance(x,dict) else str(x) for x in p['outcome_events']]
                    result=' '.join(texts) if texts else p['text'].split(' ',1)[-1]
                    rows.append((n,{'gameId':gid,'이닝':p['inning_label'],'타자':names[(gid,b)],'투수':names[(gid,t)],'구수':str(p['pitch_number'])+'구','필드상황':str(p['state_snapshot'].get('out','?'))+'사','타격결과':result}))
            else:
                rows=[]
                for n,row in rawrows:
                    r=dict(row);link=links[(path.name,n)];refs[n]=link
                    r['타자']=names[(gid,link['batter_player_id'])];r['투수']=names[(gid,link['pitcher_player_id'])];rows.append((n,r))
            rows,corrections=correct_inning(rows,box,gid);events,_=official_batting_events(box)
            # A missing terminal HBP label can join two different batters into one PA.
            # Require one official HBP, one matching relay result and one source row.
            by_batter=C.defaultdict(list)
            for n,r in rows:by_batter[(r['이닝'],r['타자'])].append((n,r))
            result_corrections=[]
            for key,group in by_batter.items():
                official_events=events.get(key,[])
                if len(group)!=1 or len(official_events)!=1 or official_events[0]['outcome']!='HBP':continue
                n,r=group[0];candidate=[e for e in relay[(gid,key[0],refs[n]['batter_player_id'])] if '몸에' in e['text']]
                if r['타격결과']=='볼' and len(candidate)==1:
                    result_corrections.append({'source_line':n,'original':'볼','derived':candidate[0]['text'],'evidence':candidate[0]})
                    r['타격결과']=candidate[0]['text']
            segments=reconstruct(gid,rows)
            rowmap=dict(rows)
            for seg in segments:
                if seg['outcome']=='SO' and 'batter_changed_mid_count' in seg['flags']:
                    first=rowmap[seg['first_line']]['타자'];key=(seg['inning'],first)
                    original_events=events.get(key,[])
                    if first!=seg['batter'] and len(original_events)==1 and original_events[0]['outcome']=='SO' and not events.get((seg['inning'],seg['batter'])) and sum(s['inning']==seg['inning'] and s['batter']==first for s in segments)==0:
                        seg['final_batter']=seg['batter'];seg['batter']=first
                        seg['official_batter_attribution']='unique_official_SO_to_original_batter_in_same_pitch_sequence'
                        seg['_charged_batter_id']=refs[seg['first_line']]['batter_player_id']
            missing=enrich(segments,box)
            for seg in segments:
                seg.update(source_file=source,source_version='curated-pa-v2',batter_player_id=seg.pop('_charged_batter_id',refs[seg['last_line']]['batter_player_id']))
                seg['result_corrections']=[x for x in result_corrections if x['source_line'] in seg['source_lines']]
                side=0 if seg['inning'].endswith('초') else 1
                if len(nameids[(gid,side,'batter',seg['batter'])])>1:
                    seg['outcome']=seg['reconstructed_outcome'];seg['outcome_source']='raw_pitch_sequence'
                    seg.pop('official_batting_text',None);seg['flags'].append('official_batter_identity_ambiguous')
                pitchers={refs[n]['pitcher_player_id'] for n in seg['source_lines']}
                seg['responsible_pitcher_id']=next(iter(pitchers)) if len(pitchers)==1 else None
                seg['pitcher_charge_status']='inferred_single_observed_pitcher_not_officially_verified' if len(pitchers)==1 else 'unverified'
                if len(pitchers)>1:seg['flags'].append('pitcher_charge_requires_rule_review')
            added=0
            for item in missing:
                side=0 if item['inning'].endswith('초') else 1
                ids=nameids[(gid,side,'batter',item['batter'])]
                candidates=relay[(gid,item['inning'],next(iter(ids)))] if len(ids)==1 else []
                candidates=[e for e in candidates if '자동' in e['text'] and '고의' in e['text']]
                if item['observed_segment_count']==0 and len(item['official_events'])==1 and item['official_events'][0]['text']=='고4' and len(candidates)==1:
                    e=candidates[0];added+=1
                    segments.append({'pa_id':gid+':supplement:'+str(added),'game_id':gid,'inning':item['inning'],'batter':item['batter'],
                        'batter_player_id':next(iter(ids)),'outcome':'BB','outcome_source':'official_and_relay_automatic_intentional_walk',
                        'pitch_rows':0,'source_lines':[],'source_file':e['provenance'],'source_event':e,'responsible_pitcher_id':None,
                        'flags':['pitcher_charge_unverified'],'ordering':'inning_known_global_pa_order_unverified'})
                else:missing_all.append(dict(game_id=gid,**item))
            actual=C.defaultdict(C.Counter);expected=C.defaultdict(C.Counter)
            for seg in segments:
                side=0 if seg['inning'].endswith('초') else 1
                actual[(side,seg['batter'])].update(metrics(seg['outcome']))
                out.write(json.dumps(seg,ensure_ascii=False)+'\n')
                if seg['flags']:reviews.append(seg)
            for (inning,name),items in events.items():
                for e in items:expected[(0 if inning.endswith('초') else 1,name)].update(metrics(e['outcome']))
            gd=[]
            for key in set(actual)|set(expected):
                ids=nameids[(gid,key[0],'batter',key[1])];pid=next(iter(ids)) if len(ids)==1 else None
                for metric in METRICS:
                    if actual[key][metric]!=expected[key][metric]:gd.append({'side':key[0],'name':key[1],'player_id':pid,'metric':metric,'derived':actual[key][metric],'official':expected[key][metric]})
                sk=(game['season'],pid or 'unresolved:'+str(key),key[1].split(' [')[0]);season[sk][0].update(actual[key]);season[sk][1].update(expected[key])
            counts=C.Counter();pc=C.Counter()
            for n,r in rows:pc[refs[n]['pitcher_player_id']]+=1
            pd=[]
            for official in official_pitchers(box):
                counts[official['side']]+=1;r,method=select_pitcher(roster[gid],official,aliases,counts[official['side']])
                if r:
                    pitcher_links.append(dict(game_id=gid,player_id=r['player_id'],method=method,official=official))
                    if pc[r['player_id']]!=official['pitches']:pd.append({'player_id':r['player_id'],'derived':pc[r['player_id']],'official':official['pitches']})
                else:pitcher_pending.append(dict(game_id=gid,official=official))
            diffs.append({'game_id':gid,'batter_differences':gd,'pitch_count_differences':pd})
            summaries.append({'game_id':gid,'season':game['season'],'replacement':gid in replacements,'supplements':added,'batter_metrics_match':not gd,'pitch_counts_match':not pd,'unresolved_pa':sum(s['outcome']=='UNRESOLVED' for s in segments)})
        print('finished',path.name,flush=True)
    seasons=[]
    for (year,pid,name),(a,b) in sorted(season.items()):
        seasons.append({'season':year,'player_id':pid,'name':name,'derived':dict(a),'official_event_totals':dict(b),'differences':{k:a[k]-b[k] for k in METRICS if a[k]!=b[k]}})
    for filename,data in [('game_comparisons',diffs),('games',summaries),('season_batter_comparisons',seasons),('remaining_missing_events',missing_all),('official_pitcher_links',pitcher_links),('unresolved_official_pitchers',pitcher_pending),('review_segments',reviews),('official_homonym_batter_links',hitter_identity_links)]:dump(DEST/(filename+'.json'),data)
    summary={'games':len(summaries),'replacement_games':len(replacements),'supplements':sum(s['supplements'] for s in summaries),
        'remaining_missing_groups':len(missing_all),'unresolved_official_pitchers':len(pitcher_pending),
        'batter_metrics_matched_games':sum(s['batter_metrics_match'] for s in summaries),
        'pitch_count_matched_games':sum(s['pitch_counts_match'] for s in summaries),
        'unresolved_pa':sum(s['unresolved_pa'] for s in summaries),
        'season_batter_rows':len(seasons),'season_batter_rows_with_differences':sum(bool(s['differences']) for s in seasons),
        'limitations':['Official enrichment and comparison share a source; this is consistency checking, not independent validation.',
            'Official pitcher attribution must use official_pitcher_links; PA-level charge remains unverified for supplements and pitcher changes.',
            'Season matching can hide offsetting errors; inspect game differences and review flags.',
            'Do not publish ROI from this dataset before resolving or excluding mismatches.']}
    dump(DEST/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False))
    pitcher_seasons=C.defaultdict(C.Counter)
    for r in pitcher_links:
        for k in ('pitches','PA','AB','H','HR','BB_HBP','SO'):pitcher_seasons[(games[r['game_id']]['season'],r['player_id'])][k]+=r['official'][k]
    dump(DEST/'official_pitcher_season_totals.json',[{'season':y,'player_id':p,'metrics':dict(s),'source':'KBO official boxscores; provider ID linked'} for (y,p),s in sorted(pitcher_seasons.items())])
    report=['# 보정 타석 데이터 재검증','',
        f"정규시즌 {len(summaries):,}경기를 재처리했다. 원본 CSV와 이전 검증 산출물은 보존했다.",'',
        '| 항목 | 결과 |','|---|---:|',
        f"| 공식 투수 ID 미연결 | {len(pitcher_pending)}건 |",
        f"| 교체한 재수집 경기 | {len(replacements)}경기 |",
        f"| 자동 고의사구 보충 | {summary['supplements']}건 |",
        f"| 타자 9개 지표 일치 | {summary['batter_metrics_matched_games']}/{len(summaries)}경기 |",
        f"| 투수별 투구 수 일치 | {summary['pitch_count_matched_games']}/{len(summaries)}경기 |",
        f"| 원본 구간 없는 공식 이벤트 그룹 | {len(missing_all)}개 |",
        f"| 미확정 타석 구간 | {summary['unresolved_pa']}개 |",'',
        '## 해석과 사용 기준','',
        '타자 비교 지표는 PA, AB, H, HR, BB, HBP, SO, SF, SH다. 공식 이닝별 타격 기록을 합산한 값과 비교했다. 공식 기록으로 보완한 부분이 있어 독립적인 검증은 아니다.',
        '공식 투수 시즌 합계는 official_pitcher_season_totals.json에서 사용할 수 있다. 투구 수, 상대 타자/타수, 피안타, 피홈런, 볼넷+사구, 삼진만 포함한다. ERA나 WAR, 투수 볼넷/사구 개별 값은 이 파일로 계산하지 않는다.',
        '타석별 책임 투수는 확정 데이터로 사용하지 않는다. 단일 투수 관측도 추정 상태이며, 교체 및 무투구 이벤트는 추가 확인이 필요하다.',
        '타자 시즌 합계만 일치해도 경기별 오차가 상쇄될 수 있다. game_comparisons.json의 해당 선수 경기별 차이를 함께 확인해야 한다. 동명이인 공식 기록을 구분할 수 없는 타자는 시즌 비교 ID가 unresolved로 표시된다.',
        '아직 전체 ROI 입력으로 승인한 데이터가 아니다. 타자 불일치와 미확정 구간, 투구 누락 경기, 생년월일 충돌이 남아 있다. 2루타/3루타, 득점/타점, 수비 기여와 연봉 등 ROI에 필요한 추가 항목도 별도 검증이 필요하다.','',
        '## 남은 경기별 차이','', '| 경기 | 타자 지표 차이 수 | 투수 투구 수 차이 수 |','|---|---:|---:|']
    for g in diffs:
        if g['batter_differences'] or g['pitch_count_differences']:report.append(f"| {g['game_id']} | {len(g['batter_differences'])} | {len(g['pitch_count_differences'])} |")
    report+=['','## 재실행','','`python kbo/tools/reconcile_curated_pa.py`','',
        '현재 캐시와 검증된 선수 별칭을 사용한다. 웹앱의 기존 ROI 파일은 변경하지 않았다. plate_appearances.jsonl의 보충 이벤트는 이닝만 확정되고 전체 타석 순서는 확정되지 않았으므로 파일 순서를 경기 진행 순서로 사용하지 않는다.']
    (DEST/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')

if __name__=='__main__':main()
