# 학교알리미 OpenAPI 명세

> 원본 자료: `OpenAPI_Developer_Guide.pdf`, `학교알리미_OpenAPI_출력값.xlsx`, `시도시군구코드.xlsx` — 전부 이 폴더(`schoolinfo/`)에 원본자료·저작문서 같이 보관 (`academyinfo`/`career`와 동일 flat 배치).
> 수집 범위 원칙: **입시반 관심 지역 + 학교정보 중심** — 전국 전체 학교급 전수 수집이 아니라 지역(sidoCode/sggCode)·학교급(schulKndCode) 스코프를 좁혀 호출한다.

## 1. 인증

- 카카오 계정 소셜로그인으로 인증키(`apiKey`) 발급 (`OPENAPI > 로그인 > 소셜미디어 로그인` → `OPENAPI > 마이페이지`에서 확인).
- 인증키는 계정 단위 1개. 만료·갱신 정책은 가이드에 명시 없음 — 운영 중 401/403 발생 시 마이페이지 재확인.
- 발급된 키는 `_lab/secrets.local.md`에 등록 후 서버 `schoolinfo/include/common_local.py`로 동기화 (기존 도메인과 동일 절차).

## 2. 공통 요청 스펙

| 항목 | 값 |
|---|---|
| Base URL | `https://www.schoolinfo.go.kr/openApi.do` |
| 제공방식 | REST (GET 쿼리스트링) |
| 데이터포맷 | JSON |
| 요청제한횟수 | 제한없음 (가이드 기준, 카테고리별 상이할 수 있어 실사용 중 재확인) |
| 적재주기 | 연간 (학교알리미 연 1회 이상 공시 원칙) |
| 자료 범위 | **최근 3년만 OpenAPI 제공.** 3년 이전 자료는 에듀데이터서비스(EDSS) 별도 신청 필요 |
| 이용허락조건 | 공공누리 제1유형(출처표시) |

### 요청 파라미터 (전 API 공통)

| 변수명 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `apiKey` | STRING | Y | 인증키 |
| `apiType` | STRING | Y | API 종류 코드 (§4 표 참고) |
| `sidoCode` | STRING | Y | 시도코드 — `시도시군구코드.xlsx` 참고, 전체는 `00` |
| `sggCode` | STRING | Y | 시군구코드 — 동일 파일, 전체는 `00000` |
| `schulKndCode` | STRING | Y | 학교급구분 — `02`초등 `03`중등 `04`고등 `05`특수 `06`그외 `07`각종 |
| `pbanYr` | STRING | 지표 API는 Y | 공시연도 4자리. 학교기본정보(`0`)에는 보내지 않고, 성별학생수 등 지표 API에는 실제 제공 연도를 명시한다. |

요청 URL 형식:

```
https://www.schoolinfo.go.kr/openApi.do?apiKey={인증키}&apiType={API종류}&sidoCode={시도코드}&sggCode={시군구코드}&schulKndCode={학교급구분}
```

예시 — 서울특별시 종로구 초등학교 기본현황:

```
https://www.schoolinfo.go.kr/openApi.do?apiKey=APIKEY&apiType=0&sidoCode=11&sggCode=11110&schulKndCode=02
```

응답 형식(공통 래퍼):

```json
{"resultCode": "success", "resultMsg": "성공", "list": [ { ...항목별 필드... }, ... ]}
```

## 3. 지역 코드 — `시도시군구코드.xlsx`

- 시도 16개 + 전체(`00`), 시군구 259행(전체 포함).
- 시도코드 목록: `00`전체 `11`서울 `12`전남광주통합특별시 `26`부산 `27`대구 `28`인천 `30`대전 `31`울산 `36`세종 `41`경기 `43`충북 `44`충남 `47`경북 `48`경남 `50`제주 `51`강원 `52`전북.
- 입시반 관심 지역만 스코프 지정 시 이 표에서 sidoCode/sggCode 조합을 선별해 배치 목록으로 관리 (예: `schoolinfo/COLLECTION_PLAN.md`에 대상 지역 리스트 고정).

## 4. API 종류(`apiType`) 전체 목록 — 3분야 35종

`(번호)` = `apiType` 값. **우선순위**는 입시반 관심(지역·학교 프로필) 기준 임의 태깅 — 최종 수집 스코프는 `COLLECTION_PLAN.md`에서 확정.

### 학사/학생

| apiType | 항목명 | 우선순위 |
|---|---|---|
| 0 | 학교기본정보 | **필수** — 학교 마스터 |
| 62 | 학교 현황 | 높음 |
| 63 | 성별 학생수 | 높음 |
| 09 | 학년별·학급별 학생수 | 높음 |
| 10 | 전·출입 및 학업중단 학생 수 | 중간 |
| 51 | 입학생 현황 | **높음** — 입시반 핵심 관심사 |
| 22 | 직위별 교원 현황 | 낮음 |
| 64 | 자격종별 교원 현황 | 낮음 |
| 24 | 표시과목별 교원 현황 | 낮음 |
| 94 | 대상별 학교폭력 예방교육 실적 | 낮음 |
| 8 | 수업일수 및 수업시수 현황 | 중간 |
| 4 | 자유학기제 운영에 관한 사항 | 낮음(중등 한정) |

### 재정/시설/설비

