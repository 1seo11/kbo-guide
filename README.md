# ⚾ 크보가이드 (KBO Guide)

> **2026 KBO 정규시즌 승부예측 · 선발 라인업 · 선수 가성비/실력 티어 분석 · 감독 모드 미니게임 · 팬 커뮤니티 통합 웹 플랫폼**

단순 기록 조회를 넘어 **화~일요일 5경기 승부예측 및 양 팀 선발 라인업(시즌중 실시간 수정 지원)**, **상황별 세부 지표(득점권, 2스트라이크 출루, 위기 억제 등)를 반영한 실력점수(v4) 및 포지션 보정 가성비 티어리스트**, **60억 샐러리캡 감독 모드 시뮬레이션 미니게임**, **구단별 팬 커뮤니티**를 하나의 다크 네이비 테마와 공통 상단 내비게이션으로 통합한 KBO 웹 플랫폼입니다.

---

## 📌 주요 기능

### 1. 오늘의 KBO 5경기 승부예측 · 선발 라인업 (`/`)
- **화~일 6일 요일별 일정 (월요일 경기 없음)**: `화 · 수 · 목 · 금 · 토 · 일` 요일 탭, 이전/다음 주 시리즈 이동, `⟳ 요일 자동 넘김` 기능 지원
- **10개 구단 빠른 이동 & 하루 5경기 가로 카드 스트립**: 구단 칩 또는 5경기 카드 중 원하는 경기를 클릭하면 중앙 메인 매치업 스테이지로 즉시 전환
- **중앙 메인 매치업 & 승부예측**:
  - 원정 vs 홈 팀 승리 예측 투표 및 실시간 투표율/예상 승률 게이지 비교
  - 양 팀 **선발투수 맞대결** 카드 및 **1~9번 선발 타선 라인업 · 대기 불펜** 표시
  - 라인업에서 선수 클릭 시 하단 순위표 없이 **해당 선수 상세페이지만 단독으로** 열기 (`/data-players.html?player=...&from=lineup`)
- **시즌중 실시간 업데이트 현황 & 편집 패널**:
  - 상단 `2026 시즌 업데이트 현황` 바에서 데이터 동기화 상태 확인 및 새로고침
  - `⚙️ 시즌중 대진 · 라인업 업데이트` 패널에서 요일별 5경기 대진표, 경기 시간, 진행 상태(`경기예정` / `LIVE 진행중` / `경기종료` / `우천취소`), 양 팀 선발투수 및 1~9번 타순·포지션을 시즌 중 직접 수정·저장·복원 가능
- **하단 팬 커뮤니티 연동**: 메인 페이지 최하단에 자유게시판 최신글 및 HOT 인기글 미리보기 배치

### 2. 2026 시즌 선수 가성비 · 실력 티어리스트 (`/data-players.html`)
- **대상 데이터**: 2024·2025·2026 정규시즌 원천 2,160경기(시즌별 720경기), 선수 876명(선수×시즌 1,765행) 기반으로 2026 시즌 실력·가성비 분석 제공
- **실력점수 (Context v4)**:
  - 자격 기준: 타자 250타석 이상, 투수 90아웃(30이닝) 이상 (2026 시즌 타자 95명, 선발 62명, 불펜 88명 등 총 245건 산출)
  - 기본 성적과 상황별 보정 성공률 차이(`(실제 성공 - 기대 성공) / (기회 수 + k)`) 결합
  - **타자**: 2S 출루(50%), 득점권 적시타(25%), 병살 억제(12.5%), 3루 주자 득점 전환(12.5%)
  - **선발**: 위기 억제(50%), 이닝·실점 결합(50%) / **불펜**: 위기 억제 및 승계주자 실점 억제 반영
