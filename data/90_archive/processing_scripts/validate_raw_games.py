"""Read-only PBP audit; source CSVs are never modified. Python standard library only."""
import argparse
import collections as C
import csv
import datetime as dt
import hashlib
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'kbo' / 'data-audit'
URL = 'https://www.koreabaseball.com/ws/Schedule.asmx/GetMonthSchedule'
SERIES = {'regular': '0,9,6', 'preseason': '1', 'postseason': '3,4,5,7'}
TEAMS = {'LG':'LG','KT':'KT','NC':'NC','KIA':'HT','SSG':'SK','삼성':'SS','두산':'OB','한화':'HH','롯데':'LT','키움':'WO'}
HEADER = ['gameId','이닝','필드상황','투수','타자','구수','구종','구속','타격결과']

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def fetch(as_of):
    for year in (2024, 2025, 2026):
        for month in range(3, 12):
            if (year, month) > (as_of.year, as_of.month):
                continue
            for kind, series in SERIES.items():
                path = OUT / 'official-cache' / f'{year}-{month:02}-{kind}.json'
                if path.exists():
                    continue
                params = dict(leId='1', srIdList=series, seasonId=str(year), gameMonth=f'{month:02}')
                request = urllib.request.Request(URL, data=urllib.parse.urlencode(params).encode(), headers={
                    'Referer':'https://www.koreabaseball.com/Schedule/Schedule.aspx',
                    'X-Requested-With':'XMLHttpRequest', 'User-Agent':'Mozilla/5.0'})
                try:
                    with urllib.request.urlopen(request, timeout=25) as response:
                        data = json.loads(response.read().decode('utf-8-sig'))
                    if not isinstance(data.get('rows'), list):
                        raise ValueError('Missing rows in official response')
                    dump(path, {'url': URL, 'params': params, 'fetched_at':dt.datetime.now(dt.timezone.utc).isoformat(), 'data':data})
                    print('cached', path.name, flush=True)
                except Exception as exc:
                    print('FETCH FAILED', path.name, str(exc), flush=True)
                time.sleep(.15)

def official_index():
    index = C.defaultdict(list)
    cancellations = C.defaultdict(list)
    coverage = set()
    for path in sorted((OUT / 'official-cache').glob('*.json')):
        saved = json.loads(path.read_text(encoding='utf-8'))
        year, month, kind = path.stem.split('-')
        coverage.add((year, month, kind))
        for row in saved['data']['rows']:
            for cell in row['row']:
                # Bare &section is a URL parameter, not the legacy HTML entity &sect.
                text = (cell.get('Text') or '').replace('&amp;', '&')
                day = re.search(r'class="dayNum">(\d+)<', text)
                date = f'{year}{month}{int(day[1]):02}' if day else ''
                for href, body in re.findall(r"<a href='([^']+)'[^>]*>(.*?)</a>", text, re.S):
                    query = urllib.parse.parse_qs(urllib.parse.urlsplit(href).query)
                    gid = query.get('gameId', [''])[0]
                    if not gid:
                        continue
                    score = re.search(r'<b>\s*(\d+)\s*:\s*(\d+)\s*</b>', body)
                    actual_kind = 'allstar' if gid[8:12] in {'WEEA','EAWE'} else kind
                    item = {'kind':actual_kind, 'game_id':gid, 'date':query.get('gameDate',[date])[0],
                            'completed':bool(score and 'REVIEW' in href), 'source':path.name,
                            'url':'https://www.koreabaseball.com'+href,
                            'score':score.group(0) if score else None}
                    index[(year, gid)].append(item)
                for body in re.findall(r"<li class=['\"]rainCancel['\"]>(.*?)</li>", text, re.S):
                    plain = re.sub('<[^>]+>', '', body).strip()
                    match = re.match(r'(\S+)\s*:\s*(\S+)', plain)
                    if match and match[1] in TEAMS and match[2] in TEAMS:
                        cancellations[(year,date,TEAMS[match[1]],TEAMS[match[2]])].append({'kind':kind,'text':plain,'source':path.name})
    return index, cancellations, coverage

