# RFC-04 — 학교알리미(초중고 공시정보) 신규 수집 대상 도입

> 상태: **승인 — 경로 B(schoolinfo.go.kr 자체 OpenAPI, 카카오 인증) 확정**
> 작성: 2026-09-15 | 갱신: 2026-09-15 (경로 결정 반영)
> 대상 거버넌스: `admissions-db/AGENTS.md` §책임 범위 (도메인별 수집기 자산 추가)
> 관련: `academyinfo/`(대학알리미), `career/`(커리어넷) — 기존 도메인과 동일 패턴 신설

---

## 0. 한 줄 요약

`schoolinfo.go.kr`(학교알리미) 초·중·고 공시정보를 세 번째 수집 도메인 `schoolinfo/`로 추가한다. `academyinfo`(대학알리미)가 대학 단계 공시라면 이건 **초중고 단계 공시** — 입시반이 다루는 학생 출신교 배경·학교군 통계를 보강한다.

## 1. 도입 사유

- 입시 지원 판단에 지원자 출신 고교의 공시 지표(학생수, 교원현황, 진학률, 방과후·특기적성, 시설)가 참고 자료로 쓰인다.
- `academyinfo`(대학알리미)·`career`(커리어넷)는 이미 있는데 초중고 단계 공식 공시 데이터가 빠져 있다 — 같은 성격(정부 공시 OpenAPI) 수집기 자산의 공백.

## 2. 데이터 원천 — 경로 B 확정 (카카오 인증 가입 완료)

`schoolinfo.go.kr` 자체 OpenAPI. 카카오 계정으로 가입 완료.

- data.go.kr 경로(A, 15098092)는 **채택 안 함** — `academyinfo`/`career`의 `serviceKey` 방식과 인증 체계가 다르므로 이 도메인은 별도 인증 흐름을 갖는다. `include/common.py` 공통 모듈(XML 파싱·재시도)은 참고만 하고 인증부는 새로 작성.
- 인증 상세(발급 키/토큰 형태, 갱신 주기)는 `OpenAPI_Developer_Guide.pdf`(`schoolinfo/docs/`) 확인 후 `API_SPEC.md`에 반영.

공시 분야 3갈래(공식 구분): 학사·학생 / 재정·시설·설비 / 보건·복지.

## 3. SoT 영역 정의

기존 `admissions-db` 책임 범위(대학알리미·커리어넷 수집/적재) 확장 — 새 외부 시스템 계층 추가 아님, 같은 계층에 원천 하나 추가.

| 항목 | 결정 |
|---|---|
| 코드 SoT | 서버 `/var/www/html/update/schoolinfo` (기존 `academyinfo`/`career`와 동일 원칙) |
| 문서 SoT | `admissions-db/schoolinfo/*.md` (API_SPEC·DB_SCHEMA·COLLECTION_PLAN·IMPLEMENTATION_SCOPE 등) — `academyinfo`/`career`와 동일 flat 배치 |
| 원본 참고자료 (사이트 제공) | `schoolinfo/` — `학교알리미_OpenAPI_출력값.xlsx`, `시도시군구코드.xlsx`, `OpenAPI_Developer_Guide.pdf` (저작 md와 같은 폴더, 이미 확보됨) |
| 비밀값 | `schoolinfo/include/common_local.py` (서버 전용, git 제외) — 카카오 인증 키/토큰은 `_lab/CLAUDE.local.md`에 등록 후 서버 파일로 동기화 |

## 4. 신설 디렉터리 (진행 중) — `academyinfo`/`career`와 동일 flat 배치

```
admissions-db/
├── docs/
│   └── specs/
│       └── RFC-04-schoolinfo.md         # 저장소 전체 결정문서(RFC)만 루트 docs/에
└── schoolinfo/                          # 원본자료·저작문서 전부 도메인 폴더에 flat
    ├── OpenAPI_Developer_Guide.pdf      # 확보됨 (원본)
    ├── 학교알리미_OpenAPI_출력값.xlsx     # 확보됨 (원본)
    ├── 시도시군구코드.xlsx                # 확보됨 (원본)
    ├── API_SPEC.md                      # 완료 (저작)
    ├── DB_SCHEMA.md                     # 완료 (저작)
    ├── COLLECTION_PLAN.md               # 완료 (저작)
    ├── IMPLEMENTATION_SCOPE.md          # 작성 예정
    ├── README.md                        # 작성 예정
    └── SERVICE_SPEC_STATUS.md           # 작성 예정
```

