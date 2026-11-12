"""Validate season identity, history, nullable fields and score joins."""
import collections as C, json, sqlite3
from build_player_dataset import DEST, SOURCE, OUT, read
from validate_raw_games import dump

def main():
    rows=read(DEST/'player_seasons.json');keys=set();scores=set()
    expected={(r['player_id'],int(r['season']),r['role']) for r in read(OUT/'play-score-v2/player_scores.json')}
    originals={(r['player_id'],r['season']):r for r in read(SOURCE/'player_seasons.json')}
    for r in rows:
        key=(r['player_id'],r['season']);assert key not in keys;keys.add(key)
        assert key in originals and r['season_name']==originals[key]['season_name']
        assert r['teams'] and len({t['team'] for t in r['teams']})==len(r['teams'])
        for t in r['teams']:assert (t['player_id'],t['season'])==key and t['first_observed_game_date']<=t['last_observed_game_date']
        join=r['first_pro_join_year']
        if join is None:assert r['elapsed_years'] is None and r['current_elapsed_years'] is None
        else:
            assert r['elapsed_years']==r['season']-join>=0
            assert r['career_evidence']['status']=='official_profile_entry_and_draft_agree'
        assert r['career_evidence']['basis']=='first_professional_entry_worldwide'
        if r['salary_amount'] is not None:
            assert r['salary_source_url'] and r['salary_currency'] and r['salary_type']=='annual_salary'
            assert r['salary_amount']==originals[key]['salary_amount']
        if r['photo_url']:assert '/'+str(r['season'])+'/' in r['photo_url']
        if r['identity_status']!='verified_id_name_birth':assert r['kbo_id'] is None and r['birth'] is None and join is None
        for s in r['performance']:
            sk=(*key,s['role']);assert sk not in scores and sk in expected;scores.add(sk)
        assert r['ROI'] is None and r['tier'] is None
    assert keys==set(originals) and scores==expected
    conn=sqlite3.connect(f'file:{(DEST/"players.sqlite3").as_posix()}?mode=ro',uri=True)
    assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert conn.execute('SELECT count(*) FROM player_season').fetchone()[0]==len(rows)
    by_key={(r['player_id'],r['season']):r for r in rows}
    for pid,year,payload in conn.execute('SELECT player_id,season,payload_json FROM player_season'):assert json.loads(payload)==by_key[(pid,year)]
    conn.close()
    result={'status':'passed','player_seasons':len(keys),'linked_score_rows':len(scores),'retained_multiple_team_seasons':sum(len(r['teams'])>1 for r in rows),'first_pro_entry_unknown_seasons':sum(r['first_pro_join_year'] is None for r in rows)}
    dump(DEST/'validation.json',result);print(json.dumps(result))

if __name__=='__main__':main()
