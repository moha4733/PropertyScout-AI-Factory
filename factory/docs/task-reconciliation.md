# Task reconciliation: completed factory tasks, acceptance criteria, evidence and limitations

Basis: GitHub Issues, pull requests and lifecycle label events read on 15 Dec 2026 (UTC), plus the sanitized evidence files in `factory/docs/evidence/`. Read-only; nothing was re-run to produce this page except where stated.

Legend: **VERIFIED** = checked by a named method and the result is on record; **PENDING** = a check that is required but has not happened yet; **NOT VERIFIED** = not checked, or checked only in part.

## 1. Overview

| # | Issue | Linked PR | Merge | Issue state / label | Delivery class (see below) |
|---|---|---|---|---|---|
| 1 | #35 Danish price formatter helper | #37 | merged 9 Dec 16:57 | closed, `factory:done` | B |
| 2 | #38 ADV-01a independent validation gate | #39 | merged 14 Dec 11:39 | closed, `factory:done` | C (1 follow-up commit) |
| 3 | #45 ADV-02 isolated Docker container | #46 | merged 14 Dec 20:21 | closed, `factory:done` | C (3 human commits) |
| 4 | #47 Danish phone number formatter | #48 | merged 14 Dec 22:28 | closed, `factory:done` | A |
| 5 | #50 Price range formatter (Flagged demo) | #51 | merged 15 Dec 09:50 | closed, `factory:done` | B (credential fix first) |
| 6 | #57 ADV-03 Run metrics in the runner | #59 | merged 15 Dec 18:11 | closed, `factory:done` (18:16:23) | A |
| 7 | #60 ADV-04 Advisory AI review | #61 | merged 15 Dec 19:18 | closed, `factory:done` (19:21:29) | C (1 human commit) |
| 8 | #62 Optional phone check in interest form | #63 | merged 15 Dec 22:22:16 | closed, `factory:done` at 22:26:24 UTC; Project #6 card Done at about 22:28 UTC (see 4) | A |
| 9 | #66 Free investor seats on the map marker | #69 | merged 16 Dec 10:24:12 UTC | closed 10:24:13, `factory:done` at 10:26:33 UTC; Project #6 card Done | B (see below) |

All nine PRs were opened by the factory bot and merged by the human Product Owner. Classification is by commits on the delivered PR (read from GitHub) and by what the run needed:

- **A. Automatic:** only the runner's commit, and the run needed no human recovery: #47, #57, #62.
- **B. Automatic PR, human-assisted run:** only the runner's commit, but a human had to intervene in the run or the platform: #35 (relabelling, second specification and approval, operator runner-lock recovery), #50 (a credential binding was fixed by a human in PR #52 before delivery recovered by itself) and #66 (see its section: a stopped model proxy, a workflow defect fixed in PR #68, and two renewed approvals).
- **C. Human-completed:** a human added commits to the delivered PR before merge: #38 (1), #45 (3), #60 (1).

 The first five are the "five real tasks" already reconciled in `five-real-tasks-reconciliation-2026-12-15.md` (BA-05); #57, #60 and #62 came afterwards.

## 2. Per-task reconciliation

