"""Container policy and runner lifecycle with in-process fakes."""
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from factory.runner import service
from factory.runner.container import execution, launcher


class LauncherPolicy(unittest.TestCase):
    def test_arguments(self):
        self.assertEqual(launcher.parse(['start', 'Run-45.2']), ('start', 'factory-agent-Run-45.2'))
        for args in (['shell', 'run'], ['start'], ['start', 'run', '--privileged'],
                     ['stop', '../run'], ['status', 'x..y'], ['start', '--help'],
                     ['start', 'run.lock'], ['start', 'x' * 65], ['start', 'run\n']):
            with self.subTest(args=args), self.assertRaises(ValueError):
                launcher.parse(args)

    def test_preflight_requires_isolated_network_and_healthy_proxy(self):
        peer = {'Name': launcher.PROXY, 'IPv4Address': launcher.PROXY_IP + '/29'}
        network = {'Driver': 'bridge', 'Internal': True, 'EnableIPv6': False,
                   'Options': {'com.docker.network.bridge.gateway_mode_ipv4': 'isolated'},
                   'Containers': {'proxy': peer}}
        state = {'Running': True, 'Health': {'Status': 'healthy'}}
        def inspect(config, kind, *args):
            data = [network] if kind == 'network' else state
            return SimpleNamespace(stdout=json.dumps(data))
        with patch.object(launcher, 'docker', side_effect=inspect):
            launcher.preflight({})
            for field, unsafe in (('Internal', False), ('EnableIPv6', True), ('Options', {}),
                                  ('Containers', {'proxy': peer, 'extra': peer})):
                original = network[field]
                network[field] = unsafe
                with self.subTest(field=field), self.assertRaises(ValueError):
                    launcher.preflight({})
                network[field] = original
            state['Health']['Status'] = 'unhealthy'
            with self.assertRaises(ValueError):
                launcher.preflight({})

    def test_mounts_flags_and_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / 'run').mkdir()
            session = root / '.agent-sessions' / 'run'
            session.mkdir(parents=True)
            config = {'work_root': str(root), 'image': 'factory-agent:1',
                      'uid': 501, 'gid': 20, 'docker_host': 'unix:///root/docker.sock'}
            args = launcher.command(config, 'run', 'factory-agent-run')
            for flag in ('--platform=linux/arm64', '--read-only', '--cap-drop=ALL',
                         '--security-opt=no-new-privileges', '--memory=4g', '--cpus=2',
                         '--pids-limit=128', '--pull=never', '--tmpfs'):
                self.assertIn(flag, args)
            self.assertEqual(args[args.index('--user') + 1], '501:20')
            self.assertEqual(args[args.index('--network') + 1], launcher.NETWORK)
            self.assertEqual([arg for arg in args if arg.startswith('type=')],
                             [f'type=bind,src={root}/run,dst=/work,bind-recursive=disabled',
                              f'type=bind,src={session},dst=/session,bind-recursive=disabled'])
            self.assertNotIn('--env', args)
            with patch.object(launcher.subprocess, 'run') as call:
                launcher.docker(config, *args)
                self.assertEqual(call.call_args.kwargs['env'], launcher.ENV)
                self.assertEqual(set(launcher.ENV), {'PATH', 'HOME', 'DOCKER_CONFIG'})
            session.rmdir()
            session.symlink_to(root / 'run')
            with self.assertRaises(ValueError):
                launcher.command(config, 'run', 'factory-agent-run')


