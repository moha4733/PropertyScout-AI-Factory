"""Regression tests for process attribution: macOS launchd helpers must not fail cleanup, unknown processes must."""
import unittest

from factory.runner import processes
from factory.runner.processes import CleanupUnverified, Entry, LAUNCHD_HELPERS, Supervisor

HELPER = sorted(LAUNCHD_HELPERS)[0]


class FakeCensus:
    def __init__(self, entries, paths=None, marked=()):
        self.entries, self.paths, self.marker_pids = entries, paths or {}, set(marked)

    def snapshot(self):
        return {e.pid: e for e in self.entries}

    def entry(self, pid):
        return next((e for e in self.entries if e.pid == pid), None)

    def path(self, pid):
        return self.paths.get(pid)

    def marked(self, entry, token):
        return entry.pid in self.marker_pids


class FakeProcess:
    def poll(self):
        return 0

    def wait(self, timeout=None):
        return 0


def supervisor(census):
    s = Supervisor.__new__(Supervisor)
    s.census, s.token, s.unrelated, s.owned, s.uncertain = census, 'token', set(), set(), False
    return s


def entry(pid, parent=1):
    return Entry(pid, parent, (pid, 0), False)


class LaunchdHelperTests(unittest.TestCase):
    def pending(self, census):
        return [e.pid for e in supervisor(census).scan()[1]]

    def test_exact_trusted_path_directly_under_launchd_is_unrelated(self):
        s = supervisor(FakeCensus([entry(100)], {100: HELPER}))
        self.assertEqual(s.scan()[1], [])
        self.assertIn((100, (100, 0)), s.unrelated)
        self.assertEqual(s.owned, set())

    def test_the_same_name_at_another_path_stays_unattributed(self):
        for path in ('/tmp/mdworker_shared', HELPER + '2', '/private' + HELPER, HELPER.rsplit('/', 1)[0] + '/other', None):
            with self.subTest(path=path):
                self.assertEqual(self.pending(FakeCensus([entry(100)], {100: path})), [100])

    def test_trusted_path_with_any_other_parent_stays_unattributed(self):
        for parent in (0, 2, 500):
            with self.subTest(parent=parent):
                self.assertEqual(self.pending(FakeCensus([entry(100, parent)], {100: HELPER})), [100])

    def test_unknown_process_under_launchd_stays_unattributed(self):
        self.assertEqual(self.pending(FakeCensus([entry(100)], {100: '/usr/bin/python3'})), [100])

    def test_marker_still_wins_over_the_allowlist(self):
        s = supervisor(FakeCensus([entry(100)], {100: HELPER}, marked=[100]))
        self.assertEqual(s.scan()[1], [])
        self.assertIn((100, (100, 0)), s.owned)
        self.assertEqual(s.unrelated, set())

    def test_cleanup_succeeds_with_only_a_trusted_helper_present(self):
        supervisor(FakeCensus([entry(100)], {100: HELPER})).cleanup(FakeProcess(), 0)

    def test_cleanup_still_fails_closed_for_an_unknown_process(self):
        s = supervisor(FakeCensus([entry(100), entry(101)], {100: HELPER, 101: '/tmp/anything'}))
        with self.assertRaises(CleanupUnverified):
            s.cleanup(FakeProcess(), 0)


CFPREFSD = '/usr/sbin/cfprefsd'


class CfprefsdTests(unittest.TestCase):
    def test_only_exact_system_paths_are_in_the_allowlist(self):
        self.assertIn(CFPREFSD, LAUNCHD_HELPERS)
        self.assertTrue(all(path.startswith(('/System/', '/usr/sbin/')) for path in LAUNCHD_HELPERS))

    def test_unmarked_direct_launchd_child_is_unrelated(self):
        s = supervisor(FakeCensus([entry(100)], {100: CFPREFSD}))
        self.assertEqual(s.scan()[1], [])
        self.assertIn((100, (100, 0)), s.unrelated)
        self.assertEqual(s.owned, set())

    def test_other_path_or_parent_stays_unattributed(self):
        for path, parent in (('/tmp/cfprefsd', 1), (CFPREFSD + 'x', 1), ('/usr/libexec/cfprefsd', 1), (CFPREFSD, 0), (CFPREFSD, 7)):
            with self.subTest(path=path, parent=parent):
                self.assertEqual([e.pid for e in supervisor(FakeCensus([entry(100, parent)], {100: path})).scan()[1]], [100])

    def test_marker_takes_precedence_over_the_exception(self):
        s = supervisor(FakeCensus([entry(100)], {100: CFPREFSD}, marked=[100]))
        s.scan()
        self.assertIn((100, (100, 0)), s.owned)
        self.assertEqual(s.unrelated, set())

    def test_descendant_of_an_owned_process_is_owned_even_at_the_exception_path(self):
        s = supervisor(FakeCensus([entry(100, 1), entry(101, 100)], {101: CFPREFSD}, marked=[100]))
        s.scan()
        self.assertIn((101, (101, 0)), s.owned)
        self.assertNotIn((101, (101, 0)), s.unrelated)

    def test_owned_process_at_the_exception_path_is_still_signalled_and_blocks_cleanup(self):
        sent = []
        s = supervisor(FakeCensus([entry(100)], {100: CFPREFSD}, marked=[100]))
        s.send = lambda entries, sig: sent.extend((e.pid, sig) for e in entries)
        with self.assertRaises(CleanupUnverified):
            s.cleanup(FakeProcess(), 0)
        self.assertTrue(any(pid == 100 for pid, _ in sent))

    def test_cleanup_succeeds_with_only_the_exempt_daemon(self):
        supervisor(FakeCensus([entry(100)], {100: CFPREFSD})).cleanup(FakeProcess(), 0)


class DiagnosticsTests(unittest.TestCase):
    def failed(self, census):
        s = supervisor(census)
        with self.assertRaises(CleanupUnverified):
            s.cleanup(FakeProcess(), 0)
        return s.diagnostics()

    def test_unattributed_process_is_described_by_pid_parent_and_path_only(self):
        lines = self.failed(FakeCensus([entry(100)], {100: '/usr/bin/python3'}))
        self.assertEqual(lines, ['pid 100 parent 1 executable /usr/bin/python3'])

    def test_output_is_bounded_and_sanitized(self):
        entries = [entry(100 + n) for n in range(8)]
        paths = {100: '/tmp/' + 'a' * 500, 101: '/tmp/x\ny\x1b[31m'}
        lines = self.failed(FakeCensus(entries, paths))
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[-1], 'and 3 more')
        self.assertTrue(all(len(line) <= processes.DIAGNOSTIC_LINE_LIMIT == 200 for line in lines))
        import json, pathlib
        spec = json.loads((pathlib.Path(__file__).parents[1] / 'openapi.json').read_text())
        self.assertEqual(spec['components']['schemas']['Error']['properties']['error']['properties']['details']['items']['maxLength'],
                         processes.DIAGNOSTIC_LINE_LIMIT)
        self.assertTrue(all(line.isprintable() for line in lines))

    def test_unreadable_path_is_reported_as_unknown(self):
        self.assertEqual(self.failed(FakeCensus([entry(100)], {})), ['pid 100 parent 1 executable unknown'])

    def test_census_never_exposes_arguments_or_environment(self):
        class Strict(FakeCensus):
            def marked(self, entry, token):
                return False
            def __getattr__(self, name):
                raise AssertionError('diagnostics must only use snapshot, entry and path: ' + name)
        self.assertEqual(len(self.failed(Strict([entry(100)], {100: '/usr/bin/true'}))), 1)


if __name__ == '__main__':
    unittest.main()
