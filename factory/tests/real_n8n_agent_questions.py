"""Opt-in: agent questions and automatic resume on an isolated, ephemeral real n8n 2.45.7 engine (Docker).

    python3 -m unittest factory.tests.real_n8n_agent_questions -v

Same isolation as real_n8n_start_task: a throwaway container per poll, test-only Header Auth credential and
loopback fixtures. Both exported graphs run on the real engine against the real runner. No AI tokens.
The n8n CLI cannot abort a run at a chosen node; interruption is covered by the simulated executor suite.
"""
import unittest

from factory.tests import test_agent_questions as questions
from factory.tests.real_n8n_start_task import RealEngine

SCENARIOS = questions.AgentQuestionTests


class RealQuestionTests(RealEngine, questions.QuestionBase):
    assert_stuck = SCENARIOS.assert_stuck
    test_question_is_published_once = SCENARIOS.test_question_is_published_once_sanitized_and_the_issue_waits
    test_verified_answer_resumes_and_delivers = SCENARIOS.test_verified_answer_resumes_the_same_run_and_delivers_one_pull_request
    test_unauthorized_answers_change_nothing = SCENARIOS.test_unauthorized_edited_stale_and_mismatched_answers_change_nothing
    test_lost_continuation_response_continues_once = SCENARIOS.test_duplicate_answers_lost_responses_and_polling_continue_exactly_once
    test_several_question_cycles = SCENARIOS.test_several_question_cycles_within_one_task
    test_waiting_task_reserves_the_slot = SCENARIOS.test_waiting_task_reserves_the_only_development_slot
    test_failed_continuation_moves_to_stuck = SCENARIOS.test_failed_continuation_moves_to_stuck
    test_withdrawal_ends_the_waiting_run = SCENARIOS.test_withdrawal_while_waiting_ends_the_run_and_frees_the_slot
    # The scenarios carry the host-noise rerun from the simulated suite.


del questions, SCENARIOS  # keep unittest from collecting the simulated suite twice

if __name__ == '__main__':
    unittest.main()
