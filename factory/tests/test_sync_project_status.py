"""Regression tests for the Sync Project Status workflow: lifecycle labels stay authoritative, the board only mirrors them.
The Plan and Assert code nodes are executed with node against fixtures; no network, no credentials."""
import json, re, subprocess, unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / 'workflows'
WF = json.loads((WORKFLOWS / 'sync-project-status.json').read_text())
CODE = {n['name']: n['parameters'].get('jsCode') for n in WF['nodes']}
STATUSES = ['Ideas', 'Refining', 'Ready for approval', 'Approved', 'Building', 'Waiting for you', 'Stuck', 'Your QA', 'Done']
LABELS = ['ideas', 'refining', 'ready-for-approval', 'approved', 'building', 'waiting-for-you', 'stuck', 'your-qa', 'done']
HARNESS = r'''
const data = JSON.parse(process.argv[1]); const kind = process.argv[2]; const result = console.log; console.log = console.error;
const wrap = (j) => ({first: () => ({json: j}), all: () => [{json: j}], item: {json: j}});
const lookup = (name) => name === 'Plan sync' ? {all: () => data.plan.map(json => ({json})), item: {json: data.plan[0]}} : wrap(data[name]);
try {
  const fn = new Function('$', '$input', kind === 'plan' ? PLAN : ASSERT);
  const out = fn(lookup, {all: () => (data.done || []).map(json => ({json}))});
  result(JSON.stringify({ok: out.map(x => x.json)}));
} catch (e) { result(JSON.stringify({error: e.message})); }
'''


