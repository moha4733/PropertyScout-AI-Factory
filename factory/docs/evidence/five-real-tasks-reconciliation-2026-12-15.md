# BA-05 reconciliation: five real factory tasks (as of 15 Dec 2026)

Basis: GitHub Issues, pull requests, commit authors and lifecycle label events, plus the sanitized evidence files in this folder.
Counted as a qualifying task: a human-filed Issue that went through refinement, explicit human approval and an automatic runner
execution, and whose pull request was **created automatically by the factory bot** (`moha4733-factory-bot`, commit author
"Factory Runner"), then reviewed and merged by the human Product Owner. Synthetic fixtures are not counted.
Note: lifecycle label events show the owner account as actor because n8n uses the owner credential; they do not show who decided.

| # | Issue | PR (bot-created) | Merged by owner | Done label |
|---|---|---|---|---|
| 1 | #35 Danish price formatter helper | #37 (`a158096`, 2 files +35) | 9 Dec 16:57 UTC | Track Pull Requests, 17:01 UTC |
| 2 | #38 ADV-01a independent validation gate | #39 (`b209551` + 1 human commit) | 14 Dec 11:39 UTC | Track Pull Requests, 11:41 UTC |
| 3 | #45 ADV-02 isolated Docker container | #46 (`b38ea24` + 3 human commits) | 14 Dec 20:21 UTC | Track Pull Requests, 20:26 UTC |
| 4 | #47 Danish phone number formatter | #48 (`9a48fe5`, 2 files +51) | 14 Dec 22:28 UTC | Track Pull Requests, 22:31 UTC |
| 5 | #50 Price range formatter (Flagged demonstration) | #51 (`e4cff46`, 2 files +44/-1) | 15 Dec 09:50 UTC | Track Pull Requests, 09:51 UTC |

Each Issue was closed by `Closes #N` at the human merge; no lifecycle label was changed by hand on any of the five (verified for
#50 on 15 Dec: `factory:your-qa` -> `factory:done` at 09:51:23, 75 s after the merge).

## Human interventions per task (accurate, not minimised)
Common to all five, by design: human filed the Issue, human approved the specification (`factory approve <id>`), human reviewed and merged the PR.

- **#35** (9 Dec): first run `issue-35-7549726362` failed `cleanup_failed` (macOS launchd helper not attributable); fixed by human-reviewed PR #36.
  Retry needed a human relabel (Stuck -> Waiting for you) with `factory feedback`, a second specification and a second approval. Operator recovery of the
  runner lock (truncated) and a Codex package reinstall. Two agent questions (q1 tool host, q2 verification command) answered by the Product Owner.
  Basic B was switched on/off by hand. The host slept about 3 h 50 min before delivery (not a factory defect). The delivered PR content is purely automatic (1 commit).
- **#38** (9 Dec): one refinement feedback, two approval comments (the first did not hand off), no agent questions. The PR was delivered automatically,
  but QA found two blockers (every sandboxed command aborted; the merge guard rejected the `-f` flag used by the sandbox start) plus skippable native tests, and the Product Owner added a
  human correction commit (`702a8ea`) on the same branch. Follow-up human PRs #42 and #43 fixed sandbox and cleanup details. Merged 5 days after delivery.
- **#45** (14 Dec): one agent question answered, one continuation. The PR was delivered automatically (14 files), then three human commits
  (`33638ca`, `2939125`, `f936a4c`; launcher mount pinning, macOS scripts, documentation) brought it to 30 files before merge. This task is mostly human-completed after delivery.
- **#47** (14 Dec): no questions, feedback, recovery or label change. Three human actions only: file, approve, merge. Cleanest run (runner admission to PR about 69 s).
- **#50** (14-15 Dec): the agent run and PR were automatic (1 commit, no questions). The Flagged delivery step failed live with HTTP 403 because the
  deployment had bound `Add flagged label to PR` to the owner credential. Human-reviewed PR #52 (merge `5bbb1d8`) fixed the binding, a credential-preserving
  deployment followed, and the existing delivery retried by itself within about 2 minutes (label `factory:flagged` and the delivery comment). Execution saving was
  temporarily changed for diagnosis and restored to `none`. Details: `flagged-live-recovery-issue-50-2026-12-15.md` (PR #53).

## Not counted
- #24, #28, #30, #32 (Basic B build-out): implemented manually; PRs #27, #29, #31, #33 authored by the owner, not by the factory bot.
- #41 (ADV-01b): ended `factory:stuck`; delivered by manual recovery PR #44 (owner-authored), not by the automatic delivery.
- #8, #12 and docs/fix PRs: administration or maintenance, not factory tasks.

## Honest summary
Five bot-created PRs from automatic runs exist with merged, closed Issues in Done. Only #47 and #50's agent run were free of agent-side manual work; #38 and #45
contain human commits added before merge and #35 needed several recoveries. A rubric that requires PRs to be unmodified automatic output would clearly count Issues #35, #47 and #50;
the Product Owner decides how to present #38 and #45, whose PRs received human commits before merge. Tokens and cost are not recorded by the runner (ADV-03 does not add them either).
