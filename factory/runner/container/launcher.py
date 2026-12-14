#!/usr/bin/python3 -I
"""Install with its configuration in a root-controlled directory."""
import fcntl
import json
from pathlib import Path
import re
import subprocess
import sys

CONFIG = Path('/etc/factory-agent.json')
DOCKER = '/usr/local/libexec/factory/docker'
ENV = {'PATH': '/usr/bin:/bin', 'HOME': '/var/empty', 'DOCKER_CONFIG': '/var/empty'}
NETWORK = 'factory-agent-private'
PROXY = 'factory-model-proxy'
PROXY_IP = '172.30.245.2'


def parse(args):
    if len(args) != 2 or args[0] not in ('start', 'stop', 'status'):
        raise ValueError('Invalid launcher arguments')
    run = args[1]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', run) or '..' in run or run.endswith(('.', '.lock')):
        raise ValueError('Invalid run ID')
    return args[0], 'factory-agent-' + run


def directory(path):
    if not path.is_absolute() or path.resolve(strict=True) != path or not path.is_dir():
        raise ValueError('Unsafe mount directory')
    if any(character in str(path) for character in ',"\r\n'):
        raise ValueError('Unsupported mount path')
    return path


def command(config, run, name):
    root = directory(Path(config['work_root']))
    work = directory(root / run)
    session = directory(root / '.agent-sessions' / run)
    uid, gid = config['uid'], config['gid']
    if type(uid) is not int or type(gid) is not int or min(uid, gid) <= 0:
        raise ValueError('Runner UID and GID must be non-root')
    if not re.fullmatch(r'factory-agent:[A-Za-z0-9][A-Za-z0-9._-]{0,63}', config['image']):
        raise ValueError('Invalid agent image tag')
    return ['create', '--pull=never', '-i', '--name', name,
            '--platform=linux/arm64', '--network', NETWORK, '--dns=127.0.0.254',
            '--add-host', f'{PROXY}:{PROXY_IP}',
            '--user', f'{uid}:{gid}', '--cap-drop=ALL',
            '--security-opt=no-new-privileges', '--read-only',
            '--tmpfs', '/tmp:rw,nosuid,nodev,size=64m,mode=1777',
            '--memory=4g', '--memory-swap=4g', '--cpus=2', '--pids-limit=128',
            '--log-driver=none',
            '--mount', f'type=bind,src={work},dst=/work,bind-recursive=disabled',
            '--mount', f'type=bind,src={session},dst=/session,bind-recursive=disabled',
            config['image']]


def identity(path):
    info = path.stat()
    return info.st_dev, info.st_ino


def pin(config, run):
    root = Path(config['work_root'])
    return [(path, identity(directory(path))) for path in (root / run, root / '.agent-sessions' / run)]


def pins_intact(pins):
    try:
        return all(identity(directory(path)) == ident for path, ident in pins)
    except (OSError, ValueError):
        return False


def docker(config, *args, stdin=subprocess.DEVNULL, capture=True, check=True, timeout=6):
    return subprocess.run([DOCKER, '--host', config['docker_host'], *args],
                          env=ENV, stdin=stdin, stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.DEVNULL, timeout=timeout, check=check)


def exists(config, name):
    output = docker(config, 'container', 'ls', '-a', '--format', '{{.Names}}',
                    '--filter', 'name=^/' + re.escape(name) + '$').stdout.decode()
    return name in output.splitlines()


def preflight(config):
    network, = json.loads(docker(config, 'network', 'inspect', NETWORK).stdout)
    if (network['Driver'] != 'bridge' or not network['Internal'] or network['EnableIPv6']
            or network['Options'].get('com.docker.network.bridge.gateway_mode_ipv4') != 'isolated'
            or [(peer['Name'], peer['IPv4Address'].split('/')[0])
                for peer in network['Containers'].values()] != [(PROXY, PROXY_IP)]):
        raise ValueError('Isolation network unavailable')
    state = json.loads(docker(config, 'container', 'inspect', '--format',
                              '{{json .State}}', PROXY).stdout)
    if not state['Running'] or state.get('Health', {}).get('Status') != 'healthy':
        raise ValueError('Model proxy unavailable')


def main(args):
    action, name = parse(args)
    with CONFIG.open() as settings:
        config = json.load(settings)
        fcntl.flock(settings, fcntl.LOCK_EX)
        session = Path(config['work_root']) / '.agent-sessions' / args[1]
        if action == 'status':
            return 1 if exists(config, name) else 0
        if action == 'stop':
            try:
                directory(session).joinpath('.launch').unlink(missing_ok=True)
            except (FileNotFoundError, ValueError):
                pass
            if exists(config, name):
                docker(config, 'rm', '-f', name)
            return 1 if exists(config, name) else 0
        preflight(config)
        create = command(config, args[1], name)
        pins = pin(config, args[1])
        docker(config, 'image', 'inspect', config['image'])
        directory(session).joinpath('.launch').unlink()
        print('factory-agent-create', file=sys.stderr, flush=True)
        # Keep the lock until Docker confirms that creation settled.
        docker(config, *create, timeout=None)
    if not pins_intact(pins):
        docker(config, 'rm', '-f', name, check=False)
        return 125
    result = docker(config, 'start', '-ai', name, stdin=None, capture=False,
                    check=False, timeout=None)
    if result.returncode:
        state = json.loads(docker(config, 'container', 'inspect', '--format',
                                  '{{json .State}}', name).stdout)
        if not state['StartedAt'] or state['StartedAt'].startswith('0001-'):
            return 125
    return result.returncode


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        sys.exit(125)
