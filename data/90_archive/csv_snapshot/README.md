# CSV 데이터 정제 및 가성비 알고리즘

2026-10-16 작업 범위: 데이터 정제와 가성비 알고리즘. 이후 작업의 입력·결과는 CSV로 관리하며 웹·API·앱 DB 연결은 하지 않는다. 기존 원천 CSV와 이전 검증 산출물은 보존한다.

## 파일

| 파일 | 한 행의 의미 | 용도 |
|---|---|---|
| player_seasons.csv | 선수 × 시즌 | 이름·사진·연봉·입단·연차·검증 상태 |
| player_season_teams.csv | 선수 × 시즌 × 팀 | 이적 포함 모든 관측 팀 |
| career_evidence.csv | 선수 | 최초 프로 입단 판단의 원문·출처 |
| position_observations.csv | 선수 × 시즌 × 포지션 | 명단상 포지션 빈도, 수비 이닝 아님 |
| official_metrics.csv | 선수 × 시즌 × 역할 × 지표 | 공식 성적. 값이 없는 지표를 0으로 채우지 않음 |
| performance_inputs.csv | 선수 × 시즌 × 역할 | 기본·상황 점수와 검증 표본, 알고리즘 입력 |
| score_settings.csv | 설정 항목 | 비중·표준화·표본 조건 |
| performance_scores.csv | 선수 × 시즌 × 역할 | CSV 입력에서 재계산한 실력점수, ROI·티어 준비 필드 |
| score_summary.csv | 시즌 × 역할 | 산출·보류 현황 |
| enrichment_queue.csv | 선수 × 시즌 × 보완 필드 | 최초 추출 시점의 추가 수집 목록 |
| file_inventory.csv | 최초 내보낸 파일 | 초기 행·열 수. 재계산 결과 파일은 포함하지 않음 |

모든 CSV는 UTF-8 BOM, 쉼표 구분, 첫 행 영문 컬럼명이다. 쉼표·줄바꿈이 들어간 원문은 CSV 따옴표 규칙을 따른다. 결측은 빈칸, 실제 0은 0이다. 불리언은 true/false다. 금액은 통화의 기본 단위(KRW 원, USD 달러)이며 쉼표나 원 기호를 넣지 않는다. 사진은 URL만 저장한다.

엑셀의 데이터 → 텍스트/CSV에서 가져오기를 사용하고 player_id, provider_id, kbo_id, birth는 텍스트로 읽는다. 날짜 관측값은 원문의 YYYYMMDD 또는 ISO 시각을 보존한다. Python은 `pd.read_csv(path, encoding='utf-8-sig', dtype={'player_id':'string','provider_id':'string','kbo_id':'string','birth':'string'})`처럼 ID 자료형을 지정한다. 빈칸을 일괄 fillna(0) 하지 않는다.

## 조인과 연차

선수는 player_id, 시즌 정보는 player_id+season, 점수는 player_id+season+role로 연결한다. 이름 조인은 금지한다. teams/roles/score_hold_reasons의 |는 요약 목록 구분자이며 팀 이력의 기준 파일은 player_season_teams.csv다. 여러 팀에서 뛴 선수의 시즌 연봉이나 점수를 팀 수만큼 더하지 않는다.

연차는 **해외 포함 프로 최초 입단**부터 경과한 연수다. elapsed_years=season-first_pro_join_year, 첫해 0년. current_elapsed_years는 추출 시점의 현재 연차다. profile_join_year와 draft_year는 관측 근거이며 확정된 first_pro_join_year와 혼용하지 않는다. 공식 프로필의 국내 입단·지명 연도가 일치하는 경우만 현재 값을 채웠다. 불일치·해외 최초 입단 근거가 부족하면 빈칸이다.

primary_position은 수비 이닝 검증 전 빈칸이다. contract_category도 이름·통화에서 추정하지 않는다. 현재 프로필의 시즌 미확정 연봉은 시즌 연봉 CSV에 넣지 않았다. 과거 사진은 연도를 추측해 만들지 않았다.

## 재계산

작업 폴더 C:\Users\PC\Desktop\kbo 기준:

```powershell
python kbo/tools/calculate_scores_csv.py
```

이 스크립트는 performance_inputs.csv와 score_settings.csv만 읽어 performance_scores.csv와 score_summary.csv를 갱신한다. JSON·SQLite·웹을 사용하지 않는다. 다른 폴더는 `--directory 경로`로 지정한다. 입력 CSV를 수정하면 반드시 재실행한다. CSV에는 엑셀 수식이나 자동 갱신 기능이 없다.

상황 비중 기본값 0.2, 기본 비중 0.8이다. 동일 시즌·역할 내 적격 선수의 기본·상황 지표를 각각 표준화한 뒤 `50 + 10 × (기본 비중 × 기본 Z + 상황 비중 × 상황 Z)`로 계산한다. performance_percentile은 해당 비교군 안의 동점 중간 백분위다. 역할이 다른 선수끼리 이 점수로 통합 순위를 매기지 않는다.

타자의 context_raw는 2S+적시타, 선발은 이닝 소화+위기 억제, 구원은 위기 억제다. 이 구성요소는 기존 검증된 타석 집계 결과를 입력으로 가져온 것이다. score_settings 변경은 최종 결합에 적용되며 이벤트 판정·구성요소 원계수까지 재집계하는 기능은 아니다. 입력의 score_eligible=false는 원천 검증 또는 최소 표본 조건 미충족으로 설정 임계값을 낮춰도 자동 해제하지 않는다.

ROI와 tier는 현재 빈칸이다. 연차별 가성비 비교에는 연봉, 포지션, 계약군과 비교군 표본이 먼저 필요하다. 실험용 실력점수를 단순히 연봉으로 나눠 정식 가성비로 확정하지 않는다.

## 다음 정제 작업

시즌별 연봉의 공식 발표를 추가 수집하고, 최초 프로 입단 근거와 주 포지션·계약군을 보완한다. 변경할 때 선수 ID·시즌·값·단위·출처·확인 상태를 함께 유지한다. enrichment_queue.csv는 자동 실시간 목록이 아니라 추출 시점의 목록이다.

export_player_csv.mjs는 이전 산출물에서 CSV로 전환하는 초기 이관 도구다. CSV에 새로 정제한 값을 쓴 뒤 이를 다시 실행하면 덮어쓸 수 있으므로 재계산에는 위 Python 명령만 사용한다. 앱용 데이터셋이나 레거시 ROI 파일을 최신 CSV로 덮어쓰지 않는다.
