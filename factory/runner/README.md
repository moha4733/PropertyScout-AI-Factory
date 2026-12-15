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

> **Live state on 15 Dec 2026 (read from the GitHub API, for the record).** The repository has a "pull requests only" ruleset on the default branch that requires a pull request but **zero approving reviews**, plus a ruleset that lets only the admin role update `main`. The factory bot has `write` permission and auto-merge is disabled. The one-required-approval setup below is a recommendation and is not what is deployed.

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

## Isolated agent container

Pass `--container` to require container execution. The CLI does not load
`FACTORY_CODEX_API_KEY` in this mode. Without the flag, the existing host
execution path is available. The HTTP endpoints and workflows use the same
requests and results for either mode. Keep the selected mode through each run
and its continuations.

### Product Owner installation

Use an ARM64 Linux Docker engine with bridge gateway mode `isolated` support
and a root-controlled local Docker socket. Use a Docker installation that
can bind-mount the two approved runner paths at their exact host paths. The
existing executable validation requires macOS and `sandbox-exec` on the
runner host. For a VM-backed engine, provision the required file sharing and
root-only local socket on that host. Qualify the engine and file sharing with
the manual checks in [verification.md](verification.md) before enabling the flag.

1. As the Product Owner, copy the two build contexts into root-owned staging
   directories with no runner-writable parents. Build from the copies. Verify
   the Linux arm64 Node base against the image ID recorded by T004 and pass
   its repository digest to both builds. The npm package is pinned in the
   recipe and resolves its Linux arm64 musl distribution during the build.
   [T004 runtime evidence](../docs/test-environment.md#dedicated-codex-runtime)

   ```sh
   sudo docker pull --platform linux/arm64 node:24.22.3-alpine
   factory_node_id=$(sudo docker image inspect --format '{{.Id}}' node:24.22.3-alpine)
   factory_node_digest=$(sudo docker image inspect --format '{{index .RepoDigests 0}}' node:24.22.3-alpine)
   test "$factory_node_id" = 'sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5' &&
     sudo docker build --platform linux/arm64 --build-arg "NODE_BASE=$factory_node_digest" \
       -t factory-agent:0.172.0 /root/factory-build/agent-image &&
     sudo docker build --platform linux/arm64 --build-arg "NODE_BASE=$factory_node_digest" \
       -t factory-model-proxy:1 /root/factory-build/container
   ```

   Use the local root Docker endpoint configured for the launcher for all
   installation commands. On macOS use an appropriate root-owned staging path
   in place of `/root/factory-build`. The Docker CLI used by the launcher is the
   root-owned copy `/usr/local/libexec/factory/docker` (copy the signed CLI there; its parents must be root-controlled).
   Keep the runner out of the Docker access group and restrict socket access
   to trusted administrators.
2. Install `container/launcher.py` as `/usr/local/libexec/factory-agent`,
   owned by root, mode `0755`. Install `container/launcher.example.json` as
   `/etc/factory-agent.json`, owned by root, mode `0600`. Set the canonical
   `work_root` to the runner's `--work-root`, `uid` and `gid` to its numeric
   IDs, `docker_host` to the root-only local socket, and `image` to the local
   build tag. Keep the source clone and runner state outside the work root.
   Use a dedicated work root containing only task worktrees and
   `.agent-sessions`, with no nested file shares or mounts. Install
   `container/sudoers.example` as a root-owned mode `0440` sudoers drop-in
   (substitute the account name as needed). Check it with `visudo -cf`.
   Ensure these files and their parent directories are outside runner control.
3. Create the private bridge and a separate proxy egress bridge. Choose a
   deployment with no conflicting route for the fixed private subnet.
   [Docker bridge gateway modes](https://docs.docker.com/engine/network/port-publishing/#gateway-modes)

   ```sh
   sudo docker network create --internal --driver bridge \
     --subnet 172.30.245.0/29 \
     -o com.docker.network.bridge.gateway_mode_ipv4=isolated factory-agent-private
   sudo docker network create --driver bridge factory-proxy-egress
   ```

4. Provision the model key as a dedicated file readable only by the proxy's
   mapped UID 1000 and the operator, in a directory inaccessible to the
   runner. Keep it out of the runner environment, the build contexts and
   command arguments. Create the proxy on both networks with no published
   ports and wait for its health check.

   ```sh
   sudo docker create --name factory-model-proxy \
     --network factory-agent-private --ip 172.30.245.2 \
     --read-only --cap-drop=ALL --security-opt=no-new-privileges \
     --memory=256m --cpus=0.5 --pids-limit=64 \
     --mount type=bind,src=/absolute/operator-only/model-key,dst=/run/model-key,readonly \
     factory-model-proxy:1
   sudo docker network connect --gw-priority 1 factory-proxy-egress factory-model-proxy
   sudo docker start factory-model-proxy
   ```

5. Start the runner with `--container` and its existing runner and delivery
   configuration. The only privileged operation it can request is the
   launcher. Install new images and change the launcher settings only with
   the runner stopped and its work slot idle.

The launcher accepts exactly `start`, `stop` or `status` plus one run ID.
It fixes the Docker arguments, checks the isolated bridge and healthy proxy,
and uses the local image without pulling. The agent runs as a non-root UID
with no capabilities, a read-only root, a 64 MiB tmpfs, 4 GiB memory, two CPUs
and 128 PIDs. Its two writable bind mounts are the task worktree and the run's
Codex home. The trusted runner retains Git metadata and branch delivery. The
agent uses the proxy's fixed address and the proxy forwards only
`POST /v1/responses` to `https://api.openai.com`. The proxy
adds the API authorization header and preserves streaming.
The Codex custom provider uses Responses over HTTP streaming and takes its
base URL from the image entrypoint.
[Codex provider schema for 0.172.0](https://raw.githubusercontent.com/openai/codex/rust-v0.172.0/codex-rs/core/config.schema.json)

Execution requires Docker, the installed launcher, the local image and a
healthy proxy. Startup failures return `isolation_unavailable`. The runner
requests removal and confirms absence on exit, timeout and shutdown. It also
checks for remnants of interrupted runs on restart. Unconfirmed removal
returns `cleanup_failed` and keeps the recovery gate closed. Review the
existing recovery marker before resuming service. A human answer resumes
Codex against the same two mounts using the original session ID.

The operator controls the Docker engine, proxy, root files and network
membership. Container mode relies on Docker's kernel and file-sharing
isolation. The health check opens a TCP connection to the proxy listener. Upstream
availability and key validity are exercised during the model call. The
resource ceilings cover container CPU, memory, PIDs and tmpfs. Provision
host disk limits separately for task files and session/event storage. Git
commands that require the linked source clone's metadata run on the trusted
runner. The agent can read and edit the task files under `/work`.

### macOS with Docker Desktop

`container/macos/` contains tested installation, smoke-test, real-proxy and rollback scripts for a MacBook running Docker Desktop
(see [its README](container/macos/README.md)). Docker Desktop's engine and file sharing run as the operator, so the work root is
`/Users/Shared/factory-work` (owner: runner account, mode 700, inherited ACL entries for the operator and the runner; no home
directory permission changes). The installer never overwrites a file it did not install and the rollback removes only unmodified
files recorded in a hash manifest. Run the scripts from any directory: they change to `/` before switching accounts, because the
runner account cannot read the operator's directories and would otherwise print `getcwd: cannot access parent directories`
warnings (harmless, but visible in older logs).

### Known limits and residual risks

1. **Mount-source race (TOCTOU).** The launcher validates the two mount paths (absolute, no symlinks, under the work root), pins them
   by (device, inode) and re-verifies them immediately before `docker start`; a change in between is refused and the container is
   removed (exit 125). The race is narrowed to the daemon's mount step, not eliminated. Exploiting it needs write access to a
   directory entry under the work root at that instant: the runner account (already trusted with the delivery token) or the
   operator. The agent cannot, because it writes only inside its two mounts and the runner rejects symlinks it creates.
2. **Git inside the container.** The worktree's `.git` pointer targets a host path that is not mounted, so Git commands fail inside the
   container (`not a git repository`). Codex 0.172.0 starts and completes regardless (verified live); the trusted runner performs all
   Git work. Tasks that need `git` in the agent will not work in container mode.
3. **Memory.** Docker Desktop's VM had about 3.9 GiB with about 1.8-2.2 GiB available alongside the other services. A run needs roughly
   1.2-1.5 GiB; the launcher's 4 GiB figure is a ceiling, not a reservation. The scripts refuse to run a real call below 1,200 MiB
   (smoke test) or 1,500 MiB (real call) of available VM memory; close heavy applications first.
4. **Shared engine.** Docker Desktop has one engine, owned by the operator. Isolation relies on the internal network, dropped
   capabilities, read-only root filesystem, two bind mounts and no socket, each verified by the smoke test.

### Runner metrics

Use the runner's bearer authentication to call `GET /metrics`. The response
contains `runs_per_status`, `median_duration_seconds`, `max_duration_seconds`,
and `recent_runs`. Duration statistics use available active execution times.
The most recent 20 runs are ordered newest first by admission time, with run ID
breaking ties.

The runner keeps one record per run in `metrics.sqlite` in its state directory.
Each record has `run_id` and `issue_number` from runner state, the latest
`status`, `error_code`, first execution `started_at`, and latest attempt
`finished_at`. It also includes `execution_seconds`, `validation_seconds`,
`delivery_seconds`, `question_count`, `continuation_count`,
`validation_status`, and `flag_count`. Unavailable values are JSON `null`.
Execution time adds the active execution attempts and excludes validation and
time spent waiting on a human. Delivery time measures the successful delivery
request. Retries after successful delivery preserve that measurement.

Records contain only these fields. Metrics writes are best effort and the
runner can restore records for instrumented runs from its durable state on
restart. Runs predating instrumentation are excluded. Controlled test results
are recorded in [verification.md](verification.md).
