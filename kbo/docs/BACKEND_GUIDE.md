# 백엔드 실행 및 API 안내

## 구현 범위

2025 시즌 CSV 252행을 사용한다. 시즌은 사용자 설명을 기준으로 지정했으며 CSV 자체에는 시즌 컬럼이 없다. 제공 원본은 seed/kbo_ppi_2025.csv에 내용 변경 없이 복사했다.

- CSV 헤더·타자/투수·연봉 단위·음수 출장 기록·빈 필수 값 검증.
- 동명이인은 역할별 별도 레코드로 보존. 이름과 역할의 조합은 이 파일을 위한 임시 식별 기준이며 이후 출처 선수 ID로 대체해야 한다.
- 비적용 지표는 null, 투구 기록은 아웃 수 정수로 보관.
- 시즌별 파일 해시로 재시작 시 중복 적재 방지. 변경 파일은 기존 ID 보존 정책이 없으므로 실패 처리.
- 전체 검증 후 트랜잭션으로 저장. 오류 발생 시 해당 적재를 전부 롤백.
- 가성비·연봉·이름·최종점수 정렬, 역할·연봉 필터, 이름·한글 초성 검색, 페이지 조회.
- 선수 상세, 동일 시즌 2~4명 비교, 적재 상태와 지표 설명.
- 회원가입·세션 로그인·로그아웃·본인 정보 조회/수정·비밀번호 변경·선수 즐겨찾기.
- 비밀번호 BCrypt 해시, 세션 ID 교체, 본인 계정 기준 권한, CSRF. 현재는 백엔드만 개발하므로 프론트엔드 CORS 설정은 두지 않는다.

구단·수비 포지션·규정 필터·최근 3개년·Surplus Value는 현재 CSV로 제공할 수 없다. 해당 필터를 요청하면 400으로 알린다. 커뮤니티·제보·미니게임·Python 연동은 프로젝트 계획의 후속 단계이며 이번 CSV 기반 백엔드에 포함되지 않는다.

## IntelliJ 구성 편집

로컬 실행 구성 `.run/KboApplication.run.xml`에 DB 계정과 사용자 요청에 따른 임시 로컬 비밀번호를 저장한다. 해당 디렉터리는 Git 제외 대상이며 민감 값을 코드·문서에 기록하지 않는다. 임시 실행 구성은 `jdbc:h2:file:./data/kbo-dev`를 사용해 기존 DB와 분리한다.

1. IntelliJ에서 Gradle 프로젝트를 새로고침한다.
2. 실행 → 구성 편집에서 `KBO local`을 선택한다.
3. JRE는 JDK 21, 모듈은 Gradle의 `kbo.main`, 작업 디렉터리는 프로젝트 루트인지 확인한다. IDE 모듈 이름이 다르면 현재 프로젝트의 main 모듈로 선택한다.
4. 환경변수에 설정된 DB_USERNAME, DB_PASSWORD를 사용한다. 기존 H2 파일이 다른 계정으로 만들어졌다면 기존 계정을 사용하거나 DB_URL을 새로운 파일 경로로 바꾼다. 기존 데이터를 임의 삭제하지 않는다.
5. KboApplication을 실행한다. 기본 포트는 8080이다.

환경변수:

| 이름 | 용도 | 기본값 |
|---|---|---|
| DB_USERNAME | DB 계정 | 없음, 필수 |
| DB_PASSWORD | DB 비밀번호 | 없음, 필수 |
| DB_URL | DB 주소 | jdbc:h2:file:./data/kbo |
| KBO_CSV_PATH | CSV 경로 | ./seed/kbo_ppi_2025.csv |
| KBO_IMPORT_SEASON | 적재 시즌 | 2025 |

별도 터미널 실행 시에도 동일 환경변수를 설정한다. 테스트는 메모리 DB와 테스트 계정을 사용하므로 로컬 비밀번호가 필요 없다.

설정 파일은 application.yml(애플리케이션 이름·기본 local 프로필)과 application-local.yml(DB·JPA·CSV 설정)로 나눈다. 현재 로컬 설정에는 프론트엔드 출처나 추가 쿠키 설정을 두지 않는다.

### CSV 경로와 자동 적재

실행 구성의 KBO_CSV_PATH를 `C:/capstone/kbo/seed/kbo_ppi_2025.csv`로 지정하면 된다. 현재 구성에는 프로젝트 루트 매크로를 사용하는 동일 경로가 설정되어 있다. 이 환경변수가 없으면 작업 디렉터리를 기준으로 `./seed/kbo_ppi_2025.csv`를 읽는다.

서버 시작 → CsvImportRunner → CsvImportService → CSV 검증 → DB 저장 순서로 자동 실행된다. 직접 INSERT를 실행할 필요는 없다. 같은 시즌·파일은 다시 실행해도 건너뛰고, 변경된 파일은 갱신 정책이 없으므로 거절한다. 적재 후 GET /api/v1/data-status에서 행 수와 적재 시각을 확인한다.

현재 리더는 가성비 분석 결과 CSV의 컬럼만 지원한다. `2025_pitch_by_pitch_ALL_v33.csv`는 별도의 투구별 원시 기록이므로 이 경로에 넣으면 필수 컬럼 검증에 실패한다. 해당 파일은 별도 리더·테이블 또는 Python 집계 단계를 추가한 뒤 연동한다.

## API

### 간단한 조회 화면

