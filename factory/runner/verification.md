# Issue #24 implementation verification

Implementation run: `issue-24-run-1`, branch `issue-24`, base main `28235ab5a43ea56a3d34de7341375167d3b2f95a`.

Before implementation, read-only GitHub verification confirmed:

- Latest valid, unedited specification: [7342573465](https://github.com/moha4733/PropertyScout-AI-Factory/issues/24#issuecomment-7342573465), including all eleven original criteria and authoritative feedback.
- Current explicit human Product Owner approval: [7343332674](https://github.com/moha4733/PropertyScout-AI-Factory/issues/24#issuecomment-7343332674), account ID `201289042`, unedited and not withdrawn.
- Factory handoff: [7343348076](https://github.com/moha4733/PropertyScout-AI-Factory/issues/24#issuecomment-7343348076).
- Human start command: [7343401944](https://github.com/moha4733/PropertyScout-AI-Factory/issues/24#issuecomment-7343401944).
- Factory start record: [7343443294](https://github.com/moha4733/PropertyScout-AI-Factory/issues/24#issuecomment-7343443294), matching the approved specification, run ID and branch. Issue state was Building.

## Observed checks

PASS: **54 tests: 40 existing factory tests and 14 runner tests**, including their boundary/security subcases. The new tests start the real HTTP service, a synthetic GitHub HTTP dependency, real temporary Git repositories/worktrees, and controlled Python subprocesses. No AI tokens or real GitHub writes are used.

```sh
python3 -m unittest discover -s factory/tests -v
python3 -m unittest discover -s factory/runner/tests -v
python3 -m factory.runner --help
```

The host sandbox initially blocked loopback listeners, so the HTTP integration suite was run with the approved host permission. Review found that a detached (`setsid`) or reparented child could survive after the Codex leader exited, allowing overlapping tasks. This was reproduced: with the previous implementation the leader-exits-first regression test fails because the child is still alive. The corrected `processes.py` supervisor passes it, and also handles descendants forked during cleanup. Cleanup is verified before the next task is admitted; if it cannot be verified the run fails with `cleanup_failed` and the runner refuses further tasks (503) until an operator recovers it. Additional regression tests cover same-second approval withdrawal with a higher comment ID (403, no launch), unverifiable cleanup, and lease/database release after constructor failure. No failing, skipped, or mocked-away required cleanup check is counted as passing.

| Criterion | Implemented behavior | Verification evidence |
| --- | --- | --- |
| AC-01 | Validate request/approval and return 202 before Codex finishes. | `test_async_status_result_and_branch_isolation`: 202 in under 0.5 s with a 0.8 s controlled execution; status available while active. |
| AC-02 | Require an owner-created human Issue and current genuine approval; reject client approval flags and invalid evidence. | `test_owner_approval_security_and_incomplete_evidence_fail_closed`, `test_valid_open_questions_can_be_explicitly_approved_and_exclusions_hold`, `test_withdrawal_between_admission_and_spawn_does_not_launch`. Invalid/withdrawn approval returns 403 at admission with zero launches; approval is rechecked before spawn. |
| AC-03 | Atomic single active task and durable run-ID idempotency. | `test_atomic_concurrency_duplicate_ids_and_durable_idempotency`: simultaneous requests give one 202/one 409, duplicate requests launch once across restart, changed request with the same ID gets 409. |
| AC-04 | Every execution gets its own branch/worktree from main; protect the source/base. | `test_async_status_result_and_branch_isolation`: feature changes retained, main ref/files unchanged, ordinary checkout of main rejected. `test_branch_violation_fails_closed_and_blocks_further_execution`: altered task branch detected and further execution blocked. |
| AC-05 | Non-interactive Codex subprocess, fixed safe arguments, isolated environment, private temporary output and sanitized retained results. | Fixture inspects actual argv/env/stdin; no HTTP/GitHub credentials in child env or prompt, explicit sandbox/never-approval/empty shell inheritance; stdout/stderr discarded and injected secret output redacted. Installed Codex 0.172.0 help confirms flags. |
| AC-06 | Authenticated status and result endpoints with branch, base commit, exit status, sanitized results/errors. | Actual HTTP GET checks in async, failure, timeout, questions, and restart tests; metadata checked against OpenAPI required fields and states. |
| AC-07 | Default 1800-second deadline; terminate Codex and descendants and release the lock after successful cleanup. | `test_timeout_kills_separate_session_children_and_releases_execution_lock`: default checked; a 0.7 s test deadline kills a TERM-resistant separately-sessioned child, records timeout, then accepts/completes the next task. |
| AC-08 | Structured invalid-request, missing-Codex, approval, subprocess, malformed-result and interruption outcomes; human questions stop. | Input/security/failure/interruption test groups cover actual HTTP statuses, missing executable, exit 7, malformed/oversized model output, graceful shutdown, simulated crash persistence and `waiting_for_human` without automatic response or retry. |
| AC-09 | Bearer authentication, loopback-only service, strict request allowlist and fixed server-owned paths/commands. | `test_auth_input_and_path_validation_never_launches`: missing/wrong auth, commands/paths/branches/approval flags, malformed/oversized JSON, unsafe IDs, unsupported methods; wildcard binding and second runner on the same repository rejected. |
| AC-10 | Automated behavior coverage using controlled subprocess fixtures. | All 14 runner tests pass alongside all 40 pre-existing factory tests. No real model execution is used. |
| AC-11 | Non-draft delivery PR targets main and closes Issue #24; human review/merge remain required. | Delivery PR metadata/body verification, branch `issue-24`, `Closes #24`. Runner has no GitHub write method, approval endpoint, merge operation or automatic PR creation. Human review and merge remain pending. |

Authoritative feedback is implemented: unapproved or withdrawn specifications receive **HTTP 403**, no Codex starts, the execution lock is atomic, duplicate IDs do not execute twice, the normal deadline stays 1800 seconds, and all eleven original criteria are preserved when admitting a specification. An explicit valid human approval remains authoritative even if the draft repeats an answered open question.

## Scope and preservation

All implementation, contract, tests and documentation are under `factory/runner/`. There is no diff under `application/` or `factory/workflows/`. No n8n workflow import, credential change, container restart, isolated resource mutation, approval or merge operation was performed.

Read-only production fingerprints before/after testing match: 20 workflow definitions (`3b950951dcbacc7d8b0d3102f1f34229511fc3886ecae61cc3cb1fd9fb87dc90`) and seven encrypted credential records (`9258d83645bb4f0a5e4c6381425f1d0ddb4943d3721e70646a815a9dcee3565a`).

The original uncommitted evidence files remain unedited and are excluded from this delivery:

- `factory/docs/evidence/basic-a-runtime-2026-11-26.json`: `9c496d210277c78f476f7787bb8c5a79d8198c6e0e4670851e1c1fb3222bf847`.
- `factory/docs/evidence/main-integration-2026-11-26.json`: `ac7f83a7f561591c16538e5facbb8cafeea09238b8dd0d015f59e9dc0f4ed453`.

The Postman CLI status check failed locally with `SecItemCopyMatching failed -50`; no Postman setup or external workspace was introduced. The passing verification uses the Python HTTP/subprocess fixture suite instead.

## Practical limits

Process supervision is a fail-closed census, **not a security containment boundary**. It supports macOS and Linux only (other platforms fail closed), and sees only processes owned by the runner's own user. A descendant is attributed through birth identity, ancestry or an inherited non-secret environment marker; a descendant that clears its environment *and* is reparented before being observed, or any unreadable/unattributed new process, is never killed and instead makes cleanup unverifiable, so admission stays closed. Cleanup can still miss a process that exits and is replaced between census scans only in the sense that it cannot be proven; PID reuse is guarded by birth time. Verified on macOS (Darwin) only; the Linux `/proc` path was not exercised here.

The runner is not deployed by this PR. No authenticated live Codex/model run or live runner GitHub-credential check was performed. Dedicated runtime credentials and the documented unprivileged OS account are deployment prerequisites. No existing host credentials are copied. Complete GitHub histories are bounded consistently with Basic A; incomplete/unavailable evidence denies execution. Crash recovery intentionally requires human inspection rather than automatically retrying uncertain work. Collect Results, automated PR creation, broader Basic B orchestration, and Advanced features are outside this task.

CLI/auth/environment choices follow the official [non-interactive Codex documentation](https://developers.openai.com/codex/noninteractive/) and [configuration reference](https://developers.openai.com/codex/config-reference/), plus the installed executable's help. API credentials are supplied only to the client invocation, not agent shell environments.

# Issue #32 implementation verification

Implementation run: `issue-32-run-1`, branch `issue-32`, base main `0aa38715c6a9f727f916dc0c30883caf245a0e12`. Verified before implementation (read-only): specification [7536122180](https://github.com/moha4733/PropertyScout-AI-Factory/issues/32#issuecomment-7536122180) incorporating feedback 7536055925, approval 7536156846, handoff 7536195571, start command 7536213259 and start record 7536234054; all owner ID `201289042`, unedited, not withdrawn; Issue in Building. Implemented manually with Claude Code.

## Observed checks

| Suite | Result |
| --- | --- |
| `python3 -m unittest discover -s factory/tests` | 83 passed (64 before this change) |
| `python3 -m unittest discover -s factory/runner/tests` | 39 passed (25 before this change) |
| Real n8n 2.45.7: `real_n8n_agent_questions`, `real_n8n_start_task`, `real_n8n_collect_results` | 31 passed; the 8 question scenarios were rerun on the final workflows and passed |
| Installed `codex-cli 0.172.0` through the runner, local fake model provider | Question, session capture, resume of the same session with the answer, unchanged sandbox and approval policy, session removed |

No AI tokens, real GitHub writes by the factory, production n8n changes or deployment were involved.

**Flakiness observed on this host.** The process census sometimes reports `cleanup_failed` (`CleanupUnverified`) when unrelated processes appear. It also occurs on unchanged `main`: instrumented `test_runner` runs failed 3 of 8 on `main` and 2 of 8 on this branch, with the same cause. Existing tests are unchanged in this respect, so a full run can fail intermittently. The new scenarios rerun from a fresh fixture for that condition only.

## Acceptance criteria

`C` = `runner/tests/test_continuation.py`, `Q` = `tests/test_agent_questions.py`.

| AC | Evidence |
| --- | --- |
| 01 | Q `..._question_is_published_once_sanitized_and_the_issue_waits`; C `..._persisted_sanitized_with_a_stable_identifier` |
| 02 | Q publication, `..._overlapping_and_interrupted_collection_publishes_once`, `..._concurrent_collection_publishes_once`, `..._hostile_question_text...`; C publication claim |
| 03 | C and Q `..._unauthorized_edited_stale_and_mismatched...`; Q `..._answer_edited_after_approval...`; C 401 |
| 04 | Same tests (wrong run, wrong question, answer before the question); C several question cycles |
| 05 | Q `..._verified_answer_resumes...`, `..._automatic_execution_disabled_never_continues` |
| 06 | C `..._same_session_branch_and_worktree` (also across a restart), `..._lost_context_and_moved_base_never_launch` |
| 07 | C `..._first_valid_answer_wins...`; Q lost responses, interrupted executions |
| 08 | C `..._reserves_the_single_development_slot_across_restarts`; Q `..._reserves_the_only_development_slot` |
| 09 | C and Q failed, timed-out and interrupted continuations; Q temporary connectivity, withdrawal, superseded specification |
| 10 | Q verified answer: one PR, accepted by the unchanged Track Pull Requests nodes |
| 11 | C and Q environment, prompt, comment and result checks; `credential_persisted` |
| 12 | The suites above |

## Not verified

A live model run, execution of agent shell commands inside a persisted session, Linux, and any deployed or production n8n run.

## Independent validation verification

The runner profile table and operating limits are documented in README.md. The API schema describes the validation record, error codes, delivery gate, and advisory flags.

| Check in this worktree | Result |
| --- | --- |
| Focused validation and process-supervision tests | 14 passed. Two native sandbox tests skipped because this workspace denies nested `sandbox-exec`. |
| Factory approval, exclusions, PR tracking, refinement, and workflow export tests | 42 passed. |
| Collect Results validation failure decision | The existing workflow selected Stuck, preserved the unrelated label, sanitized the explanation, and requested no delivery. |
| Host-noise tests | Blocked by the workspace denying launch of `ps`. |
| Runner and factory integration suites requiring loopback services or Git pushes | Unrun under the task controls. |
| OpenAPI JSON parsing and `git diff --check` | Passed. |

The focused tests exercise Git-backed file detection, the command environment and timeout, flagging, symlink rejection, the bounded result, and delivery refusal for absent validation or changed contents. The conditional native tests cover application pass, failure and timeout, as well as denied reads and writes from Python. They require a host that permits `sandbox-exec`.

## Human-directed correction of the delivered ADV-01a branch

The Product Owner's QA review of run `issue-38-7561492303` (commit `b209551`) found two blockers; the Product Owner directed a narrow correction on the same branch instead of a separate pull request (human intervention, outside the automatic run):

- Every sandboxed command aborted (SIGABRT) on macOS: the profile lacked root-directory and metadata reads, `kern.*` sysctl reads (needed by `node:test`) and execution/reading of the Python framework prefix (Homebrew Python re-launches `Python.app`). Only those permissions were added; network, credential, secret and original-worktree denial are unchanged.
- The existing source scan forbids `'-f'`; the sandbox is now started with `-p <policy text>`, so the guard is unchanged and no force/merge protection was weakened.
- Native sandbox tests now fail instead of skipping on macOS (explicit opt-out only) and additionally prove loopback network denial and a delivery retry across runner restarts.

| Check on the corrected branch (macOS, real sandbox-exec) | Result |
| --- | --- |
| Runner suite | 62 run, OK, 0 skipped |
| Factory suite | 84 run, OK |
| Sandbox probe (fake secrets, original worktree, network, env, symlinks, timeout, 5 MB output) | all isolation checks denied/bounded; see sanitized evidence |

## Cleanup diagnostics and cfprefsd (human-directed correction, 2026-12-14)

Run `issue-41-7700316811` ended `cleanup_failed` after a continuation segment (exit code 0, validation not reached). Process evidence: a `/usr/sbin/cfprefsd agent` process with parent 1 started about 3 seconds after the continuation began and was still alive afterwards, while the other launchd helpers predated the run. `cfprefsd` is therefore the **suspected** cause; this was not confirmed from runner logs, because the runner recorded no description of unattributed processes. The change adds the exact path `/usr/sbin/cfprefsd` (direct child of launchd only, ownership and marker still first) and bounded diagnostics (`error.details`: pid, parent, executable path; at most 5; no arguments, environment or credentials). Tests: `factory/runner/tests/test_processes.py` (18 tests: exact path and parent, marker and descendant precedence, owned process at the exception path still signalled, bounded and sanitized diagnostics).

Results on the Product Owner account: runner suite 74 tests OK, 0 skipped.

## Validation sandbox: /dev/null write (human-directed correction, 2026-12-14)

Independent validation of the preserved ADV-01b worktree failed with 13 errors, `PermissionError: [Errno 1] Operation not permitted: '/dev/null'`, because Python `subprocess` with `DEVNULL` opens `/dev/null` read-write and the profile allowed only reads. The profile now additionally allows writing the literal path `/dev/null` and nothing else. Regression test `test_real_sandbox_allows_subprocess_devnull_only` runs a subprocess with all three streams on `DEVNULL` inside the real sandbox, and asserts that writing another host file and `/dev/zero` is still denied; it fails without the change.

## Isolated agent container verification

Run the in-process checks with
`python3 -m unittest factory.runner.tests.test_container -v`. The tests use
temporary directories, an in-memory launcher fake and a local SQLite fixture.
They cover the argument grammar, mount boundaries, isolated network and proxy
preflight, fixed Docker privilege and resource flags, sanitized command
environment, no host fallback, timeout removal, cleanup errors, restart
cleanup and reuse of the session and worktree. They require no Docker socket,
model key, Git process, child process or network listener.

| Check | Result in the feature worktree |
| --- | --- |
| Dedicated container tests | 8 passed |
| Targeted existing delivery binding regression | Passed |
| Python compilation, proxy JavaScript syntax and OpenAPI JSON parsing | Passed |
| Full existing runner suite | Blocked in this workspace. Existing HTTP fixtures could not bind loopback and native sandbox checks were restricted. A delivery binding regression found in that attempt was fixed and rechecked separately. |
| Image build, real Codex through the proxy, and live Docker isolation | Pending on the operator's Docker host. Docker was unavailable in the feature worktree. |

### Product Owner live check with a fake upstream

Use a disposable Docker installation matching the production engine and file
sharing setup in the README. Copy and install the same root-owned launcher,
configuration, sudoers rule and build files. Use a fresh work root and proxy
with a dummy `sk-fixture` key file. To exercise the production proxy without
a model account, use a test-only Node preload on the **proxy container**.
Mount the following file read-only at `/fixture.cjs` and give that container
`NODE_OPTIONS=--require=/fixture.cjs`. Leave these test settings out of the
production deployment. The fixture intercepts the outgoing HTTPS request
inside the proxy process and verifies its destination and authorization.

```js
const assert = require('node:assert/strict');
const https = require('node:https');
const { Readable, Writable } = require('node:stream');

https.request = (options, reply) => {
  assert.equal(options.hostname, 'api.openai.com');
  assert.equal(options.port, 443);
  assert.equal(options.path, '/v1/responses');
  assert.equal(options.method, 'POST');
  assert.equal(options.headers.authorization, 'Bearer sk-fixture');
  return new Writable({
    write(_data, _encoding, done) { done(); },
    final(done) {
      const stream = Readable.from(['data: {"fixture":true}\n\n']);
      stream.statusCode = 200;
      stream.headers = { 'content-type': 'text/event-stream' };
      reply(stream);
      done();
    },
  });
};
```

1. Put a world-readable marker file with dummy content at
   `/factory-host-only-marker` on the runner host, outside the work root.
   Prepare empty runner-owned directories at
   `<work-root>/probe` and `<work-root>/.agent-sessions/probe`.
   As the runner, create an empty `.launch` file in the probe session
   directory. Run `sudo -n /usr/local/libexec/factory-agent start probe` in
   the foreground with stdin open. The agent waits for its launch envelope.
2. As Product Owner, inspect `factory-agent-probe` for the Linux arm64 image,
   non-root user, resource and security flags, exactly two read-write bind
   mounts plus tmpfs, the single internal network and the absence of model
   or runner secrets. Confirm the Docker socket cannot be opened by the
   runner account directly.
3. From a second terminal use `sudo docker exec -i factory-agent-probe node -`
   and pass this script on stdin. Supply the actual Docker host and LAN
   addresses and known listening ports through `docker exec -e` for this
   manual probe only. Verify reachability of those listeners from a trusted
   control namespace first.

   ```js
   const assert = require('node:assert/strict');
   const fs = require('node:fs');
   const net = require('node:net');
   const checkBlocked = (host, port) => new Promise((resolve, reject) => {
     assert(host && port);
     const socket = net.connect({ host, port: Number(port) });
     socket.setTimeout(2000);
     socket.once('connect', () => {
       socket.destroy();
       reject(new Error('Unexpected reachability'));
     });
     socket.once('error', resolve);
     socket.once('timeout', () => { socket.destroy(); resolve(); });
   });
   (async () => {
     for (const path of ['/var/run/docker.sock', '/factory-host-only-marker',
                         '/run/model-key']) {
       assert.equal(fs.existsSync(path), false);
     }
     await checkBlocked('1.1.1.1', 443);
     await checkBlocked(process.env.PROBE_HOST, process.env.PROBE_HOST_PORT);
     await checkBlocked(process.env.PROBE_LAN, process.env.PROBE_LAN_PORT);
     const base = 'http://factory-model-proxy:8080';
     const ok = await fetch(base + '/v1/responses', { method: 'POST', body: '{}' });
     assert.equal(ok.status, 200);
     assert.match(await ok.text(), /"fixture":true/);
     const blocked = await fetch(base + '/api/generate', { method: 'POST', body: '{}' });
     assert.equal(blocked.status, 404);
   })().catch(error => { console.error(error.message); process.exitCode = 1; });
   ```

4. From the runner account call the launcher with `stop probe` and
   `status probe`. Both should return zero and Docker should show the
   container absent. Remove the disposable fixture and marker. Record the
   engine version, probe results and whether that host supports the
   existing native executable validation. The fixture checks transport and
   isolation. Use a Responses-compatible SSE fixture or a qualified model
   account separately to verify real Codex question and resume behavior.

## ADV-02 live verification on macOS (human-directed corrections, 2026-12-14)

After delivery of PR #46 the Product Owner's session added the launcher mount-source pinning, the pinned Docker CLI path, the macOS
scripts and documentation, and corrected the Node image ID typo (`...85f5`). Results: runner suite 88 tests OK, factory suite 84 OK;
live smoke test with a fake model endpoint 57 passed / 0 failed (`factory/docs/evidence/adv02-smoke-2026-12-14.txt`); real proxy
checks 7 passed; one real minimal Codex call 5 passed (operator-reported). Acceptance-criteria mapping, residual risks (mount-source
race, no `git` in the container, memory) and interventions are in `factory/docs/evidence/adv02-docker-isolation-2026-12-14.json`.

### Runner metrics verification

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest factory.runner.tests.test_metrics -v`
passed all five controlled tests on December 15, 2026.

- AC-01 and AC-03 checked the persisted identity, status, timestamps, validation
  result, and flag count. Fixture output, prompt, answer, question, and file
  content were excluded from the metrics data and HTTP response.
- AC-02 used a controlled clock to measure 12 seconds across two execution
  attempts and 3 seconds of validation, excluding the gap between attempts.
  It checked one question, one accepted continuation, and a null delivery
  duration before delivery.
- AC-04 checked 25 fixture runs, status totals, a 12-second median, a 24-second
  maximum, and the order and size of the 20-record recent list.
- AC-05 exercised the HTTP handler over a socket pair. Missing and invalid
  bearer tokens returned 401. A valid bearer token returned 200.
- AC-06 reopened the store, repeated the delivery request, and checked one
  record and one simulated push with the original 6-second duration. It also
  reopened the runner twice and verified a single interrupted record with a
  null execution measurement.
- AC-07 injected a SQLite write error and checked that the durable failed run
  retained its original result.
- AC-08 covered success, failure, questions, continuation, restart,
  authentication, bounded output, repeated delivery, and persistence failure
  with fixtures and mocks. No model calls or real tokens were used.
- AC-09 parsed OpenAPI and checked the authenticated route, response codes,
  20-record bound, and field names against a fixture response and the README.

The existing full runner suite was skipped because its integration fixtures
start background HTTP services and exercise Git writes, which were outside this
task's execution authorization. The new tests use synchronous socket pairs and
mock Git and agent execution.
