# Evidence: authenticated runner metrics (16 Dec 2026)

The Product Owner called `GET /metrics` on the runner with the bearer token and supplied the values below. The assistant did not use the token and did not read the runner's state directory, so these figures are **reported by the Product Owner, not re-read by the assistant**. Nothing here contains a token, run content or personal data. Unauthenticated `GET /metrics` returns 401 (checked by the assistant on 16 Dec).

The metrics store holds only runs that were instrumented (ADV-03 onwards); earlier runs are not in it.

## Totals reported

| Measure | Value |
|---|---|
| Runs recorded | 5 |
| Runs by runner status | 4 `succeeded`, 1 `failed` |
| Median execution time | 30.36 s |
| Maximum execution time | 144.07 s |
| Validations | 4 passed |
| Deliveries | 3, average delivery time 2.21 s |
| Questions / continuations | 1 / 1 |
| Flags | 0 |

## Issue #66 attempts (as reported)

| Run | Runner result | Execution | Delivered? |
|---|---|---|---|
| `issue-66-7765034468` | `failed`, `isolation_unavailable` (model proxy stopped after the Docker restart) | 1.98 s | no |
| `issue-66-7765323507` | `succeeded`, validation passed | 30.36 s | **no**: Start Task wrote no fresh handoff for the renewed approval, so Collect Results never requested delivery (fixed in PR #68) |
| `issue-66-7766429835` | `succeeded`, validation passed | 27.34 s | yes, PR #69 |

## Runner success is not end-to-end delivery

- The runner counted **4 successful runs and 3 deliveries**. One successful run, `issue-66-7765323507`, passed validation but was never delivered; the failure was in the n8n workflow chain (handoff ordering), not in the runner. A run is `succeeded` in the runner when the agent finished and validation passed or did not apply; a delivery additionally needs Collect Results to verify the run and request it.
- Of the five runs recorded, only the three Issue #66 attempts are broken out above. The other two runs, the long one (maximum 144.07 s), and the question and continuation are not identified by the supplied data, and no Issue is claimed for them.
- The check on consistency: the five durations sorted are 1.98, 27.34, 30.36, one unknown value and 144.07 s; the reported median of 30.36 s is the third value, so the supplied figures agree with each other.
- Not recorded by the runner: tokens and cost per run.
