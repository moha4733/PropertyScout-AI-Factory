"""The cleanup_failed retry must never hide a real cleanup defect."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from factory.runner.tests import host_noise


class Flaky(unittest.TestCase):
    attempts = 0
    leak = False

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.child = None

    def tearDown(self):
        if self.child:
            self.child.kill()
            self.child.wait()
        self.temp.cleanup()

    def test_once(self):
        Flaky.attempts += 1
        if Flaky.leak:
            self.child = subprocess.Popen([sys.executable, '-c', 'import time,sys;time.sleep(30)', str(self.root)])
        if Flaky.attempts < 3 or Flaky.leak:
            host_noise.check({'error': {'code': 'cleanup_failed'}})


host_noise.tolerate(Flaky)


class HostNoiseTests(unittest.TestCase):
    def run_case(self, leak):
        Flaky.attempts, Flaky.leak = 0, leak
        result = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromName('test_once', Flaky).run(result)
        return result

    def test_transient_noise_is_retried(self):
        result = self.run_case(False)
        self.assertTrue(result.wasSuccessful(), result.failures)
        self.assertEqual(Flaky.attempts, 3)

    def test_leftover_process_fails_immediately_without_retry(self):
        result = self.run_case(True)
        self.assertEqual((len(result.failures), Flaky.attempts), (1, 1))
        self.assertIn('left processes', result.failures[0][1])


if __name__ == '__main__':
    unittest.main()
