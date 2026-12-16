# Visual documentation

Screenshots of the running AI Factory, captured on **2026-12-16 (about 12:15 to 12:30 CET)** from the live system: the n8n instance at `localhost:5678`, Docker Desktop and github.com. Nothing here is generated or mocked up. The Mermaid diagrams in [architecture.md](architecture.md) are drawn from the workflow exports; the n8n captures below are n8n's own view of the deployed workflows.

Every image was cropped to the application content (no browser toolbar, bookmarks or profile area, no unrelated applications) and checked for credentials, tokens and environment values. None is visible. n8n credentials appear only as names inside nodes, and no node or credential panel was opened.

## 1. n8n overview

![n8n overview with the six factory workflows Published](screenshots/n8n-00-overview-six-published.png)

All six factory workflows are listed as **Published** (active): Refine Task, Review Pull Request, Start Task, Sync Project Status, Collect Results and Track Pull Requests. The two "Review Pull Request - OpenAI … Benchmark" workflows are inactive records of the unsuccessful benchmark described in the [README](../../README.md#openai-review-benchmark-unsuccessful). The other workflows on the instance are unrelated to the factory and are not shown.

## 2. The six deployed workflows (Fit View)

Each image is the full canvas with the workflow name and the publish status in the header. Node counts match the deployed exports.

| # | Workflow | Nodes | n8n id |
|---|---|---|---|
| 1 | Refine Task | 15 | `vbasfFNE8atSJ057` |
| 2 | Start Task | 23 | `063WfIEJQxqCFnrV` |
| 3 | Collect Results | 34 | `HEQZ2VOKfCelunlj` |
| 4 | Track Pull Requests | 13 | `koWohwEcy4LaNU2e` |
| 5 | Sync Project Status | 9 | `projSyncVerify01` |
| 6 | Review Pull Request | 20 | `AwI3o6PVHTOgCsyw` |

### Refine Task
![Refine Task canvas](screenshots/n8n-01-refine-task.png)

Issue refinement with the local model: read Ideas Issues and comments, claim, build the prompt, call Ollama, validate and render the specification, publish the draft and set the label.

*Capture note.* The header of this image shows the button **Publish** instead of **Published**. During capture preparation an automated keystroke mistake saved an accidental draft of this workflow (one node moved). The draft was discarded with n8n's own **Version history → Restore version** on the published version `7334bad9`. The restore wrote a new draft that is identical in content, which is why the editor still offers Publish. The workflow was not republished: the published version, its nodes, connections and credential references were verified unchanged, and it remained active and kept running (see the overview above, where it is Published).

### Start Task
![Start Task canvas](screenshots/n8n-02-start-task.png)

Selects an approved Issue, records the approval, submits to the runner (automatic start and continuation branches) and sets the Building state.

### Collect Results
![Collect Results canvas](screenshots/n8n-03-collect-results.png)

The largest workflow. It reads the run result, decides the outcome, requests delivery, creates the pull request with the bot credential, applies the `factory:flagged` label and posts the Issue comment. Two detail views at higher zoom:

![Collect Results, middle part](screenshots/n8n-03-collect-results-detail-middle.png)

*Left to right: result read, outcome decision, delivery and question branches, pull request planning and creation.*

![Collect Results, right part](screenshots/n8n-03-collect-results-detail-right.png)

*Pull request confirmation, the Flagged label branch and the final comment and label update.*

### Track Pull Requests
![Track Pull Requests canvas](screenshots/n8n-04-track-pull-requests.png)

Binds each factory pull request to its Issue, reads reviews and timeline, derives the lifecycle state (Your QA, Done) and updates the label.

### Sync Project Status
![Sync Project Status canvas](screenshots/n8n-05-sync-project-status.png)

Mirrors the Issue lifecycle labels to the Status field of Project #6 (read Issues and Project, plan, ensure the card, set Status, assert).

### Review Pull Request
![Review Pull Request canvas](screenshots/n8n-06-review-pull-request.png)

Advisory review of factory pull requests: validates configuration, selects unreviewed PRs, reads the linked Issue, approved specification and diff, asks the local model and posts an advisory comment that never approves or merges.

## 3. Infrastructure

![Docker Desktop with the running containers](screenshots/docker-desktop-running-containers.png)

Docker Desktop with **Only show running containers** on: `factory-model-proxy` (the model proxy that holds the key) and the compose project that contains the `n8n` container. The Engine is running. The same state is confirmed from the command line (`docker ps`: `n8n` and `factory-model-proxy` up). The filter was switched off again afterwards.

## 4. GitHub Project #6 board

![Project #6 board, Ideas to Your QA](screenshots/github-project-6-board-ideas-to-your-qa.png)

![Project #6 board, Refining to Done](screenshots/github-project-6-board-refining-to-done.png)

The "PropertyScout — AI Factory" Backlog board in Board layout with the lifecycle columns Ideas, Refining, Ready for approval, Approved, Building, Waiting for you, Stuck, Your QA and Done. The board is wider than the screen, so it is shown in two parts. Done holds 14 completed tasks (for example Issues #35, #38, #45, #47, #50, #57, #60, #62 and #66). The remaining cards are bootstrap items in Ideas and Issue #41 in Stuck, as recorded in [task-reconciliation.md](task-reconciliation.md). Status is kept in step with the lifecycle labels by [Sync Project Status](#sync-project-status).

## 5. An approved Issue

![Issue #66 with acceptance criteria](screenshots/github-issue-66-approved-acceptance-criteria.png)

Issue [#66](https://github.com/moha4733/PropertyScout-AI-Factory/issues/66), "Show free investor seats on the map marker": the approved specification with its numbered acceptance criteria, scope and exclusions, the Product Owner's submission checkbox, the label `factory:done`, the Project card at Done and the linked pull request #69.

## 6. Automatically generated pull requests

![PR #69 created by the factory bot](screenshots/github-pr-69-auto-generated-summary.png)

Pull request [#69](https://github.com/moha4733/PropertyScout-AI-Factory/pull/69) (Issue #66), opened by the factory bot: "Closes #66", an implementation summary derived by the runner from Git, and the run id, branch and commits. Its advisory AI review comment reads "AI review unavailable for this commit" (the reason is not shown in the comment), so PR #63 is used below as the example of a complete review.

![PR #63 validation and provenance](screenshots/github-pr-63-validation-and-provenance.png)

Pull request [#63](https://github.com/moha4733/PropertyScout-AI-Factory/pull/63) (Issue #62): independent validation (`Status: passed`, profile `application`, `application_tests` passed with exit code 0), provenance links to the specification and the Product Owner approval, and the statement that a human must review and merge.

![PR #63 advisory AI review](screenshots/github-pr-63-advisory-ai-review.png)

The same pull request with the factory bot's comment "Advisory AI review, not an approval". The list repeats several findings; that is the output as posted by the small local model, recorded as it is. It is advice only and does not approve or merge. See [advisory-review-pr-63-2026-12-15.md](evidence/advisory-review-pr-63-2026-12-15.md). The CodeRabbit comment above it is an unrelated third-party notice that no automatic review ran.

## Limitations and missing evidence

- **Runner health and authenticated metrics: not captured.** At capture time nothing listened on `127.0.0.1:8081` (connection refused; the runner runs as the separate macOS user `factory-runner` and was not running). Starting it would have changed the running environment, which was out of scope, and reading `/metrics` needs the runner bearer token, which was deliberately not used. The earlier sanitized metrics record is [runner-metrics-2026-12-16.md](evidence/runner-metrics-2026-12-16.md).
- **Refine Task** shows Publish instead of Published (see the capture note above); the overview shows it Published.
- **Collect Results and Review Pull Request** are wide; Fit View makes small labels, so Collect Results has two detail views. All images are full resolution (2,880 px wide) and are legible when opened directly.
- The Project #6 board was captured at reduced browser zoom so that all columns fit; browser zoom was reset afterwards.
- No AI model call, deployment, workflow edit, publish or credential change was made for these captures.
