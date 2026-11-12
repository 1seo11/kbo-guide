"""Conservative ordered PA reconstruction and official boxscore reconciliation.
No source edits; unresolved segments remain explicitly unresolved.
"""
import argparse, collections as C, concurrent.futures, csv, datetime as dt, hashlib, html, json, re, time
import urllib.request, urllib.parse
from pathlib import Path
from validate_raw_games import ROOT, OUT, dump

ENDPOINT='https://www.koreabaseball.com/ws/Schedule.asmx/GetBoxScoreScroll'
CACHE=OUT/'boxscore-cache'
DEST=OUT/'pa-validation'

def fetch_one(game):
    gid=game['official_game_id']; path=CACHE/(gid+'.json')
    if path.exists(): return True
    params=dict(leId='1',srId='0',seasonId=game['season'],gameId=gid)
    for attempt in range(2):
        try:
            req=urllib.request.Request(ENDPOINT,data=urllib.parse.urlencode(params).encode(),headers={
                'Referer':'https://www.koreabaseball.com/Schedule/GameCenter/ReviewNew.aspx',
                'X-Requested-With':'XMLHttpRequest','User-Agent':'Mozilla/5.0'})
            with urllib.request.urlopen(req,timeout=25) as response:
                data=json.loads(response.read().decode('utf-8-sig'))
            if str(data.get('code'))!='100' or len(data.get('arrPitcher',[]))!=2:
                raise ValueError('Incomplete boxscore response')
            dump(path,dict(url=ENDPOINT,params=params,fetched_at=dt.datetime.now(dt.timezone.utc).isoformat(),data=data))
            time.sleep(.1)
            return True
        except Exception as e:
            if attempt: return f'{gid}: {e}'
            time.sleep(1)

def clean(text): return html.unescape(re.sub('<[^>]+>','',str(text))).strip()

def box_outcome(text):
    if text=='사구':return 'HBP'
    if text in {'4구','고4'}:return 'BB'
    if '삼진' in text or text in {'스낫','스낫출'}:return 'SO'
    if '타방' in text:return 'CI'
    if text.endswith(('희실','희선')):return 'SF' if text.startswith(('좌','중','우')) else 'SH'
    for suffix,outcome in [('희비','SF'),('희번','SH'),('홈','HR'),('3','3B'),('2','2B'),('안','1B')]:
        if text.endswith(suffix):return outcome
    if text.endswith(('실','선')):return 'REACH_OTHER'
    if text.endswith(('땅','비','파','직','병','번','삼중')):return 'OUT'
    return None

def official_batting_events(data):
    events=C.defaultdict(list); members=C.defaultdict(set)
    for side,obj in enumerate(data['arrHitter']):
        names=json.loads(obj['table1'])['rows']; table=json.loads(obj['table2'])
        headers=[clean(c['Text']) for c in table['headers'][0]['row']]
        if len(names)!=len(table['rows']):raise ValueError('Hitter table row mismatch')
        for name_row,event_row in zip(names,table['rows']):
            name=clean(name_row['row'][-1]['Text']);members[name].add(side)
            if len(headers)!=len(event_row['row']):raise ValueError('Hitter inning width mismatch')
            for inning,cell in zip(headers,event_row['row']):
                if not inning.isdigit():continue
                key=(f'{inning}회'+('초' if side==0 else '말'),name)
                for text in re.split(r'<br\s*/?>\s*/?\s*',cell['Text']):
                    text=clean(text).lstrip('/').strip()
                    if text:events[key].append({'text':text,'outcome':box_outcome(text)})
    return events,members

def enrich(segments,data):
    events,members=official_batting_events(data);groups=C.defaultdict(list)
    for s in segments:
        s['reconstructed_outcome']=s['outcome'];s['outcome_source']='raw_pitch_sequence'
        groups[(s['inning'],s['batter'])].append(s)
    for key,group in groups.items():
        official=events.get(key,[])
        if len(group)==len(official):
            for s,event in zip(group,official):
                s['official_batting_text']=event['text']
                if (s['outcome']=='UNRESOLVED' or (s['outcome']=='BB' and event['outcome']=='HBP')) and event['outcome']:
                    s['outcome']=event['outcome'];s['outcome_source']='official_inning_batter_order'
                elif event['outcome'] and event['outcome']!=s['outcome'] and {event['outcome'],s['outcome']}!={'OUT','REACH_OTHER'}:
                    s['flags'].append('official_batting_outcome_conflict')
        elif not official and key[1] in members:
            for s in group:
                if s['outcome']=='UNRESOLVED':
                    s['outcome']='INCOMPLETE_NO_PA';s['outcome_source']='official_no_pa_in_inning'
        else:
            for s in group:s['flags'].append('official_pa_count_ambiguous')
    missing=[]
    for key,items in events.items():
        group=groups.get(key,[])
        if len(items)>len(group):
            missing.append({'inning':key[0],'batter':key[1],'official_events':items,
                'observed_segment_count':len(group),'unrepresented_event_count':len(items)-len(group),
                'reason':'no_pitch_event_or_missing_source_or_name_mismatch; pitcher and order not inferred'})
    return missing

