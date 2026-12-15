"""Controlled runner metrics checks with no services, model calls, or Git writes."""

import io
import json
from pathlib import Path
import socket
import sqlite3
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from factory.runner import service
from factory.runner.metrics import Metrics


class MetricsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        runner = self.runner = service.Runner.__new__(service.Runner)
        runner.config = SimpleNamespace(
            state_dir=self.root, work_root=self.root, repo_path=self.root,
            timeout_seconds=60, container_mode=True, http_token='fixture',
            delivery_token='fixture', delivery_remote='fixture-remote',
        )
        runner.db = sqlite3.connect(self.root / 'runs.sqlite')
        self.addCleanup(runner.db.close)
        runner.db.execute('CREATE TABLE runs (id TEXT PRIMARY KEY, fingerprint TEXT, data TEXT)')
        runner.metrics = Metrics(self.root)
        runner._mutex = threading.RLock()
        runner._delivery_lock = threading.Lock()
        runner._stop = threading.Event()
        runner._busy = None
        runner.recovery_required = False
        runner.base_env = {}
        self.request = dict(run_id='run-1', issue_number=24, spec_comment_id=102, approval_comment_id=103)
        self.task = SimpleNamespace(digest='digest', specification='private prompt')
        (self.root / 'run-1').mkdir()

    def job(self, **fields):
        return dict(self.request, branch='factory/run-1', status='queued',
                    created_at='2026-12-15T00:00:00Z', _metrics={}, questions=[],
                    spec_digest='digest', **fields)

    def http(self, token=None, method='GET', path='/metrics'):
        auth = '' if token is None else f'Authorization: Bearer {token}\r\n'
        client, server = socket.socketpair()
        with client, server:
            client.sendall(f'{method} {path} HTTP/1.0\r\n{auth}\r\n'.encode())
            service.Handler(server, ('local', 0), SimpleNamespace(runner=self.runner))
            server.shutdown(socket.SHUT_WR)
            with client.makefile('rb') as response:
                headers, body = response.read().split(b'\r\n\r\n', 1)
        return int(headers.split()[1]), json.load(io.BytesIO(body))

    def test_execution_and_continuation_measure_only_active_time(self):
        runner = self.runner
        runner._save(self.job(), 'fingerprint')
        session = '12345678-1234-1234-1234-123456789abc'
        times = iter([10, 11, 12, 15, 100, 101, 102, 107, 110])
        responses = [
            dict(status='needs_input', summary='private output', question='private question'),
            dict(status='completed', summary='private output', question=''),
        ]

        def git(directory, *args):
            return {('symbolic-ref', 'HEAD'): 'refs/heads/main',
                    ('symbolic-ref', '--short', 'HEAD'): 'factory/run-1',
                    ('status', '--porcelain'): ''}.get(args, 'base')

        with (
            patch.object(service, 'time', SimpleNamespace(monotonic=lambda: next(times))),
            patch.object(service, 'ContainerExecution') as container,
            patch.object(service, 'result_from_events', side_effect=responses),
            patch.object(service.validation, 'validate', return_value=(
                {'status': 'passed', 'output': 'private file contents'}, ['private flag'], 'binding', None)),
            patch.object(runner, '_git', side_effect=git),
            patch.object(runner, '_approved', return_value=self.task),
            patch.object(runner, 'sanitize', side_effect=lambda value: value),
            patch.object(runner, '_answer', return_value=(104, 'private answer')),
            patch.object(runner, '_continuable'),
            patch.object(runner, '_marker'),
            patch.object(runner, '_check_git_pointer'),
            patch.object(runner, '_git_pointer', return_value='pointer'),
            patch.object(runner, '_session_id', return_value=session),
            patch.object(service.threading, 'Thread', side_effect=lambda target, args, daemon:
                         SimpleNamespace(start=lambda: target(*args))),
        ):
            container.return_value.process.returncode = 0
            runner._execute(self.request, self.task)
            interim = runner.metrics.summary()['recent_runs'][0]
            self.assertEqual((interim['status'], interim['question_count'], interim['continuation_count']),
                             ('waiting_for_human', 1, 0))
            answer = {'question_id': runner.get('run-1')['question_id'], 'answer_comment_id': 104}
            runner.resume('run-1', answer)
            runner.resume('run-1', answer)

        code, summary = self.http('fixture')
        self.assertEqual(code, 200)
        record, = summary['recent_runs']
        self.assertEqual(record, dict(
            run_id='run-1', issue_number=24, status='succeeded', error_code=None,
            started_at=interim['started_at'], finished_at=runner.get('run-1')['finished_at'],
            execution_seconds=12, validation_seconds=3, delivery_seconds=None,
            question_count=1, continuation_count=1, validation_status='passed', flag_count=1,
        ))
        self.assertIsNotNone(record['started_at'])
        self.assertIsNotNone(record['finished_at'])
        self.assertNotIn(b'private', runner.metrics.path.read_bytes())
        self.assertNotIn('private', json.dumps(summary))

    def test_failure_and_metrics_write_failure_preserve_run_result(self):
        runner = self.runner
        runner._save(self.job(), 'fingerprint')
        with patch.object(runner, '_git', side_effect=RuntimeError), patch.object(runner, '_marker'):
            runner._execute(self.request, self.task)
        record, = runner.metrics.summary()['recent_runs']
        self.assertEqual((record['status'], record['error_code']), ('failed', 'execution_failed'))
        self.assertIsNone(record['validation_seconds'])
        self.assertIsNone(record['flag_count'])
        job = runner.get('run-1')
        with patch.object(runner.metrics, 'record', side_effect=sqlite3.OperationalError):
            runner._save(job)
        self.assertEqual(runner.get('run-1'), job)

    def test_authentication_and_bounded_summary(self):
        for index in range(25):
            job = self.job()
            job.update(run_id=f'run-{index:02}', created_at=f'2026-12-15T00:00:{index:02}Z',
                       status='succeeded' if index % 2 else 'failed', _metrics={'execution_seconds': index})
            self.runner._save(job, 'fingerprint')
        self.assertEqual(self.http()[0], 401)
        self.assertEqual(self.http('invalid')[0], 401)
        code, result = self.http('fixture')
        self.assertEqual(code, 200)
        self.assertEqual(result['runs_per_status'], {'succeeded': 12, 'failed': 13})
        self.assertEqual(result['median_duration_seconds'], 12)
        self.assertEqual(result['max_duration_seconds'], 24)
        self.assertEqual([r['run_id'] for r in result['recent_runs']],
                         [f'run-{index:02}' for index in range(24, 4, -1)])

    def test_delivery_retry_after_reopening_metrics(self):
        runner = self.runner
        job = self.job()
        job.update(status='succeeded', base_commit='base', validation={'status': 'passed'},
                   validation_fingerprint='binding', delivery={
                       'state': 'committed', 'commit': 'commit', 'files_changed': 1, 'changes': {},
                   })
        runner._save(job, 'fingerprint')

        def git(directory, *args):
            return {('symbolic-ref', '--short', 'HEAD'): 'factory/run-1',
                    ('symbolic-ref', 'HEAD'): 'refs/heads/main',
                    ('rev-parse', 'HEAD'): 'commit',
                    ('status', '--porcelain'): ''}.get(args, 'base')

        path = '/tasks/run-1/delivery'
        with (
            patch.object(runner, '_git', side_effect=git),
            patch.object(service.validation, 'fingerprint', return_value='binding'),
            patch.object(service.validation, 'snapshot'),
            patch.object(service.validation, 'tree'),
            patch.object(service.subprocess, 'run') as push,
            patch.object(service, 'time', SimpleNamespace(monotonic=iter([10, 11, 16, 100, 101]).__next__)),
        ):
            first = self.http('fixture', 'POST', path)
            runner.metrics = Metrics(self.root)
            second = self.http('fixture', 'POST', path)
        self.assertEqual(first[0], 200)
        self.assertEqual(first, second)
        push.assert_called_once()
        record, = runner.metrics.summary()['recent_runs']
        self.assertEqual(record['delivery_seconds'], 6)

    def test_recovery_reconciles_an_interrupted_run(self):
        job = self.job()
        job.update(status='running', _metrics={'started_at': '2026-12-15T00:00:00Z'})
        self.runner._save(job, 'fingerprint')
        config = self.runner.config
        config.repository = 'fixture/factory'
        config.owner_id = 42
        config.github_token = 'fixture'
        config.github_api_url = 'fixture'
        config.excluded_issues = ()

        def git(directory, *args):
            return {
                ('rev-parse', '--show-toplevel'): str(self.root),
                ('remote', 'get-url', 'origin'): 'https://github.com/fixture/factory',
                ('symbolic-ref', 'HEAD'): 'refs/heads/main',
                ('status', '--porcelain'): '',
                ('rev-parse', '--git-common-dir'): str(self.root),
            }.get(args, 'base')

        with patch.object(service.Runner, '_git', side_effect=git), patch.object(service, 'GitHubApproval'):
            for _ in range(2):
                restarted = service.Runner(config)
                try:
                    record, = restarted.metrics.summary()['recent_runs']
                    self.assertEqual(record['status'], 'interrupted')
                    self.assertEqual(record['error_code'], 'interrupted')
                    self.assertIsNone(record['execution_seconds'])
                    self.assertEqual(record['started_at'], '2026-12-15T00:00:00Z')
                finally:
                    restarted.close()
