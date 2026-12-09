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


if __name__ == '__main__':
    unittest.main()
