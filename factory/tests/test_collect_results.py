"""Collect Results <-> Python HTTP Runner <-> GitHub, using controlled fixtures (no AI tokens).

The exported Collect Results graph runs on the n8n-style executor against a stateful GitHub fixture
(including pull requests, with duplicate-PR rejection like GitHub) and the real runner, which delivers
to a local bare repository standing in for the GitHub remote.
"""
import json
import re
from pathlib import Path
import shutil
import subprocess
import threading
import time
import unittest

from factory.tests import test_runner_integration as base

ROOT = Path(__file__).resolve().parents[1]
COLLECT = ROOT / 'workflows' / 'collect-results.json'
BRANCH = 'factory/' + base.IntegrationBase.RUN


class CollectBase(base.IntegrationBase):
    workflow = COLLECT
    resubmits = 0  # runs repeated after host-noise cleanup_failed (see finish)

    def launched(self):
        return self.launches() - self.resubmits

    def collect(self, **kwargs):
        return self.poll(auto=None, **kwargs)

    def start_automatic(self, mode='success', delay=0.2):
        """Real Start Task admission (automatic mode), leaving the Issue in Building."""
        self.set_mode(mode, delay)
        self.workflow = base.WORKFLOW
        try:
            result = self.poll(auto=True)
        finally:
            self.workflow = COLLECT
        self.assertTrue(result['ok'], result)
        self.assertEqual(self.github.lifecycle, ['factory:building'])

    def remote_git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.remote), *args], text=True).strip()

    def finish(self):
        """Wait for the run. The process census fails closed when an unrelated same-user process appears during
        cleanup verification (host noise); the runner then reports cleanup_failed. Rebuild a fresh runner and
        resubmit the same run ID rather than flake on that environmental condition."""
        for _ in range(4):
            self.settle()
            if (self.runner.get(self.RUN).get('error') or {}).get('code') != 'cleanup_failed':
                return
            self.server.shutdown()
            self.server.server_close()
            self.runner.close()
            (self.source / '.git' / 'factory-runner-service.lock').write_text('')
            for path in (self.config.state_dir, self.config.work_root):
                shutil.rmtree(path, ignore_errors=True)
            self.git('worktree', 'prune')
            subprocess.run(['git', '-C', str(self.source), 'branch', '-D', BRANCH], capture_output=True)
            self.resubmits += 1
            self.runner = base.Runner(self.config)
            self.server = base.HTTPServer(self.runner)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
            self.proxy.upstream = f'http://127.0.0.1:{self.server.server_port}'
            request = base.Request(self.proxy.upstream + '/tasks', method='POST', headers={
                'Authorization': 'Bearer ' + base.TOKEN, 'Content-Type': 'application/json'},
                data=json.dumps({'run_id': self.RUN, 'issue_number': 24, 'spec_comment_id': 102,
                                 'approval_comment_id': 103}).encode())
            with base.urlopen(request, timeout=10) as response:
                assert response.status == 202
        self.settle()
        self.assertNotEqual((self.runner.get(self.RUN).get('error') or {}).get('code'), 'cleanup_failed',
                            'Runner cleanup kept failing after four fresh attempts: a real cleanup defect, not host noise')

    def remote_refs(self):
        out = subprocess.check_output(['git', '-C', str(self.remote), 'show-ref'], text=True)
        return dict(reversed(line.split()) for line in out.splitlines())

    def writes(self):
        return [e for e in self.github.events if e[0] in ('comment', 'labels', 'pull')]

    def assert_delivered_once(self):
        refs = self.remote_refs()
        self.assertEqual(set(refs), {'refs/heads/main', 'refs/heads/' + BRANCH})
        self.assertEqual(refs['refs/heads/main'], self.base)
        self.assertEqual(len(self.github.pulls), 1)
        pr = self.github.pulls[0]
        self.assertEqual((pr['head']['ref'], pr['base']['ref'], pr['head']['sha'], pr['draft']),
                         (BRANCH, 'main', refs['refs/heads/' + BRANCH], False))
        self.assertEqual(self.github.forbidden, [])
        return pr


