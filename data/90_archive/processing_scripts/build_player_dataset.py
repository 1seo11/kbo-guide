"""Season player dataset with explicit global professional-entry evidence."""
import collections as C, datetime as dt, hashlib, json, re, sqlite3
from validate_raw_games import OUT, dump

DEST=OUT/'player-dataset'
SOURCE=OUT/'player-master'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def year_prefix(text):
    m=re.match(r'^(\d{4}|\d{2})(?=\D|$)',text or '')
    if not m:return None
    n=int(m[1]);return n if len(m[1])==4 else n+(1900 if n>=82 else 2000)

def career_evidence(observation):
    p=observation.get('profile',{});join=year_prefix(p.get('join_info'));draft=year_prefix(p.get('draft'))
    # Draft year is not automatically an entry year (unsigned draftees / delayed entry).
    # Free selections and overseas entries require independent first-pro evidence.
    domestic=bool(re.search(r'(라운드|순위|육성선수|\d차)',p.get('draft') or '')) and bool(re.match(r'^\d{2,4}(?:LG|KT|NC|KIA|SK|SSG|두산|한화|롯데|삼성|넥센|키움|현대|해태|OB|태평양|쌍방울|빙그레)',p.get('join_info') or '',re.I))
    identity=observation.get('identity_status')=='verified_id_name_birth'
    accepted=identity and domestic and join is not None and join==draft
    status='official_profile_entry_and_draft_agree' if accepted else 'identity_review' if not identity else 'entry_draft_conflict' if join!=draft else 'global_first_pro_entry_requires_evidence'
    return {'basis':'first_professional_entry_worldwide','first_pro_join_year':join if accepted else None,
        'status':status,'profile_join_year':join,'draft_year':draft,'join_info_raw':p.get('join_info'),
        'draft_raw':p.get('draft'),'career_raw':p.get('career'),'source_url':observation.get('url'),
        'source_sha256':observation.get('sha256'),'observed_at':observation.get('fetched_at')}

def make_row(s,p,o,teams,scores,metrics,asof):
    career=career_evidence(o);join=career['first_pro_join_year'];year=s['season']
    if join is not None and join>year:career['status']='entry_after_observed_season';career['first_pro_join_year']=join=None
    gaps=[]
    if join is None:gaps.append('first_pro_join_year')
    if s['salary_amount'] is None:gaps.append('season_salary')
    if s['photo_url'] is None:gaps.append('season_photo')
    gaps.extend(['primary_position','contract_category'])
    if p['profile_status']!='verified_id_name_birth':gaps.append('identity')
    prof=o.get('profile',{});identity=p['profile_status']=='verified_id_name_birth'
    return {'player_id':s['player_id'],'season':year,'season_name':s['season_name'],'current_name':p['name'],
        'season_names':s['names'],'provider_id':p['provider_id'],'kbo_id':o.get('candidate_kbo_id') if identity else None,
        'birth':p['birth'] if identity else None,'identity_status':p['profile_status'],
        'teams':teams,'team_history_basis':'game_roster_observation_not_transfer_dates','roles':s['roles'],
        'position_observations':s['positions'],'primary_position':None,'primary_position_status':'needs_defensive_innings_or_registration_evidence',
        'first_pro_join_year':join,'elapsed_years':year-join if join is not None else None,
        'current_elapsed_years':asof.year-join if join is not None else None,'career_evidence':career,
        'photo_url':s['photo_url'],'photo_status':'season_path_in_verified_profile' if s['photo_url'] else 'not_verified',
        'photo_source_url':o.get('url') if s['photo_url'] else None,
        'salary_amount':s['salary_amount'],'salary_currency':s['salary_currency'],'salary_status':s['salary_status'],
        'salary_source_url':s['salary_source_url'],'salary_type':'annual_salary' if s['salary_amount'] is not None else None,
        'contract_category':None,'contract_category_status':'not_verified',
        'profile_salary_observation':{'amount':prof.get('salary_amount'),'currency':prof.get('salary_currency'),
            'season':None,'status':'observed_only_not_season_salary','source_url':o.get('url'),'observed_at':o.get('fetched_at')} if identity else None,
        'official_metrics':metrics,'performance':scores,'ROI':None,'tier':None,'missing_fields':gaps}

