"""Apply current-profile evidence only to its collected season, retaining conflicts."""
import argparse,hashlib
from assign_value_cohorts import DATA,read,write

def apply(players,evidence,season):
    lookup={(p['player_id'],p['season']):p for p in players};audit=[]
    for e in evidence:
        if e['season']!=str(season):raise ValueError('Evidence season mismatch')
        p=lookup[(e['player_id'],str(season))]
        item=dict(e);item.update(previous_amount=p['salary_amount'],previous_currency=p['salary_currency'],previous_type=p['salary_type'],application_status='held')
        if e['status']=='verified_current_profile_snapshot':
            if p['salary_amount'] and (p['salary_amount']!=e['salary_amount'] or p['salary_currency']!=e['salary_currency']):
                item['application_status']='conflict_existing_retained'
            elif p['salary_amount']:
                item['application_status']='corroborated_existing'
            else:
                p.update(salary_amount=e['salary_amount'],salary_currency=e['salary_currency'],salary_type='annual_salary',salary_status='current_season_profile_snapshot',salary_source_url=e['source_url'])
                item['application_status']='filled_current_season'
        audit.append(item)
    return audit

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--season',type=int,required=True);args=ap.parse_args()
    path=DATA/'02_players/player_seasons.csv';players=read(path);before=[dict(p) for p in players]
    evidence=read(DATA/f'02_players/profile_salary_evidence_{args.season}.csv')
    assert len(evidence)==sum(p['season']==str(args.season) for p in players)
    assert len({(e['player_id'],e['season']) for e in evidence})==len(evidence)
    for e in evidence:
        if e['source_file']:assert hashlib.sha256((DATA/e['source_file']).read_bytes()).hexdigest()==e['source_sha256']
    audit=apply(players,evidence,args.season)
    backup=DATA/f'02_players/player_seasons.before_profile_salary_{args.season}.csv'
    if not backup.exists():write(backup,before)
    for old,new in zip(before,players):
        if new['season']!=str(args.season):assert old==new
    write(path,players);write(DATA/f'02_players/profile_salary_application_{args.season}.csv',audit)
    # Original first-run conflicts remain visible on idempotent reruns.
    write(DATA/f'02_players/profile_salary_review_{args.season}.csv',[e for e in audit if e['application_status'] in ('held','conflict_existing_retained')])
    lookup={(p['player_id'],p['season']):p for p in players}
    for name in ('performance_inputs.csv','performance_scores.csv'):
        target=DATA/'04_scores'/name;rows=read(target)
        for r in rows:
            p=lookup[(r['player_id'],r['season'])]
            for key in ('salary_amount','salary_currency'):r[key]=p[key]
        write(target,rows)
    summary=[]
    for season in sorted({p['season'] for p in players}):
        group=[p for p in players if p['season']==season]
        summary.append(dict(season=season,player_seasons=len(group),salary_known=sum(bool(p['salary_amount']) for p in group),**{c:sum(p['contract_category']==c for p in group) for c in ('domestic','foreign','asia_quota')},category_unverified=sum(not p['contract_category'] for p in group)))
    write(DATA/'02_players/contract_enrichment_summary.csv',summary)
    from collections import Counter
    print(Counter(e['application_status'] for e in audit));print(summary)
if __name__=='__main__':main()
