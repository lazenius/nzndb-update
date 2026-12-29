import importlib.util
import socket
import unittest
from http.client import IncompleteRead, RemoteDisconnected
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

BASE_DIR = Path(__file__).resolve().parents[1]
MODULE_PATH = BASE_DIR / 'include' / 'common.py'


def load_module():
    spec = importlib.util.spec_from_file_location('academyinfo_common', MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CommonFetchXmlTest(unittest.TestCase):
    def test_fetch_xml_retries_http_429_then_succeeds(self):
        module = load_module()
        sleeps = []
        logs = []
        attempts = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return b'<xml />'

        def fake_urlopen(url, timeout=120):
            attempts.append((url, timeout))
            if len(attempts) < 3:
                raise HTTPError(url, 429, 'Too Many Requests', None, None)
            return FakeResponse()

        module.ensure_config_loaded = lambda: None
        module.build_url = lambda service_host, endpoint_path, params: 'https://example.test/api'
        module.urlopen = fake_urlopen
        module.time.sleep = lambda seconds: sleeps.append(seconds)
        module.log = lambda message: logs.append(message)

        url, payload = module.fetch_xml('service', '/endpoint', {'serviceKey': 'k'})

        self.assertEqual('https://example.test/api', url)
        self.assertEqual(b'<xml />', payload)
        self.assertEqual([2, 5], sleeps)
        self.assertEqual(3, len(attempts))
        self.assertEqual([
            '재시도 예정: HTTP 429 /endpoint attempt=1',
            '재시도 예정: HTTP 429 /endpoint attempt=2',
        ], logs)

    def run_fetch(self, outcomes):
        # outcomes: ('open', 예외) | ('read', 예외) | ('ok', 본문). 마지막 항목은 이후 시도에도 반복
        module = load_module()
        sleeps = []
        logs = []
        attempts = []

        def fake_urlopen(url, timeout=120):
            stage, value = outcomes[min(len(attempts), len(outcomes) - 1)]
            attempts.append(url)
            if stage == 'open':
                raise value
            response = mock.MagicMock()
            response.__enter__.return_value = response
            if stage == 'read':
                response.read.side_effect = value
            else:
                response.read.return_value = value
            return response

        module.ensure_config_loaded = lambda: None
        module.build_url = lambda service_host, endpoint_path, params: 'https://example.test/api?serviceKey=secret'
        module.log = logs.append

        result = error = None
        with mock.patch.object(module, 'urlopen', fake_urlopen), \
                mock.patch.object(module.time, 'sleep', sleeps.append):
            try:
                result = module.fetch_xml('service', '/endpoint', {})
            except Exception as exc:
                error = exc

        self.assertNotIn('secret', ''.join(logs))
        self.assertNotIn('example.test', ''.join(logs))
        return result, error, len(attempts), sleeps, logs

    def test_fetch_xml_retries_disconnect_then_succeeds(self):
        result, error, attempts, sleeps, logs = self.run_fetch([
            ('open', RemoteDisconnected('Remote end closed connection without response')),
            ('ok', b'<xml />'),
        ])

        self.assertIsNone(error)
        self.assertEqual(b'<xml />', result[1])
        self.assertEqual(2, attempts)
        self.assertEqual([2], sleeps)
        self.assertEqual(['재시도 예정: 연결 오류 /endpoint attempt=1 error=RemoteDisconnected'], logs)

    def test_fetch_xml_retries_failure_during_read_then_succeeds(self):
        for failure in (ConnectionResetError(), IncompleteRead(b'<x'), socket.timeout(), TimeoutError()):
            with self.subTest(failure=type(failure).__name__):
                result, error, attempts, sleeps, _ = self.run_fetch([
                    ('read', failure),
                    ('ok', b'<xml />'),
                ])

                self.assertIsNone(error)
                self.assertEqual(b'<xml />', result[1])
                self.assertEqual(2, attempts)
                self.assertEqual([2], sleeps)

    def test_fetch_xml_raises_after_last_attempt(self):
        failure = RemoteDisconnected('closed')
        _, error, attempts, sleeps, _ = self.run_fetch([('open', failure)])

        self.assertIs(failure, error)
        self.assertEqual(5, attempts)
        self.assertEqual([2, 5, 15, 30], sleeps)

    def test_fetch_xml_raises_non_retryable_http_error_immediately(self):
        failure = HTTPError('https://example.test/api', 403, 'Forbidden', None, None)
        _, error, attempts, sleeps, logs = self.run_fetch([('open', failure)])

        self.assertIs(failure, error)
        self.assertEqual(1, attempts)
        self.assertEqual([], sleeps)
        self.assertEqual([], logs)


if __name__ == '__main__':
    unittest.main()
