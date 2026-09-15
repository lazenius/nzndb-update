# 학교알리미 DB 스키마 초안

> 근거: `API_SPEC.md`, `학교알리미_OpenAPI_출력값.xlsx`
> 범위: 입시반 관심 우선순위(§API_SPEC.md 4장 "필수"·"높음") apiType만 1차 스키마화. 나머지는 스코프 확정 후 추가.
> 원칙: 학교급별(초/중/고/특/각종)로 **같은 항목ID가 다른 의미로 재사용**돼(예: `COL_1`이 학교급마다 다른 컬럼) 넓은 컬럼으로 그대로 펼치면 스키마가 학교급마다 갈라진다. → **공통 식별자 컬럼 + 원문 JSON 보존 + 초중고 공통 지표만 정규화 컬럼으로 추출**하는 하이브리드로 간다. 특수학교·각종학교의 세분 항목은 raw_json에서만 조회(입시반 관심 밖이라 비용 대비 효율 낮음).

## 0. 공통 헤더 컬럼 (전 지표 테이블 공통, apiType 무관)

모든 지표 API 응답이 공통으로 갖는 8개 필드 — 헤더 컬럼으로 정규화.

| 컬럼 | 원본 항목ID | 타입 | 비고 |
|---|---|---|---|
| `atpt_ofcdc_org_code` | ATPT_OFCDC_ORG_CODE | VARCHAR | 시도교육청코드 |
| `ju_org_code` | JU_ORG_CODE | VARCHAR | 교육지원청코드 |
| `adrcd_cd` | ADRCD_CD | VARCHAR | 지역코드 |
| `schul_code` | SCHUL_CODE | VARCHAR | 정보공시 학교코드 — **FK → school_master.schul_code** |
| `schul_knd_sc_code` | SCHUL_KND_SC_CODE | VARCHAR(2) | 학교급코드(02초/03중/04고/05특/06그외/07각종) |
| `fond_sc_code` | FOND_SC_CODE | VARCHAR | 설립구분 |
| `year` | — (API 미제공, 수집 시점 기준) | INT | 학교알리미는 연도 파라미터가 없음 — **수집 실행 연도를 적재 시 태깅**해 연도별 이력 관리 |
| `raw_json` | — | JSONB/TEXT | API 응답 원본 1건(list 배열 원소) 그대로 보존 — 학교급별 세분 항목 조회용 |

> **연도 처리 주의:** 공통 요청 파라미터에 연도가 없다(§API_SPEC.md 2장 파라미터 4개뿐). 공시는 "최근 3년"만 노출되고 응답 자체엔 기준연도 필드가 없어 보임 — 실제 응답 샘플에서 연도 필드 유무를 1차 수집 검증 때 재확인. 없으면 `year`는 **수집 실행일 기준 태깅**(academyinfo의 `latest` 스코프 방식과 동일).

## 1. `school_master` — 학교 마스터 (apiType=0, 학교기본정보)

| 컬럼 | 원본 항목ID | 타입 | 비고 |
|---|---|---|---|
| `schul_code` | SCHUL_CODE | VARCHAR | **PK** |
| `schul_nm` | SCHUL_NM | VARCHAR | 학교명 |
| `schul_knd_sc_code` | SCHUL_KND_SC_CODE | VARCHAR(2) | 학교급 |
| `hs_knd_sc_nm` | HS_KND_SC_NM | VARCHAR | 학교특성(고교유형: 일반/특목/자사 등) — **입시반 핵심 필터 필드** |
| `fond_sc_code` | FOND_SC_CODE | VARCHAR | 설립구분 |
| `coedu_sc_code` | COEDU_SC_CODE | VARCHAR | 남녀공학 구분 |
| `dght_sc_code` | DGHT_SC_CODE | VARCHAR | 주야구분 |
| `atpt_ofcdc_org_code` / `atpt_ofcdc_org_nm` | ATPT_OFCDC_ORG_CODE/NM | VARCHAR | 시도교육청 |
| `ju_org_code` / `ju_org_nm` | JU_ORG_CODE/NM | VARCHAR | 교육지원청 |
| `adrcd_cd` / `adrcd_nm` | ADRCD_CD/NM | VARCHAR | 지역 |
| `adrcd_id` | ADRCD_ID | VARCHAR | 법정동코드 |
| `sido_code` / `sgg_code` | — (수집 파라미터에서 태깅) | VARCHAR | 수집 시 요청 파라미터 그대로 보존 — 지역 스코프 재현용 |
| `adres_brkdn` / `dtlad_brkdn` / `zip_code` | ADRES_BRKDN/DTLAD_BRKDN/ZIP_CODE | VARCHAR | 주소 |
| `schul_rdnma` / `schul_rdnda` / `schul_rdnzc` | SCHUL_RDNMA/DA/ZC | VARCHAR | 도로명 주소 |
| `lttud` / `lgtud` | LTTUD / LGTUD | DECIMAL | 위경도 |
| `user_telno` / `hmpg_adres` | USER_TELNO / HMPG_ADRES | VARCHAR | 연락처·홈페이지 |
| `bnhh_yn` / `absch_yn` / `absch_ymd` / `close_yn` | BNHH_YN/ABSCH_YN/ABSCH_YMD/CLOSE_YN | VARCHAR/DATE | 분교·폐교·휴교 상태 — **수집 시 활성교만 필터링 기준** |
| `fond_ymd` / `foas_memrd` | FOND_YMD / FOAS_MEMRD | DATE | 설립일·개교기념일 |
| `synced_at` | — | TIMESTAMP | 수집 실행 시각 |