**배치 규칙(최종 확정, 2026-09-15 재검토):** 처음엔 "원본자료=사이트 폴더 docs/, AI 저작문서=루트 docs/"로 쪼갰으나, 재검토 결과 (1) `academyinfo`/`career`와 배치 규칙이 달라져 저장소 안에서 도메인마다 다른 관례가 생기고 (2) 서로 자주 참조하는 원본·저작 문서가 repo 반대편으로 갈라지는 문제가 있어 **폐기**. 최종: 루트 `docs/`는 RFC 등 저장소 전체 결정문서 전용, 도메인 작업문서(원본+저작 전부)는 도메인 폴더 안에 flat — `academyinfo`/`career`와 완전히 동일한 배치. `docs/` 서브폴더 자체를 쓰지 않는다.

서버 쪽 실 코드(`update_schoolinfo.py`, `include/common.py`)는 `academyinfo`/`career`와 마찬가지로 서버에서만 작성 — 로컬엔 사본 두지 않는다.

## 5. 마이그레이션 영향

| 대상 | 영향 |
|---|---|
| `admissions-db/AGENTS.md` §향후 예정 | `schoolinfo/` 도메인 추가 반영 |
| 서버 crontab | 신규 등록 (기존 `academyinfo` 배치 재시도·429 처리 패턴 재사용) |
| `_lab/CLAUDE.local.md` | data.go.kr `schoolinfo` 서비스키 항목 추가 |
| GitHub `lazenius/nzndb-update` | 서버 저장소에 `schoolinfo/` 서브디렉터리 커밋 |

## 6. 승인 시 후속 (순서대로)

1. **완료** — 카카오 인증 가입, `schoolinfo/`에 개발자 가이드·출력값 명세·시도시군구코드 확보.
2. **완료** — `schoolinfo/API_SPEC.md` 작성 (인증·공통 파라미터·apiType 35종 전체·학교기본정보 필드).
3. **완료** — `schoolinfo/DB_SCHEMA.md` 초안 (`school_master` + 우선순위 4개 지표 테이블, 공통헤더+raw_json 하이브리드 설계).
4. **완료(부분)** — `schoolinfo/COLLECTION_PLAN.md` 초안 (고등학교 우선·apiType 순서·PoC 절차). **지역 스코프 표는 사용자 확정 대기.**
5. **완료** — `schoolinfo/IMPLEMENTATION_SCOPE.md` 작성 (Codex 인수인계용 Phase별 작업지시서 + 체크리스트). **실제 구현은 Codex가 서버에서 진행.**
6. (Codex) 서버에 `schoolinfo/` 디렉터리 생성, `update_schoolinfo.py` 뼈대 — 카카오 인증 흐름 신규 작성, JSON 파싱.
7. (Codex) 메타데이터(학교 마스터) 우선 적재 검증 → 지표 배치 수집 순으로 `academyinfo` 진행 순서 답습.
8. `admissions-db/AGENTS.md` §향후 예정에 `schoolinfo/` 추가.

## 7. 열린 질문 (사용자 결정 필요)

- 수집 범위: 전국 초중고 전체 vs 입시반 관심 지역/학교급(고등학교 위주) 한정?
- 갱신 주기: 학교알리미는 연 1회 공시 원칙 — `academyinfo` 대비 배치 규모가 훨씬 큼(전국 학교 수 기준) 고려해 지역/학교급 스코프 제한 여부 결정.
- 카카오 인증 토큰 만료/갱신 정책 — `OpenAPI_Developer_Guide.pdf` 확인 후 `_lab/CLAUDE.local.md` 등록 방식 결정.
