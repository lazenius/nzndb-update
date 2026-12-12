# Schoolinfo 수집기 구현 범위 및 작업 순서 (Codex 인수인계용)

> 이 문서는 실제 구현(서버 코드 작성)을 Codex에게 넘기기 위한 자기완결적 작업지시서다.
> 읽는 사람이 이 대화 맥락을 모른다고 가정하고 필요한 배경을 전부 담는다.

## 0. 프로젝트 배경 — 반드시 먼저 읽을 것

- 이 로컬 저장소(`admissions-db`)는 **문서 전용**이다. 실제 코드는 여기 없다 — 전체 규칙은 `/Users/nazuni/_lab/04-academy/admissions-db/AGENTS.md` 참고.
- **코드 SoT는 서버다: `nazuni.net:/var/www/html/update/schoolinfo`.** 구현·테스트·커밋·푸시 전부 서버에서 한다. 로컬에 코드 사본 두지 않는다.
- 이미 있는 두 도메인(`academyinfo`=대학알리미, `career`=커리어넷)이 같은 저장소 안에서 같은 패턴으로 서버에 구현돼 있다. 참고용으로 서버 SSH 접속 후 `academyinfo/update_academyinfo.py`, `academyinfo/include/common.py` 구조를 먼저 훑어보길 권한다 — 단 `academyinfo`는 XML+`serviceKey` 인증(data.go.kr)이고 `schoolinfo`는 **JSON+카카오소셜로그인 인증(schoolinfo.go.kr 자체)**이라 인증부는 재사용 불가, 커맨드 구조·재시도·배치 패턴만 참고.
- 이 도메인의 산출물은 전부 `admissions-db/schoolinfo/` 폴더에 flat 배치한다(원본자료+저작문서 구분 없이 같은 폴더) — `academyinfo`/`career`와 동일 관례.

## 1. 확정된 API 스펙 — `schoolinfo/API_SPEC.md` 참고

- Base URL: `https://www.schoolinfo.go.kr/openApi.do`
- 인증: 카카오 소셜로그인으로 발급받은 `apiKey` (이미 발급 완료, 값은 `_lab/secrets.local.md`에 등록 예정 — §5 참고)
- 공통 요청 파라미터(전 API 공통, 4개 전부 필수): `apiKey`, `apiType`, `sidoCode`, `sggCode`, `schulKndCode`
- 응답: JSON, 공통 래퍼 `{"resultCode":"success","resultMsg":"성공","list":[...]}`
- 자료 범위: 최근 3년만 제공(그 이전은 EDSS 별도 신청 — 이 구현 범위 밖)
- apiType 35종 전체 목록·우선순위는 `API_SPEC.md` §4, 학교기본정보(apiType=0) 필드 전체는 §5 참고.

## 2. 확정된 DB 스키마 — `schoolinfo/DB_SCHEMA.md` 참고

- `school_master` (PK `schul_code`) — apiType=0 기반
- `school_enrollment_gender`, `school_class_student`, `school_admission`, `school_transfer_dropout` — `schul_code` 단일 PK의 최신 스냅샷. 응답의 기준연도가 있으면 `reporting_year`에 기록하고, 실행 이력은 `schoolinfo_sync_runs`에서 보존한다.
- **미확정 사항 그대로 남아있음 — 구현 착수 전 반드시 해소:**
  - API 응답에 연도 필드가 실제로 있는지 없는지 확인 안 됨 → Phase 0에서 실호출로 확인, 없으면 수집 실행일 기준 `year` 태깅
  - `raw_json` 컬럼: 서버 DB가 MySQL이면 버전별 JSON 타입 지원 확인, 5.7 미만이면 TEXT로 대체

## 3. 확정된 수집 범위 — `schoolinfo/COLLECTION_PLAN.md` 참고

- 학교급: **1차는 고등학교(`schulKndCode=04`)만.** 중학교(`03`)는 2차, 초등학교·특수·그외·각종은 1차 제외.
- apiType 수집 순서: `0`(학교기본정보) → `63`(성별학생수) → `9`(학년별학급별학생수) → `51`(입학생현황) → `10`(전출입/학업중단).
- **지역 스코프(sidoCode/sggCode)는 아직 비어 있다 — `COLLECTION_PLAN.md` §1 표가 빈 상태.** 사용자가 채우기 전까지 **전 지역 배치 실행 금지, 좁은 스코프 PoC만 진행**(예: 서울 종로구 1곳). 실제 배치 착수 전 이 표부터 채워달라고 사용자에게 재확인할 것.

## 4. 구현 순서 (Phase)

### Phase 0 — 사전 준비 (코드 작성 전 필수)

