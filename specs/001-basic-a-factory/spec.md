# Feature Specification: Phase Basic A — PropertyScout-AI-Factory

**Feature Branch**: No feature branch created; specification authored on existing `main` branch.

**Created**: 2026-11-21

**Status**: Draft — requires explicit Product Owner approval before implementation.

**Input**: Establish Basic A for developing the existing PropertyScout mobile application through human-created GitHub Issues, three n8n workflows and manually started Codex CLI, with human approval, acceptance evidence and human-only merging. Preserve `application/` and the existing local n8n Docker installation. Create the specification only.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Refine and approve a human story (Priority: P1)

As the Product Owner, I want my idea turned into a reviewable specification so I can approve precisely what will be built.

**Why this priority**: An explicit scope and approval gate prevent unauthorized implementation.

**Independent Test**: Submit a human-created Issue with a representative product story; verify the refinement and approval records without starting implementation.

**Acceptance Scenarios**:

1. **AC-01**: **Given** a human-created Issue in Ideas, **When** refinement is requested, **Then** the Issue enters Refining and receives a revision-identified specification containing the original story, user benefit, scope, exclusions, dependencies, assumptions, edge cases and uniquely identified measurable acceptance criteria, each with a proposed verification method.
2. **AC-02**: **Given** a missing decision that affects scope or expected behavior, **When** refinement cannot resolve it from supplied requirements, **Then** the Issue enters Waiting for you with a specific question; no invented answer or approval is recorded. A human answer is recorded before refinement resumes.
3. **AC-03**: **Given** a complete specification with zero unresolved questions, **When** refinement finishes, **Then** the Issue enters Ready for approval. Only an explicit Product Owner approval identifying that revision moves it to Approved; silence, labels alone, agent comments and approval by other identities do not authorize work.
4. **AC-04**: **Given** an approved revision, **When** scope or acceptance criteria change or approval is withdrawn, **Then** its preparation and implementation authority is invalidated, affected work stops and the Issue returns to Refining. Only renewed approval of the resulting revision permits resumption.

### User Story 2 - Manually implement the approved task (Priority: P1)

As the operator, I want a bounded implementation handoff so I can manually start Codex and demonstrate that the result satisfies the approved story.

**Why this priority**: Basic A must support useful development without requiring an automated runner.

**Independent Test**: Use an Issue with a recorded approved revision; inspect the generated handoff and execute one manually started, bounded change with linked verification evidence.

**Acceptance Scenarios**:

1. **AC-05**: **Given** a currently approved human-created Issue, **When** approved task preparation runs, **Then** one current handoff identifies the Issue, approved revision, scope, acceptance criteria, dependencies, verification obligations and stop conditions. The Issue remains Approved until a human records manual execution start. Preparation starts no Codex process and creates no implementation automatically.
2. **AC-06**: **Given** a handoff, **When** the operator starts Codex manually, **Then** current approval is checked, a correlated execution record is added to GitHub and the Issue enters Building. Missing, revoked or stale approval blocks the start. Implementation changes must be attributable to approved scope; proposed additions require renewed approval.
3. **AC-07**: **Given** new or changed functional behavior, **When** implementation is submitted for review, **Then** every acceptance criterion maps to named automated tests or applicable documented verification, with expected and actual outcomes and evidence for the submitted revision. Functional behavior has automated coverage and evidence of the intended failing test followed by passing tests; bug fixes include regression tests. Manual checks supplement functional tests and identify steps, environment, expected and actual results, and validator.
4. **AC-08**: **Given** an implementation question, Product Owner stop request or an exhausted failure recovery limit, **When** the condition occurs, **Then** affected execution stops, the Issue records the question or failure and enters Waiting for you or Stuck as appropriate. Resume requires a recorded human decision and current approval; material changes require reapproval.

### User Story 3 - Review delivery and retain human control (Priority: P1)

As the Product Owner, I want linked pull requests and verification evidence so I can perform QA and decide whether to merge.

**Why this priority**: A coding result is not delivered until its evidence is reviewed and a human merges it.

**Independent Test**: Link a manually created pull request to an approved Issue and exercise passing, failing, closed and merged outcomes.

