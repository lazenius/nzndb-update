<!-- 다음 세션 시작 메모 — 자동 생성, 수동 편집 금지 -->
> **마지막 세션:** 2026-12-12
> 로컬 전용 git (원격 없음) · 코드 커밋은 서버 `/var/www/html/update` 에서만
>
> **완료한 작업:**
> - 08-28 이후 로컬 문서 변경분(AGENTS·CHANGELOG·TODO·docs/plans·docs/specs·schoolinfo 스펙)을 서버에 반영·커밋·push
>
> **남은 작업:**
> - 서울·경기 전체 지역 순회 배치와 성능 최적화 후 cron 확장
> - 서버 루트 기획 문서 5종·superpowers 스펙 이동(서버 테스트 경로 수정 동반)
> - 서버 미추적 `career/include/common.py` 레거시 자격증명 폐기 확인 (서버 전용 — 로컬엔 파일 없음)
>
> **다음에 시작할 곳:** 서울·경기 전체 지역 순회 배치 설계·성능 검토.
<!-- /다음 세션 시작 메모 -->

- [ ] [보안] 서버 SSH post-quantum key exchange 미지원 경고 점검
- [ ] [보안] 서버 미추적 `career/include/common.py` 의 레거시 DB 자격증명 제거·용도 폐기 확인 (서버 전용)
- [ ] 서버 career, academyinfo 수집/DB 구축 계속 개발, cron 등록, 실유입 검증
- [ ] (나중에) career aptitude v1 검사번호 목록 확인 후 문항 캐시 확장 (서버 TODO 구버전에서 복원)
- [ ] 서버 루트 기획 문서 5종·`docs/superpowers/` 스펙을 로컬 구조(`docs/archive/`, `academyinfo/CRON_REDESIGN_2026-08-04.md`)로 이동 — 서버 `tests/test_monitoring_contract.py`·`academyinfo/README.md`가 루트 경로를 참조하므로 함께 수정 필요

### [CA-Proj] 학교알리미(schoolinfo) 수집 도메인 신설 — 완료 판정 조건: 서버 수집기 구현 + cron 등록 + DB 적재 검증 완료

- [x] 입시반 관심 지역(sidoCode/sggCode) 리스트 확정 — `schoolinfo/COLLECTION_PLAN.md` §1 (2026-09-17)
- [x] Codex: `schoolinfo/IMPLEMENTATION_SCOPE.md` Phase 0(apiKey 실호출·연도필드 확인·DB 인스턴스 결정) (2026-09-17)
- [x] Codex: Phase 1(고등학교 마스터 PoC) ~ Phase 3(지역 확장·cron 등록) (2026-09-17)
- [x] `admissions-db/AGENTS.md` §향후 예정에 `schoolinfo/` 도메인 반영 (2026-09-17)
- [ ] 서울·경기 전체 지역 순회 배치와 N+1 upsert 최적화 후 전체 범위 cron 확장

## 완료

> 이전 완료 이력은 `TODO.archive.md`.
