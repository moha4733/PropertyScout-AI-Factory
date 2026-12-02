# Basic A feedback refinement validation — 2026-12-02

## Result

PASS: 33 local regression tests and the isolated n8n engine harness passed for the feedback-enabled Refine Task export. Production deployment is pending human review and merge.

The local suite was run with:

```sh
python3 -m unittest discover -s factory/tests -v
```

The final engine run imported inactive test copies into a disposable database in a new ephemeral container, using the existing `factory-t004-net` network and the same recorded n8n image. It did not start or alter the stopped historical `factory-t004-n8n` container or its volume. The unchanged Start Task export was exercised only as an isolated test copy.

Reproduction (stage the three files into a dedicated temporary directory first):

```sh
mkdir -p /private/tmp/basic-a-feedback-validation
cp factory/workflows/refine-task.json factory/workflows/start-task.json factory/tests/feedback_n8n_harness.cjs /private/tmp/basic-a-feedback-validation/
docker run --rm --name factory-basic-a-feedback-validation \
  --network factory-t004-net --add-host host.docker.internal:host-gateway \
  --mount type=bind,source=/private/tmp/basic-a-feedback-validation,target=/validation,readonly \
  --entrypoint node \
  n8nio/n8n@sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d \
  /validation/feedback_n8n_harness.cjs /validation
```

No credentials or existing n8n storage are mounted. All GitHub HTTP calls use a local synthetic fixture server. One generation uses the actual local Ollama `llama3.2:3b` model; negative model cases use controlled fixture responses. This establishes n8n node/expression/HTTP execution and local model integration, not real GitHub credential or permission behavior.

The engine harness verified:

- Waiting and Ready feedback revisions, verified owner identity, and existing exclusions.
- Transition to Refining and durable feedback receipt before model execution.
- Repeated polling does not regenerate or write another receipt/specification for consumed feedback.
- Complete original Issue body and all eleven original acceptance criteria remain verbatim in specifications.
- A real Ollama-generated revision passes the one-to-one criterion verification mapping. That model response included open questions and correctly remained Waiting for you.
- An incomplete five-criterion model response publishes no specification and leaves Refining; Start Task cannot approve that attempt.
- With complete fixture model output, approval of an older specification cannot approve its revision; fresh approval of the new comment permits the existing handoff.
- Ordinary comments and feedback from another account cause no mutation or generation.

The local tests additionally cover edited comments, bot/App identities, complete comment-history bounds, oversized/absent original requirements, missing/duplicate/unknown criterion mappings, unchanged approvals, pairing across multiple Issues, and concurrent Issue changes detected by the pre-claim recheck.

## Preservation

Read-only production fingerprints before and after isolated testing matched:

| Record set | Count | SHA-256 of ordered database rows |
| --- | --- | --- |
| Workflow definitions | 20 | `8d46687d1c42e437bcf0e97cf8307ad48275902d27bbc6db78c2cdfcca7adaed` |
| Credential records (encrypted; values not printed) | 7 | `9258d83645bb4f0a5e4c6381425f1d0ddb4943d3721e70646a815a9dcee3565a` |

Issue #24 remained at `factory:waiting-for-you`, with two comments and `updated_at: 2026-12-02T09:33:16Z`. No real Issue labels, comments, or specifications were written during testing. The runner was not implemented. Application source and the Start Task/Track Pull Requests exports have no diff.

The two pre-existing uncommitted evidence files were not edited or included in this change:

| File | SHA-256 |
| --- | --- |
| `basic-a-runtime-2026-11-26.json` | `9c496d210277c78f476f7787bb8c5a79d8198c6e0e4670851e1c1fb3222bf847` |
| `main-integration-2026-11-26.json` | `ac7f83a7f561591c16538e5facbb8cafeea09238b8dd0d015f59e9dc0f4ed453` |

## Deployment boundary

Human review and merge precede manual import of the merged Refine Task export into main n8n. Preserve the existing repository inputs, `product_owner_id`, `excluded_issue_numbers: 19,3,16`, and credential binding. No production import, activation change, or unrelated workflow change was performed for this fix. After deployment, the Product Owner can submit a new `factory feedback` comment on Issue #24; its existing ordinary feedback comment intentionally does not trigger the command path.
