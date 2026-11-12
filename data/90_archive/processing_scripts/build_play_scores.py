"""Auditable experimental play scores. No production tiers or inferred RISP states."""
import collections as C,csv,hashlib,json,math,re,statistics
from pathlib import Path
from validate_raw_games import ROOT,OUT,dump
from reconstruct_pa import clean,box_outcome
from build_identity_stage import uid

DEST=OUT/'play-score-prototype';RULES=Path(__file__).with_name('play_score_rules.json')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):
    with p.open(encoding='utf-8') as f:
        for line in f:yield json.loads(line)

def innings_outs(text):
    text=text.strip()
    if re.fullmatch(r'\d+',text):return int(text)*3
    m=re.fullmatch(r'(?:(\d+)\s+)?([12])/3',text)
    if not m:raise ValueError('Unrecognized official innings: '+text)
    return int(m[1] or 0)*3+int(m[2])

def two_strike_opportunity(pitches):
    """Inspect pre-pitch counts reconstructed from prior pitches, never snapshots."""
    balls=strikes=0;reached=False
    for i,(number,text) in enumerate(pitches,1):
        if number!=i:return None,'nonconsecutive_pitch_numbers'
        reached|=strikes==2
        if i==len(pitches):break
        if text=='볼':balls+=1
        elif text in ('스트라이크','헛스윙','번트헛스윙','번트 헛스윙'):strikes+=1
        elif '파울' in text and '아웃' not in text:
            if '번트' in text and strikes==2:return None,'terminal_before_last_pitch'
            strikes=min(2,strikes+1)
        else:return None,'unknown_intermediate_pitch_result'
        if balls>=4 or strikes>=3:return None,'terminal_before_last_pitch'
    return (reached,None) if pitches else (None,'no_pitches')

def long_outing_credit(outs,rule):
    return rule['weight']*min(1,max(0,(outs-rule['start_outs'])/(rule['full_bonus_outs']-rule['start_outs'])))

def adjusted_points(successes,n,rate,weight,prior):
    return weight*(successes-n*rate)*n/(n+prior) if n else None

def ops(stats):
    ab=stats['AB'];den=ab+stats['BB']+stats['HBP']+stats['SF']
    if not ab or not den:return None
    return (stats['H']+stats['BB']+stats['HBP'])/den+stats['TB']/ab

