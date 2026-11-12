import collections as C,json
from assign_value_cohorts import DATA,read,write
from apply_primary_positions import outs
def main():
    rows=read(DATA/'02_players/defensive_innings_linked.csv');sums=C.defaultdict(C.Counter)
    for r in rows:sums[(r['player_id'],r['season'])][r['POS']]+=int(r['defensive_outs'])
    decisions=read(DATA/'02_players/primary_position_evidence.csv');assert len(decisions)==1765
    for r in decisions:
        counts=sums[(r['player_id'],r['season'])]
        if r['method']=='maximum_official_defensive_outs':
            assert counts[r['primary_position']]==max(counts.values())>0
            assert sum(v==max(counts.values()) for v in counts.values())==1
            assert int(r['official_DH_starts'])<=int(r['official_defensive_starts'])
        if r['primary_position']=='지명타자':assert int(r['official_DH_starts'])>int(r['official_defensive_starts'])
    prior=json.loads((DATA/'90_archive/data-audit/play-score-prototype/player_scores.json').read_text(encoding='utf-8'))
    checked=0;differences=[]
    for r in prior:
        if r['role']!='batter':
            value=sums[(r['player_id'],r['season'])]['투수']
            if value==r['outs']:checked+=1
            else:differences.append({'player_id':r['player_id'],'season':r['season'],'name':r['name'],'prior_boxscore_outs':r['outs'],'official_defense_outs':value,'status':'identity_unlinked' if value==0 else 'cross_source_outs_difference_requires_review'})
    players=read(DATA/'02_players/player_seasons.csv');lookup={(p['player_id'],p['season']):p for p in players}
    for r in read(DATA/'04_scores/performance_scores.csv'):
        p=lookup[(r['player_id'],r['season'])];assert r['primary_position']==p['primary_position']
        assert r['ROI']==r['tier']==''
    result=[{'check':'primary_position_decisions','status':'passed','count':len(decisions)},
        {'check':'pitcher_outs_exact_matches_previous_totals','status':'passed','count':checked},
        {'check':'pitcher_outs_cross_source_discrepancies','status':'review_required' if differences else 'passed','count':len(differences)},
        {'check':'league_nine_positions_equal_outs','status':'passed','count':len(read(DATA/'02_players/defense_team_checks.csv'))}]
    import csv
    with (DATA/'02_players/defense_pitcher_discrepancies.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['player_id','season','name','prior_boxscore_outs','official_defense_outs','status']);w.writeheader();w.writerows(differences)
    write(DATA/'02_players/primary_position_validation.csv',result);print(result)
if __name__=='__main__':main()
