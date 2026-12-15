from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from factory.runner.service import Config, HTTPServer, Runner, ACTIVE
from factory.runner.tests.fixtures import GitHubFixture, comment, evidence, when

TOKEN = 'fixture-http-token-' + 'x' * 32
GITHUB = 'fixture-github-secret'
CODEX = 'fixture-codex-secret'


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='factory-runner-test-')
        self.root = Path(self.temp.name)
        self.source = self.root / 'source'
        self.source.mkdir()
        self.git('init', '-b', 'main')
        self.git('remote', 'add', 'origin', 'https://github.com/fixture/factory.git')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Runner fixture')
        (self.source / 'README.md').write_text('Base branch remains unchanged\n')
        self.git('add', 'README.md')
        self.git('commit', '-m', 'Fixture base')
        self.base = self.git('rev-parse', 'main')
        self.github = GitHubFixture()
        self.control = self.root / 'control.json'
        self.mode()
        fixture = Path(__file__).with_name('codex_fixture.py')
        self.config = Config('fixture/factory', 42, self.source, self.root / 'state', self.root / 'worktrees',
                             TOKEN, GITHUB, CODEX, codex_command=(sys.executable, str(fixture), str(self.control)),
                             github_api_url=self.github.url, kill_grace_seconds=0.05)
        self.runner = Runner(self.config)
        self.server = HTTPServer(self.runner)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.runner.close()
        self.github.close()
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.source), *args], stderr=subprocess.DEVNULL).decode().strip()

    def mode(self, mode='success', delay=0.02):
        self.control.write_text(json.dumps({'root': str(self.root), 'mode': mode, 'delay': delay,
                                           'secrets': [TOKEN, GITHUB, CODEX]}))

    def payload(self, run='run-1'):
        return {'run_id': run, 'issue_number': 24, 'spec_comment_id': 102, 'approval_comment_id': 103}

    def request(self, method='POST', path='/tasks', data=None, token=TOKEN):
        raw = json.dumps(self.payload() if data is None and method == 'POST' else data).encode() if method == 'POST' else None
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        try:
            with urlopen(Request(self.url + path, data=raw, headers=headers, method=method), timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                return error.code, json.load(error)

    def result(self, run='run-1'):
        return self.request('GET', '/tasks/' + run + '/result')[1]

    def wait(self, run='run-1'):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            job = self.result(run)
            if job['status'] not in ACTIVE:
                return job
            time.sleep(0.02)
        self.fail('Fixture task did not finish')

    def launches(self):
        path = self.root / 'launches.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_async_status_result_and_branch_isolation(self):
        self.mode(delay=0.8)
        started = time.monotonic()
        status, response = self.request()
        self.assertEqual(status, 202)
        self.assertLess(time.monotonic() - started, 0.5)
        self.assertEqual(response['run_id'], 'run-1')
        self.assertIn(self.request('GET', '/tasks/run-1')[1]['status'], ACTIVE)
        job = self.wait()
        self.assertEqual(job['status'], 'succeeded')
        self.assertEqual(job['exit_code'], 0)
        self.assertEqual(job['branch'], 'factory/run-1')
        self.assertTrue((self.config.work_root / 'run-1' / 'runner-fixture.txt').is_file())
        self.assertFalse((self.source / 'runner-fixture.txt').exists())
        self.assertEqual(self.git('symbolic-ref', '--short', 'HEAD'), 'main')
        self.assertEqual(self.git('rev-parse', 'main'), self.base)
        self.assertEqual(self.git('status', '--porcelain'), '')
        contract = json.loads(Path(__file__).parents[1].joinpath('openapi.json').read_text())
        self.assertTrue(set(contract['components']['schemas']['Status']['required']).issubset(job))
        self.assertIn(job['status'], contract['components']['schemas']['Status']['properties']['status']['enum'])
        self.assertEqual(job['base_commit'], self.base)
        launch = self.launches()[0]
        self.assertTrue(launch['main_checkout_rejected'])
        self.assertEqual(launch['branch'], job['branch'])
        self.assertIn('--sandbox', launch['args'])
        self.assertIn('approval_policy="never"', launch['args'])
        self.assertIn('shell_environment_policy.inherit="none"', launch['args'])
        self.assertFalse(launch['forbidden_environment'])
        self.assertFalse(launch['secret_in_prompt'])
        self.assertTrue(launch['has_codex_key'])
        self.assertEqual(len(self.github.calls), 6, 'Approval is read at admission and again before Codex')
        self.assertTrue(all(auth == 'Bearer ' + GITHUB for _, auth in self.github.calls))

    def test_atomic_concurrency_duplicate_ids_and_durable_idempotency(self):
        self.mode(delay=0.7)
        barrier = threading.Barrier(3)
        results = []
        def submit(run):
            barrier.wait()
            results.append((run, self.request(data=self.payload(run))))
        threads = [threading.Thread(target=submit, args=(run,)) for run in ['a', 'b']]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(response[0] for _, response in results), [202, 409])
        accepted = next(run for run, response in results if response[0] == 202)
        self.assertEqual(self.request(data=self.payload(accepted))[0], 202)
        self.assertEqual(self.wait(accepted)['status'], 'succeeded')
        self.assertEqual(self.request(data=self.payload(accepted))[0], 202)
        self.assertEqual(len(self.launches()), 1)
        changed = self.payload(accepted)
        changed['issue_number'] = 99
        self.assertEqual(self.request(data=changed)[0], 409)
        self.runner.close()
        self.runner = Runner(self.config)
        self.server.runner = self.runner
        self.assertEqual(self.request(data=self.payload(accepted))[0], 202)
        self.assertEqual(len(self.launches()), 1)
        self.assertEqual(self.request(data=self.payload('next'))[0], 202)
        self.assertEqual(self.wait('next')['status'], 'succeeded')

    def test_auth_input_and_path_validation_never_launches(self):
        self.assertEqual(self.request(token=None)[0], 401)
        self.assertEqual(self.request('GET', '/tasks/run-1', token='wrong')[0], 401)
        self.assertEqual(self.request('GET', '/tasks/absent')[0], 404)
        self.assertEqual(self.request('DELETE', '/tasks/run-1')[0], 405)
        for extra in [{'approved': True}, {'command': 'anything'}, {'checkout_path': '/tmp'}, {'branch': 'main'}]:
            self.assertEqual(self.request(data={**self.payload(), **extra})[0], 400)
        for run in ['../main', '-option', 'a..b', 'bad.lock', 'a/b', 'x;touch pwn', '']:
            self.assertEqual(self.request(data=self.payload(run))[0], 400)
        for key in ['issue_number', 'spec_comment_id', 'approval_comment_id']:
            data = self.payload()
            data[key] = True
            self.assertEqual(self.request(data=data)[0], 400)
        for raw in [b'{bad json', b'x' * 65537]:
            request = Request(self.url + '/tasks', data=raw, headers={
                'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN}, method='POST')
            with self.assertRaises(HTTPError) as rejected:
                urlopen(request, timeout=5)
            with rejected.exception as error:
                self.assertEqual(error.code, 400)
                self.assertEqual(json.load(error)['error']['code'], 'invalid_request')
        self.assertEqual(self.github.calls, [])
        self.assertEqual(self.launches(), [])
        with self.assertRaises(ValueError):
            HTTPServer(self.runner, host='0.0.0.0')
        with self.assertRaises(ValueError):
            Runner(self.config)
        self.assertNotIn(TOKEN, repr(self.config))

    def test_owner_approval_security_and_incomplete_evidence_fail_closed(self):
        original = evidence()
        changes = [
            lambda d: d['issue']['user'].update(id=99),
            lambda d: d['repo']['owner'].update(type='Organization'),
            lambda d: d['issue'].update(state='closed'),
            lambda d: d['issue'].update(body=d['issue']['body'] + '\nChanged intent'),
            lambda d: d['comments'][-1].update(body='factory approve 101'),
            lambda d: d['comments'][-1]['user'].update(id=99),
            lambda d: d['comments'][-1]['user'].update(type='Bot'),
            lambda d: d['comments'][-1].update(performed_via_github_app={'id': 7}),
            lambda d: d['comments'][-1].update(updated_at=when(110)),
            lambda d: d['comments'][-2].update(updated_at=when(110)),
            lambda d: d['comments'][-2].update(body=d['comments'][-2]['body'].replace('**AC-11**', '**AC-10**')),
            lambda d: d['comments'].append(comment(110, 'factory withdraw 102')),
            lambda d: d['comments'].append(comment(110, 'factory feedback\nChange the approved behavior.')),
            lambda d: d['comments'].extend([comment(110, 'factory feedback\nChange behavior.'),
                                           comment(111, '<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:110 -->')]),
            lambda d: d['comments'].append(comment(110, '<!-- basic-a:spec -->\nIncomplete newer draft')),
            lambda d: d.update(comments=d['comments'] * 25),
        ]
        for n, change in enumerate(changes):
            self.github.data = deepcopy(original)
            change(self.github.data)
            with self.subTest(case=n):
                status, body = self.request(data=self.payload('reject-' + str(n)))
                self.assertEqual(status, 403, body)
                self.assertEqual(body['error']['code'], 'approval_invalid')
        self.assertEqual(self.launches(), [])
        self.github.data = deepcopy(original)
        old_body = self.github.data['issue']['body']
        secret_body = old_body + '\n' + 'x' * 5000 + GITHUB
        self.github.data['issue']['body'] = secret_body
        self.github.data['comments'][-2]['body'] = self.github.data['comments'][-2]['body'].replace(old_body, secret_body)
        self.assertEqual(self.request()[0], 403)
        self.assertEqual(self.launches(), [])
        self.github.data = deepcopy(original)
        self.github.link = '<https://api.github.com/next>; rel="next"'
        self.assertEqual(self.request()[0], 403)
        self.github.link = ''
        self.github.status = 500
        self.assertEqual(self.request()[0], 403)
        self.github.status = 200
        self.github.delay = 0.15
        self.runner.approvals.timeout = 0.03
        self.assertEqual(self.request()[0], 403)
        self.assertEqual(self.launches(), [])

    def reword(self, old, new):
        """Apply one wording change consistently to the Issue and every comment, as a real approved spec would."""
        data = self.github.data
        data['issue']['body'] = data['issue']['body'].replace(old, new)
        for item in data['comments']:
            item['body'] = item['body'].replace(old, new)

    def test_bearer_authentication_wording_in_specification_is_admitted(self):
        """Regression: Issue #57 AC-05 says 'bearer authentication', which the old scan rejected as a credential."""
        self.reword('Authenticate HTTP, bind locally, and prohibit arbitrary commands and paths.',
                    'The endpoint needs the same bearer authentication as the other endpoints.')
        self.reword('Use HTTP 403', 'Reject missing bearer tokens with HTTP 401 and use HTTP 403')
        self.assertIn('bearer authentication', self.github.data['issue']['body'])
        self.assertEqual(self.request()[0], 202)
        self.assertEqual(self.wait()['status'], 'succeeded')
        self.assertEqual(len(self.launches()), 1)

    def test_token_shaped_credentials_in_specification_are_still_rejected(self):
        values = ['Bearer abcdefghijklmnopqrstuvwxyz0123456789', 'bearer   AbCdEf0123456789.AbCdEf0123456789',
                  'ghp_abcdefghijklmnopqrstuvwxyz', 'github_pat_11ABCDEFG0123456789', 'sk-abcdefghijklmnop',
                  'AKIAABCDEFGHIJKLMNOP', GITHUB, TOKEN]
        for n, value in enumerate(values):
            self.github.data = evidence()
            self.reword('Authenticate HTTP, bind locally, and prohibit arbitrary commands and paths.',
                        'Authenticate HTTP with ' + value + ' and bind locally.')
            with self.subTest(value=value[:12]):
                status, body = self.request(data=self.payload('cred-' + str(n)))
                self.assertEqual(status, 403, body)
                self.assertEqual(body['error']['code'], 'approval_invalid')
        self.assertEqual(self.launches(), [])

    def test_valid_open_questions_can_be_explicitly_approved_and_exclusions_hold(self):
        self.github.data['issue']['labels'] = [{'name': 'factory:waiting-for-you'}]
        excluded = self.payload('excluded')
        excluded['issue_number'] = 19
        self.assertEqual(self.request(data=excluded)[0], 403)
        self.assertEqual(self.request()[0], 202)
        self.assertEqual(self.wait()['status'], 'succeeded')

    def test_failure_result_sanitization_questions_and_no_automatic_answers(self):
        for mode, expected, code in [('fail', 'failed', 'codex_failed'), ('invalid', 'failed', 'invalid_result'),
                                      ('large', 'failed', 'invalid_result'), ('secret', 'succeeded', None),
                                      ('question', 'waiting_for_human', None)]:
            self.mode(mode)
            self.assertEqual(self.request(data=self.payload(mode))[0], 202)
            job = self.wait(mode)
            self.assertEqual(job['status'], expected, job)
            if code:
                self.assertEqual(job['error']['code'], code)
            for secret in [TOKEN, GITHUB, CODEX]:
                self.assertNotIn(secret, json.dumps(job))
            if mode == 'fail':
                self.assertEqual(job['exit_code'], 7)
            if mode == 'question':
                self.assertIn('Which region?', job['question'])
                self.assertIn('[REDACTED]', job['question'])
        count = len(self.launches())
        self.assertEqual(self.request(data=self.payload('question'))[0], 202)
        time.sleep(0.1)
        self.assertEqual(len(self.launches()), count)
        # A waiting run keeps the development slot until it is answered or its approval is withdrawn.
        self.assertEqual(self.request(data=self.payload('blocked'))[0], 409)
        self.github.data['comments'].append(comment(110, 'factory withdraw 102'))
        self.assertEqual(self.runner.release('question')['error']['code'], 'approval_withdrawn')
        self.github.data['comments'].pop()
        self.runner.close()
        self.runner = Runner(replace(self.config, codex_command=('/nonexistent/fixture-codex',)))
        self.server.runner = self.runner
        self.assertEqual(self.request(data=self.payload('missing'))[0], 202)
        self.assertEqual(self.wait('missing')['error']['code'], 'codex_missing')

    def test_timeout_kills_separate_session_children_and_releases_execution_lock(self):
        self.assertEqual(self.config.timeout_seconds, 1800)
        self.runner.close()
        self.runner = Runner(replace(self.config, timeout_seconds=0.7))
        self.server.runner = self.runner
        self.mode('hang')
        self.assertEqual(self.request()[0], 202)
        job = self.wait()
        self.assertEqual(job['status'], 'timed_out', job)
        self.assertEqual(job['error']['code'], 'timeout')
        pid = int((self.root / 'child.pid').read_text())
        status = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], capture_output=True).stdout.decode().strip()
        self.assertTrue(not status or status.startswith('Z'), 'Child still running after timeout')
        self.mode()
        self.assertEqual(self.request(data=self.payload('after-timeout'))[0], 202)
        self.assertEqual(self.wait('after-timeout')['status'], 'succeeded')

    def test_withdrawal_between_admission_and_spawn_does_not_launch(self):
        self.github.withdraw_after_admission = True
        self.assertEqual(self.request()[0], 202)
        job = self.wait()
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['error']['code'], 'approval_invalid')
        self.assertEqual(self.launches(), [])

    def alive(self, name):
        pid = int((self.root / name).read_text())
        status = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], capture_output=True).stdout.decode().strip()
        return bool(status) and not status.startswith('Z')

    def test_same_second_withdrawal_with_higher_comment_id_blocks_launch(self):
        self.github.data['comments'].append(
            {**comment(110, 'factory withdraw 102'), 'created_at': self.github.data['comments'][-1]['created_at']})
        status, body = self.request()
        self.assertEqual(status, 403, body)
        self.assertEqual(body['error']['code'], 'approval_invalid')
        self.assertEqual(self.launches(), [])

    def test_leader_exits_first_detached_descendants_are_cleaned_before_next_task(self):
        for mode in ['leader_exit', 'cleanup_spawn']:
            for name in ['child.pid', 'late.pid']:
                (self.root / name).unlink(missing_ok=True)
            self.mode(mode)
            self.assertEqual(self.request(data=self.payload(mode))[0], 202)
            job = self.wait(mode)
            self.assertEqual(job['status'], 'succeeded', job)
            self.assertFalse(self.alive('child.pid'))
            if mode == 'cleanup_spawn' and (self.root / 'late.pid').exists():
                self.assertFalse(self.alive('late.pid'))
            self.assertEqual(self.request(data=self.payload(mode + '-next'))[0], 202)
            self.assertNotIn(self.wait(mode + '-next')['status'], ACTIVE)

    def test_unverifiable_cleanup_fails_closed_and_blocks_admission(self):
        from factory.runner import processes
        original = processes.Supervisor.cleanup

        def refuse(*args, **kwargs):
            raise processes.CleanupUnverified('forced')
        processes.Supervisor.cleanup = refuse
        try:
            self.assertEqual(self.request()[0], 202)
            job = self.wait()
        finally:
            processes.Supervisor.cleanup = original
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['error']['code'], 'cleanup_failed')
        self.assertEqual(self.request(data=self.payload('blocked'))[0], 503)
        self.assertEqual(len(self.launches()), 1)

    def test_constructor_failure_releases_lease_and_database(self):
        from factory.runner import service
        original = service.GitHubApproval
        self.runner.close()

        def explode(*args, **kwargs):
            raise RuntimeError('constructor failure')
        service.GitHubApproval = explode
        try:
            with self.assertRaises(RuntimeError):
                Runner(replace(self.config, state_dir=self.root / 'state2'))
        finally:
            service.GitHubApproval = original
        self.runner = Runner(replace(self.config, state_dir=self.root / 'state2'))  # lease was released
        self.server.runner = self.runner

    def test_branch_violation_fails_closed_and_blocks_further_execution(self):
        self.mode('branch')
        self.assertEqual(self.request()[0], 202)
        job = self.wait()
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['error']['code'], 'branch_violation')
        self.assertEqual(self.request(data=self.payload('unsafe-branch-retry'))[0], 503)
        self.assertEqual(self.git('rev-parse', 'main'), self.base)

    def test_shutdown_interruption_and_crash_recovery_gate(self):
        self.mode('hang')
        self.assertEqual(self.request()[0], 202)
        deadline = time.monotonic() + 3
        while not (self.root / 'child.pid').exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.runner.close()
        self.runner = Runner(self.config)
        self.server.runner = self.runner
        self.assertEqual(self.result()['status'], 'interrupted')
        self.runner.close()
        # Simulate the durable state left by abrupt service death, without leaving
        # an uncontrolled child process in the test host.
        database = sqlite3.connect(self.config.state_dir / 'runs.sqlite')
        row = database.execute('SELECT data FROM runs WHERE id=?', ('run-1',)).fetchone()
        job = json.loads(row[0])
        job['status'] = 'running'
        database.execute('UPDATE runs SET data=? WHERE id=?', (json.dumps(job), 'run-1'))
        database.commit()
        database.close()
        lock_path = self.source / '.git' / 'factory-runner-service.lock'
        lock_path.write_text('{"run_id":"run-1"}')
        self.runner = Runner(self.config)
        self.server.runner = self.runner
        self.assertEqual(self.result()['status'], 'interrupted')
        self.assertEqual(self.request(data=self.payload('unsafe-retry'))[0], 503)
        self.assertTrue(self.runner.recovery_required)
        self.assertEqual(len(self.launches()), 1)


if __name__ == '__main__':
    unittest.main()
