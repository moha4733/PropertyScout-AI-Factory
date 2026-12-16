import json
import subprocess
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / 'workflows'


class ExplicitApprovalTests(unittest.TestCase):
    def run_scenario(self, scenario):
        start = json.loads((WORKFLOWS / 'start-task.json').read_text())
        refine = json.loads((WORKFLOWS / 'refine-task.json').read_text())
        sources = {n['name']: n['parameters'].get('jsCode') for n in start['nodes']}
        render = next(n['parameters']['jsCode'] for n in refine['nodes']
                      if n['name'] == 'Validate and render specification')
        script = r'''
const assert=require('node:assert/strict'),sources=SOURCES;
const select=new Function('$','$input',sources['Select candidates']);
const verify=new Function('$','$input',sources['Verify current approval and choose one task']);
const render=new Function('$','$json',RENDER),clone=x=>JSON.parse(JSON.stringify(x));
const user={id:42,type:'User'},config={owner:'test',repo:'factory',product_owner_id:'42',excluded_issue_numbers:'3,16,19'};
const time=id=>new Date(Date.UTC(2026,0,1,0,0,id)).toISOString();
const comment=(id,body)=>({id,body,user,created_at:time(id),updated_at:time(id),html_url:'https://fixture.invalid/comments/'+id});
const original='### Original request\nBuild a runner.\n\n### Acceptance criteria\n\n'+
 Array.from({length:11},(_,n)=>`${n+1}. Exact requirement ${n+1}.`).join('\n\n')+
 '\n\n### Exclusions\nNo merging.\n\nI personally reviewed and submitted this Issue; it was not submitted by an agent.';
const issue={number:1,id:1,state:'open',user,author_association:'OWNER',owner:'test',repo:'factory',
 product_owner_id:'42',body:original,created_at:time(1),labels:[{name:'keep-me'},{name:'factory:waiting-for-you'}]};
const feedback=comment(90,'factory feedback\nUse HTTP 403 for unapproved specifications. Never start Codex without approval.');
function specBody(feedbacks=[feedback],questions=['How should unapproved specifications be handled?']) {
 const i={...issue,model:'fixture',original_body:original,
 original_criteria:Array.from({length:11},(_,n)=>({id:'AC-'+String(n+1).padStart(2,'0'),original:`${n+1}. Exact requirement ${n+1}.`})),
 feedback_text:feedbacks.map(c=>'Feedback comment '+c.id+':\n'+c.body.replace(/^factory feedback\s+/, '')).join('\n\n')};
 const d={title:'Runner',user_benefit:'Approved development',scope:['Runner only'],exclusions:['No merging'],
 assumptions:[],dependencies:[],edge_cases:[],open_questions:questions,
 acceptance_criteria:i.original_criteria.map(x=>({id:x.id,verification_method:'Automated behavioral check'}))};
 return render(()=>({item:{json:{issue:i}}}),{response:JSON.stringify(d)}).json.body;
}
const spec=comment(100,specBody()),approval=comment(110,'factory approve 100'),comments=[feedback,spec,approval];
const selected=(items=[issue])=>select(()=>({first:()=>({json:config})}),{all:()=>items.map(json=>({json}))});
function check(cs=comments,i=issue,response={}) {
 return verify(()=>({all:()=>[{json:i}]}),{all:()=>[{json:{statusCode:200,body:cs,headers:{},...response},pairedItem:{item:0}}]});
}
SCENARIO
'''.replace('SOURCES', json.dumps(sources)).replace('RENDER', json.dumps(render)).replace('SCENARIO', scenario)
        result = subprocess.run(['node', '-e', script], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_explicit_approval_from_waiting_and_ready_ignores_open_questions(self):
        self.run_scenario(r'''
for(const state of ['waiting-for-you','ready-for-approval']) {
 const i=clone(issue);i.labels[1].name='factory:'+state;
 assert.equal(selected([i]).length,1);
 assert.equal(check(comments,i)[0].json.action,'approve');
 assert.deepEqual(check(comments,i)[0].json.labels,['keep-me','factory:approved']);
 assert.deepEqual(check([feedback,spec],i),[],'Open questions or a valid draft alone cannot grant approval');
}
assert.ok(spec.body.includes('### Open questions\n- How should'));
''')

    def test_same_second_withdrawal_orders_by_comment_id_in_manual_and_automatic_modes(self):
        self.run_scenario(r'''
const at = (c, ref) => ({...c, created_at: ref.created_at, updated_at: ref.created_at});
const handoff = comment(111, '<!-- basic-a:handoff:100 -->\nHandoff');
const startCommand = {...comment(112, 'factory start 100 manual-run factory/manual'), author_association: 'OWNER'};
const base = [feedback, spec, approval, handoff];
const withdrawal = id => at(comment(id, 'factory withdraw 100'), approval);
for (const mode of ['false', 'true']) {
  for (const state of ['approved', 'ready-for-approval']) {
    const i = clone(issue); i.labels[1].name = 'factory:' + state;
    i.automatic_start_enabled = mode; i.runner_url = 'http://127.0.0.1:8081';
    const extra = mode === 'false' ? [startCommand] : [];
    // Same second, higher comment ID: later than the approval, so it withdraws it and nothing starts.
    const later = check([...base, withdrawal(120), ...extra], i);
    assert.equal(later.length, 1, mode + state);
    assert.equal(later[0].json.action, 'withdraw', mode + state);
    assert.ok(later[0].json.labels.includes('factory:waiting-for-you'), mode + state);
    // Same second, lower comment ID: earlier than the approval, so it cannot withdraw it.
    const earlier = check([...base, withdrawal(105), ...extra], i);
    if (state === 'approved') {
      assert.equal(earlier[0].json.action, mode === 'true' ? 'auto_start' : 'start', mode);
    }
  }
}
''')

    def test_receipt_wrong_id_outdated_and_future_approval_are_rejected(self):
        self.run_scenario(r'''
const receipt=comment(99,'<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:90 -->');
for(const id of [99,98,101])assert.deepEqual(check([feedback,receipt,spec,comment(110,'factory approve '+id)]),[]);
const newer=comment(120,specBody());
assert.deepEqual(check([...comments,newer]),[],'Old approval cannot approve a revision');
assert.equal(check([...comments,newer,comment(130,'factory approve 120')])[0].json.action,'approve');
const invalid=comment(120,'<!-- basic-a:spec -->\nIncomplete newer draft');
assert.deepEqual(check([...comments,invalid]),[],'No fallback to an older valid draft');
''')

    def test_security_identity_app_edited_and_timing_checks(self):
        self.run_scenario(r'''
for(const change of [c=>c.user={id:99,type:'User'},c=>c.user={id:42,type:'Bot'},
 c=>c.performed_via_github_app={id:7},c=>c.updated_at=time(111),c=>c.created_at=c.updated_at='invalid',
 c=>c.body='factory approve 100 extra',c=>{c.id=95;c.created_at=c.updated_at=time(95)}]) {
 const c=clone(approval);change(c);assert.deepEqual(check([feedback,spec,c]),[]);
}
for(const change of [c=>c.user={id:99,type:'User'},c=>c.user={id:42,type:'Bot'},
 c=>c.performed_via_github_app={id:7},c=>c.updated_at=time(101)]) {
 const c=clone(spec);change(c);assert.deepEqual(check([feedback,c,approval]),[]);
}
for(const state of ['waiting-for-you','ready-for-approval','approved']) {
 const i=clone(issue);i.labels[1].name='factory:'+state;
 assert.notEqual(check([...comments,comment(115,'factory withdraw 100')],i)[0]?.json.action,'approve');
 assert.notEqual(check([...comments,comment(115,'factory withdraw 100')],i)[0]?.json.action,'start');
}
''')

    def test_new_feedback_blocks_even_with_a_receipt_until_incorporated_and_reapproved(self):
        self.run_scenario(r'''
const newer=comment(120,'factory feedback\nAdd the clarified timeout recovery behavior.');
const receipt=comment(121,'<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:120 -->');
assert.deepEqual(check([...comments,newer]),[],'Feedback after approval invalidates the old decision for execution');
assert.deepEqual(check([...comments,newer,receipt]),[],'Receipt is an attempt, not a revised specification');
const omitted=comment(130,specBody());
assert.deepEqual(check([...comments,newer,receipt,omitted,comment(140,'factory approve 130')]),[],'Older feedback omitted from a draft is also invalid');
const revised=comment(130,specBody([feedback,newer]));
assert.deepEqual(check([...comments,newer,receipt,revised]),[]);
assert.equal(check([...comments,newer,receipt,revised,comment(140,'factory approve 130')])[0].json.action,'approve');
for(const change of [c=>c.user={id:99,type:'User'},c=>c.user={id:42,type:'Bot'},
 c=>c.updated_at=time(122),c=>c.performed_via_github_app={id:7}]) {
 const c=clone(newer);change(c);assert.equal(check([...comments,c])[0].json.action,'approve','Untrusted commands cannot block owner approval');
}
''')

    def test_incomplete_criteria_missing_originals_and_changed_issue_body_are_invalid(self):
        self.run_scenario(r'''
for(const change of [
 s=>s.body=s.body.replace(original,'Different original requirements'),
 s=>s.body=s.body.replace('**AC-11**','**AC-10**'),
 s=>s.body=s.body.replace(/\n\*\*AC-11\*\*[\s\S]*?(?=\n### Open questions)/,''),
 s=>s.body=s.body.replace('Verify: Automated behavioral check','Verify: '),
 s=>s.body=s.body.replace('11. Exact requirement 11.\n\nVerify:','11. Weakened requirement.\n\nVerify:'),
 s=>s.body=s.body.replace('### Scope\n- Runner only','### Scope\n'),
 s=>s.body=s.body.replace('## Product Owner feedback (authoritative)','## Missing feedback')]) {
 const s=clone(spec);change(s);assert.deepEqual(check([feedback,s,approval]),[]);
}
const i=clone(issue);i.body+='\nNew requirement';assert.deepEqual(check(comments,i),[]);
''')

    def test_renewed_approval_gets_a_fresh_handoff_after_it_and_before_run_intent(self):
        self.run_scenario(r"""
const marker = '<!-- basic-a:handoff:100 -->';
const oldHandoff = comment(111, marker + '\nOld handoff');
const oldIntent = comment(112, '<!-- basic-a:run-intent:100:issue-1-110 -->\nRun ID: issue-1-110');
const oldStart = comment(113, '<!-- basic-a:start:100:issue-1-110 -->\nExecution: automatic runner\nBranch: factory/issue-1-110\n');
const oldStuck = comment(114, '<!-- basic-a:collect-stuck:100:issue-1-110 -->\nstopped');
const renewed = comment(130, 'factory approve 100');
const history = [feedback, spec, approval, oldHandoff, oldIntent, oldStart, oldStuck, renewed];
const mk = (state) => { const i = clone(issue); i.labels[1].name = 'factory:' + state; i.automatic_start_enabled = 'true'; i.runner_url = 'http://127.0.0.1:8081'; return i; };

// Stuck was reset to Ready for approval: the old handoff predates the new approval, so a new one is posted.
const ready = check(history, mk('ready-for-approval'));
assert.equal(ready.length, 1);
assert.equal(ready[0].json.action, 'approve');
assert.ok(ready[0].json.comment_body.startsWith(marker), 'a fresh handoff is posted with the approval');
assert.ok(ready[0].json.comment_body.includes('/comments/130'), 'it names the renewed approval');

// Already Approved with only the old handoff: the next poll posts exactly one handoff and does not start.
const approvedOld = check(history, mk('approved'));
assert.equal(approvedOld.length, 1);
assert.equal(approvedOld[0].json.action, 'handoff');
assert.ok(approvedOld[0].json.comment_body.startsWith(marker));

// The old run-intent and start records never satisfy the renewed approval.
const handoff2 = comment(131, marker + '\nFresh handoff');
const afterHandoff = check([...history, handoff2], mk('approved'));
assert.equal(afterHandoff[0].json.action, 'auto_start');
assert.equal(afterHandoff[0].json.run_id, 'issue-1-130');
assert.equal(afterHandoff[0].json.has_intent, false);
""")

    def test_chronological_ordering_approval_then_handoff_then_intent_then_start(self):
        self.run_scenario(r"""
const marker = '<!-- basic-a:handoff:100 -->';
const renewed = comment(130, 'factory approve 100');
const handoff = comment(131, marker + '\nFresh handoff');
const intentText = '<!-- basic-a:run-intent:100:issue-1-130 -->\nRun ID: issue-1-130';
const startText = '<!-- basic-a:start:100:issue-1-130 -->\nRun ID: issue-1-130\nBranch: factory/issue-1-130\nExecution: automatic runner\nRunner admission: HTTP 202\n';
const base = [feedback, spec, approval, comment(111, marker + '\nOld'), renewed];
const mk = () => { const i = clone(issue); i.labels[1].name = 'factory:approved'; i.automatic_start_enabled = 'true'; i.runner_url = 'http://127.0.0.1:8081'; return i; };
// Intent written before the fresh handoff does not count; the run is requested again.
const early = check([...base, comment(125, intentText), handoff], mk());
assert.equal(early[0].json.action, 'auto_start');
assert.equal(early[0].json.has_intent, false);
// Intent after the handoff counts and is reused.
const ordered = check([...base, handoff, comment(132, intentText)], mk());
assert.equal(ordered[0].json.action, 'auto_start');
assert.equal(ordered[0].json.has_intent, true);
// A start record before the handoff does not finish the start; one after the intent and handoff does.
const earlyStart = check([...base, comment(126, startText), handoff, comment(132, intentText)], mk());
assert.equal(earlyStart[0].json.action, 'auto_start');
const done = check([...base, handoff, comment(132, intentText), comment(133, startText)], mk());
assert.equal(done[0].json.action, 'finish_start');
assert.ok(done[0].json.labels.includes('factory:building'));
""")

    def test_handoff_duplicate_prevention_and_untrusted_handoffs_do_not_count(self):
        self.run_scenario(r"""
const marker = '<!-- basic-a:handoff:100 -->';
const renewed = comment(130, 'factory approve 100');
const handoff = comment(131, marker + '\nFresh handoff');
const history = [feedback, spec, approval, comment(111, marker + '\nOld'), renewed, handoff];
for (const state of ['ready-for-approval', 'approved']) {
  const i = clone(issue); i.labels[1].name = 'factory:' + state; i.automatic_start_enabled = 'true'; i.runner_url = 'http://127.0.0.1:8081';
  const planned = check(history, i);
  for (const plan of planned) {
    assert.notEqual(plan.json.action, 'handoff', state + ': a second handoff is never posted');
    assert.ok(!String(plan.json.comment_body).startsWith(marker), state);
  }
}
// Handoffs from another user, edited, written by an App or not starting with the marker do not count.
for (const change of [c => c.user = {id: 99, type: 'User'}, c => c.user = {id: 42, type: 'Bot'},
  c => c.updated_at = time(140), c => c.performed_via_github_app = {id: 7}, c => c.body = 'quoted ' + marker]) {
  const forged = clone(handoff); change(forged);
  const i = clone(issue); i.labels[1].name = 'factory:approved'; i.automatic_start_enabled = 'true'; i.runner_url = 'http://127.0.0.1:8081';
  const planned = check([feedback, spec, approval, comment(111, marker + '\nOld'), renewed, forged], i);
  assert.equal(planned[0].json.action, 'handoff');
}
// The first approval is unchanged: one handoff when approving, none once it exists.
const first = clone(issue); first.labels[1].name = 'factory:ready-for-approval';
assert.ok(check(comments, first)[0].json.comment_body.startsWith(marker));
assert.ok(!String(check([...comments, comment(111, marker + '\nHandoff')], first)[0].json.comment_body || '').startsWith(marker));
""")

    def test_incomplete_comment_history_fails_closed(self):
        self.run_scenario(r'''
for(const response of [{statusCode:403},{body:{}},{body:Array(100).fill(spec)},
 {headers:{link:'<https://fixture.invalid>; rel="next"'}},{headers:{Link:'<https://fixture.invalid>; rel="next"'}}])assert.deepEqual(check(comments,issue,response),[]);
''')

    def test_one_active_task_exclusions_and_waiting_candidate_fairness(self):
        self.run_scenario(r'''
for(const n of [3,16,19]) {
 const i=clone(issue);i.number=n;
 for(const state of ['waiting-for-you','ready-for-approval']){i.labels[1].name='factory:'+state;assert.deepEqual(selected([i]),[]);}
}
const active=clone(issue);active.number=19;active.labels[1].name='factory:building';
assert.deepEqual(selected([active,issue]),[],'An excluded active task still blocks another task');
const active2=clone(active);active2.number=2;assert.throws(()=>selected([active,active2,issue]),/More than one/);
const other=clone(issue);other.number=2;other.created_at=time(2);
assert.deepEqual(selected([issue,other]).map(x=>x.json.number),[1,2],'An older unapproved Waiting Issue must not hide another approval');
const response=verify(()=>({all:()=>[{json:issue},{json:other}]}),{all:()=>[
 {json:{statusCode:200,body:[feedback,spec],headers:{}},pairedItem:{item:0}},
 {json:{statusCode:200,body:comments,headers:{}},pairedItem:{item:1}}]});
assert.equal(response[0].json.number,2);
''')


if __name__ == '__main__':
    unittest.main()
