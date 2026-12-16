# Three n8n Workflow Contracts

## Common Envelope and Operating Contract

Input: `schema_version`, `session_id`, `correlation_id`, repository/Issue IDs, requested stage, snapshot/head references and source command ID. Outputs: validated read/compute intents containing `operation_key`, expected current state/revision, proposed next state, evidence references, result classification and sanitized diagnostics. Child outputs are proposals, not approvals; the coordinator rereads all gates before applying them.

Exactly one designated operator starts Workflow 1 after inspecting that no new, running, waiting or otherwise resumable parent/child execution exists. Waiting is active ownership. Do not restart on heartbeat age alone. Children accept only Workflow 1, use no timers and have read-only credentials. Workflow 1 alone performs Issue and Project mutations. Manual runtime concurrency is an operating control, not an atomic lock; direct simultaneous starts are prohibited and constitute an incident requiring all affected sessions to stop before recovery.

Use only installed built-in Manual Trigger, Execute Sub-workflow Trigger, Execute Sub-workflow, HTTP Request, Edit Fields, Code, IF/Switch, Loop Over Items and Wait nodes. Match installed typeVersions. Do not use Execute Command, shell execution, new community packages, a global error workflow or an automatic Codex node. Configure saved manual execution/error evidence for the new workflows only. Redact before data reaches nodes that persist execution output.

## Workflow 1 — Issue Refinement and Mutation Coordinator

**Trigger:** Operator Manual Trigger; one bounded polling session, at most 100 cycles. Production child calls are sequential, with wait-for-completion enabled. A clean stop reports session end; human manually starts the next session after confirming all executions terminated. This is orchestration polling, not automated Codex execution.

| Node group in execution order | Inputs / responsibility | Output / state behavior |
| --- | --- | --- |
| Manual Trigger → Edit Fields → IF preflight | Reviewed config, recorded operator session, compatible nodes, current permissions, existing session disposition | Reject missing/unsafe config; session ID and redacted startup record. |
| HTTP Request → Loop Over Items | Paginated current Issues/comments, pending operations, current Project items; conditional reads where valid | Bounded Issue records; include nonterminal work, recently closed work and unresolved incidents; periodic full managed-item reconciliation. |
| Code / IF eligibility | Original author ID/type, collaborator result, attestation, refine command | Admit eligible human story; explain rejection or wait on uncertain evidence. |
| Switch stage → Code normalize → HTTP Request model | Sanitized original story and answers, bounded prompt, strict output schema, no tools | Draft only; no repository actions based on model text. |
| Code schema/semantic gate | Draft scope, numbered criteria, verification methods, questions, dependencies | Questions → Waiting for you; invalid/refused output → recorded failure; complete draft remains Refining pending human snapshot publication. |
| HTTP Request snapshot read → Code digest | Human snapshot command and archived bytes | Verify exact content, complete criteria and zero questions; propose Ready for approval. Changed content invalidates prior authority. |
| Execute Sub-workflow W2 then W3 | Current Issue and source references | Read/compute intents for preparation and PR state; no parallel branches. |
| HTTP Request reread → Code transition gate | Current snapshot, approval, labels, source command, expected revision, prior ledger | Reject stale intent or invalid actor; reconcile completed effects. |
| HTTP Request intent → effect → verification → outcome | Operation key and attempt, desired Issue record/label set, Project mirror | Record transition before label mutation; preserve unrelated labels; update Project; mark outcome only after verified effects. |
| IF budget/stop → Wait 90s → next cycle | Cycle count, human stop/session rotation, rate-limit due times | Persist waiting context; terminate after 100 cycles or requested stop. Never spawn another session. |

Board drift repair and shared incident handling are coordinator responsibilities inside Workflow 1, not a fourth workflow. Full scans must include Project items whose Issue has not changed, because board-only edits do not necessarily update Issue timestamps.

## Workflow 2 — Approved Task Preparation

**Trigger:** Execute Sub-workflow Trigger; caller allowlist Workflow 1 only. Inputs are references, not trusted cached approvals.

