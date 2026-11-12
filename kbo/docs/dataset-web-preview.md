# 정제 데이터 웹 연결

`http://127.0.0.1:8081/data-players.html`에서 새 데이터를 조회한다. 홈의 '실제 선수 데이터 조회' 링크로도 접근할 수 있다. 기존 홈의 ROI 순위는 이전 샘플이며 새 실력점수와 구분해 표시한다.

최상위 `start-preview.cmd`를 실행하면 Java 21과 빌드된 JAR로 로컬 서버가 시작된다. 해당 창을 닫으면 서버가 종료된다. 서버가 이미 실행 중이면 같은 포트로 중복 실행하지 않는다.

## 데이터 흐름

서버 시작 → `data`의 CSV 읽기 → UUID·시즌으로 연결 → 읽기 전용 API → 선수 목록·사진·상세 화면.

원본 CSV와 사진, 기존 커뮤니티 DB는 이 로더가 변경하지 않는다. CSV 변경 후 서버를 재시작하면 갱신된다. 기본 데이터 경로는 kbo 프로젝트 폴더 기준 `../data`, 다른 위치는 `--kbo.dataset.path=절대경로`로 지정한다. JAR만 옮기면 데이터가 따라가지 않으므로 data 폴더도 필요하다.

사용 파일:
- `02_players/player_seasons.csv`
- `02_players/player_season_teams.csv`
- `03_curated_games/official_metrics.csv`
- `04_scores/context_v4/performance_scores_v4.csv`
- `04_scores/context_v4/value_candidates_v4.csv`
- `04_scores/context_v4/feature_contributions.csv`
- `02_players/photos/`의 매칭된 이미지

## API

- GET `/api/v1/dataset/status`: 데이터 수와 시즌 목록, 모델 상태
- GET `/api/v1/dataset/players?season=2026&role=batter&team=LG&q=&page=0&size=24&scoredOnly=false`: 시즌·역할·팀·이름/초성 검색. 역할은 batter/starter/reliever, size는 1~100. 미산출 점수는 정렬 마지막에 위치한다.
- GET `/api/v1/dataset/players/{UUID}/{season}`: 선수 정보, 역할별 실력점수, 팀 관측 이력, 공식 성적
- GET `/api/v1/dataset/photos/{UUID}/{season}`: 선수 CSV에서 매칭된 사진만 제공한다. 임의의 파일 경로를 요청할 수 없다.

CSV 원문 필드는 문자열로 제공하며 빈 문자열은 결측이다. 사진 URL이 없으면 null이다. 프런트엔드는 결측을 미확인/미산출로 표시하고 0으로 변환하지 않는다. `current_profile_fallback`은 사진의 연도를 표시해 과거 시즌 사진과 구분한다.

후속 갱신: 포지션 보정 후 넓은 연차/선수군 비교를 적용해2026년 가성비는207건으로 늘었다. `position=3루수&sort=value`로 포지션별 가성비 정렬이 가능하다. `sort`는 performance/value이며 다른 값은400이다. 상세는 원래 실력과 가성비용 보정 실력, 연차·선수군 내 순위 및 포지션별 순위를 구분한다. 아래151건은 이 갱신 전 기록이다.

현재 화면은 실험용 v4다. 타자250타석·투수90아웃 이상을 평가하며 2026년 실력245건·가성비 후보151건이다. 기본값은 점수 산출 선수만 표시한다. 카드에는 실력점수, 가성비 지수, 연봉, 비교군과 자료 미확인 배지를 표시한다. 상세에는 공식 출전량, 미확인/기회0 비중, 그룹 내 가성비 순위와 세부 지표별 기회·반영률·기여가 나온다. 전체 목록은 실력점수 내림차순이며 가성비 지수는 서로 다른 그룹을 넘는 전체 순위가 아니다. 가성비는 표준화 실력−표준화 로그 연봉 후보이며 수익률이 아니다. 티어는 확정 전이다. 승계주자는 점수에서 제외했다. 기존 numeric ID와 신규 UUID를 섞지 않으며 기존 커뮤니티 DB를 수정하지 않는다. 즐겨찾기·비교 기능은 아직 연결하지 않았다.

검증: 전체 Gradle 테스트 및 bootJar 빌드, 신규 API 통합 테스트(필터·결측·사진·잘못된 요청), 실제 브라우저의 사진 표시·상세 보기·시즌 변경·선수 검색을 확인했다.
