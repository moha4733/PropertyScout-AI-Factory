"""Mount-source pinning in the root launcher, tested with a fake Docker (no Docker, no sudo, no network, no tokens)."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LAUNCHER = Path(__file__).parents[1] / 'container' / 'launcher.py'


class PinningTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('launcher_under_test', LAUNCHER)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.work = self.root / 'work'
        (self.work / 'r1').mkdir(parents=True)
        (self.work / '.agent-sessions' / 'r1').mkdir(parents=True)
        (self.work / '.agent-sessions' / 'r1' / '.launch').touch()
        config = {'work_root': str(self.work), 'docker_host': 'unix:///x', 'uid': 502, 'gid': 20, 'image': 'factory-agent:1'}
        (self.root / 'config.json').write_text(json.dumps(config))
        self.m.CONFIG = self.root / 'config.json'
        self.m.preflight = lambda config: None
        self.m.exists = lambda config, name: False
        self.calls, self.hooks = [], {}

        def fake_docker(config, *args, **kwargs):
            self.calls.append(args[0])
            if args[0] in self.hooks:
                self.hooks[args[0]]()
            return subprocess.CompletedProcess(args, 0, b'', b'')
        self.m.docker = fake_docker

    def test_pinned_docker_cli_is_the_root_owned_copy(self):
        self.assertEqual(self.m.DOCKER, '/usr/local/libexec/factory/docker')

    def test_unchanged_sources_start(self):
        self.assertEqual(self.m.main(['start', 'r1']), 0)
        self.assertEqual(self.calls[-1], 'start')

    def test_work_directory_replaced_between_create_and_start_is_refused(self):
        def swap():
            (self.work / 'r1').rename(self.work / 'r1.old')
            (self.work / 'r1').mkdir()
        self.hooks['create'] = swap
        self.assertEqual(self.m.main(['start', 'r1']), 125)
        self.assertNotIn('start', self.calls)
        self.assertIn('rm', self.calls)

    def test_session_directory_replaced_by_symlink_is_refused(self):
        def swap():
            (self.work / '.agent-sessions' / 'r1').rename(self.work / 'old')
            (self.work / '.agent-sessions' / 'r1').symlink_to('/tmp')
        self.hooks['create'] = swap
        self.assertEqual(self.m.main(['start', 'r1']), 125)
        self.assertNotIn('start', self.calls)

    def test_argument_grammar_is_unchanged(self):
        for args in ([], ['start'], ['start', '../x'], ['run', 'r1'], ['start', 'a', 'b'], ['start', 'x.lock']):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.m.parse(args)


if __name__ == '__main__':
    unittest.main()
