"""Behavioral tests that run without pytest, VMs, or network access."""
from __future__ import annotations

import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('rundeck_api', ROOT / 'scripts/rundeck_api.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'bin').mkdir()
        (self.root / 'hosts.yml').write_text('all: {}\n')
        for version, fault in [('1.1.0', None), ('2.0.0', 'health')]:
            release = self.root / 'releases' / version
            release.mkdir(parents=True)
            (release / 'release.json').write_text(json.dumps({'version': version, 'fault': fault}))
        self.tool('ansible-inventory', '#!/bin/sh\nprintf \'%s\\n\' "${INVENTORY_RESULT}"\nexit "${INVENTORY_EXIT:-0}"\n')
        self.tool('ansible-playbook', '#!/bin/sh\nprintf \'%s\\n\' "$@" > "$CALL_FILE"\nexit "${PLAYBOOK_EXIT:-0}"\n')
        self.env = dict(os.environ, FORGE_REPO=str(self.root),
                        FORGE_INVENTORY=str(self.root / 'hosts.yml'),
                        CALL_FILE=str(self.root / 'called'),
                        PATH=str(self.root / 'bin') + os.pathsep + os.environ['PATH'],
                        INVENTORY_RESULT=json.dumps({'forge_app': {'hosts': ['forge-app1', 'forge-app2']}}))

    def tool(self, name, content):
        path = self.root / 'bin' / name
        path.write_text(content)
        path.chmod(0o755)

    def run_job(self, *args):
        return subprocess.run(['bash', str(ROOT / 'scripts/run-job.sh'), *args], env=self.env,
                              capture_output=True, text=True, timeout=10)

    def test_approved_deploy_passes_exact_arguments(self):
        result = self.run_job('deploy', 'forge-app1', '1.1.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / 'called').read_text().splitlines()
        self.assertEqual(args[-4:], ['-l', 'forge-app1', '-e', 'forge_version=1.1.0'])

    def test_rollback_includes_local_validation(self):
        self.assertEqual(self.run_job('rollback', 'forge-app2', '1.1.0').returncode, 0)
        self.assertIn('localhost,forge-app2', (self.root / 'called').read_text())

    def test_rejects_unsafe_or_unapproved_input_without_deploying(self):
        cases = [('deploy', 'all', '1.1.0'), ('deploy', 'forge-app1', '../1.1.0'),
                 ('deploy', 'forge-app1', '1.1.0 extra=true'), ('health', 'forge-app1', 'extra'),
                 ('restart', 'forge-app1;touch x'), ('unknown', 'forge-app1'),
                 ('deploy', 'forge-app1', '9.9.9'), ('deploy', 'forge-app1'),
                 ('rollback', 'forge-app1', '2.0.0')]
        for args in cases:
            with self.subTest(args=args):
                self.assertNotEqual(self.run_job(*args).returncode, 0)
                self.assertFalse((self.root / 'called').exists())

    def test_manifest_mismatch_blocks_deploy(self):
        (self.root / 'releases/1.1.0/release.json').write_text('{"version":"9.0.0"}')
        self.assertNotEqual(self.run_job('deploy', 'forge-app1', '1.1.0').returncode, 0)
        self.assertFalse((self.root / 'called').exists())

    def test_unknown_inventory_host_cannot_succeed_silently(self):
        self.env['INVENTORY_RESULT'] = '{}'
        self.assertNotEqual(self.run_job('health', 'forge-app1').returncode, 0)
        self.assertFalse((self.root / 'called').exists())

    def test_failed_inventory_command_blocks_deploy_even_with_valid_json(self):
        self.env['INVENTORY_EXIT'] = '3'
        self.assertNotEqual(self.run_job('health', 'forge-app1').returncode, 0)
        self.assertFalse((self.root / 'called').exists())

    def test_missing_inventory_fails_clearly(self):
        (self.root / 'hosts.yml').unlink()
        result = self.run_job('health', 'forge-app1')
        self.assertIn('Missing inventory', result.stderr)
        self.assertNotEqual(result.returncode, 0)

    def test_preserves_playbook_failure_status(self):
        self.env['PLAYBOOK_EXIT'] = '4'
        self.assertEqual(self.run_job('health', 'forge-app1').returncode, 4)


class ApiTests(unittest.TestCase):
    def test_refuses_unsafe_token_transport(self):
        for url in ['http://example.com', 'file:///tmp/a', 'https://user:pass@example.com',
                    'https://example.com?token=secret', 'https://example.com#fragment']:
            with self.subTest(url=url), self.assertRaises(api.ApiError):
                api.Client('test-only-token', url)
        with self.assertRaises(api.ApiError):
            api.Client('')

    def test_accepts_https_and_loopback_tunnel(self):
        for url in ['https://example.com/rundeck', 'http://127.0.0.1:4440', 'http://[::1]:4440']:
            self.assertTrue(api.Client('test-only-token', url).base.endswith('/api/45'))

    def test_refuses_redirects(self):
        self.assertIsNone(api.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.example'))

    def test_non_json_response_is_failure(self):
        client = api.Client('test-only-token')
        response = Mock(status=200)
        response.read.return_value = b'<html>login</html>'
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        client.opener = Mock()
        client.opener.open.return_value = response
        with self.assertRaisesRegex(api.ApiError, 'Expected JSON'):
            client.request('GET', '/project/forge-ops/jobs')

    def test_http_auth_failure_is_not_acl_success(self):
        client = api.Client('test-only-token')
        client.opener = Mock()
        client.opener.open.side_effect = urllib.error.HTTPError('http://localhost', 401, 'Unauthorized', {}, io.BytesIO(b'{}'))
        with self.assertRaisesRegex(api.ApiError, 'HTTP 401'):
            client.request('PUT', '/project/forge-ops/config', b'{}', expected=(403,))

    def test_import_rejects_missing_failed_skipped_or_success_fields(self):
        responses = [{}, {'succeeded': []}, {'succeeded': [{}], 'failed': [], 'skipped': [{}]},
                     {'succeeded': [{}], 'failed': [{}], 'skipped': []},
                     {'succeeded': [{}, {}], 'failed': [], 'skipped': []}]
        for payload in responses:
            with self.subTest(payload=payload), self.assertRaises(api.ApiError):
                api.import_jobs(Mock(request=Mock(return_value=payload)))

    def test_import_all_jobs_requires_confirmed_success(self):
        client = Mock()
        client.request.return_value = {'succeeded': [{}], 'failed': [], 'skipped': []}
        with patch('builtins.print'):
            api.import_jobs(client)
        self.assertEqual(client.request.call_count, 12)
        self.assertTrue(all('dupeOption=update' in call.args[1] for call in client.request.call_args_list))

    def test_empty_job_directory_fails(self):
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(api.ApiError):
            api.import_jobs(Mock(), Path(directory))

    def test_acl_rejects_same_identity(self):
        client = Mock()
        client.request.return_value = {'login': 'admin'}
        with self.assertRaisesRegex(api.ApiError, 'different authenticated users'):
            api.verify_acl(client, client)

    def test_acl_requires_actual_successful_operator_job(self):
        admin = Mock()
        admin.request.side_effect = [{'login': 'admin'}, {'project.name': 'forge-ops'}]
        operator = Mock()
        operator.request.side_effect = [
            {'login': 'operator'}, {'roles': ['user', 'forge-operators']},
            [{'name': 'FORGE — Check application health (forge-app1)', 'group': 'FORGE Operations', 'id': 'job-1'}],
            {'id': 123}, {'status': 'failed'}]
        with self.assertRaisesRegex(api.ApiError, 'did not succeed'):
            api.verify_acl(admin, operator)

    def test_acl_success_checks_both_denials(self):
        admin = Mock()
        admin.request.side_effect = [{'login': 'admin'}, {'project.name': 'forge-ops'}]
        operator = Mock()
        operator.request.side_effect = [
            {'login': 'operator'}, {'roles': ['user', 'forge-operators']},
            [{'name': 'FORGE — Check application health (forge-app1)', 'group': 'FORGE Operations', 'id': 'job-1'}],
            {'id': 123}, {'status': 'succeeded'}, None, None]
        with patch('builtins.print'):
            api.verify_acl(admin, operator)
        for call in operator.request.call_args_list[-2:]:
            self.assertEqual(call.kwargs['expected'], (403,))


if __name__ == '__main__':
    unittest.main()
