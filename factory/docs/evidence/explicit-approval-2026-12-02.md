# Explicit Basic A approval validation — 2026-12-02

PASS: all 40 local regression tests and the focused isolated n8n approval scenarios passed. Production has not been changed or deployed for this fix.

## Behavior verified

- An unedited explicit approval from the configured human Product Owner can approve the latest valid specification from Waiting for you or Ready for approval, including a specification with open questions.
- Validity requires the current Issue body preserved verbatim, all original criterion IDs/text and nonempty verification methods, unchanged trusted specification metadata, and the complete incorporated verified feedback history.
- Receipt IDs, outdated specifications, missing/duplicate/weakened criteria, edited specifications or approvals, wrong-owner/bot/App approvals, and incomplete comment history are rejected.
- New verified feedback blocks approval and manual-start handling until incorporated into a new specification and freshly approved. A feedback receipt records an attempt and does not count as incorporation.
- Polling without an explicit valid approval makes no change. Repeated polling after approval does not duplicate the handoff.
- Existing exclusions and the one-active-task guard remain enforced. An excluded active Issue still blocks another task.
- Waiting candidates without approval do not hide another Waiting/Ready candidate with a valid approval.
- Existing approval, handoff, withdrawal, and manual-start regression tests still pass. No Codex process is launched by this workflow.

## Reproduction

```sh
python3 -m unittest discover -s factory/tests -v
mkdir -p /private/tmp/basic-a-approval-validation
cp factory/workflows/refine-task.json factory/workflows/start-task.json factory/tests/feedback_n8n_harness.cjs /private/tmp/basic-a-approval-validation/
docker run --rm --name factory-basic-a-approval-validation \
  --network factory-t004-net --add-host host.docker.internal:host-gateway \
  --mount type=bind,source=/private/tmp/basic-a-approval-validation,target=/validation,readonly \
  --entrypoint node \
  n8nio/n8n@sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d \
  /validation/feedback_n8n_harness.cjs /validation --approval
```

The engine test imports inactive test copies into a disposable database in an ephemeral container on the existing isolated network. Synthetic specification bodies are produced by the unchanged Refine Task renderer; GitHub HTTP calls use local fixture responses. No production credentials/storage are mounted, no actual GitHub Issue is written, and no model request or Codex execution is made. The stopped historical isolated n8n and Codex containers remain unchanged. This validates the actual n8n node/expression/HTTP path, not live GitHub authentication or permissions.

## Preservation

Read-only before/after fingerprints matched for all production records:

| Records | Count | SHA-256 of ordered database rows |
| --- | --- | --- |
| Workflow definitions | 20 | `8015e74290aca1edd2ad3ad397da6e446b64b0a1736632250fb18715980d8deb` |
| Encrypted credential records | 7 | `9258d83645bb4f0a5e4c6381425f1d0ddb4943d3721e70646a815a9dcee3565a` |

Issue #24 remained `factory:waiting-for-you`, with nine comments and `updated_at: 2026-12-02T10:35:20Z`. Application code, the Refine Task export, and the Track Pull Requests export have no diff. Production and historical isolated container IDs, states, and start times match their pre-test state.

The two pre-existing uncommitted evidence files remain unedited and outside this change:

- `basic-a-runtime-2026-11-26.json`: `9c496d210277c78f476f7787bb8c5a79d8198c6e0e4670851e1c1fb3222bf847`.
- `main-integration-2026-11-26.json`: `ac7f83a7f561591c16538e5facbb8cafeea09238b8dd0d015f59e9dc0f4ed453`.

Only Start Task is changed among the workflow exports. Human review and merge are required before any separately authorized production deployment. Legacy drafts without the current preserved-requirements format must be refined again; the existing current specification on Issue #24 already uses that format. Its existing approval of a receipt is intentionally still invalid.
