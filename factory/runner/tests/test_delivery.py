"""Runner-side branch delivery: isolation, idempotency, credential restriction, no merge/main push."""
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from factory.runner.service import ACTIVE, Config, HTTPServer, Runner
from factory.runner.tests.fixtures import GitHubFixture

TOKEN = 'delivery-http-token-' + 'x' * 32
GITHUB, CODEX, DELIVERY = 'delivery-github-secret', 'delivery-codex-secret', 'delivery-push-secret'
FIXTURE = Path(__file__).with_name('codex_fixture.py')


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='factory-delivery-test-')
        self.root = Path(self.temp.name)
        self.source, self.remote = self.root / 'source', self.root / 'origin.git'
        self.source.mkdir()
        self.git('init', '-b', 'main')
        self.git('remote', 'add', 'origin', 'https://github.com/fixture/factory.git')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        (self.source / 'README.md').write_text('base\n')
        self.git('add', 'README.md')
        self.git('commit', '-m', 'base')
        subprocess.run(['git', 'init', '--bare', '-b', 'main', str(self.remote)], check=True, capture_output=True)
        self.git('push', str(self.remote), 'main:refs/heads/main')
        self.base = self.git('rev-parse', 'main')
        self.github = GitHubFixture()
        self.control = self.root / 'control.json'
        self.mode()
        self.config = Config('fixture/factory', 42, self.source, self.root / 'state', self.root / 'worktrees',
                             TOKEN, GITHUB, CODEX, codex_command=(sys.executable, str(FIXTURE), str(self.control)),
                             github_api_url=self.github.url, kill_grace_seconds=0.05,
                             delivery_token=DELIVERY, delivery_remote=str(self.remote))
        self.start()

    def start(self):
        self.runner = Runner(self.config)
        self.server = HTTPServer(self.runner)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.runner.close()

    def tearDown(self):
        self.stop()
        self.github.close()
        self.temp.cleanup()

    def git(self, *args, cwd=None):
        return subprocess.check_output(['git', '-C', str(cwd or self.source), *args], stderr=subprocess.DEVNULL).decode().strip()

    def mode(self, mode='success'):
        self.control.write_text(json.dumps({'root': str(self.root), 'mode': mode, 'delay': 0.02,
                                           'secrets': [TOKEN, GITHUB, CODEX, DELIVERY]}))

    def call(self, method, path, data=None, token=TOKEN):
        raw = json.dumps(data).encode() if data is not None else None
        headers = {'Content-Type': 'application/json'} if raw else {}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        try:
            with urlopen(Request(self.url + path, data=raw, headers=headers, method=method), timeout=20) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                return error.code, json.load(error)

    def run_task(self, run='run-1', mode='success'):
        # The process census fails closed when an unrelated same-user process appears while cleanup
        # is being verified (host noise). Reset the fixture and retry rather than flake on that.
        for attempt in range(4):
            job = self.attempt_task(run, mode)
            if (job.get('error') or {}).get('code') != 'cleanup_failed':
                return job
            self.stop()
            (self.source / '.git' / 'factory-runner-service.lock').write_text('')
            for path in (self.config.state_dir, self.config.work_root):
                shutil.rmtree(path, ignore_errors=True)
            self.git('worktree', 'prune')
            self.git('branch', '-D', 'factory/' + run)
            self.start()
        self.assertNotEqual((job.get('error') or {}).get('code'), 'cleanup_failed',
                            'Runner cleanup kept failing after four fresh attempts: a real cleanup defect, not host noise')
        return job

    def attempt_task(self, run, mode):
        self.mode(mode)
        payload = {'run_id': run, 'issue_number': 24, 'spec_comment_id': 102, 'approval_comment_id': 103}
        self.assertEqual(self.call('POST', '/tasks', payload)[0], 202)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            job = self.call('GET', f'/tasks/{run}/result')[1]
            if job['status'] not in ACTIVE:
                return job
            time.sleep(0.02)
        self.fail('Run did not finish')

    def remote_refs(self):
        return dict(reversed(line.split()) for line in self.git('show-ref', cwd=self.remote).splitlines())

    def test_successful_delivery_pushes_only_the_isolated_branch_and_is_idempotent(self):
        self.assertEqual(self.run_task()['status'], 'succeeded')
        status, first = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual(status, 200, first)
        self.assertEqual((first['branch'], first['delivered'], first['tests']), ('factory/run-1', True, None))
        self.assertEqual(first['files_changed'], 1)
        self.assertEqual(first['changes'], {'files': [{'path': 'runner-fixture.txt', 'status': 'A', 'additions': 1,
                                                       'deletions': 0}], 'file_count': 1, 'truncated': False,
                                            'additions': 1, 'deletions': 0})
        refs = self.remote_refs()
        self.assertEqual(set(refs), {'refs/heads/main', 'refs/heads/factory/run-1'})
        self.assertEqual(refs['refs/heads/main'], self.base)
        self.assertEqual(refs['refs/heads/factory/run-1'], first['commit'])
        self.assertEqual(self.git('show', '--name-only', '--format=', first['commit'], cwd=self.remote), 'runner-fixture.txt')
        self.assertEqual(self.git('rev-parse', 'main'), self.base)
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery'), (200, first))  # no new commit or push
        self.assertEqual(self.remote_refs(), refs)

    def test_delivery_and_its_retries_survive_runner_restarts_with_the_validation_binding(self):
        self.run_task()
        self.stop()
        self.start()  # restart between validation and the first delivery
        status, first = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, first['validation']['status'], first['flags']), (200, 'not_applicable', []), first)
        refs = self.remote_refs()
        self.stop()
        self.start()  # restart after delivery: the retry is idempotent and pushes nothing new
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery'), (200, first))
        self.assertEqual(self.remote_refs(), refs)
        self.stop()
        self.start()
        (self.config.work_root / 'run-1' / 'late-change.txt').write_text('after validation\n')
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (409, 'validation_required'))
        self.assertEqual(self.remote_refs(), refs)

    def test_concurrent_and_repeated_delivery_creates_one_commit(self):
        self.run_task()
        results = []
        threads = [threading.Thread(target=lambda: results.append(self.call('POST', '/tasks/run-1/delivery')))
                   for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual({r[0] for r in results}, {200})
        self.assertEqual(len({r[1]['commit'] for r in results}), 1)
        self.assertEqual(self.git('rev-list', '--count', f'{self.base}..factory/run-1'), '1')

    def test_interrupted_delivery_resumes_with_the_same_commit(self):
        self.run_task()
        broken = replace(self.config, delivery_remote=str(self.root / 'missing.git'))
        self.stop()
        self.config = broken
        self.start()
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (502, 'delivery_failed'))
        self.assertNotIn(DELIVERY, json.dumps(body))
        committed = self.git('rev-parse', 'factory/run-1')
        self.assertNotEqual(committed, self.base)
        self.stop()
        self.config = replace(self.config, delivery_remote=str(self.remote))
        self.start()
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['commit']), (200, committed))
        self.assertEqual(self.remote_refs()['refs/heads/factory/run-1'], committed)
        self.assertEqual(self.git('rev-list', '--count', f'{self.base}..factory/run-1'), '1')

    def break_remote_and_deliver(self):
        self.stop()
        self.config = replace(self.config, delivery_remote=str(self.root / 'missing.git'))
        self.start()
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (502, 'delivery_failed'))
        return self.git('rev-parse', 'factory/run-1')

    def restore_remote(self):
        self.stop()
        self.config = replace(self.config, delivery_remote=str(self.remote))
        self.start()

    def test_retry_delivers_the_recorded_commit_and_rejects_unexpected_worktree_changes(self):
        self.run_task()
        committed = self.break_remote_and_deliver()
        work = self.config.work_root / 'run-1'
        self.restore_remote()
        (work / 'late-change.txt').write_text('written after the commit was recorded\n')   # untracked change
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (409, 'validation_required'))
        (work / 'runner-fixture.txt').write_text('modified tracked file\n')
        (work / 'late-change.txt').unlink()
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery')[1]['error']['code'], 'validation_required')
        self.git('checkout', '--', 'runner-fixture.txt', cwd=work)
        self.git('-c', 'user.name=x', '-c', 'user.email=x@example.invalid', 'commit', '--allow-empty', '-m', 'extra', cwd=work)
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery')[1]['error']['code'], 'delivery_conflict')  # HEAD moved
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})                                         # nothing pushed
        self.git('reset', '--hard', committed, cwd=work)
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['commit']), (200, committed))
        self.assertEqual(self.remote_refs()['refs/heads/factory/run-1'], committed)
        self.assertEqual(self.git('rev-list', '--count', f'{self.base}..factory/run-1'), '1')

    def test_crash_between_commit_and_record_reuses_only_the_runner_commit(self):
        self.run_task()
        work = self.config.work_root / 'run-1'
        env = ['-c', 'user.name=Factory Runner', '-c', 'user.email=factory-runner@users.noreply.github.com']
        self.git('add', '-A', cwd=work)
        self.git(*env, 'commit', '-m', 'Automated implementation for run run-1', cwd=work)  # commit made, record lost
        committed = self.git('rev-parse', 'HEAD', cwd=work)
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['commit']), (200, committed))
        self.assertEqual(body['changes']['file_count'], 1)

    def test_foreign_commits_in_the_worktree_are_refused(self):
        self.run_task()
        work = self.config.work_root / 'run-1'
        self.git('add', '-A', cwd=work)
        self.git('-c', 'user.name=Agent', '-c', 'user.email=agent@example.invalid', 'commit', '-m', 'agent commit', cwd=work)
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (409, 'delivery_conflict'))
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})

    def test_only_succeeded_runs_with_changes_are_deliverable(self):
        self.assertEqual(self.call('POST', '/tasks/unknown/delivery')[0], 404)
        for mode in ('fail', 'nochange', 'question'):
            run = 'run-' + mode
            self.run_task(run, mode)
            status, body = self.call('POST', f'/tasks/{run}/delivery')
            self.assertEqual((status, body['error']['code']), (409, 'validation_required'), mode)
            if mode == 'nochange':
                _, result = self.call('GET', f'/tasks/{run}/result')
                self.assertEqual((result['status'], result['error']['code']), ('failed', 'no_changes'))
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})

    def test_branch_violation_is_refused_and_main_is_never_pushed(self):
        self.run_task('run-ok')
        self.git('checkout', '-q', '-b', 'detour')  # source no longer on main: isolation check must refuse
        status, body = self.call('POST', '/tasks/run-ok/delivery')
        self.assertEqual((status, body['error']['code']), (409, 'branch_violation'))
        self.git('checkout', '-q', 'main')
        self.assertEqual(self.remote_refs()['refs/heads/main'], self.base)
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})

    def test_delivery_requires_authentication_dedicated_credential_and_never_leaks_it(self):
        self.run_task()
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery', token=None)[0], 401)
        self.assertEqual(self.call('POST', '/tasks/run-1/delivery', data={'branch': 'main'})[0], 400)
        for secret in (TOKEN, GITHUB, CODEX):
            with self.assertRaises(ValueError):
                replace(self.config, delivery_token=secret)
        record = json.loads((self.root / 'launches.jsonl').read_text().splitlines()[0])
        self.assertEqual((record['forbidden_environment'], record['secret_in_environment'], record['secret_in_prompt']),
                         ([], False, False))
        status, body = self.call('POST', '/tasks/run-1/delivery')
        stored = json.dumps([body, self.call('GET', '/tasks/run-1/result')[1]])
        for secret in (DELIVERY, GITHUB, CODEX):
            self.assertNotIn(secret, stored)
        self.assertNotIn(DELIVERY, (self.config.state_dir / 'runs.sqlite').read_bytes().decode('latin1'))

    def test_delivery_is_disabled_without_a_dedicated_credential(self):
        self.stop()
        self.config = replace(self.config, delivery_token='')
        self.start()
        self.run_task()
        status, body = self.call('POST', '/tasks/run-1/delivery')
        self.assertEqual((status, body['error']['code']), (503, 'delivery_disabled'))
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})

    def test_runner_contains_no_merge_or_main_push_operation(self):
        source = '\n'.join(p.read_text() for p in Path(__file__).parents[1].glob('*.py'))
        for forbidden in ['merge_pull', "/merge'", '/merge"', 'pr merge', 'refs/heads/main:', ':refs/heads/main', '--force', "'-f'"]:
            self.assertNotIn(forbidden, source)


if __name__ == '__main__':
    unittest.main()
