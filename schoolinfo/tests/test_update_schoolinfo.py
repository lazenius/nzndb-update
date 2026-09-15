import json
import sys
import unittest
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))


class RowTransformationTest(unittest.TestCase):
    scope = {'sido_code': '41', 'sgg_code': '41150', 'schul_knd_code': '04'}

    def load_script(self):
        try:
            import update_schoolinfo
        except ImportError as error:
            self.fail(f'수집기 모듈을 불러올 수 없습니다: {error}')
        return update_schoolinfo

    def test_master_row_preserves_raw_json_and_scope(self):
        script = self.load_script()
        row = script.master_row({
            'SCHUL_CODE': 'S100', 'SCHUL_NM': '테스트고',
            'LTTUD': '37.7381234', 'LGTUD': '127.0471234',
            'ABSCH_YN': 'N',
        }, self.scope)

        self.assertEqual(row['schul_code'], 'S100')
        self.assertEqual(row['sido_code'], '41')
        self.assertEqual(row['sgg_code'], '41150')
        self.assertEqual(json.loads(row['raw_json'])['SCHUL_NM'], '테스트고')

    def test_indicator_row_rejects_missing_school_code(self):
        script = self.load_script()

        with self.assertRaises(ValueError):
            script.indicator_row('63', {'SUM': '42'}, self.scope)

    def test_gender_indicator_normalizes_totals(self):
        script = self.load_script()
        row = script.indicator_row('63', {
            'SCHUL_CODE': 'S100', 'COL_MSUM': '501', 'COL_WSUM': '499', 'SUM': '1,000',
        }, self.scope)

        self.assertEqual(row['total_male'], 501)
        self.assertEqual(row['total_female'], 499)
        self.assertEqual(row['total_sum'], 1000)

    def test_class_indicator_normalizes_counts(self):
        script = self.load_script()
        row = script.indicator_row('09', {
            'SCHUL_CODE': 'S100', 'COL_C_SUM': '30', 'COL_S_SUM': '900', 'TEACH_CNT': '60',
        }, self.scope)

        self.assertEqual(row['class_count_sum'], 30)
        self.assertEqual(row['student_count_sum'], 900)
        self.assertEqual(row['teacher_count'], 60)

    def test_missing_master_stub_keeps_indicator_school_code(self):
        script = self.load_script()
        row = script.master_stub_row('S999', self.scope)

        self.assertEqual(row['schul_code'], 'S999')
        self.assertEqual(row['schul_nm'], '')
        self.assertEqual(json.loads(row['raw_json'])['SCHUL_CODE'], 'S999')


if __name__ == '__main__':
    unittest.main()