def run(kind, data):
    script = 'const PLAN=%s, ASSERT=%s;\n' % (json.dumps(CODE['Plan sync']), json.dumps(CODE['Assert applied'])) + HARNESS
    out = subprocess.run(['node', '-e', script, json.dumps(data), kind], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def issue(number, *labels, more=False):
    return {'id': 'I_%d' % number, 'number': number, 'labels': {'pageInfo': {'hasNextPage': more}, 'nodes': [{'name': l} for l in labels]}}


def card(number, status, issue_id=None):
    return {'id': 'PVTI_%d' % number, 'content': {'id': issue_id or 'I_%d' % number, 'number': number}, 's': {'name': status} if status else None}


def fixture(issues, cards, options=STATUSES, more_issues=False, more_items=False):
    return {'Inputs': {'owner': 'o', 'repo': 'r', 'project_number': '6'},
            'Read Issues': {'data': {'repository': {'issues': {'pageInfo': {'hasNextPage': more_issues}, 'nodes': issues}}}},
            'Read Project': {'data': {'user': {'projectV2': {'id': 'P', 'fields': {'nodes': [{}, {'id': 'F', 'name': 'Status', 'options': [{'id': 'opt-' + s, 'name': s} for s in options]}]},
                                                             'items': {'pageInfo': {'hasNextPage': more_items}, 'nodes': cards}}}}}}


class SyncPlanTests(unittest.TestCase):
    def plan(self, *a, **k):
        return run('plan', fixture(*a, **k))

    def test_all_nine_lifecycle_labels_map_to_their_status(self):
        for label, status in zip(LABELS, STATUSES):
            with self.subTest(label=label):
                out = self.plan([issue(1, 'factory:' + label, 'other')], [])
                self.assertEqual([(a['desired'], a['optionId'], a['reason']) for a in out['ok']], [(status, 'opt-' + status, 'card_missing')])

    def test_new_issue_gets_a_card_and_status_from_the_label(self):
        a = self.plan([issue(7, 'factory:building')], [])['ok'][0]
        self.assertEqual((a['number'], a['issueId'], a['projectId'], a['fieldId'], a['current']), (7, 'I_7', 'P', 'F', None))

    def test_manual_board_move_is_corrected_from_the_label(self):
        a = self.plan([issue(5, 'factory:done')], [card(5, 'Building')])['ok']
        self.assertEqual([(x['number'], x['current'], x['desired'], x['reason']) for x in a], [(5, 'Building', 'Done', 'status_differs')])

    def test_card_without_status_is_filled(self):
        self.assertEqual(self.plan([issue(5, 'factory:stuck')], [card(5, None)])['ok'][0]['reason'], 'status_differs')

    def test_matching_status_causes_no_update_and_a_second_run_is_idempotent(self):
        issues = [issue(n, 'factory:' + l) for n, l in enumerate(LABELS, 1)]
        self.assertEqual(len(self.plan(issues, [])['ok']), 9)
        applied = [card(n, s) for n, s in enumerate(STATUSES, 1)]
        self.assertEqual(self.plan(issues, applied)['ok'], [])

    def test_issues_without_exactly_one_lifecycle_label_are_never_touched(self):
        issues = [issue(1), issue(2, 'factory:done', 'factory:stuck'), issue(3, 'factory:flagged', 'agent-question'), issue(4, 'bug')]
        self.assertEqual(self.plan(issues, [card(2, 'Ideas')])['ok'], [])

    def test_duplicate_cards_are_reported_not_multiplied(self):
        self.assertEqual(self.plan([issue(9, 'factory:done')], [card(9, 'Ideas'), card(9, 'Done')])['ok'], [])

    def test_unrelated_cards_and_pull_requests_are_ignored(self):
        cards = [{'id': 'x', 'content': {}, 's': {'name': 'Ideas'}}, card(99, 'Ideas')]  # draft/PR-like and unrelated cards
        self.assertEqual(self.plan([issue(1, 'factory:ideas')], cards + [card(1, 'Ideas')])['ok'], [])

    def test_cards_are_matched_by_issue_node_id_not_by_number(self):
        # Another repository's Issue #5 sits on the board already in the Status we want: it must not hide our missing card.
        foreign = card(5, 'Done', issue_id='I_OTHER_REPO_5')
        out = self.plan([issue(5, 'factory:done')], [foreign])['ok']
        self.assertEqual([(a['number'], a['reason'], a['itemId']) for a in out], [(5, 'card_missing', '')])
        # ...and it must not be mistaken for a duplicate of our card, nor be touched.
        ours = card(5, 'Building')
        out = self.plan([issue(5, 'factory:done')], [foreign, ours])['ok']
        self.assertEqual([(a['reason'], a['itemId']) for a in out], [('status_differs', 'PVTI_5')])
        self.assertEqual(self.plan([issue(5, 'factory:done')], [foreign, card(5, 'Done')])['ok'], [])

    def test_existing_card_id_is_reused_and_only_missing_cards_need_an_add(self):
        out = self.plan([issue(5, 'factory:done'), issue(6, 'factory:stuck')], [card(5, 'Building')])['ok']
        by_number = {a['number']: a for a in out}
        self.assertEqual((by_number[5]['reason'], by_number[5]['itemId']), ('status_differs', 'PVTI_5'))
        self.assertEqual((by_number[6]['reason'], by_number[6]['itemId']), ('card_missing', ''))

    def test_fail_closed_on_partial_views_missing_options_and_errors(self):
        for kwargs in ({'more_issues': True}, {'more_items': True}, {'options': STATUSES[:-1]}):
            with self.subTest(kwargs=kwargs):
                self.assertIn('Sync Project Status', self.plan([issue(1, 'factory:done')], [], **kwargs)['error'])
        broken = fixture([issue(1, 'factory:done')], []); broken['Read Project'] = {'errors': [{'message': 'x'}]}
        self.assertIn('returned an error', run('plan', broken)['error'])
        gone = fixture([issue(1, 'factory:done')], []); gone['Read Project'] = {'data': {'user': {'projectV2': None}}}
        self.assertIn('not readable', run('plan', gone)['error'])

    def test_assert_node_fails_visibly_when_an_update_did_not_apply(self):
        plan = [{'number': 1, 'desired': 'Done', 'current': None, 'reason': 'card_missing'}]
        ok = run('assert', {'plan': plan, 'done': [{'data': {'updateProjectV2ItemFieldValue': {'projectV2Item': {'id': 'i'}}}}]})
        self.assertEqual(ok['ok'], [{'number': 1, 'status': 'Done', 'was': None, 'reason': 'card_missing'}])
        self.assertIn('Status update failed', run('assert', {'plan': plan, 'done': [{'errors': [{'message': 'x'}]}]})['error'])
        self.assertIn('0 of 1', run('assert', {'plan': plan, 'done': []})['error'])


class SyncWorkflowSafetyTests(unittest.TestCase):
    RAW = (WORKFLOWS / 'sync-project-status.json').read_text()

    def test_only_two_graphql_mutations_and_no_rest_writes_labels_comments_or_merges(self):
        self.assertEqual(sorted(set(re.findall(r'(addProjectV2ItemById|updateProjectV2ItemFieldValue|deleteProjectV2\w*|archiveProjectV2\w*|\w*[Ll]abel\w*Mutation)\(input', self.RAW))),
                         ['addProjectV2ItemById', 'updateProjectV2ItemFieldValue'])
        for node in WF['nodes']:
            if node['type'].endswith('httpRequest'):
                self.assertEqual((node['parameters']['method'], node['parameters']['url']), ('POST', 'https://api.github.com/graphql'))
        for forbidden in ('/labels', '/comments', '/merge', '/pulls', 'git/refs', 'PUT', 'PATCH', 'DELETE'):
            self.assertNotIn(forbidden, self.RAW)

    def test_no_credentials_secrets_or_extra_scopes_in_the_export(self):
        for node in WF['nodes']:
            self.assertNotIn('credentials', node)
        for text in ('ghp_', 'github_pat_', 'Bearer ', 'repo scope'):
            self.assertNotIn(text, self.RAW)
        self.assertFalse(WF['active'])

    def test_board_status_is_never_read_by_any_other_workflow_or_the_runner(self):
        root = Path(__file__).resolve().parents[1]
        readers = [p.name for p in list((root / 'workflows').glob('*.json')) + list((root / 'runner').glob('*.py'))
                   if p.name != 'sync-project-status.json' and re.search(r'projectV2|fieldValueByName|ProjectV2', p.read_text())]
        self.assertEqual(readers, [], 'moving a card must never authorize or trigger execution')

    def test_add_mutation_is_reached_only_for_missing_cards(self):
        c = WF['connections']
        iff = next(n for n in WF['nodes'] if n['name'] == 'Card missing?')
        cond = iff['parameters']['conditions']['conditions'][0]
        self.assertEqual((cond['leftValue'], cond['rightValue'], cond['operator']['operation']), ('={{$json.itemId}}', '', 'equals'))
        self.assertEqual([[e['node'] for e in ch] for ch in c['Card missing?']['main']], [['Ensure card'], ['Set Status']])
        self.assertEqual([e['node'] for ch in c['Plan sync']['main'] for e in ch], ['Card missing?'])
        self.assertEqual([e['node'] for ch in c['Ensure card']['main'] for e in ch], ['Set Status'])
        inbound = [src for src, out in c.items() for ch in out['main'] for e in ch if e['node'] == 'Ensure card']
        self.assertEqual(inbound, ['Card missing?'])
        set_body = next(n for n in WF['nodes'] if n['name'] == 'Set Status')['parameters']['jsonBody']
        self.assertIn('$json.itemId || $json.data.addProjectV2ItemById.item.id', set_body)

    def test_schedule_and_connections(self):
        self.assertEqual(sum(n['type'] == 'n8n-nodes-base.scheduleTrigger' for n in WF['nodes']), 1)
        names = {n['name'] for n in WF['nodes']}
        for src, out in WF['connections'].items():
            self.assertIn(src, names)
            for ch in out['main']:
                for edge in ch:
                    self.assertIn(edge['node'], names)


if __name__ == '__main__':
    unittest.main()