def main():
    DEST.mkdir(exist_ok=True);asof=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    players={p['player_id']:p for p in read(SOURCE/'players.json')};obs={p['player_id']:p for p in read(SOURCE/'profile_observations.json')}
    teams=C.defaultdict(list);scores=C.defaultdict(list);metrics=C.defaultdict(dict)
    for r in read(SOURCE/'player_season_teams.json'):teams[(r['player_id'],r['season'])].append(r)
    for r in read(OUT/'play-score-v2/player_scores.json'):
        # Discard old career/salary fields: master evidence governs these fields here.
        scores[(r['player_id'],int(r['season']))].append({k:r[k] for k in ('role','performance_score','performance_percentile','model_status','score_eligible','score_hold_reasons','risp_points','risp_opportunities','risp_successes','two_strike_points','long_outing_points')})
    source_db=sqlite3.connect(f'file:{(SOURCE/"player-master.sqlite3").as_posix()}?mode=ro',uri=True)
    for pid,year,role,payload,source in source_db.execute('SELECT * FROM official_season_metrics'):metrics[(pid,year)][role]={'metrics':json.loads(payload),'source':source}
    rows=[]
    for s in read(SOURCE/'player_seasons.json'):
        key=(s['player_id'],s['season']);rows.append(make_row(s,players[s['player_id']],obs.get(s['player_id'],{}),teams[key],scores[key],metrics[key],asof))
    source_db.close()
    schema='''PRAGMA foreign_keys=ON;
CREATE TABLE player(player_id TEXT PRIMARY KEY, provider_id TEXT UNIQUE NOT NULL, current_name TEXT NOT NULL, birth TEXT, identity_status TEXT NOT NULL);
CREATE TABLE player_season(player_id TEXT NOT NULL REFERENCES player, season INTEGER NOT NULL, season_name TEXT NOT NULL, first_pro_join_year INTEGER, elapsed_years INTEGER, photo_url TEXT, salary_amount INTEGER, salary_currency TEXT, primary_position TEXT, contract_category TEXT, payload_json TEXT NOT NULL, PRIMARY KEY(player_id,season), CHECK(salary_amount IS NULL OR salary_amount>=0), CHECK(elapsed_years IS NULL OR elapsed_years=season-first_pro_join_year));
CREATE TABLE player_season_team(player_id TEXT NOT NULL, season INTEGER NOT NULL, team TEXT NOT NULL, first_observed_game_date TEXT, last_observed_game_date TEXT, observed_games INTEGER NOT NULL, PRIMARY KEY(player_id,season,team), FOREIGN KEY(player_id,season) REFERENCES player_season);
CREATE TABLE player_performance(player_id TEXT NOT NULL, season INTEGER NOT NULL, role TEXT NOT NULL, performance_score REAL, model_status TEXT NOT NULL, payload_json TEXT NOT NULL, PRIMARY KEY(player_id,season,role), FOREIGN KEY(player_id,season) REFERENCES player_season);
CREATE TABLE enrichment_queue(player_id TEXT NOT NULL, season INTEGER NOT NULL, field TEXT NOT NULL, priority INTEGER NOT NULL, PRIMARY KEY(player_id,season,field), FOREIGN KEY(player_id,season) REFERENCES player_season);
CREATE INDEX season_name_idx ON player_season(season,season_name);
CREATE INDEX team_season_idx ON player_season_team(season,team);
'''
    temp=DEST/'players.build.sqlite3'
    if temp.exists():temp.unlink()
    conn=sqlite3.connect(temp);conn.executescript(schema)
    for p in players.values():conn.execute('INSERT INTO player VALUES(?,?,?,?,?)',(p['player_id'],p['provider_id'],p['name'],p['birth'] if p['profile_status']=='verified_id_name_birth' else None,p['profile_status']))
    queue=[]
    for r in rows:
        pid=r['player_id'];year=r['season'];payload=json.dumps(r,ensure_ascii=False)
        conn.execute('INSERT INTO player_season VALUES(?,?,?,?,?,?,?,?,?,?,?)',(pid,year,r['season_name'],r['first_pro_join_year'],r['elapsed_years'],r['photo_url'],r['salary_amount'],r['salary_currency'],None,None,payload))
        for t in r['teams']:conn.execute('INSERT INTO player_season_team VALUES(?,?,?,?,?,?)',(pid,year,t['team'],t['first_observed_game_date'],t['last_observed_game_date'],t['observed_games']))
        for score in r['performance']:conn.execute('INSERT INTO player_performance VALUES(?,?,?,?,?,?)',(pid,year,score['role'],score['performance_score'],score['model_status'],json.dumps(score,ensure_ascii=False)))
        for field in r['missing_fields']:
            priority=1 if field=='identity' else 2 if field in ('season_salary','first_pro_join_year','primary_position','contract_category') else 3
            conn.execute('INSERT INTO enrichment_queue VALUES(?,?,?,?)',(pid,year,field,priority));queue.append({'player_id':pid,'season':year,'name':r['season_name'],'field':field,'priority':priority})
    assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    conn.commit();conn.close();temp.replace(DEST/'players.sqlite3')
    dump(DEST/'player_seasons.json',rows);dump(DEST/'enrichment_queue.json',queue);(DEST/'schema.sql').write_text(schema,encoding='utf-8')
    totals=[]
    for year in (2024,2025,2026):
        group=[r for r in rows if r['season']==year]
        totals.append({'season':year,'players':len(group),'salary_known':sum(r['salary_amount'] is not None for r in group),'photo_known':sum(r['photo_url'] is not None for r in group),'first_pro_join_year_supported':sum(r['first_pro_join_year'] is not None for r in group),'multiple_teams':sum(len(r['teams'])>1 for r in group),'performance_scores':sum(s['performance_score'] is not None for r in group for s in r['performance'])})
    summary={'schema_version':1,'as_of':asof.isoformat(),'players':len(players),'player_seasons':len(rows),'career_basis':'first_professional_entry_worldwide','by_season':totals,'career_evidence_status':dict(C.Counter(career_evidence(o)['status'] for o in obs.values())),'missing_fields':dict(C.Counter(q['field'] for q in queue))}
    dump(DEST/'summary.json',summary)
    paths=[SOURCE/'players.json',SOURCE/'player_seasons.json',SOURCE/'player_season_teams.json',SOURCE/'profile_observations.json',SOURCE/'player-master.sqlite3',OUT/'play-score-v2/player_scores.json']
    dump(DEST/'manifest.json',{'generated_at':asof.isoformat(),'builder_sha256':hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest(),'inputs':{str(p.relative_to(OUT)):hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in paths}})
    print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__':main()
