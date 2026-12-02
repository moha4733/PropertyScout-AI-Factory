"""Opt-in: Collect Results on an isolated, ephemeral real n8n 2.45.7 engine (Docker).

    python3 -m unittest factory.tests.real_n8n_collect_results -v

Same isolation as real_n8n_start_task (throwaway container per poll, empty user folder, test-only Header
Auth credential, loopback fixtures via host.docker.internal). Start Task admission and every Collect Results
poll run on the real engine; the real runner delivers to a local bare repository.
"""
import unittest

from factory.tests import test_collect_results as collect
from factory.tests.real_n8n_start_task import RealEngine


class RealCollectTests(RealEngine, collect.CollectResultsTests):
    # The n8n CLI cannot abort a run at a chosen node; interruption is covered by the simulated executor suite.
    test_lost_responses_and_interrupted_delivery_recover_without_duplicates = None

    def test_running_task_stays_building_and_runner_unavailability_preserves_state(self):
        # Container start-up outlasts the simulated task, so keep the controlled task running longer here.
        self.start_automatic(delay=40)
        before = self.writes()
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.writes(), self.github.lifecycle, self.github.pulls), (before, ['factory:building'], []))
        self.proxy.close()                              # runner unreachable: temporary failure
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.writes(), self.github.lifecycle, self.github.pulls), (before, ['factory:building'], []))

    def test_lost_responses_recover_without_duplicates_on_real_engine(self):
        self.start_automatic()
        self.finish()
        self.proxy.mode, self.proxy.only = 'lose', '/delivery'           # runner delivered; response lost
        self.assertTrue(self.collect()['ok'])
        self.assertEqual(self.github.pulls, [])
        self.github.lose_pr_response = True                                # PR created, response lost
        self.assertFalse(self.collect()['ok'])
        self.assertEqual(len(self.github.pulls), 1)
        self.assertTrue(self.collect()['ok'])
        self.assert_delivered_once()
        self.assertEqual(len(self.github.bodies('<!-- basic-a:collect-delivered:')), 1)


del collect  # keep unittest discovery from collecting the simulated suite twice

if __name__ == '__main__':
    unittest.main()
