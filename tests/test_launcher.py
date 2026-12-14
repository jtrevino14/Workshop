import unittest
from scripts.launch_workflow import api_base, metadata, launch_and_wait


class LauncherTests(unittest.TestCase):
    def test_gateway_url(self):
        self.assertEqual(api_base('aap.example.com'), 'https://aap.example.com/api/controller/v2')
        self.assertEqual(api_base('https://aap.example.com/'), 'https://aap.example.com/api/controller/v2')
        with self.assertRaises(ValueError):
            api_base('http://aap.example.com')

    def test_metadata(self):
        self.assertEqual(metadata({'CI_COMMIT_SHA': 'abc'})['git_commit'], 'abc')
        self.assertTrue(metadata({'SIMULATE_DEPLOYMENT_FAILURE': 'true'})['simulate_deployment_failure'])
        with self.assertRaises(ValueError):
            metadata({'SIMULATE_DEPLOYMENT_FAILURE': 'maybe'})

    def test_success(self):
        replies = iter([{'id': 42}, {'status': 'running'}, {'status': 'successful'}])
        self.assertEqual(launch_and_wait(lambda *args: next(replies), 'https://aap/api', 1, {}, sleep=lambda _: None), 42)

    def test_failure(self):
        replies = iter([{'id': 42}, {'status': 'failed'}])
        with self.assertRaisesRegex(RuntimeError, 'ended with failed'):
            launch_and_wait(lambda *args: next(replies), 'https://aap/api', 1, {})

    def test_ignored_fields(self):
        with self.assertRaisesRegex(RuntimeError, 'ignored launch fields'):
            launch_and_wait(lambda *args: {'id': 42, 'ignored_fields': {'extra_vars': {}}}, 'https://aap/api', 1, {})

    def test_timeout(self):
        replies = iter([{'id': 42}, {'status': 'running'}])
        times = iter([0, 0, 20])
        with self.assertRaisesRegex(RuntimeError, 'Timed out'):
            launch_and_wait(lambda *args: next(replies), 'https://aap/api', 1, {}, timeout=10,
                            clock=lambda: next(times), sleep=lambda _: None)


if __name__ == '__main__':
    unittest.main()
