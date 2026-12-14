"""Runner-owned validation of a content-bound worktree snapshot."""
from collections import Counter
from contextlib import ExitStack
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

from .processes import Supervisor

PATH = '/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin'
TOTAL_TIMEOUT = 300
COMMAND_TIMEOUT = 120
OUTPUT_LIMIT = 4096
SAFE_PATH = re.compile(r'[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.][A-Za-z0-9_.-]*)*')
PY_MODULE = re.compile(r'(?:[A-Za-z_][A-Za-z0-9_]*/)*test_[A-Za-z0-9_]+\.py')
NODE_SUFFIXES = ('.test.js', '.test.mjs', '.test.cjs')
# Python's own startup can add locale variables. Reconstruct the environment at exec.
EXEC_GATE = '''import os, sys
fd = int(sys.argv[1])
permitted = os.read(fd, 1) == b"1"
os.close(fd)
if permitted:
    os.execve(sys.argv[2], sys.argv[2:], {key: os.environ[key] for key in ("PATH", "HOME", "TMPDIR")})
sys.exit(125)
'''
UNITTEST = 'import os,runpy,sys; import unittest; sys.path.insert(0,os.getcwd()); runpy.run_module("unittest",run_name="__main__")'
MESSAGES = {
    'no_changes': 'The execution produced no changes to deliver',
    'validation_no_tests': 'Application changes require a discoverable test file',
    'validation_failed': 'A validation command failed',
    'validation_timeout': 'Validation exceeded its time limit',
    'validation_error': 'Validation could not be completed safely',
}


def git(work, deadline, *args):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError
    return subprocess.run(
        ['git', '--no-optional-locks', '-c', 'core.fsmonitor=false', '-C', str(work), *args],
        env={'PATH': PATH, 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_CONFIG_NOSYSTEM': '1',
             'GIT_CONFIG_GLOBAL': os.devnull},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=True, timeout=min(20, remaining),
    ).stdout


def tree(work, commit, deadline):
    files = {}
    for entry in git(work, deadline, 'ls-tree', '-rz', commit).split(b'\0')[:-1]:
        meta, path = entry.split(b'\t', 1)
        mode, _, oid = meta.split()
        files[os.fsdecode(path)] = (mode, oid)
    return files


def staged(work, deadline):
    files = {}
    for entry in git(work, deadline, 'ls-files', '--stage', '-z').split(b'\0')[:-1]:
        meta, path = entry.split(b'\t', 1)
        mode, oid, stage = meta.split()
        if stage != b'0':
            raise ValueError('Unmerged index')
        files[os.fsdecode(path)] = (mode, oid)
    return files