- **가성비 지수 & 티어 분류**: 포지션 보정 후 국내 연차군·외국인·아시아쿼터 비교군 내 표준화 실력과 표준화 로그 연봉 격차를 산출하여 `OP · 1~5티어`로 시각화 (2026 시즌 207건 산출, 표본 미달·연차 미확정 등 38건 보류 사유 안내)
- **탐색 UX**: 글로벌 초성 실시간 자동완성 검색(단축키 `/`), 좌측 선수 초상화 그리드 + 초성 필터, 역할·포지션·구단·비교군·티어 칩 필터링 및 단독 선수 상세 리포트

### 3. 감독 모드 시뮬레이션 미니게임 (`/manager.html`)
- **예산 내 로스터 편성**: 60억 원 샐러리캡 내에서 실제 데이터 선수 18명(타자 9·선발 5·불펜 4) 직접 영입 또는 예산 맞춤 자동 편성(`suggest`)
- **정규시즌 & 포스트시즌**: 10개 구단 체제 36경기 정규시즌 및 와일드카드(WC)~한국시리즈(KS) 포스트시즌 시뮬레이션
- **경기 전술 선택**: 균형(`BALANCED`), 공격 집중(`ATTACK`), 불펜 조기 투입(`BULLPEN`) 전술에 따른 득실점 가중치 반영
- **FA 영입 및 트레이드 시장**: 정규시즌 1~27경기 중 최대 4회(별도 영입 자금 10억 원) 미소속 FA 선수 영입 및 AI 구단과의 1:1 트레이드 지원
- **시즌 종합 점수 & 감독 랭킹**: 정규시즌 승률(6,000점) + 포스트시즌 달성 단계(최대 2,000점) + 예산 효율(최대 2,000점) 합산 랭킹 보드

### 4. 구단별 팬 커뮤니티 (`/community.html`)
- **구단 태그 게시판**: 10개 구단별 필터링 및 제목·내용 통합 검색
- **실시간 HOT 게시글**: 최근 7일 내 작성된 게시글 중 좋아요 3개 이상 인기글 자동 집계
- **댓글 및 좋아요**: 중복 클릭 방지(고유 키 및 행 잠금) 및 소프트 삭제 처리

### 5. 회원 인증 · 마이페이지 (`/account.html`)
- **단일 카드 로그인/회원가입**: 한 카드 안에서 로그인·회원가입 탭 전환 지원
- **보안 및 인증**: Spring Security, BCrypt 비밀번호 해시, CSRF 토큰 검증, 세션 고정 공격 방지 및 비밀번호 변경 시 타 세션 자동 무효화
- **개인화 기능**: 선호 구단(10개 구단) 설정, 관심 선수 즐겨찾기, 프로필 및 비밀번호 관리

---

## 🖼️ 화면 미리보기

| 오늘의 5경기 승부예측 · 선발 라인업 (`/`) | 선수 가성비 · 실력 티어리스트 (`/data-players.html`) |
| :---: | :---: |
| ![승부예측 및 선발 라인업](kbo/docs/home-desktop.png) | ![선수 가성비·실력 티어](kbo/docs/dataset-v4-preview.png) |

| 선수 상세페이지 (단독 리포트) | 감독 모드 미니게임 (`/manager.html`) |
| :---: | :---: |
| ![선수 상세페이지](kbo/docs/player-detail-batter.png) | ![감독 모드 미니게임](kbo/docs/manager-preview.png) |

| 팬 커뮤니티 (`/community.html`) | 로그인 · 마이페이지 (`/account.html`) |
| :---: | :---: |
| ![팬 커뮤니티](kbo/docs/community-desktop.png) | ![로그인 및 마이페이지](kbo/docs/member-preview.png) |

---

## 🏗️ 시스템 구조 및 기술 스택

```mermaid
flowchart LR
    SOURCE["KBO 경기·선수·연봉 원천 데이터"] --> PY["Python 3.10+ 정제·실력(v4)·가성비 파이프라인"]
    PY --> CSV["data/ 정제 CSV 및 선수 사진"]
    CSV --> BOOT["Spring Boot 3.4 (Java 21)"]
    SEED["seed/kbo_ppi_2025.csv"] --> BOOT
    BOOT --> DB[("H2 Database (In-Memory / File)")]
    WEB["Static Web UI (HTML/CSS/JS)"] <-->|"REST API + Session/CSRF"| BOOT
```

