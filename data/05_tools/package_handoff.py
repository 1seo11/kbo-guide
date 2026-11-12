"""Build a self-contained local handoff without personal DBs or build caches."""
import csv,hashlib,shutil,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'KBO_팀원전달_2026-10-16'

README='''# KBO 데이터·가성비 알고리즘 인수인계

기준: 2026-10-16 / 최신 모델: 실력 v4 + 포지션 보정 후 넓은 연차·선수군 가성비 실험.

## 먼저 할 일

1. 이 폴더 전체를 전달받아 같은 구조로 둡니다. data가 데이터 기준 폴더이며 kbo가 웹 프로젝트입니다.
2. 웹 확인: Java21 이상을 설치하고 `웹_실행.cmd`를 더블클릭합니다. 별도 DB 설치 없이 메모리 DB로 시작합니다. http://127.0.0.1:8081/data-players.html 에 접속합니다. 현재 다른 서버가8081에서 실행 중이면 먼저 종료하거나 안내된 해당 화면을 확인합니다.
3. 데이터만 볼 경우 `최신_결과/2026_실력점수.csv`, `최신_결과/2026_가성비.csv`부터 확인합니다. 이 둘은 전달 편의용 복사본입니다. 수정·재계산 기준은 data/04_scores/context_v4/입니다.
4. 계산식은 `문서/02_계산식과_주의사항.md`, 파일 연결은 `문서/01_파일과_연결규칙.md`, 할 일은 `문서/03_남은작업.md`를 읽습니다.

## 현재 결과

- 대상 시즌: 2024·2025·2026 정규시즌, 원천 경기2160개. 시즌별720경기.
- 선수876명 / 선수×시즌1765행. 시즌 중 이적·외국인·아시아쿼터·퇴단 선수 포함.
- 2026년 선수×시즌591행 중 연봉 값588건. 실제 계약 비용이 모두 최종 검증됐다는 의미는 아닙니다.
- 250타석 이상 타자95명, 30이닝 이상 선발62명·불펜88명: 총245개 기록 전부 실력점수 계산.
- 2026년 가성비 계산207건, 보류38건. 타자78·선발53·불펜76건 계산.
- 보류 사유: 연차/비교군27건, 표본5명 미만8건, 급여 유형/자료 대조3건.
- 2026년 실력점수245건 중48건은 일부 세부 항목 자료 부족을 중립 처리한 기록입니다. 해당 표시를 웹에서도 유지해야 합니다.
- 정식 ROI·티어는 미확정입니다. 가성비 지수는 수익률(%)이 아닙니다.
- 마지막 구현 검증: 데이터 테스트45개, 웹 테스트23개 통과. 복사 검증은 전달_검증결과.csv를 확인합니다.

## 폴더 구성

| 폴더/파일 | 역할 |
|---|---|
| 최신_결과 | 2026년 점수·선수정보·보류목록의 전달 시점 복사본 |
| data | 원천 경기·선수·사진·정제·점수·도구·원문 검증 근거 전체 |
| kbo | 웹 소스, Gradle Wrapper, seed, 문서, 실행 JAR |
| 문서 | 인수인계·계산식·남은 작업·실행 방법 |
| 웹_실행.cmd / StartPreview.ps1 | Java를 찾아 로컬 미리보기 실행 |
| 파일목록_SHA256.csv | 전달 파일별 경로·크기·SHA256 |
| 전달_검증결과.csv | 원본과 복사본 비교·최신 집계 검증 |

메인 `/`의 기존 ROI 샘플은 새 데이터 순위로 교체하지 않았습니다. 현재 검증한 화면은 `/data-players.html`입니다. 커뮤니티 관련 원본 DB 및 사용자 데이터는 포함하지 않았으며 미리보기의 커뮤니티는 메모리 DB입니다. 원천 응답·구버전 노트북·이전 계산 근거는 data/90_archive에 보존했습니다. 과거 문서의 수치와 계산식은 최신 설명보다 우선하지 않습니다.
'''

