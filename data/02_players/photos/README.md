# KBO 선수 사진

KBO 선수 상세 프로필의 실제 사진 URL을 수집해 다운로드했다. 폴더의 연도는 사진 URL에 명시된 연도이며 실제 촬영일을 뜻하지 않는다. 파일 이름은 내부 player_id다. 원본 해상도·바이트를 유지하며 확대·보정하지 않는다.

- `../photo_manifest.csv`: 선수당 수집 결과. KBO ID, 이름·생년월일 대조, 출처 URL, 수집 시각, 이미지 해시·크기·상태를 포함한다.
- `../player_photo_matches.csv`: 선수·시즌별 연결 결과.
- `../player_seasons.csv`: 아래 사진 경로 컬럼을 추가했다. 나머지 컬럼은 유지했다.
- `profile_pages`: 출처 프로필 HTML의 gzip 보관본. 매칭 근거 추적용이며 작업 데이터는 CSV다.

경로는 최상위 data 폴더를 기준으로 읽는다.

| 컬럼 | 의미 |
|---|---|
| photo_local_path | 해당 시즌과 사진 URL 연도가 같은 경우의 파일 경로 |
| display_photo_local_path | 선수 신원에 매칭된 사용 가능한 사진 경로 |
| display_photo_season | 표시용 사진의 URL 연도 |
| photo_match_type | season_photo / current_profile_fallback / 미확인 사유 |

current_profile_fallback은 현재 프로필 사진을 선수 표시용으로 연결한 것이며, 요청 시즌의 사진·유니폼·소속팀이라고 판단한 것이 아니다. 해당 시즌 사진만 필요하면 photo_local_path를 사용한다. 과거 URL의 연도만 바꿔 사진을 추정하지 않았다.

사진은 KBO ID와 프로필 이름·생년월일이 모두 일치할 때 연결한다. 신원 불일치, 사진 미제공, 공통 이미지 의심 또는 다운로드 실패는 상태를 기록하고 파일 경로를 비운다. 이 검증은 프로필과 ID 연결 검증이며 이미지 속 얼굴의 신원을 독립적으로 판별한 것은 아니다.

재실행: `python data/05_tools/collect_player_photos.py` (인터넷 필요). 이미 검증된 파일은 해시가 일치하면 재사용하며 최신 사진 갱신을 강제하는 명령은 아니다. 검증: `python data/05_tools/verify_player_photos.py`.

기존 file_manifest.csv는 사진 수집 전 폴더 정리 시점의 기록이다. 사진 파일의 최신 해시는 photo_manifest.csv를 사용한다.
