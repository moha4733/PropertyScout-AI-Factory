"""python3 -m factory.runner --help"""
import argparse
import os
from pathlib import Path
import signal
import threading
from .service import Config, HTTPServer, Runner


def main():
    parser = argparse.ArgumentParser(description='Basic B authenticated loopback HTTP runner')
    parser.add_argument('--repository', required=True, help='owner/repository')
    parser.add_argument('--owner-id', required=True, type=int)
    parser.add_argument('--repo-path', required=True, type=Path, help='Dedicated clean source clone on main')
    parser.add_argument('--state-dir', required=True, type=Path)
    parser.add_argument('--work-root', required=True, type=Path)
    parser.add_argument('--port', type=int, default=8081)
    parser.add_argument('--codex', default='codex', help='Trusted operator-configured executable')
    parser.add_argument('--container', action='store_true', help='Require the installed agent launcher')
    args = parser.parse_args()
    try:
        runner = Runner(Config(args.repository, args.owner_id, args.repo_path, args.state_dir, args.work_root,
                               os.environ.get('FACTORY_RUNNER_TOKEN', ''),
                               os.environ.get('FACTORY_GITHUB_TOKEN', ''),
                               '' if args.container else os.environ.get('FACTORY_CODEX_API_KEY', ''),
                               container_mode=args.container, codex_command=(args.codex,),
                               delivery_token=os.environ.get('FACTORY_DELIVERY_TOKEN', ''),
                               delivery_remote=os.environ.get('FACTORY_DELIVERY_REMOTE', '')))
        server = HTTPServer(runner, args.port)
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    print(f'Factory runner listening on 127.0.0.1:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        runner.close()


if __name__ == '__main__':
    main()
