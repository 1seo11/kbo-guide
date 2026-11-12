"""Build a conservative source manifest and corroborated no-pitch PA supplements."""
import collections as C, hashlib, json
from validate_raw_games import ROOT, OUT, dump
from build_identity_stage import uid
from collect_relay_v2 import BASE, can_skip

def read(path):return json.loads(path.read_text(encoding='utf-8'))

def main():
    stage=OUT/'identity-stage'; dest=OUT/'source-release';dest.mkdir(exist_ok=True)
    lookup=C.defaultdict(set)
    for line in (stage/'rosters.jsonl').open(encoding='utf-8'):
        r=json.loads(line)
        if r['role']=='batter':lookup[(r['game_id'],r['side'],r['name'])].add(r['source_player_id'])
    events=C.defaultdict(list)
    for line in (stage/'supplemental_result_events.jsonl').open(encoding='utf-8'):
        e=json.loads(line)
        if '고의' in e['text'] and '자동' in e['text']:events[(e['game_id'],e['inning_label'],e['batter_source_id'])].append(e)
    supplements=[];pending=[]
    for item in read(OUT/'pa-validation/official_events_without_source_segments.json'):
        side=0 if item['inning'].endswith('초') else 1
        ids=lookup[(item['game_id'],side,item['batter'])]
        candidates=events[(item['game_id'],item['inning'],next(iter(ids)))] if len(ids)==1 else []
        if item['observed_segment_count']==0 and len(item['official_events'])==1 and item['official_events'][0]['text']=='고4' and len(candidates)==1:
            e=candidates[0]
            supplements.append(dict(game_id=item['game_id'],inning=item['inning'],batter_player_id=uid(e['batter_source_id']),
                outcome='BB',intentional=True,pitch_count=0,official_event=item['official_events'][0],
                source_event=e,responsible_pitcher_id=None,
                status='official_and_relay_corroborated_batter_event; pitcher_charge_unverified'))
        else:pending.append(item)
    dump(dest/'intentional_walk_supplements.json',supplements)
    dump(dest/'remaining_missing_events.json',pending)
    replacements=[];quarantine=[]
    for p in sorted((BASE/'games').glob('*/state.json')):
        s=read(p);good=can_skip(s)
        entry={k:s.get(k) for k in ('game_id','state','official_pitch_counts','collected_pitch_counts','output_run','completion_scope')}
        entry['artifact_hashes_verified']=good
        (replacements if good else quarantine).append(entry)
    sources=[{'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(ROOT.glob('*_pitch_by_pitch_ALL_*.csv'))]
    identity=read(stage/'summary.json')
    manifest={'status':'staging_not_production_ready','scope':'2024-2026 official-completed regular games',
        'original_files':sources,'identity_summary':identity,'validated_game_replacements':replacements,
        'quarantined_recollections':quarantine,'intentional_walk_supplements':len(supplements),
        'remaining_missing_event_groups':len(pending),
        'limitations':['Pitch count agreement does not establish every pitch/event field is correct.',
            'Do not combine replacement and original game rows; select one entire game version.',
            'Supplemented intentional walks have no fabricated pitch and no inferred responsible pitcher.',
            'Player UUIDs are provider-ID based; only explicitly verified cross-provider aliases are linked.',
            'Unverified birth conflicts and official pitcher identity candidates remain unresolved.',
            'Existing PA outputs are not recomputed from the replacements; rebuild before ROI use.']}
    dump(dest/'manifest.json',manifest)
    lines=['# 원천데이터 정비 현황','',f"- 정규시즌 경기: {identity['games']}경기, 선수 ID: {identity['players']}명",
        f"- ID 미연결 투구: {sum(v for k,v in identity['pitch_links'].items() if k.endswith('_unresolved'))}행",
        f'- 투구 수 불일치 9경기 중 재수집 검증 통과: {len(replacements)}경기; 미해결: {len(quarantine)}경기',
        f'- 공식 기록과 중계가 일치하는 무투구 고의사구 보충: {len(supplements)}건',
        f'- 추가 확인이 필요한 원본 누락 이벤트 그룹: {len(pending)}개',
        f"- 공식 투수 기록 ID 후보 미확정: {identity['alias_candidate_records']}건",'',
        '## 사용 범위','',
        '원본 CSV는 보존했다. manifest.json의 통과 경기만 경기 전체를 새 버전으로 선택할 수 있다. 원본과 재수집 행을 단순 합치면 중복된다.',
        '선수 ID 연결은 정규시즌 원본 행에 대한 결과이며, 투구 누락 해결을 의미하지 않는다. 생년월일 충돌은 identity-stage/summary.json에 보존했다.',
        '고의사구 보충 자료는 타자 이벤트만 확정한다. 투수 교체 도중 책임 투수는 별도 검증 대상이다.',
        '현재는 분석 준비 단계다. 교체 경기와 고의사구를 반영한 타석 재구성 및 공식 성적 재대조 후 ROI를 재계산해야 한다.','',
        '## 미해결 경기','', '| 경기 ID | 수집 투구 수(원정/홈) | 공식 투구 수(원정/홈) |','|---|---|---|']
    for x in quarantine:lines.append(f"| {x['game_id']} | {x['collected_pitch_counts']} | {x['official_pitch_counts']} |")
    (dest/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:manifest[k] for k in ('intentional_walk_supplements','remaining_missing_event_groups')},ensure_ascii=False))

if __name__=='__main__':main()
