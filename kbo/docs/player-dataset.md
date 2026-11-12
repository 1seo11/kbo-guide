# 선수 데이터 사용 기준

> 2026-10-16 범위 변경: 이후 작업은 웹 연결 없이 데이터 정제·가성비 알고리즘과 CSV 산출물로 진행한다. 현재 작업 기준은 [CSV 작업 안내](../data-csv/README.md)이며, 아래 DB/JSON은 이전 단계의 보존 자료다.

앱 연결용 선수 데이터는 `data-audit/player-dataset/players.sqlite3`와 같은 폴더의 `player_seasons.json`이다. 생성은 `python kbo/tools/build_player_dataset.py`, 검증은 `python kbo/tools/verify_player_dataset.py`로 실행한다(프로젝트 바깥 kbo 작업 폴더 기준).

## 테이블

| 테이블 | 키 | 용도 |
|---|---|---|
| player | player_id | 내부 UUID, 공급자 ID, 현재 이름, 신원 상태 |
| player_season | player_id + season | 시즌 이름·사진·연봉·최초 프로 입단 연도·연차, 상세 JSON |
| player_season_team | player_id + season + team | 시즌에 관측된 모든 소속팀과 경기 관측 기간 |
| player_performance | player_id + season + role | 상황 점수를 포함한 실험용 실력점수 |
| enrichment_queue | player_id + season + field | 보완해야 할 필드와 우선순위 |

이름으로 조인하지 않는다. 같은 이름의 다른 선수, 개명, 이적, 투타 겸업을 보존한다. 명단 관측 기반 모집단이므로 행이 있다는 사실만으로 실제 1군 출전이 확정되는 것은 아니다. 공식 성적은 `official_metrics`에서 별도로 확인한다. 팀 관측의 최초·최종 날짜는 등록일·이적일이 아니다. 은퇴 여부도 마지막 관측일에서 추정하지 않는다.

## 연차: 해외 포함 프로 최초 입단

사용자가 선택한 기준은 해외 리그를 포함한 프로 최초 입단 연도다. 시즌 연차는 `season - first_pro_join_year`, 첫해는 0이다. 현재 연차는 생성 시점의 한국 연도를 기준으로 산출한다.

기존 `player-master`의 join_year는 KBO 프로필 입단년도 원문을 파싱한 값이다. 지명 연도와 다른 선수 160명이 있어 그대로 최초 프로 입단 연도로 사용할 수 없다. 기존 산출물은 원문 추적을 위해 보존하며, 새 앱에서는 이 문서의 데이터셋을 사용한다. 이전 점수 파일에 들어 있는 elapsed_years도 새 데이터셋에서 다시 연결한 값을 사용해야 한다. 실력점수 자체에는 연차가 쓰이지 않아 점수 값은 유지한다.

새 데이터셋은 신원이 확인되고 국내 지명·육성 경로와 국내 구단 입단 연도가 일치하는 경우에만 해당 연도를 채운다. 이는 공식 프로필 두 필드가 일치한다는 근거이며 개별 계약서 확인을 뜻하지 않는다. 불일치, 자유선발, 해외 입단은 별도 최초 프로 계약 근거 확보 전 NULL이다. 지명 연도를 임의로 입단 연도로 대체하지 않는다. 원문 입단년도·지명년도·경력·출처·관측 시각은 career_evidence에 함께 보존한다.

외국인 선수는 KBO 입단 연도를 최초 프로 입단으로 사용하지 않는다. 해외 최초 프로 계약일과 메이저리그 데뷔일도 서로 다르므로 혼용하지 않는다. 해외 포함 연차와 국내/외국인 계약군은 별개 필드다. 국적이나 계약군을 이름·연봉 통화만으로 추정하지 않는다.

## 결측과 출처

- 시즌 연봉은 적용 연도가 확인된 공식 발표만 사용한다. 현재 프로필 연봉은 별도 관측값이며 시즌 연봉으로 채우지 않는다. 금액·통화·연봉 유형을 함께 읽는다. 총계약액·계약금·옵션을 연봉과 합치지 않는다.
- 시즌 사진은 프로필에서 실제 관측한 URL의 연도가 맞을 때만 연결한다. 현재 사진을 과거 사진으로 복제하거나 URL 연도를 추측하지 않는다.
- positions는 명단상의 포지션 관측 빈도다. 수비 이닝이 아니므로 이를 주 포지션으로 단정하지 않는다. primary_position은 검증 전 NULL이다.
- 신원 불일치 선수는 KBO ID·생년월일·연차를 확정 데이터로 제공하지 않는다. 원문은 기존 profile_observations에 남는다.
- NULL은 미확인이다. 0원·0년·0점으로 바꾸지 않는다. ROI와 티어는 필수 데이터와 비교군이 준비될 때까지 NULL이다.

현재 프로필과 공식 연봉 발표의 출처는 각 행에 연결했다. 추가 출처 후보는 [player-data-sources.md](player-data-sources.md)에 정리했다. KBO 시즌 초 등록 명단은 그 시점의 소속 정보 보완에 사용할 수 있으나 시즌 중 이적·신규 입단까지 포함하는 전체 명단은 아니다.

## 조회 예시

```sql
-- 특정 시즌·팀 선수 목록 (UUID를 상세 조회 키로 사용)
SELECT s.player_id, s.season_name, s.salary_amount, s.salary_currency,
       s.first_pro_join_year, s.elapsed_years, s.photo_url
FROM player_season s
JOIN player_season_team t USING(player_id, season)
WHERE s.season = 2025 AND t.team = 'LG'
ORDER BY s.season_name;

-- 수집 우선순위
SELECT field, count(*) FROM enrichment_queue GROUP BY field;
```

기존 웹앱의 player_record는 이름·시즌·선수 유형으로 묶이는 레거시 ROI 테이블이다. 새 UUID를 그 테이블의 숫자 ID로 대체하지 않는다. 이번 단계는 데이터셋 구축이며 기존 로그인·커뮤니티 DB와 화면은 변경하지 않는다.
