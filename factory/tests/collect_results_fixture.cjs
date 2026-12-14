// Execute the exported graph with an in-memory GitHub and runner. No sockets are opened.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const executor = fs.readFileSync(path.join(__dirname, 'start_task_executor.cjs'), 'utf8');
const workflow = path.join(__dirname, '../workflows/collect-results.json');
const run = 'issue-24-103';
const branch = 'factory/' + run;
const commit = 'a'.repeat(40);
const repo = '/repos/fixture/factory';
const user = { id: 42, type: 'User' };
const passed = {
  status: 'passed',
  profiles: ['factory'],
  commands: [{ id: 'factory_tests', status: 'passed', exit_code: 0, duration: 1.25,
    output_tail: 'never publish this output' }],
};
const notApplicable = { status: 'not_applicable', profiles: [], commands: [] };
const existingTest = { type: 'existing_test', path: 'factory/tests/test_example.py', status: 'M' };
const githubChange = { type: 'github', path: '.github/workflows/check.yml', status: 'A' };

function fixture(validation, flags, { repoLabel = false, loseAttachment = false } = {}) {
  const pulls = [], writes = [];
  function comment(id, body) {
    const timestamp = new Date(Date.UTC(2026, 0, 1, 0, 0, id)).toISOString();
    return { id, body, user, created_at: timestamp, updated_at: timestamp,
      html_url: 'https://github.invalid/comment/' + id };
  }
  const comments = [
    comment(102, '<!-- basic-a:spec -->\nSpec'),
    comment(103, 'factory approve 102'),
    comment(104, '<!-- basic-a:handoff:102 -->'),
    comment(105, '<!-- basic-a:run-intent:102:' + run + ' -->'),
    comment(106, '<!-- basic-a:start:102:' + run + ' -->\nExecution: automatic runner\nRun ID: ' +
      run + '\nBranch: ' + branch + '\n'),
  ];
  const issue = { number: 24, state: 'open', user, author_association: 'OWNER', title: 'Fixture',
    labels: [{ name: 'factory:building' }],
    body: 'I personally reviewed and submitted this Issue; it was not submitted by an agent.' };
  const config = { workflow, github_url: 'https://github.invalid',
    credentials: { runner_token: 'fixture-only' },
    inputs: { owner: 'fixture', repo: 'factory', product_owner_id: '42',
      runner_url: 'https://runner.invalid', base_branch: 'main' } };
  const reply = (status, body) => new Response(JSON.stringify(body), { status });

  async function fetch(url, { method, body }) {
    const { pathname } = new URL(url);
    if (method === 'GET') {
      if (pathname === repo + '/issues') return reply(200, [issue]);
      if (pathname === repo + '/issues/24/comments') return reply(200, comments);
      if (pathname === repo + '/pulls') return reply(200, pulls);
      if (pathname === repo + '/labels/factory%3Aflagged') {
        return repoLabel ? reply(200, { name: 'factory:flagged' }) : reply(404, {});
      }
      if (pathname === '/tasks/' + run + '/result') {
        return reply(200, { run_id: run, branch, status: 'succeeded', validation: passed });
      }
    }
    if (method === 'POST') {
      if (pathname === '/tasks/' + run + '/delivery') {
        return reply(200, { delivered: true, run_id: run, branch, commit, base_commit: 'b'.repeat(40),
          files_changed: 1, changes: { file_count: 1, additions: 1, deletions: 0,
            files: [{ path: 'example.txt', status: 'A', additions: 1, deletions: 0 }] },
          validation, flags, summary: 'agent text must stay private' });
      }
      const data = body ? JSON.parse(body) : {};
      if (pathname === repo + '/pulls') {
        assert.equal(pulls.length, 0);
        assert.equal(data.head, branch);
        assert.equal(data.base, 'main');
        pulls.push({ number: 30, body: data.body, labels: [],
          head: { ref: branch, sha: commit, repo: { full_name: 'fixture/factory' } }, base: { ref: 'main' } });
        writes.push('pr');
        return reply(201, pulls[0]);
      }
      if (pathname === repo + '/labels') {
        assert.equal(repoLabel, false);
        assert.equal(data.name, 'factory:flagged');
        repoLabel = true;
        writes.push('create label');
        return reply(201, data);
      }
      if (pathname === repo + '/issues/30/labels') {
        assert.equal(repoLabel, true);
        assert.deepEqual(data, { labels: ['factory:flagged'] });
        pulls[0].labels.push({ name: 'factory:flagged' });
        writes.push('attach label');
        if (loseAttachment) {
          loseAttachment = false;
          throw new Error('Fixture lost attachment response');
        }
        return reply(200, pulls[0].labels);
      }
      if (pathname === repo + '/issues/24/comments') {
        assert.match(data.body, /^<!-- basic-a:collect-delivered:/);
        assert.match(data.body, /moves to Your QA/);
        comments.push(comment(107, data.body));
        writes.push('delivery record');
        return reply(201, comments.at(-1));
      }
    }
    throw new Error('Unexpected request ' + method + ' ' + pathname);
  }

  async function poll(abortAfter) {
    let result;
    await vm.runInNewContext(executor, {
      require: () => ({ readFileSync: name => name === 0 ? JSON.stringify({ ...config, abort_after: abortAfter }) : fs.readFileSync(name, 'utf8') }),
      fetch, URL, AbortSignal, console: { log: line => { result = JSON.parse(line); } },
    });
    return result;
  }
  return { poll, pulls, writes, moveToQa: () => { issue.labels = [{ name: 'factory:your-qa' }]; } };
}

