# Evidence: authenticated runner metrics (16 Dec 2026)

The Product Owner called `GET /metrics` on the runner with the bearer token and supplied the values below, and identified each run by Issue. The assistant did not use the token and did not read the runner's state directory, so these figures are **reported by the Product Owner, not re-read by the assistant**. Nothing here contains a token, run content or personal data. Unauthenticated `GET /metrics` returns 401 (checked by the assistant on 16 Dec).

The metrics store holds only instrumented runs. **Issue #57 (ADV-03, the task that added the metrics) has no metrics record.**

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

## Per run (as reported)

| Issue | Run | Runner result | Execution | Delivered? | Notes |
|---|---|---|---|---|---|
| #60 ADV-04 | | `succeeded` | 144.07 s | yes (PR #61) | 1 question, 1 continuation |
| #62 optional phone | `issue-62-7747762542` | `succeeded` | 36.58 s | yes (PR #63) | |
| #66 seat availability | `issue-66-7765034468` | `failed`, `isolation_unavailable` (model proxy stopped after the Docker restart) | 1.98 s | no | |
| #66 | `issue-66-7765323507` | `succeeded`, validation passed | 30.36 s | **no**: Start Task wrote no fresh handoff for the renewed approval, so Collect Results never requested delivery (fixed in PR #68) | |
| #66 | `issue-66-7766429835` | `succeeded`, validation passed | 27.34 s | yes (PR #69) | |

The run ID of the #60 run was not supplied. Issue #57 has no metrics.

## Consistency of the reported figures

- Statuses: four `succeeded` (#60, #62 and two for #66) and one `failed`, as totalled.
- Deliveries: #60, #62 and the third #66 run are the three deliveries.
- Durations sorted: 1.98, 27.34, 30.36, 36.58 and 144.07 s. The median is the third value, 30.36 s, and the maximum is 144.07 s, both as reported.
- The one question and one continuation belong to #60.

## Runner success is not end-to-end delivery

- The runner counted **4 successful runs and 3 deliveries**. The run `issue-66-7765323507` passed validation but was never delivered. The failure was in the n8n workflow chain (handoff ordering), not in the runner. A run is `succeeded` in the runner when the agent finished and validation passed or did not apply; a delivery additionally needs Collect Results to verify the run and request it.
- Tokens and cost per run are not recorded by the runner.
