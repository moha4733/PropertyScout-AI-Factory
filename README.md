# PropertyScout AI Factory

A human-supervised pipeline that turns a GitHub Issue into a reviewed pull request. A local model refines the Issue into a specification, a human approves it, a sandboxed coding agent implements it, the runner validates and delivers a branch, and a human reviews and merges. The factory never merges anything itself.

The repository contains the factory (`factory/`), its historical planning artifacts (`factory/docs/history/`) and a copy of the PropertyScout mobile app (`application/`) that the factory works on. The original PropertyScout repository and database are never modified; the copy under `application/` is the only application code the factory touches.

**Where data goes.** The factory is not fully local. GitHub holds Issues, branches and pull requests. Ollama (`llama3.2:3b`, on the host) does specification refinement and the advisory pull request review. The coding agent (Codex) calls the OpenAI API, but only through a model proxy container that holds the API key; in container mode, which is the deployed mode, the agent container and the runner never see the key.

Status words: **Verified** means checked and recorded in this repository or in a dated live check. **Pending** means not yet verified.

## Contents

[Overview](#overview) · [Architecture](#architecture) · [The six workflows](#the-six-workflows) · [Specification artifacts](#specification-template-refinement-prompt-and-example) · [The runner](#the-runner) · [Security](#security) · [Setup and usage](#setup-and-usage) · [Results](#results) · [Limitations](#limitations-and-pending-checks) · [OpenAI benchmark](#openai-review-benchmark-unsuccessful) · [Tests](#tests) · [Further reading](#further-reading)

## Overview

```
Issue (human) -> Refine Task (Ollama) -> human approves -> Start Task -> runner (Codex in container, key in proxy)
  -> independent validation -> branch delivery -> Collect Results opens PR (bot) -> Track Pull Requests: Your QA
  -> advisory review (Ollama) -> human reviews and merges -> Track Pull Requests: Done
```

Each Issue carries exactly one lifecycle label, and the labels are the single source of truth:

| Label | Meaning |
|---|---|
| `factory:ideas` | Filed by a human, waiting to be refined |
| `factory:refining` | A specification is being drafted |
| `factory:waiting-for-you` | A human is needed (questions, feedback, an agent question) |
| `factory:ready-for-approval` | Specification complete |
| `factory:approved` | Approved by the Product Owner |
| `factory:building` | The runner is executing the task |
| `factory:your-qa` | A pull request awaits human review |
| `factory:stuck` | The run failed, timed out or was interrupted |
| `factory:done` | A human merged the pull request |

`factory:flagged` and `agent-question` are extra labels. Project #6 ("PropertyScout — AI Factory") mirrors the lifecycle labels as a board and never feeds back into a workflow.

## Architecture

The diagram of the deployed system and the label lifecycle are in [factory/docs/architecture.md](factory/docs/architecture.md).

| Component | Runs on | External? | Role |
|---|---|---|---|
| n8n (container, port 5678) | Docker Desktop | no | Six polling workflows |
| Ollama (port 11434) | host | no | Refinement and advisory review, model `llama3.2:3b` |
| Runner (`factory/runner`, `127.0.0.1:8081`) | host, user `factory-runner` | no | Admission, agent control, validation, delivery, metrics |
| Agent container | Docker, started per run | no | Codex edits a worktree; no key, no direct internet |
| Model proxy container | Docker | forwards to OpenAI | Holds the key; forwards only `POST /v1/responses` to `api.openai.com` |
| GitHub | cloud | yes | Issues, branches, pull requests, Project #6 |
| OpenAI API | cloud | yes | Model calls made by Codex through the proxy |

## The six workflows

Source in [factory/workflows/](factory/workflows/README.md). They are exported without credentials and bound in the n8n UI.

| Workflow | Poll | Purpose |
|---|---|---|
| Refine Task | 5 min | Ollama drafts a specification that keeps the full Issue text and a verification method per criterion |
| Start Task | 2 min | Checks the human approval, posts a handoff and, when automatic start is on, submits the run to the runner |
| Collect Results | 2 min | Reads the result, publishes agent questions, marks failures Stuck, requests branch delivery and opens the PR with `Closes #N` |
| Track Pull Requests | 5 min | Moves a linked PR to Your QA; marks Done only after a human Product Owner merge (bot, App and auto-merge evidence rejected) |
| Sync Project Status | 5 min | Mirrors the label to the Project #6 card; writes only when a card is missing or differs |
| [Review Pull Request](factory/workflows/review-pull-request.md) | 5 min | One advisory Ollama review per bot PR head SHA; skips diffs over 20,000 characters. Since 16 Dec 2026 it also checks the approved specification's acceptance criteria and marks any it cannot verify (ADV-04); `llama3.2:3b` gives weak results there (see Limitations) |

No workflow has a merge operation, and none saves execution data.

## Specification template, refinement prompt and example

| Artifact | Path | What it is |
|---|---|---|
| Issue form | [.github/ISSUE_TEMPLATE/basic-a-task.yml](.github/ISSUE_TEMPLATE/basic-a-task.yml) | The form a human uses to submit a task (label `factory:ideas`) |
| Specification template | [factory/templates/basic-a-task.md](factory/templates/basic-a-task.md) | Section skeleton: original request, user benefit, scope, exclusions, assumptions and dependencies, edge cases, acceptance criteria |
| Refinement prompt | [factory/prompts/refine-task.md](factory/prompts/refine-task.md) | Revision 2 prompt used by Refine Task. The workflow adds the JSON schema, the bounded Issue body, the original criterion IDs and verified feedback |
| Example of a generated specification | [Issue #62, specification comment](https://github.com/moha4733/PropertyScout-AI-Factory/issues/62#issuecomment-7747630196) | A real Ollama-refined specification that the Product Owner approved; it keeps the original request verbatim and adds a verification method per criterion |
| Example of a stored snapshot | [factory/specifications/issues/3/snapshots/](factory/specifications/issues/3/snapshots/00e6b13d8e0f454336e3b002b06d6736500e811f7577d9aff39f754e71fdf896.json) | The immutable snapshot format for bootstrap Issue #3. It was written by hand (`prompt_revision` `manual-bootstrap-v1`, no model), so it shows the format, not model output |

## The runner

A standard-library Python HTTP service on loopback. Every endpoint needs `Authorization: Bearer <runner token>`; the schema is [factory/runner/openapi.json](factory/runner/openapi.json).

| Endpoint | Purpose |
|---|---|
| `POST /tasks` | Admit a task after re-reading approval on GitHub (202; 403 unapproved or stale; 409 busy) |
| `GET /tasks/{run_id}` and `.../result` | Status and sanitized result |
| `POST /tasks/{run_id}/delivery` | Validate, then push only `factory/<run_id>` (never forced, never `main`) |
| `POST /tasks/{run_id}/questions/{question_id}/claim`, `/continuation`, `/release` | Agent question handling |
| `GET /metrics` | Per-run measurements: `runs_per_status`, `median_duration_seconds`, `max_duration_seconds` and the 20 most recent runs (execution, validation and delivery seconds, question and continuation counts, validation status, flag count) |

- **Persistent state.** SQLite in the runner's state directory holds task records, session data and `metrics.sqlite`. An interrupted run is never relaunched.
- **Independent validation.** Changed files are copied into a private directory and checked with `node --test` and Python checks inside a macOS `sandbox-exec` sandbox without network. A run succeeds only after validation passes. Edited existing tests and changes under `.github/` raise a flag.
- **Delivery.** A separate write-only token pushes the validated branch; a bot account then opens the PR.
- **Container isolation.** Non-root user, no capabilities, read-only root, 4 GiB, 2 CPUs, 128 PIDs, two bind mounts, no Docker socket, internal network that reaches only the proxy.
- **Metrics.** On 16 Dec 2026 the Product Owner read the live values with the bearer token: 5 runs, all identified (#60 144.07 s delivered with 1 question and 1 continuation; #62 36.58 s delivered; #66 three attempts: 1.98 s failed, 30.36 s succeeded but undelivered, 27.34 s delivered), so 4 `succeeded`, 1 `failed`, 3 deliveries averaging 2.21 s, median 30.36 s, 0 flags. Issue #57 has no record. Reported, not re-read by the assistant ([runner-metrics-2026-12-16](factory/docs/evidence/runner-metrics-2026-12-16.md)). Four successful runs but three deliveries: runner success is not end-to-end delivery. Controlled tests are in [verification.md](factory/runner/verification.md).

## Security

- **No secrets in the repository.** Exports carry no credential values; evidence files are sanitized.
- **Humans decide.** Approval is an unedited `factory approve <spec-comment-id>` comment from the configured Product Owner account ID; merge is human-only.
- **Fail closed.** Incomplete history, edited evidence, bot or App evidence and oversized input are denied. Credential-like text is refused before it enters a prompt.
- **Advisory review only.** The review runs after the PR exists, comments with the heading "Advisory AI review, not an approval" (one per head SHA, by the factory bot) and has no label, approval or merge operation. Since 16 Dec 2026 it resolves the approved specification through the run ID, approval comment and start record, sends the criteria to Ollama as separate untrusted data, requires evidence per criterion and says `unverifiable` or `Not performed` instead of guessing. It ran live once (PR #69); its own output validation first rejected the model's answer, which PR #70 fixed (verified with fixtures only). Acceptance is checked by a human.
- **Untrusted diffs.** The diff (and, in the ADV-04 export, the criteria) is sent as data in a separate field, output is schema-validated and rendered text is escaped.
- **Original PropertyScout untouched.**

Credential permissions, as recorded in the workflow documentation and the operator's notes on 15 Dec 2026 (**not re-verified in this change**; values live only in n8n or the operator's store):

| Credential | Type and scope | Used for |
|---|---|---|
| `factory-basic-a-main-github` | Owner fine-grained token; Issues read/write. It cannot read the user-owned Project #6 (GitHub limitation) | Lifecycle workflows |
| `factory-pr-bot` | Bot account, classic token with `repo` scope only (no project scope) | Creating PRs, PR labels, advisory comments |
| `factory-project-sync` | Bot account, classic token with `project` scope only; expires 2027-01-14 | Sync Project Status |
| `factory-runner-token` | n8n Header Auth with the runner bearer token | Calls to the runner |
| `FACTORY_DELIVERY_TOKEN` (runner) | Fine-grained, this repository, Contents write only | Branch delivery |
| Model key (proxy) | A file readable only by the proxy and the operator | Calls to OpenAI |

**Branch protection on `main` (read from the GitHub API on 15 Dec 2026).** Three rulesets are active, and the classic branch protection is off. "Main: pull requests only" requires a pull request and blocks deletion and non-fast-forward updates, but it requires **zero approving reviews** and no status checks. "Main: only the administrator updates" restricts updates to `main` to the repository admin role, which is the only bypass. The factory bot has `write` permission only and auto-merge is disabled, so by these rules only the administrator can land a change. This was read from the configuration, not tested by attempting a merge. The "one required approval" setup recommended in the [runner README](factory/runner/README.md) is therefore **not** what is deployed, and there is no CI or required status check.

## Setup and usage

Setup is manual and reviewed; nothing here runs from the repository. Requirements: macOS with Docker Desktop, the n8n container, Ollama with `llama3.2:3b`, Python 3.12+, Node.js and Codex CLI (checked against 0.172.0). Runner installation and the Docker setup are in [factory/runner/README.md](factory/runner/README.md).

1. A human files an Issue from `.github/ISSUE_TEMPLATE/basic-a-task.yml` with `factory:ideas`.
2. Refine Task posts a specification; `factory feedback <text>` requests a revision.
3. Approve with `factory approve <spec-comment-id>`.
4. Start Task submits the run; Codex works in a container; the runner validates and delivers.
5. Answer agent questions with `factory answer <run-id> <question-id>`.
6. Review the pull request, including its validation section and the advisory review, and merge it yourself. Track Pull Requests then sets Done.

## Results

Nine Issues have been delivered (eight reconciled on 15 Dec, #66 on 16 Dec). Delivery is classified by who added commits to the PR and whether the run needed help:

| Class | Meaning | Issues (PR) |
|---|---|---|
| A. Automatic | The PR holds only the runner's commit; the run needed no human recovery | #47 (#48), #57 (#59), #62 (#63) |
| B. Automatic PR, human-assisted run | Only the runner's commit, but a human had to intervene in the run or the platform (relabelling, a second approval, operator recovery, a credential fix) | #35 (#37), #50 (#51), #66 (#69) |
| C. Human-completed | A human added commits to the delivered PR before merge | #38 (#39), #45 (#46), #60 (#61) |

Task #50 first failed delivery because of a credential binding (fixed by a human in PR #52) and then recovered by itself; #35 needed a retry with a new specification and approval. Full per-task criteria, evidence and limits are in [factory/docs/task-reconciliation.md](factory/docs/task-reconciliation.md).

**Product changes to `application/`.** Five Issues changed the application: three helper utilities (#35 price formatter, #47 phone formatter, #50 price range formatter) and two user-visible stories (#62 optional phone check in the interest form, #66 free investor seats on the map marker). Only #62 and #66 have a visible effect and were checked on a phone. Three further stories in the planning notes (budget filter, return estimate, favourites) were **never built**.

**Human interventions, stated plainly.** The factory needs people at fixed points: filing the Issue, `factory approve`, merging, and QA on a device. Beyond those, the Issue #66 run needed: restarting the stopped model-proxy container after a Docker restart (`isolation_unavailable`), writing a second and third approval, resetting the lifecycle label by hand, a fix to Start Task (PR #68) and a redeploy of two workflows with backups, and a source synchronization of the runner clone. Earlier: a credential rebinding for #50 (PR #52) and operator recovery for #35.

| Verified result | Evidence |
|---|---|
| Five qualifying real tasks (#35, #38, #45, #47, #50) | [five-real-tasks-reconciliation](factory/docs/evidence/five-real-tasks-reconciliation-2026-12-15.md) |
| Container isolation of the agent | [adv02-docker-isolation](factory/docs/evidence/adv02-docker-isolation-2026-12-14.json), [container demo](factory/docs/evidence/container-demo-issue-47-2026-12-14.json) |
| Live Flagged failure and recovery | [flagged-live-recovery-issue-50](factory/docs/evidence/flagged-live-recovery-issue-50-2026-12-15.md) |
| Advisory review on PR #63: bot author, head-SHA marker, no duplicate | [advisory-review-pr-63](factory/docs/evidence/advisory-review-pr-63-2026-12-15.md) |
| Issue #62: 6 of 8 criteria verified outright, 2 in an isolated harness; merged 22:22:16 UTC; `factory:done` 22:26:24 UTC; Project #6 card Done about 22:28 UTC | [pr-63-qa-2026-12-15](factory/docs/evidence/pr-63-qa-2026-12-15.md) |
| Issue #66 end to end: approval, fresh handoff, container run, validation, PR #69, human merge 10:24:12 UTC, `factory:done` 10:26:33 UTC, card Done | [issue-66 run](factory/docs/evidence/issue-66-run-7765323507.md), [isolation failure](factory/docs/evidence/isolation-unavailable-issue-66-2026-12-16.md) |
| Physical iPhone QA (map callouts, navigation, price formatting, valid, invalid and empty phone, submission confirmation), isolated mock backend | [mobile-qa-2026-12-16](factory/docs/evidence/mobile-qa-2026-12-16.md) |
| Live runner metrics for #60 (144.07 s, delivered), #62 (36.58 s, delivered) and #66 (1.98 s failed; 30.36 s succeeded but undelivered; 27.34 s delivered); none for #57 | [runner-metrics-2026-12-16](factory/docs/evidence/runner-metrics-2026-12-16.md) |
| Service health, deployed runner code equal to `main`, rulesets (16 Dec 2026) | [exam-readiness-check](factory/docs/evidence/exam-readiness-check-2026-12-16.md) |

## Limitations and pending checks

- **Mobile QA used a mock backend.** The Product Owner's iPhone QA (16 Dec 2026) covered the map callouts, navigation, price formatting, valid, invalid and empty phone and the submission confirmation against an isolated mock of the three Supabase surfaces, and the iOS bundle built without errors. The real Supabase backend and Android were not tested, and a log line cannot show that an invalid-phone submission was attempted; see [mobile-qa-2026-12-16](factory/docs/evidence/mobile-qa-2026-12-16.md). The earlier harness check for PR #63 is in [pr-63-qa-harness](factory/docs/evidence/pr-63-qa-harness/README.md).
- **Pending: credential scopes.** Token scopes were not read, and the runner state directory is readable only by its service account, so a stale lock could not be checked directly. Unauthenticated `GET /metrics` returns 401 (verified). Live metrics are no longer pending; see Results.
- **Pending:** the effective scope of each credential (token scopes were not read). The `main` rulesets are verified; see Security.
- **Pagination.** Refine, Start and Collect treat 100 or more comments, or a next-page link, as an incomplete history and refuse or skip the Issue. Track Pull Requests refuses to update when comments or the PR timeline continue on a further page. Sync refuses more than 100 Issues or items. Review Pull Request is the only workflow using n8n's pagination option; it was checked against a mock but **not verified to advance past page one**.
- **Review pagination.** The new `Read linked Issue comments` node (ADV-04) uses no pagination option: it reads one page of up to 100 comments and treats a next-page link, a full page or a non-200 answer as incomplete history, so the criteria are skipped (`Not performed`).
- **Review quality.** On PR #63 the `llama3.2:3b` review listed 10 items (5 distinct); none was a real defect. On PR #69 the acceptance-criteria review marked all eight criteria `unverifiable`, including ones the diff plainly implements, and used code excerpts as evidence; the same answer was first rejected by the workflow's own validation, which PR #70 fixed and verified with fixtures only (no live re-run, because the comment for that head SHA is never replaced). The review is a hint, never a verdict. A clean review says nothing about whether an Issue is done. Review execution status is not stored, so success is inferred from the posted comment.
- **Resources.** The host has 8 GB of RAM and no swap; the model needs about 4.3 GB when loaded, and free memory dipped to about 11 % during one review.
- **Native tests** need macOS `sandbox-exec`. `node --test <directory>` fails on Node 24; the runner uses explicit test files.

## OpenAI review benchmark (unsuccessful)

Ollama stays the review model. A benchmark of OpenAI `gpt-6.1-terra` for the review step was prepared (one request, 1,000 output tokens, `store: false`, no retries, strict structured output, no tools). Three start attempts were made: one aborted before any workflow step ran (a port clash in the CLI process; nothing sent), and **two requests reached the OpenAI API, both rejected with HTTP 401** ("Missing bearer or basic authentication in header"). No model output, token counts or comparison exist. The likely cause is the n8n Header Auth credential fields, which was not confirmed because the credential was not read. **Cost was not verified**: a 401 should not be billed, but the OpenAI usage page was not checked. The benchmark workflows were imported into n8n as inactive and are not part of this repository. Details: [openai-only-benchmark-attempt-pr-63-2026-12-15.md](factory/docs/evidence/openai-only-benchmark-attempt-pr-63-2026-12-15.md). This is separate from Codex's production use of OpenAI through the proxy.

## Tests

```sh
# Python: one module at a time (the test directories are not packages, so `unittest discover` fails)
python3 -m unittest factory.tests.test_workflow_exports factory.tests.test_explicit_approval   # add any other module by name
python3 -m unittest factory.runner.tests.test_runner                                              # same, per module
# Node: explicit files (a directory argument fails on Node 24)
node --test factory/tests/review_pull_request.test.cjs
node --test application/src/utils/*.test.js
```

These use fixtures, spend no model tokens and make no GitHub writes.

**Final regression on a clean checkout of `main` (16 Dec 2026, commit `1e2f9ba`).** Review Pull Request tests 19 of 19; application utility tests 18 of 18; all ten `factory/tests` modules and eight of the nine `factory/runner/tests` modules pass. One test in the ninth, `test_metrics.test_recovery_reconciles_an_interrupted_run`, fails on this Mac only because `TMPDIR` is a symlink (`/var/folders/...` vs `/private/var/...`); with `TMPDIR` set to the resolved path the module passes. Other known environment limits: native sandbox tests need macOS `sandbox-exec` (an earlier restricted run recorded 57 of 60, see the [workflows README](factory/workflows/README.md)); `test_exactly_the_named_exports` fails in a working tree that also holds uncommitted local benchmark files; and the CI is absent (no required status checks).

## Further reading

- [factory/docs/architecture.md](factory/docs/architecture.md): diagrams
- [factory/docs/visual-documentation.md](factory/docs/visual-documentation.md): screenshots of the running factory (n8n canvases, Docker, Project #6, Issue and PR evidence)
- [factory/docs/task-reconciliation.md](factory/docs/task-reconciliation.md): tasks, criteria, evidence
- [factory/runner/README.md](factory/runner/README.md) and [verification.md](factory/runner/verification.md): runner contract and acceptance mapping
- [factory/docs/bootstrap.md](factory/docs/bootstrap.md): the manual bootstrap and approvals
- [factory/docs/evidence/project-setup.md](factory/docs/evidence/project-setup.md): Project #6 fields and lifecycle
- [factory/docs/history/](factory/docs/history/README.md): historical planning artifacts (original Basic A specification, plan, tasks and constitution; not current specifications)