| apiType | 항목명 | 우선순위 |
|---|---|---|
| 16 | 학교용지 현황 | 낮음 |
| 17 | 교사(校舍) 현황 | 낮음 |
| 18 | 학생교육활동에 필요한 지원시설 현황 | 낮음 |
| 20 | 학교시설 개방에 관한 사항 | 낮음 |
| 21 | 장애인 편의시설 현황 | 낮음 |
| 27 | 학교회계 예·결산서(국공립) | 낮음 |
| 28 | 사립학교 교비회계 예·결산서 | 낮음 |
| 30 | 학교발전기금 | 낮음 |
| 42 | 환경위생관리 현황 | 낮음 |
| 44 | 시설안전 점검 현황 | 낮음 |
| 73 | 교복 구매 유형 및 단가 | 낮음 |
| 67 | 교육운영 특색사업 계획 | 중간 |

### 보건/복지

| apiType | 항목명 | 우선순위 |
|---|---|---|
| 34 | 급식 실시 현황 | 낮음 |
| 35 | 급식비 집행 실적 | 낮음 |
| 38 | 보건관리 현황 | 낮음 |
| 43 | 안전교육 계획 및 실시현황 | 낮음 |
| 55 | 장학금 수혜 현황 | 중간 |
| 56 | 동아리 활동 현황 | 중간 |
| 58 | 학교도서관 현황 | 낮음 |
| 59 | 방과후학교 운영 계획 및 운영·지원현황 | 중간 |
| 61 | 학생·학부모 상담계획 및 실시 현황 | 낮음 |
| 68 | 직원 현황 | 낮음 |
| 90 | 학생의 체력 증진에 관한 사항 | 낮음 |

> 대학진학률·진로 데이터는 이 35종 목록에 없음 — 학교알리미 OpenAPI 제공 범위 밖. 필요 시 `career`(커리어넷) 도메인 또는 별도 원천 검토.

## 5. 학교기본정보(apiType=0) — 출력 필드 전체 (학교 마스터 스키마 기준)

| 항목명 | 항목 ID | 비고 |
|---|---|---|
| 시도교육청 | ATPT_OFCDC_ORG_NM | |
| 시도교육청코드 | ATPT_OFCDC_ORG_CODE | |
| 교육지원청 | JU_ORG_NM | |
| 교육지원청코드 | JU_ORG_CODE | |
| 지역 | ADRCD_NM | |
| 지역코드 | ADRCD_CD | |
| 소재지구분코드 | LCTN_SC_CODE | |
| 정보공시 학교코드 | SCHUL_CODE | **PK 후보** |
| 학교명 | SCHUL_NM | |
| 학교급코드 | SCHUL_KND_SC_CODE | |
| 설립구분 | FOND_SC_CODE | |
| 학교특성 | HS_KND_SC_NM | 고교 유형(일반/특목/자사 등) — 입시반 관심 필드 |
| 분교여부 | BNHH_YN | |
| 설립유형 | SCHUL_FOND_TYP_CODE | |
| 주야구분 | DGHT_SC_CODE | |
| 개교기념일 | FOAS_MEMRD | |
| 설립일 | FOND_YMD | |
| 법정동코드 | ADRCD_ID | |
| 주소내역 | ADRES_BRKDN | |
| 상세주소내역 | DTLAD_BRKDN | |
| 우편번호 | ZIP_CODE | |
| 학교도로명 우편번호 | SCHUL_RDNZC | |
| 학교도로명 주소 | SCHUL_RDNMA | |
| 학교도로명 상세주소 | SCHUL_RDNDA | |
| 위도 | LTTUD | |
| 경도 | LGTUD | |
| 전화번호 | USER_TELNO | |
| 전화번호(교무실) | USER_TELNO_SW | |
| 전화번호(행정실) | USER_TELNO_GA | |
| 팩스번호 | PERC_FAXNO | |
| 홈페이지 주소 | HMPG_ADRES | |
| 남녀공학 구분 | COEDU_SC_CODE | |
| 폐교여부 | ABSCH_YN | |
| 폐교일자 | ABSCH_YMD | |
| 휴교여부 | CLOSE_YN | |
| 학교과정구분값(2-3-4) | SCHUL_CRSE_SC_VALUE | 학교급 `각종`에만 존재 |
| 학교과정구분명(초-중-고) | SCHUL_CRSE_SC_VALUE_NM | 학교급 `각종`에만 존재 |

나머지 34종 항목별 출력 필드는 `학교알리미_OpenAPI_출력값.xlsx`의 동명 시트에서 동일 형식(번호/항목명/항목ID/학교급)으로 확인 — 스코프 확정된 apiType부터 `DB_SCHEMA.md`에 순차 반영.

## 6. 호출 예제 (java, 가이드 원문)

```java
String url = "https://www.schoolinfo.go.kr/openApi.do?";
String apiKey = "apiKey=APIKEY";
String param = "&apiType=0&sidoCd=11&sggCd=11110&schulKndCode=02";

RestTemplate restTemplate = new RestTemplate();
String jsonString = restTemplate.getForObject(url + apiKey + param, String.class);
```

파이썬 수집기(`update_schoolinfo.py`)는 `requests` + `json` 파싱으로 동일 흐름 구현 — XML 파싱 위주였던 `academyinfo`/`career`의 `common.py`와 달리 이 도메인은 JSON 응답이라 파서를 새로 작성한다.
