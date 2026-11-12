# KBO 데이터 작업 폴더

이 폴더가 데이터 정제와 가성비 알고리즘 작업의 기준 폴더다. 기존 파일은 삭제·이동하지 않고 검증 후 복사했다. 이후 사용자 요청으로 로컬 웹에 읽기 전용 조회를 연결했다. 웹은 CSV를 수정하지 않으며 서버 재시작 때 최신 파일을 읽는다. 연결 설명은 `../kbo/docs/dataset-web-preview.md`를 참고한다.

## 어디서 시작할까

| 폴더 | 내용 | 먼저 볼 파일 |
|---|---|---|
| 01_raw_games | 수집 당시 2024·2025·2026 투구별 원천 CSV | 시즌별 pitch_by_pitch 파일 |
| 02_players | 시즌별 선수 정보, 팀 이력, 입단 근거, 보완 목록 | player_seasons.csv |
| 03_curated_games | 재구성 타석, 상황 판정, 공식 성적, 경기별 사용 가능 여부 | game_analysis_policy.csv, plate_appearances.csv |
| 04_scores | 알고리즘 입력·설정·실험용 실력점수·타석별 기여 근거 | performance_scores.csv |
| 05_tools | CSV 입력만 사용하는 실력점수 재계산 도구 | calculate_scores_csv.py |
| 90_archive | 전체 이전 검증 자료·수집 응답·JSON·DB·구버전 점수·노트북·코드 | 아래 보관 자료 설명 참고 |

`file_manifest.csv`에는 복사/변환한 모든 파일의 경로, 원래 위치, 크기, SHA256 및 변환 행 수를 기록했다. 해시는 정리 시점 기준이며 CSV 수정·재계산 후에는 달라질 수 있다. README와 검증 결과 자체는 별도 안내 파일이다.

## 현재 사용할 데이터

- 선수 기본 정보: `02_players/player_seasons.csv` (선수×시즌)
- 2026년 연봉: KBO 현재 프로필 수집으로 591건 중588건에 값이 있다. 공란3건과 금액·통화 대조2건, 과거 시즌과의 분리 기준은 `02_players/profile_salary_notes_2026.md`를 참고한다.
- 선수 사진: `02_players/photos/`에 원본 이미지, `02_players/player_photo_matches.csv`에 시즌별 매칭을 저장했다. player_seasons.csv의 photo_local_path는 해당 시즌 사진, display_photo_local_path는 다른 연도의 현재 프로필 사진까지 포함한 표시용 경로다. 자세한 구분과 출처는 photos/README.md 및 photo_manifest.csv를 참조한다.
- 팀 이력: `02_players/player_season_teams.csv` (선수×시즌×팀)
- 입단 근거: `02_players/career_evidence.csv`. 연차는 해외 포함 프로 최초 입단 기준이며 불확실한 값은 빈칸이다.
- 포지션 관측: `02_players/position_observations.csv`. 명단 관측 횟수이며 수비 이닝·확정 주 포지션이 아니다.
- 시즌 주 포지션: 공식 수비 아웃 수와 지명타자 선발 사용량으로 정했다. `02_players/primary_position_evidence.csv`에 판정 근거, `02_players/primary_position_notes.md`에 기준과 검증 결과를 기록했다.
- 보완 목록: `02_players/enrichment_queue.csv`. 최근 검증 시점의 결측 목록이다.
- 공식 시즌 성적: `03_curated_games/official_metrics.csv`. 선수×시즌×역할×지표 형태다.
- 투구에서 복원한 타석: `03_curated_games/plate_appearances.csv`. 원본 파일·행 번호·보정 근거·판정 상태를 보존한다.
- 상황 검증: `03_curated_games/situation_events.csv`. 주자·아웃·타점·투수 귀속과 평가 사용 여부를 포함한다.
- 실험용 실력점수: `04_scores/performance_scores.csv`. 현재 정식 ROI·티어는 미산출이다.
- 가성비 후보 비교: `04_scores/value_candidates.csv`. 세 계산식의 그룹 내 실험 점수이며 정식 ROI·티어가 아니다. 표본·연봉 확보율에 따른 보류와 한계는 `04_scores/value_candidate_notes.md`를 참고한다.
- 세부 플레이 확장 v3: `04_scores/context_v3/README.md`. 병살 억제·3루 주자 득점 전환·승계주자 억제·선발 이닝/실점 결합을 별도 실험 CSV에 구현했다. 불펜 추적과 작은 표본의 한계가 있어 기존 v2를 대체하지 않았다.
- 현재 실험 모델 v4: `04_scores/context_v4/README.md`. 타자250타석·투수90아웃 이상 모든 선수에 실력점수를 계산한다. 세부 지표의 작은 표본은 축소하고 기회0·자료 미확인은 서로 다른 상태의 중립 기여로 처리한다. 승계주자는 참고 전용이며, 가성비에는 연봉·연차 등 별도 조건이 있다.

