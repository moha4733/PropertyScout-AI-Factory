# Evidence: advisory AI review on PR #63 (Issue #62)

Collected 2026-12-15, 21:32-21:46 UTC. Read-only observation of the live system. No tokens, credentials, secrets or runner/n8n configuration are included.

## Result

The scheduled "Review Pull Request" workflow posted one advisory review on PR #63 from the factory bot account. It was not posted again on two later scheduled cycles for the same head SHA. The review is advisory only; its findings were checked against the actual diff and none of the five distinct findings is a real defect. Nothing was merged or changed.

## Author, marker and duplicates

| Check | Observed |
|---|---|
| Comment author | `moha4733-factory-bot` (user id 366908783, type User) |
| Posted at | 2026-12-15T21:32:10Z, by the 21:31:37 scheduled run |
| Header | "Advisory AI review, not an approval" |
| Marker | `<!-- factory-advisory-review:5eecd9693e6f865fa04348ecae9d048a2da14bac -->` |
| PR head SHA | `5eecd9693e6f865fa04348ecae9d048a2da14bac` (unchanged, matches the marker) |
| Later scheduled cycles | 21:36:37 and 21:41:37 UTC (both started and finished) |
| Comments after those cycles | 2 in total: one CodeRabbit "skipped" notice, one factory-bot review |
| Duplicate advisory comment | None. Re-checked at 21:46 UTC |
| Reviews / labels / state | 0 reviews, no labels, OPEN, mergeable, not merged |

## Execution

- Workflow "Review Pull Request", active, every 5 minutes, `executionTimeout` 240 s.
- The workflow saves neither successful nor failed execution data, so a per-execution status cannot be read back.
- Indirect evidence of success: the comment was posted; executions 8502 (21:31:37) and 8511 (21:36:37) were visible as `running` while in flight and were absent afterwards (not `crashed` or `error`); no errors in the n8n log for the window.
- Earlier runs (19:47-21:16 UTC) were stuck `running` or `crashed` around the Docker outage and reboot; no review was posted then.

## Resource usage

Mac with 8 GB RAM and no swap.

| Measure | Observed |
|---|---|
| n8n container | 580-645 MiB of 3.8 GiB; CPU 1-10 % with one 40 % peak (21:32:37); 0.3 % at 21:46 |
| Ollama model | `llama3.2:3b` loaded about 21:31:46; `llama-server` about 4.3 GB resident; unloaded by about 21:37:50 |
| Free system memory | 37 % before the run, a dip to 11 % at 21:35 while the model was loaded, 72-75 % after unload, 64 % at 21:46 |
| Load average (15 min) | 17.8 before, about 7.8 at 21:46 |
| Pageouts | about 4,065 to 5,830 over 3.5 minutes during the run |

The review itself did not overload the machine. The pressure came from holding a 4.3 GB model in memory next to Docker on an 8 GB host. Before the reboot, a macOS diagnostic recorded a Docker backend `cp` writing 2.1 GB in 43 seconds.

## Findings compared with the actual diff

Diff: `ContactScreen.js` (+8/-1), `phoneField.js` (+22), `phoneField.test.js` (+25).

The comment lists 10 findings (the cap), but only 5 are distinct.

| # | Finding (file) | Times | Verdict |
|---|---|---|---|
| 1 | Missing error handling for phone validation (`ContactScreen.js`) | 4 | False positive. The diff returns early when `!phoneResult.ok` and shows `phoneResult.error` through `setMessage`. |
| 2 | Missing documentation for `validateOptionalPhone` (`phoneField.js`) | 2 | True but minor. No doc comment on a short, self-explanatory function. |
| 3 | Missing documentation for `formatPhone` (`phoneField.js`) | 1 | Misattributed. `formatPhone` lives in `formatPhone.js` and this PR does not change it. |
| 4 | Missing test for invalid phone number format (`phoneField.test.js`) | 1 | False positive. The third test covers `'12ab5678'`, `'+46 12345678'`, `null`, `undefined`, a number and an object. |
| 5 | Missing test for non-8-digit length (`phoneField.test.js`) | 2 | False positive. The third test covers `'1234567'` and `'123456789'`. |

Summary: 3 false positives (7 of the 10 listed items), 1 misattributed, 1 minor true point. Repetition is high: finding 1 appears four times. This points to the small local model repeating itself and missing what the diff contains, which matches the workflow's own advice that a human judges the findings.

## Isolated tests

The three PR files (`phoneField.js`, `phoneField.test.js`, `formatPhone.js`) were fetched at the head SHA into a temporary directory outside the repository and run with `node --test`:

- tests 3, pass 3, fail 0, cancelled 0, skipped 0
- "accepts an empty or whitespace-only optional phone number", "formats Danish phone numbers with or without a country prefix" and "rejects invalid text and non-string values" all passed.

## Not verified

- A per-execution success status (not stored, see above).
- Pagination beyond 100 comments or pull requests.
- The `ContactScreen` UI. Only the unit tests were run, not the app.