**Acceptance Scenarios**:

1. **AC-09**: **Given** a manually created pull request, **When** it is associated with the Issue, **Then** tracking records its link, approved revision, implementation summary, execution evidence, criterion-to-verification mapping and check results. Only a non-draft review submission with complete passing required evidence and zero unmet criteria enters Your QA; missing or failed evidence records the blocker and prevents merge readiness.
2. **AC-10**: **Given** work in Your QA, **When** the Product Owner rejects it, **Then** the reasons are recorded and work returns to Building for corrections within approved scope, or Refining for changed scope. Execution still resumes manually. Any new implementation revision invalidates prior QA acceptance and requires current verification evidence and renewed QA.
3. **AC-11**: **Given** passing evidence and explicit Product Owner QA acceptance for the current revision, **When** the Product Owner merges the associated delivery pull request, **Then** tracking records the human merge and the Issue reaches Done only when all delivery obligations are met. Agents cannot approve specifications, merge, enable auto-merge or bypass these gates. A premature merge is recorded as a governance failure and is not treated as completion.
4. **AC-12**: **Given** a pull request closed without merge, an unrelated merge, or an Issue closed without delivery evidence, **When** tracking reconciles state, **Then** it does not mark the work Done; it records the discrepancy and required human action. A closed unmerged delivery pull request moves unfinished work to Waiting for you.

### User Story 4 - Operate and recover without losing existing assets (Priority: P2)

As the operator, I want reliable status and failure records while retaining the existing application and n8n environment.

**Why this priority**: The factory must be recoverable and must not destroy the product or existing orchestration.

**Independent Test**: Exercise a duplicate event, interruption, reporting outage and controlled workflow import against representative existing assets, verifying preservation and reconciliation.

**Acceptance Scenarios**:

1. **AC-13**: **Given** any stage or human intervention, **When** it completes or fails, **Then** GitHub contains the actor, timestamp, correlation identifier, Issue and available pull request links, stage start/end and elapsed time, outcome, status changes with reasons, retry count, test results and evidence links. Missing results are explicitly pending or unavailable, never represented as passing.
2. **AC-14**: **Given** duplicate, delayed or interrupted processing, **When** processing resumes, **Then** current GitHub approval, revision and state are reconciled first; the same event produces no duplicate handoff or transition and no stale event moves work backward or authorizes execution. Failed retries stop at the documented finite limit and request human intervention.
3. **AC-15**: **Given** existing `application/` content and the local n8n Docker container, **When** Basic A is introduced, **Then** the application remains in place without factory setup overwriting its contents, and the same container retains its configuration, existing workflows and data. The three Basic A workflows are added without replacing existing assets. Workflow changes are manually imported only from a Product Owner-merged revision, with importer, time, revision and outcome recorded in GitHub.
4. **AC-16**: **Given** a credential, sensitive value or untrusted instruction in source material, **When** a stage processes it, **Then** the content cannot grant approval, broaden permissions or override governance; published records redact sensitive values. Required secret detection and risk-appropriate security checks must pass before merge readiness.

### Edge Cases

- Empty or contradictory stories remain in Refining or Waiting for you; unresolved acceptance criteria cannot reach Ready for approval.
- An agent-created Issue is ineligible for this human-story flow; record the reason without preparing implementation.
- An edit concurrent with approval invalidates approval if the approved revision does not match. Editorial changes may retain approval only when the Product Owner records that they do not change scope or acceptance behavior.
- Conflicting or missing state markers cause processing to stop for reconciliation; no stage infers authorization from the most permissive marker.
- Replayed approval, task-preparation or pull request events do not duplicate work. Events for an older revision cannot overwrite the current revision's evidence.
- If GitHub is unavailable, affected stages stop advancing; retain a redacted pending record and reconcile/report after access returns. A reporting outage cannot establish approval or Done locally.
- If n8n is unavailable, Issues retain their last authoritative state. Recovery processes outstanding events against current GitHub records, without automatically launching Codex.
- A local crash or partial implementation does not imply completion. Record the interrupted run and disposition in GitHub before a manual restart with a new run identifier.
- A failed required check blocks Your QA readiness; a skipped or missing required check is not a pass. Evidence from an older implementation revision must be rerun or explicitly shown applicable to the current revision.
- Multiple pull requests may support one story; designate the required delivery set in the Issue. All must meet their gates and be human-merged before Done. Unlinked pull requests cannot complete an Issue.
- A merge preceding QA acceptance, or an unauthorized merge, moves the Issue to Stuck with a governance incident. The Product Owner must resolve and verify the incident before Done; the workflow never attempts an automatic corrective merge.
- A workflow import collision, failed import or preservation discrepancy stops activation and records Stuck with recovery instructions. Existing workflows, configuration and data must be retained or restored before retry.
- A regression discovered after Done is recorded by the Product Owner as a new linked Issue; existing completion history remains intact.

