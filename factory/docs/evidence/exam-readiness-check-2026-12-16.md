# Evidence: exam-sprint readiness check (read-only)

Checked 2026-12-16 about 08:57–09:02 UTC from the host. Statuses are as of that time: PR #65 was merged afterwards, and the open items about the runner state directory and authenticated metrics were still not readable at the final audit. Sanitized: no token, key or credential value was read or recorded. No model call, restart, deploy or configuration change was made.

| Item | Result | Basis |
|---|---|---|
| n8n | PASS | container `n8n` up 12 h; `GET :5678/healthz` returned 200 |
| Six factory workflows active | PASS | `n8n list:workflow --active=true` lists Refine Task, Start Task, Track Pull Requests, Collect Results, Sync Project Status, Review Pull Request. Sync Project Status has the id `projSyncVerify01`, so that workflow was reused and renamed. |
| Ollama | PASS | `GET :11434/api/version` returned 200 |
| Runner process | PASS | one `factory-runner` Python process, started about 11.5 h earlier; unauthenticated `GET :8081/health` and `/metrics` both returned 401 |
| Deployed runner equals current `origin/main` | PASS | 24 of 24 `.py` files under `/usr/local/libexec/factory/code/factory/runner` have the same SHA-256 as `origin/main` (`d55d398`); no sync needed |
| No active agent execution | PASS (indirect) | only `n8n` is running in Docker. The model-proxy and agent containers exist per run and are absent or exited. The runner's own task table was not read. |
| Stale lock | NOT VERIFIED | the state directory belongs to `factory-runner` and cannot be read without sudo |
| Authenticated `GET /metrics` | NOT VERIFIED | needs the runner bearer token, which was deliberately not read |
| Metrics persistence after restart | NOT VERIFIED | no restart was made (not allowed); it depends on the authenticated read above |
| Rulesets on `main` | PASS | see below |

## Rulesets (GitHub API)

- "Main: pull requests only": active, default branch, pull request required with `required_approving_review_count` 0, deletion and non-fast-forward blocked, no bypass actors.
- "Main: only the administrator updates": active, default branch, `update` rule, bypass for RepositoryRole 5 only.
- "Protect Basic A Snapshots": active, `refs/heads/archive/basic-a-*`, deletion and non-fast-forward blocked.

This matches the corrected text in PR #65. It was read from configuration, not tested by a merge attempt.

## Reconciliation of the 15 Dec audit

| Audit finding | Status |
|---|---|
| Ruleset claim | Corrected in PR #65 (open, not merged) |
| Review does not check acceptance criteria | Documented in PR #65 |
| Workflow docs said "inactive" | Reconciled in PR #65 |
| Specification template, prompt and example not reachable from the README | Linked in PR #65 |
| Obsolete T004 and spec-kit files, untracked benchmark files | Kept deliberately at the time of this check. Cleaned up afterwards (2026-12-16): `.agents/` and the spec-kit scaffolding in `.specify/` were removed (`.specify/memory/constitution.md` kept); the benchmark artifacts and a local config file were archived outside the repository. Historical row left as recorded. |

## Addendum: state directory and activity (09:05 UTC)

- **State directory** (from the running process arguments, not from its environment): `/Users/factory-runner/factory/state`; work root `/Users/Shared/factory-work`; repository path `/Users/factory-runner/factory/source`; container mode, port 8081.
- **State directory contents: not readable.** It is mode-protected for `factory-runner`, and no permission was changed. So the lock files and the task table could not be inspected directly.
- **Indirect evidence of no active run:** the only running container is `n8n`; the work root's newest run directory is `issue-62-7747762542` (last modified 15 Dec 21:35), with no newer directory; `.agent-sessions` is empty (directory size 64 bytes).
- **Unauthenticated `GET /metrics`:** 401 (re-confirmed).
- **Authenticated live metrics output: not supplied.** No output was included in the request, so none is preserved. The earlier "pending" status stands.
