# Factory architecture

This page describes the designed and deployed structure of the factory. It is drawn from the workflow exports, the [runner documentation](../runner/README.md) and recorded evidence. Time-dependent observations (what was running on a given day, versions, memory) are deliberately kept out of the diagram; the dated checks are listed at the end.

Screenshots of the deployed workflows and the running factory are in [visual-documentation.md](visual-documentation.md).

## System

```mermaid
flowchart LR
  human(["Product Owner<br/>(human)"])
  op(["Operator<br/>(human)"])

  subgraph GH["GitHub: PropertyScout-AI-Factory"]
    issues["Issues with lifecycle labels"]
    branches["Branches factory/run-id"]
    prs["Pull requests"]
    proj["Project #6 board"]
  end

  subgraph HOST["Mac host"]
    ollama["Ollama<br/>llama3.2:3b"]

    subgraph RUN["Runner, user factory-runner, 127.0.0.1:8081, bearer auth"]
      api["HTTP API<br/>tasks, results, delivery, questions"]
      state[("Persistent state<br/>SQLite: tasks, sessions,<br/>metrics.sqlite")]
      metrics["GET /metrics<br/>per-run measurements"]
      validate["Independent validation<br/>copy of changed files,<br/>sandbox-exec, node --test, Python checks"]
      deliver["Branch delivery<br/>push factory/run-id only,<br/>write-only token"]
    end

    subgraph DOCKER["Docker Desktop"]
      subgraph N8N["n8n container"]
        refine["Refine Task"]
        start["Start Task"]
        collect["Collect Results"]
        track["Track Pull Requests"]
        sync["Sync Project Status"]
        review["Review Pull Request"]
      end
      agent["Agent container<br/>Codex, per run, no key,<br/>internal network"]
      mproxy["Model proxy container<br/>holds the API key,<br/>forwards POST /v1/responses only"]
    end
  end

  openai["OpenAI API<br/>api.openai.com"]

  human -->|"files Issue, approves spec, merges"| issues
  human -->|"reviews and merges"| prs
  op -->|"reads"| metrics

  refine -->|"read Issues, post draft, set labels"| issues
  refine -->|"draft specification"| ollama
  start -->|"check approval, handoff, labels"| issues
  start -->|"POST /tasks"| api
  collect -->|"GET result, POST delivery"| api
  collect -->|"open PR as bot"| prs
  track -->|"set Your QA or Done"| issues
  track -->|"read PR and merge timeline"| prs
  sync -->|"label to Status"| proj
  review -->|"read PR diff and linked Issue comments"| prs
  review -->|"read approved specification"| issues
  review -->|"review request"| ollama
  review -->|"post advisory comment with head SHA marker"| prs

  api -->|"re-verify approval"| issues
  api <--> state
  api -->|"start via launcher"| agent
  agent --> mproxy
  mproxy -->|"model calls"| openai
  api --> validate
  validate --> state
  api --> deliver
  deliver --> branches
  state --> metrics
```

How to read it:

- **Where the models run.** Ollama (on the host) does specification refinement and the advisory review. The coding agent uses the OpenAI API, but only through the model proxy, which holds the key and forwards a single request type. In container mode (the deployed mode) the agent container and the runner never hold the key; the runner's non-container mode, which uses a task-scoped key, is not the deployed configuration.
- **Where the humans are.** Filing, approving (`factory approve <spec-comment-id>`) and merging are human steps. No workflow and no runner endpoint can merge.
- **What the advisory review sees.** Review Pull Request (ADV-04, deployed 16 Dec 2026) reads the linked Issue's comments, resolves the approved specification by run ID, approval comment and start record, and sends criteria and diff to Ollama as separate untrusted fields; criteria it cannot verify are marked, and an unresolvable specification is reported as `Not performed`. `llama3.2:3b` gives weak results here (everything `unverifiable` on PR #69), so the section is a pointer and acceptance is decided by a human.
- **Validation before delivery.** The runner validates the agent's result itself, in a sandbox, before a branch can be delivered. A run is `succeeded` only after validation passes or is not applicable.
- **State and metrics.** Task records, sessions and per-run measurements are persisted in SQLite in the runner's state directory. `GET /metrics` exposes the per-run measurements to a caller with the bearer token. No workflow in this repository calls it; it is an operator read.
- **Delivery.** A separate write-only token pushes exactly `factory/<run-id>`. The bot account then opens the pull request through Collect Results.
- **Polling.** Start Task and Collect Results poll every 2 minutes; the other four workflows every 5 minutes. The n8n container reaches Ollama and the runner on the host through `host.docker.internal`.
- **Identities** (by name only): `factory-pr-bot` opens PRs and posts the advisory comment; `factory-project-sync` updates Project #6; `factory-basic-a-main-github` is the owner credential for Issue operations; `factory-runner-token` is the runner bearer token in n8n.

