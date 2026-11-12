"""Combine validated RISP components with two-strike and long-outing components."""
import collections as C,hashlib,json,statistics
from pathlib import Path
from validate_raw_games import OUT,dump

DEST=OUT/'play-score-v2'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):
    with p.open(encoding='utf-8') as f:
        for line in f:yield json.loads(line)
def stratum(e,role):
    b=e['before']['bases'];mask=sum((1<<i) for i,v in enumerate(b) if v)
    return e['season'],role,e['before']['outs'],mask
def above_average(n,success,expected,weight,prior):return weight*(success-expected)*n/(n+prior) if n else None

def main():
    DEST.mkdir(exist_ok=True);rules=read(Path(__file__).with_name('play_score_rules_v2.json'))
    summary=read(OUT/'risp-validation/summary.json')
    if summary['processed_games']!=summary['expected_games'] or summary['missing_games']:raise ValueError('Full-game validation required before season scoring')
    base=read(OUT/'play-score-prototype/player_scores.json');lookup={(r['player_id'],r['season'],r['role']):r for r in base};role={(r['player_id'],r['season']):r['role'] for r in base if r['role']!='batter'}
    official_pa={(r['player_id'],r['season']):r['metrics']['PA'] for r in read(OUT/'curated-pa-v2/official_pitcher_season_totals.json')}
    totals=C.defaultdict(C.Counter);pools=C.defaultdict(C.Counter);counts=C.defaultdict(C.Counter);observed=[]
    for e in lines(OUT/'risp-validation/events.jsonl'):
        for kind,pid,eligible,success in [('batter',e['batter_player_id'],e['batter_eligible'],e['rbi_hit_success']),('pitcher',e['event_pitcher_id'],e['pitcher_eligible'],e['crisis_success'])]:
            r='batter' if kind=='batter' else role.get((pid,e['season']))
            if r is None:continue
            key=(pid,e['season'],r);c=counts[key];c['observed_PA']+=1
            policy_excluded='고의' in e['source_result_text'] and e['state_valid'] and e['outcome_verified']
            c['verified_context_PA']+=bool(eligible or policy_excluded)
            if e['risp']:c['observed_RISP']+=1
            if not eligible or not e['risp']:continue
            if success is None:raise ValueError('Eligible RISP event missing result')
            sk=stratum(e,r);totals[sk]['n']+=1;totals[sk]['success']+=success;pools[(e['season'],r)]['n']+=1;pools[(e['season'],r)]['success']+=success
            observed.append((key,sk,int(success),e['event_id']))
    audits=[]
    for key,sk,success,event_id in observed:
        source=totals[sk] if totals[sk]['n']>=rules['minimum_baseline_stratum'] else pools[sk[:2]]
        expected=source['success']/source['n'];c=counts[key];c['n']+=1;c['success']+=success;c['expected']+=expected
        audits.append({'event_id':event_id,'player_id':key[0],'season':key[1],'role':key[2],'stratum':list(sk),'success':success,'baseline_probability':expected,'baseline_samples':source['n'],'pooled_fallback':source is not totals[sk]})
    output=[]
    for old in base:
        pid=old['player_id'];year=old['season'];r=old['role'];key=(pid,year,r);c=counts[key]
        model=rules['risp_rbi_hit' if r=='batter' else 'risp_run_prevention'];n=c['n'];points=above_average(n,c['success'],c['expected'],model['weight'],model['prior_opportunities'])
        pa=old.get('PA') if r=='batter' else official_pa[(pid,year)];coverage=c['verified_context_PA']/pa if pa else None
        covered=coverage is not None and rules['minimum_situation_PA_coverage']<=coverage<=1
        min_base=old['sample_eligible'] if r in ('batter','starter') else old['outs']>=rules['minimum_pitcher_outs']
        previous=old['context_raw'] if r in ('batter','starter') else 0
        ready=covered and n>=model['minimum_opportunities'] and min_base and old['base_raw'] is not None and previous is not None and points is not None
        row={'player_id':pid,'name':old['name'],'season':year,'role':r,'base_raw':old['base_raw'],
            'two_strike_points':old['context_raw'] if r=='batter' else None,'long_outing_points':old['context_raw'] if r=='starter' else None,
            'risp_points':points,'risp_opportunities':n,'risp_successes':c['success'],'risp_expected_successes':c['expected'],
            'context_PA_coverage':coverage,'source_PA':pa,'verified_context_PA':c['verified_context_PA'],'context_raw':previous+points if previous is not None and points is not None else None,
            'score_eligible':bool(ready),'performance_score':None,'performance_percentile':None,'ROI':None,'tier':None,
            'elapsed_years':old['elapsed_years'],'salary_amount':old['salary_amount'],'salary_currency':old['salary_currency'],
            'model_status':'experimental_v2','ROI_status':'salary_and_career_position_cohort_validation_required'}
        reasons=[]
        if not covered:reasons.append('insufficient_or_inconsistent_context_coverage')
        if n<model['minimum_opportunities']:reasons.append('insufficient_RISP_opportunities')
        if not min_base:reasons.append('insufficient_base_or_other_context_sample')
        if old['base_raw'] is None or previous is None:reasons.append('missing_applicable_component')
        row['score_hold_reasons']=reasons;output.append(row)
    groups=C.defaultdict(list)
    for r in output:
        if r['score_eligible']:groups[(r['season'],r['role'])].append(r)
    sensitivity=[]
    for key,group in groups.items():
        if len(group)<2:continue
        bm=statistics.mean(r['base_raw'] for r in group);bs=statistics.pstdev(r['base_raw'] for r in group);cm=statistics.mean(r['context_raw'] for r in group);cs=statistics.pstdev(r['context_raw'] for r in group)
        if not bs or not cs:continue
        for r in group:
            r['base_z']=(r['base_raw']-bm)/bs;r['context_z']=(r['context_raw']-cm)/cs
            r['performance_score']=50+10*(rules['base_weight']*r['base_z']+rules['context_weight']*r['context_z'])
        for r in group:
            lower=sum(x['performance_score']<r['performance_score'] for x in group);equal=sum(x['performance_score']==r['performance_score'] for x in group)
            r['performance_percentile']=100*(lower+.5*equal)/len(group)
        rankings={w:sorted(group,key=lambda r:-((1-w)*r['base_z']+w*r['context_z'])) for w in rules['sensitivity_context_weights']}
        for r in group:
            rank={str(w):next(i for i,x in enumerate(order,1) if x['player_id']==r['player_id']) for w,order in rankings.items()}
            sensitivity.append({'player_id':r['player_id'],'season':r['season'],'role':r['role'],'name':r['name'],'ranks':rank,'max_movement':max(rank.values())-min(rank.values())})
    dump(DEST/'player_scores.json',output);dump(DEST/'weight_sensitivity.json',sensitivity);dump(DEST/'rules.json',rules)
    with (DEST/'context_contributions.jsonl').open('w',encoding='utf-8') as f:
        for a in audits:f.write(json.dumps(a,ensure_ascii=False)+'\n')
    baseline=[{'season':k[0],'role':k[1],'outs':k[2],'runner_mask':k[3],**dict(v)} for k,v in sorted(totals.items())]
    dump(DEST/'baselines.json',baseline)
    quality={'games_validated':summary['processed_games'],'scored_player_role_seasons':sum(r['performance_score'] is not None for r in output),'held_player_role_seasons':sum(r['performance_score'] is None for r in output),
        'scored_by_season_role':dict(C.Counter(r['season']+'_'+r['role'] for r in output if r['performance_score'] is not None)),
        'RISP_batter_events':sum(1 for a in audits if a['role']=='batter'),'RISP_pitcher_events':sum(1 for a in audits if a['role']!='batter'),'public_ROI_tiers':0}
    dump(DEST/'summary.json',quality);print(json.dumps(quality,ensure_ascii=False));write_report(summary,quality,output,sensitivity)

