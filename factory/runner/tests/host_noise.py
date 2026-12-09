"""The process census fails closed (`cleanup_failed`) when an unrelated same-user process appears while cleanup
is being verified. Rerun the whole scenario from a fresh fixture for that condition only, as test_delivery does."""
import functools
import subprocess
import sys


def leftovers(root):
    """Processes still tied to this test's private directory: a genuine cleanup defect, never host noise."""
    listing = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout
    return [line.strip() for line in listing.splitlines() if str(root) in line and 'ps -axo' not in line]


class HostNoise(Exception):
    pass


def check(job):
    if (job.get('error') or {}).get('code') == 'cleanup_failed':
        raise HostNoise()
    return job


def tolerate(cls):
    def wrap(test):
        @functools.wraps(test)
        def run(self):
            for _ in range(4):
                try:
                    return test(self)
                except HostNoise:
                    left = leftovers(getattr(self, 'root', ''))
                    if left and getattr(self, 'root', None):
                        self.fail('cleanup_failed left processes of this run behind: ' + '; '.join(left))
                    print('host_noise: cleanup_failed retried in', test.__name__, file=sys.stderr)
                    self.tearDown()
                    self.setUp()
            self.fail('Runner cleanup kept failing after four fresh attempts: a real cleanup defect, not host noise')
        return run

    for name in dir(cls):
        if name.startswith('test_') and callable(getattr(cls, name)):
            setattr(cls, name, wrap(getattr(cls, name)))
    return cls
