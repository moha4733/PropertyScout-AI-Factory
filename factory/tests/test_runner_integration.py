"""Start Task <-> Python HTTP Runner integration.

The exported Start Task graph is executed by an n8n-style executor (real node sources, real HTTP)
against a stateful local GitHub fixture and the real runner service running a controlled fixture
executable. No AI tokens, real GitHub writes, n8n instance or deployment are involved.
"""
from copy import deepcopy
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

from factory.runner.service import Config, HTTPServer, Runner
from factory.runner.tests.fixtures import comment, evidence

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / 'workflows' / 'start-task.json'
EXECUTOR = Path(__file__).with_name('start_task_executor.cjs')
CODEX_FIXTURE = ROOT / 'runner' / 'tests' / 'codex_fixture.py'
TOKEN = 'integration-runner-token-' + 'x' * 32
GITHUB, CODEX = 'integration-github-secret', 'integration-codex-secret'


class GitHub:
    """Stateful GitHub: serves Start Task polling/writes and the runner's independent verification."""

    def __init__(self, remote=None):
        self.remote, self.pulls, self.forbidden = remote, [], []
        self.pr_lock, self.lose_pr_response = threading.Lock(), False
        data = evidence()
        self.repo, self.comments = data['repo'], data['comments']
        self.issue = {**data['issue'], 'id': 24000, 'html_url': 'https://fixture.invalid/24',
                      'labels': [{'name': 'factory:approved'}]}
        self.next_id, self.events, self.hook, self.others = 200, [], None, []
        for c in self.comments:
            c['html_url'] = f"https://fixture.invalid/comments/{c['id']}"
            c['author_association'] = 'OWNER'
        self.add('<!-- basic-a:handoff:102 -->\n## Approved task handoff\n' + self.comments[2]['body'])
        gh = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def reply(self, code, value):
                raw = json.dumps(value).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                path = self.path.split('?')[0]
                if 'merge' in path:
                    gh.forbidden.append(('GET', path))
                if path == '/repos/fixture/factory/pulls':
                    head = parse_qs(urlsplit(self.path).query).get('head', [''])[0]
                    return self.reply(200, [x for x in gh.pulls if head in ('', 'fixture:' + x['head']['ref'])])
                if path == '/repos/fixture/factory':
                    return self.reply(200, gh.repo)
                if path == '/repos/fixture/factory/issues':
                    return self.reply(200, [gh.issue, *gh.others])
                if path == '/repos/fixture/factory/issues/24':
                    return self.reply(200, gh.issue)
                if path == '/repos/fixture/factory/issues/24/comments':
                    return self.reply(200, gh.comments)
                self.reply(404, {})

            def body(self):
                return json.loads(self.rfile.read(int(self.headers['Content-Length'])))

            def do_POST(self):
                if 'merge' in self.path:
                    gh.forbidden.append(('POST', self.path))
                if self.path == '/repos/fixture/factory/pulls':
                    return self.create_pull()
                if self.path == '/repos/fixture/factory/issues/24/comments':
                    created = gh.add(self.body()['body'])
                    gh.events.append(('comment', created['body'].split('\n')[0]))
                    return self.reply(201, created)
                self.reply(404, {})

            def create_pull(self):
                data = self.body()
                with gh.pr_lock:
                    sha = subprocess.run(['git', '-C', str(gh.remote), 'rev-parse', '--verify', 'refs/heads/' + data['head']],
                                         capture_output=True, text=True).stdout.strip()
                    if not sha or data['base'] != 'main':
                        return self.reply(422, {'message': 'Validation Failed'})
                    if any(x['head']['ref'] == data['head'] and x['base']['ref'] == data['base'] and x['state'] == 'open'
                           for x in gh.pulls):
                        return self.reply(422, {'message': 'Validation Failed',
                                                'errors': [{'message': 'A pull request already exists'}]})
                    gh.pulls.append({'number': 30 + len(gh.pulls), 'state': 'open', 'title': data['title'],
                                     'body': data['body'], 'draft': data.get('draft', False), 'user': {'id': 42, 'type': 'User'},
                                     'html_url': 'https://fixture.invalid/pull/%d' % (30 + len(gh.pulls)),
                                     'created_at': '2027-01-01T00:00:00Z', 'merged_at': None, 'merged': False,
                                     'head': {'ref': data['head'], 'sha': sha, 'repo': {'full_name': 'fixture/factory'}},
                                     'base': {'ref': data['base'], 'repo': {'full_name': 'fixture/factory'}}})
                    gh.events.append(('pull', data['head']))
                    created = gh.pulls[-1]
                if gh.lose_pr_response:
                    gh.lose_pr_response = False
                    self.connection.close()
                    return
                self.reply(201, created)

            def do_PUT(self):
                if 'merge' in self.path:
                    gh.forbidden.append(('PUT', self.path))
                if self.path == '/repos/fixture/factory/issues/24/labels':
                    gh.issue['labels'] = [{'name': n} for n in self.body()['labels']]
                    gh.events.append(('labels', [x['name'] for x in gh.issue['labels']]))
                    return self.reply(200, gh.issue['labels'])
                self.reply(404, {})

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def add(self, body):
        self.next_id += 1
        created = comment(self.next_id, body)
        created.update(author_association='OWNER', html_url=f'https://fixture.invalid/comments/{self.next_id}')
        self.comments.append(created)
        return created

    @property
    def lifecycle(self):
        return [x['name'] for x in self.issue['labels'] if x['name'].startswith('factory:')]

    def bodies(self, marker):
        return [c['body'] for c in self.comments if c['body'].startswith(marker)]

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class RunnerProxy:
    """Real TCP/HTTP hop in front of the runner for lost responses and controlled failures."""

    def __init__(self, upstream, github):
        self.upstream, self.github = upstream, github
        self.mode = None          # None | 'lose' | 'withdraw' | ('status', code) | ('body', code, json)
        self.only = None          # restrict fault injection to paths containing this text
        self.requests = []        # POST /tasks bodies
        self.calls = []           # every (method, path) forwarded
        proxy = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def forward(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                proxy.calls.append((self.command, self.path))
                if self.command == 'POST' and self.path == '/tasks':
                    proxy.requests.append(json.loads(raw))
                    github.events.append(('runner', 'POST /tasks'))
                elif self.command == 'POST':
                    github.events.append(('runner', 'POST ' + self.path))
                armed = proxy.mode is not None and (proxy.only is None or proxy.only in self.path)
                mode = proxy.mode if armed else None
                if mode in ('lose', 'withdraw'):
                    proxy.mode = None
                if isinstance(mode, tuple) and mode[0] == 'status':
                    return self.respond(mode[1], {'error': {'code': 'fixture', 'message': 'fixture'}})
                if isinstance(mode, tuple) and mode[0] == 'body':
                    return self.respond(mode[1], mode[2])
                if mode == 'withdraw':  # Product Owner withdraws after n8n verified, before runner admission
                    github.add('factory withdraw 102')
                request = Request(proxy.upstream + self.path, data=raw if self.command == 'POST' and raw else
                                  (b'' if self.command == 'POST' else None), method=self.command,
                                  headers={k: v for k, v in self.headers.items() if k.lower() not in ('host', 'content-length')})
                try:
                    with urlopen(request, timeout=60) as response:
                        code, body = response.status, response.read()
                except HTTPError as error:
                    with error:
                        code, body = error.code, error.read()
                if mode == 'lose':       # runner has processed the request; the response is lost
                    self.connection.close()
                    return
                self.respond(code, json.loads(body))

            do_GET = do_POST = forward

            def respond(self, code, value):
                raw = json.dumps(value).encode()
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class IntegrationBase(unittest.TestCase):
    workflow = WORKFLOW
    DELIVERY = 'integration-delivery-secret'

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='factory-start-integration-')
        self.root = Path(self.temp.name)
        self.source = self.root / 'source'
        self.source.mkdir()
        for args in [('init', '-b', 'main'), ('remote', 'add', 'origin', 'https://github.com/fixture/factory.git'),
                     ('config', 'user.email', 'fixture@example.invalid'), ('config', 'user.name', 'Fixture')]:
            self.git(*args)
        (self.source / 'README.md').write_text('base\n')
        self.git('add', 'README.md')
        self.git('commit', '-m', 'base')
        self.remote = self.root / 'origin.git'
        subprocess.run(['git', 'init', '--bare', '-b', 'main', str(self.remote)], check=True, capture_output=True)
        self.git('push', str(self.remote), 'main:refs/heads/main')
        self.base = self.git('rev-parse', 'main')
        self.github = GitHub(self.remote)
        self.control = control = self.root / 'control.json'
        control.write_text(json.dumps({'root': str(self.root), 'mode': 'success', 'delay': 0.4,
                                       'secrets': [TOKEN, GITHUB, CODEX, self.DELIVERY]}))
        self.config = Config('fixture/factory', 42, self.source, self.root / 'state', self.root / 'worktrees',
                             TOKEN, GITHUB, CODEX, codex_command=(sys.executable, str(CODEX_FIXTURE), str(control)),
                             github_api_url=self.github.url, kill_grace_seconds=0.05,
                             delivery_token=self.DELIVERY, delivery_remote=str(self.remote))
        self.runner = Runner(self.config)
        self.server = HTTPServer(self.runner)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.proxy = RunnerProxy(f'http://127.0.0.1:{self.server.server_port}', self.github)
        self.token = TOKEN

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.proxy.close()
        deadline = time.monotonic() + 8
        while self.runner._busy and time.monotonic() < deadline:
            time.sleep(0.02)
        self.runner.close()
        self.github.close()
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.source), *args], stderr=subprocess.DEVNULL).decode().strip()

    def poll(self, auto=True, abort_after=None, **inputs):
        settings = {'owner': 'fixture', 'repo': 'factory', 'product_owner_id': '42',
                    'runner_url': self.proxy.url, **inputs}
        if auto is not None:
            settings['automatic_start_enabled'] = 'true' if auto else 'false'
        result = subprocess.run(['node', str(EXECUTOR)], text=True, capture_output=True, timeout=60, input=json.dumps({
            'workflow': str(self.workflow), 'github_url': self.github.url, 'inputs': settings,
            'credentials': {'runner_token': self.token}, 'abort_after': abort_after}))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def set_mode(self, mode='success', delay=0.4):
        self.control.write_text(json.dumps({'root': str(self.root), 'mode': mode, 'delay': delay,
                                           'secrets': [TOKEN, GITHUB, CODEX, self.DELIVERY]}))

    def launches(self):
        path = self.root / 'launches.jsonl'
        return len(path.read_text().splitlines()) if path.exists() else 0

    def settle(self):
        deadline = time.monotonic() + 10
        while self.runner._busy and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertIsNone(self.runner._busy)

    RUN = 'issue-24-103'

    def assert_building_after_admission(self):
        self.assertEqual(self.github.lifecycle, ['factory:building'])
        order = [e[0] + ':' + str(e[1]) for e in self.github.events]
        intent = next(n for n, e in enumerate(self.github.events) if e[1].startswith('<!-- basic-a:run-intent:'))
        submit = next(n for n, e in enumerate(self.github.events) if e[0] == 'runner')
        building = next(n for n, e in enumerate(self.github.events) if e == ('labels', ['factory:building']))
        self.assertLess(intent, submit, order)
        self.assertLess(submit, building, order)