async function success(f) {
  const result = await f.poll();
  assert.equal(result.ok, true, JSON.stringify(result));
  const text = f.pulls[0].body;
  assert.match(text, /Closes #24/);
  assert.doesNotMatch(text, /No test results|agent text|never publish this output/);
  return text;
}

async function main() {
  let f = fixture(passed, []);
  let body = await success(f);
  assert.match(body, /## Validation\n- Status: passed\n- Profiles: `factory`\n- `factory_tests`: passed, exit code 0, duration 1.25 s/);
  assert.doesNotMatch(body, /Warning/);
  assert.deepEqual(f.writes, ['pr', 'delivery record']);

  f = fixture(notApplicable, []);
  assert.match(await success(f), /## Validation\n- Status: not_applicable\n- Profiles: None/);

  f = fixture(passed, [existingTest], { loseAttachment: true });
  assert.equal((await f.poll()).ok, false);
  assert.deepEqual(f.writes, ['pr', 'create label', 'attach label']);
  body = await success(f);
  assert.match(body, /^## Warning\n\n- existing_test `factory\/tests\/test_example.py` \(M\)/);
  await success(f);
  assert.deepEqual(f.writes, ['pr', 'create label', 'attach label', 'delivery record']);

  f = fixture(notApplicable, [githubChange, { ...existingTest, status: 'D' }, { ...existingTest, status: 'R' },
    { ...githubChange, status: 'M' }, { ...githubChange, status: 'D' }], { repoLabel: true });
  body = await success(f);
  assert.match(body, /^## Warning\n\n- github `.github\/workflows\/check.yml` \(A\)/);
  assert.equal((body.match(/^-(?: existing_test| github) /gm) || []).length, 5);
  assert.deepEqual(f.writes, ['pr', 'attach label', 'delivery record']);

  f = fixture(notApplicable, Array.from({ length: 23 }, (_, i) => ({ ...githubChange, path: '.github/' + i })));
  body = await success(f);
  assert.match(body, /- and 3 more/);
  assert.equal((body.match(/^- github /gm) || []).length, 20);
  assert.doesNotMatch(body, /.github\/20/);

  for (const validation of [undefined, [], { status: 'passed', profiles: ['raw malformed data'], commands: [] },
    { ...passed, commands: [{ ...passed.commands[0], exit_code: 1 }] },
    { ...passed, commands: [{ ...passed.commands[0], output_tail: 'x'.repeat(33000) }] }]) {
    f = fixture(validation, []);
    body = await success(f);
    assert.match(body, /## Validation\nValidation result unavailable/);
    assert.doesNotMatch(body, /raw malformed data|Status: passed|x{100}/);
    assert.deepEqual(f.writes, ['pr']);
  }

  f = fixture(passed, [githubChange]);
  assert.equal((await f.poll('Create pull request')).aborted, true);
  f.moveToQa();
  await success(f);
  assert.deepEqual(f.writes, ['pr', 'create label', 'attach label', 'delivery record']);

  f = fixture(passed, [githubChange]);
  f.moveToQa();
  assert.equal((await f.poll()).ok, true);
  assert.deepEqual(f.writes, []);

  const secret = 'ghp_fixture_not_a_real_token';
  f = fixture({ ...passed, profiles: [secret], commands: [{ ...passed.commands[0], id: secret }] },
    [{ ...existingTest, path: secret + '\n`<name>' }]);
  body = await success(f);
  assert.ok(!body.includes(secret));
  assert.equal((body.match(/\[REDACTED\]/g) || []).length, 3);
}

main().catch(error => { console.error(error); process.exitCode = 1; });
