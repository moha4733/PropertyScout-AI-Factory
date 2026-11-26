import json
import subprocess
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / 'workflows'
SELECTORS = {'refine-task': 'Select Ideas Issues', 'start-task': 'Select candidates',
             'track-pull-requests': 'Select linked PRs'}


class IssueExclusionTests(unittest.TestCase):
    def evaluate(self, name, items, excluded='19,3,16', expect_error=False):
        workflow = json.loads((WORKFLOWS / (name + '.json')).read_text())
        source = next(n['parameters']['jsCode'] for n in workflow['nodes']
                      if n['name'] == SELECTORS[name])
        config = {'owner': 'test', 'repo': 'factory', 'excluded_issue_numbers': excluded}
        script = '''const source=SOURCE,items=ITEMS,config=CONFIG;
try {const rows=new Function('$','$input',source)(()=>({first:()=>({json:config})}),
 {all:()=>items.map(json=>({json}))});
 console.log(JSON.stringify({numbers:rows.map(r=>r.json.issue_number??r.json.number)}));
} catch(e) {console.log(JSON.stringify({error:e.message}));}'''
        script = script.replace('SOURCE', json.dumps(source)).replace('ITEMS', json.dumps(items)).replace('CONFIG', json.dumps(config))
        result = subprocess.run(['node', '-e', script], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        if expect_error:
            self.assertEqual(data.get('error'), 'Invalid excluded Issue number')
        else:
            self.assertNotIn('error', data)
        return data.get('numbers')

    @staticmethod
    def issue(number, state):
        return {'number': number, 'id': number, 'state': 'open', 'user': {'type': 'User'},
                'author_association': 'OWNER', 'labels': [{'name': 'factory:' + state}],
                'body': 'I personally reviewed and submitted this Issue; it was not submitted by an agent.',
                'created_at': '2026-01-01T00:00:00Z'}

    def test_refinement_excludes_existing_issues_but_accepts_new_tasks(self):
        items = [self.issue(n, 'ideas') for n in [3, 16, 19, 23]]
        self.assertEqual(self.evaluate('refine-task', items), [23])

    def test_approval_and_start_candidates_exclude_existing_issues(self):
        for state in ['ready-for-approval', 'approved', 'building', 'your-qa']:
            with self.subTest(state=state):
                for number in [3, 16, 19]:
                    self.assertEqual(self.evaluate('start-task', [self.issue(number, state)]), [])

    def test_excluded_active_task_still_blocks_another_build(self):
        for state in ['building', 'your-qa']:
            self.assertEqual(self.evaluate('start-task', [self.issue(19, state),
                                                       self.issue(23, 'approved')]), [])
        self.assertEqual(self.evaluate('start-task', [self.issue(19, 'approved'),
                                                   self.issue(23, 'approved')]), [23])

    def test_tracking_skips_excluded_issue_links(self):
        pr = {'number': 99, 'base': {'repo': {'full_name': 'test/factory'}},
              'body': 'Closes #3\nFixes #16\nResolves #19\nCloses #23'}
        self.assertEqual(self.evaluate('track-pull-requests', [pr]), [23])
        pr['body'] = 'Closes #3\nFixes #16\nResolves #19'
        self.assertEqual(self.evaluate('track-pull-requests', [pr]), [])

    def test_empty_exclusion_setting_preserves_existing_behavior(self):
        self.assertEqual(self.evaluate('refine-task', [self.issue(19, 'ideas')], ''), [19])
        self.assertEqual(self.evaluate('start-task', [self.issue(19, 'approved')], ''), [19])

    def test_invalid_exclusion_configuration_fails_closed(self):
        for value in ['19,no', '0', '-3', '1.5', '9007199254740992']:
            for name in SELECTORS:
                with self.subTest(value=value, workflow=name):
                    self.evaluate(name, [], value, expect_error=True)


if __name__ == '__main__':
    unittest.main()
