# 팬 커뮤니티

접속: http://localhost:8080/community.html

전체 자유게시판에 선택적인 구단 태그를 붙인다. 최신글과 HOT 미리보기는 전체 게시글을 보여주며, 아래 목록에서 제목·내용 검색 및 구단 필터를 적용한다. HOT은 최근 7일 작성된 글 중 좋아요 3개 이상이며 좋아요, 작성 시각, ID 내림차순으로 정렬한다. 조건 미충족 시 비어 있는 것이 정상이다.

비회원은 조회·검색, 회원은 작성·댓글·좋아요가 가능하다. 수정·삭제는 작성자 또는 관리자만 가능하다. CSRF 토큰은 기존 `/api/v1/auth/csrf`에서 받고 변경 요청의 `X-CSRF-TOKEN` 헤더에 넣는다. @Role과 서버 작성자 검사를 함께 적용한다.

## API

기본 경로 `/api/v1/community/posts`

| Method | 경로 | 설명 |
| --- | --- | --- |
| GET | 기본 경로 | q, team, sort=latest/hot, page=0, size=20 (최대 50) |
| POST | 기본 경로 | title (120자), content (10000자), team (선택) |
| GET / PUT / DELETE | /{id} | 상세 / 수정 / 삭제 |
| PUT / DELETE | /{id}/like | 좋아요 / 취소, 반복 요청에도 중복 집계하지 않음 |
| GET / POST | /{id}/comments | 댓글 페이지 / 작성 (content 최대 2000자) |
| PUT / DELETE | /{id}/comments/{commentId} | 댓글 수정 / 삭제 |

HTML은 렌더링하지 않고 일반 텍스트로 표시한다. 글 삭제는 소프트 삭제이며 연결된 댓글과 좋아요도 공개 API에서 접근할 수 없다. 댓글 삭제는 실제 삭제한다. 회원 탈퇴 후 작성자는 '탈퇴한 회원'으로 표시되며 게시글·댓글·좋아요는 보존한다. 가입한 새 계정은 기존 계정의 소유권을 얻지 않는다.

DB에는 `community_post`, `community_comment`, `community_post_like` 테이블을 추가한다. 회원 및 글 잠금과 좋아요 고유 키를 이용해 중복 요청 및 동시 요청 시 집계가 일치하도록 한다. 첨부 이미지·대댓글·신고·자동 블라인드는 이번 범위에 포함되지 않는다.