## Requirements *(mandatory)*

### Functional Requirements

Each requirement references the acceptance scenarios that verify it. Named products below are required operating constraints, not a prescribed implementation design.

- **FR-001**: GitHub MUST be the authoritative record for human-created stories, specification revisions, approvals, state, runs, failures, evidence and interventions. Local or n8n state MUST NOT independently authorize work. (AC-01, AC-03, AC-13, AC-14)
- **FR-002**: Each managed Issue MUST have exactly one of the nine lifecycle states defined below; transitions MUST satisfy their gates and be recorded with actor, time and reason. Invalid transitions MUST be rejected and explained. (AC-01–AC-06, AC-08–AC-14)
- **FR-003**: Basic A MUST provide exactly three factory n8n workflows: issue refinement, approved task preparation and pull request tracking, with responsibilities as defined below. Existing unrelated workflows MUST remain intact. (AC-01–AC-05, AC-09–AC-15)
- **FR-004**: Refinement MUST preserve the human's original intent and produce the structured, measurable specification described in AC-01; unresolved questions MUST block approval readiness. (AC-01, AC-02)
- **FR-005**: Only explicit Product Owner approval recorded against a specific specification revision MUST authorize implementation. Material edits and withdrawal MUST invalidate the affected handoff and pause work. (AC-03, AC-04, AC-06)
- **FR-006**: Approved task preparation MUST produce a reviewable bounded handoff without executing Codex. Codex startup and any restart MUST be manual; manual pull request creation MUST be supported. (AC-05, AC-06, AC-09, AC-14)
- **FR-007**: Every implementation MUST follow its approved story and criteria, stop for unresolved questions and avoid silent scope expansion. Human answers, stops and resumptions MUST be recorded. (AC-04, AC-06, AC-08, AC-10)
- **FR-008**: Every acceptance criterion MUST map to a test or documented verification with observable results; functional behavior MUST have automated test-first validation, regression coverage where applicable and passing required checks. Manual evidence MUST supplement rather than replace functional tests. (AC-07, AC-09)
- **FR-009**: Pull request review MUST expose the approved revision, criterion coverage, current test/security results and execution evidence. Missing evidence or unmet criteria MUST block readiness. (AC-07, AC-09, AC-10, AC-16)
- **FR-010**: Agents and workflows MUST lack specification-approval and merge authority and MUST NOT auto-merge, use delegated human authority or bypass protected review paths. Only the Product Owner may accept QA and merge. (AC-03, AC-11, AC-16)
- **FR-011**: Tracking MUST distinguish creation, review, rejection, closure without merge and human merge; Done MUST require verified delivery, not an agent completion claim or Issue closure alone. (AC-09–AC-12)
- **FR-012**: Every stage, including manual bootstrap and runs, MUST record the evidence in AC-13 in GitHub, directly or through linked artifacts. Logs MUST redact secrets; failures MUST retain actionable reasons and explicit recovery responsibility. (AC-08, AC-13, AC-16)
- **FR-013**: Each stage MUST declare a finite retry limit in its operating guidance before use, expose attempts and stop at exhaustion. Duplicate and delayed events MUST be safe to replay; restart MUST reconcile authoritative records before progress. (AC-08, AC-14)
- **FR-014**: Factory setup MUST preserve `application/` in place and keep factory infrastructure separate. Product changes within that directory MUST be limited to separately approved product scope and reviewed pull requests. (AC-06, AC-15)
- **FR-015**: Basic A MUST reuse the existing local n8n Docker container without replacing its configuration, workflows or data. Additions MUST preserve a pre-change inventory and recoverable backup; workflow imports MUST be manual, from merged revisions, auditable and recoverable. Agents MUST NOT activate unmerged self-modifications. (AC-13, AC-15)
- **FR-016**: Execution MUST use task-scoped permissions and isolation, keep secrets out of artifacts and treat external content as untrusted. Appropriate automated security checks MUST precede merge readiness. (AC-16)

