# Basic B Python HTTP Runner

This delivers Issue #24: approved tasks execute asynchronously through the non-interactive Codex CLI, one at a time, in separate Git worktrees. It uses Python 3.12+ standard-library modules on macOS/Linux, Git, POSIX `ps`, and Codex CLI. The invocation flags were checked against installed `codex-cli 0.172.0` help. No Python packages are required.

This component provides the HTTP runner. It does not import/change n8n workflows, create pull requests, approve/merge PRs, or change the PropertyScout application. Deployment remains separate reviewed work.

## Run

Use a dedicated unprivileged service account with no administrative GitHub/SSH credentials, Docker socket, or host credential directories. Configure a separate clean clone, checked out on `main`, whose credential-free HTTPS `origin` matches the configured repository. Do not use the development checkout containing this implementation or existing uncommitted evidence files as the runtime source. State, source, and worktrees must be separate directories.

Supply these dedicated secrets through the operator's secret store/service environment, never command arguments or repository files:

- `FACTORY_RUNNER_TOKEN`: at least 32 characters, shared with the local HTTP caller.
- `FACTORY_GITHUB_TOKEN`: repository-scoped read-only Metadata and Issues access; used only by the runner's GitHub verification client.
- `FACTORY_DELIVERY_TOKEN` (optional; enables delivery): a dedicated credential with **Contents: write only**, used solely by `POST /tasks/{run_id}/delivery` to push one task branch. It is never placed in the Codex environment, prompt, results or logs and must differ from the other credentials. `FACTORY_DELIVERY_REMOTE` (optional) overrides the default `https://github.com/<repository>.git` with an absolute local path (tests only).
- `FACTORY_CODEX_API_KEY`: task-scoped Codex API credential. It is passed to the Codex client as `CODEX_API_KEY`; it is excluded from agent shell commands by an explicit `shell_environment_policy.inherit="none"` policy.

The runner creates a private empty `HOME`/`CODEX_HOME` per run, ignores user Codex configuration, disables shell snapshots, and requests the `workspace-write` sandbox with approval policy `never`. It never copies existing host authentication. The OS account and Codex sandbox are the execution boundaries; this implementation does not introduce Docker isolation or claim to sandbox hostile executables independently of them.

From the repository containing the installed runner code:

```sh
python3 -m factory.runner \
  --repository moha4733/PropertyScout-AI-Factory --owner-id 201289042 \
  --repo-path /srv/factory/source \
  --state-dir /srv/factory/state --work-root /srv/factory/worktrees \
  --port 8081
```

Only `127.0.0.1` binding is supported. Every endpoint requires `Authorization: Bearer <FACTORY_RUNNER_TOKEN>`. No credentials are accepted in URLs or task bodies. The CLI's `--codex` executable is trusted operator configuration; callers cannot choose executables, commands, paths, branches, timeouts, or repositories.

## HTTP contract

[openapi.json](openapi.json) is the authoritative HTTP schema. All responses are JSON, with `Cache-Control: no-store`.

`POST /tasks` accepts exactly:

```json
{
  "run_id": "example-task-run-1",
  "issue_number": 123,
  "spec_comment_id": 456,
  "approval_comment_id": 789
}
```

The numeric IDs above are illustrative. The server reads actual GitHub evidence before accepting execution. A successful response is HTTP **202**, containing `run_id`, `status`, `status_url`, and `result_url`. It waits for admission checks, not Codex completion. Worktree preparation and execution run in the background. Repeating an accepted identical run ID returns its existing record with 202, even after completion/restart, without executing again. Reusing an ID for different inputs returns 409. A different task receives 409 while admission or execution is active. Rejected requests may be corrected and resubmitted because they were never accepted.

`GET /tasks/{run_id}` returns status, branch, Issue/specification/approval IDs, timestamps, and the base commit once resolved. `GET /tasks/{run_id}/result` additionally returns `exit_code`, sanitized `summary`/`question`, and structured `error` (null when absent). These endpoints return the currently available record with 200, including while queued/running; an unknown run returns 404. States are `queued`, `running`, `succeeded`, `failed`, `timed_out`, `waiting_for_human`, and `interrupted`.

