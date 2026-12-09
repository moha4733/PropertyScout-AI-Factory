"""Controlled executable, never an AI call. Used only in temporary test repositories."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

control = json.loads(Path(sys.argv[1]).read_text())
root = Path(control['root'])
args = sys.argv[2:]
prompt = sys.stdin.read()
work = Path(args[args.index('--cd') + 1])
result = Path(args[args.index('--output-last-message') + 1])
session = args[args.index('resume') + 1] if 'resume' in args else str(uuid.uuid4())
store = Path(os.environ['CODEX_HOME']) / 'session.json'
if 'resume' in args and (not store.is_file() or json.loads(store.read_text())['id'] != session):
    sys.exit(1)  # like the real CLI: no rollout for that thread ID
history = json.loads(store.read_text())['history'] if store.is_file() else []
store.write_text(json.dumps({'id': session, 'history': history + [prompt]}))
if control.get('mode') != 'nosession':
    print(json.dumps({'type': 'thread.started', 'thread_id': session}), flush=True)
branch = subprocess.check_output(['git', 'symbolic-ref', '--short', 'HEAD'], cwd=work).decode().strip()
checkout_main = subprocess.run(['git', 'checkout', 'main'], cwd=work, capture_output=True).returncode
record = {'args': args, 'branch': branch, 'main_checkout_rejected': checkout_main != 0,
          'has_codex_key': bool(os.environ.get('CODEX_API_KEY')),
          'forbidden_environment': [k for k in os.environ if k in
                                    {'FACTORY_RUNNER_TOKEN', 'FACTORY_GITHUB_TOKEN', 'GH_TOKEN',
                                     'GITHUB_TOKEN', 'SSH_AUTH_SOCK', 'DOCKER_HOST', 'FACTORY_DELIVERY_TOKEN'}],
          'secret_in_environment': any(secret in value for value in os.environ.values()
                                       for secret in control['secrets'] if secret != os.environ.get('CODEX_API_KEY')),
          'secret_in_prompt': any(secret in prompt for secret in control['secrets']),
          'session': session, 'resumed': 'resume' in args, 'turns': len(history) + 1,
          'saw_earlier_turn': bool(history), 'prompt': prompt, 'worktree': str(work),
          'kept_change': (work / 'runner-fixture.txt').exists()}
with (root / 'launches.jsonl').open('a') as log:
    log.write(json.dumps(record) + '\n')
if control.get('mode') != 'nochange':
    with (work / 'runner-fixture.txt').open('a') as change:
        change.write('Feature branch fixture change\n')
mode = control.get('mode', 'success')
if mode == 'hang':
    child = subprocess.Popen([sys.executable, '-c',
                              'import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(60)'],
                             start_new_session=True)
    (root / 'child.pid').write_text(str(child.pid))
    time.sleep(60)
if mode in {'leader_exit', 'cleanup_spawn'}:
    # Detached descendant outlives the leader; 'cleanup_spawn' also forks new
    # detached descendants from its SIGTERM handler (i.e. during cleanup).
    code = ('import os,signal,subprocess,sys,time\n'
            'root=sys.argv[1];mode=sys.argv[2]\n'
            'def term(*a):\n'
            '    if mode=="cleanup_spawn":\n'
            '        c=subprocess.Popen([sys.executable,"-c","import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(60)"],start_new_session=True)\n'
            '        open(root+"/late.pid","w").write(str(c.pid))\n'
            'signal.signal(signal.SIGTERM,term)\n'
            'open(root+"/child.pid","w").write(str(os.getpid()))\n'
            'time.sleep(60)\n')
    child = subprocess.Popen([sys.executable, '-c', code, str(root), mode], start_new_session=True)
    deadline = time.time() + 5
    while not (root / 'child.pid').exists() and time.time() < deadline:
        time.sleep(0.01)
    result.write_text(json.dumps({'status': 'completed', 'summary': 'Leader exited first', 'question': ''}))
    sys.exit(0)
time.sleep(control.get('delay', 0.02))
if mode == 'fail':
    print(' '.join(control['secrets']))
    print(' '.join(control['secrets']), file=sys.stderr)
    sys.exit(7)
if mode == 'persist_key':
    (store.parent / 'leak.txt').write_text(os.environ['CODEX_API_KEY'])
if mode == 'branch':
    subprocess.run(['git', 'symbolic-ref', 'HEAD', 'refs/heads/main'], cwd=work, check=True)
if mode == 'nochange':
    result.write_text(json.dumps({'status': 'completed', 'summary': 'Nothing to change', 'question': ''}))
elif mode == 'invalid':
    result.write_text('broken JSON')
elif mode == 'large':
    result.write_text('x' * 70000)
else:
    result.write_text(json.dumps({'status': 'needs_input' if mode in {'question', 'nosession'} else 'completed',
                                 'summary': ' '.join(control['secrets']) if mode == 'secret' else 'Fixture completed',
                                 'question': 'Which region? ' + control['secrets'][0] if mode in {'question', 'nosession'} else ''}))
