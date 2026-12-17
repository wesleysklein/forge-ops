"""Run the real recursive permission tasks against disposable symbolic links.

Requires requirements-automation.txt, but no sudo, VMs, or network access.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TASKS = yaml.safe_load((ROOT / 'ansible/roles/forge_app/tasks/main.yml').read_text())
PERMISSION_TASKS = [task for task in TASKS
                    if task.get('ansible.builtin.file', {}).get('recurse') is True]


def fingerprint(path):
    info = path.stat()
    return (stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid,
            path.read_bytes() if path.is_file() else None)


@pytest.mark.parametrize('permission_task', PERMISSION_TASKS, ids=lambda task: task['name'])
def test_recursive_permissions_preserve_external_targets(tmp_path, permission_task):
    assert permission_task['ansible.builtin.file'].get('follow') is False
    executable = shutil.which('ansible-playbook')
    if executable is None:
        pytest.fail('Install requirements-automation.txt to run permission regression tests.')

    # Stand-ins only: never point this test at an actual system executable.
    outside_file = tmp_path / 'system-python'
    outside_file.write_text('interpreter stand-in\n')
    outside_file.chmod(0o755)
    outside_dir = tmp_path / 'system-library'
    outside_dir.mkdir(mode=0o755)
    outside_child = outside_dir / 'module.py'
    outside_child.write_text('# untouched external module\n')
    outside_child.chmod(0o644)
    external = (outside_file, outside_dir, outside_child)
    before = {path: fingerprint(path) for path in external}

    managed = tmp_path / 'managed-release'
    managed.mkdir(mode=0o755)
    owned_file = managed / 'app.py'
    owned_file.write_text('# managed application\n')
    owned_file.chmod(0o644)
    file_link = managed / 'python'
    file_link.symlink_to(outside_file)
    dir_link = managed / 'library'
    dir_link.symlink_to(outside_dir, target_is_directory=True)

    # Exercise production follow/recurse/mode settings. Only substitute the path
    # and ownership so the test runs as the current user in a temporary directory.
    task = copy.deepcopy(permission_task)
    task['ansible.builtin.file'].update(
        path=str(managed), owner=str(os.getuid()), group=str(os.getgid())
    )
    playbook = tmp_path / 'permissions.yml'
    playbook.write_text(yaml.safe_dump([{
        'name': 'FORGE isolated permission regression',
        'hosts': 'localhost', 'connection': 'local', 'gather_facts': False,
        'become': False, 'tasks': [task],
    }]))
    config = tmp_path / 'ansible.cfg'
    config.write_text('[defaults]\nretry_files_enabled = False\n')
    env = os.environ.copy()
    env.update(ANSIBLE_CONFIG=str(config),
               ANSIBLE_LOCAL_TEMP=str(tmp_path / 'controller-tmp'),
               ANSIBLE_REMOTE_TEMP=str(tmp_path / 'target-tmp'),
               ANSIBLE_STDOUT_CALLBACK='default', ANSIBLE_NOCOLOR='1')
    command = [executable, '-i', 'localhost,', '-e',
               'ansible_python_interpreter=' + sys.executable, str(playbook)]
    for run in range(2):
        result = subprocess.run(command, env=env, cwd=tmp_path,
                                capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stdout + result.stderr
        assert {path: fingerprint(path) for path in external} == before
        assert file_link.is_symlink() and dir_link.is_symlink()
        assert file_link.resolve() == outside_file
        assert dir_link.resolve() == outside_dir
        if 'mode' in task['ansible.builtin.file']:
            assert stat.S_IMODE(managed.stat().st_mode) == 0o750
            assert stat.S_IMODE(owned_file.stat().st_mode) == 0o640
        if run == 1:
            assert re.search(r'changed=0\b', result.stdout), result.stdout