나머지 원문 필드 전체(37개, `USER_TELNO_SW/GA` 등)는 `raw_json`에 보존, 위 표는 입시반 조회·필터에 실제 쓰이는 서브셋.

## 2. `school_enrollment_gender` — 성별 학생수 (apiType=63)

공통 헤더(§0) + 초중고 공통 지표만 추출:

| 컬럼 | 원본 항목ID | 비고 |
|---|---|---|
| `total_male` | COL_MSUM (초/중/고/그외 그룹) | 계(남) |
| `total_female` | COL_WSUM | 계(여) |
| `total_sum` | SUM | 총계 |
| 학년별(1~3, 초는 1~6) 남/여 | COL_M1~M6, COL_W1~W6 | 학년별 세부는 `raw_json`으로도 조회 가능 — 자주 쓰면 컬럼 추가 |

특/각종 학교급의 유초등부·중등부·고등부 세분 항목은 컬럼화 안 함 — `raw_json`만.

## 3. `school_class_student` — 학년별·학급별 학생수 (apiType=09)

공통 헤더 + :

| 컬럼 | 원본 항목ID | 비고 |
|---|---|---|
| `class_count_sum` | COL_C_SUM | 학급수(계) |
| `student_count_sum` | COL_S_SUM | 학생수(계) |
| `student_per_class` | COL_SUM | 학급당 학생수(계) |
| `teacher_count` | TEACH_CNT | 교사수 |
| `student_per_teacher` | TEACH_CAL | 수업교원 1인당 학생수 |

학년별 세부(1~6학년 학급수/학생수/학급당학생수)는 1차엔 `raw_json`만 — 필요해지면 wide 컬럼 추가.

## 4. `school_admission` — 입학생 현황 (apiType=51)

학교급마다 필드셋이 완전히 다름(초: 적령아동/유예과령/조기입학, 중고: 졸업자유형별, 특: 장애유형별) — **정규화 컬럼은 최소화, `raw_json` 위주 조회 테이블**로 설계.

공통 헤더 + :

| 컬럼 | 비고 |
|---|---|
| `admission_total` | 학교급별 합계 필드(초=`TOT_SUM`, 중고=`ALL_SUM`)를 적재 시 매핑해 단일 컬럼으로 통일 — 학교급 무관 "총 입학생수" 조회용 |

세부 유형별 분석(예: 중·고 검정고시 입학자 비율)은 `raw_json` JSON 경로 쿼리로 처리.

## 5. `school_transfer_dropout` — 전출입·학업중단 (apiType=10)

공통 헤더 + :

| 컬럼 | 원본 항목ID | 비고 |
|---|---|---|
| `move_in_sum` | MVIN_SUM | 전입학생수(계) |
| `move_out_sum` | MVT_SUM | 전출학생수(계) |
| `student_sum` | STDNT_SUM | 전체학생수(계) |
| `dght_crse_sc_code` | DGHT_CRSE_SC_CODE | 주야과정구분 |

학년별 세부는 `raw_json`.

## 6. 관계

```
school_master (1) ──< school_enrollment_gender (N, 연도별)
               ├──< school_class_student
               ├──< school_admission
               └──< school_transfer_dropout
```

FK: 전부 `schul_code` + `year` 복합키로 연도별 이력 추적. `school_master`는 `schul_code` 단일 PK, 최신 상태만 유지(변경 이력 필요 시 별도 `school_master_history`는 스코프 확정 후 검토).

## 7. 열린 사항

- 응답 실물에서 연도 필드 존재 여부 — 1차 수집 PoC로 확인 후 §0 `year` 처리 방식 확정.
- `raw_json` 저장 엔진: 서버 MySQL 기준이면 JSON 컬럼 지원 버전(5.7+) 확인 — 미지원 시 TEXT + 애플리케이션 레벨 파싱.
- 우선순위 "중간"(수업일수·전출입 이미 반영·장학금·동아리·방과후) apiType은 스코프 확정 후 3~5 패턴 그대로 테이블 추가.

## 8. 2026-09-15 PoC 확정 사항

- RDS에는 `SCHOOLINFO_DB`를 사용하며 모든 테이블은 InnoDB·`utf8mb4_unicode_ci`다.
- 학교 마스터와 지표 테이블은 최신 스냅샷을 `schul_code` 단일 PK로 upsert한다. API의 기준연도 필드가 있으면 `reporting_year`에 기록하고, 수집 실행 이력은 `schoolinfo_sync_runs`에서 별도로 보존한다.
- 지표 응답에 마스터에 없는 학교 코드가 있으면 최소 마스터 스텁을 먼저 적재해 FK를 유지한다. 소스에 없는 기존 마스터는 삭제하지 않는다.
- `school_master.raw_json`을 포함해 모든 원문은 MySQL `JSON`으로 저장한다. 지역·학교급 조회는 `(sido_code, sgg_code, schul_knd_sc_code)` 인덱스를 사용한다.