def fingerprint(files):
    data = [(path, mode.decode(), oid.decode()) for path, (mode, oid) in sorted(files.items())]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def snapshot(work, deadline, copy=None, stop=None):
    """Read regular files through directory descriptors without following links."""
    paths = git(work, deadline, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')
    algorithm = git(work, deadline, 'rev-parse', '--show-object-format').decode().strip()
    files = {}
    for path in sorted(set(os.fsdecode(item) for item in paths.split(b'\0')[:-1])):
        parts = path.split('/')
        if any(part.casefold() in {'', '.', '..', '.git'} for part in parts):
            raise ValueError('Unsafe snapshot path')
        if stop is not None and stop.is_set():
            raise InterruptedError
        if time.monotonic() >= deadline:
            raise TimeoutError
        with ExitStack() as stack:
            def open_at(name, flags, parent=None):
                fd = os.open(name, flags | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, fd)
                return fd

            try:
                directory = open_at(work, os.O_RDONLY | os.O_DIRECTORY)
                for part in parts[:-1]:
                    directory = open_at(part, os.O_RDONLY | os.O_DIRECTORY, directory)
                fd = open_at(parts[-1], os.O_RDONLY | os.O_NONBLOCK, directory)
            except FileNotFoundError:
                continue
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError('Unsupported snapshot file')
            mode = b'100755' if info.st_mode & stat.S_IXUSR else b'100644'
            digest = hashlib.new(algorithm, f'blob {info.st_size}\0'.encode())
            output = None
            if copy is not None:
                target = copy / path
                target.parent.mkdir(parents=True, exist_ok=True)
                output = stack.enter_context(target.open('xb'))
                target.chmod(0o700 if mode == b'100755' else 0o600)
            size = 0
            while chunk := os.read(fd, 65536):
                if stop is not None and stop.is_set():
                    raise InterruptedError
                if time.monotonic() >= deadline:
                    raise TimeoutError
                size += len(chunk)
                digest.update(chunk)
                if output is not None:
                    output.write(chunk)
            if size != info.st_size or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
                raise ValueError('Snapshot changed during read')
            files[path] = (mode, digest.hexdigest().encode())
    return files


def changes_and_flags(base, current, sanitize):
    changes = {path: ('A' if path not in base else 'D' if path not in current else 'M')
               for path in sorted(base.keys() | current.keys()) if base.get(path) != current.get(path)}
    flags = []
    added = Counter(current[path] for path, status in changes.items() if status == 'A')
    for path, status in changes.items():
        parts = path.split('/')
        is_test = (any(part in {'test', 'tests', '__tests__'} for part in parts[:-1])
                   or any(fnmatch.fnmatchcase(parts[-1], pattern)
                          for pattern in ('*.test.*', '*.spec.*', 'test_*.py', '*_test.py')))
        renamed = status == 'D' and added[base[path]] > 0
        if renamed:
            added[base[path]] -= 1
        if is_test and status != 'A':
            flags.append({'type': 'existing_test', 'path': sanitize(path)[:300],
                          'status': 'R' if renamed else status})
        if path.startswith('.github/'):
            flags.append({'type': 'github', 'path': sanitize(path)[:300], 'status': status})
    return changes, flags[:20]


def commands(profiles, changes, files):
    plan = []
    if 'application' in profiles:
        tests = sorted(path for path in files if path.startswith('application/') and path.endswith(NODE_SUFFIXES))
        if not tests:
            return [], 'validation_no_tests'
        if any(not SAFE_PATH.fullmatch(path) for path in tests):
            raise ValueError('Unsupported test path')
        plan.append(('application_tests', ['node', '--test', *tests]))
    if 'factory' in profiles:
        plan.append(('factory_compile', ['python3', '-I', '-X', 'pycache_prefix=../tmp/pycache', '-m', 'compileall', '-q', 'factory']))
        json_files = [path for path, status in changes.items() if status != 'D' and path.endswith('.json')]
        modules = [path for path, status in changes.items() if status != 'D'
                   and fnmatch.fnmatchcase(Path(path).name, 'test_*.py')]
        if any(not SAFE_PATH.fullmatch(path) for path in json_files):
            raise ValueError('Unsupported JSON path')
        if any(not PY_MODULE.fullmatch(path) for path in modules):
            raise ValueError('Unsupported Python module')
        if json_files:
            plan.append(('factory_json', ['python3', '-I', '-c',
                                         'import json,sys; [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:]]',
                                         *json_files]))
        if modules:
            plan.append(('factory_tests', ['python3', '-I', '-c', UNITTEST,
                                           *(path[:-3].replace('/', '.') for path in modules)]))
    return plan, None


def sandbox(runtime, plan, protected):
    launcher = Path('/usr/bin/sandbox-exec')
    if sys.platform != 'darwin' or not os.access(launcher, os.X_OK):
        raise OSError('Sandbox unavailable')
    executables = {}
    for _, argv in plan:
        executable = sys.executable if argv[0] == 'python3' else shutil.which(argv[0], path=PATH)
        if not executable:
            raise OSError('Validation executable unavailable')
        executables[argv[0]] = str(Path(executable).resolve())
    # Allow only the snapshot, its runtime directories and system runtime files.
    # Homebrew libraries are read-only dependencies of the interpreter (for example libsqlite3 for the sqlite3
    # module); they hold no user data and are not executable here.
    roots = ['/System/Library', '/usr/lib', '/usr/share', '/Library/Developer/CommandLineTools',
             '/opt/homebrew/Cellar', '/opt/homebrew/opt']
    # The interpreter's own installation (framework dylib, launcher app, standard library) may be read
    # and executed; nothing else outside the roots above is readable.
    prefixes = [str(Path(sys.base_prefix).resolve())] if 'python3' in executables else []
    paths = ' '.join(f'(subpath {json.dumps(path)})' for path in [str(runtime), *roots, *prefixes])
    binaries = ' '.join(f'(literal {json.dumps(path)})' for path in sorted(set(executables.values())))
    interpreter = ' '.join(f'(subpath {json.dumps(path)})' for path in prefixes)
    protected_paths = ' '.join(f'(subpath {json.dumps(str(path.resolve()))})' for path in protected)
    policy = (
        '(version 1)\n(deny default)\n'
        '(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "kern."))\n(allow process-fork)\n'
        # Path resolution needs the root directory and metadata (never contents) of other paths.
        '(allow file-read-metadata)\n(allow file-read* (literal "/"))\n'
        '(allow signal (target same-sandbox))\n'
        f'(allow process-exec {binaries} {interpreter})\n'
        f'(allow file-read* {paths} {binaries} (literal "/dev/null") (literal "/dev/urandom"))\n'
        # Subprocess DEVNULL opens /dev/null read-write; this one device is the only host path that may be written.
        '(allow file-write* (literal "/dev/null"))\n'
        f'(allow file-write* (subpath {json.dumps(str(runtime / "copy"))}) '
        f'(subpath {json.dumps(str(runtime / "home"))}) (subpath {json.dumps(str(runtime / "tmp"))}))\n'
        f'(deny file-read* file-write* {protected_paths})\n'
    )
    return launcher, policy, executables


def run_command(argv, runtime, deadline, stop):
    tail = bytearray()
    limit = min(deadline, time.monotonic() + COMMAND_TIMEOUT)
    if limit <= time.monotonic():
        return 'timeout', None, ''
    if stop.is_set():
        return 'error', None, ''
    supervisor = Supervisor()
    gate_read, gate_write = os.pipe()
    process = None
    launched = False
    try:
        process = subprocess.Popen(
            [sys.executable, '-I', '-S', '-c', EXEC_GATE,
             str(gate_read), *argv], cwd=runtime / 'copy', start_new_session=True,
            pass_fds=(gate_read,),
            env={'PATH': PATH, 'HOME': str(runtime / 'home'), 'TMPDIR': str(runtime / 'tmp')},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        supervisor.attach(process.pid)
        os.write(gate_write, b'1')
        launched = True
    finally:
        os.close(gate_read)
        os.close(gate_write)
        if process is not None and not launched:
            with process:
                supervisor.cleanup(process, 0)
    with process, selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        status = 'passed'
        try:
            while selector.get_map() or process.poll() is None:
                supervisor.scan()
                remaining = limit - time.monotonic()
                if remaining <= 0 or stop.is_set():
                    status = 'timeout' if remaining <= 0 else 'error'
                    break
                for key, _ in selector.select(min(remaining, 0.05)):
                    data = os.read(key.fd, OUTPUT_LIMIT)
                    if data:
                        tail.extend(data)
                        del tail[:-OUTPUT_LIMIT]
                    else:
                        selector.unregister(key.fileobj)
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            supervisor.cleanup(process, 0)
        if status == 'passed' and process.returncode:
            status = 'error' if b'sandbox-exec:' in tail else 'failed'
        return status, process.returncode, tail.decode('utf-8', 'replace')


def validate(work, base, sanitize, stop, protected=()):
    result = {'status': 'error', 'profiles': [], 'commands': []}
    flags, binding = [], None
    deadline = time.monotonic() + TOTAL_TIMEOUT
    code = None
    try:
        with tempfile.TemporaryDirectory(prefix='factory-validation-', dir='/tmp') as temporary:
            runtime = Path(temporary).resolve()
            for name in ('copy', 'home', 'tmp'):
                (runtime / name).mkdir(mode=0o700)
            files = snapshot(work, deadline, runtime / 'copy', stop)
            changes, flags = changes_and_flags(tree(work, base, deadline), files, sanitize)
            profiles = [name for name in ('application', 'factory')
                        if any(path.startswith(name + '/') for path in changes)]
            result['profiles'] = profiles
            if not changes:
                code = 'no_changes'
            elif not profiles:
                result['status'] = 'not_applicable'
            else:
                plan, code = commands(profiles, changes, files)
                if plan:
                    launcher, policy, executables = sandbox(runtime, plan, (work, *protected))
                    for command_id, args in plan:
                        start = time.monotonic()
                        status, exit_code, output = run_command(
                            [launcher, '-p', policy, executables[args[0]], *args[1:]],
                            runtime, deadline, stop)
                        clean = sanitize(output).encode('utf-8', 'replace')[-OUTPUT_LIMIT:]
                        result['commands'].append({
                            'id': command_id, 'status': status, 'exit_code': exit_code,
                            'duration': round(time.monotonic() - start, 3),
                            'output_tail': clean.decode('utf-8', 'ignore'),
                        })
                        if status != 'passed':
                            code = 'validation_' + status
                            break
                    if code is None:
                        result['status'] = 'passed'
            if code is None:
                binding = fingerprint(files)
    except (TimeoutError, subprocess.TimeoutExpired):
        code = 'validation_timeout'
    except (OSError, ValueError, subprocess.SubprocessError):
        code = 'validation_error'
    if code:
        result['status'] = {'validation_timeout': 'timeout', 'validation_error': 'error'}.get(code, 'failed')
    return result, flags, binding, {'code': code, 'message': MESSAGES[code]} if code else None
