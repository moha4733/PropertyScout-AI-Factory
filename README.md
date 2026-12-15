# PropertyScout AI Factory

A human-supervised pipeline that turns a GitHub Issue into a reviewed pull request. A local language model refines the Issue into a specification, a human approves it, a sandboxed coding agent implements it, and a human reviews and merges the result. The factory never merges anything by itself.

This repository holds the factory (`factory/`), its specification (`specs/`) and a copy of the PropertyScout mobile app (`application/`) that the factory works on. The original PropertyScout repository and its database are **never** modified by the factory; the copy under `application/` is the only application code it touches.

- Architecture diagram: [factory/docs/architecture.md](factory/docs/architecture.md)
- Tasks, acceptance criteria, evidence and limitations: [factory/docs/task-reconciliation.md](factory/docs/task-reconciliation.md)

Status labels used below: **VERIFIED** means checked and recorded in repository evidence or in a live check on 2026-12-15. **PENDING** means not yet verified.

## How it works

```
Issue (human) -> Refine Task (Ollama) -> human approves -> Start Task -> runner (Codex in a container)
   -> Collect Results (validation, delivery, PR by bot) -> Track Pull Requests (Your QA)
   -> human reviews and merges -> Track Pull Requests marks Done
```

Lifecycle labels on the Issue are the single source of truth, and each Issue has exactly one at a time:

| Label | Meaning |
|---|---|
| `factory:ideas` | Filed by a human, waiting to be refined |
| `factory:refining` | Ollama is drafting a specification |
| `factory:waiting-for-you` | A human is needed (open questions, feedback, an agent question) |
| `factory:ready-for-approval` | Specification complete, waiting for approval |
| `factory:approved` | Approved by the Product Owner |
| `factory:building` | The runner is executing the task |
| `factory:your-qa` | A pull request exists and awaits human review |
| `factory:stuck` | The run failed, timed out, was interrupted or was withdrawn |
| `factory:done` | A human merged the pull request |

`factory:flagged` and `agent-question` are extra labels, not lifecycle labels. Project #6 ("PropertyScout — AI Factory") mirrors the lifecycle labels as a Kanban board; the board never feeds back into any workflow.

## Prerequisites and setup

Setup is manual and reviewed. Nothing below is run by this repository, and no credential values appear in it.

| Component | Role | Notes |
|---|---|---|
| macOS host | Runs everything | The runner's native validation sandbox needs `sandbox-exec` |
| Docker Desktop | Runs n8n, the agent containers and the model proxy | The Docker VM is about 3.9 GiB; an agent run needs about 1.2–1.5 GiB free |
| n8n (container `n8n`, port 5678) | Runs the workflows | Observed version 2.45.7. Workflows are imported manually and bound to credentials in the n8n UI |
| Ollama (port 11434) | Local model for refinement and advisory review | Model `llama3.2:3b`. n8n reaches it at `http://host.docker.internal:11434/api/generate` |
| Python 3.12+ | Runs the runner (standard library only) | No packages required |
| Node.js | Runs the tests and the validation commands | Fixture tests used Node 24 |
| Codex CLI | The coding agent | Checked against `codex-cli 0.172.0` |
| GitHub | Issues, pull requests, labels, Project #6 | Repository `moha4733/PropertyScout-AI-Factory` |

**Runner.** It runs as the non-admin macOS user `factory-runner`, in container mode, on `127.0.0.1:8081`, from a root-owned code directory (`/usr/local/libexec/factory`) and a separate clean clone of the repository. Start it with `--container` and the options in [factory/runner/README.md](factory/runner/README.md). The operator scripts (start, deploy, source sync, on/off switch) live in `~/factory-runtime/`, outside this repository.

**n8n credentials, by name only** (values are stored only in n8n and are never read by this repository):

| Credential | Purpose |
|---|---|
| `factory-basic-a-main-github` | Owner identity: Issues read/write for the lifecycle workflows |
| `factory-pr-bot` | Bot identity: creates pull requests and attaches PR labels |
| `factory-runner-token` | Header Auth for the runner's bearer token |
| `factory-project-sync` | Classic token scoped `project` only, used by Sync Project Status (expires 2027-01-14) |

The runner's own secrets (`FACTORY_RUNNER_TOKEN`, `FACTORY_GITHUB_TOKEN`, `FACTORY_DELIVERY_TOKEN`) come from the operator's secret store. Details are in the runner README.