class StartTaskIntegrationTests(IntegrationBase):
    def test_disabled_by_default_and_manual_start_is_preserved(self):
        raw = WORKFLOW.read_text()
        inputs = {a['name']: a['value'] for n in json.loads(raw)['nodes'] if n['name'] == 'Inputs'
                  for a in n['parameters']['assignments']['assignments']}
        self.assertEqual(inputs['automatic_start_enabled'], 'false')
        self.assertTrue(self.poll(auto=None)['ok'])  # exported default
        self.assertEqual((self.proxy.requests, self.launches()), ([], 0))
        self.assertEqual(self.github.lifecycle, ['factory:approved'])
        self.github.add('factory start 102 manual-run factory/manual')
        self.assertTrue(self.poll(auto=False)['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:building'])
        self.assertTrue(self.github.bodies('<!-- basic-a:start:102:manual-run -->'))
        self.assertEqual((self.proxy.requests, self.launches()), ([], 0))

    def test_successful_admission_records_run_first_and_building_only_after_202(self):
        result = self.poll()
        self.assertTrue(result['ok'], result)
        self.assert_building_after_admission()
        self.assertEqual(self.proxy.requests, [{'run_id': self.RUN, 'issue_number': 24,
                                                 'spec_comment_id': 102, 'approval_comment_id': 103}])
        self.settle()
        self.assertEqual(self.launches(), 1)
        self.assertEqual(self.runner.get(self.RUN)['branch'], 'factory/' + self.RUN)
        self.assertEqual(self.runner.get(self.RUN)['status'], 'succeeded')
        start = self.github.bodies('<!-- basic-a:start:102:' + self.RUN)[0]
        self.assertIn('\nBranch: factory/' + self.RUN + '\n', start)
        self.assertIn('\nExecution: automatic runner\n', start)

    def test_repeated_polling_never_duplicates_execution(self):
        self.assertTrue(self.poll()['ok'])
        for _ in range(3):
            self.assertTrue(self.poll()['ok'])
        self.settle()
        self.assertEqual(len(self.proxy.requests), 1)
        self.assertEqual(self.launches(), 1)
        self.assertEqual(len(self.github.bodies('<!-- basic-a:run-intent:')), 1)
        self.assertEqual(len(self.github.bodies('<!-- basic-a:start:102:')), 1)

    def test_lost_response_reuses_run_id_without_second_launch(self):
        self.proxy.mode = 'lose'
        first = self.poll()
        self.assertFalse(first['ok'])
        self.assertIn('unconfirmed', first['error'])
        self.assertEqual(self.github.lifecycle, ['factory:approved'])
        self.assertEqual(self.github.bodies('<!-- basic-a:start:'), [])
        self.assertTrue(self.poll()['ok'])
        self.assert_building_after_admission()
        self.settle()
        self.assertEqual({r['run_id'] for r in self.proxy.requests}, {self.RUN})
        self.assertEqual(len(self.proxy.requests), 2)
        self.assertEqual(self.launches(), 1)
        self.assertEqual(len(self.github.bodies('<!-- basic-a:run-intent:')), 1)

    def test_interrupted_executions_resume_with_the_same_run_id(self):
        # Killed after the durable run ID record but before any request.
        self.assertFalse(self.poll(abort_after='Record run ID before submission')['ok'])
        self.assertEqual((self.proxy.requests, self.github.lifecycle), ([], ['factory:approved']))
        # Killed after the runner admitted the task but before n8n recorded it.
        self.assertFalse(self.poll(abort_after='Submit to runner')['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:approved'])
        # Killed after the start record but before the Building label.
        self.assertFalse(self.poll(abort_after='Record automatic start')['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:approved'])
        submitted = len(self.proxy.requests)
        self.assertTrue(self.poll()['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:building'])
        self.assertEqual(len(self.proxy.requests), submitted)  # finishing needs no second submission
        self.settle()
        self.assertEqual({r['run_id'] for r in self.proxy.requests}, {self.RUN})
        self.assertEqual(self.launches(), 1)
        self.assertEqual(len(self.github.bodies('<!-- basic-a:run-intent:')), 1)
        self.assertEqual(len(self.github.bodies('<!-- basic-a:start:102:')), 1)  # recorded once, never duplicated

    def test_withdrawal_before_polling_or_before_admission_never_starts(self):
        self.proxy.mode = 'withdraw'  # withdrawn between n8n verification and runner admission
        result = self.poll()
        self.assertFalse(result['ok'])
        self.assertIn('HTTP 403', result['error'])
        self.assertEqual(self.github.lifecycle, ['factory:approved'])
        self.assertEqual((self.launches(), self.github.bodies('<!-- basic-a:start:')), (0, []))
        # The next poll sees the withdrawal and never contacts the runner.
        sent = len(self.proxy.requests)
        self.assertTrue(self.poll()['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:waiting-for-you'])
        self.assertEqual((len(self.proxy.requests), self.launches()), (sent, 0))

    def test_runner_rejections_and_connection_failures_never_report_success(self):
        for code in (403, 409, 503, 500):
            with self.subTest(code=code):
                self.proxy.mode = ('status', code)
                result = self.poll()
                self.assertFalse(result['ok'])
                self.assertIn(f'HTTP {code}' if code != 500 else 'unexpected runner response', result['error'])
                self.assertEqual(self.github.lifecycle, ['factory:approved'])
                self.assertEqual(self.github.bodies('<!-- basic-a:start:'), [])
        self.proxy.close()  # connection refused
        result = self.poll()
        self.assertFalse(result['ok'])
        self.assertIn('unconfirmed', result['error'])
        self.assertEqual((self.github.lifecycle, self.launches()), (['factory:approved'], 0))
        self.assertEqual(len(self.github.bodies('<!-- basic-a:run-intent:')), 1)  # same ID kept

    def test_runner_enforces_single_active_task_and_wrong_token_is_rejected(self):
        self.token = 'wrong-token-' + 'y' * 32
        self.assertFalse(self.poll()['ok'])
        self.assertEqual((self.github.lifecycle, self.launches()), (['factory:approved'], 0))
        self.token = TOKEN
        self.runner._busy = 'another-task'  # one development task is already active
        result = self.poll()
        self.assertFalse(result['ok'])
        self.assertIn('HTTP 409', result['error'])
        self.assertEqual((self.github.lifecycle, self.launches()), (['factory:approved'], 0))
        self.runner._busy = None
        self.assertTrue(self.poll()['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:building'])

    def test_credentials_and_runner_location_stay_outside_workflow_source(self):
        raw = WORKFLOW.read_text()
        workflow = json.loads(raw)
        self.assertNotIn(TOKEN, raw)
        self.assertNotIn('Bearer', raw)
        submit = next(n for n in workflow['nodes'] if n['name'] == 'Submit to runner')
        self.assertEqual(submit['parameters']['authentication'], 'genericCredentialType')
        self.assertEqual(submit['parameters']['genericAuthType'], 'httpHeaderAuth')
        self.assertNotIn('credentials', submit)
        self.assertFalse(submit.get('retryOnFail'))
        self.assertTrue(all('credentials' not in n for n in workflow['nodes']))

    def test_automatic_records_stay_compatible_with_pull_request_tracking(self):
        self.assertTrue(self.poll()['ok'])
        self.settle()
        tracker = json.loads((ROOT / 'workflows' / 'track-pull-requests.json').read_text())
        source = next(n['parameters']['jsCode'] for n in tracker['nodes'] if n['name'] == 'Verify task and branch')
        script = r'''
const verify = new Function('$', '$json', SOURCE);
const comments = COMMENTS;
const issue = {number: 24, user: {id: 42, type: 'User'}, author_association: 'OWNER',
  body: 'I personally reviewed and submitted this Issue; it was not submitted by an agent.'};
const pr = branch => ({number: 30, body: 'Closes #24', created_at: '2027-01-01T00:00:00Z', merged_at: null,
  base: {ref: 'main', repo: {full_name: 'fixture/factory'}}, head: {ref: branch, repo: {full_name: 'fixture/factory'}}});
const run = (c, branch) => verify(n => n === 'Inputs' ? {first: () => ({json: {}})} :
  {item: {json: {issue, pr: pr(branch), owner: 'fixture', repo: 'factory', product_owner_id: '42'}}},
  {body: c, headers: {}}).json.task_verified;
const good = 'factory/RUN';
const without = marker => comments.filter(c => !c.body.startsWith(marker));
console.log(JSON.stringify([run(comments, good), run(comments, 'factory/other'),
  run(without('<!-- basic-a:run-intent:'), good), run(without('<!-- basic-a:start:'), good)]));
'''.replace('SOURCE', json.dumps(source)).replace('COMMENTS', json.dumps(self.github.comments)).replace('RUN', self.RUN)
        # Comment timestamps are fixture-relative; the PR is created after every record.
        result = subprocess.run(['node', '-e', script], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [True, False, False, False])


if __name__ == '__main__':
    unittest.main()