Spring Boot 재시작 후 `http://localhost:8080/`에서 순위·이름/초성 검색·연봉 필터·정렬·페이지 이동을 사용할 수 있다. 선수 이름을 누르면 상세 기록이 열리고, 체크박스로 같은 시즌 선수 2~4명을 선택해 비교할 수 있다. 별도 프론트 서버나 설치는 필요 없다. 화면은 resources/static의 HTML·CSS·JavaScript로 구성되어 동일 서버의 공개 API를 호출한다.

| 메서드 | 경로 | 기능 |
|---|---|---|
| GET | /api/v1/rankings | 순위 목록 |
| GET | /api/v1/players | 선수 검색 |
| GET | /api/v1/players/{id} | 선수 상세 |
| GET | /api/v1/comparisons?season=2025&playerIds=1,2 | 선수 비교 |
| GET | /api/v1/seasons | 적재된 시즌 |
| GET | /api/v1/data-status | 파일 해시·행 수·적재 시각 |
| GET | /api/v1/metrics | 컬럼 의미·미확인 공식 안내 |
| GET | /api/v1/auth/csrf | CSRF 토큰 |
| POST | /api/v1/auth/signup | 회원가입 |
| POST | /api/v1/auth/login | 로그인 |
| POST | /api/v1/auth/logout | 로그아웃 |
| GET / PATCH | /api/v1/me | 본인 정보 조회/수정 |
| PUT | /api/v1/me/password | 현재 비밀번호 확인 후 변경, 현재 세션 종료 |
| GET | /api/v1/me/favorites | 본인 관심 선수 |
| PUT / DELETE | /api/v1/me/favorites/{playerId} | 즐겨찾기 추가/제거 |

조회 예: `/api/v1/rankings?season=2025&type=BATTER&page=0&size=20&sort=valuePercent&direction=desc`

선수 역할은 BATTER/PITCHER. minSalary/maxSalary는 원 단위, q는 이름 또는 초성이다. sort는 valuePercent/finalScore/salaryWon/name, direction은 asc/desc. size는 1~100, page는 0부터 시작한다.

페이지 응답은 content/page/size/totalElements/totalPages. 각 선수는 id/data/importedAt을 가지며 순위 응답에는 rank가 추가된다. rank는 현재 필터와 정렬을 적용한 순서이고 동점은 ID 오름차순으로 구분한다. 고정된 전역 순위나 공동 순위가 아니다. 타자/투수 통합 지표의 비교 가능성이 검증되지 않았으므로 역할별 조회를 권장한다.

importedAt은 서버 적재 시각이며 원본 기록의 최종 갱신 시점과 다르다. 원본 시점은 미확인이다.

### 회원 요청

회원가입 본문: username/password/nickname/email. 아이디는 소문자 영문·숫자·밑줄 4~30자, 비밀번호는 10~60자이면서 UTF-8 72바이트 이하이다. 로그인 본문은 username/password, 정보 수정은 nickname/email, 비밀번호 변경은 currentPassword/newPassword이다.

1. GET /api/v1/auth/csrf를 호출하고 쿠키를 유지한다.
2. 반환된 headerName/token을 모든 변경 요청의 헤더로 보낸다.
3. 로그인 후에도 세션 쿠키를 유지한다. 브라우저 fetch는 credentials: 'include'를 사용한다.
4. 로그아웃 후 다시 토큰을 받아 새 세션을 시작한다.

401은 비로그인/로그인 실패, 403은 권한/CSRF 실패, 400은 입력 오류, 404는 없는 데이터, 409는 저장 충돌이다. 내부 경로나 DB 상세 오류는 API에 반환하지 않는다.

## SOLID 적용

- SRP: CSV 파싱, 적재, 조회, 회원, 인증, 즐겨찾기를 서로 다른 클래스로 분리했다.
- OCP/DIP: 적재 서비스는 PlayerDataReader 인터페이스에 의존한다. 향후 Python 산출물용 리더를 추가할 때 CSV 파서를 수정할 필요가 없다. HTTP 계층은 서비스로, 서비스는 저장소 인터페이스로 위임한다.
- LSP: 데이터 리더는 성공 시 검증된 전체 데이터, 실패 시 예외라는 계약을 따른다.
- ISP: 파일 읽기·선수 저장·회원 저장·즐겨찾기 저장의 인터페이스를 분리한다. 불필요한 범용 서비스 인터페이스는 추가하지 않는다.
- 생성자 주입을 사용하고 엔티티를 API에 직접 반환하지 않는다. 비밀번호 해시는 응답 DTO에 포함하지 않는다.

## 검증 및 다음 단계

통합 테스트는 실제 CSV의 252행 적재·재실행·역할별 인원·동명이인·null 보존·초성/연봉 필터·비교 제한·잘못된 CSV 롤백·로그인·CSRF·즐겨찾기 중복·본인 정보 수정을 검사한다.

2026-10-13 검증: JDK 21에서 총 6개 테스트 통과, 실행 JAR 생성 성공. 실행 JAR를 로컬 구성의 환경변수로 구동해 실제 파일 DB에 252행을 저장했으며, HTTP 순위 조회에서 타자 129명과 첫 순위 안현민을 확인했다. 검증 서버는 확인 후 종료했다.

회원 기능 확장 안내는 MEMBERSHIP_GUIDE.md를 참고한다. 선호 구단, 관리자 가입과 역할 권한, 탈퇴 및 비밀번호 변경 시 다른 세션 무효화를 추가했다.

현재는 로컬 H2와 ddl-auto=update를 사용하는 개발 단계다. 운영 전에는 DB 마이그레이션, 배포 DB, HTTPS 쿠키, 로그인 요청 제한, 계정 복구, 실제 출처 ID와 데이터 갱신 정책을 구현한다. 회원 이메일은 아직 인증하지 않는다.