**Required repository enforcement.** Application code cannot make a GitHub token incapable of merging. The repository needs a ruleset on `main` that blocks direct pushes and requires an approving review, with the automation using a separate bot identity. See "Required repository-side enforcement" in the runner README. **PENDING:** this README does not confirm the live ruleset configuration.

## Architecture overview

Six n8n workflows drive the lifecycle through the GitHub API. Two local services do the heavy work: Ollama writes specifications and advisory reviews, and the runner executes approved tasks. Everything is local except GitHub.

- **Refinement and approval:** Ollama drafts a specification comment that keeps the full original Issue text and one verification method per acceptance criterion. Only an unedited `factory approve <spec-comment-id>` comment from the configured human Product Owner approves the latest specification.
- **Execution:** the runner re-verifies approval on GitHub itself, runs one task at a time in a separate Git worktree on `factory/<run-id>`, validates the result in a separate sandbox, and delivers a branch.
- **Delivery and review:** a bot opens the pull request. A human reviews and merges it. Merging by the Product Owner is the only event that produces `factory:done`.

See [factory/docs/architecture.md](factory/docs/architecture.md) for the diagram of the deployed system.

## The six workflows

All are in `factory/workflows/`. They are exported without credentials, so each must be imported and bound by hand. Detailed behavior is in [factory/workflows/README.md](factory/workflows/README.md).

| Workflow | Poll | What it does |
|---|---|---|
| **Refine Task** | 5 min | Picks up `factory:ideas` Issues and requested revisions (`factory feedback`), asks Ollama for a structured specification, posts it as a comment and sets the next label |
| **Start Task** | 2 min | Validates the human approval and posts a handoff. With `automatic_start_enabled` set to `true`, records the run intent, submits the task to the runner, and sets Building after HTTP 202. Also resumes a run after the Product Owner answers an agent question. Default is off |
| **Collect Results** | 2 min | Reads the runner's result. Publishes agent questions, marks failures as Stuck, requests branch delivery, creates the pull request (bot credential) with a validation section and `Closes #N`, and attaches `factory:flagged` where warranted |
| **Track Pull Requests** | 5 min | Moves a linked non-draft PR to Your QA, returns a closed unmerged PR to Waiting for you, and marks Done only when the configured human Product Owner merged it (bot, App and auto-merge evidence is rejected) |
| **Sync Project Status** | 5 min | Mirrors the lifecycle label to the Status of the card on Project #6. Writes only when a card is missing or its Status differs |
| **Review Pull Request** | 5 min | Posts one advisory AI review per bot pull request head SHA, written by Ollama `llama3.2:3b`. Skips diffs over 20,000 characters |

Workflow behavior that matters operationally:

- Each workflow saves no execution data, to avoid keeping Issue text and prompts in n8n history.
- Excluded Issues (a configured list) are never touched.
- One task at a time: an Issue in Building or Your QA blocks another start.
- Mutating nodes have no automatic retries; a lost response is resolved by deterministic run IDs and idempotent endpoints.

**Inactive benchmark workflows (not part of this repository).** Two manual-only OpenAI benchmark workflows were imported into n8n by hand and stay inactive. Their source, tests and fixture are deliberately not committed here because the experiment failed and the model was not adopted (see "The OpenAI experiment"). If they are still listed in n8n, they are not part of the six workflows above and can be deleted there by the operator.

## The runner

`factory/runner/` is a standard-library Python HTTP service bound to loopback. Every endpoint needs `Authorization: Bearer <runner token>`. The authoritative schema is [factory/runner/openapi.json](factory/runner/openapi.json).

| Endpoint | Purpose |
|---|---|
| `POST /tasks` | Admit a task (`run_id`, `issue_number`, `spec_comment_id`, `approval_comment_id`). Returns 202 after GitHub-side checks; 403 for unapproved, withdrawn or stale tasks; 409 when busy |
| `GET /tasks/{run_id}` and `.../result` | Status and sanitized result: `queued`, `running`, `succeeded`, `failed`, `timed_out`, `waiting_for_human`, `interrupted` |
| `POST /tasks/{run_id}/delivery` | Validate and push exactly `factory/<run_id>` (never forced, never `main`) with a separate write-only token |
| `POST /tasks/{run_id}/questions/{question_id}/claim` | Lease for publishing an agent question |
| `POST /tasks/{run_id}/continuation` | Resume after the Product Owner's answer |
| `POST /tasks/{run_id}/release` | End a waiting run when GitHub shows the approval withdrawn or replaced, or the Issue closed |

Key properties:

- **Admission:** the runner reads GitHub itself and re-checks approval right before starting the agent. It never infers approval from a label or a client flag.
- **Limits:** default execution deadline 1,800 seconds; at most 10 questions per run; one active task.
- **Independent validation:** the changed files are copied into a private directory and checked with `node --test` and/or Python compile and unit tests in a macOS `sandbox-exec` sandbox without network. A run only succeeds after passing validation (or `not_applicable`). Flags are raised for edited existing tests and for any change under `.github/`.
- **Container isolation:** in container mode the agent runs in a Docker container with a non-root mapped user, all capabilities dropped, `no-new-privileges`, read-only root, 4 GiB / 2 CPU / 128 PID limits, two bind mounts plus tmpfs, no ports and no Docker socket. It sits on an internal network and reaches only a model proxy that holds the model key. A narrow launcher with a single sudoers entry starts it; the runner account cannot read the launcher config, the key or the operator home.
- **Recovery:** an interrupted run is never relaunched; a crash needs operator inspection before new work is accepted.

**Recorded limits (from the isolation evidence):** the mount-source race is narrowed, not eliminated; git does not work inside the container (Codex still completes); there is one shared Docker engine owned by the operator.

## Security model

- **No secrets in the repository.** Workflow exports contain no credential values. Operator secrets live in `~/factory-runtime/` with mode 600, in n8n's encrypted store, or in the operator's secret store. Evidence files are sanitized.
- **Separate identities.** The owner credential drives lifecycle workflows. A bot identity (`moha4733-factory-bot`) authors branches and pull requests. The runner account has no admin, no Docker socket and no host credentials.
- **Humans decide.** Approval is an explicit comment from the configured Product Owner account ID. Merge is human-only, and no workflow has a merge operation. Specifications are bound to an immutable comment ID, so a later specification invalidates earlier approval.
- **Fail closed.** Incomplete comment history, edited evidence, bot or App-authored evidence, oversized inputs and missing data all deny rather than guess. Credential-like text is refused before it can enter a prompt.
- **Advisory review only.** The review comment is headed "Advisory AI review, not an approval", is marked by the head SHA and the bot's account ID, and cannot approve or merge. Only a marker from the factory bot counts, so a forged marker from another user is ignored and the same SHA is not reviewed twice.
- **Untrusted diffs.** The diff is sent to the model as data in a separate message, output is validated against a schema, and rendered text is escaped.
- **Original PropertyScout untouched.** The factory targets this repository only. The `application/` directory is a copy imported from the original; the original repository and database are never written to.

## Usage

1. A human files an Issue from `.github/ISSUE_TEMPLATE/basic-a-task.yml` with `factory:ideas`. It needs an `Acceptance criteria` list and the submission attestation.
2. **Refine Task** posts a specification comment. Add `factory feedback <text>` to request a revision. Each revision gets a new comment ID, so earlier approval stops applying.
3. Approve with a new, unedited comment `factory approve <spec-comment-id>`.
4. **Start Task** posts a handoff. With automatic start on, it submits the run to the runner and the Issue moves to Building. With it off, a collaborator starts it manually with `factory start <spec-comment-id> <run-id> <branch>`.
5. If the agent asks a question, it appears on the Issue. Answer with `factory answer <run-id> <question-id>` followed by the answer on the next lines.
6. **Collect Results** delivers the branch and opens a pull request that says `Closes #<issue>`. The Issue moves to Your QA.
7. Review the pull request, including its validation section and any warning, and merge it yourself.
8. **Track Pull Requests** sets `factory:done` after the human merge, and **Sync Project Status** moves the card on Project #6.

To stop automatic execution, switch `automatic_start_enabled` to `false` with the operator script (`basic-b-switch.sh`), then confirm with the status checks described in the workflow README.

## What has been verified