### Lifecycle States and Transition Rules

| State | Meaning and allowed forward/resume transition |
| --- | --- |
| Ideas | Human-created story captured; a refinement request moves it to Refining. |
| Refining | Specification being developed; complete scope, measurable criteria and no unresolved questions permit Ready for approval. |
| Ready for approval | Awaiting Product Owner decision; revision-specific approval permits Approved, requested revision returns to Refining. |
| Approved | Current revision authorized; preparation alone keeps this state. Recorded manual execution start with valid approval permits Building. |
| Building | Implementation or corrections underway; a current reviewable pull request with complete passing evidence permits Your QA. |
| Waiting for you | Human answer, decision or action required; record the precise request and prior stage. A recorded response permits return to that stage only if its gates remain valid. |
| Stuck | Technical failure, exhausted retries, inconsistent state or governance violation prevents progress; record cause, attempts and recovery action. Human-authorized recovery returns to the prior valid stage after reconciliation. |
| Your QA | Product Owner evaluates current delivery evidence; rejection returns to Building or Refining; QA acceptance plus human merge and all completion obligations permit Done. |
| Done | Approved scope delivered, evidence complete and required delivery pull requests human-merged; workflow imports, when applicable, are verified and recorded. |

From any nonterminal state, a human-input dependency permits Waiting for you and an unrecoverable stage failure permits Stuck. Store the interrupted stage and reason. A human stop request pauses affected work in Waiting for you. A material specification change or withdrawn approval returns any affected nonterminal work to Refining. These exception transitions do not waive approval, manual startup, testing or merge gates. All transitions not described here are invalid. A manually edited state alone is not evidence that a gate passed.

### Three Workflow Responsibilities

| Workflow | Input and responsibility | Observable output and boundary |
| --- | --- | --- |
| Issue refinement | Eligible human story, refinement request and human clarification responses | Structured revision, questions and refinement status in GitHub; never approves a specification or starts implementation. |
| Approved task preparation | Explicit approval for the current revision, reconciled with current Issue state | One current implementation handoff and preparation outcome; invalidates obsolete handoffs, reports blockers and leaves execution startup to the human. |
| Pull request tracking | Linked pull request activity, review/check results and human decisions | Current review readiness, failures, QA/merge outcomes and Issue status; supports manually created pull requests and never performs a merge. |

Each workflow exposes its input references, stage outcome and failure information. These are the only three new orchestration workflows required for Basic A; manual operator actions supply execution and evidence where automation is not yet available.

### Scope and Exclusions

Basic A includes the story-to-delivery process, the three workflows, manual operator handoffs, governance gates, verification evidence, recovery and preservation obligations. Initial bootstrap may be manual but remains subject to the same approvals and review requirements.

Automated Codex execution, automated execution coordination, the Python runner and required automated pull request creation belong to Basic B and are excluded. Neo4j, GraphRAG, embeddings and MCP belong to Advanced and are excluded, including as prerequisites. This specification does not authorize product feature changes, workflow imports, container changes or implementation. Planning and implementation are separate subsequent activities.

### Key Entities *(include if feature involves data)*

