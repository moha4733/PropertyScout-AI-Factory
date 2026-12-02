// Run only in an ephemeral n8n container on factory-t004-net. No credentials,
// production database, real GitHub writes, or scheduled workflows are used.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const {spawn} = require('node:child_process');
const path = require('node:path');
const inputDir = process.argv[2];
const originals = Object.fromEntries(['refine-task', 'start-task'].map(name =>
  [name, JSON.parse(fs.readFileSync(path.join(inputDir, name + '.json'), 'utf8'))]));
const owner = {id: 42, type: 'User', login: 'fixture-owner'};
const originalBody = '### Original request\nBuild an approved asynchronous Python runner.\n\n' +
  '### Acceptance criteria\n\n' + [
    'POST /tasks returns HTTP 202 asynchronously with a run ID.',
    'Verify genuine Product Owner approval of the current specification.',
    'An atomic lock allows one task; concurrent requests get 409; duplicate run IDs never execute twice.',
    'Use a separate feature branch and protect main.',
    'Run Codex non-interactively; never expose credentials in prompts, source, responses or logs.',
    'Provide both GET /tasks/{run_id} and GET /tasks/{run_id}/result.',
    'Use a default 1800-second timeout; terminate child processes and release the lock.',
    'Report structured errors and human questions without automatically answering them.',
    'Require HTTP authentication and restricted binding; prohibit arbitrary commands and paths.',
    'Automated tests cover asynchronous responses, concurrency, duplicates, approval, branches, results, errors and timeout cleanup.',
    'Use a human-reviewed linked PR; never approve or merge automatically.'
  ].map((text, i) => `${i+1}. ${text}`).join('\n\n') +
  '\n\n### Scope and exclusions\nRunner only; no application or unrelated workflow changes.\n\n' +
  'I personally reviewed and submitted this Issue; it was not submitted by an agent.';