class ContainerLifecycle(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.runner = service.Runner.__new__(service.Runner)
        self.runner.config = service.Config(
            'owner/repository', 1, root / 'repo', root / 'state', root / 'work',
            'h' * 32, 'fake-github-token', '', container_mode=True)
        self.runner.config.state_dir.mkdir()
        self.runner.config.work_root.mkdir()
        self.runner._mutex = threading.RLock()
        self.runner._stop = threading.Event()
        self.runner.recovery_required = False
        self.runner.base_env = {'PATH': '/usr/bin:/bin'}
        self.runner._marker = lambda value: None
        self.run_id = 'run45'
        self.work = self.runner.config.work_root / self.run_id
        self.session = self.runner._session_home(self.run_id)
        self.job = {'run_id': self.run_id, 'branch': 'factory/' + self.run_id}
        self.task = SimpleNamespace(digest='spec', specification='task body')
        self.runner.get = lambda run: self.job
        self.runner._save = lambda job: None
        self.runner._approved = lambda request: self.task
        self.runner._answer = lambda *args: 'owner answer'
        self.runner._git = self.git
        self.calls = []
        self.mode = 'waiting'
        self.sid = '12345678-1234-1234-1234-123456789012'
        popen = patch.object(execution.subprocess, 'Popen', side_effect=self.popen)
        run = patch.object(execution.subprocess, 'run', side_effect=self.launcher_call)
        self.spawn = popen.start()
        run.start()
        self.addCleanup(popen.stop)
        self.addCleanup(run.stop)

    def git(self, directory, *args):
        if args[:2] == ('worktree', 'add'):
            self.work.mkdir()
            (self.work / '.git').write_text('gitdir: /trusted/worktree\n')
        if args[0] == 'symbolic-ref':
            return self.job['branch'] if directory == self.work else 'refs/heads/main'
        return 'base' if args[0] == 'rev-parse' else ''

    def popen(self, args, *, stdin, stdout, stderr, env, start_new_session):
        self.assertEqual(args, ['/usr/bin/sudo', '-n', '--', execution.LAUNCHER, 'start', self.run_id])
        self.assertEqual(env, execution.ENV)
        self.assertNotIn('fake-github-token', str([args, env]))
        process = SimpleNamespace(returncode=None)
        if self.mode != 'unavailable':
            stderr.write(execution.CREATE)
            stderr.flush()
        if self.mode in ('waiting', 'complete'):
            output = {'status': 'needs_input' if self.mode == 'waiting' else 'completed',
                      'summary': 'summary', 'question': 'Human question'}
            stdout.write((json.dumps({'type': 'thread.started', 'thread_id': self.sid}) + '\n').encode())
            stdout.write((json.dumps({'type': 'item.completed', 'item': {
                'type': 'agent_message', 'text': json.dumps(output)}}) + '\n').encode())
        def communicate(input, timeout):
            if input is not None:
                envelope, prompt = input.split(b'\n', 1)
                self.calls.append(('envelope', json.loads(envelope), prompt))
            if self.mode == 'timeout':
                raise subprocess.TimeoutExpired(args, timeout)
            process.returncode = 1 if self.mode == 'unavailable' else 0
        def wait(timeout):
            process.returncode = 137 if process.returncode is None else process.returncode
            return process.returncode
        process.communicate = communicate
        process.wait = wait
        return process

    def launcher_call(self, args, **kwargs):
        self.assertEqual(args[:4], ['/usr/bin/sudo', '-n', '--', execution.LAUNCHER])
        self.assertEqual(kwargs['env'], execution.ENV)
        self.calls.append((args[-2], args[-1]))

    def execute(self, answered=None):
        self.runner._execute({'run_id': self.run_id}, self.task, answered)

    def test_preflight_failure_has_no_host_fallback(self):
        self.mode = 'unavailable'
        self.execute()
        self.assertEqual(self.job['error']['code'], 'isolation_unavailable')
        self.assertEqual(self.spawn.call_count, 1)

    def test_timeout_stops_and_confirms(self):
        self.mode = 'timeout'
        with patch.object(service.time, 'monotonic', side_effect=[0, 1, 2, 1801]):
            self.execute()
        self.assertEqual(self.job['status'], 'timed_out')
        self.assertEqual(self.calls[-2:], [('stop', self.run_id), ('status', self.run_id)])

    def test_cleanup_failure_blocks_future_execution(self):
        with patch.object(execution.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, [])):
            self.execute()
        self.assertEqual(self.job['error']['code'], 'cleanup_failed')
        self.assertTrue(self.runner.recovery_required)

    def test_restart_stops_orphan(self):
        config = self.runner.config
        config.repo_path.mkdir()
        database = sqlite3.connect(config.state_dir / 'runs.sqlite')
        database.execute('CREATE TABLE runs (id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, data TEXT NOT NULL)')
        self.job.update(status='running', container_mode=True)
        database.execute('INSERT INTO runs VALUES (?, ?, ?)', (self.run_id, 'spec', json.dumps(self.job)))
        database.commit()
        database.close()

        def git(instance, directory, *args):
            responses = {
                ('rev-parse', '--show-toplevel'): str(config.repo_path),
                ('remote', 'get-url', 'origin'): 'https://github.com/owner/repository',
                ('symbolic-ref', 'HEAD'): 'refs/heads/main',
                ('rev-parse', '--git-common-dir'): str(config.repo_path),
            }
            return responses.get(args, '')
        with patch.object(service.Runner, '_git', git):
            restarted = service.Runner(config)
        try:
            self.assertEqual(restarted.get(self.run_id)['status'], 'interrupted')
            self.assertEqual(self.calls, [('stop', self.run_id), ('status', self.run_id)])
        finally:
            restarted.close()

    def test_continuation_reuses_session_and_worktree(self):
        self.execute()
        self.assertEqual(self.job['status'], service.WAITING)
        (self.session / '.codex' / 'fixture').write_text('session content')
        (self.work / 'fixture').write_text('worktree content')
        self.mode = 'complete'
        def validate(work, *args):
            self.assertEqual(work, self.work)
            self.assertEqual((self.session / '.codex' / 'fixture').read_text(), 'session content')
            self.assertEqual((work / 'fixture').read_text(), 'worktree content')
            return {'status': 'passed'}, [], 'binding', None
        with patch.object(service.validation, 'validate', side_effect=validate):
            self.execute((self.job['question_id'], 'owner answer'))
        self.assertEqual(self.job['status'], 'succeeded')
        envelopes = [call for call in self.calls if call[0] == 'envelope']
        self.assertEqual([call[1]['session'] for call in envelopes], [None, self.sid])
        self.assertIn(b'owner answer', envelopes[-1][2])
        self.assertFalse(self.session.exists())
