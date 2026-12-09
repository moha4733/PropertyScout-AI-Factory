"""Questions, verified answers and continuation of one run. Controlled executable only; no AI tokens."""
from dataclasses import replace
import json
import threading
import time
import unittest
from unittest.mock import patch

from factory.runner import validation

from factory.runner.service import HTTPServer, Runner
from factory.runner.tests import host_noise, test_runner as base
from factory.runner.tests.fixtures import comment

RUN = 'run-1'


class ContinuationTests(base.RunnerTests):
    def ask(self, run=RUN):
        """Run a task that stops with a question, and publish it as Collect Results would."""
        self.mode('question')
        if not self.launches():
            self.assertEqual(self.request()[0], 202)
        job = self.settle(run)
        self.assertEqual(job['status'], 'waiting_for_human', job)
        return job

    def settle(self, run=RUN):
        job = host_noise.check(self.wait(run))
        deadline = time.monotonic() + 8
        while self.runner._busy and time.monotonic() < deadline:
            time.sleep(0.02)
        return job

    def say(self, number, body, **changes):
        created = {**comment(number, body), **changes}
        self.github.data['comments'].append(created)
        return created

    def publish(self, job, number=200):
        return self.say(number, f"<!-- basic-a:question:102:{RUN}:{job['question_id']} -->\n## Question")

    def answer(self, job, number=201, text='Use the EU region.', **changes):
        return self.say(number, f"factory answer {RUN} {job['question_id']}\n{text}", **changes)

    def go(self, question_id, answer_id):
        return self.request(path=f'/tasks/{RUN}/continuation',
                            data={'question_id': question_id, 'answer_comment_id': answer_id})

    def assert_not_continued(self, job, answer_id, status, code):
        got, body = self.go(job['question_id'], answer_id)
        self.assertEqual((got, body['error']['code']), (status, code), body)
        self.assertEqual(self.result()['status'], 'waiting_for_human')
        self.assertEqual(len(self.launches()), 1)

    def test_question_is_persisted_sanitized_with_a_stable_identifier(self):
        job = self.ask()
        self.assertRegex(job['question_id'], r'^q1-[0-9a-f]{8}$')
        self.assertIn('[REDACTED]', job['question'])
        for hidden in ('session_id', 'spec_digest', 'questions', 'claim'):
            self.assertNotIn(hidden, job)
        self.assertNotIn('question_id', self.request('GET', f'/tasks/{RUN}')[1])
        self.restart()
        again = self.result()
        self.assertEqual((again['status'], again['question_id'], again['question']),
                         ('waiting_for_human', job['question_id'], job['question']))

    def test_persisted_session_is_private_and_holds_no_credential_or_other_run(self):
        self.ask()
        sessions = self.config.state_dir / 'sessions'
        self.assertEqual([p.name for p in sessions.iterdir()], [RUN])
        for path in [sessions, sessions / RUN, sessions / RUN / '.codex']:
            self.assertEqual(path.stat().st_mode & 0o777, 0o700, path)
        self.assertFalse(any(p.name == 'auth.json' for p in sessions.rglob('*')))
        key = self.config.codex_api_key.encode()
        self.assertFalse(any(p.is_file() and key in p.read_bytes() for p in sessions.rglob('*')))
        self.assertEqual(self.request(data=self.payload('other-run'))[0], 409)  # slot held: no second session
        self.assertEqual([p.name for p in sessions.iterdir()], [RUN])

    def restart(self):
        self.runner.close()
        self.runner = Runner(self.config)
        self.server.runner = self.runner

    def test_answer_continues_the_same_session_branch_and_worktree(self):
        job = self.ask()
        self.publish(job)
        self.answer(job)
        self.restart()  # the session context survives a runner restart while waiting
        self.mode('success')
        with patch.object(validation, 'validate', wraps=validation.validate) as validate:
            status, body = self.go(job['question_id'], 201)
            self.assertEqual((status, body['run_id']), (202, RUN), body)
            done = self.settle()
            self.assertEqual(done['validation']['status'], 'not_applicable')
            self.restart()
            self.assertEqual(self.result()['validation'], done['validation'])
            validate.assert_called_once()
        self.assertEqual((done['status'], done['branch'], done['base_commit'], done['question']),
                         ('succeeded', job['branch'], job['base_commit'], None), done)
        first, second = self.launches()
        self.assertEqual((second['resumed'], second['session'], second['turns'], second['saw_earlier_turn'],
                          second['kept_change']), (True, first['session'], 2, True, True))
        self.assertEqual((second['branch'], second['worktree']), (first['branch'], first['worktree']))
        self.assertIn('Use the EU region.', second['prompt'])
        self.assertEqual(second['args'][-3:], ['resume', first['session'], '-'])
        for control in ('--sandbox', 'workspace-write', 'approval_policy="never"',
                        'shell_environment_policy.inherit="none"', 'shell_snapshot'):
            self.assertIn(control, second['args'])
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox', second['args'])
        self.assertEqual((second['forbidden_environment'], second['secret_in_environment'],
                          second['secret_in_prompt']), ([], False, False))
        self.assertFalse((self.config.state_dir / 'sessions' / RUN).exists(), 'session removed when finished')
        self.assertEqual(self.git('rev-parse', 'main'), self.base)

    def test_unauthorized_edited_stale_and_mismatched_answers_are_rejected(self):
        job = self.ask()
        qid = job['question_id']
        early = self.say(199, f'factory answer {RUN} {qid}\nPosted before the question')
        self.assert_not_continued(job, early['id'], 403, 'answer_invalid')  # question not published yet
        self.publish(job)
        stranger = {'id': 43, 'type': 'User', 'login': 'fixture'}  # same name, different numeric ID
        rejected = [
            early,
            self.answer(job, 210, user=stranger),
            self.answer(job, 211, user={'id': 42, 'type': 'Bot'}),
            self.answer(job, 212, performed_via_github_app={'slug': 'bot'}),
            self.answer(job, 213, updated_at='2026-01-02T00:00:00+00:00'),
            self.say(214, f'factory answer another-run {qid}\ntext'),
            self.say(215, f'factory answer {RUN} q1-00000000\ntext'),
            self.say(216, f'factory answer {RUN} {qid}\n   '),
            self.say(217, f'factory answer {RUN} {qid}\nuse ghp_abcdefghijklmnopqrstuvwxyz'),
            self.say(218, f'factory answer {RUN} {qid}\nuse ' + base.CODEX),
            self.say(219, 'Use the EU region.'),
        ]
        for item in rejected:
            with self.subTest(comment=item['id']):
                self.assert_not_continued(job, item['id'], 403, 'answer_invalid')
        got, body = self.go('q9-00000000', 201)
        self.assertEqual((got, body['error']['code']), (409, 'stale_question'))
        self.assertEqual(self.request(path=f'/tasks/{RUN}/continuation',
                                      data={'question_id': qid, 'answer_comment_id': 201, 'answer': 'x'})[0], 400)
        self.assertEqual(self.request(path=f'/tasks/{RUN}/continuation', data={}, token='')[0], 401)

    def test_first_valid_answer_wins_and_duplicates_never_launch_twice(self):
        job = self.ask()
        self.publish(job)
        self.answer(job, 201)
        self.answer(job, 202, 'Actually use the US region.')
        self.assert_not_continued(job, 202, 403, 'answer_invalid')
        self.mode('success', delay=0.4)
        results = []
        threads = [threading.Thread(target=lambda: results.append(self.go(job['question_id'], 201)[0]))
                   for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertIn(202, results)
        self.assertTrue(set(results) <= {202, 409}, results)
        self.settle()
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)  # lost response: idempotent
        self.restart()
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)
        got, body = self.go(job['question_id'], 202)
        self.assertEqual((got, body['error']['code']), (409, 'already_answered'))
        self.assertEqual(len(self.launches()), 2)

    def test_several_question_cycles_keep_one_run_and_stale_answers_fail(self):
        first = self.ask()
        self.publish(first, 200)
        self.answer(first, 201)
        self.assertEqual(self.go(first['question_id'], 201)[0], 202)  # fixture still asks
        second = self.settle()
        self.assertEqual(second['status'], 'waiting_for_human', second)
        self.assertRegex(second['question_id'], r'^q2-')
        self.publish(second, 202)
        got, body = self.go(second['question_id'], 201)  # the previous answer does not carry over
        self.assertEqual((got, body['error']['code']), (403, 'answer_invalid'))
        self.answer(second, 203)
        self.mode('success')
        self.assertEqual(self.go(second['question_id'], 203)[0], 202)
        self.assertEqual(self.settle()['status'], 'succeeded')
        self.assertEqual([x['turns'] for x in self.launches()], [1, 2, 3])
        self.assertEqual(len({x['session'] for x in self.launches()}), 1)

    def test_waiting_reserves_the_single_development_slot_across_restarts(self):
        self.ask()
        for _ in range(2):
            status, body = self.request(data=self.payload('other'))
            self.assertEqual((status, body['error']['code']), (409, 'task_active'))
            self.restart()
        self.assertEqual(self.request()[0], 202)  # the same run stays idempotent and does not relaunch
        self.assertEqual(len(self.launches()), 1)

    def test_withdrawal_blocks_continuation_and_release_ends_the_run(self):
        job = self.ask()
        self.publish(job)
        self.answer(job)
        got, body = self.request(path=f'/tasks/{RUN}/release', data={})
        self.assertEqual(got, 400)  # takes no body
        with self.assertRaisesRegex(Exception, 'still current'):
            self.runner.release(RUN)
        self.say(220, 'factory withdraw 102')
        self.assert_not_continued(job, 201, 403, 'approval_invalid')
        ended = self.runner.release(RUN)
        self.assertEqual((ended['status'], ended['error']['code']), ('failed', 'approval_withdrawn'))
        self.assertFalse((self.config.state_dir / 'sessions' / RUN).exists())
        self.assertEqual(self.go(job['question_id'], 201)[0], 409)
        self.assertEqual(len(self.launches()), 1)

    def test_release_requires_positive_evidence(self):
        self.ask()
        self.github.status = 502
        with self.assertRaisesRegex(Exception, 'unavailable'):
            self.runner.release(RUN)
        self.assertEqual(self.result()['status'], 'waiting_for_human')
        self.github.status = 200
        self.say(230, self.github.data['comments'][2]['body'])  # a newer specification
        self.assertEqual(self.runner.release(RUN)['error']['code'], 'specification_superseded')

    def test_temporary_github_failure_keeps_waiting_then_recovers(self):
        job = self.ask()
        self.publish(job)
        self.answer(job)
        self.github.status = 503
        self.assert_not_continued(job, 201, 503, 'approval_unavailable')
        self.github.status = 200
        # The outage may also hit between admission and spawn: nothing is launched and the run keeps waiting.
        real, calls = self.runner.approvals.verify, []

        def flaky(request):
            calls.append(request)
            if len(calls) == 2:
                self.github.status = 503
            return real(request)

        self.runner.approvals.verify = flaky
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)
        reverted = self.settle()
        self.assertEqual((reverted['status'], reverted['question_id'], reverted['error']),
                         ('waiting_for_human', job['question_id'], None), reverted)
        self.assertEqual(len(self.launches()), 1)
        self.runner.approvals.verify, self.github.status = real, 200
        self.mode('success')
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)
        self.assertEqual(self.settle()['status'], 'succeeded')

    def test_answer_edit_or_withdrawal_between_admission_and_spawn_launches_nothing(self):
        job = self.ask()
        self.publish(job)
        answer = self.answer(job)
        real = self.runner.approvals.verify
        for number, change in enumerate([lambda: answer.update(updated_at='2026-01-02T00:00:00+00:00'),
                                         lambda: self.say(230, 'factory withdraw 102')]):
            calls = []

            def late(request, change=change, calls=calls):
                calls.append(request)
                if len(calls) == 2:
                    change()  # happens after admission, before the Codex process is spawned
                return real(request)

            self.runner.approvals.verify = late
            self.assertEqual(self.go(job['question_id'], 201)[0], 202)
            after = self.settle()
            self.assertEqual((after['status'], after['question_id']), ('waiting_for_human', job['question_id']), number)
            self.assertEqual(len(self.launches()), 1, number)
            self.assertEqual(self.go(job['question_id'], 201)[0], 403)  # still rejected on the next attempt
            if number == 0:
                answer['updated_at'] = answer['created_at']  # restore the unedited answer
        self.runner.approvals.verify = real

    def test_each_execution_segment_has_its_own_deadline_and_waiting_time_is_not_counted(self):
        self.mode('question', 0.5)
        self.runner.config = replace(self.config, timeout_seconds=1.0)
        self.assertEqual(self.request()[0], 202)
        job = self.settle()
        self.assertEqual(job['status'], 'waiting_for_human')
        self.publish(job)
        self.answer(job)
        time.sleep(1.1)  # waiting alone exceeds the deadline
        self.mode('success', 0.5)  # active time of both segments together (about 1.0s+) exceeds it
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)
        self.assertEqual(self.settle()['status'], 'succeeded')
        # ...while a single segment that exceeds it still ends as timed out.
        self.mode('hang')
        self.assertEqual(self.request(data=self.payload('run-2'))[0], 202)
        self.assertEqual(self.settle('run-2')['error']['code'], 'timeout')

    def test_failed_timed_out_and_interrupted_continuations_are_terminal(self):
        for mode, expected, code in [('fail', 'failed', 'codex_failed'), ('hang', 'timed_out', 'timeout'),
                                     ('persist_key', 'failed', 'credential_persisted')]:
                self.tearDown()
                self.setUp()
                job = self.ask()
                self.publish(job)
                self.answer(job)
                if mode == 'hang':
                    self.runner.close()
                    self.runner = Runner(replace(self.config, timeout_seconds=1.5))
                    self.server.runner = self.runner
                self.mode(mode)
                self.assertEqual(self.go(job['question_id'], 201)[0], 202)
                done = self.settle()
                self.assertEqual((done['status'], done['error']['code'], done['question']), (expected, code, None), (mode, done))
                self.assertNotIn(base.CODEX, json.dumps(done))
                self.assertFalse((self.config.state_dir / 'sessions' / RUN).exists())

    def test_interrupted_continuation_is_not_relaunched_after_restart(self):
        job = self.ask()
        self.publish(job)
        self.answer(job)
        self.mode('hang')
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)
        deadline = time.monotonic() + 8
        while len(self.launches()) < 2 and time.monotonic() < deadline:
            time.sleep(0.02)
        self.restart()  # shutdown interrupts the continuation
        host_noise.check(self.result())
        self.assertEqual((self.result()['status'], self.result()['error']['code']), ('interrupted', 'interrupted'))
        self.assertEqual(self.go(job['question_id'], 201)[0], 202)  # recorded answer: no second execution
        self.assertEqual(len(self.launches()), 2)

    def test_lost_context_and_moved_base_never_launch(self):
        job = self.ask()
        self.publish(job)
        self.answer(job)
        self.git('commit', '--allow-empty', '-m', 'main moved')
        self.assert_not_continued(job, 201, 409, 'base_changed')
        self.git('reset', '-q', '--hard', self.base)
        self.runner._forget_session(RUN)
        got, body = self.go(job['question_id'], 201)
        self.assertEqual((got, body['error']['code']), (409, 'session_unavailable'))
        self.assertEqual(self.result()['status'], 'failed')
        self.assertEqual(len(self.launches()), 1)

    def test_question_without_a_resumable_session_fails(self):
        self.mode('nosession')
        self.assertEqual(self.request()[0], 202)
        done = self.settle()
        self.assertEqual((done['status'], done['error']['code']), ('failed', 'session_unavailable'))

    def test_publication_claim_is_exclusive_until_it_expires(self):
        job = self.ask()
        path = f"/tasks/{RUN}/questions/{job['question_id']}/claim"
        self.assertEqual(self.claim(path)[0], 200)
        self.assertEqual(self.claim(path)[1]['error']['code'], 'publication_claimed')
        self.runner.config = replace(self.config, claim_seconds=0)
        self.assertEqual(self.claim(path)[0], 200)
        self.assertEqual(self.claim(f'/tasks/{RUN}/questions/q2-00000000/claim')[0], 409)

    def claim(self, path):
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen
        try:
            with urlopen(Request(self.url + path, method='POST', data=b'',
                                 headers={'Authorization': 'Bearer ' + base.TOKEN}), timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            with error:
                return error.code, json.load(error)


# Reuse the runner fixture setup without collecting its tests a second time.
for name in [n for n in dir(base.RunnerTests) if n.startswith('test_')]:
    if name not in ContinuationTests.__dict__:
        setattr(ContinuationTests, name, None)
host_noise.tolerate(ContinuationTests)

if __name__ == '__main__':
    unittest.main()
