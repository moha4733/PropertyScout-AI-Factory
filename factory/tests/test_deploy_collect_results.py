"""Regression test for the live Flagged failure of Issue #50 / PR #51: the owner credential received HTTP 403
("Resource not accessible by personal access token") when it attached factory:flagged to a pull request, so the deployed
label step never completed. The deployment merge must bind the PR label node to the PR bot credential. Fixtures only."""
import copy, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'workflows'))
import deploy_collect_results as deploy

REPO = json.loads((Path(__file__).resolve().parents[1] / 'workflows' / 'collect-results.json').read_text())
OWNER = {'githubApi': {'id': 'OWNER-ID', 'name': 'owner-credential'}}
BOT = {'githubApi': {'id': 'BOT-ID', 'name': 'pr-bot-credential'}}
RUNNER = {'httpHeaderAuth': {'id': 'RUNNER-ID', 'name': 'runner-token'}}


def live_workflow(flag_nodes_bound_to=OWNER):
    """A live export shaped like the one deployed on 14 Dec: every flag node was bound to the owner credential."""
    live = copy.deepcopy(REPO)
    live['id'], live['settings'] = 'LIVE', {'executionOrder': 'v1'}
    for node in live['nodes']:
        node['id'] = 'live-' + node['name']
        if node['type'].endswith('httpRequest'):
            node['credentials'] = copy.deepcopy(BOT if node['name'] == 'Create pull request' else
                                                RUNNER if node['parameters'].get('nodeCredentialType') != 'githubApi' and 'runner' in json.dumps(node['parameters']).lower() else OWNER)
        if node['name'] in deploy.PR_BOT_NODES:
            node['credentials'] = copy.deepcopy(flag_nodes_bound_to)
    return live


class DeployCredentialPolicyTests(unittest.TestCase):
    def node(self, workflow, name):
        return next(n for n in workflow['nodes'] if n['name'] == name)

    def test_pr_label_node_is_rebound_to_the_pr_bot_credential_and_nothing_else_changes(self):
        live = live_workflow()
        self.assertEqual(self.node(live, 'Add flagged label to PR')['credentials'], OWNER)   # the live failure state
        merged, report, problems = deploy.merge(live, REPO)
        self.assertEqual(problems, [])
        self.assertEqual(self.node(merged, 'Add flagged label to PR')['credentials'], BOT)
        for node in live['nodes']:
            if node['name'] not in deploy.PR_BOT_NODES and node.get('credentials'):
                self.assertEqual(self.node(merged, node['name'])['credentials'], node['credentials'], node['name'])
        # Label lookup and creation stay on the owner credential (they worked live); no new credential appears.
        self.assertEqual(self.node(merged, 'Find flagged label')['credentials'], OWNER)
        self.assertEqual(self.node(merged, 'Create flagged label')['credentials'], OWNER)
        self.assertEqual({c['name'] for n in merged['nodes'] for c in (n.get('credentials') or {}).values()},
                         {'owner-credential', 'pr-bot-credential', 'runner-token'})
        self.assertTrue(any('PR bot credential' in line for line in report))

    def test_already_correct_live_binding_is_stable(self):
        merged, _, problems = deploy.merge(live_workflow(BOT), REPO)
        self.assertEqual(problems, [])
        self.assertEqual(self.node(merged, 'Add flagged label to PR')['credentials'], BOT)


if __name__ == '__main__':
    unittest.main()
