"""Per-player, per-season metric consistency gates, without cancelling game errors."""
import collections as C
from validate_raw_games import OUT,dump
from reconcile_curated_pa import DEST,read,METRICS

def main():
    games={g['game_id']:g for g in read(DEST/'games.json')};bad=C.defaultdict(lambda:C.defaultdict(list))
    for g in read(DEST/'game_comparisons.json'):
        for d in g['batter_differences']:
            bad[(games[g['game_id']]['season'],d['player_id'])][d['metric']].append(g['game_id'])
    result=[]
    for s in read(DEST/'season_batter_comparisons.json'):
        key=(s['season'],s['player_id']);known=not s['player_id'].startswith('unresolved:')
        result.append({'season':s['season'],'player_id':s['player_id'],'name':s['name'],
            'metric_consistency':{m:known and not bad[key][m] for m in METRICS},
            'mismatched_games':{m:ids for m,ids in bad[key].items() if ids},
            'scope':'Consistency with official boxscore batting events only; not independent accuracy or ROI approval'})
    dump(DEST/'batter_metric_eligibility.json',result)
    overview={m:sum(r['metric_consistency'][m] for r in result) for m in METRICS}
    dump(DEST/'metric_eligibility_summary.json',{'player_seasons':len(result),'consistent_player_seasons_by_metric':overview})
    report=DEST/'REPORT.md';text=report.read_text(encoding='utf-8')
    text+='\n## 지표별 사용 판정\n\n'
    text+='batter_metric_eligibility.json은 선수·시즌·지표별로 모든 경기의 공식 기록 일치를 확인한다. 시즌 합계에서 차이가 상쇄되는 경우도 불일치로 판정한다. false인 항목은 원천 기반 시즌 지표로 사용하지 않는다.\n\n'
    text+='투구 누락 5경기를 제외한 수치를 완전한 시즌 성적으로 표시해서는 안 된다. 해당 시즌의 완전한 집계가 필요하면 공식 기록을 별도 출처로 사용해야 한다. 투구별 구종·구속·상황 분석에서는 누락 경기 및 불명확한 상태값을 별도로 제한한다.\n\n'
    text+='| 지표 | 모든 경기 일치 선수·시즌 수 |\n|---|---:|\n'
    for m,n in overview.items():text+=f'| {m} | {n}/{len(result)} |\n'
    report.write_text(text,encoding='utf-8');print(overview)

if __name__=='__main__':main()
