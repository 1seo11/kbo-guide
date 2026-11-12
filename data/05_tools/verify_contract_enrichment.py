import collections as C,hashlib
from assign_value_cohorts import DATA,read,write,cohort
def main():
    rows=read(DATA/'02_players/player_seasons.csv');before=read(DATA/'02_players/player_seasons.before_contracts.csv');original={(r['player_id'],r['season']):r for r in before};queue=[]
    assert len(rows)==len(original)==1765
    evidence=read(DATA/'02_players/contract_salary_evidence.csv');known={(e['player_id'],e['season'],e['salary_amount'],e['salary_currency']) for e in evidence if e['player_id']}
    extra=DATA/'02_players/contract_supplement_evidence.csv'
    if extra.exists():known.update((e['player_id'],e['season'],e['salary_amount'],e['salary_currency']) for e in read(extra) if e['salary_amount'])
    club=DATA/'02_players/club_salary_updates.csv'
    if club.exists():known.update((e['player_id'],e['season'],e['salary_amount'],e['salary_currency']) for e in read(club) if e.get('player_id'))
    for profile in (DATA/'02_players').glob('profile_salary_evidence_*.csv'):
        known.update((e['player_id'],e['season'],e['salary_amount'],e['salary_currency']) for e in read(profile) if e['status']=='verified_current_profile_snapshot')
    cats=read(DATA/'02_players/contract_classification_evidence.csv');categorykeys={(e['player_id'],e['season'],e['category']) for e in cats}
    for e in evidence:
        assert int(e['salary_amount'])>0
        assert hashlib.sha256((DATA/e['source_file']).read_bytes()).hexdigest()==e['source_sha256']
    for r in rows:
        key=(r['player_id'],r['season']);old=original[key]
        for k in ['player_id','season_name','birth','photo_local_path','display_photo_local_path','first_pro_join_year','elapsed_years']:assert r[k]==old[k]
        if r['salary_amount'] and r['salary_amount']!=old['salary_amount']:assert (*key,r['salary_amount'],r['salary_currency']) in known
        if r['contract_category_status']=='verified':assert (*key,r['contract_category']) in categorykeys
        expected,status=cohort(r['contract_category'],r['contract_category_status'],r['elapsed_years']);assert (expected,status)==(r['value_cohort'],r['value_cohort_status'])
        if r['contract_category']=='asia_quota':assert r['season']=='2026' and r['value_cohort']=='asia_quota'
        fields=[]
        if not r['first_pro_join_year']:fields.append('first_pro_join_year')
        if not r['salary_amount']:fields.append('season_salary')
        if not r['photo_local_path']:fields.append('season_photo')
        if not r['primary_position']:fields.append('primary_position')
        if r['contract_category_status']!='verified':fields.append('contract_category')
        if r['identity_status']!='verified_id_name_birth':fields.append('identity')
        for field in fields:queue.append({'player_id':r['player_id'],'season':r['season'],'name':r['season_name'],'field':field,'priority':1 if field=='identity' else 3 if field=='season_photo' else 2})
    lookup={(r['player_id'],r['season']):r for r in rows}
    for r in read(DATA/'04_scores/performance_scores.csv'):
        p=lookup[(r['player_id'],r['season'])]
        for k in ['contract_category','value_cohort','salary_amount','salary_currency']:assert r[k]==p[k]
        assert not r['ROI'] and not r['tier']
    write(DATA/'02_players/enrichment_queue.csv',queue)
    write(DATA/'02_players/contract_enrichment_validation.csv',[
        {'check':'season_identity_and_photos_preserved','status':'passed','count':len(rows)},
        {'check':'official_salary_evidence','status':'passed','count':len(evidence)},
        {'check':'known_season_salaries','status':'passed','count':sum(bool(r['salary_amount']) for r in rows)},
        {'check':'verified_contract_categories','status':'passed','count':sum(r['contract_category_status']=='verified' for r in rows)}])
    print('PASS; salaries',sum(bool(r['salary_amount']) for r in rows),'contract groups',sum(r['contract_category_status']=='verified' for r in rows),'unmatched evidence',sum(not e['player_id'] for e in evidence))
if __name__=='__main__':main()
