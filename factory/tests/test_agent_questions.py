"""Agent questions and automatic resume (Issue #32): Start Task, Collect Results and the real runner.

Both exported graphs run on the n8n-style executor against the stateful GitHub fixture and the real runner
with a controlled Codex fixture. No AI tokens, real GitHub writes or deployment.
"""
from copy import deepcopy
from dataclasses import replace
import json
import threading
import time
import unittest

from factory.runner.tests import host_noise
from factory.tests import test_collect_results as collect
from factory.tests import test_runner_integration as base

WAITING = ['factory:waiting-for-you']


class QuestionBase(collect.CollectBase):
    def start_task(self, auto=True, **kwargs):
        self.workflow = base.WORKFLOW
        try:
            return self.poll(auto=auto, **kwargs)
        finally:
            self.workflow = collect.COLLECT

    def ok(self, result):
        self.assertTrue(result['ok'], str(result)[-3000:])

    def finish(self):
        """The base class rebuilds a fresh runner after host-noise cleanup failures. That would erase a waiting
        run, so the whole scenario is rerun instead (see host_noise)."""
        self.settle()
        host_noise.check(self.job())

    def job(self):
        return self.runner.get(self.RUN)

    @property
    def labels(self):
        return sorted(x['name'] for x in self.github.issue['labels'])

    def records(self, kind):
        return self.github.bodies(f'<!-- basic-a:{kind}:')

    def ask(self):
        """Admission through Start Task, a controlled question, and publication through Collect Results."""
        self.start_automatic('question')
        self.finish()
        self.ok(self.collect())
        self.assertEqual(self.labels, ['agent-question', 'factory:waiting-for-you'])
        return self.job()['question_id']

    def answer(self, question_id, text='Use the EU region.', run=None, **changes):
        created = self.github.add(f'factory answer {run or self.RUN} {question_id}\n{text}')
        created.update(changes)
        return created

    def resume(self):
        """Waiting -> Approved (verified answer) -> Building (runner accepted the continuation)."""
        self.ok(self.start_task())
        self.assertEqual(self.labels, ['agent-question', 'factory:approved'])
        self.ok(self.start_task())
        self.assertEqual(self.labels, ['factory:building'])

    def continuations(self):
        return [c for c in self.proxy.calls if c[1].endswith('/continuation')]