FILES='''# 파일과 연결 규칙

## 웹 담당자가 우선 사용할 파일

- data/02_players/player_seasons.csv: UUID·시즌 기준 선수정보, 연봉·통화·급여 유형·연차·계약군·주 포지션·사진 경로.
- data/02_players/player_season_teams.csv: 시즌별 팀 이력. 이적 선수의 연봉과 시즌 성적을 팀 수만큼 중복 합산하지 않습니다.
- data/04_scores/context_v4/performance_scores_v4.csv: 3시즌 최신 실력점수, 자격 여부, 표본·자료 미확인 비중. performance_score가 빈 행은 평가 대상이 아닙니다.
- data/04_scores/context_v4/value_candidates_v4.csv: 최신 실험 가성비, 보류 사유, 포지션별 순위와 연차·선수군 내 순위.
- data/04_scores/context_v4/feature_contributions.csv: 세부 지표별 기회·성공·기대 성공·축소·반영률·기여.
- data/03_curated_games/official_metrics.csv: 선수별 공식 성적. 투수 아웃·실점·자책점 등은 pitcher_appearances.csv에서 집계합니다.
- data/02_players/photos 및 player_photo_matches.csv: 검증된 선수 사진과 시즌 매칭. display_photo_local_path는 다른 연도 대체 사진을 허용하며 photo_match_type과 display_photo_season을 함께 표시합니다.

## 조인과 읽기

선수=player_id(UUID), 시즌정보=player_id+season, 점수=player_id+season+role. 이름으로 조인하지 않습니다. KBO/provider ID는 원출처 연결 필드이며 내부 UUID와 별개입니다. CSV는 UTF-8 BOM·쉼표 구분이며 빈칸은 미확인입니다. 0으로 일괄 대체하면 안 됩니다. ID·생일은 문자열로 읽습니다. 배열 셀은 JSON 문자열입니다.

국내 연차는 해외 포함 최초 프로 입단 이후 경과 연수이며 첫해0년입니다. 외국인과 아시아쿼터는 연차 없이 각각 별도 비교군입니다. 국적만으로 계약군을 판단하지 않습니다. 현재 프로필 연봉을 과거 시즌에 복사하면 안 됩니다.

원천 PBP에는 검증에서 제외한5경기가 포함됩니다. game_analysis_policy.csv의 pitch_analysis_allowed=false를 따릅니다. 검증된 재수집4경기를 원본에 단순 추가하면 중복됩니다. 상황 점수는 정제 데이터의 적격 필드를 사용합니다.

data/README.md의 옛 재계산·비교군 설명은 버전 이력이 남아 있습니다. 최신 가성비는 context_v4/broad_cohort_notes.md가 기준입니다. player_seasons.value_comparison_key는 과거의 포지션 포함 준비 키입니다. 최신 실제 그룹은 value_candidates_v4.group_key를 사용합니다.

## API

- GET /api/v1/dataset/status: 시즌별 점수·가성비 수.
- GET /api/v1/dataset/players?season=2026&role=batter&position=3루수&sort=value&scoredOnly=true&page=0&size=24
- GET /api/v1/dataset/players/{UUID}/{season}: 선수정보·점수·가성비·세부 지표·공식 성적.
- GET /api/v1/dataset/photos/{UUID}/{season}: 매칭된 사진.

role=batter/starter/reliever, sort=performance/value. 정렬 미산출은 뒤에 표시됩니다. 포지션별 순위는 평가 가능한 선수만 분모로 사용합니다. 다른 연차·계약군에서 계산한 상대 지수를 모은 실험 순위라는 한계를 유지합니다.
'''