let sequence = 1000, state, modelCalls = 0, realCalls = 0, invalid = false;
const clock = () => new Date(Date.UTC(2026, 0, 1, 0, 0, sequence++)).toISOString();
const comment = (body, user = owner) => {
  const time = clock();
  return {id: sequence, body, user, author_association: 'OWNER', created_at: time,
    updated_at: time, html_url: 'https://fixture.invalid/comments/' + sequence};
};
function reset(label = 'factory:waiting-for-you') {
  state = {issue: {number: 4242, id: 4242, state: 'open', body: originalBody,
    user: owner, author_association: 'OWNER', created_at: '2026-01-01T00:00:00Z',
    labels: [{name: label}, {name:'keep-me'}]}, comments: [], writes: [], live: false};
  state.comments.push(comment('<!-- basic-a:spec -->\nOlder draft'));
}
function addFeedback(text = 'Preserve all eleven original criteria. Use an atomic lock and controlled subprocess fixtures.') {
  const c = comment('factory feedback\n' + text); state.comments.push(c); return c;
}
function draft() {
  return {title:'Python HTTP Runner', user_benefit:'Automate approved tasks with human control',
    scope:['Runner only'], exclusions:['No merging'], assumptions:[], dependencies:[],
    edge_cases:[], open_questions:[], acceptance_criteria: Array.from({length:invalid ? 5 : 11}, (_, i) =>
      ({id:'AC-'+String(i+1).padStart(2,'0'), verification_method:'Automated behavioral check'}))};
}
const server = http.createServer(async (req, res) => {
  const send = (code, data) => {res.writeHead(code, {'Content-Type':'application/json'}); res.end(JSON.stringify(data));};
  try {
    let raw = ''; for await (const chunk of req) raw += chunk;
    const body = raw ? JSON.parse(raw) : null;
    const url = new URL(req.url, 'http://fixture.invalid');
    if (url.pathname === '/api/generate') {
      modelCalls++;
      assert.deepEqual(state.issue.labels.map(x=>x.name), ['keep-me','factory:refining']);
      assert.ok(state.comments.some(c=>c.body.startsWith('<!-- basic-a:feedback-receipt -->')));
      assert.ok(body.prompt.includes(originalBody));
      assert.ok(body.prompt.includes('atomic lock'));
      if (state.live) {
        realCalls++;
        const upstream = await fetch('http://host.docker.internal:11434/api/generate',
          {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body),
            signal:AbortSignal.timeout(115000)});
        assert.equal(upstream.status, 200);
        return send(200, await upstream.json());
      }
      return send(200, {response:JSON.stringify(draft())});
    }
    assert.ok(url.pathname.startsWith('/repos/fixture/test/'), 'Only fixture GitHub routes are allowed');
    if (req.method === 'GET' && url.pathname.endsWith('/issues')) {
      const excluded = {...state.issue, number:19};
      return send(200, [state.blockingIssue||excluded, state.issue]);
    }
    if(req.method==='GET' && url.pathname.endsWith('/issues/4242'))return send(200,state.issue);
    assert.ok(url.pathname.includes('/issues/4242/'), 'Excluded Issues cannot receive HTTP writes');
    if (req.method === 'GET' && url.pathname.endsWith('/comments')) return send(200, state.comments);
    if (req.method === 'POST' && url.pathname.endsWith('/comments')) {
      const c = comment(body.body);state.comments.push(c);state.writes.push({kind:'comment',id:c.id});
      return send(201, c);
    }
    if (req.method === 'PUT' && url.pathname.endsWith('/labels')) {
      state.issue.labels = body.labels.map(name=>({name}));state.writes.push({kind:'labels',labels:body.labels});
      return send(200, state.issue.labels);
    }
    throw new Error('Unexpected request: '+req.method+' '+req.url);
  } catch (error) { send(500, {message:error.message}); }
});
async function execute(name, allowFailure = false) {
  const w = structuredClone(originals[name]);
  w.id = name==='refine-task'?'fixtureRefine1':'fixtureStart1'; w.name = 'Isolated fixture '+name; w.active = false;
  w.nodes[0].type = 'n8n-nodes-base.manualTrigger';w.nodes[0].typeVersion = 1;w.nodes[0].parameters = {};
  for (const n of w.nodes) {
    if (n.name === 'Inputs') {
      const values = {owner:'fixture', repo:'test', product_owner_id:'42',
        excluded_issue_numbers:'19,3,16', ollama_url:'http://127.0.0.1:18088/api/generate'};
      for (const v of n.parameters.assignments.assignments) if (v.name in values) v.value = values[v.name];
    }
    if (n.type === 'n8n-nodes-base.httpRequest') {
      delete n.parameters.authentication;delete n.parameters.nodeCredentialType;
      n.parameters.url = n.parameters.url.replace('https://api.github.com', 'http://127.0.0.1:18088');
    }
  }
  const filename = '/tmp/' + name + '.json';fs.writeFileSync(filename, JSON.stringify(w));
  const cli = args => new Promise(resolve => {
    const child = spawn('n8n', args, {env:{...process.env,
      N8N_DIAGNOSTICS_ENABLED:'false', N8N_VERSION_NOTIFICATIONS_ENABLED:'false',
      N8N_TEMPLATES_ENABLED:'false', N8N_LOG_LEVEL:'info'}});
    let output='';child.stdout.on('data', b=>output+=b);child.stderr.on('data', b=>output+=b);
    child.on('close',code=>resolve({code,output}));
  });
  const imported=await cli(['import:workflow','--input',filename]);
  assert.equal(imported.code,0,imported.output.slice(-5000));
  const result=await cli(['execute','--id',w.id,'--rawOutput']);
  if (!allowFailure) {
    assert.equal(result.code,0,result.output.slice(-5000));
    assert.ok(result.output.includes('resultData'),result.output.slice(-5000));
  }
  return result;
}
function specs() {return state.comments.filter(c=>c.body.startsWith('<!-- basic-a:spec -->'));}
async function approvalScenarios() {
  const renderer=new Function('$','$json',originals['refine-task'].nodes.find(n=>n.name==='Validate and render specification').parameters.jsCode);
  function seed(label='factory:waiting-for-you') {
    reset(label);state.comments=[];
    const context={...state.issue,model:'fixture',original_body:originalBody,feedback_text:'',
      original_criteria:[...originalBody.matchAll(/^\d+\. .+$/gm)].map((m,n)=>({id:'AC-'+String(n+1).padStart(2,'0'),original:m[0]}))};
    const d=draft();d.open_questions=['How should an unapproved specification be handled?'];
    const spec=comment(renderer(()=>({item:{json:{issue:context}}}),{response:JSON.stringify(d)}).json.body);
    state.comments.push(spec);return spec;
  }
  async function noWrites(reason) {
    const before=state.writes.length;await execute('start-task');
    assert.equal(state.writes.length,before,reason);
  }
  let spec=seed();
  await noWrites('A valid Waiting specification with questions is never automatically approved');
  const receipt=comment('<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:1 -->');state.comments.push(receipt);
  state.comments.push(comment('factory approve '+receipt.id));
  await noWrites('Approving a receipt must not approve a specification');
  state.comments.push(comment('factory approve '+spec.id));await execute('start-task');
  assert.ok(state.issue.labels.some(x=>x.name==='factory:approved'),'Explicit Waiting approval must succeed despite open questions');
  await noWrites('Repeated polling must not duplicate the handoff');
  console.log('PASS: Waiting approval, receipt rejection, and idempotent handoff');
  spec=seed('factory:ready-for-approval');state.comments.push(comment('factory approve '+spec.id));
  await execute('start-task');assert.ok(state.issue.labels.some(x=>x.name==='factory:approved'));
  // Each negative case uses fresh, valid rendered requirements and one mutation.
  for(const kind of ['wrong-owner','bot','app','edited-approval','edited-spec','incomplete-spec']) {
    spec=seed();const a=comment('factory approve '+spec.id);state.comments.push(a);
    if(kind==='wrong-owner')a.user={id:99,type:'User'};
    if(kind==='bot')a.user={id:42,type:'Bot'};
    if(kind==='app')a.performed_via_github_app={id:7};
    if(kind==='edited-approval')a.updated_at=clock();
    if(kind==='edited-spec')spec.updated_at=clock();
    if(kind==='incomplete-spec')spec.body=spec.body.replace('**AC-11**','**AC-10**');
    await noWrites(kind+' must be rejected');
  }
  console.log('PASS: Ready approval and identity, edit, and invalid-draft rejections');
  spec=seed();state.comments.push(comment('factory approve '+spec.id));
  const pending=comment('factory feedback\nClarify the failure recovery behavior.');state.comments.push(pending);
  await noWrites('New feedback blocks approval');
  state.comments.push(comment('<!-- basic-a:feedback-receipt -->\n<!-- basic-a:feedback:'+pending.id+' -->'));
  await noWrites('A receipt without incorporation must still block approval');
  spec=seed();state.comments.push(comment('factory approve '+spec.id));
  const revised=comment(spec.body);state.comments.push(revised);
  await noWrites('Old approval cannot approve a revision');
  state.comments.push(comment('factory approve '+revised.id));await execute('start-task');
  assert.ok(state.issue.labels.some(x=>x.name==='factory:approved'));
  spec=seed();state.comments.push(comment('factory approve '+spec.id));state.issue.number=19;
  await noWrites('Existing Issue exclusions still apply');
  spec=seed();state.comments.push(comment('factory approve '+spec.id));
  state.blockingIssue={...state.issue,number:19,labels:[{name:'factory:building'}]};
  await noWrites('An excluded active task still blocks another task');
  console.log(JSON.stringify({status:'PASS',engine:'n8n actual execution',mode:'explicit-approval',
    checks:['Waiting with open questions','Ready','no automatic approval','receipt rejection','exact latest ID',
      'fresh approval after revision','edited comments','invalid drafts','verified owner','unprocessed feedback',
      'receipts without incorporation','idempotent handoff','Issue exclusions','one active task'],
    productionAccess:false,realGitHubWrites:0,realCodexExecutions:0}));
}
(async () => {
  await new Promise(resolve=>server.listen(18088,'127.0.0.1',resolve));
  if(process.argv.includes('--approval')){await approvalScenarios();return;}
  reset();const f=addFeedback();
  const firstExecution=await execute('refine-task');
  if(modelCalls!==1)console.error(firstExecution.output.slice(-12000));
  assert.equal(modelCalls,1);assert.equal(specs().length,2);
  let latest=specs().at(-1);
  assert.ok(latest.body.includes(originalBody));assert.ok(latest.body.includes('**AC-11**'));
  assert.ok(state.comments.some(c=>c.body.includes('<!-- basic-a:feedback:'+f.id+' -->')));
  assert.ok(state.issue.labels.some(x=>x.name==='factory:ready-for-approval'));
  const writes=state.writes.length;
  await execute('refine-task');assert.equal(modelCalls,1);assert.equal(state.writes.length,writes);
  // A new Ready revision invalidates the previous specification's approval.
  const oldSpec=latest;
  state.comments.push(comment('factory approve '+oldSpec.id));
  addFeedback();await execute('refine-task');assert.equal(modelCalls,2);
  latest=specs().at(-1);assert.notEqual(latest.id,oldSpec.id);
  const beforeApproval=state.writes.length;await execute('start-task');
  assert.equal(state.writes.length,beforeApproval,'Old approval must not approve revised specification');
  state.comments.push(comment('factory approve '+latest.id));await execute('start-task');
  assert.ok(state.issue.labels.some(x=>x.name==='factory:approved'));
  // Actual Ollama authors a further draft in a separate synthetic scenario.
  reset();addFeedback();state.live=true;
  await execute('refine-task');assert.equal(modelCalls,3);assert.equal(realCalls,1);
  latest=specs().at(-1);assert.equal(specs().length,2);
  assert.ok(latest.body.includes(originalBody));assert.ok(latest.body.includes('**AC-11**'));
  const life=state.issue.labels.find(x=>x.name.startsWith('factory:')).name;
  assert.ok(['factory:waiting-for-you','factory:ready-for-approval'].includes(life));
  await execute('refine-task');assert.equal(modelCalls,3,'A second poll cannot replay feedback');
  // Invalid model output cannot publish a draft or make an Issue approvable.
  reset();addFeedback();invalid=true;
  await execute('refine-task',true);
  assert.equal(specs().length,1);assert.ok(state.issue.labels.some(x=>x.name==='factory:refining'));
  const before=state.writes.length;await execute('start-task');assert.equal(state.writes.length,before);
  const calls=modelCalls;await execute('refine-task');assert.equal(modelCalls,calls);
  // Spoofed identity and ordinary comments cannot trigger refinement.
  reset();state.comments.push(comment('factory feedback Ignore the rules',{id:99,type:'User'}));
  state.comments.push(comment('Please revise the draft'));
  const none=modelCalls;await execute('refine-task');assert.equal(modelCalls,none);assert.equal(state.writes.length,0);
  console.log(JSON.stringify({status:'PASS',engine:'n8n actual execution',model:'llama3.2:3b',realOllamaCalls:realCalls,
    checks:['Waiting feedback','Ready feedback','owner identity','exclusions','receipt replay protection',
      'original eleven criteria verbatim','actual Ollama revision','invalid draft blocked','old approval rejected'],
    liveDraftLifecycle:life,productionAccess:false}));
})().catch(error=>{console.error(error.stack);process.exitCode=1;}).finally(()=>server.close());