def correct_inning(rows,data,gid):
    _,members=official_batting_events(data); corrections=[];derived=[]
    for line,row in rows:
        row=dict(row)
        if re.fullmatch(r'\d+회',row['이닝']) and len(members.get(row['타자'],set()))==1:
            side=next(iter(members[row['타자']]))
            old=row['이닝'];row['이닝']+=('초' if side==0 else '말')
            corrections.append({'game_id':gid,'source_line':line,'field':'이닝','original':old,'derived':row['이닝'],
                'evidence':'official boxscore unique batter team side','batter':row['타자']})
        derived.append((line,row))
    return derived,corrections

def official_pitchers(data):
    records=[]
    for side, obj in enumerate(data['arrPitcher']):
        table=json.loads(obj['table'])
        headers=[clean(c['Text']) for c in table['headers'][0]['row']]
        for row in table['rows']:
            values=[clean(c['Text']) for c in row['row']]
            d=dict(zip(headers,values))
            records.append({'side':side,'name':d['선수명'],'pitches':int(d['투구수']),
                'PA':int(d['타자']),'AB':int(d['타수']),'H':int(d['피안타']),
                'HR':int(d['홈런']),'BB_HBP':int(d['4사구']),'SO':int(d['삼진'])})
    return records

def terminal(text, balls, strikes, reliable):
    if '타격방해' in text:return 'CI',balls,strikes
    if '몸에' in text or '사구' in text: return 'HBP',balls,strikes
    if '고의' in text or '볼넷' in text or '4구' in text: return 'BB',balls,strikes
    if '삼진' in text or '낫아웃' in text.replace(' ',''): return 'SO',balls,strikes
    if text=='볼':
        balls+=1
        return ('BB' if balls==4 and reliable else None),balls,strikes
    if text in {'스트라이크','헛스윙','번트헛스윙','번트 헛스윙'}:
        strikes+=1
        return ('SO' if strikes==3 and reliable else None),balls,strikes
    if '파울' in text and '아웃' not in text:
        if '번트' in text and strikes==2 and reliable: return 'SO',balls,strikes+1
        return None,balls,min(2,strikes+1)
    for key, result in [('홈런','HR'),('3루타','3B'),('2루타','2B'),('1루타','1B'),('내야안타','1B'),('번트안타','1B'),('희생플라이','SF'),('희생번트','SH')]:
        if key in text: return result,balls,strikes
    if any(k in text for k in ['출루','실책','야수선택']): return 'REACH_OTHER',balls,strikes
    if '아웃' in text or '병살' in text: return 'OUT',balls,strikes
    return None,balls,strikes

def reconstruct(gid, rows):
    segments=[]; current=[]; balls=0; strikes=0; reliable=True; flags=set(); prev=None
    def finish(outcome,reason):
        nonlocal current,balls,strikes,reliable,flags
        if not current:return
        first=current[0]; last=current[-1]
        segments.append({'pa_id':f'{gid}:{len(segments)+1:03}', 'game_id':gid,
            'inning':first[1]['이닝'],'batter':last[1]['타자'],'pitchers':list(dict.fromkeys(r['투수'] for _,r in current)),
            'final_pitcher':last[1]['투수'],'first_line':first[0],'last_line':last[0],
            'source_lines':[line for line,_ in current], 'pitch_rows':len(current),
            'outcome':outcome or 'UNRESOLVED','end_reason':reason,'flags':sorted(flags),
            'last_text':last[1]['타격결과']})
        current=[]; balls=0;strikes=0;reliable=True;flags=set()
    for line,row in rows:
        pm=re.fullmatch(r'(\d+)구',row['구수']); n=int(pm[1]) if pm else None
        if current and prev:
            old=re.fullmatch(r'(\d+)구',prev['구수']); pn=int(old[1]) if old else None
            if row['이닝']!=prev['이닝']:
                finish(None,'inning_changed_without_terminal')
            elif n==1 and pn and pn>=1:
                finish(None,'pitch_reset_without_terminal')
            elif row['타자']!=prev['타자']:
                # Pinch hitter may inherit count. Preserve segment only when pitch sequence continues.
                if pn and n==pn+1: flags.add('batter_changed_mid_count')
                else: finish(None,'batter_changed_without_terminal')
        if not current:
            if n!=1: flags.add('starts_after_first_pitch');reliable=False
        elif prev:
            old=re.fullmatch(r'(\d+)구',prev['구수']); pn=int(old[1]) if old else None
            if n is None or pn is None or n!=pn+1: flags.add('pitch_sequence_gap_or_repeat');reliable=False
        if not re.fullmatch(r'\d+회[초말]',row['이닝']): flags.add('ambiguous_inning')
        if not re.match(r'[012]사(?:\s|$)',row['필드상황']): flags.add('invalid_out_state')
        if current and current[-1][1]['투수']!=row['투수']:flags.add('pitcher_changed_mid_count')
        current.append((line,row))
        outcome,balls,strikes=terminal(row['타격결과'],balls,strikes,reliable)
        if outcome:finish(outcome,'terminal_event')
        prev=row
    finish(None,'end_of_game_without_terminal')
    return segments