class CollectResultsTests(CollectBase):
    def test_running_task_stays_building_and_runner_unavailability_preserves_state(self):
        self.start_automatic(delay=1.5)
        before = self.writes()
        self.assertTrue(self.collect()['ok'])          # still running
        self.assertEqual((self.writes(), self.github.lifecycle, self.github.pulls), (before, ['factory:building'], []))
        self.assertIn(('GET', f'/tasks/{self.RUN}/result'), self.proxy.calls)
        self.finish()
        self.proxy.close()                              # runner unreachable: temporary failure
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.writes(), self.github.lifecycle, self.github.pulls), (before, ['factory:building'], []))

    def test_successful_delivery_creates_one_linked_pull_request_from_the_isolated_branch(self):
        self.start_automatic()
        self.finish()
        self.assertTrue(self.collect()['ok'])
        pr = self.assert_delivered_once()
        self.assertTrue(pr['body'].startswith('Closes #24\n'))
        # The summary is derived from Git by the runner; no agent-written text is published.
        self.assertIn('Derived by the runner from Git', pr['body'])
        self.assertIn('- Files changed: 1 (+1 / -0 lines)', pr['body'])
        self.assertIn('  - `added` `runner-fixture.txt` (+1 / -0)', pr['body'])
        self.assertNotIn('Fixture completed', pr['body'])
        self.assertNotIn('Reported by the Codex agent', pr['body'])
        self.assertIn('No test results were recorded by the runner', pr['body'])
        self.assertEqual(self.github.lifecycle, ['factory:building'])  # Your QA comes from Track Pull Requests
        self.assertEqual(len(self.github.bodies('<!-- basic-a:collect-delivered:')), 1)
        self.assertEqual(self.git('rev-parse', 'main'), self.base)
        self.assertEqual(self.launched(), 1)
        self.assertTrackerAccepts(pr)

    def assertTrackerAccepts(self, pr):
        """The existing Track Pull Requests nodes verify the automatic records and move Building to Your QA."""
        tracker = json.loads((ROOT / 'workflows' / 'track-pull-requests.json').read_text())
        code = {n['name']: n['parameters'].get('jsCode') for n in tracker['nodes']}
        script = r'''
const verify = new Function('$', '$json', @@VERIFY@@), derive = new Function('$', '$input', @@DERIVE@@);
const issue = {number: 24, user: {id: 42, type: 'User'}, author_association: 'OWNER', labels: [{name: 'factory:building'}],
  body: 'I personally reviewed and submitted this Issue; it was not submitted by an agent.'};
const pr = @@PR@@; pr.merged = false; pr.auto_merge = null;
const config = {owner: 'fixture', repo: 'factory', product_owner_id: '42'};
const verified = verify(n => n === 'Inputs' ? {first: () => ({json: {}})} : {item: {json: {issue, pr, ...config}}},
  {body: @@COMMENTS@@, headers: {}}).json;
const result = derive(n => n === 'Inputs' ? {first: () => ({json: config})} : n === 'Read PR reviews' ?
  {all: () => [{json: {body: []}, pairedItem: {item: 0}}]} : {all: () => [{json: verified}]},
  {all: () => [{json: {body: [], headers: {}}, pairedItem: {item: 0}}]});
console.log(JSON.stringify([verified.task_verified, result.map(x => x.json.target)]));
'''.replace('@@COMMENTS@@', json.dumps(self.github.comments)).replace('@@PR@@', json.dumps(pr)) \
            .replace('@@VERIFY@@', json.dumps(code['Verify task and branch'])).replace('@@DERIVE@@', json.dumps(code['Derive Issue lifecycle']))
        result = subprocess.run(['node', '-e', script], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [True, ['factory:your-qa']])

    def test_repeated_and_concurrent_polling_never_duplicate_delivery(self):
        self.start_automatic()
        self.finish()
        results = []
        threads = [threading.Thread(target=lambda: results.append(self.collect())) for _ in range(3)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        for _ in range(2):
            results.append(self.collect())
        self.assertGreaterEqual(sum(r['ok'] for r in results), 3, results)
        self.assert_delivered_once()
        self.assertEqual(self.remote_git('rev-list', '--count', f'{self.base}..{BRANCH}'), '1')
        self.assertLessEqual(len(self.github.bodies('<!-- basic-a:collect-delivered:')), 3)

    def test_lost_responses_and_interrupted_delivery_recover_without_duplicates(self):
        self.start_automatic()
        self.finish()
        self.proxy.mode, self.proxy.only = 'lose', '/delivery'           # runner delivered; response lost
        self.assertTrue(self.collect()['ok'])
        self.assertEqual(self.github.pulls, [])
        self.assertFalse(self.collect(abort_after='Request delivery')['ok'])  # interrupted after delivery
        self.assertEqual(self.github.pulls, [])
        self.github.lose_pr_response = True                                # PR created, response lost
        self.assertFalse(self.collect()['ok'])
        self.assertEqual(len(self.github.pulls), 1)
        self.assertFalse(self.collect(abort_after='Confirm pull request')['ok'])  # interrupted before the record
        self.assertEqual(self.github.bodies('<!-- basic-a:collect-delivered:'), [])
        self.assertTrue(self.collect()['ok'])                               # reuses the verified PR
        self.assert_delivered_once()
        self.assertEqual(self.remote_git('rev-list', '--count', f'{self.base}..{BRANCH}'), '1')
        self.assertEqual(len(self.github.bodies('<!-- basic-a:collect-delivered:')), 1)

    def test_delivery_unavailability_preserves_building_then_recovers(self):
        self.start_automatic()
        self.finish()
        for mode in [('status', 502), ('status', 503)]:
            self.proxy.mode, self.proxy.only = mode, '/delivery'
            self.assertTrue(self.collect()['ok'])
            self.assertEqual((self.github.pulls, self.github.lifecycle), ([], ['factory:building']))
        self.proxy.mode = None
        self.assertTrue(self.collect()['ok'])
        self.assert_delivered_once()

    def test_existing_matching_pr_is_reused_and_mismatching_pr_fails_closed(self):
        self.start_automatic()
        self.finish()
        self.assertTrue(self.collect()['ok'])
        pr = self.assert_delivered_once()
        self.assertTrue(self.collect()['ok'])                               # reuse
        self.assertEqual(len(self.github.pulls), 1)
        pr['body'] = 'Unrelated body without a closing reference'
        failed = self.collect()
        self.assertFalse(failed['ok'])
        self.assertIn('does not match', failed['error'])
        self.assertEqual(len(self.github.pulls), 1)                         # never a duplicate

    def assert_stuck(self, status, injected=None):
        self.github.issue['labels'] = [{'name': 'factory:approved'}, {'name': 'keep-me'}]
        self.start_automatic('fail')
        self.finish()
        if injected:
            self.proxy.mode, self.proxy.only = ('body', 200, {'run_id': self.RUN, 'branch': BRANCH, 'status': status,
                                                             'error': injected}), '/result'
        self.assertTrue(self.collect()['ok'])
        self.proxy.mode = None
        names = [x['name'] for x in self.github.issue['labels']]
        self.assertEqual(sorted(names), ['factory:stuck', 'keep-me'])
        comment = self.github.bodies('<!-- basic-a:collect-stuck:')[0]
        self.assertIn('Status: ' + status, comment)
        for secret in (base.GITHUB, base.TOKEN, base.CODEX, base.IntegrationBase.DELIVERY, 'abc123', 'ghp_abcdef', '<b>'):
            self.assertNotIn(secret, comment)
        self.assertEqual((self.github.pulls, self.writes()[-1][0]), ([], 'labels'))
        count = len(self.github.comments)
        self.github.issue['labels'] = [{'name': 'factory:building'}]   # relabelled: label restored, comment not duplicated
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((len(self.github.comments), self.github.lifecycle), (count, ['factory:stuck']))
        return comment

    def test_failed_execution_moves_to_stuck_once_with_a_sanitized_explanation(self):
        comment = self.assert_stuck('failed')
        self.assertIn('codex_failed: Codex exited unsuccessfully', comment)

    def test_timed_out_and_interrupted_executions_move_to_stuck_with_sanitized_explanations(self):
        self.assert_stuck('timed_out', {'code': 'timeout', 'message': 'Execution deadline exceeded ghp_abcdefghijklmnopqrstuvwxyz0123456789 Bearer abc123'})
        self.github.comments[:] = [c for c in self.github.comments if 'collect-stuck' not in c['body']]
        self.assert_stuck('interrupted', {'code': 'interrupted', 'message': 'Previous execution <b>interrupted</b>'})

    def test_success_without_changes_is_stuck_not_delivered(self):
        self.start_automatic('nochange')
        self.finish()
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.github.lifecycle, self.github.pulls), (['factory:stuck'], []))
        self.assertIn('no changes to deliver', self.github.bodies('<!-- basic-a:collect-stuck:')[0])
        self.assertEqual(set(self.remote_refs()), {'refs/heads/main'})

    def test_waiting_for_human_is_preserved_without_answers_or_restart(self):
        self.start_automatic('question')
        self.finish()
        for _ in range(3):
            self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.github.lifecycle, self.github.pulls, self.launched()), (['factory:building'], [], 1))
        comments = self.github.bodies('<!-- basic-a:collect-waiting:')
        self.assertEqual(len(comments), 1)
        self.assertNotIn('Which region?', comments[0])           # the agent's question is not published
        self.assertNotIn('Region', comments[0])
        self.assertIn('question is not published', comments[0])
        self.assertNotIn(base.TOKEN, comments[0])
        self.assertEqual(len(self.proxy.requests), 1)                       # never restarted or resubmitted
        self.assertEqual([c for c in self.proxy.calls if c[0] == 'POST' and c[1] != '/tasks' and 'delivery' in c[1]], [])

    def test_basic_a_manual_executions_are_ignored(self):
        self.github.issue['labels'] = [{'name': 'factory:building'}]
        self.github.add('factory start 102 manual-run factory/manual')
        self.github.add('<!-- basic-a:start:102:manual-run -->\nBranch: factory/manual\nCodex is started separately by the human operator.')
        self.assertTrue(self.collect()['ok'])
        self.assertEqual((self.proxy.calls, self.github.lifecycle, self.github.pulls), ([], ['factory:building'], []))

    def test_credentials_branch_isolation_and_no_merge_capability(self):
        raw = COLLECT.read_text()
        workflow = json.loads(raw)
        for forbidden in ['Authorization', '/merge', 'merge_', 'refs/heads/main', '"credentials"']:
            self.assertNotIn(forbidden, raw)
        self.assertIsNone(re.search(r'(github_pat_|ghp_)[A-Za-z0-9]{20,}', raw))
        for node in workflow['nodes']:
            self.assertNotIn('credentials', node)
            params = node['parameters']
            if node['type'].endswith('httpRequest') and 'host.docker' not in params['url']:
                self.assertIn(params['method'], {'GET', 'POST', 'PUT'})
        runner_nodes = [n for n in workflow['nodes'] if n['parameters'].get('genericAuthType') == 'httpHeaderAuth']
        self.assertEqual({n['name'] for n in runner_nodes}, {'Read run result', 'Request delivery'})
        self.assertTrue(all(not n.get('retryOnFail') for n in runner_nodes))
        # Agent communication is out of scope: the only runner operations are reading a result and delivering.
        self.assertEqual([(n['parameters']['method'], n['parameters']['url'].rsplit("+'", 1)[1]) for n in runner_nodes],
                         [('GET', "/result'}}"), ('POST', "/delivery'}}")])
        self.assertFalse([n for n in workflow['nodes'] if n['type'].endswith('httpRequest')
                          and any(w in str(n['parameters'].get('jsonBody', '')) for w in ('answer', 'resume'))])
        # The write credentials never reach the coding agent: the fixture agent saw none, and its prompt held none.
        self.start_automatic()
        self.finish()
        record = json.loads((self.root / 'launches.jsonl').read_text().splitlines()[0])
        self.assertEqual((record['forbidden_environment'], record['secret_in_environment'], record['secret_in_prompt']),
                         ([], False, False))
        self.assertTrue(self.collect()['ok'])
        self.assertEqual(self.github.forbidden, [])
        self.assertEqual(self.remote_refs()['refs/heads/main'], self.base)


if __name__ == '__main__':
    unittest.main()
