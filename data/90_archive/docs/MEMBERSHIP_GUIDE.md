# 회원 기능

## 실행과 인증

Spring Boot 재시작 후 requests/member-api.http에서 요청을 순서대로 실행한다. 가입·로그인·수정·탈퇴·로그아웃은 CSRF 토큰과 세션 쿠키를 사용한다. 먼저 GET /api/v1/auth/csrf를 호출한 뒤 응답의 token을 X-CSRF-TOKEN 헤더로 전달한다. HTTP Client는 쿠키를 자동 유지한다.

간단한 회원 화면은 `http://localhost:8080/account.html`에서 사용할 수 있다. 순위 화면에도 회원 화면 링크를 추가했다. 로그인 후 선호 구단·회원정보·관심 선수·비밀번호 변경·탈퇴 기능을 표시한다. 관리자는 회원 목록 조회도 사용할 수 있다. 관리자 가입 토큰은 화면에 미리 넣지 않고 사용자가 직접 입력하며 브라우저 저장소에 저장하지 않는다.

비밀번호는 BCrypt 해시로 저장한다. 일반 가입은 입력에 관계없이 USER 권한으로 저장한다. 관리자 가입은 별도 경로에서 서버의 가입 토큰을 검증한다. 관리자 로그인도 일반 로그인과 같은 경로를 사용하며 DB의 권한이 적용된다.

## 역할 어노테이션

프로젝트의 `@Role`은 Spring Security의 @PreAuthorize를 조합한 사용자 정의 어노테이션이다. @EnableMethodSecurity와 AnnotationTemplateExpressionDefaults로 연결했다.

```java
@Role              // 기본 USER: 일반 회원과 관리자
@Role("ADMIN")     // 관리자만
```

일반 회원은 ROLE_USER, 관리자는 ROLE_USER와 ROLE_ADMIN 권한을 갖는다. MeController와 FavoriteController는 @Role, AdminController는 @Role("ADMIN")을 사용한다. 공개 조회는 로그인 없이 사용할 수 있다. URL 규칙의 authenticated 검증과 메서드 권한 검증을 함께 적용한다.

공식 참고: https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html

## 관리자 가입

IntelliJ 실행 → 구성 편집 → KBO local → 환경변수의 ADMIN_SIGNUP_TOKEN을 사용한다. 무작위 토큰을 해당 실행 구성에 생성해 두었다. 값은 소스·문서에 기록하지 않는다. 다른 실행 구성으로 실행하는 경우 동일 환경변수를 직접 추가해야 한다. 토큰이 없거나 32바이트보다 짧으면 관리자 가입은 거절된다.

POST /api/v1/auth/admin/signup에 아래 구조를 전달한다. 아래 token 문자열은 설명용이며 실제 실행 구성의 값으로 교체한다.

```json
{
  "member": {
    "username": "sample_admin",
    "password": "SampleLocal2025!",
    "nickname": "관리자",
    "email": "admin@example.com",
    "preferredTeam": "LG"
  },
  "token": "실행 구성의 ADMIN_SIGNUP_TOKEN 값"
}
```

토큰은 관리자가 가입 권한을 공유하는 개발 단계 방식이다. 한 번 사용 후 소모되는 초대장이 아니다. 필요할 때 환경변수 값을 변경하고 서버를 재시작하면 기존 토큰으로 추가 가입할 수 없다. 가입 토큰 변경은 기존 관리자 계정 권한을 변경하지 않는다.

## API 목록

| 메서드 | 경로 | 접근·동작 |
|---|---|---|
| GET | /api/v1/auth/csrf | 토큰 발급 |
| POST | /api/v1/auth/signup | 일반 가입, 선택적 preferredTeam |
| POST | /api/v1/auth/admin/signup | 관리자 가입 토큰 필요 |
| POST | /api/v1/auth/login | 일반·관리자 공통 로그인 |
| POST | /api/v1/auth/logout | 현재 세션 종료 |
| GET | /api/v1/me | 본인 정보·역할·선호 구단·가입 시각 |
| PATCH | /api/v1/me | nickname/email 수정 |
| PUT | /api/v1/me/preferred-team | 선호 구단 설정, 본문 team |
| DELETE | /api/v1/me/preferred-team | 선호 구단 해제 |
| PUT | /api/v1/me/password | 현재 비밀번호 확인 후 변경 |
| DELETE | /api/v1/me | 비밀번호 확인 후 탈퇴 |
| GET | /api/v1/me/favorites | 기존 관심 선수 목록 |
| GET | /api/v1/teams | 선호 구단 선택 목록 |
| GET | /api/v1/admin/members | 관리자 전용 회원 목록, page/size |

선호 구단 코드는 KIA/SAMSUNG/LG/DOOSAN/KT/SSG/LOTTE/HANWHA/NC/KIWOOM이다. 이는 사이트 내부 선택 코드이며 CSV 선수 소속 정보와 연동된 구단 DB가 아니다.

정보 수정은 nickname과 email을 함께 전달한다. 선호 구단은 전용 API로 설정하거나 해제한다. 아이디와 역할은 회원정보 수정으로 변경할 수 없다. 가입 시 이메일 인증은 아직 수행하지 않는다.

## 세션·탈퇴 처리

로그인 시 세션 ID를 교체한다. 비밀번호 변경 시 인증 버전을 증가시키고 현재 세션을 종료한다. 다른 세션도 다음 요청에서 DB 인증 버전 검사로 무효화된다. 로그아웃은 현재 세션만 종료한다.

탈퇴는 본인 비밀번호를 확인하고 트랜잭션 안에서 관심 선수 데이터와 회원 계정을 삭제한다. 현재 세션을 종료하며 다른 세션은 다음 요청에서 회원 ID가 존재하지 않아 무효화된다. 같은 아이디로 다시 가입하더라도 새 회원 ID를 사용하므로 이전 세션은 새 계정에 접근하지 못한다.

이전 회원 데이터는 역할 컬럼의 기본값 USER와 인증 버전 0으로 보완한다. 기존 가입 시각은 자료가 없으므로 null일 수 있다. 현재는 로컬 개발용 ddl-auto=update로 컬럼을 추가하며 운영용 마이그레이션은 별도 단계다.

현재 저장된 회원 관련 데이터는 계정과 즐겨찾기이므로 이 두 영역을 삭제한다. 이후 커뮤니티·게임을 추가할 때 게시글 익명화·게임 결과 보관 정책에 맞춰 탈퇴 처리를 확장한다.

## 검증 범위

일반 가입의 권한 상승 방지, 관리자 토큰 거절/허용, 일반 회원의 관리자 API 거절, 관리자 일반 기능 접근, 메서드 어노테이션 권한, 선호 구단 검증/설정/해제, 비밀번호 변경 후 다른 세션 무효화, 잘못된 비밀번호 탈퇴 거절, CSRF 보호, 즐겨찾기 정리, 탈퇴 후 아이디 재사용 시 이전 세션 차단, 로그아웃을 통합 테스트한다.

2026-10-13: JDK 21에서 총 14개 테스트 통과. 이전 회원 테이블에 역할·인증 버전 컬럼을 추가했을 때 기존 회원이 USER 권한으로 유지되는 것도 검증했다. 별도 메모리 DB의 테스트 계정으로 브라우저 로그인·선호 구단 저장·로그아웃을 확인했다. 사용자 파일 DB에 테스트 회원을 추가하지 않았다.
