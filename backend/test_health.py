import os
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import main


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.engine = MagicMock()
        self.connection = self.engine.connect.return_value.__enter__.return_value
        self.connection.execute.return_value.scalar_one.return_value = 1
        self.enterContext(patch('main.build_engine', return_value=self.engine))

    def test_success_checks_database_on_every_request(self):
        with TestClient(main.app) as client:
            for _ in range(2):
                response = client.get('/api/health')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {'status': 'ok', 'database': 'connected'})
        self.assertEqual(self.engine.connect.call_count, 3)
        queries = [str(call.args[0]) for call in self.connection.execute.call_args_list]
        self.assertEqual(queries, ['SELECT 1'] * 3)
        self.engine.dispose.assert_called_once_with()

    def test_runtime_disconnect_and_recovery(self):
        with TestClient(main.app) as client:
            self.engine.connect.side_effect = OperationalError(None, None, Exception('private-detail'))
            response = client.get('/api/health')
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {
                'status': 'error',
                'database': 'disconnected',
                'reason': '数据库连接失败或查询超时',
            })
            self.engine.connect.side_effect = None
            self.assertEqual(client.get('/api/health').status_code, 200)

    def test_startup_failure_is_sanitized_and_disposes_engine(self):
        self.connection.execute.side_effect = RuntimeError('private-detail')
        with self.assertLogs(main.logger, level='ERROR') as logs:
            with self.assertRaisesRegex(RuntimeError, '服务启动失败：数据库健康检查执行失败') as error:
                with TestClient(main.app):
                    self.fail('数据库检查失败时不应启动')
        self.assertNotIn('private-detail', str(error.exception))
        self.assertNotIn('private-detail', '\n'.join(logs.output))
        self.engine.dispose.assert_called_once_with()


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('main.load_dotenv'))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.create_engine = self.enterContext(patch('main.create_engine'))

    def test_missing_variables(self):
        with self.assertRaises(main.ConfigurationError) as error:
            main.build_engine()
        for key in main.DB_KEYS:
            self.assertIn(key, str(error.exception))
        self.create_engine.assert_not_called()

    def test_invalid_port(self):
        os.environ.update(dict.fromkeys(main.DB_KEYS, 'test'))
        for port in ('0', '65536', '-1', 'abc', '3.5'):
            with self.subTest(port=port):
                os.environ['DB_PORT'] = port
                with self.assertRaisesRegex(main.ConfigurationError, 'DB_PORT'):
                    main.build_engine()
        self.create_engine.assert_not_called()


if __name__ == '__main__':
    unittest.main()
