# PropertyScout AI Factory

A human-supervised pipeline that turns a GitHub Issue into a reviewed pull request. A local model refines the Issue into a specification, a human approves it, a sandboxed coding agent implements it, the runner validates and delivers a branch, and a human reviews and merges. The factory never merges anything itself.

The repository contains the factory (`factory/`), its specification (`specs/`) and a copy of the PropertyScout mobile app (`application/`) that the factory works on. The original PropertyScout repository and database are never modified; the copy under `application/` is the only application code the factory touches.

**Where data goes.** The factory is not fully local. GitHub holds Issues, branches and pull requests. Ollama (`llama3.2:3b`, on the host) does specification refinement and the advisory pull request review. The coding agent (Codex) calls the OpenAI API, but only through a model proxy container that holds the API key; in container mode, which is the deployed mode, the agent container and the runner never see the key.

Status words: **Verified** means checked and recorded in this repository or in a dated live check. **Pending** means not yet verified.

## Contents

[Overview](#overview) · [Architecture](#architecture) · [The six workflows](#the-six-workflows) · [The runner](#the-runner) · [Security](#security) · [Setup and usage](#setup-and-usage) · [Results](#results) · [Limitations](#limitations-and-pending-checks) · [OpenAI benchmark](#openai-review-benchmark-unsuccessful) · [Tests](#tests) · [Further reading](#further-reading)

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
| [Review Pull Request](factory/workflows/review-pull-request.md) | 5 min | One advisory Ollama review per bot PR head SHA; skips diffs over 20,000 characters |

No workflow has a merge operation, and none saves execution data.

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
- **Metrics.** Live values for the real runs have **not** been collected (pending). Controlled tests are in [verification.md](factory/runner/verification.md).

## Security

- **No secrets in the repository.** Exports carry no credential values; evidence files are sanitized.
- **Humans decide.** Approval is an unedited `factory approve <spec-comment-id>` comment from the configured Product Owner account ID; merge is human-only.
- **Fail closed.** Incomplete history, edited evidence, bot or App evidence and oversized input are denied. Credential-like text is refused before it enters a prompt.
- **Advisory review only.** The comment is headed "Advisory AI review, not an approval", is marked with the head SHA, and only a marker from the factory bot counts.
- **Untrusted diffs.** The diff is sent as data in a separate message, output is schema-validated and rendered text is escaped.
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

`main` needs a ruleset that blocks direct pushes and requires an approving review. Its live configuration is **pending**.

## Setup and usage

Setup is manual and reviewed; nothing here runs from the repository. Requirements: macOS with Docker Desktop, the n8n container, Ollama with `llama3.2:3b`, Python 3.12+, Node.js and Codex CLI (checked against 0.172.0). Runner installation and the Docker setup are in [factory/runner/README.md](factory/runner/README.md).

1. A human files an Issue from `.github/ISSUE_TEMPLATE/basic-a-task.yml` with `factory:ideas`.
2. Refine Task posts a specification; `factory feedback <text>` requests a revision.
3. Approve with `factory approve <spec-comment-id>`.
4. Start Task submits the run; Codex works in a container; the runner validates and delivers.
5. Answer agent questions with `factory answer <run-id> <question-id>`.
6. Review the pull request, including its validation section and the advisory review, and merge it yourself. Track Pull Requests then sets Done.

## Results

Eight Issues have been delivered. Delivery is classified by who added commits to the PR and whether the run needed help:

| Class | Meaning | Issues (PR) |
|---|---|---|
| A. Automatic | The PR holds only the runner's commit; the run needed no human recovery | #47 (#48), #57 (#59), #62 (#63) |
| B. Automatic PR, human-assisted run | Only the runner's commit, but a human had to intervene in the run or the platform (relabelling, a second approval, operator recovery, a credential fix) | #35 (#37), #50 (#51) |
| C. Human-completed | A human added commits to the delivered PR before merge | #38 (#39), #45 (#46), #60 (#61) |

Task #50 first failed delivery because of a credential binding (fixed by a human in PR #52) and then recovered by itself; #35 needed a retry with a new specification and approval. Full per-task criteria, evidence and limits are in [factory/docs/task-reconciliation.md](factory/docs/task-reconciliation.md).

| Verified result | Evidence |
|---|---|
| Five qualifying real tasks (#35, #38, #45, #47, #50) | [five-real-tasks-reconciliation](factory/docs/evidence/five-real-tasks-reconciliation-2026-12-15.md) |
| Container isolation of the agent | [adv02-docker-isolation](factory/docs/evidence/adv02-docker-isolation-2026-12-14.json), [container demo](factory/docs/evidence/container-demo-issue-47-2026-12-14.json) |
| Live Flagged failure and recovery | [flagged-live-recovery-issue-50](factory/docs/evidence/flagged-live-recovery-issue-50-2026-12-15.md) |
| Advisory review on PR #63: bot author, head-SHA marker, no duplicate | [advisory-review-pr-63](factory/docs/evidence/advisory-review-pr-63-2026-12-15.md) |
| Issue #62: 6 of 8 criteria verified outright, 2 in an isolated harness; merged 22:22:16 UTC; `factory:done` 22:26:24 UTC; Project #6 card Done about 22:28 UTC | [pr-63-qa-2026-12-15](factory/docs/evidence/pr-63-qa-2026-12-15.md) |

## Limitations and pending checks

- **Pending: Expo/Metro and a real-phone check for PR #63.** The UI behavior was tested only in a harness with stand-ins and a mocked service ([harness](factory/docs/evidence/pr-63-qa-harness/README.md)). Metro's handling of the CommonJS import was not tested. The specification assigns this check to the Product Owner.
- **Pending: live run metrics** for #57, #60 and #62 (needs the runner token and state directory).
- **Pending:** the live ruleset on `main`; the effective scope of each credential.
- **Pagination.** Refine, Start and Collect treat 100 or more comments, or a next-page link, as an incomplete history and refuse or skip the Issue. Track Pull Requests refuses to update when comments or the PR timeline continue on a further page. Sync refuses more than 100 Issues or items. Review Pull Request is the only workflow using n8n's pagination option; it was checked against a mock but **not verified to advance past page one**.
- **Review quality.** On PR #63 the `llama3.2:3b` review listed 10 items (5 distinct); none was a real defect. It is a hint, not a verdict. Review execution status is not stored, so success is inferred from the posted comment.
- **Resources.** The host has 8 GB of RAM and no swap; the model needs about 4.3 GB when loaded, and free memory dipped to about 11 % during one review.
- **Native tests** need macOS `sandbox-exec`. `node --test <directory>` fails on Node 24; the runner uses explicit test files.

## OpenAI review benchmark (unsuccessful)

Ollama stays the review model. A benchmark of OpenAI `gpt-6.1-terra` for the review step was prepared (one request, 1,000 output tokens, `store: false`, no retries, strict structured output, no tools). Three start attempts were made: one aborted before any workflow step ran (a port clash in the CLI process; nothing sent), and **two requests reached the OpenAI API, both rejected with HTTP 401** ("Missing bearer or basic authentication in header"). No model output, token counts or comparison exist. The likely cause is the n8n Header Auth credential fields, which was not confirmed because the credential was not read. **Cost was not verified**: a 401 should not be billed, but the OpenAI usage page was not checked. The benchmark workflows were imported into n8n as inactive and are not part of this repository. Details: [openai-only-benchmark-attempt-pr-63-2026-12-15.md](factory/docs/evidence/openai-only-benchmark-attempt-pr-63-2026-12-15.md). This is separate from Codex's production use of OpenAI through the proxy.

## Tests

```sh
python3 -m unittest discover -s factory/tests -v
python3 -m unittest discover -s factory/runner/tests -v
node --test factory/tests/review_pull_request.test.cjs
```

These use fixtures, spend no model tokens and make no GitHub writes. A service-free run recorded 57 of 60 passing, with three native sandbox tests failing in a restricted workspace ([workflows README](factory/workflows/README.md)).

## Further reading

- [factory/docs/architecture.md](factory/docs/architecture.md): diagrams
- [factory/docs/task-reconciliation.md](factory/docs/task-reconciliation.md): tasks, criteria, evidence
- [factory/runner/README.md](factory/runner/README.md) and [verification.md](factory/runner/verification.md): runner contract and acceptance mapping
- [factory/docs/bootstrap.md](factory/docs/bootstrap.md): the manual bootstrap and approvals
- [factory/docs/evidence/project-setup.md](factory/docs/evidence/project-setup.md): Project #6 fields and lifecycle
- `specs/001-basic-a-factory/`: specification and plan
