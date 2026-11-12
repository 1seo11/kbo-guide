"""Reconcile published experimental components to their per-play evidence."""
import collections as C, hashlib, json, math
from integrate_situation_scores import DEST, OUT, read, lines, above_average
from validate_raw_games import dump

def main():
    summary=read(OUT/'risp-validation/summary.json')
    assert summary['processed_games']==2160 and not summary['missing_games']
    events={}
    for e in lines(OUT/'risp-validation/events.jsonl'):
        assert e['event_id'] not in events, 'Duplicate event'
        events[e['event_id']]=e
    counts=C.defaultdict(C.Counter);seen=set()
    for a in lines(DEST/'context_contributions.jsonl'):
        key=(a['player_id'],a['season'],a['role']);unique=(a['event_id'],a['role'])
        assert unique not in seen;seen.add(unique)
        e=events[a['event_id']];batter=a['role']=='batter'
        assert e['risp'] and e['batter_eligible' if batter else 'pitcher_eligible']
        assert a['player_id']==e['batter_player_id' if batter else 'event_pitcher_id']
        assert a['success']==e['rbi_hit_success' if batter else 'crisis_success']
        assert 0<=a['baseline_probability']<=1
        counts[key]['n']+=1;counts[key]['success']+=a['success'];counts[key]['expected']+=a['baseline_probability']
    scores=read(DEST/'player_scores.json');keys=set();scored=0
    rules=read(DEST/'rules.json')
    for r in scores:
        key=(r['player_id'],r['season'],r['role']);assert key not in keys;keys.add(key)
        c=counts[key];assert r['risp_opportunities']==c['n'] and r['risp_successes']==c['success']
        assert math.isclose(r['risp_expected_successes'],c['expected'],abs_tol=1e-9)
        model=rules['risp_rbi_hit' if r['role']=='batter' else 'risp_run_prevention']
        expected=above_average(c['n'],c['success'],c['expected'],model['weight'],model['prior_opportunities'])
        assert (r['risp_points'] is None and expected is None) or (expected is not None and math.isclose(r['risp_points'],expected,abs_tol=1e-9))
        assert r['ROI'] is None and r['tier'] is None
        if r['performance_score'] is not None:
            scored+=1;assert r['score_eligible'] and not r['score_hold_reasons']
            assert .95<=r['context_PA_coverage']<=1 and r['risp_opportunities']>=20
            assert 0<=r['performance_percentile']<=100
            assert math.isclose(r['performance_score'],50+10*(rules['base_weight']*r['base_z']+rules['context_weight']*r['context_z']))
    assert scored==read(DEST/'summary.json')['scored_player_role_seasons']
    sensitivity=read(DEST/'weight_sensitivity.json')
    movements=C.defaultdict(list)
    for r in sensitivity:movements[(r['season'],r['role'])].append(r['max_movement'])
    report=DEST/'REPORT.md'
    text=report.read_text(encoding='utf-8').split('\n## 재검산 결과')[0]
    text+='\n## 재검산 결과\n\n타석별 근거 → 기회·성공 횟수 → 기대 성공 → 상황 점수 → 최종 실험 점수의 연결을 재집계했다. 중복 집계와 제외 타석 혼입, 결측 처리 및 ROI·티어 미발행을 검사했다.\n\n| 시즌 | 역할 | 점수 산출 선수 | 상황 비중 10~30% 변경 시 최대 순위 이동 |\n|---|---|---:|---:|\n'
    for (year,role),values in sorted(movements.items()):text+=f'| {year} | {role} | {len(values)} | {max(values)} |\n'
    text+='\n가중치 변경에 따른 순위 변동은 민감도이며, 예측력이나 정식 티어의 타당성을 입증하지 않는다.\n'
    report.write_text(text,encoding='utf-8')
    inputs=[OUT/'risp-validation/events.jsonl',OUT/'risp-validation/summary.json',OUT/'play-score-prototype/player_scores.json',OUT/'curated-pa-v2/official_pitcher_season_totals.json']
    result={'status':'passed','games':2160,'PA_events':len(events),'contributions':len(seen),'player_role_seasons':len(keys),'scored':scored,
        'input_sha256':{str(p.relative_to(OUT)):hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in inputs},
        'artifact_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.iterdir() if p.is_file() and p.name!='validation.json'}}
    dump(DEST/'validation.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='artifact_sha256'}))

if __name__=='__main__':main()