MODEL='''# 계산식과 주의사항

## 실력 v4

타자250타석, 투수90아웃 이상만 자격 조건으로 사용합니다. 세부 지표별 최소 기회 조건은 없습니다. 투수는 기존 시즌 선발/불펜 역할을 유지합니다.

기본 성적: 타자 `(선수OPS−리그OPS)×PA`, 투수 `리그ERA×이닝/9−자책점`. 실제 득점 기여·WAR·수비 실력 지표가 아닌 간이 누적 성과입니다.

세부 지표의 보정 성공률 차이: `(실제 성공−기대 성공)/(기회 수+k)`. k=선발 이닝·실점10, 나머지50. 같은 시즌·역할에서 각 지표를 표준화합니다.

- 타자: 2S 출루50%, 득점권 적시타25%, 병살 억제12.5%, 3루 주자 득점 전환12.5%.
- 선발: 위기 억제50%, 이닝·실점 결합50%.
- 불펜: 위기 억제100%. 승계주자는 참고 지표이며 실력점수 반영0%.
- 선발 등판 크레딧: `clamp((아웃−15)/6,0,1) × max(0,1−전체실점/4)`.

확인된 항목은 지표z×고정비중×판정가능비율을 합산합니다. 판정가능비율95% 미만 또는 미확인은 기여0으로 대체하고 상태를 표시합니다. 실제 기회0도 기여0이지만 별도 상태입니다. 결측 때문에 다른 지표의 비중을 늘리지 않으며 합산 후 재표준화하지 않습니다.

`실력점수 = 50 + 10×(기본 성적z×0.8 + 세부 플레이 지수×0.2)`

이는 계수80:20이며 분산 기여80:20을 보장하지 않습니다. 기본 성적과 세부 항목의 중복·상관, 평균 대체와 특정 상황 판정 가능성에 따른 편향이 남아 있습니다.

## 가성비

타자는 먼저 포지션별 평균 차이를 축소 보정합니다.

`차감값=(포지션 평균 실력−전체 타자 평균 실력)×포지션 표본/(포지션 표본+10)`

`가성비용 실력=실력점수−차감값`

같은 시즌·역할·연차/선수군·통화에서 `가성비=z(가성비용 실력)−z(ln 연간 연봉)`으로 계산합니다. 국내 0–2/3–5/6–8/9년 이상, 외국인, 아시아쿼터를 각각 분리합니다. 실력 기준은 연봉 공개와 무관한 그룹 전체이며 연봉 기준은 확인된 동일 통화 연간 급여입니다. 연간 급여 표본5명·확보율50% 및 분산 조건은 유지합니다. 포지션별로 비교군을 다시 쪼개지 않습니다.

표시용 포지션 순위는 같은 시즌·역할·포지션의 계산 가능 선수를 합쳐 매깁니다. 최종 티어는 아직 정의하지 않았습니다. 가성비는 연봉 대비 상대 성과이며 금전적 수익률이나 시장 적정 연봉을 의미하지 않습니다. relative_ratio/salary_residual은 비교용 후보이고 웹은 standardized_gap을 사용합니다.

세부 근거: data/04_scores/context_v4/README.md와 broad_cohort_notes.md. 보정의10명·k·비중·최소 표본은 검증할 설계값이며 최적값으로 확정된 것은 아닙니다.
'''

