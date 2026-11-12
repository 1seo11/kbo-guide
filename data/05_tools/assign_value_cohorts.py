"""Assign season-specific value cohorts without guessing contract categories."""
import csv
from pathlib import Path

DATA=Path(__file__).resolve().parents[1]
def cohort(category,status,years):
    if status!='verified':return '', 'contract_category_not_verified'
    if category=='foreign':return 'foreign','assigned'
    if category=='asia_quota':return 'asia_quota','assigned'
    if category!='domestic':return '', 'contract_category_not_verified'
    if years is None or str(years)=='':return '', 'career_years_missing'
    n=int(years)
    if n<0:raise ValueError('Negative career years')
    band='0-2' if n<=2 else '3-5' if n<=5 else '6-8' if n<=8 else '9+'
    return 'domestic_'+band,'assigned'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    temp=p.with_suffix('.tmp.csv')
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    temp.replace(p)
def main():
    players=read(DATA/'02_players/player_seasons.csv');lookup={}
    for r in players:
        r.setdefault('contract_category_source_url','')
        group,status=cohort(r['contract_category'],r['contract_category_status'],r['elapsed_years'])
        r.update(value_cohort=group,value_cohort_status=status)
        lookup[(r['player_id'],r['season'])]=r
    write(DATA/'02_players/player_seasons.csv',players)
    for name in ('performance_inputs.csv','performance_scores.csv'):
        p=DATA/'04_scores'/name;rows=read(p)
        for r in rows:
            player=lookup[(r['player_id'],r['season'])]
            for k in ('contract_category','contract_category_status','contract_category_source_url','value_cohort','value_cohort_status'):r[k]=player[k]
            position=player['primary_position']
            r['value_comparison_key']='|'.join((r['season'],r['role'],position,r['value_cohort'])) if position and r['value_cohort'] else ''
        write(p,rows)
    write(DATA/'04_scores/value_cohort_policy.csv',[
        {'contract_category':'domestic','grouping':'elapsed_year_bands','career_bands':'0-2|3-5|6-8|9+','verified_status_required':'verified'},
        {'contract_category':'foreign','grouping':'foreign_only','career_bands':'not_used','verified_status_required':'verified'},
        {'contract_category':'asia_quota','grouping':'asia_quota_only','career_bands':'not_used','verified_status_required':'verified'}])
    print('Updated',len(players),'player-season cohorts; unverified categories remain unassigned')
if __name__=='__main__':main()
