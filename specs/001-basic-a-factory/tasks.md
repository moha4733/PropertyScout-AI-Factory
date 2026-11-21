# Tasks: Phase Basic A — PropertyScout-AI-Factory

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [GitHub contract](contracts/github.md), [workflow contract](contracts/workflows.md), [quickstart.md](quickstart.md), and Constitution v2.0.0 in `.specify/memory/constitution.md`.

**Status**: Implementation backlog only. Generating this file does not approve implementation, create external resources, change Docker configuration, or authorize workflow imports. All tasks are initially incomplete.

**Tests**: Functional work follows failing test → implementation → passing tests/refactoring. Record the intended failure and final passing revision in GitHub-linked evidence. Manual checks supplement automated functionality tests. Never report the existing application as having a test script.

**Execution constraints**: Every development task must link to a human-created GitHub Issue and the Product Owner-approved specification revision. T001 is the implementation gate, including for bootstrap. Questions stop affected work and are recorded in the Issue; resume requires an attributable human answer and current approval. Only the Product Owner approves specifications, accepts QA, and merges. Candidate workflows may be tested in isolation; production import is manual and uses a human-merged revision only. Preserve `application/`, its lockfile, and the existing n8n container/configuration/data. No Python runner, automatic Codex startup/restart, automatic PR creation, Basic B scheduling/timeout implementation, Neo4j, embeddings, GraphRAG, or MCP.

## Format and paths

`- [ ] Tnnn [P?] [USn?] Description with file path`

- `[P]` identifies independent files/work that may run concurrently **after the stated prerequisites**. It does not authorize multiple coordinator sessions or shared mutating test credentials, and would not override Basic B's single-task rule in that later phase.
- `HUMAN APPROVAL` requires a Product Owner decision recorded in GitHub. `HUMAN MANUAL` requires personal operator action. These markers appear in descriptions, preserving the checklist grammar. All other tasks still inherit T001 and human review/merge gates.
- Paths are repository-relative. Proposed `factory/` and `.github/` paths are future outputs, not files created by task generation. Evidence paths contain sanitized summaries and links; GitHub remains authoritative. Raw backups, credentials, production dumps, and sensitive logs stay outside the repository.
- Data-model citations use the exact entity and field wording from the canonical table, including prose field names. The table is not a literal JSON API: define machine keys in schemas while documenting their mapping to the cited fields. Common `schema_version`, UTC timestamps, repository/Issue identifiers, and decimal-string numeric account IDs apply to every record per [data-model.md](data-model.md).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish approval, environment facts, isolation, and a factory-only validation harness before functional implementation.

- [ ] T001 HUMAN APPROVAL / HUMAN MANUAL — Have a human personally submit/link the Basic A bootstrap Issue, publish and retain the exact specification revision, and have the Product Owner explicitly approve that revision in GitHub; record Issue, approval, designated stable account ID, operator identity, scope, and task-to-Issue mapping in `factory/docs/evidence/bootstrap-approval.md`; stop implementation until this gate is satisfied.
- [ ] T002 HUMAN MANUAL — Record read-only application tree/content hashes and existing container identity, image digest, installed n8n/node/Docker versions, node typeVersions, storage layout, mounts, configuration fingerprints, workflow IDs/states, credential metadata, and available consistent backup mechanism in `factory/docs/evidence/baseline.md`; redact secrets and stop for a separate decision if existing configuration must change (depends on T001).
- [ ] T003 HUMAN MANUAL — Prepare a separately isolated test n8n environment matching the recorded runtime, a test repository/Project, fixture-only data, distinct credentials, and an isolated Codex checkout with no GitHub/SSH/home secrets or Docker socket; document access/negative isolation checks in `factory/docs/test-environment.md` without modifying the existing container (depends on T002).
- [ ] T004 Initialize the separate factory test package in `factory/package.json` and `factory/package-lock.json`, pin the reviewed external Node 24 LTS runtime in `factory/.node-version`, and define `test:unit`, `test:contract`, `test:integration`, `validate:workflows`, and `security:check` command entry points per quickstart; incomplete validation must fail explicitly, never return placeholder success (depends on T003).
- [ ] T005 [P] Establish reusable HTTP fixtures, fake clock, deterministic identity/revision builders, and isolated n8n execution adapters in `factory/tests/fixtures/http-server.js` and `factory/tests/fixtures/n8n-harness.js`; keep credential binding external and support crash/error injection for actual candidate workflow tests (depends on T004).
- [ ] T006 [P] Define a sanitized acceptance evidence index/template with test name, AC, expected/actual, environment, head, red/green artifacts, validator, and GitHub links in `factory/docs/evidence/acceptance-index.md`; distinguish pending from passed and supplemental manual checks from functional automation (depends on T004).

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Supply shared contracts, permission boundaries, transitions, observability, and recoverable GitHub writes. Complete this phase before story implementation. Schemas and policies introduced here must already pass their own tests; US4 later adds operational fault qualification.

### Tests first