1. `apiKey` 유효성 확인 — `API_SPEC.md` §2 예시 URL로 curl 1회 호출, `resultCode: success` 확인.
2. 응답 실물에서 연도 관련 필드 유무 확인 → `DB_SCHEMA.md` §0 `year` 처리 방식 확정하고 문서 갱신.
3. 좁은 스코프(예: `sidoCode=11&sggCode=11110&schulKndCode=04`) 1건으로 apiType=0 실호출 → `학교알리미_OpenAPI_출력값.xlsx`의 학교기본정보 시트와 필드명 1:1 대조, 불일치 있으면 `DB_SCHEMA.md` 갱신.
4. 서버 DB 인스턴스/스키마명 결정 (`SCHOOLINFO_DB` 등 — `academyinfo`의 `ACADEMYINFO_DB` 명명 패턴 참고), 문자셋 `utf8mb4`.
5. `apiKey`를 서버 `schoolinfo/include/common_local.py`에 등록 — 실값은 `_lab/secrets.local.md`에도 동기화(로컬 세션이 처리, Codex는 서버 파일만 작성하고 값은 사용자에게 전달받음).

완료 기준: apiKey 실호출 성공, 연도 필드 처리 방식 확정, DB 인스턴스 결정.

### Phase 1 — 학교 마스터 (고등학교, 좁은 지역 PoC)

1. `include/common.py` 신규 작성 — `academyinfo/include/common.py`의 DB 연결·재시도 로직 구조는 참고하되, **XML 파싱이 아니라 JSON 파싱**으로 새로 작성 (요청은 `requests` GET, 응답은 `response.json()["list"]`).
2. `update_schoolinfo.py` CLI 골격 — `academyinfo/update_academyinfo.py`와 동일한 서브커맨드 패턴(`plan`, `sync-school-master` 등) 채택.
3. `sync-school-master --sido <코드> --sgg <코드> --schul-knd 04` 커맨드 구현 → apiType=0 호출 → `school_master` upsert.
4. **지역 스코프가 확정되기 전까지는 사용자가 지정한 1~2개 시군구로만 검증.** 전 지역 순회 배치는 Phase 3 이후.

완료 기준: 지정 지역 고등학교 전체가 `school_master`에 적재, `schul_code` 중복 없음, `resultCode` 실패 시 재시도 로직 동작 확인.

### Phase 2 — 지표 4종 (학교 단위 순회)

1. `school_master`에서 확보한 `schul_code` 목록 순회하며 apiType `63`/`9`/`51`/`10` 호출.
2. 각 지표를 `DB_SCHEMA.md`에 정의된 대로 upsert (`schul_code`+`year` 복합키).
3. `raw_json` 컬럼에 응답 원소 전체 저장 — 정규화 컬럼 누락분은 이걸로 커버.
4. 429/오류 발생 시 `academyinfo`의 "현재 배치까지 commit 후 중단" 패턴 재사용.

완료 기준: 4개 지표 테이블 전부 적재, 재실행 시 PK 충돌 없이 upsert(멱등성), `raw_json`에서 임의 1건 원문 필드 대조 일치.

### Phase 3 — 지역 스코프 확장 (사용자 확정 후)

1. 사용자가 `COLLECTION_PLAN.md` §1 표를 채우면, 그 지역 리스트 순회하는 배치 커맨드로 확장.
2. `academyinfo`의 `--school-offset`/`--school-limit` 배치 파라미터 패턴 적용 검토(지역 수·학교 수에 따라 필요 시).
3. 서버 crontab 등록 — 학교알리미는 연 1회 이상 공시 원칙이라 저빈도(분기 1회 등)로 충분, PoC 이후 실제 갱신 빈도 관찰해 확정.

완료 기준: 확정된 전 지역 고등학교 적재 완료, cron 등록, 로그·raw 응답 경로(`schoolinfo/logs/`, `schoolinfo/raw/`) 정상 기록.

### Phase 4 — 확장 (2차, 필요 시)

- 중학교(`schulKndCode=03`) 스코프 추가
- "중간" 우선순위 apiType(수업일수, 장학금, 동아리, 방과후 등) 추가 — `API_SPEC.md` §4 참고

## 5. 구현 전 확인 필요 항목 (Codex가 서버 착수 전 사용자에게 재확인)

1. `COLLECTION_PLAN.md` §1 지역 스코프 표 — 비어 있으면 반드시 재확인, 임의로 전국 스코프 잡지 말 것.
2. `apiKey` 실값 — 서버 `common_local.py`에 넣을 실제 카카오 인증키 전달받기.
3. 서버 DB 인스턴스(로컬 MySQL vs AWS RDS) 및 스키마명.
4. 카카오 인증키 만료/갱신 정책 — `OpenAPI_Developer_Guide.pdf`에 명시 없음, 운영 중 401/403 발생 시 대응 방침 사용자와 합의 필요.

## 6. 완료 후 문서 갱신 (서버 작업 후 로컬 반영)

- `schoolinfo/README.md` 신규 작성 — `academyinfo/README.md` 형식 참고(목적·현재상태·주요파일·서비스원천·서버운영기준·실행예시).
- `schoolinfo/SERVICE_SPEC_STATUS.md` 신규 작성 — 구현 진행 상태 트래킹.
- `admissions-db/AGENTS.md` §향후 예정에 `schoolinfo/` 도메인 추가.
- `docs/specs/RFC-04-schoolinfo.md` §6 승인 시 후속 체크리스트 갱신.
