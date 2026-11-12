"""Validate experimental output invariants and summarize sensitivity for review."""
import collections as C,hashlib,json
from build_play_scores import DEST,read,lines
from validate_raw_games import dump

def main():
    scores=read(DEST/'player_scores.json');ids=set();groups=C.Counter();coverage=[]
    for r in scores:
        key=(r['player_id'],r['season'],r['role'])
        if key in ids:raise ValueError('Duplicate player-season-role')
        ids.add(key)
        if any(r[k] is not None for k in ('final_score','ROI','tier')):raise ValueError('Incomplete model published')
        if r['coverage'] is not None and not 0<=r['coverage']<=1:raise ValueError('Invalid coverage')
        if r['preview_score'] is not None:
            if not r['sample_eligible'] or r['context_raw'] is None:raise ValueError('Ineligible preview')
            groups[(r['season'],r['role'])]+=1
            if r['role']=='batter':coverage.append(r['coverage'])
    seen=set();counter=C.defaultdict(C.Counter)
    for r in lines(DEST/'two_strike_audit.jsonl'):
        if r['pa_id'] in seen:raise ValueError('PA counted more than once')
        seen.add(r['pa_id'])
        if r['two_strike_opportunity']:
            if r['exclusion']:raise ValueError('Excluded PA counted as opportunity')
            counter[r['season']]['opportunities']+=1;counter[r['season']]['successes']+=r['success']
    summary=read(DEST/'summary.json')
    if dict(counter)!=summary['two_strike_by_season']:raise ValueError('League baseline does not reproduce')
    sensitivity=read(DEST/'weight_sensitivity.json');movement=C.defaultdict(list)
    for r in sensitivity:movement[(r['season'],r['role'])].append(r['rank_range'])
    stats=[{'season':year,'role':role,'preview_players':n,'max_rank_movement':max(movement[(year,role)]),'players_moving_10_or_more':sum(v>=10 for v in movement[(year,role)])} for (year,role),n in sorted(groups.items())]
    report=DEST/'REPORT.md';text=report.read_text(encoding='utf-8').split('\n## 결과 검증 상세')[0]
    text+='\n## 결과 검증 상세\n\n| 시즌 | 역할 | 미리보기 선수 | 가중치 변경 최대 순위 이동 | 10계단 이상 이동 선수 |\n|---|---|---:|---:|---:|\n'
    for s in stats:text+=f"| {s['season']} | {s['role']} | {s['preview_players']} | {s['max_rank_movement']} | {s['players_moving_10_or_more']} |\n"
    text+='\n타석 ID 중복, 기회 수·출루 수 재집계, 타석 검증 비율, 미완성 지표의 정식 점수·ROI·티어 미발행을 검사했다.\n'
    report.write_text(text,encoding='utf-8')
    result={'checked_player_role_seasons':len(ids),'audited_PA':len(seen),'preview_groups':stats,'minimum_batter_preview_coverage':min(coverage),'status':'passed',
        'artifact_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.iterdir() if p.is_file() and p.name!='validation.json'}}
    dump(DEST/'validation.json',result);print(json.dumps({k:v for k,v in result.items() if k!='artifact_sha256'},ensure_ascii=False))

if __name__=='__main__':main()
