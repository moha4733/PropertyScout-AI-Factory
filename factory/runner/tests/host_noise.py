"""The process census fails closed (`cleanup_failed`) when an unrelated same-user process appears while cleanup
is being verified. Rerun the whole scenario from a fresh fixture for that condition only, as test_delivery does."""
import functools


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
                    self.tearDown()
                    self.setUp()
            self.fail('Runner cleanup kept failing after four fresh attempts: a real cleanup defect, not host noise')
        return run

    for name in dir(cls):
        if name.startswith('test_') and callable(getattr(cls, name)):
            setattr(cls, name, wrap(getattr(cls, name)))
    return cls