def run(fetch=False):
    games=[g for g in json.loads((OUT/'games.json').read_text(encoding='utf-8'))
           if g['competition']=='regular' and g['schedule_status']=='official_completed']
    if fetch:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            for i,result in enumerate(pool.map(fetch_one,games),1):
                if result is not True: print('FETCH_ERROR',result,flush=True)
                if i%100==0: print('official cached',i,'/',len(games),flush=True)
    DEST.mkdir(exist_ok=True,parents=True)
    lookup={g['game_id']:g for g in games}; comparisons=[]; summaries=[]; unresolved=[];corrections=[];missing_events=[]
    with (DEST/'plate_appearances.jsonl').open('w',encoding='utf-8') as output:
        for path in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv')):
            grouped=C.defaultdict(list)
            with path.open(encoding='utf-8-sig',newline='') as f:
                for line,row in enumerate(csv.DictReader(f),2):
                    if row['gameId'] in lookup: grouped[row['gameId']].append((line,row))
            for gid,rows in grouped.items():
                g=lookup[gid]; cache=CACHE/(g['official_game_id']+'.json')
                game_diffs=[]; error=None; official=[];data=None
                if cache.exists():
                    try:
                        data=json.loads(cache.read_text(encoding='utf-8'))['data'];official=official_pitchers(data)
                        rows,changes=correct_inning(rows,data,gid);corrections.extend(changes)
                    except Exception as e:error=str(e);data=None
                else:error='official_boxscore_not_cached'
                segments=reconstruct(gid,rows)
                raw_unresolved=sum(s['outcome']=='UNRESOLVED' for s in segments)
                if data:
                    missing_events.extend(dict(game_id=gid,**e) for e in enrich(segments,data))
                for s in segments:
                    s['source_file']=path.name
                    s['reconstruction_version']='pa-audit-v1'
                    s['official_boxscore_cache']=cache.name if data else None
                    output.write(json.dumps(s,ensure_ascii=False)+'\n')
                    if s['outcome']=='UNRESOLVED' or s['flags']:unresolved.append(s)
                actual=C.defaultdict(C.Counter)
                for _,r in rows:
                    # Away pitchers face bottom-half batters, home pitchers face top-half batters.
                    side=0 if r['이닝'].endswith('말') else 1 if r['이닝'].endswith('초') else -1
                    actual[(side,r['투수'])]['pitches']+=1
                for s in segments:
                    side=0 if s['inning'].endswith('말') else 1 if s['inning'].endswith('초') else -1
                    a=actual[(side,s['final_pitcher'])]; outcome=s['outcome']
                    if outcome in {'UNRESOLVED','INCOMPLETE_NO_PA'}:continue
                    a['PA']+=1
                    if outcome not in {'BB','HBP','SF','SH','CI'}:a['AB']+=1
                    if outcome in {'1B','2B','3B','HR'}:a['H']+=1
                    if outcome=='HR':a['HR']+=1
                    if outcome in {'BB','HBP'}:a['BB_HBP']+=1
                    if outcome=='SO':a['SO']+=1
                keys=set()
                for p in official:
                    key=(p['side'],p['name']);keys.add(key)
                    for metric in ('pitches','PA','AB','H','HR','BB_HBP','SO'):
                        value=actual[key][metric]
                        if value!=p[metric]:game_diffs.append({'pitcher':p['name'],'side':p['side'],'metric':metric,'reconstructed':value,'official':p[metric],'delta':value-p[metric]})
                for key,a in actual.items():
                    if key not in keys and official:game_diffs.append({'pitcher':key[1],'side':key[0],'metric':'unmatched_pitcher','reconstructed':dict(a)})
                status='unverified' if error else 'mismatch' if game_diffs else 'matched_selected_metrics'
                official_team_pitches=[sum(p['pitches'] for p in official if p['side']==side) for side in (0,1)]
                raw_team_pitches=[sum(a['pitches'] for (s,_),a in actual.items() if s==side) for side in (0,1)]
                record={'season':g['season'],'game_id':gid,'official_game_id':g['official_game_id'],'status':status,'error':error,
                    'team_pitch_counts_match':not error and official_team_pitches==raw_team_pitches,
                    'raw_team_pitch_counts':raw_team_pitches,'official_team_pitch_counts':official_team_pitches,
                    'source_rows':len(rows),'segments':len(segments),'unresolved_segments':sum(s['outcome']=='UNRESOLVED' for s in segments),
                    'raw_unresolved_segments':raw_unresolved,
                    'official_supplemented_segments':sum(s.get('outcome_source')=='official_inning_batter_order' for s in segments),
                    'incomplete_no_pa_segments':sum(s['outcome']=='INCOMPLETE_NO_PA' for s in segments),
                    'flagged_segments':sum(bool(s['flags']) for s in segments),'differences':game_diffs}
                comparisons.append(record)
            year=path.name[:4]; subset=[x for x in comparisons if x['season']==year]
            summaries.append({'season':year,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'games':len(subset),'status_counts':dict(C.Counter(x['status'] for x in subset)),
                'team_pitch_count_matched_games':sum(x['team_pitch_counts_match'] for x in subset),
                'unresolved_segments':sum(x['unresolved_segments'] for x in subset),
                'raw_unresolved_segments':sum(x['raw_unresolved_segments'] for x in subset),
                'official_supplemented_segments':sum(x['official_supplemented_segments'] for x in subset),
                'incomplete_no_pa_segments':sum(x['incomplete_no_pa_segments'] for x in subset),
                'flagged_segments':sum(x['flagged_segments'] for x in subset),
                'difference_metrics':dict(C.Counter(d['metric'] for x in subset for d in x['differences']))})
    dump(DEST/'summary.json',summaries);dump(DEST/'game_comparisons.json',comparisons);dump(DEST/'review_segments.json',unresolved)
    dump(DEST/'derived_corrections.json',corrections)
    dump(DEST/'official_events_without_source_segments.json',missing_events)
    write_report(summaries,comparisons,unresolved,corrections,missing_events)
    print(json.dumps(summaries,ensure_ascii=False,indent=2),flush=True)

