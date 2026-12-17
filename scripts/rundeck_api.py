#!/usr/bin/env python3
"""Token-authenticated job import and live ACL verification. Standard library only."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'forge-ops'


class ApiError(RuntimeError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward an API token to a redirected host or login page.
        return None


class Client:
    def __init__(self, token: str, base: str | None = None):
        if not token or any(c in token for c in '\r\n'):
            raise ApiError('Supply a nonempty API token through the environment.')
        base = (base or os.environ.get('RUNDECK_URL', 'http://127.0.0.1:4440')).rstrip('/')
        parsed = urllib.parse.urlsplit(base)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ApiError('RUNDECK_URL must not contain credentials, query, or fragment.')
        if not parsed.hostname or parsed.scheme not in ('http', 'https'):
            raise ApiError('RUNDECK_URL must be an HTTP(S) URL.')
        if parsed.scheme == 'http' and parsed.hostname not in ('localhost', '127.0.0.1', '::1'):
            raise ApiError('Plain HTTP is allowed only over a loopback SSH tunnel. Otherwise use HTTPS.')
        self.base = base + '/api/45'
        self.token = token
        self.opener = urllib.request.build_opener(NoRedirect())

    def request(self, method, path, data=None, content_type='application/json', expected=(200,)):
        headers = {'X-Rundeck-Auth-Token': self.token, 'Accept': 'application/json'}
        if data is not None:
            headers['Content-Type'] = content_type
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=20) as response:
                status, body = response.status, response.read()
        except urllib.error.HTTPError as exc:
            status, body = exc.code, exc.read()
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ApiError('Cannot reach Rundeck; check URL, tunnel, certificate, and service.') from None
        if status not in expected:
            # Avoid printing response bodies that may contain credentials or page content.
            raise ApiError(f'{method} {path.split("?")[0]} returned HTTP {status}; expected {expected}.')
        if status == 403:
            return None
        try:
            result = json.loads(body)
        except (ValueError, UnicodeError):
            raise ApiError('Expected JSON from Rundeck; check authentication and API URL.') from None
        if isinstance(result, dict) and result.get('error'):
            raise ApiError('Rundeck returned an API error; inspect the server execution/audit log.')
        return result


def import_jobs(client, jobs_dir=ROOT / 'rundeck/jobs'):
    files = sorted(Path(jobs_dir).glob('*.yaml'))
    if not files:
        raise ApiError('No job definitions found.')
    for file in files:
        result = client.request('POST', f'/project/{PROJECT}/jobs/import?fileformat=yaml&dupeOption=update',
                                file.read_bytes(), 'application/yaml')
        if (not isinstance(result, dict) or
                not isinstance(result.get('succeeded'), list) or len(result['succeeded']) != 1 or
                result.get('failed') != [] or result.get('skipped') != []):
            raise ApiError(f'{file.name}: import did not confirm exactly one successful job.')
        print(f'Imported {file.name}')
    print(f'Imported {len(files)} jobs; no failed or skipped jobs.')


def verify_acl(admin, operator):
    admin_info = admin.request('GET', '/user/info/')
    operator_info = operator.request('GET', '/user/info/')
    if not admin_info.get('login') or not operator_info.get('login') or admin_info['login'] == operator_info['login']:
        raise ApiError('Use two different authenticated users for the admin and operator checks.')
    roles = operator.request('GET', '/user/roles').get('roles', [])
    if 'forge-operators' not in roles or 'admin' in roles:
        raise ApiError('Operator token must have forge-operators and must not have admin.')
    config = admin.request('GET', f'/project/{PROJECT}/config')
    jobs = operator.request('GET', f'/project/{PROJECT}/jobs')
    candidates = [job for job in jobs if job.get('name') == 'FORGE — Check application health (forge-app1)'
                  and job.get('group') == 'FORGE Operations']
    if len(candidates) != 1:
        raise ApiError('Import jobs first; expected one app1 health job visible to the operator.')
    job_id = urllib.parse.quote(str(candidates[0]['id']), safe='')
    execution = operator.request('POST', f'/job/{job_id}/run', b'{}')
    execution_id = urllib.parse.quote(str(execution['id']), safe='')
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        result = operator.request('GET', f'/execution/{execution_id}')
        if result.get('status') == 'succeeded':
            break
        if result.get('status') not in ('running', 'scheduled'):
            raise ApiError('Operator health job did not succeed; inspect its execution log.')
        time.sleep(2)
    else:
        raise ApiError('Operator job timed out; it may still be running. Inspect Rundeck.')
    # Re-import an unchanged definition and PUT unchanged settings. If permissions
    # are broken these checks fail without deleting jobs or altering settings.
    fixture = ROOT / 'rundeck/jobs/02-health-forge-app1.yaml'
    operator.request('POST', f'/project/{PROJECT}/jobs/import?fileformat=yaml&dupeOption=update',
                     fixture.read_bytes(), 'application/yaml', expected=(403,))
    operator.request('PUT', f'/project/{PROJECT}/config', json.dumps(config).encode(), expected=(403,))
    print('PASS: distinct identities; operator job execution succeeded; job import and project updates denied.')
    print('Browser login and the remaining permission matrix still require the manual checks in docs/rundeck.md.')


def main():
    try:
        if sys.argv[1:] == ['import']:
            import_jobs(Client(os.environ.get('RUNDECK_TOKEN', '')))
        elif sys.argv[1:] == ['verify-acl']:
            verify_acl(Client(os.environ.get('RUNDECK_ADMIN_TOKEN', '')),
                       Client(os.environ.get('RUNDECK_OPERATOR_TOKEN', '')))
        else:
            raise ApiError('Usage: rundeck_api.py {import|verify-acl}')
    except (ApiError, KeyError, TypeError, AttributeError, OSError) as exc:
        print(f'FORGE: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