원천 CSV에는 기존에 확인된 불완전한 5경기가 포함된다. `game_analysis_policy.csv`에서 pitch_analysis_allowed=false인 경기는 투구 기반 상황 분석에서 제외한다. 재수집 검증을 통과한 4경기를 원본과 단순 합치면 중복된다. 이를 반영한 정제 타석과 공식 성적을 사용한다.

실력점수에 사용하는 상황 판정은 batter_eligible/pitcher_eligible을 따른다. 전체 상황 CSV의 행 수가 평가 가능한 타석 수를 의미하지 않는다. 책임 투수 검증 상태와 승계주자 자책점 귀속을 혼용하지 않는다.

## CSV 읽기와 조인

UTF-8 BOM, 쉼표 구분, 첫 행 컬럼명이다. 미확인은 빈칸이며 실제 0과 구분한다. 불리언은 true/false, 금액은 통화 기본 단위로 저장한다.

선수 조인은 player_id, 시즌 조인은 player_id+season, 점수 조인은 player_id+season+role이다. 이름으로 조인하지 않는다. 이적 선수의 시즌 성적·연봉을 팀 수만큼 중복 합산하지 않는다.

JSON에서 옮긴 파일의 객체는 `before.outs`와 같이 점으로 구분된 컬럼으로 펼쳤다. 주자 배열·원문 행 번호 목록·플래그 등 배열은 CSV 셀 안에 JSON 배열 문자열로 보존했다. Python에서 필요하면 해당 셀에 json.loads를 적용한다. 원본 중첩 구조는 90_archive에 보존했다.

엑셀에서는 데이터 → 텍스트/CSV에서 가져오기를 사용하고 ID·생년월일 컬럼을 텍스트로 지정한다. Python에서는 UTF-8-sig와 ID 문자열 dtype을 지정한다. 결측을 일괄 0으로 대체하지 않는다.

## 실력점수 재계산

최상위 kbo 폴더에서 다음 명령을 실행한다.

```powershell
python data/05_tools/calculate_scores_csv.py --directory data/04_scores
```

performance_inputs.csv와 score_settings.csv만 읽어 performance_scores.csv와 score_summary.csv를 갱신한다. 기본 비중은 기본점수 80%, 상황점수 20%다. 각 시즌·역할 내 적격 표본으로 표준화한다. 설정 변경은 최종 결합에 적용되며 원천 타석의 상황 판정을 다시 수행하지 않는다.

선수 정보 수정 후 점수 입력에 동일 필드가 있다면 player_id+season으로 동기화해야 한다. 현재 실력점수는 연봉·연차를 사용하지 않으며, 이 필드는 향후 연차별 가성비 알고리즘을 위한 입력이다. ROI·티어는 연봉·주 포지션·계약군·비교군 검증 후 계산한다.

## 보관 자료

90_archive/data-audit에는 이전 data-audit 전체 구조를 그대로 보존했다. 공식 경기 응답, 중계 이닝 캐시, 프로필 캐시, 재수집 이력, 원문 해시, 구버전 정제 결과와 보고서를 모두 포함한다. 과거 보고서의 미해결 수치는 작성 당시 상태이므로 최신 정제 결과보다 우선하지 않는다.

90_archive/legacy_roi에는 기존 팀원 ROI CSV와 KBO_Model.ipynb가 있다. 현재 v2 실력점수와 다른 버전이다. 90_archive/processing_scripts는 기존 코드를 보존한 것으로 경로 변경 없이 독립 실행되는 도구 묶음은 아니다. 실행용 CSV 계산기는 05_tools를 사용한다.

기존 kbo/data-csv, kbo/data-audit는 보존 자료다. 이후 정제 작업의 결과는 이 최상위 data 폴더에서 관리한다.

## 가성비 비교군 정책

국내 선수(domestic)는 기존 연차 구간 0~2 / 3~5 / 6~8 / 9년 이상으로 묶는다. 외국인 선수(foreign)는 연차를 사용하지 않고 외국인끼리, 아시아쿼터(asia_quota)는 연차를 사용하지 않고 아시아쿼터끼리 묶는다. 계약 구분은 시즌별 필드이며 국적만으로 판정하지 않는다. 비교군은 시즌·역할·검증된 주 포지션도 함께 구분한다.

contract_category_status=verified이고 출처가 확인된 분류만 사용한다. 미확인 분류는 국내 선수로 간주하지 않고 value_cohort를 비워 둔다. value_cohort_policy.csv는 비교군 규칙, value_cohort는 계약군/연차군, value_comparison_key는 시즌·역할·주 포지션까지 준비된 가성비 비교 키다. 현재 계약 구분 데이터는 미검증 상태여서 실제 그룹 배정은 보류돼 있다. 실력점수는 기존 시즌·역할 기준으로 유지하며 이 정책은 가성비 계산에 적용한다.

선수 CSV의 계약 구분·검증 상태·근거 URL을 보완한 뒤 `python data/05_tools/assign_value_cohorts.py`를 실행하면 점수 입력과 결과의 비교군 필드가 동기화된다. 이 명령은 실력점수·ROI 값을 재계산하지 않는다.