def write_report(validation,quality,scores,sensitivity):
    report=['# 득점권 플레이 점수 v2','',
        '득점권 적시타와 투수 위기 억제를 원문 이벤트 및 공식 기록으로 검증해 상황 점수에 추가했다. 정식 웹앱 순위는 변경하지 않았다.','',
        '## 판정과 검증','',
        '- 득점권은 타석을 끝낸 투구 직전 2루 또는 3루에 주자가 있는 상태다. 직전 이벤트 상태를 사용하며 결과 후 스냅샷을 투구 전 상태로 간주하지 않는다.',
        '- 적시타는 공식 안타 결과와 타점 1 이상이 함께 확인된 타석이다. 타석당 성공 1회로 센다. 홈인 이벤트와 실책·폭투 등을 구분하고 선수별 경기 타점 합계를 공식 박스스코어와 대조한다.',
        '- 누적 타점 스냅샷은 갱신이 늦는 사례가 있어 단독 근거로 사용하지 않는다. 복원되지 않은 타점은 공식 경기 합계에서 유일하게 결정될 때만 잔여값으로 연결한다.',
        '- 위기 억제 성공은 해당 플레이에서 아웃을 늘리고 실점이 없는 경우다. 볼넷·사구·안타·실책은 성공으로 세지 않는다. 수비 실책 플레이와 고의사구는 투수 평가에서 제외한다.',
        '- 투수는 같은 타석의 투구 담당자가 하나이고 경기별 PA/AB/H/HR/BB+HBP/SO/투구 수가 공식 기록과 일치할 때 귀속을 인정한다. 타석 중 투수 교체 등 불명확한 경우 제외한다.',
        '- 이 점수는 당시 위기를 상대했던 투수의 플레이 기여다. 승계주자의 공식 실점·자책점 귀속을 변경하는 지표가 아니다. ERA 기반 기본점수는 공식 자책점으로 계산한다.',
        '- 최종 팀 득점, 선수별 공식 타점, 투수별 7개 지표 및 타석별 공식 결과를 대조한다. 원천 누락 5경기는 계속 상황 점수에서 제외한다.','',
        '## 계산식','',
        '`득점권 적시타 점수 = 2.0 × (성공 횟수 − 기대 성공 횟수) × N/(N+50)`','',
        '`위기 억제 점수 = 1.5 × (성공 횟수 − 기대 성공 횟수) × N/(N+50)`','',
        '기대 성공은 같은 시즌·역할·아웃 수·주자 배치의 검증된 타석으로 계산한다. 해당 조건 표본이 20개 미만이면 시즌·역할 평균으로 대체한다. 모든 계수는 실험용이며 미래 예측력 검증을 의미하지 않는다.',
        '타자는 기존 2S 점수+적시타 점수, 선발은 이닝 소화 점수+위기 억제 점수, 구원은 위기 억제 점수를 상황 점수로 사용한다. 역할별 기본·상황 지표를 각각 표준화해 80:20으로 결합한다.',
        '타자와 선발의 기존 최소 표본 조건에 더해 득점권 기회 20회 및 상황 검증 비율 95% 이상이 필요하다. 구원은 최소 30이닝·득점권 20회·검증 비율 95% 기준이다. 결측을 0점으로 채우지 않는다.','',
        '## 결과','',f"- 전체 검증 경기: {quality['games_validated']}",f"- 검증된 득점권 타자 기회: {quality['RISP_batter_events']}",f"- 검증된 득점권 투수 기회: {quality['RISP_pitcher_events']}",f"- v2 경기 기여 점수 산출: {quality['scored_player_role_seasons']}개 선수·시즌·역할",f"- 표본/검증 미충족 보류: {quality['held_player_role_seasons']}행",'',
        '공식 기록과의 일치는 검증 근거이며 모든 플레이의 독립적인 영상 확인을 의미하지 않는다. 데이터가 부족한 선수의 순위를 억지로 채우지 않았다. 성능 점수는 역할 내 비교이며 수비 기여를 포함한 WAR가 아니다.','',
        '## ROI·티어 연결 상태','',
        '경기 기여 점수와 기존 연봉·연차 필드는 player_scores.json에서 연결했다. 그러나 확인된 연봉이 일부 LG 선수 중심이고 외국인 계약군·주 포지션 분류가 미확정이므로 공개 가성비 티어는 보류했다. 같은 연차·포지션 그룹의 연봉 커버리지와 표본 수를 확보한 뒤 적용해야 한다.',
        '## 재실행','', '`python kbo/tools/collect_situation_relays.py`','`python kbo/tools/validate_risp_events.py`','`python kbo/tools/integrate_situation_scores.py`']
    (DEST/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')

if __name__=='__main__':main()