Errors have the shape `{"error":{"code":"...","message":"..."}}`. HTTP 400 covers malformed/oversized JSON, unknown fields (including `approved: true`), invalid IDs, commands, or path injection. HTTP 401 covers caller authentication. HTTP **403** covers unapproved, withdrawn, excluded, stale, invalid, or unverifiable GitHub tasks. HTTP 409 covers a busy runner or conflicting ID; 503 covers shutdown or required operator recovery. Failed admission starts **no Codex subprocess**. Failures after 202 appear in the result, including approval becoming invalid before spawn, missing Codex, Git preparation failures, nonzero exits, malformed output, timeout, or interruption.

### Admission and human control

The configured repository owner must be a human account with the configured stable ID; the Issue must be personally owner-created, open, and carry the submission attestation and exactly one eligible lifecycle label. The default Issue exclusions are **3, 16, 19**. The latest specification and explicit current approval must pass the same preserved-requirements format and identity/edit/freshness checks used by Basic A. Receipt IDs, old specifications, edited or bot/App-authored evidence, missing original criteria, and newer unincorporated feedback fail closed. Withdrawn approval returns 403. Open questions do not override a verified explicit approval.

The complete original Issue body, all original criterion text and verification mappings, and verified feedback must be preserved in the specification. Inputs are bounded rather than truncated: 12,000 original Issue characters, 60,000 specification characters, 1–12 original criteria, and fewer than 100 comments with no next page. GitHub redirects, malformed responses, HTTP errors, and timeouts are denied. Potential credential material is refused before it can enter a prompt.

Approval is checked again after worktree preparation and immediately before spawning Codex. The runner does not infer approval from a label or client flag. An accepted run's final record remains retrievable after a later withdrawal; returning that historical record never starts another execution.

### Branches, results, timeout and recovery

Every accepted run uses `factory/<run_id>` from the configured source clone's current `main` commit, saved as `base_commit`. The source checkout remains on main. Requests cannot change this mapping. Codex edits the task worktree without committing/pushing; the result branch/worktree retains its changes for human inspection. A later PR-creation task may collect/commit them. The runner makes no GitHub write, approval, or merge request. Source/main and feature-branch postconditions are checked; a violation fails the task and blocks further execution for operator inspection.

The execution deadline is **1,800 seconds** by default. A shorter trusted configuration is used by tests; callers cannot override it or extend it beyond 1,800. Cleanup sends TERM then KILL to the Codex process group and discovered descendant processes, including separately-sessioned children. Cleanup failure keeps a recovery gate closed. On macOS, the Spotlight importer `mdworker_shared` (exact system path, direct child of `launchd`) that macOS starts for files an agent writes is treated as unrelated; every other process that cannot be attributed still fails closed. A normal timeout that successfully cleans up releases the active-task lock. Raw stdout/stderr are discarded; only bounded, validated, sanitized final JSON is retained. The model's structured `needs_input` result produces `waiting_for_human`; no question is answered automatically (see below).

**Process cleanup and launchd helpers.** After Codex exits, any new same-user process that is neither a descendant of the task, nor marked with the task token, nor an exact trusted helper (a direct child of launchd running `mdworker_shared` or `/usr/sbin/cfprefsd` from the system path) makes the run fail closed with `cleanup_failed` and puts the runner in operator recovery. Ownership and the marker are always evaluated first, so a task-owned process is never exempted. For `cleanup_failed` the result `error.details` lists up to 5 unattributed processes as pid, parent pid and executable path only (never arguments, environment or credentials). `cfprefsd` was added as the **suspected, not confirmed** cause of `cleanup_failed` in run `issue-41-7700316811`.

A repository-wide advisory service lock prevents two runner instances from using the same source, even with different state directories. SQLite records preserve idempotency. SIGTERM/SIGINT shuts down the HTTP server and interrupts/cleans up the active task. An abrupt crash leaves a durable active marker. On restart, active records become `interrupted`, historical GET endpoints remain available, and new submissions receive 503 until the operator verifies no former task/child processes remain and resolves the source/worktree state. With the service stopped and that inspection complete, the operator may truncate `.git/factory-runner-service.lock` (do not delete a live lock file), then restart. An interrupted execution is never relaunched; use a new run ID for any authorized retry. Runs that were waiting for a human stay waiting across restarts.

### Questions and continuation

