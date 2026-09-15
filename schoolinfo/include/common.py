import importlib.util
import json
import os
import time
from datetime import datetime
from pathlib import Path

import pymysql
import requests


BASE_DIR = Path(__file__).resolve().parents[1]
INCLUDE_DIR = Path(__file__).resolve().parent
API_URL = 'https://www.schoolinfo.go.kr/openApi.do'
DB_NAME = 'SCHOOLINFO_DB'
RETRY_DELAYS = (0, 2, 5, 15)


class SchoolinfoApiError(RuntimeError):
    pass


def load_config():
    module_path = INCLUDE_DIR / 'common_local.py'
    if not module_path.exists():
        return None
    spec = importlib.util.spec_from_file_location('schoolinfo_common_local', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def config_value(name, default=None):
    value = os.environ.get(name)
    if value:
        return value
    config = load_config()
    if config is not None:
        return getattr(config, name, default)
    return default


def build_params(api_type, sido_code, sgg_code, schul_knd_code, pban_year=None):
    api_key = config_value('SCHOOLINFO_API_KEY')
    if not api_key:
        raise SchoolinfoApiError('SCHOOLINFO_API_KEY 설정이 없습니다.')
    required = {
        'apiType': api_type,
        'sidoCode': sido_code,
        'sggCode': sgg_code,
        'schulKndCode': schul_knd_code,
    }
    if any(not str(value).strip() for value in required.values()):
        raise ValueError('apiType, sidoCode, sggCode, schulKndCode는 모두 필수입니다.')
    params = {'apiKey': api_key, **required}
    if api_type != '0':
        if not pban_year or not str(pban_year).isdigit() or len(str(pban_year)) != 4:
            raise ValueError('지표 API에는 4자리 pbanYr 공시연도가 필요합니다.')
        params['pbanYr'] = str(pban_year)
    return params


def parse_response(payload):
    if not isinstance(payload, dict):
        raise SchoolinfoApiError('JSON 응답이 객체가 아닙니다.')
    if payload.get('resultCode') != 'success':
        raise SchoolinfoApiError(payload.get('resultMsg') or '학교알리미 API 호출 실패')
    rows = payload.get('list')
    if not isinstance(rows, list):
        raise SchoolinfoApiError('성공 응답에 list 배열이 없습니다.')
    if not all(isinstance(row, dict) for row in rows):
        raise SchoolinfoApiError('list 배열에 객체가 아닌 값이 있습니다.')
    return rows


def normalize_int(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return int(float(str(value).replace(',', '').strip()))
    except (TypeError, ValueError):
        return None


def fetch_rows(api_type, sido_code, sgg_code, schul_knd_code, pban_year=None):
    params = build_params(api_type, sido_code, sgg_code, schul_knd_code, pban_year)
    error = None
    for delay in RETRY_DELAYS:
        if delay:
            time.sleep(delay)
        try:
            response = requests.get(API_URL, params=params, timeout=60)
            if response.status_code in (429, 502, 503, 504):
                error = SchoolinfoApiError(f'HTTP {response.status_code}')
                continue
            response.raise_for_status()
            return parse_response(response.json())
        except (requests.RequestException, ValueError, SchoolinfoApiError) as exc:
            error = exc
    raise SchoolinfoApiError(f'학교알리미 API 호출 실패: {error}')


def connect_db(database=DB_NAME, autocommit=False):
    required = ('DB_HOST', 'DB_USER', 'DB_PASS')
    settings = {name: config_value(name) for name in required}
    missing = [name for name, value in settings.items() if not value]
    if missing:
        raise RuntimeError(f'RDS 설정이 없습니다: {", ".join(missing)}')
    kwargs = {
        'host': settings['DB_HOST'],
        'user': settings['DB_USER'],
        'password': settings['DB_PASS'],
        'port': int(config_value('DB_PORT', 3306)),
        'database': database,
        'charset': 'utf8mb4',
        'autocommit': autocommit,
        'cursorclass': pymysql.cursors.DictCursor,
    }
    ssl_ca = config_value('DB_SSL_CA')
    if ssl_ca:
        kwargs['ssl'] = {'ca': ssl_ca}
    return pymysql.connect(**kwargs)


def utc_now():
    return datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
