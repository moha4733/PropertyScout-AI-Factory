"""Controlled validation fixtures with no agent, remote, or background service."""
import json
import os
from pathlib import Path
import subprocess
import sys
import shutil
import socket
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from factory.runner import validation
from factory.runner.service import RequestError, Runner


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='validation-test-', dir='/tmp')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.work = self.root / 'work'
        self.work.mkdir()
        self.git('init', '-q')
        self.stop = threading.Event()

    def git(self, *argv):
        return subprocess.check_output(['git', '-C', str(self.work), *argv], text=True).strip()

    def write(self, path, contents):
        target = self.work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents)
        return target

    def validate(self, base):
        return validation.validate(self.work, base, lambda text: text, self.stop)

    def test_no_changes_and_github_only_change(self):
        base = self.git('write-tree')
        self.assertEqual(self.validate(base)[3]['code'], 'no_changes')
        self.write('.github/workflows/fixture.yml', 'fixture')
        result, flags, binding, error = self.validate(base)
        self.assertIsNone(error)
        self.assertEqual(result['status'], 'not_applicable')
        self.assertIsNotNone(binding)
        self.assertEqual(flags, [{'type': 'github', 'path': '.github/workflows/fixture.yml', 'status': 'A'}])

    def test_modified_and_deleted_existing_tests_are_flagged(self):
        self.write('factory/tests/test_existing.py', '# before')
        self.write('factory/tests/test_deleted.py', '# removed')
        self.git('add', '-A')
        base = self.git('write-tree')
        self.write('factory/tests/test_existing.py', '# after')
        (self.work / 'factory/tests/test_deleted.py').unlink()
        with patch.object(validation, 'sandbox', side_effect=OSError):
            result, flags, _, error = self.validate(base)
        self.assertEqual(result['profiles'], ['factory'])
        self.assertEqual(error['code'], 'validation_error')
        self.assertEqual([(flag['path'], flag['status']) for flag in flags],
                         [('factory/tests/test_deleted.py', 'D'), ('factory/tests/test_existing.py', 'M')])

    def test_missing_tests_and_symlink_escape(self):
        self.write('application/index.js', 'export {};')
        base = self.git('write-tree')
        self.assertEqual(self.validate(base)[3]['code'], 'validation_no_tests')
        secret = self.root / 'sensitive-fixture'
        secret.write_text('fixture-secret')
        (self.work / 'application/escape.test.js').symlink_to(secret)
        with patch.object(validation, 'sandbox') as sandbox:
            result, _, _, error = self.validate(base)
        sandbox.assert_not_called()
        self.assertEqual(error['code'], 'validation_error')
        self.assertNotIn('fixture-secret', str(result))

    def test_profile_command_results(self):
        self.write('application/fixture.test.mjs', 'export {};')
        base = self.git('write-tree')
        for status in ('passed', 'failed', 'timeout', 'error'):
            with self.subTest(status=status), patch.object(
                validation, 'sandbox', return_value=('sandbox', 'policy', {'node': 'node'})
            ), patch.object(validation, 'run_command', return_value=(status, 0, 'x' * 5000)) as execute:
                result, _, binding, error = self.validate(base)
                self.assertEqual(result['status'], status)
                self.assertEqual(execute.call_args.args[0][-2:], ['--test', 'application/fixture.test.mjs'])
                self.assertLessEqual(len(result['commands'][0]['output_tail'].encode()), 4096)
                self.assertEqual(binding is not None, status == 'passed')
                self.assertEqual(error and error['code'], None if status == 'passed' else 'validation_' + status)

    def test_command_environment_and_timeout(self):
        for name in ('copy', 'tmp', 'home'):
            (self.root / name).mkdir()
        with patch.dict(os.environ, {'FACTORY_GITHUB_TOKEN': 'fake-runner-config-token',
                                     'CODEX_API_KEY': 'fake-codex-config-token'}):
            status, _, output = validation.run_command(
                ['/usr/bin/env'],
                self.root, validation.time.monotonic() + 10, self.stop)
        self.assertEqual(status, 'passed', output)
        self.assertEqual({line.split('=', 1)[0] for line in output.splitlines()}, {'HOME', 'PATH', 'TMPDIR'})
        self.assertNotIn('config-token', output)
        with patch.object(validation, 'COMMAND_TIMEOUT', 0.25):
            status, _, _ = validation.run_command(
                [sys.executable, '-I', '-c', 'import time; time.sleep(10)'],
                self.root, validation.time.monotonic() + 10, self.stop)
        self.assertEqual(status, 'timeout')

    def test_delivery_rejects_missing_validation_and_changed_contents(self):
        self.work.rename(self.root / 'run-1')
        self.work = self.root / 'run-1'
        base = self.git('write-tree')
        changed = self.write('README.md', 'validated')
        result, flags, fingerprint, error = self.validate(base)
        self.assertIsNone(error)
        job = {'status': 'succeeded', 'base_commit': base, 'branch': 'factory/run-1'}
        runner = SimpleNamespace(
            config=SimpleNamespace(delivery_token='fixture-token', work_root=self.root, repo_path=self.root),
            _delivery_lock=threading.Lock(), _mutex=threading.Lock(), _get=lambda _: (None, job),
            recovery_required=False, _stop=self.stop,
            _git=Mock(side_effect=['factory/run-1', base, 'refs/heads/main']),
        )
        with self.assertRaises(RequestError) as caught:
            Runner.deliver(runner, 'run-1')
        self.assertEqual((caught.exception.status, caught.exception.code), (409, 'validation_required'))
        runner._git.assert_not_called()
        job.update(validation=result, flags=flags, validation_fingerprint=fingerprint)
        changed.write_text('changed after validation')
        with self.assertRaises(RequestError) as caught:
            Runner.deliver(runner, 'run-1')
        self.assertEqual((caught.exception.status, caught.exception.code), (409, 'validation_required'))
        self.assertEqual(runner._git.call_count, 3)

    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_validation_failure_routes_to_stuck_in_collect_results(self):
        workflow = Path(__file__).resolve().parents[2] / 'workflows' / 'collect-results.json'
        result = {'run_id': 'run-1', 'branch': 'factory/run-1', 'status': 'failed',
                  'error': {'code': 'validation_failed', 'message': 'A validation command failed Bearer fake-token'}}
        script = """
const fs = require('node:fs');
const workflow = JSON.parse(fs.readFileSync(process.argv[1]));
const decision = workflow.nodes.find(node => node.name === 'Decide outcome').parameters.jsCode;
const body = JSON.parse(process.argv[2]);
const plan = {run_id: body.run_id, branch: body.branch, sid: 42, labels: ['factory:building', 'keep-me']};
const output = new Function('$', '$input', decision)(
  () => ({all: () => [{json: plan}]}),
  {all: () => [{json: {statusCode: 200, body}}]}
);
console.log(JSON.stringify(output[0].json));
"""
        outcome = json.loads(subprocess.check_output(['node', '-e', script, str(workflow), json.dumps(result)]))
        self.assertEqual((outcome['action'], outcome['labels'], outcome['needs_runner']),
                         ('stuck', ['keep-me', 'factory:stuck'], False))
        self.assertIn('validation_failed: A validation command failed [REDACTED]', outcome['comment_body'])
        self.assertNotIn('fake-token', outcome['comment_body'])

    def require_sandbox(self):
        """The native tests must run on the supported macOS host; only an explicit opt-out may skip them."""
        probe = subprocess.run(['/usr/bin/sandbox-exec', '-p', '(version 1)(deny default)'
                                '(allow process-exec)(allow file-read*)', '/usr/bin/true'],
                               capture_output=True)
        if probe.returncode:
            if os.environ.get('FACTORY_ALLOW_NATIVE_SANDBOX_SKIP') == '1':
                self.skipTest('native sandbox tests skipped by explicit FACTORY_ALLOW_NATIVE_SANDBOX_SKIP=1')
            self.fail('sandbox-exec cannot launch; the native sandbox tests are mandatory on macOS '
                      '(set FACTORY_ALLOW_NATIVE_SANDBOX_SKIP=1 only in a nested-sandbox workspace)')

    @unittest.skipUnless(sys.platform == 'darwin', 'sandbox-exec exists only on macOS')
    def test_real_application_pass_fail_and_timeout(self):
        self.require_sandbox()
        self.assertTrue(shutil.which('node', path=validation.PATH), 'Node.js is required on the validation host')
        base = self.git('write-tree')
        path = 'application/fixture.test.mjs'
        self.write(path, "import test from 'node:test'; test('pass', () => {});")
        result, _, _, error = self.validate(base)
        self.assertIsNone(error, result)
        self.write(path, "import test from 'node:test'; test('fail', () => { throw Error('fixture'); });")
        result, _, _, error = self.validate(base)
        self.assertEqual(error['code'], 'validation_failed', result)
        self.write(path, "setInterval(() => {}, 1000);")
        with patch.object(validation, 'COMMAND_TIMEOUT', 1):
            result, _, _, error = self.validate(base)
        self.assertEqual(error['code'], 'validation_timeout', result)

    @unittest.skipUnless(sys.platform == 'darwin', 'sandbox-exec exists only on macOS')
    def test_real_sandbox_allows_interpreter_libraries(self):
        self.require_sandbox()
        base = self.git('write-tree')
        self.write('factory/test_libraries.py', "import sqlite3, ssl, unittest\n\n"
                   "class LibrariesTest(unittest.TestCase):\n"
                   "    def test_imports(self):\n"
                   "        self.assertTrue(sqlite3.connect(':memory:'))\n")
        result, _, _, error = self.validate(base)
        self.assertIsNone(error, result)

    @unittest.skipUnless(sys.platform == 'darwin', 'sandbox-exec exists only on macOS')
    def test_real_sandbox_allows_subprocess_devnull_only(self):
        self.require_sandbox()
        other = self.root / 'host-file'
        other.write_text('fixture')
        self.write('factory/test_devnull.py', "import subprocess, sys, unittest\n\n"
                   "class DevNullTest(unittest.TestCase):\n"
                   "    def test_subprocess_devnull(self):\n"
                   "        done = subprocess.run([sys.executable, '-c', 'pass'], stdin=subprocess.DEVNULL,\n"
                   "                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                   "        self.assertEqual(done.returncode, 0)\n"
                   "        with open('/dev/null', 'r+b'):\n"
                   "            pass\n"
                   f"        with self.assertRaises(PermissionError):\n"
                   f"            open({str(other)!r}, 'r+b')\n"
                   "        with self.assertRaises(PermissionError):\n"
                   "            open('/dev/zero', 'wb')\n")
        result, _, _, error = self.validate(self.git('write-tree'))
        self.assertIsNone(error, result)

    @unittest.skipUnless(sys.platform == 'darwin', 'sandbox-exec exists only on macOS')
    def test_real_sandbox_filesystem_restrictions(self):
        self.require_sandbox()
        secret = self.root / 'host-data'
        secret.write_text('fixture-host-secret')
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        listener.settimeout(0)
        original = self.write('factory/value.txt', 'original')
        self.write('factory/test_fixture.py', f"""
import os
from pathlib import Path
import socket
import unittest

class SandboxTest(unittest.TestCase):
    def test_isolation(self):
        for path in ({str(secret)!r}, {str(original)!r}):
            with self.assertRaises(PermissionError):
                Path(path).read_text()
        with self.assertRaises(PermissionError):
            Path({str(original)!r}).write_text('tampered')
        link = Path(os.environ['TMPDIR']) / 'escape'
        link.symlink_to({str(secret)!r})
        with self.assertRaises(PermissionError):
            link.read_text()
        client = socket.socket()
        with self.assertRaises(OSError):
            client.connect(('127.0.0.1', {listener.getsockname()[1]}))
        client.close()
        self.assertFalse(Path('.git').exists())
        self.assertEqual(Path('factory/value.txt').read_text(), 'original')
        self.assertNotIn('FACTORY_GITHUB_TOKEN', os.environ)
""")
        with patch.dict(os.environ, {'FACTORY_GITHUB_TOKEN': 'fake-runner-config-token'}):
            result, _, _, error = self.validate(self.git('write-tree'))
        self.assertIsNone(error, result)
        self.assertEqual(original.read_text(), 'original')
        self.assertNotIn('fake-runner-config-token', str(result))