def main():
    DEST.mkdir(exist_ok=True);rules=read(RULES);stage=OUT/'curated-pa-v2'
    hashes=read(OUT/'identity-stage/identity_override_source_hashes.json')
    for filename,h in hashes.items():
        if hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()!=h:raise ValueError('Source hash mismatch')
    policy=read(OUT/'player-master/game_analysis_policy.json');restricted={r['game_id'] for r in policy if not r['pitch_analysis_allowed']}
    playerseasons={(r['player_id'],str(r['season'])):r for r in read(OUT/'player-master/player_seasons.json')}
    aliases={r['source_player_id']:r for r in read(OUT/'identity-stage/verified_aliases.json') if r['status']=='verified_id_and_birth'}
    identity=C.defaultdict(set)
    for r in lines(OUT/'identity-stage/rosters.jsonl'):
        name=r['name'];a=aliases.get(r['source_player_id'])
        if a and str(r['birth'])==a['birth']:name=a['official_name']
        identity[(r['game_id'],r['side'],r['role'],name)].add(r['player_id'])
    homonyms={(r['game_id'],r['side'],r['official_name'],r['batting_order'],r['AB'],r['H']):r['player_id'] for r in read(stage/'official_homonym_batter_links.json')}
    plinks=C.defaultdict(list)
    for r in read(stage/'official_pitcher_links.json'):plinks[(r['game_id'],r['official']['side'])].append(r)
    bat=C.defaultdict(C.Counter);pitch=C.defaultdict(C.Counter);appearances=[];unlinked=[]
    for g in read(stage/'games.json'):
        gid=g['game_id'];year=g['season'];box=read(OUT/'boxscore-cache'/(gid[:13]+'.json'))['data']
        for side,obj in enumerate(box['arrHitter']):
            names=json.loads(obj['table1'])['rows'];stats=json.loads(obj['table3'])['rows'];ev=json.loads(obj['table2'])
            headers=[clean(c['Text']) for c in ev['headers'][0]['row']]
            for nr,sr,er in zip(names,stats,ev['rows']):
                name=clean(nr['row'][-1]['Text']);ids=identity[(gid,side,'batter',name)]
                key=(gid,side,name,clean(nr['row'][0]['Text']),clean(sr['row'][0]['Text']),clean(sr['row'][1]['Text']))
                pid=next(iter(ids)) if len(ids)==1 else homonyms.get(key)
                if not pid:
                    has_events=any(clean(cell['Text']).strip('/') for head,cell in zip(headers,er['row']) if head.isdigit())
                    unlinked.append({'key':key,'has_batting_events':has_events});continue
                d=bat[(pid,year)]
                for head,cell in zip(headers,er['row']):
                    if not head.isdigit():continue
                    for txt in re.split(r'<br\s*/?>\s*/?\s*',cell['Text']):
                        txt=clean(txt).lstrip('/').strip()
                        if not txt:continue
                        outcome=box_outcome(txt)
                        if outcome is None:raise ValueError('Unknown official event '+txt)
                        d['PA']+=1;d['AB']+=int(outcome not in ('BB','HBP','SF','SH','CI'))
                        d['H']+=int(outcome in ('1B','2B','3B','HR'));d['TB']+={'1B':1,'2B':2,'3B':3,'HR':4}.get(outcome,0)
                        d[outcome]+=1
        for side,obj in enumerate(box['arrPitcher']):
            table=json.loads(obj['table']);heads=[clean(c['Text']) for c in table['headers'][0]['row']];linked=plinks[(gid,side)]
            if len(table['rows'])!=len(linked):raise ValueError('Pitcher count changed')
            for idx,(row,link) in enumerate(zip(table['rows'],linked)):
                d=dict(zip(heads,[clean(c['Text']) for c in row['row']]))
                if d['선수명']!=link['official']['name'] or int(d['투구수'])!=link['official']['pitches']:raise ValueError('Pitcher order mismatch')
                pid=link['player_id'];outs=innings_outs(d['이닝']);starter=d['등판']=='선발'
                a={'player_id':pid,'season':year,'game_id':gid,'outs':outs,'ER':int(d['자책']),'R':int(d['실점']),'starter':starter,'source':gid[:13]+'.json'}
                appearances.append(a);p=pitch[(pid,year)];p['outs']+=outs;p['ER']+=a['ER'];p['R']+=a['R'];p['starts']+=starter;p['games']+=1
    dump(DEST/'unlinked_official_rows.json',unlinked)
    if any(r['has_batting_events'] for r in unlinked):raise ValueError('Unlinked official batting events: '+str(unlinked[:3]))
    # Keep lightweight raw references in memory; source CSV rows are never edited.
    raw={}
    for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
        with path.open(encoding='utf-8-sig',newline='') as f:
            raw[path.name]={n:(int(m[1]) if (m:=re.fullmatch(r'(\d+)구',r['구수'])) else None,r['타격결과']) for n,r in enumerate(csv.DictReader(f),2)}
    for g in read(stage/'games.json'):
        if not g['replacement']:continue
        state=read(OUT/'recollection/games'/g['game_id']/'state.json');path=OUT/'recollection'/state['output_run']/'pitches.jsonl'
        key=str(path.relative_to(OUT));raw[key]={n:(p['pitch_number'],p['text'].split(' ',1)[-1]) for n,p in enumerate(lines(path),1)}
    feature=C.defaultdict(C.Counter);excluded=C.Counter();league=C.defaultdict(C.Counter)
    with (DEST/'two_strike_audit.jsonl').open('w',encoding='utf-8') as out:
      for s in lines(stage/'plate_appearances.jsonl'):
        pid=s['batter_player_id'];year=s['game_id'][-4:];f=feature[(pid,year)];reason=None;opportunity=None
        if s['outcome']=='INCOMPLETE_NO_PA':continue
        f['observed_segments']+=1
        if s['game_id'] in restricted:reason='restricted_game'
        elif s.get('official_batting_text')=='고4' and s['pitch_rows']>0:reason='intentional_walk_after_pitches'
        elif s['outcome']=='UNRESOLVED':reason='unresolved_outcome'
        elif any(flag in s['flags'] for flag in ('batter_changed_mid_count','pitcher_changed_mid_count','official_batting_outcome_conflict','official_pa_count_ambiguous')):reason='ambiguous_segment'
        elif s['outcome_source']=='official_and_relay_automatic_intentional_walk':opportunity=False
        else:opportunity,reason=two_strike_opportunity([raw[s['source_file']][n] for n in s['source_lines']])
        if reason:
            excluded[reason]+=1
            if reason=='intentional_walk_after_pitches':f['policy_excluded_PA']+=1;f['verified_PA']+=1
            else:f['unverified_segments']+=1
        else:
            f['verified_PA']+=1
            if opportunity:
                success=s['outcome'] in rules['two_strike']['success_outcomes'];f['opportunities']+=1;f['successes']+=success
                league[year]['opportunities']+=1;league[year]['successes']+=success
        out.write(json.dumps({'pa_id':s['pa_id'],'player_id':pid,'season':year,'two_strike_opportunity':opportunity,'success':s['outcome'] in rules['two_strike']['success_outcomes'] if opportunity else None,'exclusion':reason,'source_file':s['source_file'],'source_lines':s['source_lines']},ensure_ascii=False)+'\n')
    # Verify newly parsed official totals against the earlier nine-metric reconciliation.
    for old in read(stage/'season_batter_comparisons.json'):
        d=bat[(old['player_id'],old['season'])]
        for m in ('PA','AB','H','HR','BB','HBP','SO','SF','SH'):
            if d[m]!=old['official_event_totals'].get(m,0):raise ValueError('Official batting total mismatch '+m)
    lg_bat=C.defaultdict(C.Counter);lg_pitch=C.defaultdict(C.Counter);long=C.defaultdict(C.Counter);lg_long=C.defaultdict(C.Counter)
    for (pid,year),d in bat.items():lg_bat[year].update(d)
    for (pid,year),d in pitch.items():
        role='starter' if d['starts']*2>=d['games'] else 'reliever';d['role']=role;lg_pitch[(year,role)].update({k:d[k] for k in ('outs','ER')})
    for a in appearances:
        if not a['starter']:continue
        key=(a['player_id'],a['season']);credit=long_outing_credit(a['outs'],rules['long_outing']);long[key]['credit']+=credit;long[key]['starts']+=1;lg_long[a['season']]['credit']+=credit;lg_long[a['season']]['starts']+=1
        a['long_outing_raw_credit']=credit
    result=[]
    for (pid,year),d in bat.items():
        f=feature[(pid,year)];n=f['opportunities'];p=league[year]['successes']/league[year]['opportunities'];value=ops(d);base=(value-ops(lg_bat[year]))*d['PA'] if value is not None else None
        points=adjusted_points(f['successes'],n,p,rules['two_strike']['weight'],rules['two_strike']['prior_opportunities'])
        coverage=f['verified_PA']/d['PA'] if d['PA'] else None
        result.append({'player_id':pid,'season':year,'role':'batter','base_raw':base,'OPS':value,'PA':d['PA'],'two_strike':dict(f,league_success_rate=p,raw_bonus=f['successes']*rules['two_strike']['weight'],above_average_shrunk_points=points),'context_raw':points,'coverage':coverage,'sample_eligible':d['PA']>=rules['minimum_batter_PA'] and n>=rules['two_strike']['minimum_opportunities'] and coverage>=rules['minimum_verified_PA_coverage'],'unavailable_components':['risp_rbi_hit']})
    for (pid,year),d in pitch.items():
        role=d['role'];lg=lg_pitch[(year,role)];era=lg['ER']*27/lg['outs'];base=era*d['outs']/27-d['ER'];l=long[(pid,year)];expected=lg_long[year]['credit']/lg_long[year]['starts']
        context=(l['credit']-l['starts']*expected)*l['starts']/(l['starts']+rules['long_outing']['prior_starts']) if role=='starter' and l['starts'] else None
        result.append({'player_id':pid,'season':year,'role':role,'base_raw':base,'outs':d['outs'],'ER':d['ER'],'league_role_ERA':era,'long_outing':dict(l,league_mean_credit_per_start=expected),'context_raw':context,'coverage':1.0,'sample_eligible':d['outs']>=rules['minimum_pitcher_outs'] and role=='starter' and l['starts']>=rules['long_outing']['minimum_starts'],'unavailable_components':['risp_run_prevention']+(['reliever_context_metric'] if role=='reliever' else [])})
    groups=C.defaultdict(list)
    for r in result:
        meta=playerseasons[(r['player_id'],r['season'])];r['name']=meta['season_name'];r['elapsed_years']=meta['elapsed_years'];r['salary_amount']=meta['salary_amount'];r['salary_currency']=meta['salary_currency'];r['final_score']=None;r['ROI']=None;r['tier']=None
        r['status']='experimental_partial_components';r['preview_score']=None
        years=meta['elapsed_years'];r['career_group_candidate']=next((f'{lo}-{hi}' for lo,hi in rules['career_groups_elapsed_years'] if years is not None and lo<=years<=hi),None)
        r['career_group_status']='pending_foreign_player_and_position_classification'
        if r['sample_eligible'] and r['base_raw'] is not None and r['context_raw'] is not None:groups[(r['season'],r['role'])].append(r)
    sensitivity=[]
    for (year,role),group in groups.items():
        if len(group)<2:continue
        bmean=statistics.mean(r['base_raw'] for r in group);bsd=statistics.pstdev(r['base_raw'] for r in group)
        cmean=statistics.mean(r['context_raw'] for r in group);csd=statistics.pstdev(r['context_raw'] for r in group)
        if not bsd or not csd:continue
        for r in group:
            bz=(r['base_raw']-bmean)/bsd;cz=(r['context_raw']-cmean)/csd;r['base_z']=bz;r['context_z']=cz
            r['preview_score']=50+10*(rules['base_weight']*bz+rules['context_weight']*cz)
        rankings={str(w):sorted(group,key=lambda r:-(50+10*((1-w)*r['base_z']+w*r['context_z']))) for w in rules['sensitivity_context_weights']}
        for r in group:
            ranks={w:next(i for i,x in enumerate(order,1) if x['player_id']==r['player_id']) for w,order in rankings.items()}
            sensitivity.append({'player_id':r['player_id'],'name':r['name'],'season':year,'role':role,'ranks':ranks,'rank_range':max(ranks.values())-min(ranks.values())})
    dump(DEST/'player_scores.json',result);dump(DEST/'pitcher_appearances.json',appearances);dump(DEST/'weight_sensitivity.json',sensitivity);dump(DEST/'rules.json',rules)
    summary={'player_role_seasons':len(result),'preview_scored':sum(r['preview_score'] is not None for r in result),'two_strike_by_season':dict(league),'excluded_pa_reasons':dict(excluded),'official_batter_rows':len(bat),'official_pitcher_rows':len(pitch),'final_scores_published':0,'tiers_published':0,'source_hashes':hashes}
    dump(DEST/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False))
    write_report(summary,result,sensitivity)

