"""Apply official club salaries only on unique season/team/name identity."""
from assign_value_cohorts import DATA,read,write
def main():
    players=read(DATA/'02_players/player_seasons.csv');evidence=read(DATA/'02_players/club_salary_updates.csv');changes=[];conflicts=[]
    for e in evidence:
        candidates=[p for p in players if p['season']==e['season'] and e['team'] in p['teams'].split('|') and e['name'] in (p['season_name'],p['current_name']) and p['identity_status']=='verified_id_name_birth']
        e['player_id']=candidates[0]['player_id'] if len(candidates)==1 else '';e['identity_status']='unique_season_team_name' if len(candidates)==1 else 'unmatched_or_ambiguous'
        if len(candidates)!=1:continue
        p=candidates[0]
        if p['salary_amount'] and (p['salary_amount']!=e['salary_amount'] or p['salary_currency']!=e['salary_currency']):
            conflicts.append({'player_id':p['player_id'],'season':p['season'],'existing_amount':p['salary_amount'],'new_amount':e['salary_amount'],'source_url':e['source_url']});continue
        if not p['salary_amount']:changes.append((p['player_id'],p['season']))
        p.update(salary_amount=e['salary_amount'],salary_currency=e['salary_currency'],salary_type='annual_salary',salary_status='season_explicit_official_release',salary_source_url=e['source_url'])
    write(DATA/'02_players/club_salary_updates.csv',evidence);write(DATA/'02_players/player_seasons.csv',players)
    summary=[]
    for season in sorted({p['season'] for p in players}):
        group=[p for p in players if p['season']==season]
        summary.append(dict(season=season,player_seasons=len(group),salary_known=sum(bool(p['salary_amount']) for p in group),**{category:sum(p['contract_category']==category for p in group) for category in ['domestic','foreign','asia_quota']},category_unverified=sum(not p['contract_category'] for p in group)))
    write(DATA/'02_players/contract_enrichment_summary.csv',summary)
    lookup={(p['player_id'],p['season']):p for p in players}
    for name in ['performance_inputs.csv','performance_scores.csv']:
        path=DATA/'04_scores'/name;rows=read(path)
        for r in rows:
            p=lookup[(r['player_id'],r['season'])]
            for k in ['salary_amount','salary_currency']:r[k]=p[k]
        write(path,rows)
    import csv
    with (DATA/'02_players/club_salary_conflicts.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['player_id','season','existing_amount','new_amount','source_url']);w.writeheader();w.writerows(conflicts)
    print('Added salaries',len(changes),'known',sum(bool(p['salary_amount']) for p in players),'conflicts',len(conflicts),'unmatched',sum(not e['player_id'] for e in evidence))
if __name__=='__main__':main()
