# 학교알리미 수집기 구현 설계

## 범위

- PoC: 경기도 의정부시(`41150`)·동두천시(`41250`)·양주시(`41630`)의 고등학교(`04`).
- 본 수집: 서울(`11`)·경기(`41`)의 고등학교. 시군구 코드는 학교알리미 제공 코드표의 유효 조합만 사용한다.
- 수집 항목: 학교기본정보(`0`), 성별 학생수(`63`), 학년별·학급별 학생수(`9`), 입학생 현황(`51`), 전·출입 및 학업중단(`10`). `62` 학교 현황은 1차 범위에서 제외한다.

## 호출과 적재

학교알리미의 신규 인증키는 `sidoCode`와 `sggCode`를 반드시 요구한다. 따라서 각 API 호출은 `(sido_code, sgg_code, schul_knd_code, api_type)` 하나의 범위에서 수행하고, 응답 `list` 전체를 한 트랜잭션으로 upsert한다. `schul_code`는 응답 행의 식별자일 뿐 요청 파라미터가 아니므로, 학교 수만큼 같은 지역 API를 반복 호출하지 않는다.

외부 호출은 DB 트랜잭션 밖에서 하고, 성공 응답만 짧은 upsert 트랜잭션으로 적재한다. HTTP 429·5xx·네트워크 오류는 제한된 지수 백오프로 재시도한다. 실패한 범위는 실행 이력에 `failed`로 남기고, 다음 실행에서 같은 범위를 다시 수행한다.

## RDS 모델

RDS MySQL 호환 인스턴스에 `SCHOOLINFO_DB`를 만든다. 모든 테이블은 InnoDB·`utf8mb4_unicode_ci`를 쓴다.

- `school_master`: `schul_code` 단일 PK, 최신 학교 상태와 `raw_json`, `last_seen_at`을 보존한다. 원본에 이번 범위에서 보이지 않는 학교는 삭제하지 않는다.
- 지표 4종: `schul_code` 단일 FK를 마스터에 둔다. 기준연도 필드는 PoC 응답에서 발견했을 때만 `reporting_year`에 저장하고, 없으면 `NULL`이다. 각 행의 최신값은 `(schul_code)` PK로 upsert하고 원본 수집시각은 `collected_at`으로 기록한다.
- `schoolinfo_sync_runs`: 호출 범위·시작/종료시각·상태·응답/적재 건수·오류 요약을 기록한다. 재수집 이력은 이 테이블로 추적한다.

인원·학급수는 `INT UNSIGNED NULL`, 위경도는 `DECIMAL(10,7) NULL`, 날짜 파싱 실패값은 `NULL`, 원문은 MySQL `JSON NOT NULL`로 저장한다. 지역·학교급 조회에는 마스터의 `(sido_code, sgg_code, schul_knd_sc_code)` 인덱스를, 지표에는 `(reporting_year, schul_code)` 인덱스를 둔다.

## 비밀값

`SCHOOLINFO_API_KEY`는 `/Users/nazuni/_lab/CLAUDE.local.md`가 단일 원본이다. 서버에서는 git 제외된 `schoolinfo/include/common_local.py`가 기존 academyinfo RDS 접속 설정을 읽고, 별도 권한 `600` 키 파일에서 이 인증키를 읽는다. 키를 코드·문서·로그·커밋에 넣지 않는다.

## 검증

단위 테스트는 JSON 응답 검증, 지역 범위 호출, 행 변환, upsert SQL 파라미터, 실패 실행 이력을 다룬다. PoC에서는 API 성공 코드, 각 테이블의 적재 건수, 중복 없는 마스터, 재실행 멱등성, 원문 JSON, `EXPLAIN` 인덱스 사용을 확인한다.