- **Backend**: Java 21, Spring Boot 3.4.4, Spring Web, Spring Data JPA, Spring Security, Bean Validation, Apache Commons CSV
- **Database**: H2 Database (미리보기 실행 시 별도 설치 없는 In-Memory DB 자동 구성)
- **Data Pipeline**: Python 3.10+ (표준 라이브러리 기반 v3/v4 실력·가성비 계산 및 검증 테스트 45개)
- **Frontend**: Vanilla HTML5, CSS3, JavaScript (ES6+) — 전 페이지 공통 내비게이션 바 및 다크 네이비 테마 통일

---

## 🚀 빠른 실행 방법 (Quick Start)

### 1. 원클릭 미리보기 실행 (Windows / 빌드 불필요)
실행용 JAR(`kbo/build/libs/kbo-0.0.1-SNAPSHOT.jar`)가 포함되어 있어 **Java 21 이상**만 설치되어 있다면 별도 빌드나 DB 설치 없이 즉시 실행됩니다.

1. 루트 폴더의 **`웹_실행.cmd`** 를 더블클릭하거나 PowerShell에서 아래 명령을 실행합니다:
   ```powershell
   .\StartPreview.ps1
   ```
2. 서버가 시작되면 브라우저에서 아래 주소로 접속합니다:
   - **메인 홈 (오늘의 5경기 승부예측 · 선발 라인업 · 커뮤니티)**: http://127.0.0.1:8081/
   - **선수 가성비 · 실력 티어리스트**: http://127.0.0.1:8081/data-players.html
   - **감독 모드 미니게임**: http://127.0.0.1:8081/manager.html
   - **팬 커뮤니티**: http://127.0.0.1:8081/community.html
   - **로그인 · 마이페이지**: http://127.0.0.1:8081/account.html

### 2. 소스 코드 빌드 및 테스트 실행 (Gradle)
```bash
cd kbo
# Windows
.\gradlew.bat test bootJar

# macOS / Linux
./gradlew test bootJar
```
수동으로 JAR를 실행할 경우:
```bash
cd kbo
java -jar build/libs/kbo-0.0.1-SNAPSHOT.jar \
  --server.port=8081 \
  --server.address=127.0.0.1 \
  --kbo.dataset.path=../data
```

### 3. Python 데이터 파이프라인 재계산 및 단위 테스트
```bash
# v4 실력점수 및 가성비 재계산 (Python 3.10+)
python data/05_tools/build_context_v4.py

# 데이터 파이프라인 단위 테스트 (45개 테스트)
python -m unittest discover -s data/05_tools -p "test_*.py"
```

---

## 📂 폴더 구조