- **Story / Issue**: Human author, business intent, phase, current state, history, dependencies and related delivery records.
- **Specification revision**: Stable revision identity, scope, criteria, assumptions, questions and relationship to the original story.
- **Acceptance criterion**: Unique identifier, measurable expected behavior and verification method; linked to test results or documented validation.
- **Approval / human decision**: Product Owner identity, time, decision, approved revision and any withdrawal, answer, QA acceptance or resumption.
- **Implementation handoff**: Issue, current approved revision, bounded scope, criteria, dependencies, verification obligations and stop conditions.
- **Execution / stage record**: Correlation identifier, stage, actor, timing, attempts, outcome, failure and intervention history, related Issue and pull requests.
- **Verification evidence**: Criterion references, test or manual method, environment, revision, expected and actual outcomes, validator and evidence location.
- **Delivery pull request**: Issue and specification links, change summary, current revision, evidence, QA disposition and human merge or closure record.
- **Workflow import record**: Merged source revision, importer, time, preservation inventory/backup reference, validation outcome and recovery disposition.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release demonstration, three representative human stories produce specifications with all required sections and measurable, uniquely identified criteria; one includes a clarification round trip with no unanswered questions at approval readiness.
- **SC-002**: Across all demonstrated implementation starts and resumptions, 100% reference a current explicit human approval. Attempts using absent, stale, revoked or agent-generated approval result in zero authorized starts.
- **SC-003**: For every demonstrated delivery, 100% of acceptance criteria link to current verification evidence, 100% of functional criteria have automated coverage and zero failing, missing or skipped required checks are accepted as passing.
- **SC-004**: Demonstration covers all nine states, normal delivery, rejection, human clarification, exhausted retries, duplicate events, interruption and closure without delivery. Every transition has an attributable reason; unauthorized transitions produce zero successful state advances.
- **SC-005**: A Product Owner can reconstruct the scope, approval, latest status, failure or intervention history and verification outcome of each demonstration story from its linked records within five minutes without consulting operator memory.
- **SC-006**: All demonstrated deliveries are accepted and merged by the Product Owner, with zero agent approvals or merges and zero premature completion records.
- **SC-007**: Before/after preservation review shows zero unintended changes to existing product content, configuration, workflows or stored data, and all three new orchestration responsibilities are demonstrated successfully.
- **SC-008**: The Product Owner completes one full story from idea through verified delivery using manual execution startup and manual review submission, without requiring deferred-phase capabilities, and records acceptance of the process.

### Definition of Done

A development Issue is Done only when its current approved scope is delivered, every criterion has passing applicable evidence, required functional and security checks pass, the Product Owner has accepted QA for the delivered revision and personally merged all required delivery pull requests, and GitHub contains the complete status, execution and intervention history. For workflow changes, Done additionally requires successful manual import of the merged revision and recorded preservation/verification results. Open questions, failed checks, missing evidence, unresolved incidents or outstanding import obligations prevent Done.

Phase Basic A is complete only when FR-001 through FR-016 and AC-01 through AC-16 have verified evidence, SC-001 through SC-008 are met, all required Basic A changes are human-merged, the three workflows operate in the preserved existing environment, and the Product Owner records phase acceptance in GitHub. Basic B work must wait for that phase acceptance. This draft's creation or checklist validation is not implementation approval or proof that Basic A has been delivered.

## Assumptions

- The human Product Owner is the specification approver, QA decision-maker and merger; the operator may be the same person. Their authorized identities will be established before operation.
- The repository, GitHub access and existing local n8n Docker container are available to the operator. Credentials and runtime details are dependencies for planning, not assumptions that they have been inspected or validated in this specification task.
- GitHub's exact representation of the nine states is a planning decision; the externally visible names and transition gates above are mandatory.
- Every material revision requires reapproval. An unchanged approved scope may resume after a recorded answer or recovery decision; no time-based or implicit approval exists.
- Manual start, manual pull request creation and human-maintained evidence are acceptable in Basic A. Automatic runner scheduling, Basic B concurrency enforcement and its execution time limit are not Basic A requirements.
- An operator can prepare a backup and inventory of existing n8n assets before later authorized additions. Reuse does not authorize container replacement, destructive imports or resetting existing data.
- Constitution version 2.0.0 applies. Documented verification covers suitable nonfunctional observations and supplements functional automation; it does not waive the constitution's test-first requirement.
- A cancelled or deferred story is recorded as a human disposition in Waiting for you, not successful delivery in Done. No tenth lifecycle state is introduced.
