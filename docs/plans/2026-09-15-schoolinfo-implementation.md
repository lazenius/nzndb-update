# Schoolinfo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 서울·경기 고등학교 학교알리미 데이터를 RDS에 멱등적으로 적재하는 수집기를 구축한다.

**Architecture:** `update_schoolinfo.py`는 시군구·API 종류별로 JSON 목록을 받아 한 번에 적재한다. `include/common.py`는 인증·HTTP 재시도·RDS 연결과 데이터 변환을 분리하고, 실행 이력으로 부분 실패를 남긴다.

**Tech Stack:** Python 3.9, requests, PyMySQL, MariaDB/MySQL RDS, unittest.

**Spec:** `docs/specs/2026-09-15-schoolinfo-implementation-design.md`

## Global Constraints

- 코드·테스트·실행은 `/var/www/html/update/schoolinfo`에서만 한다.
- 학교알리미 인증키와 RDS 자격증명은 git 제외 파일로만 읽고 출력하지 않는다.
- 호출 범위는 시군구 단위이며 API 응답 `list` 전체를 배치 upsert한다.
- 1차 대상은 고등학교와 apiType `0`, `63`, `9`, `51`, `10`이다.

---

### Task 1: 테스트 가능한 공통 모듈

**Files:**
- Create: `schoolinfo/tests/test_common.py`
- Create: `schoolinfo/include/common.py`
- Create: `schoolinfo/include/__init__.py`

**Interfaces:**
- Produces: `parse_response(payload)`, `build_params(api_type, sido_code, sgg_code, schul_knd_code)`, `normalize_int(value)`.

- [ ] Write failing tests for success/failed JSON, required request parameters, and blank numeric values.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_common.py'` and confirm module-import failure.
- [ ] Implement only the tested functions and retryable JSON request helper.
- [ ] Re-run the same test command and confirm all cases pass.

### Task 2: 스키마와 변환

**Files:**
- Create: `schoolinfo/tests/test_update_schoolinfo.py`
- Create: `schoolinfo/update_schoolinfo.py`

**Interfaces:**
- Consumes: `common.parse_response`, `common.normalize_int`.
- Produces: `CREATE_STATEMENTS`, `master_row(item, scope)`, `indicator_row(api_type, item, scope)`.

- [ ] Write failing tests for master JSON 보존, apiType별 정규화 수치, and school-code missing rejection.
- [ ] Run `python3 -m unittest discover -s tests -p 'test_update_schoolinfo.py'` and confirm failure.
- [ ] Implement DDL, parameterized upsert SQL, and row transformers.
- [ ] Re-run the test module and then the full suite.

### Task 3: 범위 실행과 실행 이력

**Files:**
- Modify: `schoolinfo/update_schoolinfo.py`
- Modify: `schoolinfo/tests/test_update_schoolinfo.py`

**Interfaces:**
- Produces: `sync_scope(api_type, sido_code, sgg_code, schul_knd_code)` and CLI `init-db`, `sync-scope`, `sync-poc`.

- [ ] Write failing tests proving one API response list generates one batch and failed requests become failed runs.
- [ ] Run the targeted test and confirm failure.
- [ ] Implement CLI, sync-run status transitions, bounded retry, and transaction-scoped batch upserts.
- [ ] Re-run all schoolinfo tests and confirm success.

### Task 4: RDS PoC 및 운영 문서

**Files:**
- Create (gitignored): `schoolinfo/include/common_local.py`, `schoolinfo/include/schoolinfo_api_key`
- Modify: `schoolinfo/README.md`, `schoolinfo/SERVICE_SPEC_STATUS.md`, `schoolinfo/COLLECTION_PLAN.md`, `schoolinfo/DB_SCHEMA.md`

- [ ] Create the RDS schema with `init-db` and verify its engine, charset, tables, and indexes.
- [ ] Run `sync-poc` for 의정부·동두천·양주 고등학교 only.
- [ ] Re-run the same PoC to prove idempotency, inspect one raw JSON record per table, and run `EXPLAIN` for the defined regional query.
- [ ] Record actual counts and API/year-field observations in the documents without secrets.
