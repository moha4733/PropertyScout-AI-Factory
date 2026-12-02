"""Synthetic GitHub evidence and a real local HTTP dependency fixture."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time

OWNER = {'id': 42, 'type': 'User', 'login': 'fixture'}
CRITERIA = [
    'POST /tasks returns HTTP 202 asynchronously with a run ID.',
    'Verify genuine Product Owner approval; client approval flags are insufficient.',
    'Only one task executes; concurrent requests receive 409 and run IDs are idempotent.',
    'Use a separate feature branch and protect main.',
    'Run Codex non-interactively and protect credentials.',
    'Provide both status and result endpoints.',
    'Use a 1800-second default timeout, terminate children, and release the lock.',
    'Report structured failures and human questions without automatically answering them.',
    'Authenticate HTTP, bind locally, and prohibit arbitrary commands and paths.',
    'Test asynchronous behavior, concurrency, duplicates, approval, branches, results, errors and cleanup.',
    'Use human PR review and merge; never approve or merge automatically.',
]


def when(n):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=n)).isoformat()


def comment(n, body):
    return {'id': n, 'body': body, 'user': deepcopy(OWNER), 'created_at': when(n),
            'updated_at': when(n), 'performed_via_github_app': None}


def evidence():
    body = ('### Original request\nBuild a Python runner.\n\n### Acceptance criteria\n\n' +
            '\n\n'.join(f'{n+1}. {text}' for n, text in enumerate(CRITERIA)) +
            '\n\n### Exclusions\nNo automatic merging.\n\n' +
            'I personally reviewed and submitted this Issue; it was not submitted by an agent.')
    feedback = comment(100, 'factory feedback\nUse HTTP 403 and never start Codex without current human approval.')
    text = ('<!-- basic-a:spec -->\n## Refinement draft: Python runner\n\n'
            '## Original Issue requirements (authoritative; preserved verbatim)\n\n' + body +
            '\n\n## Product Owner feedback (authoritative)\n\nFeedback comment 100:\n' +
            feedback['body'].split('\n', 1)[1] +
            '\n\n## AI refinement and verification guidance\n\n' +
            '\n\n'.join(f'### {heading}\n- Runner behavior' for heading in
                        ['User benefit', 'Scope', 'Exclusions', 'Assumptions', 'Dependencies', 'Edge cases']) +
            '\n\n### Verification of original acceptance criteria\n' +
            ''.join(f'\n**AC-{n+1:02}**\n{n+1}. {item}\n\nVerify: Automated behavioral test\n'
                    for n, item in enumerate(CRITERIA)) +
            '\n### Open questions\n- How should an unapproved specification be handled?')
    return {'repo': {'full_name': 'fixture/factory', 'owner': deepcopy(OWNER)},
            'issue': {'number': 24, 'state': 'open', 'user': deepcopy(OWNER),
                      'author_association': 'OWNER', 'created_at': when(1), 'body': body,
                      'labels': [{'name': 'factory:approved'}]},
            'comments': [feedback, comment(101, '<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:100 -->'),
                         comment(102, text), comment(103, 'factory approve 102')]}


class GitHubFixture:
    def __init__(self):
        self.data = evidence()
        self.calls = []
        self.status = 200
        self.delay = 0
        self.link = ''
        self.withdraw_after_admission = False
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                fixture.calls.append((self.path, self.headers.get('Authorization')))
                if fixture.withdraw_after_admission and len(fixture.calls) == 4:
                    fixture.data['comments'].append(comment(110, 'factory withdraw 102'))
                if fixture.delay:
                    time.sleep(fixture.delay)
                routes = {'/repos/fixture/factory': 'repo', '/repos/fixture/factory/issues/24': 'issue',
                          '/repos/fixture/factory/issues/24/comments?per_page=100': 'comments'}
                value = fixture.data.get(routes.get(self.path, ''), {'message': 'Unmodeled fixture route'})
                self.send_response(fixture.status if self.path in routes else 501)
                self.send_header('Content-Type', 'application/json')
                if fixture.link:
                    self.send_header('Link', fixture.link)
                self.end_headers()
                try:
                    self.wfile.write(json.dumps(value).encode())
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