def audit(path, index, cancellations, coverage, as_of):
    season = path.name[:4]
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    games = C.defaultdict(list)
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError(f'{path.name}: unexpected header {reader.fieldnames}')
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'{path.name}:{line}: invalid CSV width')
            games[row['gameId']].append((line,row))
    results=[]
    issues=[]
    counts=C.Counter()
    def issue(gid, line, rule, detail):
        counts[rule]+=1
        issues.append({'season':season,'game_id':gid,'source_line':line,'rule':rule,'detail':detail})
    for gid, records in games.items():
        match=re.fullmatch(r'(\d{4})(\d{4})([A-Z]{2})([A-Z]{2})(\d)(\d{4})',gid)
        status='unmatched'; kind='unknown'; official=None
        if not match:
            issue(gid,records[0][0],'invalid_game_id','Expected 17-character game ID')
        else:
            prefix, md, away, home, game_no, tail=match.groups()
            if tail != season:
                issue(gid,records[0][0],'season_suffix_mismatch',tail)
            # Synthetic prefixes are preserved. Match month/day/teams/game number to actual official IDs.
            candidate=season+md+away+home+game_no
            candidates=index.get((season,gid[:13]),[]) or index.get((season,candidate),[])
            if len(candidates)==1:
                official=candidates[0]; kind=official['kind']
                status='official_completed' if official['completed'] else 'official_not_completed'
            elif len(candidates)>1:
                status='ambiguous_official_match'
            elif cancellations.get((season,season+md,away,home)):
                status='official_cancelled_date_pair'
                kind='/'.join(sorted({x['kind'] for x in cancellations[(season,season+md,away,home)]}))
            if gid=='66661001SKKT02024' and status=='unmatched':
                kind='tiebreaker'
                status='confirmed_by_kbo_article'
            if prefix != season:
                issue(gid,records[0][0],'synthetic_year_prefix',prefix+'; do not parse as calendar year')
            try:
                date=dt.datetime.strptime(season+md,'%Y%m%d').date()
                if date>as_of: issue(gid,records[0][0],'future_game_date',date.isoformat())
            except ValueError:
                issue(gid,records[0][0],'invalid_month_day',md)
        seen={}; previous=None; half_max=-1; segments=C.Counter(); last_segment=None
        game_counts=C.Counter(); innings=set()
        for line,row in records:
            for key,value in row.items():
                if not value.strip() or value.strip().lower() in {'nan','null','none'}:
                    issue(gid,line,'missing_value',key)
                if '\ufffd' in value: issue(gid,line,'replacement_character',key)
            signature=tuple(row[k] for k in HEADER)
            if signature in seen:
                issue(gid,line,'identical_row_candidate',f'first_line={seen[signature]}; identical values do not prove duplicate pitch')
                game_counts['identical_row_candidates']+=1
            else: seen[signature]=line
            inn=re.fullmatch(r'(\d+)회(초|말)',row['이닝'])
            pitch=re.fullmatch(r'(\d+)구',row['구수'])
            field=re.match(r'([012])사(?:\s|$)',row['필드상황'])
            if not inn: issue(gid,line,'invalid_inning',row['이닝'])
            else:
                half=int(inn[1])*2+(inn[2]=='말'); innings.add(half)
                if half<half_max: issue(gid,line,'inning_order_regression',row['이닝'])
                half_max=max(half_max,half)
            if not field: issue(gid,line,'invalid_out_state',row['필드상황'])
            if not pitch or int(pitch[1])<1: issue(gid,line,'invalid_pitch_number',row['구수'])
            try:
                speed=float(row['구속'])
                if not 40<=speed<=180: issue(gid,line,'speed_review',row['구속'])
            except ValueError: issue(gid,line,'speed_unavailable',row['구속'])
            segment=(row['이닝'],row['타자'])
            # A new contiguous batter block, or pitch-number reset, is evidence for an additional PA candidate.
            reset=previous and segment==last_segment and pitch and pitch[1]=='1' and previous['구수']!='1구'
            if segment!=last_segment or reset: segments[segment]+=1
            if previous and segment==last_segment and pitch:
                prev=re.fullmatch(r'(\d+)구',previous['구수'])
                if prev and int(pitch[1])>int(prev[1])+1:
                    issue(gid,line,'pitch_number_gap',previous['구수']+' -> '+row['구수'])
                    game_counts['pitch_number_gaps']+=1
            last_segment=segment; previous=row
        collisions=sum(v>1 for v in segments.values())
        if collisions: issue(gid,records[0][0],'legacy_pa_key_collision',f'{collisions} inning+batter keys contain multiple PA candidates')
        if records[0][1]['이닝']!='1회초': issue(gid,records[0][0],'nonstandard_start',records[0][1]['이닝'])
        if len(records)<150: issue(gid,records[0][0],'short_game_review',str(len(records)))
        if status!='official_completed': issue(gid,records[0][0],'schedule_review',status)
        results.append({'season':season,'game_id':gid,'rows':len(records),'first_line':records[0][0],
            'last_line':records[-1][0], 'first_inning':records[0][1]['이닝'],'last_inning':records[-1][1]['이닝'],
            'schedule_status':status,'competition':kind,'official_game_id':official['game_id'] if official else None,
            'official_url':official['url'] if official else ('https://www.koreabaseball.com/medianews/news/breakingnews/View.aspx?bdSe=58166' if kind=='tiebreaker' else None),'legacy_pa_collision_keys':collisions,
            'identical_row_candidates':game_counts['identical_row_candidates'],'pitch_number_gaps':game_counts['pitch_number_gaps']})
    matched={r['official_game_id'] for r in results if r['official_game_id']}
    missing=[v for (year,gid),items in index.items() if year==season and gid not in matched for v in items
             if v['kind']=='regular' and v['completed'] and v['date']<=as_of.strftime('%Y%m%d')]
    summary={'file':path.name,'sha256':sha,'rows':sum(len(v) for v in games.values()),'games':len(games),
        'competition_counts':dict(C.Counter(r['competition'] for r in results)),
        'schedule_status_counts':dict(C.Counter(r['schedule_status'] for r in results)),
        'issue_counts':dict(counts),'missing_official_regular_games':missing,
        'schedule_cache_months':sorted('-'.join(c) for c in coverage if c[0]==season)}
    summary['groups']=[{'competition':kind,'status':status,'games':sum(r['competition']==kind and r['schedule_status']==status for r in results),
                       'rows':sum(r['rows'] for r in results if r['competition']==kind and r['schedule_status']==status)}
                      for kind,status in sorted({(r['competition'],r['schedule_status']) for r in results})]
    return summary, results, issues

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--fetch-official',action='store_true')
    parser.add_argument('--as-of',default='2026-10-16')
    args=parser.parse_args(); as_of=dt.date.fromisoformat(args.as_of)
    OUT.mkdir(parents=True,exist_ok=True)
    if args.fetch_official: fetch(as_of)
    index,cancellations,coverage=official_index()
    summaries=[]; games=[]; issues=[]
    for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
        summary, gs, errs=audit(path,index,cancellations,coverage,as_of)
        summaries.append(summary); games.extend(gs); issues.extend(errs)
        print(json.dumps(summary,ensure_ascii=False),flush=True)
    dump(OUT/'summary.json',{'as_of':args.as_of,'official_endpoint':URL,'files':summaries})
    dump(OUT/'games.json',games)
    with (OUT/'issues.jsonl').open('w',encoding='utf-8') as f:
        for issue in issues: f.write(json.dumps(issue,ensure_ascii=False)+'\n')
    lines=['# 원천 경기 검증 결과',f'\n검증 기준일: {args.as_of} (한국 시간). 원본 수정 없음.','\n## 경기 대조',
           '\n| 시즌 | 구분 | 공식 상태 | 경기 수 | 투구 행 수 |','|---|---|---|---:|---:|']
    for s in summaries:
        for g in s['groups']: lines.append(f"| {s['file'][:4]} | {g['competition']} | {g['status']} | {g['games']} | {g['rows']:,} |")
    lines+=['\n## 판정과 처리 원칙',
        '- 공식 일정에 존재하는 경기라는 확인은 투구 전체가 완전하다는 확인이 아니다.',
        '- regular + official_completed만 정규시즌 집계 후보이다. 개별 투구 이상과 타석 복원을 검증한 후 ROI에 사용한다.',
        '- preseason, postseason, allstar, tiebreaker는 별도 대회로 보존한다. 정규시즌과 자동 합산하지 않는다.',
        '- official_cancelled_date_pair는 공식 일정의 같은 날짜·원정팀·홈팀 취소 항목과 일치한다. 취소 항목에는 경기 번호가 없으므로 더블헤더에서는 추가 확인이 필요하다.',
        '- 66661001SKKT02024는 KBO 게재 경기 기사로 2024-10-01 5위 결정전임을 확인했다. 월별 일정 ID 일치로 처리하지 않았다.',
        '- 동일 행은 실제 반복 투구와 구별되지 않을 수 있어 중복 후보이며 자동 삭제하지 않는다.',
        '- 구수 도약은 투구 누락·카운트 기록 정책·수집 방식 검토 대상이다. 이 수치가 확정 누락 투구 수는 아니다.',
        '- 40~180 밖 구속은 검토용 범위다. 특히 0은 미측정 가능성을 조사하고 실제 0km/h로 평균내지 않는다.',
        '- legacy_pa_key_collision은 동일 이닝·타자가 여러 연속 블록/구수 초기화에 나타난 경기 수다. 기존 노트북 타석 키의 충돌 가능성을 뜻한다.',
        '\n## 검출 건수','\n| 검사 | 2024 | 2025 | 2026 |','|---|---:|---:|---:|']
    for rule in sorted({k for s in summaries for k in s['issue_counts']}):
        lines.append('| '+rule+' | '+' | '.join(str(s['issue_counts'].get(rule,0)) for s in summaries)+' |')
    lines+=['\n## 공식 정규시즌 경기 누락 검사']
    for s in summaries:
        lines.append(f"- {s['file'][:4]}: 캐시된 공식 일정 대비 미매칭 정규시즌 완료 경기 {len(s['missing_official_regular_games'])}개.")
    lines+=['\n## 범위와 재실행',
        '- 2024·2025년 3~11월, 2026년 3~10월의 정규·시범·포스트시즌 공개 일정 응답을 보존했다. 정규 일정 응답 안의 올스타 팀 코드는 별도 분류했다.',
        '- 공식 일정 조회 실패/빠진 캐시가 있으면 완전성 결론을 내리면 안 된다. summary.json의 schedule_cache_months로 범위를 확인한다.',
        '- 원천에 경기 결과·득점·공식 투구 고유 ID가 없어 경기별 공식 투구수/타석수 대조와 최종 타석 종료 검증은 별도 단계로 남는다.',
        '- scripts: python kbo/tools/validate_raw_games.py (캐시로 재검사). --fetch-official은 없는 캐시만 추가한다. 최신 기록 정정 대조 시 새 캐시 수집 정책이 필요하다.',
        '- summary.json: 파일 해시와 집계. games.json: 경기별 판정. issues.jsonl: 원본 CSV 행 번호를 포함한 상세 목록. official-cache: 요청 인자·시각·원문 응답.',
        '\n공식 일정: https://www.koreabaseball.com/Schedule/Schedule.aspx',
        '\n5위 결정전 근거: https://www.koreabaseball.com/medianews/news/breakingnews/View.aspx?bdSe=58166']
    (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__': main()
