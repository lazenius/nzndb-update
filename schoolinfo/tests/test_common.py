import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))


class CommonContractTest(unittest.TestCase):
    def load_common(self):
        try:
            from include import common
        except ImportError as error:
            self.fail(f'학교알리미 공통 모듈을 불러올 수 없습니다: {error}')
        return common

    def test_success_response_returns_list_rows(self):
        common = self.load_common()

        rows = common.parse_response({
            'resultCode': 'success',
            'resultMsg': '성공',
            'list': [{'SCHUL_CODE': 'S1'}],
        })

        self.assertEqual(rows, [{'SCHUL_CODE': 'S1'}])

    def test_failed_response_raises_api_error(self):
        common = self.load_common()

        with self.assertRaises(common.SchoolinfoApiError):
            common.parse_response({'resultCode': 'fail', 'resultMsg': '인증키 오류'})

    def test_request_params_require_full_scope_for_new_key(self):
        common = self.load_common()
        os.environ['SCHOOLINFO_API_KEY'] = 'configured-key'

        self.assertEqual(
            common.build_params('0', '41', '41150', '04'),
            {
                'apiKey': 'configured-key',
                'apiType': '0',
                'sidoCode': '41',
                'sggCode': '41150',
                'schulKndCode': '04',
            },
        )
        os.environ.pop('SCHOOLINFO_API_KEY', None)

    def test_blank_numeric_value_becomes_none(self):
        common = self.load_common()

        self.assertIsNone(common.normalize_int(''))
        self.assertEqual(common.normalize_int('1,024'), 1024)

    def test_indicator_request_requires_and_sends_reporting_year(self):
        common = self.load_common()
        os.environ['SCHOOLINFO_API_KEY'] = 'configured-key'

        with self.assertRaises(ValueError):
            common.build_params('63', '41', '41150', '04')
        self.assertEqual(
            common.build_params('63', '41', '41150', '04', pban_year='2026')['pbanYr'],
            '2026',
        )
        os.environ.pop('SCHOOLINFO_API_KEY', None)

    def test_rds_connection_uses_configured_ca_bundle(self):
        common = self.load_common()
        os.environ.update({'DB_HOST': 'db.example', 'DB_USER': 'user', 'DB_PASS': 'pass', 'DB_SSL_CA': '/tmp/rds-ca.pem'})
        with patch('include.common.pymysql.connect') as connect:
            common.connect_db()
        self.assertEqual(connect.call_args.kwargs['ssl'], {'ca': '/tmp/rds-ca.pem'})
        for key in ('DB_HOST', 'DB_USER', 'DB_PASS', 'DB_SSL_CA'):
            os.environ.pop(key, None)


if __name__ == '__main__':
    unittest.main()