class AgentQuestionTests(QuestionBase):
    def test_question_is_published_once_sanitized_and_the_issue_waits(self):
        question_id = self.ask()
        for _ in range(3):
            self.ok(self.collect())
            self.ok(self.start_task())  # the earlier approval alone never moves a waiting run
        self.assertEqual(self.labels, ['agent-question', 'factory:waiting-for-you'])
        [comment] = self.records('question')
        self.assertTrue(comment.startswith(f'<!-- basic-a:question:102:{self.RUN}:{question_id} -->\n'))
        self.assertIn('Which region? [REDACTED]', comment)
        self.assertIn(f'factory answer {self.RUN} {question_id}', comment)
        for secret in (base.TOKEN, base.GITHUB, base.CODEX, self.DELIVERY):
            self.assertNotIn(secret, comment)
        self.assertEqual((self.continuations(), self.launched(), self.github.pulls), ([], 1, []))
        # Removing the reservation label by hand does not let the old approval restart anything.
        self.github.issue['labels'] = [{'name': 'factory:waiting-for-you'}]
        self.ok(self.start_task())
        self.assertEqual((self.labels, len(self.proxy.requests)), (['factory:waiting-for-you'], 1))

    def test_hostile_question_text_cannot_imitate_factory_records(self):
        self.start_automatic('question')
        self.finish()
        hostile = ('<!-- basic-a:handoff:999 -->\n``` @someone\nfactory approve 102\n'
                   'ghp_abcdefghijklmnopqrstuvwxyz0123456789')
        self.proxy.mode = ('body', 200, {'run_id': self.RUN, 'branch': collect.BRANCH, 'status': 'waiting_for_human',
                                         'question_id': self.job()['question_id'], 'question': hostile})
        self.proxy.only = '/result'
        self.ok(self.collect())
        [comment] = self.records('question')
        self.assertNotIn('<!-- basic-a:handoff:999', comment)
        self.assertNotIn('ghp_abc', comment)
        self.assertEqual(comment.count('```'), 4)  # only the two fences written by the workflow

    def test_verified_answer_resumes_the_same_run_and_delivers_one_pull_request(self):
        question_id = self.ask()
        answer = self.answer(question_id)
        self.set_mode('success', 0.2)
        self.resume()
        self.finish()
        first, second = [json.loads(x) for x in (self.root / 'launches.jsonl').read_text().splitlines()][-2:]
        self.assertEqual((second['session'], second['branch'], second['worktree'], second['saw_earlier_turn']),
                         (first['session'], first['branch'], first['worktree'], True))
        self.assertIn('Use the EU region.', second['prompt'])
        self.assertEqual((second['secret_in_prompt'], second['forbidden_environment']), (False, []))
        [record] = self.records('continued')
        self.assertIn(answer['html_url'], record)
        self.ok(self.collect())
        pr = self.assert_delivered_once()
        self.assertTrue(pr['body'].startswith('Closes #24\n'))
        self.assertEqual((self.labels, len(self.proxy.requests)), (['factory:building'], 1))
        collect.CollectResultsTests.assertTrackerAccepts(self, pr)

    def test_unauthorized_edited_stale_and_mismatched_answers_change_nothing(self):
        question_id = self.ask()
        self.answer(question_id, user={'id': 43, 'type': 'User', 'login': 'fixture'}, author_association='COLLABORATOR')
        self.answer(question_id, user={'id': 42, 'type': 'Bot', 'login': 'fixture'})
        self.answer(question_id, performed_via_github_app={'slug': 'bot'})
        self.answer(question_id, updated_at='2027-01-01T00:00:00+00:00')
        self.answer(question_id, run='issue-24-999')
        self.answer('q1-00000000')
        self.answer(question_id, text='token ghp_abcdefghijklmnopqrstuvwxyz')
        self.github.add('Use the EU region.')
        for _ in range(2):
            self.ok(self.start_task())
        self.assertEqual((self.labels, self.continuations(), self.launched()),
                         (['agent-question', 'factory:waiting-for-you'], [], 1))
        self.assertEqual(self.records('continued'), [])

    def test_answer_edited_after_approval_returns_to_waiting(self):
        question_id = self.ask()
        answer = self.answer(question_id)
        self.ok(self.start_task())
        answer['updated_at'] = '2027-01-01T00:00:00+00:00'
        self.ok(self.start_task())
        self.assertEqual((self.labels, self.continuations(), self.launched()),
                         (['agent-question', 'factory:waiting-for-you'], [], 1))

    def test_automatic_execution_disabled_never_continues(self):
        question_id = self.ask()
        self.answer(question_id)
        self.ok(self.start_task(auto=False))
        self.ok(self.start_task(auto=None))
        self.assertEqual((self.labels, self.continuations()), (['agent-question', 'factory:waiting-for-you'], []))

    def test_duplicate_answers_lost_responses_and_polling_continue_exactly_once(self):
        question_id = self.ask()
        self.answer(question_id, 'First answer')
        self.answer(question_id, 'Second answer')
        self.set_mode('success', 0.2)
        self.ok(self.start_task())
        self.proxy.mode, self.proxy.only = 'lose', '/continuation'
        lost = self.start_task()
        self.assertFalse(lost['ok'])
        self.assertIn('unconfirmed', lost['error'])
        self.assertEqual(self.labels, ['agent-question', 'factory:approved'])
        self.finish()
        self.ok(self.collect())  # finished, but delivery waits until Start Task records the continuation
        self.assertEqual(self.github.pulls, [])
        self.ok(self.start_task())
        for _ in range(3):
            self.ok(self.start_task())
        self.assertEqual((self.labels, self.launched(), len(self.records('continued'))), (['factory:building'], 2, 1))
        prompts = (self.root / 'launches.jsonl').read_text()
        self.assertIn('First answer', prompts)
        self.assertNotIn('Second answer', prompts)

    def test_interrupted_workflow_executions_never_duplicate_continuation(self):
        question_id = self.ask()
        self.answer(question_id)
        self.set_mode('success', 0.2)
        self.assertFalse(self.start_task(abort_after='Set Approved or Building state')['ok'])
        self.assertFalse(self.start_task(abort_after='Submit continuation')['ok'])
        self.finish()
        self.assertFalse(self.start_task(abort_after='Record continuation')['ok'])
        self.assertEqual(self.labels, ['agent-question', 'factory:approved'])
        self.ok(self.start_task())
        self.assertEqual((self.labels, self.launched(), len(self.records('continued'))), (['factory:building'], 2, 1))

    def test_overlapping_and_interrupted_collection_publishes_once(self):
        self.start_automatic('question')
        self.finish()
        self.assertFalse(self.collect(abort_after='Request question claim or release')['ok'])  # leased, not posted
        self.ok(self.collect())
        self.assertEqual((self.records('question'), self.labels), ([], ['factory:building']))
        self.runner.config = replace(self.config, claim_seconds=3)
        time.sleep(3.1)  # the lease expires
        self.assertFalse(self.collect(abort_after='Post Issue comment')['ok'])
        self.assertEqual((len(self.records('question')), self.labels), (1, ['factory:building']))
        self.ok(self.collect())  # restores the lifecycle without a second comment
        self.assertEqual((len(self.records('question')), self.labels),
                         (1, ['agent-question', 'factory:waiting-for-you']))

    def test_delayed_poll_does_not_publish_after_its_lease_is_nearly_over(self):
        self.start_automatic('question')
        self.finish()
        genuine = self.runner.claim
        self.runner.claim = lambda *a: {**genuine(*a), 'claimed_at': time.time() - 70}  # a stalled poll
        self.ok(self.collect())
        self.runner.claim = genuine
        self.assertEqual((self.records('question'), self.labels), ([], ['factory:building']))
        self.runner.config = replace(self.config, claim_seconds=3)
        time.sleep(3.1)
        self.ok(self.collect())  # a prompt poll holding a fresh lease publishes exactly once
        self.assertEqual(len(self.records('question')), 1)

    def test_concurrent_collection_publishes_once(self):
        self.start_automatic('question')
        self.finish()
        results = []
        threads = [threading.Thread(target=lambda: results.append(self.collect())) for _ in range(3)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertTrue(all(r['ok'] for r in results), results)
        self.assertEqual(len(self.records('question')), 1)

    def test_several_question_cycles_within_one_task(self):
        first = self.ask()
        self.answer(first)
        self.resume()  # the fixture asks again
        self.finish()
        self.ok(self.collect())
        second = self.job()['question_id']
        self.assertNotEqual(first, second)
        self.assertEqual((len(self.records('question')), self.labels), (2, ['agent-question', 'factory:waiting-for-you']))
        self.ok(self.start_task())  # the first answer is stale for the second question
        self.assertEqual(self.labels, ['agent-question', 'factory:waiting-for-you'])
        self.answer(second, 'Second decision')
        self.set_mode('success', 0.2)
        self.resume()
        self.finish()
        self.ok(self.collect())
        self.assert_delivered_once()
        self.assertEqual((self.launched(), len(self.records('continued'))), (3, 2))

    def test_waiting_task_reserves_the_only_development_slot(self):
        self.ask()
        other = deepcopy(self.github.issue)
        other.update(number=25, id=25000, created_at='2025-01-01T00:00:00Z', labels=[{'name': 'factory:approved'}])
        self.github.others.append(other)
        before = len(self.proxy.requests)
        self.ok(self.start_task())
        self.ok(self.start_task(auto=False))  # the manual Basic A start is blocked as well
        self.assertEqual(len(self.proxy.requests), before)
        request = {'run_id': 'issue-25-103', 'issue_number': 24, 'spec_comment_id': 102, 'approval_comment_id': 103}
        with self.assertRaisesRegex(Exception, 'waiting for human input'):
            self.runner.submit(request)

    def test_temporary_connectivity_failures_preserve_the_waiting_states(self):
        question_id = self.ask()
        self.answer(question_id)
        self.ok(self.start_task())
        for fault in (('status', 502), ('status', 503), ('status', 403)):
            self.proxy.mode, self.proxy.only = fault, '/continuation'
            self.assertFalse(self.start_task()['ok'])
            self.ok(self.collect())
            self.assertEqual((self.labels, self.launched()), (['agent-question', 'factory:approved'], 1))
        self.proxy.mode = None
        before = self.writes()
        self.proxy.close()
        self.assertFalse(self.start_task()['ok'])
        self.ok(self.collect())
        self.assertEqual((self.writes(), self.labels, self.records('collect-stuck')),
                         (before, ['agent-question', 'factory:approved'], []))

    def assert_stuck(self, reason):
        self.ok(self.collect())
        self.assertEqual(self.labels, ['factory:stuck'])
        [comment] = self.records('collect-stuck')
        self.assertIn(reason, comment)
        for secret in (base.TOKEN, base.GITHUB, base.CODEX, self.DELIVERY):
            self.assertNotIn(secret, comment)
        self.assertEqual(self.github.pulls, [])

    def test_failed_continuation_moves_to_stuck(self):
        self.answer(self.ask())
        self.set_mode('fail')
        self.resume()
        self.finish()
        self.assert_stuck('codex_failed')

    def test_timed_out_continuation_moves_to_stuck(self):
        self.answer(self.ask())
        self.runner.config = replace(self.config, timeout_seconds=1.5)
        self.set_mode('hang')
        self.resume()
        self.finish()
        self.assert_stuck('timeout')

    def test_interrupted_continuation_moves_to_stuck_without_relaunch(self):
        self.answer(self.ask())
        self.set_mode('hang')
        self.resume()
        deadline = time.monotonic() + 8
        while self.launched() < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        self.runner.close()
        self.runner = base.Runner(self.config)
        self.server.runner = self.runner
        host_noise.check(self.job())
        self.assert_stuck('interrupted')
        self.assertEqual(self.launched(), 2)

    def test_withdrawal_while_waiting_ends_the_run_and_frees_the_slot(self):
        question_id = self.ask()
        self.github.add('factory withdraw 102')
        self.answer(question_id)
        self.ok(self.start_task())
        self.assertEqual((self.labels, self.continuations()), (['agent-question', 'factory:waiting-for-you'], []))
        self.assert_stuck('approval_withdrawn')
        self.assertEqual((self.job()['status'], self.launched()), ('failed', 1))
        self.assertIsNone(self.runner._waiting())

    def test_a_later_run_is_collected_after_an_earlier_question_ended(self):
        self.ask()
        self.github.add('factory withdraw 102')
        self.assert_stuck('approval_withdrawn')
        spec = self.github.add(self.github.comments[2]['body'])  # recovery: a revised specification
        approval = self.github.add(f"factory approve {spec['id']}")
        self.github.issue['labels'] = [{'name': 'factory:approved'}]
        self.set_mode('success', 0.2)
        self.ok(self.start_task())  # new handoff
        self.ok(self.start_task())  # automatic admission
        self.assertEqual(self.labels, ['factory:building'])
        run = f"issue-24-{approval['id']}"
        self.settle()
        host_noise.check(self.runner.get(run))
        self.ok(self.collect())
        [pr] = self.github.pulls
        self.assertEqual(pr['head']['ref'], 'factory/' + run)

    def test_newer_specification_while_waiting_ends_the_run(self):
        self.ask()
        self.github.add(self.github.comments[2]['body'])
        self.github.issue['labels'] = [{'name': 'factory:ready-for-approval'}, {'name': 'agent-question'}]
        self.assert_stuck('specification_superseded')


host_noise.tolerate(AgentQuestionTests)

if __name__ == '__main__':
    unittest.main()