### #35 Danish price formatter helper (PR #37)
- **Acceptance criteria:** VERIFIED by the Product Owner's review and merge of the PR's two files (+35), and by the first-story record `first-story-issue-35-2026-12-09.json`.
- **Evidence:** `first-story-issue-35-2026-12-09.json`; `five-real-tasks-reconciliation-2026-12-15.md`.
- **Limitations:** a first run failed with `cleanup_failed` (fixed by human PR #36); retry needed a human relabel, second spec and second approval; operator runner-lock recovery; two agent questions answered by the Product Owner. The delivered PR itself is purely automatic.

### #38 ADV-01a independent validation gate (PR #39)
- **Acceptance criteria:** VERIFIED for the gate by the AC-by-AC QA review in `adv01a-qa-review-2026-12-09.json`; two QA blockers were found and corrected before merge.
- **Evidence:** `adv01a-qa-review-2026-12-09.json`, `bot-security-tests-2026-12-09.json`.
- **Limitations:** the PR was corrected by a human commit (`702a8ea`) before merge; human follow-ups #42 and #43 fixed sandbox and cleanup details. Merged 5 days after delivery.

### #45 ADV-02 isolated Docker container (PR #46)
- **Acceptance criteria:** VERIFIED for criteria 1–7 (status `met` in `adv02-docker-isolation-2026-12-14.json`: pinned image, root-owned launcher, hardened container policy, two bind mounts, proxy-only network egress, key only in the proxy, lifecycle and cleanup). Criterion 8 is `met_with_scope_note` and criterion 9 is "met by unit tests" in the same file.
- **Evidence:** `adv02-docker-isolation-2026-12-14.json`, `adv02-smoke-2026-12-14.txt`, `container-demo-issue-47-2026-12-14.json`.
- **Limitations (from the evidence file):** mount-source race is narrowed, not eliminated; `git` does not work inside the container; the Docker VM is about 3.9 GiB and runs need 1.2–1.5 GiB free; one shared Docker engine owned by the operator. The PR grew from 14 to 30 files through three human commits, so it is mostly human-completed after delivery.

### #47 Danish phone number formatter, container-mode demonstration (PR #48)
- **Acceptance criteria:** VERIFIED by the end-to-end container demonstration record and the merged tests (2 files, +51).
- **Evidence:** `container-demo-issue-47-2026-12-14.json` (PR #49 added it).
- **Limitations:** none specific. This was the cleanest run: file, approve, merge; runner admission to PR about 69 s. It also closes the "full automatic task in container mode" scope note from ADV-02 criterion 8.

### #50 Price range formatter, live Flagged demonstration (PR #51)
- **Acceptance criteria:** VERIFIED. The live Flagged delivery failed with HTTP 403 (wrong credential binding), was fixed by PR #52, redeployed, and retried by itself; `factory:flagged` and the delivery comment appeared; no duplicate PR or runner execution; Done label 75 s after the merge.
- **Evidence:** `flagged-live-recovery-issue-50-2026-12-15.md` (PR #53).
- **Limitations:** the deployment needed a credential-binding fix first; execution-saving was changed temporarily for diagnosis and restored to `none`.

### #57 ADV-03 Run metrics in the runner (PR #59)
- **Acceptance criteria:** VERIFIED by the merged unit tests (`factory/runner/tests/test_metrics.py`) and the runner documentation (`factory/runner/README.md`, `verification.md`). The PR changed 6 files (+522/−7).
- **Evidence:** the PR itself and runner docs; no dedicated evidence file exists for this task. The five controlled metrics tests are recorded in `factory/runner/verification.md`.
- **Live metrics:** none for this Issue. #57 added the metrics, and its own run has no record in the runner's metrics store. The aggregate figures for the other instrumented runs, reported by the Product Owner on 16 Dec 2026, are in `runner-metrics-2026-12-16.md`.
- **Limitations:** metrics writes are best effort; tokens and cost are not recorded by the runner (stated in the BA-05 summary). The Issue went through four specification drafts before approval.

### #60 ADV-04 Advisory AI review of pull requests (PR #61)
- **Acceptance criteria:** VERIFIED in fixtures: 9 offline tests (`factory/tests/review_pull_request.test.cjs`) cover eligibility, head recheck, marker and duplicate prevention, size limits, injection text, failure notes and write scope. VERIFIED live on PR #63: one comment by the factory bot, marker matching the head SHA, no duplicate after two later cycles (`advisory-review-pr-63-2026-12-15.md`).
- **Evidence:** `factory/workflows/review-pull-request.md`, `advisory-review-pr-63-2026-12-15.md`.
- **Live runner metrics (reported by the Product Owner, 16 Dec 2026):** `succeeded`, execution 144.07 s (the longest recorded run), delivered, 1 question and 1 continuation. See `runner-metrics-2026-12-16.md`.
- **Limitations:** PR #61 carries human/assistant commits besides the bot's. Pagination beyond 100 PRs or comments is not verified. Review quality with `llama3.2:3b` is poor (see 5). The workflow saves no execution data, so a per-run success status cannot be read back.

### #62 Check the optional phone number in the interest form (PR #63)
Eight acceptance criteria, as approved in the specification comment:

| AC | Criterion | Status | How |
|---|---|---|---|
| 1 | `validateOptionalPhone` returns `{ ok, value, error }` | VERIFIED | code review and the three new tests (`deepEqual` on the whole object) |
| 2 | Empty or whitespace input returns `ok: true` with empty value and error | VERIFIED | test 1; UI harness (`''`, spaces, tab submitted as `''`) |
| 3 | Valid Danish numbers give `'12 34 56 78'` | VERIFIED | test 2 (`+45 12 34 56 78`, `0045 12345678`, `12 34 56 78`, `12-34.56 78`) |
| 4 | Anything else returns `ok: false`, the Danish error, never throws | VERIFIED | test 3 (`null`, `undefined`, number, `{}`, 7 and 9 digits, letters, `+46`) |
| 5 | Invalid phone does not call the service; error shown under the phone field | VERIFIED in an isolated test harness; PENDING on a real device | harness built from the real `ContactScreen.js` with `react-native` stubs and an in-memory service mock (no network, no database); the error is the next element after the phone input and before the button |
| 6 | Valid phone submitted formatted; empty as `''`; `telefon`, name and e-mail unchanged | VERIFIED in the harness; on a physical iPhone against an isolated mock backend the Product Owner reported the valid, invalid and empty phone cases and the confirmation passed (16 Dec 2026, `mobile-qa-2026-12-16.md`); not tested against the real backend | payload exactly `{ejendom_id, navn, email, telefon}`; the same harness fails 5 of 6 tests against the base version |
| 7 | Tests cover every rule; `node --test application/src/utils` passes | VERIFIED in substance, with a note | all 15 tests in `utils` pass (12 existing plus 3 new). The literal directory form fails on Node 24 (`MODULE_NOT_FOUND`) on any content; the runner uses explicit test files and passes |
| 8 | Only the three named files change | VERIFIED | GitHub lists exactly `ContactScreen.js` (modified, +8/−1), `phoneField.js` and `phoneField.test.js` (added) |

- **Advisory review:** one review by `moha4733-factory-bot` posted 21:32:10 UTC for head `5eecd96…`; of 10 listed items (5 distinct), 7 items were false positives, 1 misattributed, 2 a minor true point (missing documentation). None changes the QA result.
- **Evidence:** [`pr-63-qa-2026-12-15.md`](evidence/pr-63-qa-2026-12-15.md) (QA report), [`pr-63-qa-harness/`](evidence/pr-63-qa-harness/README.md) (the archived harness sources), `advisory-review-pr-63-2026-12-15.md`.
- **Live runner metrics (reported by the Product Owner, 16 Dec 2026):** `succeeded`, execution 36.58 s, delivered. See `runner-metrics-2026-12-16.md`.
- **Limitations:** Expo/Metro and the real-phone check, pending on 15 Dec, were done on 16 Dec on a physical iPhone against an isolated mock backend (section 5); the real backend and Android were not tested. The specification itself says the runner cannot start Expo and assigns the phone check to the Product Owner.

### #66 Show free investor seats on the map marker (PR #69)
- **Acceptance criteria 1–5 and 7–8 (VERIFIED):** the helper `seatAvailability.js` and its tests are in the PR; the runner's independent validation passed (`application_tests`, exit 0, 0.44 s) and the PR changes exactly the three files in scope (`PropertyMarker.js` +5/−1, `seatAvailability.js` +19, `seatAvailability.test.js` +36). The Product Owner's later regression run on `main` passed all 18 application utility tests.
- **Criterion 6, marker description (VERIFIED on a device with a mock backend):** the Product Owner's iPhone QA reported the map callouts correct; see `mobile-qa-2026-12-16.md`. The backend was an isolated mock, not the real database.
- **Delivery (class B).** Three runs were needed. `issue-66-7765034468` failed with `isolation_unavailable` because the model proxy container had stopped after the Docker restart (restart policy `no`); it was restarted with the documented `docker start`. `issue-66-7765323507` succeeded with validation 15/15 but was never delivered: Start Task counted the old handoff for the renewed approval, so Collect Results and Track Pull Requests never verified the run. That was fixed in PR #68 (a handoff must come after the latest approval). The run and its diff are preserved as evidence but it was retired, because its base commit no longer matched the runner source after the source synchronization. `issue-66-7766429835` then ran end to end without help: handoff, run-intent and start markers, container, validation, delivery of `factory/issue-66-7766429835`, PR #69, `factory:your-qa` at 10:21:27 UTC, human merge 10:24:12 UTC, `factory:done` 10:26:33 UTC.
- **Advisory review on PR #69 (ADV-04, live).** The review ran with the approved criteria and failed its own output validation (all eight criteria `unverifiable`, each with a file; the rule required an empty file). Fixed in PR #70 and deployed; the fix is **verified with fixtures only**: the already posted comment for that head SHA is never replaced, and no later live run has exercised the fix. The model's answer was weak even when accepted; see section 5.
- **Runner metrics for the three attempts (reported by the Product Owner, 16 Dec 2026):** 1.98 s `failed`/`isolation_unavailable`; 30.36 s `succeeded` but never delivered; 27.34 s `succeeded` and delivered. The runner therefore counted a success that was not an end-to-end delivery; the gap was in the workflow chain, not the runner.
- **Evidence:** `issue-66-run-7765323507.md` and `.patch`, `isolation-unavailable-issue-66-2026-12-16.md`, `mobile-qa-2026-12-16.md`, `runner-metrics-2026-12-16.md`.

## 3. Cross-task limitations (from the evidence, not new findings)
- Tokens and cost per run are not recorded by the runner.
- Lifecycle label events show the owner account as actor because n8n uses the owner credential; they do not show who decided.
- Tasks #38, #45 and #60 contain human commits added before merge; #35 and #50 needed human help around the run. A rubric that requires unmodified automatic PRs with no recovery counts only class A (#47, #57, #62); the Product Owner decides how to present B and C.
- Not counted as factory tasks: #24, #28, #30, #32 (manual build-out), #41 (ended `factory:stuck`, manual recovery PR #44), #8 and #12 (administration).

## 4. Issue #62 and Project #6 after the merge (VERIFIED)
Read-only checks on 15 Dec 2026:
- PR #63: merged 22:22:16 UTC by `moha4733` (the human Product Owner), merge commit `b61e8cd`, present on `main`.
- Issue #62: closed 22:22:17 UTC (`COMPLETED`, closed by the merge).
- Label: `factory:your-qa` replaced by `factory:done` at 22:26:24 UTC, about four minutes after the merge, in line with the five-minute `Track Pull Requests` poll.
- Project #6 ("PropertyScout — AI Factory"): the card for #62 showed Status **Done** when read at about 22:28 UTC; #57 and #60 also showed Done.
- Limit: label events name the owner account as actor, so they cannot alone prove that the tracker and not a person set the label.

## 5. Known limitations and pending checks

**Pending checks (not done)**
- Live metrics exist for #60, #62 and #66 (reported by the Product Owner, `runner-metrics-2026-12-16.md`) but not for #57, whose own run has no record. The runner token was not used by the assistant.
- Credential scopes were not read; the rulesets on `main` were re-read on 16 Dec 2026 and match this page.

**Resolved since the first version of this page**
- Expo/Metro and a real-phone check (formerly pending for #62): the Product Owner ran a physical iPhone QA on 16 Dec 2026 against an isolated mock backend, and the iOS bundle built without errors; this covers the CommonJS import in Metro. Evidence: `mobile-qa-2026-12-16.md`. The real Supabase backend and Android were not tested.

**Limitations (known and documented)**
- Pagination: Refine Task, Start Task and Collect Results treat 100 or more comments, or a next-page link, as an incomplete history and refuse or skip the Issue; Track Pull Requests refuses to update when comments or the PR timeline continue on a further page; Sync Project Status refuses more than 100 Issues or items. Review Pull Request is the only workflow using n8n's pagination option. It was checked against a mock and not verified to advance beyond page one, so a PR with more than 100 comments fails that execution without posting. None of this was exercised with real data beyond one page.
- Review model quality: `llama3.2:3b` repeated findings and missed what the diff contains (7 of 10 items false positives on PR #63). Advisory only; a human decides.
- Acceptance-criteria review (ADV-04, deployed 16 Dec 2026): the workflow resolves the approved specification through the run ID, approval comment and start record, sends criteria and diff to Ollama as separate untrusted data and requires criterion-specific findings, marking criteria it cannot verify. It ran live once, on PR #69. That run exposed a too-strict validation rule, fixed in PR #70 (19 offline fixture tests, including the reproduced model answer); the fix has not been exercised live. **`llama3.2:3b` is weak at this task:** it marked every criterion `unverifiable`, including ones the diff plainly implements, gave code excerpts as evidence and as diff findings. Treat the section as a pointer, never as proof; acceptance is decided by a human.
- Branch protection on `main` (read from the API on 15 Dec 2026): a pull request is required, zero approving reviews are required, there is no CI or required status check, and only the admin role may update `main`. The bot has `write` permission and auto-merge is off. Not tested by attempting a merge.
- Resources: the 8 GB Mac has no swap; Ollama's ~4.3 GB model plus Docker caused memory pressure (free memory dipped to 11% while the model was loaded). The Docker VM for agent runs is about 3.9 GiB.
- Execution data is not saved for the review workflows (success and error `none`; manual executions not saved), so run status cannot be read back and manual benchmark output must be copied by hand.
- The runner requires its bearer token; it answers 401 without one (expected).
- The Node 24 directory form of `node --test <dir>` fails regardless of content; the runner and the PR's own check use explicit files.
- Test environment: `python3 -m unittest discover` does not work because the test directories are not packages; run each module by name. On this Mac `TMPDIR` is `/var/folders/...`, a symlink to `/private/var/...`, and `factory.runner.tests.test_metrics` (`test_recovery_reconciles_an_interrupted_run`) fails for that reason alone; with `TMPDIR` set to the resolved path it passes. Final results are in the README.

**OpenAI review benchmark (unsuccessful) and Ollama decision**
- An isolated benchmark of `gpt-6.1-terra` for the review step was prepared and imported into n8n as inactive, manual-only workflows. Their source, offline tests and fixture are deliberately not committed to this repository. Model ID and standard pricing were confirmed from OpenAI's own pages.
- Three start attempts were made. One aborted before any workflow step because of a port clash in the CLI process (nothing was sent). **Two requests reached the OpenAI API and both failed with HTTP 401** ("Missing bearer or basic authentication in header"). No findings, token counts or cost were recorded. **Billing was not verified:** a 401 should not be charged, but the OpenAI usage page was not checked. The suspected cause (credential header fields) was not verified because the credential was not read. Details: [openai-only-benchmark-attempt-pr-63-2026-12-15.md](evidence/openai-only-benchmark-attempt-pr-63-2026-12-15.md).
- Result: **no OpenAI comparison exists.** The local Ollama model stays the reviewer. For context, the coding agent itself (Codex in the isolated container) reaches OpenAI only through the reverse proxy described in ADV-02; that is separate from the review benchmark.

## 6. Source discrepancies noted while writing
- `project-setup.md` named the Project "PropertyScout — Basic A"; the live Project #6 is titled "PropertyScout — AI Factory". Corrected in `project-setup.md` in this change.
- BA-05 says Done labels came "75 s after the merge" for #50 only; the other four are given as minutes. The later tasks' delays above are computed from label events, not from that file.
- Label event listings show `moha4733` as actor for the automatic transitions (n8n owner credential), so event actors cannot confirm that the tracker rather than a person set a label.
- The earlier PR #63 evidence file counts "7 of 10 items" as false positives; this page uses the same counting.
