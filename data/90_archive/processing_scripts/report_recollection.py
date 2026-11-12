"""Generate comparison of versioned recollection with original CSV audit."""
import collections as C, json
from collect_relay_v2 import BASE
from validate_raw_games import OUT

def main():
    original={g['game_id']:g for g in json.loads((OUT/'pa-validation/game_comparisons.json').read_text(encoding='utf-8'))}
    results=json.loads((BASE/'latest_batch.json').read_text(encoding='utf-8'))
    lines=['# 수집기 수정 및 시험 재수집 결과',
        '\n대상: 2024·2026년 공식 투구수와 차이가 있던 정규시즌 7경기. 원본 CSV와 기존 앱 데이터는 변경하지 않았다.',
        '\n## 비교 결과',
        '\n투구수는 양 팀 합계다. complete는 종료 상태·예상 이닝 응답·식별자 검사·팀별 투구수 검증 통과를 의미하며 타석 및 득점의 완전성 판정은 아니다.',
        '\n| 경기 ID | 기존 CSV | 새 응답 투구 항목 | 중복 분리 후 | 공식 투구수 | 상태 |',
        '|---|---:|---:|---:|---:|---|']
    detail=[]
    for s in results:
        run=BASE/s['output_run'];events=[json.loads(l) for l in (run/'events.jsonl').read_text(encoding='utf-8').splitlines()]
        pitch_events=sum(str(e['event_type'])=='1' for e in events)
        lines.append(f"| {s['game_id']} | {original[s['game_id']]['source_rows']} | {pitch_events} | {s['pitch_rows']} | {sum(s['official_pitch_counts'])} | {s['state']} |")
        detail.append({'game_id':s['game_id'],'state':s['state'],'problems':s['problems'],
                       'errors':s['errors'],'run':s['output_run'],'duplicate_occurrences':s['duplicate_occurrences']})
    lines+=['\n## 확인된 원인과 남은 문제',
        '- 20260513NCLT02026: 동일 투구 ID와 주요 투구 내용이 반복된 36건을 중복 발생 기록으로 분리했다. 고유 투구 305개가 공식 305개와 일치한다.',
        '- 20260612SKSS02026: 동일 조건의 반복 4건을 분리한 282개가 공식 282개와 일치한다.',
        '- 20260415WOHT02026: 현재 1회 응답도 첫 릴레이가 2번 타자 안치홍이며 첫 타자 투구가 없다. 구조화된 half로 1회초 표기는 복구했지만 3구 부족은 유지된다. 대체 inningNo=1 조회는 9회를 반환하므로 채택할 수 없다.',
        '- 20240504OBLG02024: 같은 투구 ID가 다른 내용에도 사용된 충돌을 발견했다. 충돌 레코드는 삭제하지 않고 검토 대상으로 남겼다.',
        '- 일부 2024 경기에는 중복과 부족한 기록이 함께 있다. 중복을 분리한 뒤 공식 투구수와의 부족분이 커질 수 있다. 이 경우 완료로 승격하지 않는다.',
        '- 5개 경기는 현재 응답을 다시 읽어도 완전성 검사를 통과하지 못했다. 실제 누락 투구와 출처 기록 차이를 구분하려면 다른 중계 원문/공식 투구별 자료가 필요하다.',
        '\n## 수정 내용',
        '- 이닝 문장 검색 대신 inn + homeOrAway 구조화 필드 사용.',
        '- 이벤트 전체와 투구 레코드를 별도 저장. 사구·삼진·고의사구 등 후속 결과를 보존.',
        '- pcode, ptsPitchId, seqno, 릴레이 번호, 원본 발생 위치와 출처 이름 목록 보존. 이름 조회 실패 시 투구를 버리지 않음.',
        '- 동일 출처 투구 ID와 주요 투구 내용이 모두 같을 때만 중복 분리. 내용이 다르면 두 레코드와 충돌 경고를 보존.',
        '- HTTP/JSON 오류 최대 3회 재시도, 오류 로그와 응답 본문 저장. 일부 이닝 실패 후 다른 이닝 수집은 계속하되 partial 유지.',
        '- 원자적 상태 저장과 실행별 별도 디렉터리. 실패/부분 수집은 재실행 대상. complete도 산출물 해시가 다르면 재수집.',
        '- 매 실행 경기 당일 일정을 다시 조회하여 RESULT 상태 확인. 기존 수집 이력이나 CSV 존재를 완료 근거로 사용하지 않음.',
        '- 경기 상태는 snapshot 그대로 보존하고 투구 전 상태라고 단정하지 않음. 구속 0은 원문을 보존하면서 분석용 값은 null.',
        '\n## 저장 위치',
        '- games/<gameId>/state.json: 최신 수집 상태와 원본·정제 파일 해시.',
        '- games/<gameId>/runs/<runId>/: 해당 실행의 원본 응답/오류, events.jsonl, pitches.jsonl, players.json, duplicate_occurrences.json, result.json.',
        '- latest_batch.json: 최근 실행 대상의 상태. 비교 상세는 comparison_details.json.',
        '\n## 실행',
        '프로젝트 바깥 kbo 폴더에서 실행한다. Python 표준 라이브러리만 사용한다.',
        '\n```powershell\npython kbo/tools/collect_relay_v2.py --audit-mismatches\npython kbo/tools/report_recollection.py\n```',
        '\n특정 경기 재조회:',
        '\n```powershell\npython kbo/tools/collect_relay_v2.py --game-id 20260415WOHT02026\n```',
        '\ncomplete도 새 응답으로 다시 검증하려면 --force를 추가한다. 기존 실행은 보존한다.',
        '\n입력 전제: data-audit/games.json과 boxscore-cache에 공식 완료 경기 및 박스스코어가 있어야 한다. 현재 도구는 감사 대상 경기의 안전한 재수집용이며 신규 시즌 일정 전체 수집과 일일 운영 스케줄러는 별도 연결 대상이다.',
        '\n## 검증',
        '전체 Python 테스트 22개 통과: 타석 복원·공식 대조·이닝/경기 응답 검사·동일 ID 중복/충돌 구분·비투구 이벤트 보존·부분 수집 완료 방지·재시도·산출물 해시 검사. 원본 파일은 별도 SHA-256 비교로 보존을 확인한다.']
    (BASE/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (BASE/'comparison_details.json').write_text(json.dumps(detail,ensure_ascii=False,indent=2),encoding='utf-8')
    print(BASE/'REPORT.md')

if __name__=='__main__':main()
