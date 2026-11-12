"""Build reproducible SQLite staging tables and JSON exports, leaving app data intact."""
import collections as C,datetime as dt,json,sqlite3
from validate_raw_games import OUT,dump
from collect_player_profiles import DEST

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def js(v):return json.dumps(v,ensure_ascii=False)
SCHEMA='''
PRAGMA foreign_keys=ON;
CREATE TABLE player(player_id TEXT PRIMARY KEY, provider_id TEXT UNIQUE NOT NULL, name TEXT NOT NULL, birth TEXT, join_year INTEGER, current_elapsed_years INTEGER, profile_status TEXT NOT NULL, source_url TEXT);
CREATE TABLE profile_observation(player_id TEXT PRIMARY KEY REFERENCES player, observed_at TEXT NOT NULL, payload_json TEXT NOT NULL);
CREATE TABLE player_season(player_id TEXT REFERENCES player, season INTEGER, season_name TEXT NOT NULL, names_json TEXT NOT NULL, roles_json TEXT NOT NULL, positions_json TEXT NOT NULL, join_year INTEGER, elapsed_years INTEGER, photo_url TEXT, salary_amount INTEGER, salary_currency TEXT, salary_status TEXT NOT NULL, salary_source_url TEXT, PRIMARY KEY(player_id,season));
CREATE TABLE player_season_team(player_id TEXT, season INTEGER, team TEXT, first_observed_game_date TEXT, last_observed_game_date TEXT, observed_games INTEGER, PRIMARY KEY(player_id,season,team), FOREIGN KEY(player_id,season) REFERENCES player_season);
CREATE TABLE player_team_game(player_id TEXT REFERENCES player, game_id TEXT, season INTEGER, team TEXT, roles_json TEXT, PRIMARY KEY(player_id,game_id,team));
CREATE TABLE salary_evidence(evidence_id INTEGER PRIMARY KEY, player_id TEXT REFERENCES player, season INTEGER, status TEXT NOT NULL, payload_json TEXT NOT NULL);
CREATE TABLE game_quality(game_id TEXT PRIMARY KEY, pitch_analysis_allowed INTEGER NOT NULL, season_stats_source TEXT NOT NULL, reason TEXT NOT NULL);
CREATE TABLE official_season_metrics(player_id TEXT REFERENCES player, season INTEGER, role TEXT, metrics_json TEXT NOT NULL, source TEXT NOT NULL, PRIMARY KEY(player_id,season,role));
'''

