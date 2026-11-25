# Basic A n8n workflows

These are the three reviewed workflow exports. They are inactive, contain no credential values, and must not be imported until their source revision has been reviewed and merged. Import manually into isolated test n8n, bind the test-only GitHub API credential in n8n, configure the repository and Product Owner account ID, then activate the schedules. Keep Ollama at `http://host.docker.internal:11434/api/generate` in the isolated Docker environment.

The workflow JSON intentionally leaves GitHub credentials unbound. Do not paste tokens into node parameters. The existing `factory-t004-test-github` credential is restricted to the test repository; it cannot be used to test the production repository. Keep the Product Owner account ID in the `Inputs` node and verify it before activation.

## How the factory runs

1. A human creates an Issue from `.github/ISSUE_TEMPLATE/basic-a-task.yml` and applies `factory:ideas`. `Refine Task` discovers it on its five-minute poll; no `factory refine` command is needed. It claims the Issue by moving it to `factory:refining`, sends bounded Issue text to local Ollama, validates the structured response, posts a draft comment, then sets `factory:waiting-for-you` or `factory:ready-for-approval`.
2. To refine again, the human edits the Issue body, adds feedback in its Human feedback section, and moves its lifecycle label to `factory:ideas`. Each generated specification is a GitHub comment with its own numeric comment ID. The Product Owner approves the current draft with an unedited `factory approve <spec-comment-id>` comment. Any later refinement creates a new ID, so prior approval no longer matches.
3. `Start Task` polls Ready for approval and Approved Issues. It verifies current approval and posts one handoff. To start manually, a human collaborator comments `factory start <spec-comment-id> <run-id> <branch>`. The workflow records the start and moves the Issue to Building; Codex remains a manual operator action. An Issue in Building or Your QA blocks another task from starting.
4. Put `Closes #<issue-number>` (or `Fixes`/`Resolves`) in a delivery PR body. `Track Pull Requests` discovers linked PRs on its five-minute poll. It moves a non-draft PR to Your QA, returns a closed unmerged PR to Waiting for you, and marks Done only after a current-head Product Owner review and merge by that Product Owner. It never approves or merges a PR.

The workflows preserve unrelated labels and only write a lifecycle label when it changes. Refinement claims Ideas before contacting Ollama; a failure leaves the Issue in Refining for human inspection and requeue. Saved execution data is disabled to avoid retaining Issue content and prompts in n8n history. Do not paste tokens into node parameters or enable automatic retries on mutative nodes.

`llama3.2:3b` returned schema-shaped output for the bounded local synthetic prompt check. `qwen3:4b` did not respond within the two-minute probe. Model output quality is not an approval signal; the workflow validates required fields and leaves decisions to the Product Owner.
