"""Check season isolation, source integrity, identity and current-year coverage."""
import argparse,hashlib,collections
from assign_value_cohorts import DATA,read,write
from collect_current_profile_salaries import money,field

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--season',type=int,required=True);args=ap.parse_args();year=str(args.season)
    players=read(DATA/'02_players/player_seasons.csv');lookup={(p['player_id'],p['season']):p for p in players}
    before=read(DATA/f'02_players/player_seasons.before_profile_salary_{year}.csv')
    mutable={'salary_amount','salary_currency','salary_type','salary_status','salary_source_url'}
    assert len(lookup)==len(before)==len(players)
    for old in before:
        new=lookup[(old['player_id'],old['season'])]
        for key in old:
            if old['season']!=year or key not in mutable:assert old[key]==new[key],(key,old['player_id'])
    evidence=read(DATA/f'02_players/profile_salary_evidence_{year}.csv')
    for e in evidence:
        payload=(DATA/e['source_file']).read_bytes();source=payload.decode('utf-8-sig')
        assert hashlib.sha256(payload).hexdigest()==e['source_sha256']
        assert field(source,'lblSalary')==e['salary_raw']
        assert money(e['salary_raw'])==(e['salary_amount'],e['salary_currency'])
        assert e['collected_at'].startswith(year+'-')
        if e['status']=='verified_current_profile_snapshot':
            p=lookup[(e['player_id'],year)]
            assert p['kbo_id']==e['kbo_id'] and p['birth']==e['profile_birth']
    current=[p for p in players if p['season']==year]
    results=[dict(check='historical_seasons_and_non_salary_fields_preserved',count=len(before),status='passed'),dict(check='source_hash_raw_amount_and_identity',count=len(evidence),status='passed'),dict(check='current_salary_available',count=sum(bool(p['salary_amount']) for p in current),status='measured'),dict(check='current_salary_missing',count=sum(not p['salary_amount'] for p in current),status='review_required'),dict(check='current_career_year_missing',count=sum(not p['elapsed_years'] for p in current),status='review_required')]
    results[-1].update(check='domestic_career_year_missing',count=sum(p['contract_category']=='domestic' and not p['elapsed_years'] for p in current))
    write(DATA/f'02_players/profile_salary_validation_{year}.csv',results)
    print(results)
if __name__=='__main__':main()