| Result | Evidence |
|---|---|
| Five qualifying real tasks (Issues #35, #38, #45, #47, #50) went from Issue to a bot-created, human-merged PR with an automatic Done transition, with interventions listed honestly | [five-real-tasks-reconciliation-2026-12-15.md](factory/docs/evidence/five-real-tasks-reconciliation-2026-12-15.md) |
| Container isolation of the coding agent | `adv02-docker-isolation-2026-12-14.json`, `container-demo-issue-47-2026-12-14.json` |
| Live Flagged failure and recovery | [flagged-live-recovery-issue-50-2026-12-15.md](factory/docs/evidence/flagged-live-recovery-issue-50-2026-12-15.md) |
| Advisory review on PR #63, with author, head-SHA marker and no duplicate after two later cycles | [advisory-review-pr-63-2026-12-15.md](factory/docs/evidence/advisory-review-pr-63-2026-12-15.md) |
| Issue #62 / PR #63: all eight acceptance criteria checked (6 fully, 2 in an isolated harness only); PR merged by the human Product Owner at 22:22:16 UTC; `factory:done` set at 22:26:24 UTC; Project #6 card showed Done at about 22:28 UTC | [pr-63-qa-2026-12-15.md](factory/docs/evidence/pr-63-qa-2026-12-15.md), [task-reconciliation.md](factory/docs/task-reconciliation.md) |
| Sync Project Status live run on Project #6 (in-sync board: no writes) | [workflows README](factory/workflows/README.md) |

## Pending checks and known limitations

- **PENDING: Expo/Metro and phone check for PR #63.** The screen behavior (error shown under the phone field, formatted number submitted) was tested only in a harness with stand-ins for `react-native` and a mocked service. Rendering and layout in Expo/Metro and on a real phone have **not** been verified, and the CommonJS `phoneField.js` imported from an ES module screen has been tested only with esbuild, not Metro. The specification assigns this check to the Product Owner after merge.
- **Done transition for Issue #62 (VERIFIED).** The PR was merged at 22:22:16 UTC, the Issue closed at 22:22:17, `factory:your-qa` became `factory:done` at 22:26:24 UTC, and the Project #6 card showed Done at about 22:28 UTC. Label events name the owner account as actor, so they cannot alone prove that the tracker and not a person made the change.
- **PENDING: live run metrics for Issue #57.** The runner stores per-run metrics (`GET /metrics`, bearer token required). Its controlled tests passed (see `factory/runner/verification.md`), but no live metrics from the real runs for #57, #60 or #62 were collected, because that needs the runner token and access to the runner's state directory.
- **PENDING:** the live ruleset on `main` and the exact branch-protection settings.
- **PENDING:** whether the `Review Pull Request` workflow handles more than 100 pull requests or comments (not verified to paginate).
- **Advisory review quality.** On PR #63 the `llama3.2:3b` review listed 10 findings (5 distinct) and none was a real defect; seven items were false positives, one was misattributed, and one was a minor true point about missing documentation. Treat it as a hint, not a verdict. Review execution status is not stored, so success is inferred from the posted comment.
- **Native tests.** The runner's sandbox tests need macOS `sandbox-exec`; they fail rather than skip when it cannot launch.
- **Resources.** The host has 8 GB of RAM and no swap. The 3B model needs about 4.3 GB when loaded, and with Docker running the free memory dropped to about 11% during one review. Keep this in mind before running other heavy work at the same time.
- **`node --test <directory>`** fails on Node 24 (a directory is read as a module). The runner uses explicit test files, so it is unaffected.

## The OpenAI experiment

The factory keeps **Ollama (`llama3.2:3b`)** as its review model. A benchmark of OpenAI `gpt-6.1-terra` for the advisory review was prepared (one request, 1,000 output tokens, `store: false`, no retries, strict structured output, no tools) and run twice. Both attempts reached the OpenAI API and were rejected with **HTTP 401, "Missing bearer or basic authentication in header"**. No model output, token usage or cost was obtained, and no comparison was possible. The likely cause is how the n8n Header Auth credential fields were filled, but the credential contents were deliberately not read, so this is not confirmed. The OpenAI model was **not adopted**. The benchmark workflows remain inactive and approval is reset to `NOT_APPROVED`. See [openai-only-benchmark-attempt-pr-63-2026-12-15.md](factory/docs/evidence/openai-only-benchmark-attempt-pr-63-2026-12-15.md).

## Tests

```sh
python3 -m unittest discover -s factory/tests -v
python3 -m unittest discover -s factory/runner/tests -v
node --test factory/tests/review_pull_request.test.cjs
```

These use fixtures, spend no model tokens and make no GitHub writes. Some real-n8n suites need Docker and are opt-in. An earlier service-free run recorded 57 of 60 passing tests, with three native sandbox tests failing in a restricted workspace.

## Further reading

- [factory/workflows/README.md](factory/workflows/README.md): the workflows in detail
- [factory/workflows/review-pull-request.md](factory/workflows/review-pull-request.md): the advisory review workflow
- [factory/runner/README.md](factory/runner/README.md) and [verification.md](factory/runner/verification.md): runner contract and acceptance mapping
- [factory/docs/bootstrap.md](factory/docs/bootstrap.md): the Basic A manual bootstrap and approvals
- [factory/docs/evidence/project-setup.md](factory/docs/evidence/project-setup.md): Project #6 fields and lifecycle
- `specs/001-basic-a-factory/`: the factory specification and plan
