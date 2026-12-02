import json
import subprocess
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / 'workflows/track-pull-requests.json'


class PullRequestTrackingTests(unittest.TestCase):
    def run_scenario(self, scenario):
        workflow = json.loads(WORKFLOW.read_text())
        sources = {n['name']: n['parameters'].get('jsCode') for n in workflow['nodes']}
        harness = r'''
const assert = require('node:assert/strict');
const verify = new Function('$', '$json', VERIFY);
const derive = new Function('$', '$input', DERIVE);
const clone = x => JSON.parse(JSON.stringify(x));
const config = {owner:'test',repo:'factory',product_owner_id:'42'};
const user = {id:42,type:'User'};
const comment = (id,body,minute) => ({id,body,user,author_association:'OWNER',
 created_at:`2026-01-01T00:0${minute}:00Z`,updated_at:`2026-01-01T00:0${minute}:00Z`});
const comments = [comment(100,'<!-- basic-a:spec -->\nExact spec',0),
 comment(101,'factory approve 100',1),
 comment(102,'<!-- basic-a:handoff:100 -->\n<!-- basic-a:spec -->\nExact spec',2),
 comment(103,'factory start 100 run-1 factory/task-1',3),
 comment(104,'<!-- basic-a:start:100:run-1 -->\nBranch: factory/task-1\n',4)];
const issue = {id:1,number:1,user,author_association:'OWNER',
 body:'I personally reviewed and submitted this Issue; it was not submitted by an agent.',
 labels:[{name:'factory:your-qa'},{name:'keep-me'}]};
const pr = {number:2,body:'Closes #1',created_at:'2026-01-01T00:05:00Z',
 state:'closed',merged:true,merged_at:'2026-01-01T00:06:00Z',merged_by:user,
 auto_merge:null,draft:false,merge_commit_sha:'merged-head',
 base:{ref:'main',repo:{full_name:'test/factory'}},
 head:{ref:'factory/task-1',sha:'current-head',repo:{full_name:'test/factory'}}};
const ctx = {issue,pr,issue_number:1,...config};
const timeline=[{event:'merged',actor:user,commit_id:'merged-head',created_at:'2026-01-01T00:06:00Z',performed_via_github_app:null}];
function evaluate(c=ctx,cs=comments,reviews=[],events=timeline,headers={}) {
 const verified = verify(name => name==='Inputs' ? {first:()=>({json:config})} :
   {item:{json:c}}, {body:cs,headers:headers.comments || {}}).json;
 const result = derive(name => name==='Inputs' ? {first:()=>({json:config})} :
   name==='Read PR reviews' ? {all:()=>[{json:{body:reviews},pairedItem:{item:0}}]} :
   {all:()=>[{json:verified}]}, {all:()=>[{json:{body:events,headers:headers.timeline || {}},pairedItem:{item:0}}]});
 return {verified:verified.task_verified,result};
}
SCENARIO
'''.replace('VERIFY', json.dumps(sources['Verify task and branch'])).replace(
            'DERIVE', json.dumps(sources['Derive Issue lifecycle'])).replace('SCENARIO', scenario)
        result = subprocess.run(['node', '-e', harness], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_authorized_human_merge_without_formal_review_and_stuck_recovery(self):
        self.run_scenario(r'''
for(const life of ['factory:your-qa','factory:stuck']) {
 const c=clone(ctx); c.issue.labels=[{name:life},{name:'keep-me'}];
 const x=evaluate(c); assert.equal(x.verified,true);
 assert.equal(x.result[0].json.target,'factory:done');
 assert.deepEqual(x.result[0].json.labels,['keep-me','factory:done']);
 c.issue.labels=x.result[0].json.labels.map(name=>({name}));
 assert.deepEqual(evaluate(c).result,[], 'Done polling is idempotent');
}
''')

    def test_unauthorized_bot_app_and_automatic_merges_never_reach_done(self):
        self.run_scenario(r'''
const changes=[
 p=>p.merged_by={id:99,type:'User'}, p=>p.merged_by={id:42,type:'Bot'},
 p=>delete p.merged_by, p=>p.auto_merge={enabled_by:user},
 p=>delete p.auto_merge, p=>p.performed_via_github_app={id:7},
 p=>p.merged=false, p=>p.merged_at='invalid'
];
for(const change of changes) {
 const c=clone(ctx);change(c.pr);
 const reviews=[{user,state:'APPROVED',commit_id:'current-head',submitted_at:'2026-01-01T00:05:30Z'}];
 assert.equal(evaluate(c,comments,reviews).result[0].json.target,'factory:stuck');
 c.issue.labels=[{name:'factory:stuck'}];
 assert.deepEqual(evaluate(c,comments,reviews).result,[],'Unauthorized merges must leave Stuck unchanged');
}
''')

    def test_merge_event_must_be_human_and_automation_must_be_disabled(self):
        self.run_scenario(r'''
const eventChanges=[es=>es.splice(0,1),es=>es[0].actor={id:42,type:'Bot'},
 es=>es[0].actor={id:99,type:'User'},es=>es[0].performed_via_github_app={id:7},
 es=>es[0].commit_id='other-merge',
 es=>es.push({event:'auto_merge_enabled',created_at:'2026-01-01T00:05:30Z'})];
for(const change of eventChanges){const es=clone(timeline);change(es);
 assert.equal(evaluate(ctx,comments,[],es).result[0].json.target,'factory:stuck');
 const c=clone(ctx);c.issue.labels=[{name:'factory:stuck'}];
 assert.deepEqual(evaluate(c,comments,[],es).result,[],'Invalid merge evidence must leave Stuck unchanged');}
const es=clone(timeline);
es.push({event:'auto_merge_enabled',created_at:'2026-01-01T00:05:00Z'},
 {event:'auto_merge_disabled',created_at:'2026-01-01T00:05:30Z'});
assert.equal(evaluate(ctx,comments,[],es).result[0].json.target,'factory:done');
''')

    def test_specification_approval_start_branch_and_linkage_cannot_be_bypassed(self):
        self.run_scenario(r'''
const cases=[
 (c,cs)=>cs.splice(1,1),
 (c,cs)=>cs[0].updated_at='2026-01-01T00:00:01Z',
 (c,cs)=>cs[1].user={id:99,type:'User'},
 (c,cs)=>cs.push(comment(105,'<!-- basic-a:spec -->\nNew unapproved spec',5)),
 (c,cs)=>cs.push(comment(105,'factory withdraw 100',5)),
 (c,cs)=>cs.splice(3,1), (c,cs)=>cs.splice(4,1),
 (c,cs)=>cs[3].user={id:42,type:'Bot'},
 (c,cs)=>c.pr.head.ref='factory/wrong-branch',
 (c,cs)=>c.pr.base.ref='release',
 (c,cs)=>c.pr.head.repo.full_name='other/fork',
 (c,cs)=>c.pr.base.repo.full_name='other/repo',
 (c,cs)=>c.pr.body='Closes #99',
 (c,cs)=>c.pr.created_at='2026-01-01T00:02:00Z',
 (c,cs)=>c.issue.body='', (c,cs)=>c.issue.user={id:42,type:'Bot'}
];
for(const change of cases) {
 const c=clone(ctx),cs=clone(comments);change(c,cs);
 const x=evaluate(c,cs);assert.equal(x.verified,false);
 assert.equal(x.result[0].json.target,'factory:stuck');
 c.issue.labels=[{name:'factory:stuck'}];
 assert.deepEqual(evaluate(c,cs).result,[],'unsafe Stuck recovery is forbidden');
}
''')

    def test_same_second_withdrawals_and_automatic_records_use_comment_id_order(self):
        self.run_scenario(r'''
const same = (id, body) => ({...comment(id, body, 0), created_at:'2026-01-01T00:00:00Z', updated_at:'2026-01-01T00:00:00Z'});
const withdraw = (id, sid = 100) => cs => cs.push(same(id, 'factory withdraw ' + sid));
const manual = () => comments.map(c => ({...c, created_at:'2026-01-01T00:00:00Z', updated_at:'2026-01-01T00:00:00Z'}));
// Withdrawal in the same second: a higher comment ID is later (blocks Done); a lower ID is earlier (ignored).
let cs = manual(); withdraw(150)(cs); assert.equal(evaluate(ctx, cs).verified, false);
cs = manual(); withdraw(50)(cs); assert.equal(evaluate(ctx, cs).verified, true);
// Automatic records, all within one second, ordered by ID: spec, approval, handoff, intent, start.
const auto = (ids) => [same(ids.spec,'<!-- basic-a:spec -->\nExact spec'), same(ids.approval,'factory approve '+ids.spec),
 same(ids.handoff,'<!-- basic-a:handoff:'+ids.spec+' -->\nExact spec'),
 same(ids.intent,'<!-- basic-a:run-intent:'+ids.spec+':issue-1-'+ids.approval+' -->\nRun'),
 same(ids.start,'<!-- basic-a:start:'+ids.spec+':issue-1-'+ids.approval+' -->\nBranch: factory/issue-1-'+ids.approval+'\nExecution: automatic runner\n')];
const autoCtx = clone(ctx); autoCtx.pr.head.ref = 'factory/issue-1-201';
const good = {spec:200, approval:201, handoff:202, intent:203, start:204};
assert.equal(evaluate(autoCtx, auto(good)).verified, true);
for (const bad of [{...good, intent:205}, {...good, start:199}, {...good, handoff:200.5, start:200.6, intent:200.4}])
  assert.equal(evaluate(autoCtx, auto(bad)).verified, false, JSON.stringify(bad));
const cw = auto(good); withdraw(300, 200)(cw); assert.equal(evaluate(autoCtx, cw).verified, false);
const early = auto(good); withdraw(150, 200)(early); assert.equal(evaluate(autoCtx, early).verified, true);
''')

    def test_open_draft_changes_requested_and_closed_unmerged_behavior(self):
        self.run_scenario(r'''
const c=clone(ctx);c.pr.merged=false;c.pr.merged_at=null;c.pr.state='open';
c.issue.labels=[{name:'factory:building'}];
assert.equal(evaluate(c).result[0].json.target,'factory:your-qa');
c.issue.labels=[{name:'factory:your-qa'}];c.pr.draft=true;
assert.equal(evaluate(c).result[0].json.target,'factory:building');
c.pr.draft=false;
assert.equal(evaluate(c,comments,[{user,state:'CHANGES_REQUESTED',commit_id:'current-head',submitted_at:'2026-01-01T00:05:30Z'}]).result[0].json.target,'factory:building');
c.pr.state='closed';
assert.equal(evaluate(c).result[0].json.target,'factory:waiting-for-you');
''')

    def test_stuck_remains_stuck_for_every_unmerged_pr_state(self):
        self.run_scenario(r'''
for(const state of ['open','draft','changes-requested','closed']) {
 const c=clone(ctx);c.issue.labels=[{name:'factory:stuck'},{name:'keep-me'}];
 c.pr.merged=false;c.pr.merged_at=null;c.pr.state=state==='closed'?'closed':'open';
 c.pr.draft=state==='draft';
 const reviews=state==='changes-requested'?
  [{user,state:'CHANGES_REQUESTED',commit_id:'current-head',submitted_at:'2026-01-01T00:05:30Z'}]:[];
 assert.deepEqual(evaluate(c,comments,reviews).result,[],
  'Stuck must remain unchanged for '+state+' PR');
}
''')

    def test_stuck_does_not_recover_with_an_unresolved_linked_pr(self):
        self.run_scenario(r'''
const good={...clone(ctx),task_verified:true};good.issue.labels=[{name:'factory:stuck'}];
const unresolved=clone(good);unresolved.pr.number=3;unresolved.pr.merged=false;
unresolved.pr.merged_at=null;unresolved.pr.state='closed';
const rows=derive(name=>name==='Inputs'?{first:()=>({json:config})}:
 name==='Read PR reviews'?{all:()=>[0,1].map(item=>({json:{body:[]},pairedItem:{item}}))}:
 {all:()=>[good,unresolved].map(json=>({json}))},
 {all:()=>[0,1].map(item=>({json:{body:timeline,headers:{}},pairedItem:{item}}))});
assert.deepEqual(rows,[],'Every linked PR must satisfy completion checks before Stuck recovery');
''')

    def test_ambiguous_labels_fail_closed(self):
        self.run_scenario(r'''
const c=clone(ctx);c.issue.labels=[{name:'factory:stuck'},{name:'factory:building'}];
assert.deepEqual(evaluate(c).result,[]);
''')

    def test_incomplete_evidence_fails_closed(self):
        self.run_scenario(r'''
for(const headers of [{comments:{link:'<https://api.github.com/next>; rel="next"'}},
 {timeline:{link:'<https://api.github.com/next>; rel="next"'}}]) {
 assert.throws(()=>evaluate(ctx,comments,[],timeline,headers),/no lifecycle update is safe/);
}
''')

    def test_pr_details_and_issue_comments_are_on_the_polling_path(self):
        workflow = json.loads(WORKFLOW.read_text())
        nodes = {n['name']: n for n in workflow['nodes']}
        self.assertIn('/pulls/', nodes['Read PR details']['parameters']['url'])
        self.assertEqual(nodes['Read PR details']['parameters']['method'], 'GET')
        self.assertEqual(nodes['Read Issue comments']['parameters']['method'], 'GET')
        self.assertEqual(workflow['connections']['Read pull requests']['main'][0][0]['node'],
                         'Read PR details')


if __name__ == '__main__':
    unittest.main()