TODO='''# 남은 작업과 회의 결정 사항

1. 연차 미확정 보완: 2026년 국내 선수103개 선수·시즌 중 출전 기준을 통과하고도 가성비가 보류된27건부터 확인. 해외 포함 최초 프로 입단 기준을 유지하고 이름·출생·지명/입단 충돌을 임의 해소하지 않기.
2. 가성비 표본 미달8건: 다른 계약군·연차군으로 자동 합치지 않음. 임계값 변경 또는 축소·상위 그룹 보정은 회의에서 결정.
3. 급여 검토: 비슬리 공식 등록600,000USD vs 현재 프로필650,000USD, 타무라180,000USD vs 프로필28,332,000JPY. 단기/잔여 급여 유형도 확인. 확인되지 않은 환산이나 계약 총액의 연봉 대체 금지.
4. 프로필 연봉 공란3명: 황재균·박병호·김성현. 해당 시즌 선수 급여 적용 여부·은퇴 특별 엔트리를 검토. 코치 급여·전년 연봉을 입력하지 않음.
5. 기본 지표 개선과 가중치 검증: 현재 타자OPS×출전량 기반 간이 지표, 수비·구장·상대 전력 미반영. 실력/급여 비중, 세부 플레이10/20/30% 등에 대한 선수 사례·순위 민감도 확인.
6. 상황 정제: 병살 공식 합계 대조, 주자 식별을 포함한 전체 중계 기반 승계 추적. 공식 투수 아웃 수와 수비 자료가1개 다른6개 시즌, 정지헌 신원 충돌도 검토. 관련 검토 CSV 보존.
7. 정식 티어 경계(S~D), 작은 포지션 표본과 보류 표시 기준 확정.
8. 메인페이지: 기존 ROI 샘플을 새 API 순위로 교체하는 것은 아직 미구현. 새 조회 화면의 API·사진·기준·보류 사유를 활용해 연결. 커뮤니티·즐겨찾기·비교 기능과 새 UUID 연결도 별도 작업.
9. 과거 연봉:2024·2025는 각각132건만 확보. 그해를 명시한 자료 또는 당시 스냅샷으로 보완하고 현재 프로필 연봉을 과거로 소급하지 않음.
10. 경기 당일23시 갱신·미종료 경기 재갱신은 사용자 예정 요구사항이며 스케줄러로 구현하지 않았음. 출처 수집→검증→CSV 재계산→웹 반영 절차와 담당자·배포 방식 결정.
'''

RUN='''# 실행·재계산

## 웹 빠른 확인

Java21 이상이 필요합니다. 웹_실행.cmd는 JAVA_HOME/bin/java.exe, PATH의java.exe, 기본 JDK21 설치 경로 순으로 찾습니다. 실행 JAR가 포함돼 첫 실행에 Gradle 빌드가 필요하지 않습니다.8081을 로컬127.0.0.1에서만 엽니다. 종료는 실행 창에서Ctrl+C입니다. CSV를 바꾸면 서버를 재시작합니다. 개인 커뮤니티 DB는 포함하지 않습니다.

## 웹 소스 빌드

프로젝트 kbo에서 `./gradlew.bat test bootJar`(Windows), `./gradlew test bootJar`(다른 OS)를 실행합니다. Java21과 최초 실행 시 인터넷이 필요합니다. 서버 실행 중이면 Windows에서JAR 잠금이 생길 수 있으니 먼저 종료합니다. Gradle 개발 캐시는 동봉하지 않았습니다.

수동 실행 시 DB_URL=jdbc:h2:mem:preview;DB_CLOSE_DELAY=-1, DB_USERNAME=sa, DB_PASSWORD=빈값을 환경변수로 지정하고, kbo에서 `java -jar build/libs/kbo-0.0.1-SNAPSHOT.jar --server.port=8081 --server.address=127.0.0.1 --kbo.dataset.path=../data`를 실행합니다. macOS/Linux도 동일한 구조로 실행 가능합니다.

## 최신 점수만 재계산

전달 폴더 루트에서 Python3.10 이상으로 다음을 실행합니다. 최신 점수 계산은 표준 라이브러리만 사용합니다.

```
python data/05_tools/build_context_v4.py
python -m unittest discover -s data/05_tools -p "test_*.py"
```

v4는 함께 제공한 v3 지표 근거·검증CSV를 입력으로 씁니다. 세부 플레이를 다시 만들려면 먼저 `python data/05_tools/build_context_v3.py`, 다음v4를 실행합니다. 원천 경기 수집·정제 전 과정을 이 두 명령이 다시 하는 것은 아닙니다.

KBO 현재 프로필 수집→반영→검증은 `collect_current_profile_salaries.py --season 2026`, `apply_current_profile_salaries.py --season 2026`, `verify_current_profile_salaries.py --season 2026` 순서입니다. 수집은 원문 캐시를 재사용하며 수집기가 현재 연도 이외에는 실행을 거부합니다. 과거 연봉 파이프라인의 enrich_contracts_csv.py는openpyxl이 필요하며, 현재 CSV를 보완·재작성하는 단계이므로 역할을 이해하지 않고 일괄 실행하지 않습니다.

최신_결과는 전달 시점의 복사본입니다. 재계산 후에는 data/04_scores/context_v4 결과를 다시 전달하거나 최신_결과를 갱신해야 합니다. 파일목록_SHA256.csv도 전달 시점의 해시이므로 수정 이후에는 일치하지 않을 수 있습니다.
'''

