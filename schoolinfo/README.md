# 학교알리미 수집기

학교알리미 OpenAPI에서 서울·경기 고등학교 공시정보를 RDS `SCHOOLINFO_DB`에 적재한다. 코드는 서버 `/var/www/html/update/schoolinfo`에만 둔다.

## 실행

```bash
python3 update_schoolinfo.py init-db
python3 update_schoolinfo.py sync-scope --api-type 0 --sido 41 --sgg 41150 --schul-knd 04
python3 update_schoolinfo.py sync-scope --api-type 63 --sido 41 --sgg 41150 --schul-knd 04 --pban-year 2026
```

지표 API는 항목별 공시연도 `--pban-year`가 필요하다. 시군구 1회 호출의 `list` 전체를 적재하며, 학교별 API 반복 호출은 하지 않는다.
