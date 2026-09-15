#!/usr/bin/env python3
import argparse
import json
from datetime import datetime

from include import common


API_TYPES = ('0', '63', '09', '51', '10')

CREATE_STATEMENTS = (
    """CREATE TABLE IF NOT EXISTS school_master (
        schul_code varchar(30) NOT NULL, schul_nm varchar(200) NOT NULL DEFAULT '',
        schul_knd_sc_code varchar(2) NOT NULL DEFAULT '', hs_knd_sc_nm varchar(100) NOT NULL DEFAULT '',
        fond_sc_code varchar(20) NOT NULL DEFAULT '', coedu_sc_code varchar(20) NOT NULL DEFAULT '',
        atpt_ofcdc_org_code varchar(20) NOT NULL DEFAULT '', atpt_ofcdc_org_nm varchar(100) NOT NULL DEFAULT '',
        ju_org_code varchar(20) NOT NULL DEFAULT '', ju_org_nm varchar(100) NOT NULL DEFAULT '',
        adrcd_cd varchar(20) NOT NULL DEFAULT '', adrcd_nm varchar(100) NOT NULL DEFAULT '',
        sido_code varchar(2) NOT NULL, sgg_code varchar(5) NOT NULL,
        lttud decimal(10,7) NULL, lgtud decimal(10,7) NULL,
        absch_yn varchar(1) NOT NULL DEFAULT '', close_yn varchar(1) NOT NULL DEFAULT '',
        raw_json json NOT NULL, last_seen_at datetime NOT NULL,
        PRIMARY KEY (schul_code), KEY school_region_idx (sido_code, sgg_code, schul_knd_sc_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
    """CREATE TABLE IF NOT EXISTS school_enrollment_gender (
        schul_code varchar(30) NOT NULL, reporting_year char(4) NULL,
        total_male int unsigned NULL, total_female int unsigned NULL, total_sum int unsigned NULL,
        raw_json json NOT NULL, collected_at datetime NOT NULL,
        PRIMARY KEY (schul_code), KEY gender_year_school_idx (reporting_year, schul_code),
        CONSTRAINT school_gender_fk FOREIGN KEY (schul_code) REFERENCES school_master (schul_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
    """CREATE TABLE IF NOT EXISTS school_class_student (
        schul_code varchar(30) NOT NULL, reporting_year char(4) NULL,
        class_count_sum int unsigned NULL, student_count_sum int unsigned NULL,
        student_per_class decimal(8,2) NULL, teacher_count int unsigned NULL, student_per_teacher decimal(8,2) NULL,
        raw_json json NOT NULL, collected_at datetime NOT NULL,
        PRIMARY KEY (schul_code), KEY class_year_school_idx (reporting_year, schul_code),
        CONSTRAINT school_class_fk FOREIGN KEY (schul_code) REFERENCES school_master (schul_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
    """CREATE TABLE IF NOT EXISTS school_admission (
        schul_code varchar(30) NOT NULL, reporting_year char(4) NULL, admission_total int unsigned NULL,
        raw_json json NOT NULL, collected_at datetime NOT NULL, PRIMARY KEY (schul_code),
        KEY admission_year_school_idx (reporting_year, schul_code),
        CONSTRAINT school_admission_fk FOREIGN KEY (schul_code) REFERENCES school_master (schul_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
    """CREATE TABLE IF NOT EXISTS school_transfer_dropout (
        schul_code varchar(30) NOT NULL, reporting_year char(4) NULL,
        move_in_sum int unsigned NULL, move_out_sum int unsigned NULL, student_sum int unsigned NULL,
        raw_json json NOT NULL, collected_at datetime NOT NULL, PRIMARY KEY (schul_code),
        KEY transfer_year_school_idx (reporting_year, schul_code),
        CONSTRAINT school_transfer_fk FOREIGN KEY (schul_code) REFERENCES school_master (schul_code)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
    """CREATE TABLE IF NOT EXISTS schoolinfo_sync_runs (
        id bigint unsigned NOT NULL AUTO_INCREMENT, api_type varchar(3) NOT NULL,
        sido_code varchar(2) NOT NULL, sgg_code varchar(5) NOT NULL, schul_knd_code varchar(2) NOT NULL,
        started_at datetime NOT NULL, finished_at datetime NULL, status varchar(10) NOT NULL,
        response_count int unsigned NOT NULL DEFAULT 0, upserted_count int unsigned NOT NULL DEFAULT 0,
        error_summary varchar(500) NOT NULL DEFAULT '', PRIMARY KEY (id),
        KEY sync_scope_idx (sido_code, sgg_code, schul_knd_code, api_type, started_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
)


def text(item, key):
    value = item.get(key)
    return '' if value is None else str(value).strip()


def decimal_or_none(value):
    value = text({'value': value}, 'value').replace(',', '')
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def reporting_year(item):
    for key in ('SCHOOL_YEAR', 'YEAR', 'STDR_YEAR', 'PBLANC_YR'):
        value = text(item, key)
        if len(value) == 4 and value.isdigit():
            return value
    return None


def master_row(item, scope):
    code = text(item, 'SCHUL_CODE')
    if not code:
        raise ValueError('학교기본정보에 SCHUL_CODE가 없습니다.')
    return {
        'schul_code': code, 'schul_nm': text(item, 'SCHUL_NM'),
        'schul_knd_sc_code': text(item, 'SCHUL_KND_SC_CODE'), 'hs_knd_sc_nm': text(item, 'HS_KND_SC_NM'),
        'fond_sc_code': text(item, 'FOND_SC_CODE'), 'coedu_sc_code': text(item, 'COEDU_SC_CODE'),
        'atpt_ofcdc_org_code': text(item, 'ATPT_OFCDC_ORG_CODE'), 'atpt_ofcdc_org_nm': text(item, 'ATPT_OFCDC_ORG_NM'),
        'ju_org_code': text(item, 'JU_ORG_CODE'), 'ju_org_nm': text(item, 'JU_ORG_NM'),
        'adrcd_cd': text(item, 'ADRCD_CD'), 'adrcd_nm': text(item, 'ADRCD_NM'),
        'sido_code': scope['sido_code'], 'sgg_code': scope['sgg_code'],
        'lttud': decimal_or_none(item.get('LTTUD')), 'lgtud': decimal_or_none(item.get('LGTUD')),
        'absch_yn': text(item, 'ABSCH_YN'), 'close_yn': text(item, 'CLOSE_YN'),
        'raw_json': common.json_text(item), 'last_seen_at': common.utc_now(),
    }


def master_stub_row(schul_code, scope):
    if not str(schul_code).strip():
        raise ValueError('학교 코드가 없는 마스터 스텁을 만들 수 없습니다.')
    return master_row({'SCHUL_CODE': str(schul_code).strip()}, scope)


def indicator_row(api_type, item, scope):
    code = text(item, 'SCHUL_CODE')
    if not code:
        raise ValueError(f'apiType={api_type} 응답에 SCHUL_CODE가 없습니다.')
    row = {'schul_code': code, 'reporting_year': reporting_year(item), 'raw_json': common.json_text(item), 'collected_at': common.utc_now()}
    if api_type == '63':
        row.update(total_male=common.normalize_int(item.get('COL_MSUM')), total_female=common.normalize_int(item.get('COL_WSUM')), total_sum=common.normalize_int(item.get('SUM')))
    elif api_type == '09':
        row.update(class_count_sum=common.normalize_int(item.get('COL_C_SUM')), student_count_sum=common.normalize_int(item.get('COL_S_SUM')), student_per_class=decimal_or_none(item.get('COL_SUM')), teacher_count=common.normalize_int(item.get('TEACH_CNT')), student_per_teacher=decimal_or_none(item.get('TEACH_CAL')))
    elif api_type == '51':
        row.update(admission_total=common.normalize_int(item.get('TOT_SUM') or item.get('ALL_SUM')))
    elif api_type == '10':
        row.update(move_in_sum=common.normalize_int(item.get('MVIN_SUM')), move_out_sum=common.normalize_int(item.get('MVT_SUM')), student_sum=common.normalize_int(item.get('STDNT_SUM')))
    else:
        raise ValueError(f'지원하지 않는 apiType: {api_type}')
    return row


def upsert(cursor, table, row):
    columns = tuple(row)
    placeholders = ', '.join(['%s'] * len(columns))
    updates = ', '.join(f'{column}=VALUES({column})' for column in columns if column != 'schul_code')
    cursor.execute(f'INSERT INTO {table} ({", ".join(columns)}) VALUES ({placeholders}) ON DUPLICATE KEY UPDATE {updates}', tuple(row[column] for column in columns))


def init_db():
    connection = common.connect_db(database=None, autocommit=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE IF NOT EXISTS {common.DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
            cursor.execute(f'USE {common.DB_NAME}')
            for statement in CREATE_STATEMENTS:
                cursor.execute(statement)
    finally:
        connection.close()


def sync_scope(api_type, sido_code, sgg_code, schul_knd_code='04', pban_year=None):
    scope = {'sido_code': sido_code, 'sgg_code': sgg_code, 'schul_knd_code': schul_knd_code}
    connection = common.connect_db(autocommit=False)
    run_id = None
    try:
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO schoolinfo_sync_runs (api_type, sido_code, sgg_code, schul_knd_code, started_at, status) VALUES (%s, %s, %s, %s, %s, %s)', (api_type, sido_code, sgg_code, schul_knd_code, common.utc_now(), 'running'))
            run_id = cursor.lastrowid
        connection.commit()
        rows = common.fetch_rows(api_type, sido_code, sgg_code, schul_knd_code, pban_year)
        with connection.cursor() as cursor:
            for item in rows:
                if api_type == '0':
                    upsert(cursor, 'school_master', master_row(item, scope))
                else:
                    schul_code = text(item, 'SCHUL_CODE')
                    cursor.execute('SELECT schul_code FROM school_master WHERE schul_code=%s', (schul_code,))
                    if cursor.fetchone() is None:
                        upsert(cursor, 'school_master', master_stub_row(schul_code, scope))
                    table = {'63': 'school_enrollment_gender', '09': 'school_class_student', '51': 'school_admission', '10': 'school_transfer_dropout'}[api_type]
                    upsert(cursor, table, indicator_row(api_type, item, scope))
            cursor.execute('UPDATE schoolinfo_sync_runs SET finished_at=%s, status=%s, response_count=%s, upserted_count=%s WHERE id=%s', (common.utc_now(), 'success', len(rows), len(rows), run_id))
        connection.commit()
        return len(rows)
    except Exception as error:
        connection.rollback()
        if run_id:
            with connection.cursor() as cursor:
                cursor.execute('UPDATE schoolinfo_sync_runs SET finished_at=%s, status=%s, error_summary=%s WHERE id=%s', (common.utc_now(), 'failed', str(error)[:500], run_id))
            connection.commit()
        raise
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description='학교알리미 수집기')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init-db')
    sync = commands.add_parser('sync-scope')
    sync.add_argument('--api-type', choices=API_TYPES, required=True)
    sync.add_argument('--sido', required=True)
    sync.add_argument('--sgg', required=True)
    sync.add_argument('--schul-knd', default='04', choices=('02', '03', '04', '05', '06', '07'))
    sync.add_argument('--pban-year', help='지표 API의 4자리 공시연도 (예: 2026)')
    args = parser.parse_args()
    if args.command == 'init-db':
        init_db()
    else:
        count = sync_scope(args.api_type, args.sido, args.sgg, args.schul_knd, args.pban_year)
        print(f'적재 완료: {count}건')


if __name__ == '__main__':
    main()
