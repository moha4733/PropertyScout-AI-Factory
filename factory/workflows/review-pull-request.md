# Review Pull Request

This n8n workflow polls the configured GitHub repository every five minutes for open PRs from the configured factory bot. It uses the bot's numeric GitHub user ID, the base repository, the `factory/issue-*` head branch, and the head SHA to select PRs. It rechecks eligibility and the head SHA before posting.

**Status (15 Dec 2026).** The export ships inactive (`active: false`) and a human activates it after import. It was imported and activated in the factory's n8n and verified live on PR #63: one advisory comment by the factory bot, carrying the marker for the head SHA, and no second comment on the two later scheduled cycles. Evidence: [advisory-review-pr-63-2026-12-15.md](../docs/evidence/advisory-review-pr-63-2026-12-15.md). The import steps below are the original instructions and stay valid for a new installation.

**What the review does not do.** It sends the model only the pull request diff. It never reads the Issue, the approved specification or its acceptance criteria, so it cannot check whether a criterion is met, and an empty review is not evidence that the task is done. Acceptance is checked by a human QA; see [pr-63-qa-2026-12-15.md](../docs/evidence/pr-63-qa-2026-12-15.md). On PR #63 the `llama3.2:3b` review listed 10 items (5 distinct) and none was a real defect.

## Import and activation

1. After human review and merge, import `review-pull-request.json` using **Import from File** in n8n. Keep the workflow inactive while configuring it. Use the isolated test environment for verification. Leave the original PropertyScout repository and database untouched.
2. In **Inputs**, set `owner`, `repo`, and `factory_bot_id` to the existing factory target repository and bot account ID. A human must explicitly configure changes to the identity or repository. Verify that n8n can reach the existing local Ollama endpoint. The defaults are `http://host.docker.internal:11434/api/generate` and `llama3.2:3b`.
3. Bind the factory bot's existing GitHub API credential (the one that opens the factory pull requests, with PR read and issue comment write access) to **Read open pull requests**, **Read existing comments**, **Read pull request diff**, **Recheck pull request**, and **Post advisory comment**. Leave **Ask local Ollama** unauthenticated. Duplicate prevention only recognises marker comments written by the account whose ID is `factory_bot_id`. If a different account's credential is bound, every schedule would post again, so after the first review confirm the comment's author is the factory bot and deactivate the schedule if it is not.
4. Verify the execution topology before a human activates the schedule. Activate only one copy for the target repository, on a single n8n instance in regular mode. This workflow sets `executionTimeout` to 240 seconds, which is shorter than the five-minute schedule, so scheduled executions of this workflow cannot overlap each other. No instance-wide setting such as `N8N_CONCURRENCY_PRODUCTION_LIMIT` is required or changed. Manual executions are not covered by the timeout rule, so do not start one while the schedule is active or while another execution is running.

The workflow reads every comment page for the PR and checks for the fixed advisory header and head-specific marker, written by the factory bot account only (a marker from any other user is ignored). A successful review, size skip, or Ollama failure note each uses that marker. Subsequent runs skip the marked SHA and a changed SHA can receive its own comment. The comment POST has no automatic retry. If a run fails around the POST, the next scheduled execution reads the comments again before attempting a write.

Diffs over 20,000 characters receive a size note without an Ollama call. Smaller diffs and diffs exactly at the limit go into a JSON data message, with review instructions in the separate Ollama system field. The request includes no credential configuration or GitHub headers. A diff can itself contain sensitive material, so use the designated local model and repository. Validated findings are rendered as escaped text. Model errors and invalid output use a fixed failure note. Prompt separation and output validation reduce injection risk. A human still judges the reliability of any findings and makes the merge decision.

## Fixture verification

Run from the repository root with Node.js 24.

```sh
node --test factory/tests/review_pull_request.test.cjs
```

The controlled run passed all 9 tests with no AI tokens or service calls. The fixtures exercise eligibility and head revalidation, the advisory marker and ten-finding cap, diff size boundaries, malicious diff text and Ollama request contents, repeated and serialized overlapping schedules, a new head SHA, sanitized failures, GitHub write scope, a forged marker from another user, and the n8n option and response property names.

The fixtures simulate n8n. A separate run on a throwaway n8n 2.45.7 container with mock GitHub and Ollama servers (not part of this test file) found that the real HTTP Request node needs `paginationCompleteWhen: other` and returns text bodies in `json.data`; both are fixed here. Pagination beyond the first page of 100 pull requests or comments was not verified to advance in that run, so a pull request with more than 100 comments fails the execution without posting.

Verified live on PR #63: n8n import, GitHub read and comment access, Ollama connectivity, posting by the factory bot and no duplicate on later cycles. **Not verified:** pagination past the first page of 100 pull requests or comments, and behavior on a multi-instance or queue-mode n8n. The workflow saves no execution data, so a per-run success status cannot be read back; success is inferred from the posted comment.
