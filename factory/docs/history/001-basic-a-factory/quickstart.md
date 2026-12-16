# Basic A Implementation Validation Guide

This guide describes validation after implementation. No factory scripts, workflow exports, credentials or test suites have been implemented by this planning task. Commands marked **future** are interfaces the implementation must provide, not commands claimed to work now. No restore trial is required.

## 1. Preconditions and Approval

- Product Owner approves the current immutable specification snapshot in its GitHub Issue; record their stable numeric ID and separate operator identity.
- Record repository and Project ownership, runtime versions, three workflow IDs and trusted CI producers. Follow [GitHub contract](contracts/github.md) for permissions and commands.
- Provide an isolated test repository/Project and test n8n environment matching the existing runtime version; do not copy production credentials or private data into fixtures. Candidate definitions may run there for tests but must not be activated in the production container before human merge.
- For manual Codex, use a separate checkout in an isolated environment without operator GitHub/SSH credentials, home directory secrets or Docker socket. Human pushes and opens the PR outside that environment. Validate these restrictions before starting work.
- Ensure one designated coordinator operator and the documented zero-active-execution startup check. Operational startup is blocked if serialization, permissions or persistence cannot be verified.

Read-only repository baseline commands available today:

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git ls-files application/
```

Do not treat a clean working tree as proof of runtime preservation. Record the pre-existing application tree/content hashes for comparison; no product modification is part of factory bootstrap unless separately approved.

## 2. Inventory and Backup Completeness

Before later authorized imports, the human operator records a redacted manifest containing:

- Existing container ID/name, image digest/version, creation identity, mounts, networks, restart policy and relevant configuration fingerprints; do not publish raw environment or `docker inspect` dumps.
- n8n version, storage/database type, workflow IDs/definitions/active or published state, credential IDs/types, users/settings and any custom nodes.
- Database location and consistency-safe backup method; encryption-key source and protected backup reference; binary/execution-data locations, external database/storage and deployment-file references.
- Every recoverable asset mapped to backup artifact, size/checksum, capture time, access protection and completeness result. Do not expose key values or decrypted credentials in GitHub.

The backup must include more than exported workflows. If SQLite is live, use an available consistent database backup/snapshot mechanism; an ordinary copy of a changing SQLite file is not accepted. For external databases, use their existing consistent backup capability and include external binary storage. If no safe method is available without changing the existing environment, stop and raise a separate operational decision. Do not recreate the container, install tooling, rotate the encryption key or change mounts to make this task easier.

Verify manifest coverage is 100%, files exist and have expected checksums/nonzero sizes where applicable, archive integrity can be inspected, and the protected original key is available to the authorized operator. Record `restore_trial: deferred` and `restorability_demonstrated: false`. This verifies completeness, not restoration.

## 3. Test-First Implementation Checks

**Future** implementation commands, run from repository root:

```bash
npm --prefix factory ci
npm --prefix factory run test:unit
npm --prefix factory run test:contract
npm --prefix factory run test:integration
npm --prefix factory run validate:workflows
npm --prefix factory run security:check
```

The implementation must define and document those scripts. Unit tests use the built-in Node test runner; contract/integration tests include schema validation and fixture HTTP responses. `validate:workflows` checks exactly three exports, compatible node versions, no embedded secrets, no shell/Codex/merge nodes, sequential child calls and caller restrictions. `security:check` runs automated secret detection and dependency/policy checks using pinned reviewed tooling.

Record failing-test evidence for the intended reason before implementing each functional change, then passing results at the final revision. Test the actual workflow JSON in the isolated n8n environment, not only helper functions. Inject GitHub/model failures through a fixture server in that test environment. No production configuration changes are needed for test injection.

The existing mobile app has no test script. Factory validation must not fabricate an application test result; an approved product task must introduce appropriate functional/regression tests before changing product behavior.

## 4. Acceptance Verification Matrix

| Criteria | Automated validation | Human demonstration / evidence |
| --- | --- | --- |
| AC-01 | Eligible story → required structured fields, unique measurable ACs, verification methods | Three representative stories, original intent review (SC-001). |
| AC-02 | Missing decision pauses and records question; no invented answer/approval | Answer round trip via Issue. |
| AC-03 | Stable-ID match, unedited approval command, digest and snapshot registration required | Product Owner approves one snapshot; renamed-account fixture still matches ID. |
| AC-04 | Content/editorial edits, deleted/edited approval and withdrawal invalidate handoff | Observe return to Refining; local operator stops affected work. |
| AC-05 | Same Issue/snapshot produces one current handoff, remains Approved, no executable launch node | Download and review bounded handoff. |
| AC-06 | Missing/stale approval rejects start; valid manual-start record maps to Building | Human manually starts isolated Codex and records run/branch. |
| AC-07 | Missing AC coverage, wrong-head evidence or absent functional tests block readiness | PR includes red/green and regression evidence plus appropriate manual supplements. |
| AC-08 | Question/stop/exhaustion pauses; response and approval required for resume | Human stop/answer/recovery with attributable records. |
| AC-09 | Draft/incomplete/failed-check PR cannot reach Your QA | Manually created linked PR passes gates. |
| AC-10 | Rejection returns correct state; changed head invalidates QA | Product Owner requests correction and accepts new head. |
| AC-11 | Bot/wrong-person merge, missing QA or unmerged required PR blocks Done; negative permission test denied | Product Owner personally merges all required PRs. |
| AC-12 | Closed-unmerged PR, unrelated merge and Issue closure do not complete work | Review discrepancy record and Waiting for you. |
| AC-13 | Structured record fields, elapsed times, pending result handling and redaction | Product Owner reconstructs each demonstration story in ≤5 minutes (SC-005). |
| AC-14 | Duplicate/delayed events, crash boundaries, partial mutations, 429/5xx, four-attempt exhaustion, no reset on replay | Stop parent/child; reconcile and manually restart without duplicate effects. |
| AC-15 | Export collision guard, merged-revision gate, inventory comparison and completeness validation | Same existing container; protected complete backup; import and post-check evidence, restore trial deferred. |
| AC-16 | Prompt injection, forged markers, untrusted URLs, credential leakage and denied mutation tests | Inspect credential separation and current security evidence. |
| AC-17 | All nine label mappings, invalid label changes, direct board drift and partial mirror failure | View all nine columns; edit board status and observe documented correction. |
| AC-18 | Human collaborator accepted; outsider/bot/known agent rejected; 403 is not non-membership | Human attestation, collaborator evidence and Product Owner approval retained. |

Additional operational tests: duplicate coordinator-start procedure must refuse a second session; a waiting coordinator counts as active. Test persisted Wait through a test-instance interruption, parent cancellation with active child, lost cursor, malformed GraphQL response, oversized model output, stale credential and deleted snapshot. A crash after a successful remote write must recover by inspection, not repetition. Verify a 20-Issue healthy-service sample meets the five-minute reconciliation target with complete pagination.

## 5. Human Bootstrap and Project Setup

1. Record account and repository permission preflight evidence without secrets. On personal Projects, test the separate Project-only credential rather than widening repository scopes.
2. Human creates Project/fields/board/labels as specified in [contracts/github.md](contracts/github.md), records actual IDs and disables conflicting Status automation. Demonstrate a read-only display of the nine columns before automation adoption.
3. Human publishes snapshot bytes, posts `factory snapshot ...`, and then the Product Owner posts `factory approve sha256:...`. Verify the exact command grammar and denial cases in a test Issue first.
4. Implement and test the workflow definitions through a reviewed PR. Human Product Owner merges; only that source revision is eligible for production import.

## 6. Manual Import and Preservation Check

1. Complete the inventory/backup manifest above. Human records merged source SHA and checks that each export creates a fresh Basic A workflow ID, without colliding with existing IDs.
2. Human imports definitions inactive first, binds only new authorized credential records, configures children to allow only the coordinator and confirms node compatibility. Existing credentials must not be edited or replaced.
3. Compare container ID, image, mounts and configuration; existing workflow definitions and states; existing credentials and stored-data inventory. Permit only approved additions and ordinary execution-history changes. Do not compare a live database's total byte hash as though normal history growth were corruption.
4. If any discrepancy occurs, stop activation and record Stuck. Do not automatically restore an entire database or overwrite unrelated newer data. Human recovery is a separate recorded decision.
5. After successful checks, human makes only the new merged workflows available as required by the installed version, confirms zero active/resumable sessions and starts one coordinator. Record importer, time, revision, IDs, checks and backup references in GitHub.

## 7. Manual Codex and Delivery Demonstration

Use a small separately approved product or factory change. Human creates a feature branch/worktree, reads the exact handoff and verifies approval immediately before launch. The local Codex task receives only approved scope and relevant files. It writes the intended failing automated test, implements the behavior and records passing checks. Questions or revoked approval stop work; no automatic timeout/restart/queue is introduced.

Human reviews scope and security evidence, pushes outside the isolated Codex session and opens the PR. Tracking should enter Your QA only with current-head evidence. Product Owner records QA acceptance and merges personally. For workflow changes, manually import the merged revision and submit preservation evidence before expecting Done.

Demonstrate all nine states; complete the three-story set, one clarification, one rejection/correction, duplicates, failures/exhaustion/recovery and closure without delivery. Preserve evidence by AC ID and verify SC-001–SC-008. Phase acceptance is a Product Owner decision in GitHub after all required work is merged; passing this guide does not automatically authorize Basic B.

## 8. Sessions, Outages and Recovery

At clean session end (100 cycles or operator stop), record disposition and verify parent and children terminated before a new start. No overlapping production/test sessions may share mutating credentials. On crash, inspect running/waiting child executions, stop unresolved ownership and reconcile GitHub ledger first. Never retry directly from a failed write node. Respect exhausted attempt budgets and require a new human recovery decision.

If GitHub was unreachable, publish the pending redacted outage record before progressing. If saved execution data is absent or attempt counts cannot be established, human reconstructs and records the incident; do not infer approval, a new retry budget or completion from local absence. Resume against current snapshot, approval, evidence and state.
