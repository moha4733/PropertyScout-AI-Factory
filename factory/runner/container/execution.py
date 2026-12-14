"""Unprivileged launcher client. Docker configuration stays in the launcher."""
import json
import os
import subprocess

LAUNCHER = '/usr/local/libexec/factory-agent'
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C'}
CREATE = b'factory-agent-create\n'


class IsolationUnavailable(RuntimeError):
    pass


class ContainerCleanupFailed(RuntimeError):
    pass


class ContainerExecution:
    def __init__(self, run_id):
        self.run_id = run_id
        self.process = None

    def argv(self, action):
        return ['/usr/bin/sudo', '-n', '--', LAUNCHER, action, self.run_id]

    def start(self, schema, session, prompt, output, stderr, home):
        permit = home / '.launch'
        permit.unlink(missing_ok=True)
        with permit.open('xb'):
            pass
        try:
            self.process = subprocess.Popen(self.argv('start'), stdin=subprocess.PIPE,
                                            stdout=output, stderr=stderr, env=ENV,
                                            start_new_session=True)
        except OSError as error:
            raise IsolationUnavailable() from error
        return json.dumps({'schema': schema, 'session': session}).encode() + b'\n' + prompt

    @staticmethod
    def creating(stderr):
        return CREATE.strip() in os.pread(stderr.fileno(), 4096, 0).splitlines()

    def cleanup(self):
        process = self.process
        for action in ('stop', 'status'):
            subprocess.run(self.argv(action), env=ENV, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=22 if action == 'stop' else 8, check=True)
        if process is not None:
            process.wait(timeout=3)


def result_from_events(events):
    with events.open('rb') as stream:
        stream.seek(max(0, events.stat().st_size - 262144))
        tail = stream.read(262144)
    for line in reversed(tail.splitlines()):
        try:
            event = json.loads(line)
        except (ValueError, UnicodeError):
            continue
        if isinstance(event, dict) and event.get('type') == 'item.completed':
            item = event.get('item')
            if isinstance(item, dict) and item.get('type') == 'agent_message':
                text = item.get('text')
                if isinstance(text, str) and len(text.encode()) <= 65536:
                    return json.loads(text)
                break
    raise ValueError('Missing bounded structured result')
