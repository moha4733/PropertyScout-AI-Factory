# Review Pull Request

This inactive n8n workflow polls the configured GitHub repository every five minutes for open PRs from the configured factory bot. It uses the bot's numeric GitHub user ID, the base repository, the `factory/issue-*` head branch, and the head SHA to select PRs. It rechecks eligibility and the head SHA before posting.

## Import and activation

1. After human review and merge, import `review-pull-request.json` using **Import from File** in n8n. Keep the workflow inactive while configuring it. Use the isolated test environment for verification. Leave the original PropertyScout repository and database untouched.
2. In **Inputs**, set `owner`, `repo`, and `factory_bot_id` to the existing factory target repository and bot account ID. A human must explicitly configure changes to the identity or repository. Verify that n8n can reach the existing local Ollama endpoint. The defaults are `http://host.docker.internal:11434/api/generate` and `llama3.2:3b`.
3. Bind the existing GitHub API credential with PR read and issue comment write access to **Read open pull requests**, **Read existing comments**, **Read pull request diff**, **Recheck pull request**, and **Post advisory comment**. Leave **Ask local Ollama** unauthenticated.
4. Verify the execution topology before a human activates the schedule. Use a single n8n instance in regular mode with `N8N_CONCURRENCY_PRODUCTION_LIMIT=1`. This instance-wide setting queues overlapping production executions, including executions of other workflows. Activate only one copy for the target repository. Manual executions bypass this limit, so keep the schedule inactive and wait for any existing execution to finish before a manual run. Finish the manual run before activating the schedule.

The workflow reads every comment page for the PR and checks for the fixed advisory header and head-specific marker. A successful review, size skip, or Ollama failure note each uses that marker. Subsequent runs skip the marked SHA and a changed SHA can receive its own comment. The comment POST has no automatic retry. If a run fails around the POST, the next scheduled execution reads the comments again before attempting a write.

Diffs over 20,000 characters receive a size note without an Ollama call. Smaller diffs and diffs exactly at the limit go into a JSON data message, with review instructions in the separate Ollama system field. The request includes no credential configuration or GitHub headers. A diff can itself contain sensitive material, so use the designated local model and repository. Validated findings are rendered as escaped text. Model errors and invalid output use a fixed failure note. Prompt separation and output validation reduce injection risk. A human still judges the reliability of any findings and makes the merge decision.

## Fixture verification

Run from the repository root with Node.js 24.

```sh
node --test factory/tests/review_pull_request.test.cjs
```

The controlled run passed all 7 tests with no AI tokens or service calls. The fixtures exercise eligibility and head revalidation, the advisory marker and ten-finding cap, diff size boundaries, malicious diff text and Ollama request contents, repeated and overlapping schedules under simulated production serialization, a new head SHA, sanitized failures, and GitHub write scope.

Live n8n import, production queue behavior, GitHub access, and Ollama connectivity remain to be verified in the isolated environment during human setup.
