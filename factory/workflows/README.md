# Basic A n8n workflows

These are the three reviewed workflow exports. They are inactive, contain no credential values, and must not be imported until their source revision has been reviewed and merged. Import manually into the isolated test n8n first; bind a GitHub API credential in n8n and configure the `Inputs` node for the intended repository and Issue. Keep Ollama on the private local service at `http://host.docker.internal:11434/api/generate` when using the isolated Docker container.

The workflow JSON intentionally leaves GitHub credentials unbound. Do not paste tokens into node parameters. The existing `factory-t004-test-github` credential is restricted to the test repository; it cannot be used to test the production repository. Keep the Product Owner account ID in the `Inputs` node and verify it before activation.

## Run sequence

1. Create an Issue from `.github/ISSUE_TEMPLATE/basic-a-task.yml` as a human, then add `factory refine` as a human collaborator comment. Set `owner`, `repo`, and `issue_number` in `Refine Task` and run it manually. The model output is a draft. Open questions result in `factory:waiting-for-you`; the Product Owner can answer with `factory answer <question-id> <answer>` and rerun the workflow. When no questions remain, the Issue stays in `factory:refining` until a human publishes an immutable snapshot and moves it to `factory:ready-for-approval`.
2. The Product Owner reviews and archives the exact snapshot, registers it with `factory snapshot sha256:<digest> <full-commit> <path>`, and approves it with `factory approve sha256:<digest>`. Set the Issue number in `Start Task` and run it. The first run posts a bounded handoff only. To record a manual Codex start, add `factory start <handoff-id> <run-id> <branch>` and run the workflow again. The workflow does not launch Codex.
3. After a human opens a PR, add `factory delivery #<number>` to the Issue. Set its number in `Track Pull Requests` and run manually. It reads the PR and check runs, records a deduplicated status comment, and mirrors the derived lifecycle label. PR approval, merge, and completion decisions remain human actions. `factory qa-accept #<number> <head-sha>` must be an unedited comment by the configured Product Owner for a merged PR to qualify for `factory:done`.

All workflows use one manual run at a time. A failed or ambiguous GitHub write must be inspected and reconciled before rerunning. Do not use n8n's automatic retry on a mutative node. Saved execution data is disabled in these definitions to avoid retaining Issue content and prompts in n8n history.

`llama3.2:3b` returned schema-shaped output for the bounded local synthetic prompt check. `qwen3:4b` did not respond within the two-minute probe. Model output quality is not an approval signal; the workflow validates required fields and leaves decisions to the Product Owner.