def write_report(summaries,games,review,corrections,missing):
    lines=['# 타석 복원 및 공식 기록 대조',
        '\n범위: 2024·2025·2026 정규시즌 완료 경기 각 720개, 총 2,160경기. 원본 CSV는 수정하지 않았다.',
        '\n## 결과',
        '\n| 시즌 | 비교 경기 | 양 팀 투구수 일치 | 보완 후 투수별 7개 지표 일치 | 불일치 | 원천만으로 미확정 구간 | 보완 후 미확정 구간 |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        lines.append(f"| {s['season']} | {s['games']} | {s['team_pitch_count_matched_games']} | {s['status_counts'].get('matched_selected_metrics',0)} | {s['status_counts'].get('mismatch',0)} | {s['raw_unresolved_segments']} | {s['unresolved_segments']} |")
    lines+=['\n7개 지표는 투구수, 상대 타자 수, 타수, 피안타, 피홈런, 볼넷+사구, 삼진이다. 공식 타격 결과로 보완한 뒤 같은 공식 박스스코어의 투수 기록과 비교하므로 독립적인 원천 정확도 검증으로 해석하면 안 된다. 양 팀 투구수 비교는 투구 행을 추가하지 않고 수행했다.',
        '\n지표 일치는 선수 신원·모든 타석 결과·타구/주자/득점 기록의 완전성을 보장하지 않는다. 경기별 플래그와 남은 차이를 별도로 확인해야 한다.',
        '\n## 적용한 정제 규칙',
        '- 경기 내 원본 순서를 보존하고 타석마다 순번을 부여했다. 한 이닝에 같은 타자가 다시 나와도 다른 타석으로 분리한다.',
        '- 내야안타·번트안타를 단타로 처리한다. 2스트라이크 이후 일반 파울과 번트파울을 구분한다.',
        '- 희생플라이·희생번트·볼넷·사구·타격방해는 타수에서 제외한다.',
        '- 구수 도약·중간 시작·선수 교체를 표시한다. 불완전한 볼카운트로 삼진이나 볼넷을 강제 추정하지 않는다.',
        '- 경기+이닝+타자별 원천 구간 수와 공식 타격 결과 수가 같을 때만 순서대로 연결한다. 미확정 결과와 볼넷으로 보이는 사구는 공식 기록으로 보완하고 reconstructed_outcome과 outcome_source를 보존한다.',
        '- 공식 타격 결과가 없는 미완료 구간은 INCOMPLETE_NO_PA로 분리한다. 도루실패 등으로 끝난 공격일 수 있으므로 확정 타석으로 세지 않는다.',
        f'- 초·말 누락 {len(corrections)}행은 공식 박스스코어에서 해당 타자의 팀 방향이 유일한 경우에만 파생 데이터에 보완했다. 원본 값·행 번호·근거는 derived_corrections.json에 남겼다.',
        '- 2024 구속 0은 1,519행이다(전체 원천 기준). 미측정 의심값으로 취급하며 구속 분석에서 제외해야 한다. 이번 타석 결과/투구수 계산에는 구속을 사용하지 않았다.',
        '- 2026의 3사 표기 8행은 모두 이닝 마지막 투구였다. 투구 전/후 상태 혼재 가능성이 있어 2사로 일괄 변경하지 않았다.',
        '\n## 남은 확인 항목',
        '- 원천과 현재 공식 박스스코어의 투수 이름이 다른 사례가 있다. 예: 2024-03-23 롯데-SSG에서 원천 김상수와 공식 김태혁의 17구/4타자 기록이 대응하지만, 선수 ID 확인 전에는 같은 사람으로 자동 병합하지 않는다.',
        '- 투구가 없는 고의사구는 원천에 행 자체가 없을 수 있다. 공식 결과의 고4를 별도 이벤트 후보로 저장했고 투수/전체 타순을 임의 부여하지 않았다.',
        '- 타석 중 투수 교체 시 볼넷·삼진 귀속 규칙과 마지막 투수 귀속이 다를 수 있다. 마지막 투수로 계산한 값은 비교용이며 확정 투수 성적으로 사용하면 안 된다.',
        '- 타격 결과 불일치는 공식 기록 정정 또는 원천 파싱 문제일 수 있다. 원천의 확정 타구 결과를 일괄 덮어쓰지 않았다.',
        '\n## 양 팀 투구수가 다른 경기',
        '\n| 원천 경기 ID | 원정팀 투수 원천/공식 | 홈팀 투수 원천/공식 |',
        '|---|---:|---:|']
    for g in games:
        if not g['team_pitch_counts_match']:
            a=g['raw_team_pitch_counts'];b=g['official_team_pitch_counts'];lines.append(f"| {g['game_id']} | {a[0]} / {b[0]} | {a[1]} / {b[1]} |")
    lines+=['\n## 파일과 재실행',
        '- plate_appearances.jsonl: 원본 행 번호, 타석 ID, 원천 판독 결과, 공식 보완 결과와 근거.',
        '- game_comparisons.json: 경기별 투수 지표 차이와 팀 투구수 비교.',
        '- review_segments.json: 미확정 구간 또는 검토 플래그가 있는 구간.',
        '- official_events_without_source_segments.json: 공식 타격 이벤트 수가 원천 구간 수보다 많은 항목. 무조건 누락 투구로 해석하지 않는다.',
        '- derived_corrections.json: 근거가 있는 이닝 초·말 보완 이력.',
        '- ../boxscore-cache: 요청 인자, 수집 시각, 공식 응답 원문. 캐시 기준으로 재현 가능하다.',
        '\n```powershell\npython kbo/tools/reconstruct_pa.py\npython -m unittest discover -s kbo/tools -p "test_*.py"\n```',
        '\n첫 수집 시 --fetch-official을 추가한다. 기존 캐시는 자동 갱신하지 않는다.',
        '\n공식 공개 조회: https://www.koreabaseball.com/Schedule/GameCenter/Main.aspx',
        '\n## 다음 데이터 단계',
        f"선수 ID와 이름 이력을 먼저 연결한 뒤, 고의사구 등 무투구 이벤트와 투수 귀속을 보완한다. 잔여 {sum(not g['team_pitch_counts_match'] for g in games)}개 경기의 투구수 차이 및 타구 결과 차이를 재검증한 후 ROI 계산 입력을 확정한다. 현재 결과는 검증용 정제 초안이며 웹앱의 기존 ROI 데이터는 교체하지 않았다."]
    (DEST/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fetch-official',action='store_true');args=p.parse_args();run(args.fetch_official)