```text
├── README.md                      # 프로젝트 통합 안내 문서
├── 00_먼저읽기.md                 # 데이터·알고리즘 인수인계 요약
├── 웹_실행.cmd / StartPreview.ps1 # 로컬 원클릭 실행 스크립트 (포트 8081)
├── 최신_결과/                     # 2026시즌 실력점수·가성비·선수정보·보류목록 최신 CSV 복사본
├── 문서/                          # 데이터 연결 규칙, 계산식(v4), 실행·재계산 가이드
│   ├── 01_파일과_연결규칙.md
│   ├── 02_계산식과_주의사항.md
│   ├── 03_남은작업.md
│   └── 04_실행과_재계산.md
├── data/                          # 정제 데이터셋 및 Python 분석 도구
│   ├── 01_raw_games/              # 2024~2026 정규시즌 투구별(PBP) 원천 데이터
│   ├── 02_players/                # 선수 시즌 정보, 구단 이력, 연봉 근거, 매칭 사진(photos/)
│   ├── 03_curated_games/          # 정제 경기·타석·상황 이벤트 및 공식 성적(official_metrics.csv)
│   ├── 04_scores/context_v4/      # 최신 실력점수(v4), 가성비 후보, 세부 지표 기여도
│   └── 05_tools/                  # 실력·가성비 계산 파이프라인 및 검증 테스트 스크립트
└── kbo/                           # Spring Boot 웹 애플리케이션 프로젝트
    ├── src/main/java/com/daelim/kbo/
    │   ├── dataset/               # 2024~2026 정제 데이터셋·사진 조회 API
    │   ├── manager/               # 감독 모드 미니게임 (로스터·시뮬레이션·FA/트레이드·랭킹)
    │   ├── community/             # 팬 커뮤니티 (게시글·댓글·좋아요·HOT 집계)
    │   ├── member/                # 회원가입·로그인·세션·역할 권한(@Role)·관리자 API
    │   ├── favorite/              # 관심 선수 즐겨찾기
    │   ├── player/ & ranking/     # 선수 검색(초성 지원)·순위·다중 비교
    │   └── ingestion/             # 시드 CSV 검증 및 트랜잭션 적재
    ├── src/main/resources/static/ # 프론트엔드 정적 웹 페이지 (승부예측·티어·감독모드·커뮤니티·계정)
    ├── src/test/java/             # 백엔드 통합 테스트
    └── docs/                      # 백엔드·감독 모드·커뮤니티·회원 상세 문서 및 프리뷰 이미지
```

---

## 🔗 주요 API 요약

| 도메인 | 메서드 및 경로 | 설명 |
|---|---|---|
| **정제 데이터셋** | `GET /api/v1/dataset/status` | 시즌별 점수·가성비 산출 현황 |
| | `GET /api/v1/dataset/players` | 시즌·역할·포지션·구단·초성 검색 및 실력/가성비 정렬 |
| | `GET /api/v1/dataset/players/{uuid}/{season}` | 선수 상세 정보·실력점수·가성비·세부 지표·공식 성적 |
| | `GET /api/v1/dataset/photos/{uuid}/{season}` | 검증 매칭된 선수 프로필 사진 |
| **감독 모드 게임** | `GET /api/v1/manager/catalog?season=2026` | 감독 모드용 선수 카탈로그·예산·슬롯 조회 |
| | `GET /api/v1/manager/suggest?season=2026` | 60억 예산 내 18인 로스터 자동 편성 |
| | `POST /api/v1/manager/seasons` | 새 시즌 생성 및 로스터 확정 |
| | `POST /api/v1/manager/seasons/{id}/advance` | 전술(`BALANCED`/`ATTACK`/`BULLPEN`) 선택 및 경기 진행 |
| | `GET /api/v1/manager/seasons/{id}/market` | FA 및 AI 구단 트레이드 가능 선수·비용 조회 |
| | `POST /api/v1/manager/seasons/{id}/transfers` | FA 영입 및 1:1 트레이드 실행 |
| | `GET /api/v1/manager/rankings?season=2026` | 시즌 완료 기록 랭킹 조회 |
| **팬 커뮤니티** | `GET / POST /api/v1/community/posts` | 게시글 목록(최신/HOT/구단 필터)·작성 |
| | `PUT / DELETE /api/v1/community/posts/{id}/like` | 게시글 좋아요 등록·취소 |
| | `GET / POST /api/v1/community/posts/{id}/comments` | 댓글 조회·작성 |
| **회원 및 인증** | `GET /api/v1/auth/csrf` | CSRF 토큰 발급 |
| | `POST /api/v1/auth/signup` · `/login` · `/logout` | 회원가입·로그인·로그아웃 |
| | `GET / PATCH / DELETE /api/v1/me` | 내 정보 조회·수정·회원 탈퇴 |
| | `GET / PUT / DELETE /api/v1/me/favorites/{playerId}` | 관심 선수 즐겨찾기 관리 |