def main():
    DEST.mkdir(exist_ok=True);profiles={p['player_id']:p for p in read(DEST/'profile_observations.json')}
    players=read(OUT/'identity-stage/players.json');season={};teams=C.defaultdict(set);game_roles=C.defaultdict(set);salary_lookup=C.defaultdict(set)
    for line in (OUT/'identity-stage/rosters.jsonl').open(encoding='utf-8'):
        r=json.loads(line);pid=r['player_id'];year=int(r['season']);key=(pid,year);gid=r['game_id']
        s=season.setdefault(key,{'names':set(),'roles':set(),'positions':C.Counter(),'last_game':'','last_name':r['name']})
        s['names'].add(r['name']);s['roles'].add(r['role'])
        if r['source_stats'].get('posName'):s['positions'][r['source_stats']['posName']]+=1
        if gid>=s['last_game']:s['last_game']=gid;s['last_name']=r['name']
        teams[(pid,year,r['team'])].add(gid);game_roles[(pid,gid,year,r['team'])].add(r['role'])
        salary_lookup[(year,r['team'],r['name'])].add(pid)
    salary_rows=[];salary_by_key=C.defaultdict(list)
    for e in read(DEST/'salary_evidence.json'):
        candidates=salary_lookup[(e['season'],e['team'],e['name'])];pid=next(iter(candidates)) if len(candidates)==1 else None
        row=dict(e,player_id=pid,identity_status='unique_season_team_name' if pid else 'unresolved_or_not_in_season_sample')
        salary_rows.append(row)
        if pid:salary_by_key[(pid,e['season'])].append(row)
    temporary=DEST/'player-master.build.sqlite3'
    if temporary.exists():temporary.unlink()
    conn=sqlite3.connect(temporary);conn.executescript(SCHEMA);year_now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).year
    player_rows=[];issues=[]
    for p in players:
        o=profiles.get(p['player_id']);verified=bool(o and o['identity_status']=='verified_id_name_birth');profile=o['profile'] if verified else {}
        birth=profile.get('birth') or (p['births'][0] if len(p['births'])==1 else None);join=profile.get('join_year')
        if join and not 1982<=join<=year_now:issues.append({'player_id':p['player_id'],'issue':'invalid_join_year','value':join});join=None
        name=profile.get('name') or p['names'][-1];status=o['identity_status'] if o else 'profile_unavailable'
        row={'player_id':p['player_id'],'provider_id':p['source_player_id'],'name':name,'birth':birth,'join_year':join,'current_elapsed_years':year_now-join if join else None,'profile_status':status,'source_url':o['url'] if verified else None}
        conn.execute('INSERT INTO player VALUES(?,?,?,?,?,?,?,?)',tuple(row.values()));player_rows.append(row)
        if o:conn.execute('INSERT INTO profile_observation VALUES(?,?,?)',(p['player_id'],o['fetched_at'],js(o)))
        if o and not verified:issues.append({'player_id':p['player_id'],'issue':'profile_identity_not_verified','source_names':p['names'],'source_births':p['births'],'profile_name':o['profile']['name'],'profile_birth':o['profile']['birth'],'source_url':o['url']})
        if len(p['births'])>1:issues.append({'player_id':p['player_id'],'issue':'source_birth_conflict','source_values':p['births'],'profile_value':profile.get('birth'),'resolution':'verified_profile_used_raw_values_retained' if verified else 'unresolved'})
    by_id={p['player_id']:p for p in player_rows};season_rows=[]
    for (pid,year),s in sorted(season.items()):
        p=by_id[pid];o=profiles.get(pid);profile=o['profile'] if o and o['identity_status']=='verified_id_name_birth' else {};join=p['join_year']
        if join and join>year:issues.append({'player_id':pid,'season':year,'issue':'join_year_after_observed_season'});join=None
        evidence=salary_by_key[(pid,year)];distinct={(e['amount'],e['currency']) for e in evidence}
        sal=evidence[0] if len(distinct)==1 else None
        photo=profile.get('photo_url') if profile.get('photo_season')==year else None
        row={'player_id':pid,'season':year,'season_name':s['last_name'],'names':sorted(s['names']),'roles':sorted(s['roles']),'positions':dict(s['positions']),
            'join_year':join,'elapsed_years':year-join if join else None,'photo_url':photo,'salary_amount':sal['amount'] if sal else None,
            'salary_currency':sal['currency'] if sal else None,'salary_status':'season_explicit_official_release' if sal else 'conflict' if evidence else 'not_verified',
            'salary_source_url':sal['source_url'] if sal else None}
        conn.execute('INSERT INTO player_season VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(pid,year,row['season_name'],js(row['names']),js(row['roles']),js(row['positions']),join,row['elapsed_years'],photo,row['salary_amount'],row['salary_currency'],row['salary_status'],row['salary_source_url']));season_rows.append(row)
    team_rows=[]
    for (pid,year,team),ids in sorted(teams.items()):
        first=min(ids)[:8];last=max(ids)[:8];row={'player_id':pid,'season':year,'team':team,'first_observed_game_date':first,'last_observed_game_date':last,'observed_games':len(ids)}
        conn.execute('INSERT INTO player_season_team VALUES(?,?,?,?,?,?)',tuple(row.values()));team_rows.append(row)
    for (pid,gid,year,team),roles in game_roles.items():conn.execute('INSERT INTO player_team_game VALUES(?,?,?,?,?)',(pid,gid,year,team,js(sorted(roles))))
    for n,e in enumerate(salary_rows,1):conn.execute('INSERT INTO salary_evidence VALUES(?,?,?,?,?)',(n,e['player_id'],e['season'],e['identity_status'],js(e)))
    comparisons=read(OUT/'curated-pa-v2/game_comparisons.json');bad={g['game_id'] for g in comparisons if g['pitch_count_differences']};policy=[]
    for g in comparisons:
        row={'game_id':g['game_id'],'pitch_analysis_allowed':g['game_id'] not in bad,'season_stats_source':'KBO official boxscore','reason':'incomplete_pitch_source' if g['game_id'] in bad else 'pitch_counts_reconciled; field-level checks still required'}
        conn.execute('INSERT INTO game_quality VALUES(?,?,?,?)',tuple(row.values()));policy.append(row)
    for r in read(OUT/'curated-pa-v2/official_pitcher_season_totals.json'):
        conn.execute('INSERT INTO official_season_metrics VALUES(?,?,?,?,?)',(r['player_id'],int(r['season']),'pitcher',js(r['metrics']),r['source']))
    for r in read(OUT/'curated-pa-v2/season_batter_comparisons.json'):
        if r['player_id'].startswith('unresolved:'):raise ValueError('Unlinked official hitter season')
        conn.execute('INSERT INTO official_season_metrics VALUES(?,?,?,?,?)',(r['player_id'],int(r['season']),'batter',js(r['official_event_totals']),'KBO official inning batting events; nine selected metrics'))
    if conn.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Foreign key failure')
    if conn.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('SQLite integrity failure')
    conn.commit();conn.close();temporary.replace(DEST/'player-master.sqlite3')
    (DEST/'schema.sql').write_text(SCHEMA,encoding='utf-8')
    for name,data in [('players',player_rows),('player_seasons',season_rows),('player_season_teams',team_rows),('salary_evidence_linked',salary_rows),('game_analysis_policy',policy),('review_issues',issues)]:dump(DEST/(name+'.json'),data)
    multi=C.Counter((r['player_id'],r['season']) for r in team_rows)
    summary={'players':len(player_rows),'player_seasons':len(season_rows),'season_team_rows':len(team_rows),'multiple_team_player_seasons':sum(v>1 for v in multi.values()),
        'verified_profiles':sum(p['profile_status']=='verified_id_name_birth' for p in player_rows),'join_year_known':sum(p['join_year'] is not None for p in player_rows),
        'season_photos':sum(s['photo_url'] is not None for s in season_rows),'season_salaries':sum(s['salary_amount'] is not None for s in season_rows),
        'unassigned_salary_evidence':sum(e['player_id'] is None for e in salary_rows),'restricted_games':sorted(bad),'review_issues':len(issues)}
    dump(DEST/'summary.json',summary);print(js(summary))
    report=['# 시즌별 선수정보 구축','',f"선수 {len(player_rows)}명, 선수·시즌 {len(season_rows)}행, 시즌별 소속팀 {len(team_rows)}행을 SQLite와 JSON으로 저장했다.",'',
        f"- KBO 프로필 신원 확인: {summary['verified_profiles']}명",
        f"- 프로필 신원 추가 확인: {len(player_rows)-summary['verified_profiles']}명 (review_issues.json 및 profile_observations.json)",
        f"- 입단년도 확인: {summary['join_year_known']}명",
        f"- 시즌 사진 URL: {summary['season_photos']}건",
        f"- 시즌 명시 공식 연봉: {summary['season_salaries']}건",
        f"- 같은 시즌 여러 팀 관측: {summary['multiple_team_player_seasons']}명·시즌",'',
        '## 저장 규칙','',
        'player는 고유 ID와 기본 신원, player_season은 해당 시즌 이름·역할·포지션 관측·연봉·입단년도·연차를 저장한다. 선수명은 현재 프로필 이름으로 과거 시즌을 덮어쓰지 않는다.',
        'player_season_team과 player_team_game은 경기 명단으로 확인한 소속 이력이다. 최초·최종 관측일은 정확한 이적일/등록일을 뜻하지 않는다. 포지션 빈도는 명단 관측 횟수이며 수비 이닝이나 주 포지션 확정값이 아니다.',
        '연차는 입단 이후 경과 연수로 계산한다. 시즌 연차=시즌-입단년도, 현재 연차=조회 연도-입단년도다. 입단 첫해는 0이며 군복무/해외 기간을 차감하지 않는다. 현재 연차는 이 산출물을 다시 생성할 때 갱신된다.',
        '현재 KBO 프로필 연봉은 profile_observation에 금액·통화·원문과 함께 저장하지만 시즌 미확정 상태다. 과거 시즌 연봉으로 복사하지 않는다. 입단 계약금과 연봉은 별도 항목이다. 확인되지 않은 연봉·과거 사진은 NULL이다.',
        '사진 URL은 프로필에 실제 제공된 주소만 저장하고 경로에 표시된 시즌에만 연결한다. 과거 연도 경로를 추측해 만들지 않았다.',
        'LG 공식 발표의 2024·2025 연봉 표 50건을 수집했다. 같은 시즌·팀·이름이 유일하게 연결된 건만 반영하고 표본 밖 선수는 근거 자료에 남겼다.',
        '## 원천데이터 사용 정책','',
        '5경기는 game_quality에서 투구별 분석을 제한한다. 시즌 성적은 official_season_metrics의 공식 기록을 사용해 해당 경기를 누락시키지 않는다. 타자 9개 지표 및 투수 7개 지표만 준비됐으며 ERA/WAR/전체 ROI 입력이 완성된 것은 아니다.',
        '기존 웹앱 DB와 ROI 파일은 변경하지 않았다. player-master.sqlite3는 재생성 가능한 준비용 DB다. 웹앱 연결 전 연봉 수집 범위 확대와 포지션별 산식 검증이 필요하다.','',
        '## 재실행','', '`python kbo/tools/collect_player_profiles.py --fetch`', '`python kbo/tools/collect_salary_evidence.py`','`python kbo/tools/build_player_master.py`']
    (DEST/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')

if __name__=='__main__':main()