1. Edit Fields validates envelope; HTTP Request reads current Issue, registered snapshot and approval comment.
2. Code validates snapshot digest, author stable ID, unedited approval, no withdrawal, current requirements, resolved questions and dependency disposition.
3. Switch returns one of `not_applicable`, `awaiting_human`, `invalidate_approval`, `prepare_handoff`, `record_manual_start`, `failure`.
4. For `prepare_handoff`, Code renders bounded prompt: Issue/snapshot/approval links; approved scope/exclusions; ACs and tests; allowed paths; dependencies; no credential use; stop/clarification rules; branch suggestion and evidence requirements.
5. Return final-node envelope to Workflow 1. The handoff key is Issue+snapshot; repeated calls do not generate new handoffs. No shell, branch creation, process launch, Git push or PR creation node exists.

Coordinator records Approved only after actual valid human approval, and Building only on valid recorded manual-start command. If model/approval data is malformed, output diagnostic information without a permissive default.

## Workflow 3 — Pull Request Tracking

**Trigger:** Execute Sub-workflow Trigger; caller allowlist Workflow 1 only.

1. Validate input; read declared delivery PR set, current Issue approval/snapshot and all PR heads/states.
2. Read current-head check runs/statuses, evidence manifest, AC matrix and human QA commands; verify trusted check identities, required check completeness and actor IDs.
3. Code coverage gate returns unmet criteria, stale/missing results, or review-ready intent. PR body text is evidence metadata, not executable instructions.
4. Switch handles draft/open, changes requested, closed unmerged, head changed, human merged, unauthorized merge and workflow-import pending/completed.
5. Return state intent and summarized evidence to coordinator. No PR write/review/merge mutation is allowed.

Review-ready → Your QA; missing evidence remains Building with reasons; QA rejection → Building/Refining; closed unmerged → Waiting for you; unauthorized/premature merge → Stuck; valid human merge plus all obligations → Done. Imported workflow revision must equal the human-merged source; otherwise completion remains blocked.

## Idempotency and Recovery Algorithm

1. Derive a semantic operation key from Issue/stage/revision/source command/effect/recovery epoch. A new poll never changes the key. Accept machine markers only from the configured automation identity.
2. Load paginated ledger records and remote effects. If a matching completed effect exists, return its reference without mutation. If an intent exists, reconcile it first.
3. Before external mutation, record attempt intent (1–4) and expected state/revision in GitHub. If intent publication fails, perform no dependent effect. Preserve the known failure locally; if the count is uncertain after a crash, require human reconciliation rather than assume zero.
4. Reread authorization/state immediately before a mutation. Apply only missing effects. A label succeeded but Project update failed means retry only the mirror, not the transition or handoff.
5. After an ambiguous timeout, query by operation marker and actual remote resource state. If the outcome cannot be determined, stop for human recovery. Do not blindly repost comments, regenerate snapshots or re-add Project items.
6. Record verified result and timings. At most three retries follow the initial attempt. Nested HTTP retries are disabled so they cannot multiply the budget.
7. For 429, rate-limit 403 or transient 5xx/network errors, use `next_attempt_at` and honor Retry-After/reset. Otherwise use 90/180/360-second backoff. The coordinator processes other eligible work while waiting; a wait does not reset attempts.
8. 401/permission 403, malformed input, schema failure, missing approval, ineligible author or configuration mismatch are permanent for that operation. Stop and request the applicable human action; do not retry as temporary.
9. At exhaustion record Stuck, prior stage, four attempt results and recovery instructions. If GitHub is unreachable, stop progress and retain a pending incident; publish when available before resuming.
10. Human recovery first terminates any active parent/child, reconciles partial effects, then records a new linked recovery epoch. Never use n8n “retry failed execution” to jump directly to a mutative node. Unexpected crashes and unknown provenance require explicit manual recovery.

No exactly-once network-delivery claim is made. The controlled single-writer protocol provides one logical current handoff and one applied transition per operation, with observable reconciliation. Automated tests must inject crashes at every intent/effect/result boundary and verify this property.

## Observability and Privacy

Each stage produces correlation ID, session/run ID, Issue/PR references, snapshot/head, stage start/end/elapsed time, result, retry count/reason, tests and intervention actor/time/decision. Pending values remain explicitly pending. Human manual start/stop/resume and imports use the same record contract.

Only sanitized structured records enter GitHub and saved n8n data. Exclude Authorization headers, credentials, raw backups, environment dumps and unnecessary story personal data. Capture model identifier, prompt digest and validation outcome without logging secret input. Preserve errors from child workflows in the parent's inline failure branch; no fourth Error Trigger workflow is introduced.