**Mechanism.** `codex exec <same options> resume <session-id> -`, with the answer on stdin. The session ID is the `thread_id` of the `thread.started` event in `--json` output; the rest of the output is discarded. This was checked against installed `codex-cli 0.172.0` through this runner with a local fake model provider (no AI tokens): the resumed turn carried the earlier conversation and kept `workspace-write`, approval policy `never`, the working directory and the output schema.

**Persisted state.** SQLite keeps the session ID, specification digest and, per question, its ID (`q<n>-<8 hex>`), sanitized text and accepted answer comment ID. The Codex session lives in `<state-dir>/sessions/<run_id>` (mode 0700) while the run is active or waiting and is deleted when it ends. A session directory containing any configured credential is deleted and the run fails. Session files hold the specification, answers and agent conversation, so protect the state directory.

**Rules.** A waiting run keeps the single development slot (other submissions get 409). At most 10 questions per run. Each execution segment has its own 1,800-second deadline; waiting time is not counted.

- `POST /tasks/{run_id}/continuation` `{"question_id","answer_comment_id"}`: re-verifies approval, withdrawal, specification digest and the answer, records it durably, then resumes in the same worktree and branch (202). The same answer again returns 202 without launching; another answer returns 409 `already_answered`. 403 `answer_invalid`/`approval_invalid` and 503 `approval_unavailable` leave the run waiting, as does a GitHub failure between admission and spawn. 409 `base_changed` (source `main` or the task branch moved) leaves it waiting for operator inspection; 409 `session_unavailable` ends it.
- `POST /tasks/{run_id}/questions/{question_id}/claim`: 90-second publication lease (response: `claimed_at`, `lease_seconds`). Collect Results posts only within the first two thirds of the lease and re-reads the comments first; a late or lost publication is found by its marker on the next poll.
- `POST /tasks/{run_id}/release`: ends a waiting run only when GitHub positively shows the approval was withdrawn or replaced, the specification superseded, or the Issue closed.

### Branch delivery (`POST /tasks/{run_id}/delivery`)
Authenticated, bodyless and idempotent. Only a `succeeded` run with a verified isolated branch can be delivered; the runner re-checks that the worktree is on `factory/<run_id>`, `main` still equals the recorded base commit and the source checkout is on `main`, commits the Codex changes with a fixed identity (hooks and signing disabled), and pushes exactly `<commit>:refs/heads/factory/<run_id>` (never forced, never `main`) with the delivery credential. The first call records the exact delivery commit and a Git-derived `changes` summary (files with status and line counts); every retry delivers that recorded commit and refuses if the worktree has unexpected changes (`409 validation_required`) or a different HEAD (`409 delivery_conflict`). Repeated, concurrent or retried calls return the same commit; an interrupted push resumes from the retained local commit (`502 delivery_failed`, retry with the same run ID). `409 no_changes`, `not_deliverable` and `branch_violation` are terminal; `503 delivery_disabled` without a token. The runner has no merge operation. The response reports `tests: null` for compatibility and reports command results in `validation`.

### Required repository-side enforcement
Application code cannot make a GitHub token incapable of merging a pull request (fine-grained "Pull requests: write" permits both creation and merge). Enforce these on the repository (read-only check performed for this change: see the PR description):
- A ruleset on `main` that blocks direct pushes and requires a pull request with at least one approving review from someone other than the PR author (or a code owner), so neither the delivery token nor the n8n credential can land changes on `main`.
- The delivery token: fine-grained, single repository, **Contents: write** and Metadata read only.
- The n8n GitHub credential: Issues and Pull requests write, no Contents write, no Administration; it must not be able to bypass the ruleset.

#### Recommended setup for a solo developer who merges manually
GitHub cannot scope a token to "create but not merge" a pull request, and a token owned by the repository owner can always merge. Separate *identities*, not just scopes:
1. Create a second GitHub account (machine user) or GitHub App for automation, added with **write** (not admin) access. Use it for the runner's `FACTORY_DELIVERY_TOKEN` (fine-grained, this repository only, Contents: write, Metadata: read) and for the n8n credential bound **only** to the `Create pull request` node (Pull requests: write, Metadata: read).
2. Keep the owner-identity n8n credential (the existing workflows require Product Owner-authored records) but restrict it to Issues: write, Pull requests: **read**, Metadata: read, no Contents. Without Pull requests: write it cannot create or merge pull requests.
3. Ruleset on `main` (enforcement Active, bypass list empty): require a pull request, **1 required approval**, dismiss stale approvals on new commits, block force pushes and deletions. The bot authors the PR, so you can approve it as yourself and merge manually; the bot can neither approve its own PR nor push to `main`. Do not add yourself to the bypass list except as a deliberate emergency decision.
4. Optional second ruleset: allow only the bot to create/update `factory/*`.
With the 1-approval rule and a bot-authored PR the automation cannot land code even if its tokens leak; you retain the approve-then-merge path. If you instead keep a single owner-identity token for automation, no GitHub setting can prevent that token from merging.

