# Factory architecture

State checked read-only on 2026-12-15 (about 22:25 UTC): `docker ps`, the n8n workflow list, local health endpoints, the runtime directory layout (names only), the runner and workflow READMEs and recorded evidence. No secrets, credentials or tokens were opened. Only what was observed or documented is drawn; everything else is under "Verified vs pending".

## Deployed system

```mermaid
flowchart LR
  human(["Product Owner<br/>(human)"])

  subgraph GH["GitHub: moha4733/PropertyScout-AI-Factory"]
    issues["Issues with lifecycle labels<br/>factory:ideas ... factory:done"]
    prs["Pull requests<br/>factory/issue-N-... branches"]
    proj["Project #6<br/>PropertyScout - AI Factory"]
  end

  subgraph MAC["Mac host (8 GB RAM, no swap)"]
    subgraph DOCKER["Docker Desktop"]
      subgraph N8N["n8n container, port 5678, v2.45.7"]
        refine["Refine Task<br/>poll 5 min"]
        start["Start Task<br/>poll 2 min"]
        collect["Collect Results<br/>poll 2 min"]
        track["Track Pull Requests<br/>poll 5 min"]
        sync["Sync Project Status<br/>poll 5 min"]
        review["Review Pull Request<br/>poll 5 min"]
      end
      agent["Agent container<br/>image factory-agent:0.172.0<br/>started per run, none running now"]
      mproxy["Model proxy container<br/>image factory-model-proxy:1<br/>started per run, none running now"]
    end
    ollama["Ollama on host, port 11434<br/>model llama3.2:3b"]
    runner["Runner (Python), user factory-runner<br/>127.0.0.1:8081, Bearer auth<br/>container mode, one task at a time"]
  end

  subgraph OFF["Not in the production path"]
    bench1["OpenAI Benchmark<br/>inactive, manual only"]
    bench2["OpenAI-only Benchmark<br/>inactive, manual only"]
    openai["api.openai.com<br/>HTTP 401, no result"]
  end

  human -->|"creates Issue, approves spec, merges PR"| issues
  human -->|"merge"| prs
  refine -->|"read Issues, post draft, set labels"| issues
  refine -->|"draft spec via host.docker.internal:11434"| ollama
  start -->|"read approval, post run-intent and start"| issues
  start -->|"POST /tasks, Bearer token via host.docker.internal:8081"| runner
  runner -->|"re-verifies spec and approval"| issues
  runner -->|"runs the coding agent in"| agent
  agent --- mproxy
  collect -->|"GET result, POST delivery"| runner
  collect -->|"create PR, bot credential factory-pr-bot"| prs
  track -->|"read PRs and merge timeline, set Your QA or Done"| issues
  track --> prs
  sync -->|"label to Status, credential factory-project-sync"| proj
  review -->|"read open factory PRs and diff"| prs
  review -->|"review request"| ollama
  review -->|"post advisory comment with head SHA marker"| prs

  bench1 -.->|"manual run"| openai
  bench2 -.->|"manual run"| openai

  classDef off fill:#eeeeee,stroke:#999999,color:#555555,stroke-dasharray: 5 5;
  class bench1,bench2,openai off;
```

Notes on the diagram:

- The six production workflows are active in n8n: Refine Task, Start Task, Track Pull Requests, Collect Results, Sync Project Status and Review Pull Request. Start Task and Collect Results poll every 2 minutes; the other four every 5 minutes.
- The n8n container reaches Ollama and the runner on the host through `host.docker.internal`. The runner itself listens on loopback only.
- Bot identities (by name only): `factory-pr-bot` creates delivery PRs and attaches PR labels; `factory-project-sync` updates Project #6 Status; the Issue/comment credential belongs to the owner credential `factory-basic-a-main-github`; the runner has its own bearer token credential `factory-runner-token`. Review comments are posted by the factory bot account (verified for PR #63).
- No merge capability exists in n8n or the runner. Merging stays with the Product Owner.
- The two OpenAI benchmark workflows are inactive, manual only, exist only in n8n (their source is not in this repository) and are not part of the production path. The only paid request attempts returned HTTP 401, so there is no benchmark result. Ollama stays the model for refinement and review.

## Issue lifecycle

```mermaid
flowchart TD
  ideas["factory:ideas<br/>human creates Issue"] --> refining["factory:refining<br/>Refine Task claims it"]
  refining --> waiting["factory:waiting-for-you<br/>draft posted, questions open"]
  refining --> ready["factory:ready-for-approval<br/>draft posted"]
  waiting -->|"factory feedback"| refining
  ready -->|"factory feedback"| refining
  waiting -->|"human: factory approve spec-id"| approved["factory:approved"]
  ready -->|"human: factory approve spec-id"| approved
  approved -->|"Start Task: run-intent, POST /tasks, HTTP 202"| building["factory:building<br/>runner executes in agent container"]
  building -->|"Collect Results: delivery and PR with Closes #N"| building
  building -->|"failed, timed out, interrupted"| stuck["factory:stuck"]
  building -->|"agent asks a question"| waiting
  building -->|"Track Pull Requests: non-draft linked PR"| qa["factory:your-qa"]
  qa -->|"closed unmerged"| waiting
  qa -->|"human merges PR"| done["factory:done"]
  stuck -->|"only Done, if every linked PR passes completion checks"| done
  review2["Review Pull Request<br/>advisory comment, not an approval"] -.->|"comments on the PR, no label change"| qa
```

Human gates are `factory approve <spec-comment-id>` (stable account ID, unedited comment) and the merge. A flagged delivery additionally gets the `factory:flagged` PR label; it is a warning, not a lifecycle state.

## Verified vs pending

| Item | Status | Basis |
|---|---|---|
| n8n container up, port 5678, healthz 200 | Verified (22:25 UTC) | `docker ps`, curl |
| Six workflows active, polling intervals as drawn | Verified | n8n workflow list, schedule nodes in the exported JSON |
| Ollama on host, `/api/version` 200, `llama3.2:3b` installed | Verified | curl, Ollama tags earlier in the day |
| Runner on 8081, answers 401 without a token, runs as `factory-runner` | Verified | curl, process list |
| Runner in container mode with agent and proxy images present | Verified for images only (`factory-agent:0.172.0`, `factory-model-proxy:1`) | `docker images`; container-mode runs recorded in ADV-02 evidence and PR #48 |
| Agent and proxy containers running now | Not running (started per run) | `docker ps` shows only `n8n` |
| Review Pull Request posts one advisory comment per head SHA, no duplicate on later cycles | Verified on PR #63 | `advisory-review-pr-63-2026-12-15.md` |
| Done after human merge | Verified for #62: merged 22:22:16 UTC, `factory:done` at 22:26:24 UTC, Project #6 card Done at about 22:28 UTC | Issue timeline and `gh project item-list`; see `pr-63-qa-2026-12-15.md` |
| OpenAI benchmark workflows inactive, manual only | Verified in n8n at the time of writing. Their source is deliberately **not** committed to this repository | n8n workflow list |
| OpenAI result | None: HTTP 401 on both attempts | `openai-only-benchmark-attempt-pr-63-2026-12-15.md` |
| Real Expo/Metro rendering and phone check of PR #63 | Pending | Product Owner after merge |
| Automatic start/collect still enabled (`automatic_start_enabled`) | Not rechecked here | memory note says a switch script toggles it; value not read |
| Credential scopes, token expiry (project-sync token expires 2027-01-14) | Documented, not re-verified here | runtime setup notes |