- [ ] T007 [P] Write and observe failing configuration/common-schema tests in `factory/tests/contract/records.test.js` for all required fields, stable-ID encoding, UTC timestamps, nine-state mapping, missing configuration, and invalid schema versions (depends on Phase 1).
- [ ] T008 [P] Write and observe failing exact-command, actor, transition, GitHub pagination/error, trusted-marker, partial-write, and attempt-budget tests in `factory/tests/unit/foundation.test.js` and `factory/tests/contract/github.test.js`; include quoted commands, GraphQL HTTP-200 errors, permission 403 versus membership failure, 429/5xx, ambiguous timeout, and replay without a new budget (depends on Phase 1).
- [ ] T009 [P] Write and observe failing secret-redaction, host/redirect/size allowlist, structured-log completeness, and pending-outage tests in `factory/tests/unit/security-logging.test.js`; assert credential values cannot enter saved node output, comments, prompts, or artifacts (depends on Phase 1).

### Shared implementation

- [ ] T010 Implement common/configuration schemas and validation in `factory/schemas/common.schema.json`, `factory/schemas/config.schema.json`, `factory/config/basic-a.example.json`, and `factory/policy/config.js`; cite [data-model.md — Deployment configuration](data-model.md#entities-and-validation): `Deployment configuration.repository node ID and owner/name`, `Deployment configuration.Product Owner account ID`, `Deployment configuration.Project owner kind/ID`, `Deployment configuration.Project/field/option IDs`, `Deployment configuration.bot account ID`, `Deployment configuration.credential references`, `Deployment configuration.workflow IDs/versions`, `Deployment configuration.model ID`; apply the common record constraints stated above (depends on T007–T009).
- [ ] T011 HUMAN MANUAL — Verify minimum repository App permissions, Project ownership-specific credential separation, token renewal/expiry handling, trusted CI producers, and enforceable Product Owner-only protected-base merges with auto-merge/bot bypass disabled; exercise successful reads/Issue writes/Project access and denied merge in test resources, recording redacted results and actual IDs in `factory/docs/evidence/permissions.md`; block rollout if controls cannot be enforced, without widening runtime scopes (depends on T010).
- [ ] T012 Implement exact human command parsing and authority dispatch for every command in the GitHub contract in `factory/policy/commands.js`; validate metadata-derived actors, unedited commands where required, argument shapes, current collaborator rights, and malformed/quoted commands without trusting prose or generated text (depends on T008, T010–T011).
- [ ] T013 Implement transition schemas and pure gate evaluation in `factory/schemas/transition.schema.json` and `factory/policy/transitions.js`, including exception/resume transitions, terminal Done, unrelated-label preservation, and evidence-required manual edits; cite [data-model.md — Lifecycle transition](data-model.md#entities-and-validation): `Lifecycle transition.transition key`, `Lifecycle transition.Issue ID`, `Lifecycle transition.previous/next state`, `Lifecycle transition.command/evidence references`, `Lifecycle transition.actor ID`, `Lifecycle transition.reason`, `Lifecycle transition.time`, `Lifecycle transition.previous transition key`, plus [State Mapping and Transitions](data-model.md#state-mapping) (depends on T012).
- [ ] T014 Implement bounded allowlisted REST/GraphQL request construction, complete pagination, conditional reads, error classification, and read-only child interfaces in `factory/policy/github.js`; preserve current security-gate reads, separate writes by at least one second, disable nested automatic HTTP retries, and reconcile item additions independently from field assignment (depends on T013).
- [ ] T015 Implement intent/effect/result ledger schemas and reconciliation in `factory/schemas/operation.schema.json` and `factory/policy/operations.js`; cite [data-model.md — Operation / attempt](data-model.md#entities-and-validation): `Operation / attempt.operation key`, `Operation / attempt.workflow/stage`, `Operation / attempt.Issue/revision IDs`, `Operation / attempt.semantic source identity`, `Operation / attempt.recovery epoch`, `Operation / attempt.attempt 1–4`, `Operation / attempt.intent/result`, `Operation / attempt.next_attempt_at`, `Operation / attempt.effect markers`, `Operation / attempt.timing/error class`; implement semantic keys, trusted automation markers, intent-before-effect, rereads, ambiguous-write inspection, missing-effect-only repair, provider backoff or 90/180/360 seconds, permanent-error stops, four-attempt exhaustion, and linked human recovery epochs (depends on T014).
- [ ] T016 Implement structured redaction/logging and outage persistence adapters in `factory/policy/observability.js` and `factory/schemas/outage.schema.json`; cite [data-model.md — Outage record](data-model.md#entities-and-validation): `Outage record.correlation/operation key`, `Outage record.known attempt`, `Outage record.sanitized error/time`, `Outage record.pending GitHub publication`; include stage timings/elapsed time, Issue/PR/revision, actor/intervention, outcome/retry/test references; stop progression during reporting outages, publish pending incidents first, and require human reconstruction if persistence/attempt history is uncertain (depends on T015).
- [ ] T017 Run the foundational suites to green and record intended failures, passing revision, permission/isolation evidence, and unresolved deployment blockers in `factory/docs/evidence/foundation.md`; verify no schema, transport, or logging implementation bypasses the ledger or authority gates (depends on T016).

**Checkpoint**: Foundation passes in isolation; nothing is activated in production.

## Phase 3: User Story 1 — Refine and approve a human story (Priority: P1, MVP)

**Goal**: An eligible personally submitted story becomes a reviewable immutable specification with verified human approval; no coding starts.

**Independent test**: In test resources, process a collaborator story through refinement, one clarification round trip, snapshot publication, and stable-ID approval. Reject outsider/agent provenance and stale/edited/wrong-actor approvals. Validate AC-01–AC-04 and AC-18 without launching Codex.

### Tests first

- [ ] T018 [P] [US1] Write and observe failing eligibility, snapshot canonicalization/retention/digest, and approval tests in `factory/tests/unit/refinement.test.js`; cover collaborator attestation, bots/known agents even with human credentials, unknown provenance, account rename, missing/wrong ID, editorial changes, unavailable snapshots, edited/deleted approval, concurrent change and withdrawal (depends on Phase 2).
- [ ] T019 [P] [US1] Write and observe failing structured-model and refinement workflow tests in `factory/tests/contract/refinement.test.js` and `factory/tests/integration/refinement.test.js`; cover required story/AC fields, ambiguity, refusal, truncation, oversized response, injection, schema/semantic failure, publication wait, and stop/resume with fixture model responses (depends on Phase 2).

### Implementation

- [ ] T020 [US1] Implement story admission schema/policy and personal-submission Issue template in `factory/schemas/story.schema.json`, `factory/policy/eligibility.js`, and `.github/ISSUE_TEMPLATE/factory-story.yml`; cite [data-model.md — Story](data-model.md#entities-and-validation): `Story.Issue node ID/number/URL`, `Story.original author ID/type`, `Story.original body reference/digest`, `Story.collaborator check timestamp/result`, `Story.personal attestation`, `Story.phase`; preserve original intent and distinguish inaccessible membership checks from actual ineligibility (depends on T018–T019).
- [ ] T021 [US1] Implement specification and registration schemas, canonical UTF-8 hashing, safe immutable-blob retrieval, and snapshot validation in `factory/schemas/specification.schema.json`, `factory/schemas/snapshot-registration.schema.json`, and `factory/policy/snapshots.js`; cite [data-model.md — Specification snapshot and Snapshot registration](data-model.md#entities-and-validation): `Specification snapshot.snapshot_id`, `Specification snapshot.canonical bytes`, `Specification snapshot.schema version`, `Specification snapshot.Issue ID`, `Specification snapshot.original story`, `Specification snapshot.benefit`, `Specification snapshot.scope`, `Specification snapshot.exclusions`, `Specification snapshot.assumptions`, `Specification snapshot.dependencies`, `Specification snapshot.edge cases`, `Specification snapshot.criteria`, `Specification snapshot.unresolved questions`, `Specification snapshot.prompt/model revision`, `Snapshot registration.Issue ID`, `Snapshot registration.digest`, `Snapshot registration.full commit ID`, `Snapshot registration.repository-relative path`, `Snapshot registration.permanent URL`, `Snapshot registration.publisher ID/time` (depends on T020).
- [ ] T022 [US1] Implement approval validation/invalidation in `factory/schemas/approval.schema.json` and `factory/policy/approval.js`; cite [data-model.md — Approval](data-model.md#entities-and-validation): `Approval.Issue ID`, `Approval.snapshot digest`, `Approval.comment ID/URL`, `Approval.author stable ID`, `Approval.creation/update times`, `Approval.exact body digest`, `Approval.observed_at`, `Approval.validity/revocation reason`; enforce current snapshot, human identity, fresh unedited comment, retained fingerprint, withdrawal/deletion/edit rejection, and return to Refining without inferring authority from labels (depends on T021).
- [ ] T023 [US1] Implement constrained draft refinement prompt and semantic checks in `factory/prompts/refinement.md` and `factory/policy/refinement.js`; use Responses API structured output with no tools, bounded sanitized inputs/outputs, explicit unanswered questions and measurable unique criteria, capturing model ID/prompt digest without secret data (depends on T022).
- [ ] T024 [US1] Implement Workflow 1's manually started coordinator and refinement path in `factory/workflows/issue-refinement.json`, embedding/versioning tested policy logic and installed built-in node types; connect eligibility/model/snapshot/approval/ledger/logging gates, paginate records including closed work/incidents, enforce bounded 100-cycle sessions and persisted 90-second Wait, use inline errors, and leave later child integrations for T034/T045; no fourth workflow or automatic launcher (depends on T023).
- [ ] T025 [US1] HUMAN MANUAL — Document and exercise human snapshot publication under `factory/specifications/issues/<issue>/snapshots/<digest>.json`, protected archive retention, snapshot registration, Product Owner approval, and clarification in `factory/docs/snapshot-publication.md`; never give n8n Contents-write access or count a mutable comment as archived bytes (depends on T024).
- [ ] T026 [US1] Run unit/contract and actual isolated Workflow 1 tests to green; HUMAN MANUAL / HUMAN APPROVAL — evaluate three representative stories, including one clarification, with the selected model/prompt, personally publish/approve a test snapshot, and record intent fidelity, all required sections, denial cases and AC-01–AC-04/AC-18 evidence in `factory/docs/evidence/us1.md` (depends on T025).

**Checkpoint**: US1 MVP is demonstrated in isolation. Production adoption waits for all three workflows and US4 preservation gates.

## Phase 4: User Story 2 — Manually implement the approved task (Priority: P1)

**Goal**: Produce one bounded current handoff, record manual execution, stop safely, and collect test-first evidence without automation launching the agent.

**Independent test**: Seed a valid approved snapshot in test resources; repeated preparation yields one handoff and keeps Approved. A valid recorded manual start enters Building; invalid approvals do not. Exercise stop/question/resume and evidence validation against AC-05–AC-08.

### Tests first

- [ ] T027 [P] [US2] Write and observe failing handoff uniqueness, allowed-scope/dependency, start/stop/resume, new-run identity, and approval-invalidation tests in `factory/tests/unit/preparation.test.js`; cover pending/missing results, answer versus materially changed scope, and no automatic restart (depends on US1 checkpoint).
- [ ] T028 [P] [US2] Write and observe failing child-envelope/caller restriction, sequential coordinator invocation, and actual preparation workflow tests in `factory/tests/contract/preparation.test.js` and `factory/tests/integration/preparation.test.js`; prove no shell, branch creation, push, Codex startup, or PR-creation nodes (depends on US1 checkpoint).

### Implementation

- [ ] T029 [US2] Implement handoff schema and rendering in `factory/schemas/handoff.schema.json` and `factory/policy/handoff.js`; cite [data-model.md — Handoff](data-model.md#entities-and-validation): `Handoff.key derived from Issue ID + snapshot digest`, `Handoff.approval reference`, `Handoff.scope`, `Handoff.criteria`, `Handoff.verification obligations`, `Handoff.dependency disposition`, `Handoff.stop conditions`, `Handoff.suggested branch`, `Handoff.status`; retain obsolete handoffs as invalid history and return one current logical handoff (depends on T027–T028).
- [ ] T030 [US2] Implement run/manual intervention schema and policy in `factory/schemas/run.schema.json` and `factory/policy/runs.js`; cite [data-model.md — Run](data-model.md#entities-and-validation): `Run.run ID`, `Run.Issue/snapshot/handoff IDs`, `Run.operator`, `Run.manual start/end`, `Run.elapsed time`, `Run.feature branch/base/head`, `Run.status`, `Run.tests/log links`, `Run.intervention references`; require a new run ID on restart and current gates after recorded human answer/recovery (depends on T029).
- [ ] T031 [US2] Implement verification evidence schema and validation in `factory/schemas/verification.schema.json` and `factory/policy/evidence.js`; cite [data-model.md — Verification result](data-model.md#entities-and-validation): `Verification result.AC ID`, `Verification result.method kind`, `Verification result.test identifier/command or manual steps`, `Verification result.environment`, `Verification result.expected/actual`, `Verification result.pass/fail/pending`, `Verification result.head SHA`, `Verification result.validator`, `Verification result.artifact URL`, `Verification result.red/green refs`; enforce functional automation, regression evidence for fixes, current revision and complete manual supplements, with failing/green cases added to `factory/tests/unit/preparation.test.js` before implementation (depends on T030).
- [ ] T032 [US2] Write the bounded manual agent prompt in `factory/prompts/manual-codex.md` and execution runbook in `factory/docs/manual-execution.md`; include approved paths/scope, test-first obligations, isolation preflight, immediate prelaunch approval check, local human supervision on revocation/question, new-run restart, and human push/PR handoff outside Codex (depends on T031).
- [ ] T033 [US2] Implement Workflow 2 in `factory/workflows/approved-task-preparation.json` with only the sub-workflow trigger, Workflow 1 caller allowlist, read-only credentials, fresh GitHub/snapshot/approval reads, declared result classifications, bounded handoff intent, and no external mutations or agent execution (depends on T032).
- [ ] T034 [US2] Integrate Workflow 2 sequentially with wait-for-completion into `factory/workflows/issue-refinement.json`; reread gates before coordinator writes, retain Approved on preparation, move to Building only on a valid human-start record, and invalidate stale handoffs on every approval change (depends on T033).
- [ ] T035 [US2] Run preparation and actual workflow integration tests to green; HUMAN MANUAL — demonstrate isolated manual start, question/stop, recorded answer and new-run resume for a separately approved small change, attach red/green and scope evidence to GitHub, and summarize AC-05–AC-08 results in `factory/docs/evidence/us2.md`; delivery/merge is completed in US3 and the final production demonstration (depends on T034).

**Checkpoint**: Handoff and execution-record behavior works without an automated runner; no completion is inferred from an agent message.

## Phase 5: User Story 3 — Review delivery and retain human control (Priority: P1)

**Goal**: Track a human-created PR set through current-head verification, Product Owner QA and personal merge, with no premature Done.

**Independent test**: Seed approved Issue/run/evidence and exercise draft, incomplete, passing, rejected, new-head, closed, merged, and import-pending PR fixtures. Only the current accepted and human-merged complete delivery set can finish (AC-09–AC-12).

### Tests first

- [ ] T036 [P] [US3] Write and observe failing delivery/QA gate tests in `factory/tests/unit/delivery.test.js`; cover complete AC mapping, functional coverage, trusted check identities/current head, missing/skipped/neutral/cancelled/failed checks, changed-head QA invalidation, rejection/scope change, and multiple required PRs (depends on US2 checkpoint).
- [ ] T037 [P] [US3] Write and observe failing actual tracking workflow and merge/import contract tests in `factory/tests/contract/delivery.test.js` and `factory/tests/integration/tracking.test.js`; cover wrong-person/bot/premature merge → Stuck, closed unmerged → Waiting for you, unrelated merge/Issue closure, absent import evidence, and denied mutation capabilities (depends on US2 checkpoint).

### Implementation

- [ ] T038 [US3] Implement delivery schema and current-head check/QA evaluation in `factory/schemas/delivery.schema.json` and `factory/policy/delivery.js`; cite [data-model.md — Delivery](data-model.md#entities-and-validation): `Delivery.Issue ID`, `Delivery.required PR set`, `Delivery.head SHAs`, `Delivery.checks`, `Delivery.AC coverage`, `Delivery.QA comment/actor/head`, `Delivery.merged_by ID/time`, `Delivery.import obligations`; require complete declared delivery membership, configured trusted producers and head-bound human QA (depends on T036–T037).
- [ ] T039 [US3] Implement merge/completion and governance incident policy in `factory/policy/completion.js`; verify actual merger stable ID and all delivery obligations, preserve Your QA while workflow import is pending, reject closure as completion, and keep Done terminal with later regressions requiring a new linked human Issue (depends on T038).
- [ ] T040 [US3] Implement import-evidence schema/validation in `factory/schemas/import.schema.json` and `factory/policy/imports.js`; cite [data-model.md — Import / preservation](data-model.md#entities-and-validation): `Import / preservation.source merge SHA`, `Import / preservation.workflow IDs`, `Import / preservation.importer/time`, `Import / preservation.container identity`, `Import / preservation.redacted inventory manifest`, `Import / preservation.backup completeness/checksum report`, `Import / preservation.post-import comparison`, `Import / preservation.deferred restore flag`; validate merged-source binding and pending/failed preservation outcomes using failing then passing cases in `factory/tests/contract/delivery.test.js` (depends on T039).
- [ ] T041 [US3] Create `.github/PULL_REQUEST_TEMPLATE.md` with Issue/snapshot/approval/run links, AC evidence rows, current head, red/green/regression/security results, manual supplements and factory rollback notes; document human delivery-set and QA commands in `factory/docs/review-delivery.md` (depends on T040).
- [ ] T042 [US3] Write and observe failing workflow-export/policy/security validator tests in `factory/tests/contract/workflow-validation.test.js`; implement `factory/policy/workflow-validation.js` and `factory/config/security-policy.json` to enforce exactly three final exports, compatible installed node versions, caller restrictions, sequential child waits, embedded policy provenance, no secret values/forbidden nodes/merge paths, and pinned reviewed secret/dependency scanners (depends on T041; final three-export run completes at T046).
- [ ] T043 [US3] Add validation-only CI in `.github/workflows/factory-validation.yml` with minimum read permissions, pinned dependencies/tools, all factory commands, sanitized evidence artifacts and current-head result identity; ensure it never launches Codex, writes approvals, creates PRs, merges or imports workflows; wire real validators into `factory/package.json` and verify negative fixtures fail (depends on T042).
- [ ] T044 [US3] Implement Workflow 3 in `factory/workflows/pull-request-tracking.json` with Workflow 1-only caller, read-only credentials, fresh declared PR/approval/head/check/evidence reads, safe PR text parsing, and review/completion/incident intents only (depends on T043).
- [ ] T045 [US3] Integrate Workflow 3 after Workflow 2 with synchronous sequential calls in `factory/workflows/issue-refinement.json`, applying only freshly validated intents through the shared ledger and retaining inline child-error evidence (depends on T044).
- [ ] T046 [US3] Run unit/contract/actual three-workflow integration and CI validation to green; HUMAN MANUAL / HUMAN APPROVAL — personally create the demonstration PR, exercise rejection/correction/current-head QA and human merge, verify incomplete/closed/unrelated fixtures never finish, and publish AC-09–AC-12 and test/security evidence in `factory/docs/evidence/us3.md`; workflow deliveries remain import-pending until US4 adoption (depends on T045).

**Checkpoint**: Review and delivery gates work independently from live imports; no workflow has merge authority.

## Phase 6: User Story 4 — Operate and recover without losing existing assets (Priority: P2)

**Goal**: Keep the nine-state board consistent, recover without duplicate effects, preserve existing assets, and prove safe operational adoption.

**Independent test**: In isolated resources inject duplicate/delayed events, interrupted writes, outages, retry exhaustion and board edits; inspect recovery and evidence. Validate preservation against representative assets before human production adoption (AC-13–AC-18).

### Tests first

- [ ] T047 [P] [US4] Write and observe failing Project mirror tests in `factory/tests/unit/project.test.js` and `factory/tests/contract/project.test.js`; cover all nine labels/options, visible empty columns, manual board drift, invalid labels, missing/multiple labels with valid ledger, unrelated-label retention, unknown option IDs, pagination and partial item/field writes (depends on US3 checkpoint).
- [ ] T048 [P] [US4] Add failing actual-workflow crash-boundary and session tests in `factory/tests/integration/recovery.test.js`; inject crashes before/after intent/effect/result, successful-write timeout, duplicate/delayed events, lost cursor, permanent/temporary errors, four-attempt exhaustion/replay, outage publication, missing persistence, stale tokens, persisted Wait interruption, active child cancellation, unsafe second-start procedure and bounded session exit (depends on US3 checkpoint).
- [ ] T049 [P] [US4] Write and observe failing preservation/backup-manifest and import collision tests in `factory/tests/unit/preservation.test.js`; cover missing database/key/binary/external assets, checksum/archive failures, ordinary history growth, existing credential/workflow/config changes, wrong source revision and colliding IDs; use synthetic assets only (depends on US3 checkpoint).

### Implementation and qualification

- [ ] T050 [US4] HUMAN MANUAL — Create the `PropertyScout — Basic A` Project, nine lifecycle labels and exact Status columns (Ideas, Refining, Ready for approval, Approved, Building, Waiting for you, Stuck, Your QA, Done); add Phase/Specification/Approval record/Run ID/Blocker/Delivery PR fields, show empty columns, disable conflicting status automation, record verified field/option IDs and sanitized visual evidence in `factory/docs/evidence/project-setup.md`; use test resources first, then authorized production setup before T060 (depends on T047–T049).
- [ ] T051 [US4] Implement one-way Project reconciliation in `factory/policy/project.js` using [data-model.md — State Mapping](data-model.md#state-mapping) and the GitHub contract; restore drift with one attributable explanation, gate label edits, repair only missing effects, and stop on conflicting authoritative history or configuration mismatch (depends on T050).
- [ ] T052 [US4] Complete board scans, pending incidents, retry due-times, shared error routing, session accounting and mirror integration in `factory/workflows/issue-refinement.json`; include board-only drift even when Issue timestamps are unchanged, allow other eligible work while one retry waits, and fix recovery failures exposed by T048 in `factory/policy/operations.js` and `factory/policy/observability.js` without resetting budgets or adding another writer (depends on T051).
- [ ] T053 [US4] Implement backup-completeness and asset-comparison validation in `factory/policy/preservation.js` and manifest schema in `factory/schemas/preservation.schema.json`, applying the import fields cited in T040 and quickstart section 2; verify full inventory coverage, protected key reference, artifact sizes/checksums/archive integrity and consistent capture method while explicitly recording restoration as untested (depends on T052).
- [ ] T054 [US4] Document single-operator zero-active/resumable parent-and-child startup checks, waiting ownership, clean rotation, token renewal, crash reconciliation, exhaustion/human recovery epoch, outage reconstruction, and no failed-write-node replay in `factory/docs/operations.md`; document the operator-enforced singleton's limits and absence of an atomic lock or process-kill capability (depends on T053).
- [ ] T055 [US4] Document inventory, consistency-safe protected backup, completeness verification, inactive import with fresh IDs, new credential binding only, post-import comparison, activation stop and separately authorized recovery in `factory/docs/preservation-import.md`; never copy a live SQLite file unsafely, replace container/config/key, automatically restore a database, or claim proven restorability (depends on T054).
- [ ] T056 [US4] Run actual three-workflow failure/security/recovery and preservation suites to green in isolation, including prompt injection, copied markers, hostile evidence URLs, unauthorized mutations and secret canaries; test 20 active Issues with complete pagination and healthy-service reconciliation within five minutes, documenting elapsed times, all retry boundaries and remaining operational limits in `factory/docs/evidence/us4-isolated.md` (depends on T055).
- [ ] T057 [US4] HUMAN MANUAL / HUMAN APPROVAL — Personally submit the complete workflow/policy/docs change for review, verify current-head tests/security and AC evidence, record Product Owner QA and personal merge, and record the merged revision eligible for production import in `factory/docs/evidence/adoption-review.md`; unmerged candidates remain test-only (depends on T056).
- [ ] T058 [US4] HUMAN MANUAL — Immediately before adoption refresh the T002 inventory, make a consistency-safe protected backup using existing capabilities, verify every inventoried recovery asset and original encryption-key availability, record artifact checksums/protected references and completeness results in `factory/docs/evidence/backup-completeness.md`, and publish the summary in GitHub with `restore_trial: deferred` and `restorability_demonstrated: false`; stop if safe capture requires existing configuration changes (depends on T057).
- [ ] T059 [US4] HUMAN MANUAL — Import only T057's merged three workflow definitions inactive into the same existing n8n container with fresh noncolliding IDs, bind new authorized credential records, verify children caller restrictions and installed-node compatibility, then compare all existing assets against T058; record importer/time/source/IDs and preservation results in GitHub and `factory/docs/evidence/import.md`; discrepancies stop activation and record Stuck (depends on T058).
- [ ] T060 [US4] HUMAN MANUAL — After successful preservation, permissions and production Project checks, make only the new merged workflows available, verify no active/resumable parent or child, start one coordinator, demonstrate all nine columns and drift correction plus safe stop/recovery, and record AC-13–AC-17 results in `factory/docs/evidence/us4-production.md`; any correction to workflow source repeats human review/merge and import gates (depends on T059 and production portion of T050).

**Checkpoint**: Exactly three new workflows operate with preserved existing assets and recorded recovery boundaries. Phase acceptance is still outstanding.

## Phase 7: Polish & Cross-Cutting Acceptance

**Purpose**: Complete the integrated demonstration and verify every requirement before human phase acceptance. No optional future-phase work is included.

- [ ] T061 HUMAN MANUAL / HUMAN APPROVAL — In the adopted environment personally submit three representative stories, publish and approve exact snapshots, complete a separately approved small change through manual isolated Codex start, human push/PR, rejection/correction, current-head QA and personal merge; demonstrate clarification, stop/resume, all nine states, duplicate/interruption/exhaustion/recovery and closure without delivery without deliberately corrupting production assets; link isolated destructive-fault evidence where appropriate and record SC-001–SC-004, SC-006 and SC-008 in `factory/docs/evidence/end-to-end.md` (depends on all story checkpoints).
- [ ] T062 [P] HUMAN MANUAL — Time the Product Owner reconstructing scope, approval, current status, failures/interventions and verification for each demonstration story using GitHub links only; record each result against the five-minute SC-005 threshold and fix missing navigation/evidence in `factory/docs/evidence/reconstruction.md` (depends on T061).
- [ ] T063 [P] Reconcile every FR/AC/SC against the coverage tables below and quickstart, verify application baseline and all preservation evidence for SC-007, final required checks and current delivery heads, and index actual artifact links with no pending result reported passed in `factory/docs/evidence/acceptance-index.md`; run the six quickstart commands as applicable and record results, without inventing application tests (depends on T061).
- [ ] T064 Complete operator documentation review and validate the quickstart procedure against delivered commands, contracts and known limitations in `factory/docs/README.md`; submit any remaining changes through human review/merge, repeat import/preservation gates for changed workflow JSON, and ensure all required Basic A PRs are human-merged with no unresolved incident or import obligation (depends on T062–T063).
- [ ] T065 HUMAN APPROVAL — Present complete FR-001–FR-016, AC-01–AC-18 and SC-001–SC-008 evidence to the Product Owner, obtain explicit phase acceptance in GitHub, and record its immutable reference in `factory/docs/evidence/phase-acceptance.md`; do not treat passing tests, this checklist, or phase acceptance as authorization to implement Basic B or Advanced (depends on T064).

## Dependencies & execution order

```text
T001 approval → T002 baseline → T003 isolation → T004 harness
  → (T005 || T006)
  → (T007 || T008 || T009) → T010 … T017 foundation
  → (T018 || T019) → T020 … T026 US1 / MVP
  → (T027 || T028) → T029 … T035 US2
  → (T036 || T037) → T038 … T046 US3
  → (T047 || T048 || T049) → T050 … T056 US4 qualification
  → T057 human merge → T058 backup → T059 manual import → T060 operation
  → T061 demonstration → (T062 || T063) → T064 closure → T065 human acceptance
```

- Unless a task explicitly lists another dependency, sequential tasks within an implementation block depend on the preceding task. All tests in a story's test block must demonstrate intended failures before its implementation block starts. Integration tests may initially expose absent workflow wiring; refine them to behavioral assertions as wiring becomes available and retain the red/green evidence.
- Story completion order follows the actual shared coordinator dependencies: US1 → US2 → US3 → US4. US2/US3 independent tests use seeded approved records rather than rerunning every prior human demonstration. US4 tests use synthetic inventory and isolated failure resources before touching production.
- Foundational recovery/security requirements are implemented early even though US4 has P2 priority. P2 does not make preservation, security, recovery, or phase-exit evidence optional.
- Coordinator JSON edits T024, T034, T045 and T052 are strictly sequential. Do not parallelize writes to shared schemas/policies/package files or run multiple mutating coordinator sessions. Tests sharing a mutable environment run serially; independent fixture-only suites may run concurrently.
- T057–T060 and T065 are hard human gates. Evidence created after the workflow merge is linked from authoritative GitHub records; any repository copies still follow ordinary human PR/merge review. No agent commits directly to the protected base.

## Parallel opportunities by user story

| Story | Parallel work after prerequisites | Join point |
| --- | --- | --- |
| US1 | T018 eligibility/snapshot/approval unit tests and T019 model/workflow tests, in separate files after T017 | T020 |
| US2 | T027 handoff/run tests and T028 child-contract/workflow tests after T026 | T029 |
| US3 | T036 evidence/QA unit tests and T037 tracking/merge tests after T035 | T038 |
| US4 | T047 board tests, T048 isolated recovery tests, and T049 synthetic preservation tests after T046; keep mutating fixtures isolated | T050 |

Setup T005/T006, foundational T007/T008/T009, and final T062/T063 are additional independent groups. These are scheduling opportunities, not instructions to spawn agents or weaken runtime serialization.

## Requirement coverage

Each row identifies implementation and verification tasks. T063 audits actual links/results; task presence alone is not acceptance evidence.

| Requirement | Implementation / operational tasks | Verification / acceptance tasks |
| --- | --- | --- |
| FR-001 | T010, T012–T016, T024 | T008, T017, T048, T061–T063 |
| FR-002 | T013, T050–T052 | T047, T056, T060–T061 |
| FR-003 | T024, T033–T034, T044–T045, T052 | T019, T028, T037, T042, T046, T056, T059 |
| FR-004 | T020–T023 | T018–T019, T026, T061 |
| FR-005 | T021–T022, T025, T029–T030 | T018, T026–T028, T035, T061 |
| FR-006 | T029–T034, T041 | T027–T028, T035, T046, T061 |
| FR-007 | T012, T022, T030, T032 | T018, T027, T035, T061 |
| FR-008 | T006, T031, T038, T041–T043 | T027, T031, T036, T046, T061, T063 |
| FR-009 | T031, T038, T041–T045 | T036–T037, T046, T063 |
| FR-010 | T003, T011–T012, T022, T039, T043 | T018, T037, T046, T056–T057, T061 |
| FR-011 | T038–T040, T044–T045 | T036–T037, T046, T059–T061 |
| FR-012 | T006, T015–T016, T030, T054 | T009, T017, T048, T056, T062 |
| FR-013 | T014–T016, T052, T054 | T008, T017, T048, T056, T060–T061 |
| FR-014 | T002–T004, T032, T053, T055 | T035, T049, T058–T059, T063 |
| FR-015 | T002, T040, T053, T055, T057–T060 | T037, T049, T056, T058–T059, T063 |
| FR-016 | T003, T010–T011, T014, T016, T023, T032, T042–T043 | T009, T017–T019, T028, T037, T046, T056, T063 |

| Acceptance criterion | Implementing tasks | Tests and manual evidence |
| --- | --- | --- |
| AC-01 | T020–T024 | T018–T019, T026, T061 |
| AC-02 | T012, T023–T025 | T019, T026, T061 |
| AC-03 | T021–T022, T025 | T018, T026, T061 |
| AC-04 | T022, T029–T030, T034 | T018, T027–T028, T035, T061 |
| AC-05 | T029, T032–T034 | T027–T028, T035 |
| AC-06 | T030, T032–T034 | T027–T028, T035, T061 |
| AC-07 | T031, T038, T041–T043 | T031, T036, T046, T061, T063 |
| AC-08 | T012, T015–T016, T030, T032, T054 | T027, T035, T048, T056, T061 |
| AC-09 | T038, T041–T045 | T036–T037, T046, T061 |
| AC-10 | T038–T039, T044–T045 | T036–T037, T046, T061 |
| AC-11 | T011, T038–T040, T044–T045 | T037, T046, T057, T061 |
| AC-12 | T039, T044–T045 | T037, T046, T061 |
| AC-13 | T006, T015–T016, T030, T054 | T009, T017, T048, T056, T060, T062 |
| AC-14 | T014–T016, T024, T052, T054 | T008, T017, T048, T056, T060–T061 |
| AC-15 | T002, T040, T053, T055, T057–T060 | T037, T049, T056, T058–T059, T063 |
| AC-16 | T003, T011, T014, T016, T023, T032, T042–T043 | T009, T018–T019, T028, T037, T046, T056, T063 |
| AC-17 | T013, T050–T052 | T047, T056, T060–T061 |
| AC-18 | T020 | T018, T026, T061 |

| Success criterion | Required demonstration and evidence tasks |
| --- | --- |
| SC-001 | T026 and T061: three stories, all required specification fields, measurable unique ACs, one answered clarification |
| SC-002 | T018, T026–T028, T035 and T061: all starts/resumptions currently approved; invalid approval variants authorize zero starts; renamed account retains identity |
| SC-003 | T031, T036, T046, T061 and T063: every AC has current evidence, all functional ACs automated, no missing/skipped/failed required check accepted |
| SC-004 | T048, T056, T060 and T061: nine states, rejection/clarification/failures/duplicates/interruption/closure, attributable transitions, four-attempt ceiling and board consistency |
| SC-005 | T062: each story reconstructed from linked GitHub evidence within five minutes |
| SC-006 | T037, T046, T057 and T061: only Product Owner QA/merge, zero premature completion or agent approval/merge |
| SC-007 | T002, T049, T056, T058–T060 and T063: zero unintended existing-asset changes, three working responsibilities, 100% recovery inventory coverage, restoration explicitly deferred |
| SC-008 | T061 and T065: complete manual-start/manual-PR story through verified delivery and recorded human process/phase acceptance |

## Implementation strategy

1. Obtain revision-specific GitHub approval and complete setup/foundation. Do not use this backlog as approval.
2. Deliver US1 as the first independently tested MVP: refinement, clarification, immutable snapshot and verified approval in isolated resources. This is an increment, not Basic A completion or permission for production import.
3. Add US2's bounded manual development path, then US3's human PR/QA/merge path; preserve prior tests and retain all traceability.
4. Complete US4 board synchronization, recovery qualification and preservation validation. Human review/merge precedes protected backup and manual production import. Stop on any unsatisfied gate.
5. Execute the integrated demonstrations, audit all 42 FR/AC/SC entries and obtain explicit Product Owner Basic A acceptance. Later phases require their own approved work.

**Backlog totals**: 65 tasks: setup 6, foundational 11, US1 9, US2 9, US3 11, US4 14, final acceptance 5. Sixteen tasks carry `[P]`; their prerequisites and join points are explicit. Every story has automated tests, implementation, an independent validation checkpoint, and human evidence obligations.