## Verification

```sh
python3 -m unittest discover -s factory/tests -v
python3 -m unittest discover -s factory/runner/tests -v
```

The runner tests start actual HTTP servers on ephemeral loopback ports and real controlled Python subprocesses in temporary Git repositories. They spend no AI tokens, make no production GitHub writes, and do not touch existing workflows, credentials, application code, or isolated n8n resources. They cover all eleven criteria, including a separately-sessioned timeout child, concurrent admission, durable duplicate handling, withdrawn/invalid approval, pre-spawn revalidation, questions, credential sanitization, and crash recovery state. The 30-minute default is checked; cleanup is exercised with a shortened 0.7-second deadline. Abrupt-crash persistence is simulated from its durable marker/record; graceful interruption uses an actual running process.

The real Codex CLI's invocation contract is checked locally; an authenticated live model run is intentionally not performed. Future deployment must supply dedicated credentials and run under the specified OS account. See [verification.md](verification.md) for the Issue #24 acceptance mapping and observed results.

## Independent validation

A completed Codex turn is eligible for success only after process cleanup and runner validation.
Git establishes the tracked and non-ignored file set and compares its file contents and modes with the recorded base.
The runner copies those files into a private temporary directory without Git metadata and selects commands from this table.

| Changed paths | Profile | Commands |
| --- | --- | --- |
| `application/` | `application` | `node --test` with explicit `.test.js`, `.test.mjs`, and `.test.cjs` paths under `application/` |
| `factory/` | `factory` | `python3 -m compileall -q factory`, JSON parsing of changed files still present, and Python unittest for added or modified `test_*.py` modules |
| Neither | None | Record `not_applicable` |

The macOS sandbox (`sandbox-exec -p`, default deny) allows reading the copy, system libraries, the resolved Node executable and the Python installation prefix (including its framework launcher), `hw.*` and `kern.*` sysctl reads, and file metadata (never contents) plus the root directory entry for path resolution. Writes are limited to temporary runtime directories, the runner state, secrets and original worktree are explicitly denied, and network access is denied. Commands inherit only a fixed `PATH`, temporary `HOME`, and temporary `TMPDIR`. The runner limits each command to 120 seconds within a 300-second validation budget, kills the process group on expiry, and retains a sanitized output tail of at most 4 KiB per command. It may also read the Homebrew library directories (`/opt/homebrew/Cellar`, `/opt/homebrew/opt`) and write the single device file `/dev/null`; no other host path is writable.

`GET /tasks/{run_id}/result` includes the validation status, profiles, and command IDs, statuses, exit codes, durations in seconds, and output tails when validation ran. Failed validations report `no_changes`, `validation_no_tests`, `validation_failed`, `validation_timeout`, or `validation_error`. Collect Results handles these as failed runs. Delivery requires `passed` or `not_applicable` and a matching content and mode fingerprint. It returns HTTP 409 `validation_required` for missing validation or mismatched contents.

The result and delivery response include up to 20 flags. `existing_test` identifies modified, deleted, or renamed base test files. `github` identifies added, modified, or deleted paths under `.github/`. Exact-content test renames are marked `R`. An edited rename can appear as a deletion. Flags alone allow delivery.

Executable checks require a working macOS `sandbox-exec`. Symlinks, hard links, submodules, unsupported test or JSON paths, and Git filters that change committed bytes can prevent validation or delivery. Ignored files and downloaded dependencies are absent from the copy. Tests requiring network access, extra executables, or writes to the copy may fail. Validation checks only the listed profiles and commands.

Native sandbox tests (`test_real_*`) must run on macOS: they fail, not skip, when `sandbox-exec` cannot launch, unless `FACTORY_ALLOW_NATIVE_SANDBOX_SKIP=1` is set explicitly (for nested-sandbox workspaces only).
