# Live Flagged delivery: failure and recovery (Issue #50 / PR #51 / PR #52)

## Failure (14 Dec 2026)
- Issue #50 ran automatically (run `issue-50-7716384500`); the runner delivered PR #51 with the Validation and Warning sections
  (`existing_test` flag on `formatPrice.test.js`).
- Collect Results then failed every 2-minute cycle with `GitHub PR flag operation failed; retry the delivery`: `factory:flagged`
  was not attached and no delivery comment was posted.
- Root cause (saved failed execution): node `Add flagged label to PR` received HTTP 403
  `Resource not accessible by personal access token`. The deployment had bound it to the owner credential
  (`factory-basic-a-main-github`, Issues access only). `Find flagged label` and `Create flagged label` worked.
- Fixtures missed it because they do not model credentials.

## Fix
- PR #52 (merge commit `5bbb1d8`): `factory/workflows/deploy_collect_results.py` binds `Add flagged label to PR` to the existing PR bot
  credential (`factory-pr-bot`, used by `Create pull request`); regression test `factory/tests/test_deploy_collect_results.py`.
- No credential was created or broadened.

## Deployment (15 Dec 2026)
- Fresh dry-run on `origin/main` @ `5bbb1d8`: 34 -> 34 nodes, none added or removed, exactly one binding change
  (`Add flagged label to PR`: owner -> PR bot), Inputs, node IDs, connections and settings unchanged.
- Backup before import: `~/n8n-backups/before-collect-results-20261215-103906`. Imported, republished, n8n restarted (container not recreated).
- Deployed workflow: 34 nodes, active, credentials `factory-basic-a-main-github`, `factory-pr-bot`, `factory-runner-token`.

## Live verification
- The existing delivery retried automatically on the next schedule (within about 2 minutes): PR #51 received `factory:flagged`
  and Issue #50 received the `Automatic delivery completed` comment (marker `basic-a:collect-delivered`, 09:41 UTC).
  No HTTP 403 from the PR bot.
- No duplicate: one PR (#51) and one branch for Issue #50, one run-intent and one start comment; no second runner execution.
- Issue #50 stayed `factory:your-qa` until the Product Owner merged PR #51 (15 Dec 09:50 UTC); Track Pull Requests then moved it to `factory:done` at 09:51:23 UTC. No labels were changed manually.
- Collect Results `saveDataErrorExecution` (temporarily `all` for debugging) restored to the original `none`;
  other settings unchanged. After the restore PR #51 still has `factory:flagged` and no new failures appeared.

## Lesson
Credential scope is part of the behaviour: label writes on pull requests need the PR bot credential. The deploy merge now encodes this policy and a test covers it.
