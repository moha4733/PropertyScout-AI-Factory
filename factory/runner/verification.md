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
