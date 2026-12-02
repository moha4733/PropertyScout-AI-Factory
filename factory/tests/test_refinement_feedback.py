import json
import subprocess
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / 'workflows'


class RefinementFeedbackTests(unittest.TestCase):
    def run_scenario(self, scenario):
        workflow = json.loads((WORKFLOWS / 'refine-task.json').read_text())
        sources = {n['name']: n['parameters'].get('jsCode') for n in workflow['nodes']}
        start = json.loads((WORKFLOWS / 'start-task.json').read_text())
        verify = next(n['parameters']['jsCode'] for n in start['nodes']
                      if n['name'] == 'Verify current approval and choose one task')
        script = r'''
const assert=require('node:assert/strict');
const sources=SOURCES;
const select=new Function('$','$input',sources['Select Ideas Issues']);
const prepare=new Function('$','$input',sources['Prepare refinement revision']);
const prompt=new Function('$',sources['Build refinement prompt']);
const render=new Function('$','$json',sources['Validate and render specification']);
const approve=new Function('$','$input',APPROVE);
const user={id:42,type:'User'};
const clone=x=>JSON.parse(JSON.stringify(x));
const comment=(id,body)=>({id,body,user,created_at:`2026-01-01T00:01:${String(id%60).padStart(2,'0')}Z`,
 updated_at:`2026-01-01T00:01:${String(id%60).padStart(2,'0')}Z`});
const body='### Original request\nBuild a runner.\n\n### Acceptance criteria\n\n'+
 Array.from({length:11},(_,n)=>`${n+1}. Preserve requirement ${n+1} exactly.\n   Additional detail ${n+1}.`).join('\n\n')+
 '\n\n### Scope and exclusions\nNo merging.\n\nI personally reviewed and submitted this Issue; it was not submitted by an agent.';
const issue={number:24,id:24,state:'open',user,author_association:'OWNER',owner:'test',repo:'factory',
 product_owner_id:'42',model:'llama3.2:3b',body,created_at:'2026-01-01T00:00:00Z',
 labels:[{name:'keep-me'},{name:'factory:waiting-for-you'}]};
const feedback=comment(101,'factory feedback\nPreserve all eleven criteria. Use an atomic lock.');
function run(cs=[feedback],i=issue,extra={}) {
 return prepare(()=>({all:()=>[{json:i}]}),{all:()=>[{json:{statusCode:200,body:cs,headers:{},...extra},pairedItem:{item:0}}]});
}
function build(plan) {return prompt(()=>({item:{json:plan}})).json;}
function draft(b) {return {title:'Runner',user_benefit:'Automate approved work',scope:['Runner only'],
 exclusions:['No merging'],assumptions:[],dependencies:[],edge_cases:[],open_questions:[],
 acceptance_criteria:b.issue.original_criteria.map(x=>({id:x.id,verification_method:'Automated behavioral check for '+x.id}))};}
function output(b,d=draft(b)) {return render(()=>({item:{json:b}}),{response:JSON.stringify(d)}).json;}
SCENARIO
'''.replace('SOURCES', json.dumps(sources)).replace('APPROVE', json.dumps(verify)).replace('SCENARIO', scenario)
        result = subprocess.run(['node', '-e', script], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_waiting_and_ready_discovery_requires_a_new_explicit_owner_command(self):
        self.run_scenario(r'''
for(const state of ['waiting-for-you','ready-for-approval']) {
 const i=clone(issue);i.labels[1].name='factory:'+state;
 const config={...i,excluded_issue_numbers:'3,16,19'};
 const rows=select(()=>({first:()=>({json:config})}),{all:()=>[{json:i}]});
 assert.equal(rows.length,1);
 assert.deepEqual(run([],i),[]);
 assert.deepEqual(run([comment(102,'Please revise the draft')],i),[]);
 const p=run([feedback],i)[0].json;
 assert.deepEqual(p.refining_labels,['keep-me','factory:refining']);
 assert.deepEqual(p.feedback_ids,[101]);
}
for(const state of ['approved','refining','building','your-qa','done','stuck']) {
 const i=clone(issue);i.labels[1].name='factory:'+state;
 assert.deepEqual(select(()=>({first:()=>({json:{...i,excluded_issue_numbers:''}})}),{all:()=>[{json:i}]}),[]);
}
for(const suffix of ['\ntext',' text','\r\ntext'])assert.equal(run([comment(102,'factory feedback'+suffix)]).length,1);
for(const text of ['factory feedback','factory feedback\n','prefix factory feedback text','factory feedbackish text'])assert.deepEqual(run([comment(102,text)]),[]);
''')

    def test_wrong_identity_bots_apps_and_edited_feedback_are_ignored(self):
        self.run_scenario(r'''
for(const change of [c=>c.user={id:99,type:'User'},c=>c.user={id:42,type:'Bot'},
 c=>c.performed_via_github_app={id:7},c=>c.updated_at='2026-01-01T00:02:00Z',
 c=>c.id='101',c=>c.created_at=c.updated_at='not-a-date']) {
 const c=clone(feedback);change(c);assert.deepEqual(run([c]),[]);
}
const bad=clone(issue);bad.product_owner_id='';assert.throws(()=>run([feedback],bad),/Product Owner/);
''')

    def test_receipt_consumes_each_comment_once_including_failed_attempts(self):
        self.run_scenario(r'''
const p=run()[0].json,receipt=comment(103,p.receipt_body);
assert.ok(receipt.body.includes('<!-- basic-a:feedback:101 -->'));
assert.deepEqual(run([feedback,receipt]),[],'No second generation, even without a specification after failure');
const later=comment(104,'factory feedback Additional clarification');
const p2=run([feedback,receipt,later])[0].json;
assert.deepEqual(p2.feedback_ids,[104]);
assert.ok(p2.feedback_text.includes('atomic lock'));
assert.ok(p2.feedback_text.includes('Additional clarification'));
const forged=clone(receipt);forged.user={id:99,type:'User'};
assert.equal(run([feedback,forged]).length,1,'Another actor cannot forge a receipt');
const p3=run([feedback,later])[0].json;
assert.deepEqual(p3.feedback_ids,[101,104],'One revision incorporates and receipts all new feedback');
''')

    def test_comment_history_and_input_bounds_fail_closed_without_truncation(self):
        self.run_scenario(r'''
for(const extra of [{statusCode:403},{headers:{link:'<https://example.test>; rel="next"'}},
 {headers:{Link:'<https://example.test>; rel="next"'}},{body:Array(100).fill(feedback)},{body:{}}]) {
 assert.throws(()=>run([feedback],issue,extra),/Incomplete/);
}
for(const text of ['', '### Acceptance criteria\n_No response_',
 '### Acceptance criteria\nIntro without a list.\n1. Test.', 'x'.repeat(12001)]) {
 const i=clone(issue);i.body=text;assert.throws(()=>run([feedback],i));
}
assert.throws(()=>run([comment(105,'factory feedback '+ 'x'.repeat(8001))]),/never truncate/);
''')

    def test_original_requirements_and_all_eleven_criteria_are_preserved_verbatim(self):
        self.run_scenario(r'''
const p=run()[0].json,b=build(p),out=output(b);
assert.equal(p.original_criteria.length,11);
assert.ok(b.prompt.includes(body));assert.ok(b.prompt.includes('Use an atomic lock.'));
assert.ok(out.body.includes(body),'Complete original Issue body is copied verbatim');
for(const c of p.original_criteria)assert.ok(out.body.includes(c.original));
assert.ok(out.body.includes('**AC-11**'));
assert.ok(out.body.startsWith('<!-- basic-a:spec -->'));
assert.deepEqual(out.labels,['keep-me','factory:ready-for-approval']);
const d=draft(b);d.open_questions=['One genuine blocker'];
assert.deepEqual(output(b,d).labels,['keep-me','factory:waiting-for-you']);
// Ordered and bulleted requirements, continuation text, and CRLF are retained.
for(const section of ['- First\n  continuation\n- Second','1) First\r\n2) Second']) {
 const i=clone(issue);i.body='## Acceptance criteria\n'+section+'\n## Exclusions\nNone';
 const plan=run([feedback],i)[0].json;assert.equal(plan.original_criteria.length,2);
 assert.ok(output(build(plan)).body.includes(i.body));
}
''')

    def test_incomplete_or_duplicate_mapping_and_malformed_drafts_are_rejected(self):
        self.run_scenario(r'''
const b=build(run()[0].json);
for(const change of [d=>d.acceptance_criteria.pop(),d=>d.acceptance_criteria.push(d.acceptance_criteria[0]),
 d=>d.acceptance_criteria[1].id='AC-01',d=>d.acceptance_criteria[1].id='AC-99',
 d=>d.acceptance_criteria[1].verification_method='',d=>delete d.exclusions,
 d=>delete d.open_questions,d=>d.scope=[],d=>d.title='']) {
 const d=draft(b);change(d);assert.throws(()=>output(b,d));
}
assert.throws(()=>render(()=>({item:{json:b}}),{response:'broken JSON'}),/no specification published/);
''')

    def test_invalid_attempt_is_not_approvable_and_each_valid_revision_needs_fresh_approval(self):
        self.run_scenario(r'''
const b=build(run()[0].json),spec=comment(110,output(b).body);
const old=comment(100,'<!-- basic-a:spec -->\nOlder draft');
const oldApproval=comment(109,'factory approve 100');
const check=(i,cs)=>approve(()=>({all:()=>[{json:i}]}),{all:()=>[{json:{statusCode:200,body:cs,headers:{}}}]});
const i=clone(issue);i.labels=[{name:'factory:ready-for-approval'}];
assert.deepEqual(check(i,[feedback,old,oldApproval,spec]),[],'Prior approval cannot approve a revision');
assert.equal(check(i,[feedback,old,spec,comment(111,'factory approve 110')])[0].json.action,'approve');
// Invalid model output never produces a spec, and the claimed Issue remains Refining.
i.labels=[{name:'factory:refining'}];
const selected=select(()=>({first:()=>({json:{...i,excluded_issue_numbers:''}})}),{all:()=>[{json:i}]});
assert.deepEqual(selected,[]);
const start=JSON.parse(START);
const choose=new Function('$','$input',start);
assert.deepEqual(choose(()=>({first:()=>({json:{owner:'test',repo:'factory',product_owner_id:'42'}})}),
 {all:()=>[{json:i}]}),[],'Start Task never selects an invalid attempt in Refining');
'''.replace('START', json.dumps(json.dumps(next(n['parameters']['jsCode'] for n in json.loads(
            (WORKFLOWS / 'start-task.json').read_text())['nodes'] if n['name'] == 'Select candidates')))))

    def test_claim_rechecks_issue_state_and_fails_closed_on_concurrent_changes(self):
        self.run_scenario(r'''
const verify=new Function('$','$input',sources['Verify current refinement state']);
const plan=run()[0].json;
const check=c=>verify(()=>({first:()=>({json:plan})}),{all:()=>[{json:{statusCode:200,body:c}}]});
assert.equal(check(issue).length,1);
for(const change of [i=>i.labels=[{name:'factory:approved'}],i=>i.labels=[{name:'factory:building'}],
 i=>i.labels.push({name:'new-label'}),i=>i.body+='changed',i=>i.updated_at='changed',
 i=>i.state='closed',i=>i.number=25]) {
 const i=clone(issue);change(i);assert.deepEqual(check(i),[],'Concurrent changes must not be overwritten');
}
assert.throws(()=>verify(()=>({first:()=>({json:plan})}),{all:()=>[{json:{statusCode:403}}]}),/Cannot recheck/);
''')

    def test_multi_issue_pairing_and_claim_receipt_generation_order(self):
        self.run_scenario(r'''
const a=clone(issue),b=clone(issue);b.number=25;
const rows=prepare(()=>({all:()=>[{json:a},{json:b}]}),{all:()=>[
 {json:{statusCode:200,body:[],headers:{}},pairedItem:{item:0}},
 {json:{statusCode:200,body:[feedback],headers:{}},pairedItem:{item:1}}]});
assert.equal(rows[0].json.number,25);assert.deepEqual(rows[0].pairedItem,{item:1});
''')
        workflow = json.loads((WORKFLOWS / 'refine-task.json').read_text())
        chain = workflow['connections']
        self.assertEqual(chain['Claim for refinement']['main'][0][0]['node'], 'Record refinement request')
        self.assertEqual(chain['Record refinement request']['main'][0][0]['node'], 'Build refinement prompt')
        self.assertNotIn('Remove Ideas label', chain)
        claim = next(n for n in workflow['nodes'] if n['name'] == 'Claim for refinement')
        self.assertEqual(claim['parameters']['method'], 'PUT')


if __name__ == '__main__':
    unittest.main()