START=r'''$ErrorActionPreference='Stop'
$packageRoot=$PSScriptRoot
$javaCandidates=@()
if ($env:JAVA_HOME) {$javaCandidates+=Join-Path $env:JAVA_HOME 'bin/java.exe'}
$javaCommand=Get-Command java.exe -ErrorAction SilentlyContinue
if ($javaCommand) {$javaCandidates+=$javaCommand.Source}
$javaCandidates+='C:/Program Files/Java/jdk-21/bin/java.exe'
$javaExe=$null
foreach ($candidate in $javaCandidates) {if (Test-Path -LiteralPath $candidate) {$javaExe=$candidate;break}}
if (-not $javaExe) {throw 'Install Java 21 or later and set JAVA_HOME.'}
$versionInfo=New-Object System.Diagnostics.ProcessStartInfo
$versionInfo.FileName=$javaExe
$versionInfo.Arguments='-version'
$versionInfo.UseShellExecute=$false
$versionInfo.CreateNoWindow=$true
$versionInfo.RedirectStandardError=$true
$versionInfo.RedirectStandardOutput=$true
$versionProcess=[System.Diagnostics.Process]::Start($versionInfo)
$versionOutput=$versionProcess.StandardError.ReadToEnd()+$versionProcess.StandardOutput.ReadToEnd()
$versionProcess.WaitForExit()
$versionMatch=[regex]::Match($versionOutput,'version "([0-9]+)')
if (-not $versionMatch.Success -or [int]$versionMatch.Groups[1].Value -lt 21) {throw 'Java 21 or later is required. Set JAVA_HOME.'}
$env:DB_URL='jdbc:h2:mem:preview;DB_CLOSE_DELAY=-1'
$env:DB_USERNAME='sa'
$env:DB_PASSWORD=''
$env:KBO_CSV_PATH='./seed/kbo_ppi_2025.csv'
$env:KBO_IMPORT_SEASON='2025'
Set-Location -LiteralPath (Join-Path $packageRoot 'kbo')
Write-Host 'Open http://127.0.0.1:8081/data-players.html after startup. Press Ctrl+C to stop.'
& $javaExe -jar build/libs/kbo-0.0.1-SNAPSHOT.jar --server.port=8081 --server.address=127.0.0.1 --kbo.dataset.path=../data
'''

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    if DEST.exists():raise ValueError('Handoff folder already exists; do not overwrite a delivered snapshot')
    DEST.mkdir();pairs=[]
    def copy(source,target):
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);pairs.append((source,target))
    for source in (ROOT/'data').rglob('*'):
        if source.is_file() and '__pycache__' not in source.parts and source.suffix!='.pyc':copy(source,DEST/source.relative_to(ROOT))
    print('Data copied',len(pairs),flush=True)
    project=ROOT/'kbo'
    for directory in ('src','docs','gradle','seed'):
        for source in (project/directory).rglob('*'):
            if source.is_file():copy(source,DEST/'kbo'/source.relative_to(project))
    for name in ('build.gradle','settings.gradle','gradlew','gradlew.bat','.gitignore','.gitattributes'):
        copy(project/name,DEST/'kbo'/name)
    copy(project/'build/libs/kbo-0.0.1-SNAPSHOT.jar',DEST/'kbo/build/libs/kbo-0.0.1-SNAPSHOT.jar')
    docs=DEST/'문서';docs.mkdir()
    for name,text in [('00_먼저읽기.md',README),('문서/01_파일과_연결규칙.md',FILES),('문서/02_계산식과_주의사항.md',MODEL),('문서/03_남은작업.md',TODO),('문서/04_실행과_재계산.md',RUN)]:
        (DEST/name).write_text(text,encoding='utf-8-sig')
    (DEST/'StartPreview.ps1').write_text(START,encoding='utf-8-sig')
    (DEST/'웹_실행.cmd').write_text('@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0StartPreview.ps1"\r\npause\r\n',encoding='ascii')
    latest=DEST/'최신_결과';latest.mkdir()
    for name,source in [('2026_실력점수.csv','04_scores/context_v4/performance_scores_2026_v4.csv'),('2026_가성비.csv','04_scores/context_v4/value_candidates_2026_v4.csv'),('실력점수_시즌별요약.csv','04_scores/context_v4/score_summary.csv'),('포지션_보정근거.csv','04_scores/context_v4/value_position_adjustments.csv'),('가성비_비교군검증.csv','04_scores/context_v4/value_group_diagnostics_v4.csv'),('연봉_검토목록.csv','02_players/profile_salary_review_2026.csv')]:copy(ROOT/'data'/source,latest/name)
    def read(path):
        with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    def write(path,rows):
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    players=[r for r in read(DEST/'data/02_players/player_seasons.csv') if r['season']=='2026'];write(latest/'2026_선수정보.csv',players)
    values=read(latest/'2026_가성비.csv');scores=read(latest/'2026_실력점수.csv');held=[r for r in values if r['performance_score'] and not r['standardized_gap']];write(latest/'2026_가성비_보류38건.csv',held)
    checks=[];hashes={};mismatches=[]
    for idx,(source,target) in enumerate(pairs,1):
        src_hash=digest(source);dst_hash=digest(target);hashes[target]=dst_hash
        if src_hash!=dst_hash:mismatches.append(target.relative_to(DEST).as_posix())
        if idx%5000==0:print('Verified',idx,'/',len(pairs),flush=True)
    checks.append(dict(check='source_copy_sha256_match',status='passed' if not mismatches else 'FAILED',count=len(pairs),detail='|'.join(mismatches)))
    for label,actual,expected in [('2026_player_seasons',len(players),591),('2026_performance_scored',sum(bool(r['performance_score']) for r in scores),245),('2026_value_scored',sum(bool(r['standardized_gap']) for r in values),207),('2026_value_held_among_scored',len(held),38)]:
        checks.append(dict(check=label,status='passed' if actual==expected else 'FAILED',count=actual,detail=f'expected={expected}'))
    required=['data/02_players/photos','kbo/src/main/resources/static/data-players.html','kbo/build/libs/kbo-0.0.1-SNAPSHOT.jar','data/90_archive/data-audit','StartPreview.ps1']
    checks.append(dict(check='required_deliverables_present',status='passed' if all((DEST/r).exists() for r in required) else 'FAILED',count=len(required),detail=''))
    write(DEST/'전달_검증결과.csv',checks)
    manifest=[]
    for path in sorted(DEST.rglob('*')):
        if path.is_file():manifest.append(dict(path=path.relative_to(DEST).as_posix(),bytes=path.stat().st_size,sha256=hashes.get(path) or digest(path)))
    write(DEST/'파일목록_SHA256.csv',manifest)
    print('DONE',str(DEST),'files',len(manifest)+1,'bytes',sum(r['bytes'] for r in manifest),flush=True)
    if any(c['status']!='passed' for c in checks):raise ValueError('Handoff verification failed')
if __name__=='__main__':main()