The OpenAI benchmark workflows were an inactive, manual experiment that is **not** part of this system and not part of this repository; see the [benchmark evidence](evidence/openai-only-benchmark-attempt-pr-63-2026-12-15.md).

## Issue lifecycle

```mermaid
flowchart TD
  ideas["factory:ideas<br/>human files Issue"] --> refining["factory:refining<br/>Refine Task drafts"]
  refining --> waiting["factory:waiting-for-you<br/>questions open"]
  refining --> ready["factory:ready-for-approval<br/>draft posted"]
  waiting -->|"factory feedback"| refining
  ready -->|"factory feedback"| refining
  waiting -->|"human approves"| approved["factory:approved"]
  ready -->|"human approves"| approved
  approved -->|"Start Task: HTTP 202"| building["factory:building<br/>runner executes"]
  building -->|"agent asks a question"| waiting
  building -->|"failed, timed out, interrupted"| stuck["factory:stuck"]
  building -->|"validated branch delivered, PR opened"| qa["factory:your-qa"]
  qa -->|"closed unmerged"| waiting
  qa -->|"human merges"| done["factory:done"]
  stuck -->|"only Done, if every linked PR passes completion checks"| done
```

A flagged delivery additionally carries the `factory:flagged` PR label. It is a warning, not a lifecycle state. The advisory review comments on the PR and never changes a label.

## Verification status

Checked read-only on 15 and 16 Dec 2026; these are dated observations, not part of the design.

| Item | Status | Basis |
|---|---|---|
| Six workflows active with the intervals shown | Verified | n8n workflow list and the schedule nodes in the exported JSON |
| n8n, Ollama and the runner answered on their local ports; the runner returned 401 without a token | Verified (22:25 UTC) | health requests |
| Review posts one advisory comment per head SHA, no duplicate on later cycles | Verified on PR #63 | [advisory-review-pr-63](evidence/advisory-review-pr-63-2026-12-15.md) |
| Done after a human merge | Verified for Issues #62 and #66 | [pr-63-qa](evidence/pr-63-qa-2026-12-15.md); Issue #66 `factory:done` 10:26:33 UTC, 2 min 20 s after the 10:24:12 UTC merge, Project #6 card Done |
| Renewed approval gets a fresh handoff (Start Task, PR #68) | Verified live on Issue #66 run `issue-66-7766429835`; offline tests cover reapproval, ordering and duplicates | [task-reconciliation](task-reconciliation.md) |
| Acceptance-criteria review (PR #67, fix in PR #70) | Ran live once on PR #69 and was rejected by its own validation; the PR #70 fix is verified with fixtures only, not re-run live | [review-pull-request](../workflows/review-pull-request.md) |
| Physical iPhone QA of `application/` against an isolated mock backend | Reported passed by the Product Owner; mock log confirms two accepted submissions | [mobile-qa](evidence/mobile-qa-2026-12-16.md) |
| Readiness check of services, deployed runner code and rulesets | Verified 16 Dec 2026; the runner state directory and authenticated metrics were not readable | [exam-readiness-check](evidence/exam-readiness-check-2026-12-16.md) |
| Container mode, proxy-only egress, key held only by the proxy | Verified in earlier runs and evidence | [adv02-docker-isolation](evidence/adv02-docker-isolation-2026-12-14.json), [container demo](evidence/container-demo-issue-47-2026-12-14.json) |
| Agent and proxy images exist locally | Verified (`factory-agent`, `factory-model-proxy`) | `docker images` |
| Live values from `GET /metrics` | Verified by the Product Owner on 16 Dec 2026: 5 runs, all identified (#60, #62 and three for #66; none for #57), 4 succeeded, 1 failed, 3 deliveries; reported, not re-read by the assistant | [runner-metrics](evidence/runner-metrics-2026-12-16.md) |
| Rulesets on `main`: pull request required with zero approving reviews; only the admin role may update `main`; bot has `write` only; auto-merge off | Verified from the GitHub API on 15 Dec 2026; not tested by attempting a merge | repository rulesets, see the README |
| Value of `automatic_start_enabled`, credential scopes and expiry | **Pending**, documented but not re-checked | operator notes, runner README |
| Mermaid rendering | See the checks recorded in the pull request | syntax check, GitHub preview |