def write_report(summary,result,sensitivity):
    text=['# 세부 플레이 점수 실험 v1','',
        '정식 순위와 ROI는 아직 발행하지 않았다. 현재 산출한 preview_score는 타자의 2S 이후 출루, 선발의 이닝 소화만 반영한 부분 모델이다. 미검증 득점권 항목을 0점으로 채우거나 가중치를 자동 재분배하지 않았다.','',
        '## 계산 규칙','',
        '- 2S 기회: 투구 전 카운트가 2스트라이크였던 타석. 한 타석에 한 번만 센다. 볼/스트라이크/파울 순서를 처음부터 재구성하며 중간 누락·타자/투수 교체·불일치·제한 경기 등은 제외한다.',
        '- 2S 출루: 안타·홈런·일반 볼넷·사구. 실책·야수선택·자동 고의사구는 성공에서 제외한다.',
        '- 2S 점수: 1.5 × (출루 횟수 − 기회 수 × 같은 시즌 리그 출루율) × 기회 수/(기회 수+50). 기준 출루율은 검증된 2S 타석만으로 계산한다. 50은 실험용 축소 계수다.',
        '- 선발 이닝 소화: 6이닝까지 0점, 이후 아웃당 1점, 7이닝 이상 최대 3점. 6⅔이닝은 2점이다. 동일 시즌 평균 선발 등판 대비 초과 점수를 구한 뒤 등판 수/(등판 수+5)로 보정한다.',
        '- 기본 타자 지표: (OPS − 리그 OPS) × PA. 기본 투수 지표: 역할별 리그 ERA × 아웃 수/27 − 자책점. 모두 실험용 자체 지표이며 WAR나 기대승수로 표시하지 않는다.',
        '- 선발/구원은 등판 중 절반 이상 선발이면 선발로 분류한 초안이다. 구원 상황 점수는 미구현으로 남겼다.',
        '- 미리보기: 같은 시즌·역할의 최소 표본 충족 선수 안에서 기본/상황 지표를 각각 z점수로 바꿔 50+10×(0.8×기본z+0.2×상황z)로 계산한다. 0~100 백분위가 아니며 순수 실력이나 완성된 포지션 순위가 아니다.',
        '- 최소 표본은 타자 PA 100 및 2S 기회 30, 선발 30이닝 및 선발 5회로 임시 설정했다. 선수별 coverage는 검증된 타석 비중이며 누락을 0회 실패로 세지 않는다.','',
        '- 타자 미리보기는 검증 가능한 타석 비중 98% 이상만 산출한다. 고의사구처럼 규칙상 제외한 것으로 확인된 타석은 미확정 타석과 구분한다.',
        '## 결과','',f"- 선수·시즌·역할: {summary['player_role_seasons']}행",f"- 부분 모델 미리보기: {summary['preview_scored']}행",'- 공식 타자 9개 지표 합계와 재대조 완료. 투수 이닝은 1/3 단위 아웃 수로 변환했다.','',
        '## 미완료 항목','',
        '득점권 적시타는 투구 전 주자 상태와 실제 타점 이벤트가 필요하다. 득점권 투수 기여는 볼넷·사구·희생플라이 등을 포함한 득점 변화와 책임 투수 검증이 필요하다. 현재 혼재된 상태 스냅샷만으로 판정하지 않았다.',
        '연차 그룹 가성비는 연봉 표본 부족, 외국인 선수 경력 구분 미확정, 부분 점수인 점 때문에 NULL이다. 시즌 경과 연수는 기록했으며 연차를 경기력 점수에 직접 넣지 않았다.',
        '가중치 10/20/30%별 순위 변화는 weight_sensitivity.json에서 비교할 수 있다. 자체 점수가 OPS·ERA보다 미래 예측력이 높다는 검증은 수행하지 않았다.','',
        '## 재실행','', '`python kbo/tools/build_play_scores.py`','',
        '가중치와 최소 표본은 tools/play_score_rules.json에서 수정한다. 기존 웹앱 순위와 ROI 데이터는 변경하지 않았다.']
    (DEST/'REPORT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')

if __name__=='__main__':main()
