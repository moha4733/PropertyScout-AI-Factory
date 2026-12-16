> **Historical planning artifact, not a current specification.** Written before the factory was built (Basic A planning, November 2026). The deployed system and its current documentation are described in the [README](../../../../README.md) and [architecture.md](../../architecture.md); where this file differs, the README, architecture and evidence records are authoritative. Content is preserved unchanged below.

# Implementation Plan: Phase Basic A — PropertyScout-AI-Factory

**Branch**: `001-basic-a-factory` | **Date**: 2026-11-21 | **Spec**: [spec.md](spec.md)

**Input**: Clarified `specs/001-basic-a-factory/spec.md` and Constitution v2.0.0. This document is a technical design, not evidence of implementation approval or operational readiness.

## Summary

Build exactly three n8n workflows around authoritative GitHub Issue records. A single manually started polling coordinator in Issue Refinement invokes Approved Task Preparation and Pull Request Tracking sequentially, then reconciles lifecycle labels into a nine-column GitHub Project. This avoids new inbound networking, concurrent state writers and an additional orchestration service. Codex execution, snapshot publication, branch pushes, pull request creation, approvals, merges and workflow imports remain human-operated in Basic A.

The implementation must preserve `application/` and the existing running n8n container. No Python runner, automated Codex launch, Neo4j, GraphRAG, embeddings or MCP is introduced. See [research.md](research.md) for choices, alternatives and official sources; [contracts/workflows.md](contracts/workflows.md) for node-level flow and recovery.

## Technical Context

**Language/Version**: n8n workflow JSON with small JavaScript normalization/validation Code nodes compatible with the installed n8n runtime. Node.js 24 LTS is the proposed external factory test runtime, pinned during implementation; no Node installation inside the existing container. No Python execution component in Basic A.

**Primary Dependencies**: Existing n8n and Docker; GitHub REST and Projects v2 GraphQL; OpenAI Responses API for constrained draft refinement only; manually operated Codex CLI. Use built-in nodes, no community-node installation. The exact installed n8n version, node typeVersions and model identifier are recorded deployment inputs, verified before import, not reasons to upgrade the container.

**Storage**: Issue comments/labels and linked Git records are authoritative. Preserve snapshot bytes in human-published Git commits; SHA-256 identifies content. Existing n8n database stores waiting execution context and redacted outage records only; it cannot confer approval. No new database or memory service.

**Testing**: Node built-in test runner for pure policies, schema validators and an HTTP fixture harness; JSON Schema validation for records. Automated executions of the three candidate workflows in an isolated test environment prove orchestration. The existing application's package.json has start/android/ios/web scripts and no test script; product testing must be added under an approved product task, not assumed present.

**Target Platform**: Existing local Docker-hosted n8n; operator workstation for manual Codex, Git and validation; GitHub for collaboration. Existing app declares Expo ~58.0.25, React Native 0.88.1 and React 19.3.0; preserve its lockfile and setup.

**Project Type**: Development orchestration and operator runbooks around an existing mobile application.

**Performance Goals**: Proposed design acceptance target: for a demonstration of 20 active Issues, healthy-service state changes and board drift reconcile within five minutes; poll after a 90-second persisted Wait, honor longer provider limits, paginate all collections. Outage time is excluded and reported. These targets supplement, not replace, SC-001–SC-008.

**Constraints**: Exactly three workflows; no Contents-write credential in n8n; no GitHub write credential in Codex; manual human-only merge; no existing container configuration changes; no restore trial in Basic A. No authoritative mutable cache or workflow static-data lock.

**Scale/Scope**: One repository, one designated Product Owner, one Project and one controlled operator session. All human repository collaborators may submit personal Issues. Polling sessions stop cleanly after 100 cycles or a recorded operator stop, and restart manually after all parent/child executions have terminated. A single orchestration writer is a safety mechanism, not Basic B's automated coding-task scheduler.

## Constitution Check

Pre-research review and post-design review both pass at design level. Operational checks below remain required before activation; they are not claimed to have run.

| Principle | Design compliance and activation evidence |
| --- | --- |
| I Human-in-the-loop | Stable account ID and snapshot-specific approval comment; QA names PR head; only human pushes/merges; verify n8n cannot merge and Codex lacks credentials. |
| II Specification-driven | Frozen snapshots, bounded handoff, stop on question/change, AC evidence matrix; verify stale approvals fail closed. |
| III AI-native, incremental | Automated draft refinement and orchestration; manual Basic A Codex/PR actions; explicit stage inputs, outputs and failures. |
| IV TDD | Red/green evidence, functional and regression tests, automated workflow success/failure tests, supplemental manual preservation checks. |
| V Security | Least privilege, credential separation, task isolation, redaction, untrusted content boundaries, security checks before readiness. |
| VI GitHub truth | Issue event/attempt ledger; labels validated against evidence; Project is a derived mirror; no local completion authority. |
| VII Modularity | Separate workflow, policy, prompt, documentation, test and application layers; explicit contracts, no memory layer needed. |
| VIII Phases | No Basic B runner or Advanced dependencies; Basic B waits for merged Basic A work and human phase acceptance. |
| IX Observability | Correlation IDs, timings, retries, tests and interventions, including manual bootstrap and imports; outage records reconciled later. |
| X Self-improvement | Candidate workflow tests occur in isolated test space; production imports only human-merged revisions, manually; no unmerged production activation. |

Approval of the Constitution does not approve this specification for implementation. Before coding, the Product Owner must record approval of the current specification snapshot in its GitHub Issue. Before activation, verify actual API permissions, human-only merge controls, serialized coordinator operation, installed-node compatibility and backup completeness. If any gate cannot be satisfied, stop the affected phase; do not silently widen permissions, alter the container or waive a constitutional rule.

## Project Structure

### Documentation (this feature)

```text
specs/001-basic-a-factory/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── github.md
│   └── workflows.md
└── checklists/requirements.md
```

`tasks.md` belongs to the subsequent `$speckit-tasks` step and is not created here.

### Source Code (repository root, proposed only)

```text
application/                         # existing mobile application, preserved
factory/
├── workflows/                       # exactly three reviewed n8n JSON exports
│   ├── issue-refinement.json
│   ├── approved-task-preparation.json
│   └── pull-request-tracking.json
├── policy/                          # pure JS gates/normalizers used by workflow nodes
├── schemas/                         # versioned record and model-output schemas
├── prompts/                         # refinement and bounded manual-Codex prompt templates
├── config/                          # nonsecret example configuration only
├── specifications/issues/           # immutable snapshots published manually by humans
├── docs/                            # bootstrap, permissions, operations, recovery, preservation
├── tests/{unit,contract,integration,fixtures}/
└── package.json                     # factory-only test/validation commands
.github/
├── ISSUE_TEMPLATE/                  # personal-submission attestation and original story
├── PULL_REQUEST_TEMPLATE.md          # approval, scope and AC evidence
└── workflows/factory-validation.yml # validation only, never launches Codex or merges
```

**Structure Decision**: Factory code and dependencies remain outside `application/`. Snapshot artifacts are content-addressed documentation, not executable modifications. Credentials, backups and raw production dumps are never committed. No proposed source directories are created by this planning turn.

## Architecture and Data Flow

```mermaid
flowchart TD
  H[Human collaborator] --> I[GitHub Issue: story, commands, approvals, evidence]
  PO[Product Owner] -->|snapshot approval / QA| I
  I -->|read and reconcile| W1[1. Issue Refinement and sole mutation coordinator]
  W1 -->|draft-only request| AI[Constrained model API]
  AI -->|schema-validated draft| W1
  W1 -->|sequential call| W2[2. Approved Task Preparation]
  W1 -->|sequential call| W3[3. Pull Request Tracking]
  W2 -->|handoff intent| W1
  W3 -->|review/status intent| W1
  W1 -->|validated comments and labels| I
  W1 -->|one-way status mirror| P[GitHub Projects: nine columns]
  P -->|read drift, never authorization| W1
  W1 --> WAIT[Persisted Wait then next poll]
  WAIT --> W1
  I --> OP[Human operator downloads handoff and publishes snapshots]
  OP -->|manual start in isolated checkout| C[Codex CLI]
  C --> APP[Approved change and automated tests]
  APP -->|human push and PR creation| PR[Pull Request and CI evidence]
  PR --> W3
  PO -->|human merge only| PR
```

1. A human collaborator personally creates an Issue. Record original author ID, collaborator evidence and personal-submission attestation; reject known bot/agent submission.
2. Coordinator observes the Issue or `refine` command, validates eligibility and drafts a structured specification. Missing decisions cause Waiting for you. No model can approve or invoke repository tools.
3. Human publishes exact snapshot bytes at a permanent Git reference and registers its digest in the Issue. Coordinator verifies bytes and schema, then enters Ready for approval.
4. Product Owner posts the approval command identifying that digest. Workflow 2 rechecks identity, snapshot and approval; coordinator records Approved and a unique handoff.
5. Human verifies gates, posts start evidence and starts Codex manually. Human supervision stops the local run on any revocation/question; polling is not a process-kill mechanism.
6. Human pushes a feature branch and opens a PR. Workflow 3 evaluates current-head evidence and returns review readiness. Product Owner reviews, accepts QA and merges personally.
7. Workflow changes additionally wait for manual import and preservation evidence. Only then can the coordinator record Done. Project drift is corrected from validated labels throughout.

## Implementation Phases

| Phase | Work to implement later | Exit evidence |
| --- | --- | --- |
| A0 Governance and bootstrap inventory | Approve snapshot, identify accounts/project ownership, record existing runtime, test minimum permissions, define configuration and immutable snapshot publication. | Approval, permission matrix and backup-completeness manifest; no container changes. |
| A1 Contracts and test-first policy | Schemas, command parser, snapshot hashing, actor validation, transitions, attempt ledger, AC mapping and security tests. | Intended red tests followed by green; rejection and recovery cases covered. |
| A2 GitHub collaboration setup | Human creates Project/fields/labels and repository protections; implement one-way reconciliation and idempotent Issue writer. | Nine-state board mapping and unauthorized transition tests. |
| A3 Three workflow definitions | Refinement/model boundary, coordinator loop, task preparation and PR tracking with explicit errors. | Candidate JSON contract tests and isolated automated workflow executions. |
| A4 Manual development path | Handoff/run/QA/import runbooks, feature branches, traceability and CI evidence templates. | One manually started approved change through reviewed PR, no agent write/merge credential. |
| A5 Production adoption and demonstration | Human merges definitions, inventories/backs up, imports merged revisions with new IDs, verifies preservation, starts one coordinator. | AC-01–AC-18 and SC-001–SC-008 evidence, human Basic A acceptance. |

No next-phase implementation is authorized by completion of these design artifacts.

## Validation Strategy

Every functional gate gets an automated test before its implementation. Unit tests cover policy logic; contract tests cover command/schema/API shapes; automated isolated n8n executions cover actual routing, sub-workflow calls, failed HTTP nodes, wait/resume and partial mutations. Mocking model output does not prove prompt quality: run the three representative story evaluation before acceptance, recording model and prompt versions.

GitHub test resources validate real identity/permission behavior, board mutations and denied merge attempts without touching production Issues. The operator performs a separate manual end-to-end demonstration using a harmless approved change. Manual visual/backup checks supplement functional automation. [quickstart.md](quickstart.md) maps every acceptance criterion to verification and defines commands to introduce during implementation.

## Risks and Operational Limits

| Risk | Mitigation / stop condition |
| --- | --- |
| Concurrent coordinator starts | Exactly one operator-controlled execution; children have only sub-workflow triggers. Confirm no running/waiting parent or child before restart. No automatic lease takeover. Stop on overlap; serialization validation is an activation gate. |
| Abrupt crash after remote write | Intent/attempt marker precedes effects; reconcile remote state before another mutation. Ambiguous results never cause blind comment creation or repeated attempts. |
| GitHub polling misses transient edit-and-revert | Retain observed approval fingerprints; require unchanged comment timestamps and current bytes; human-only credentials and no delegation. Polling is not a complete historical audit and cannot detect all transient events. |
| User account type does not prove human operation | Original author ID + collaborator check + personal attestation; deny known automation; suspicious provenance waits for human resolution. No false claim of cryptographic human detection. |
| GitHub subscription/ownership limits controls | Preflight Project write and protected-branch controls. Do not grant n8n Contents write or human credentials to work around limits. Stop rollout if human-only merge cannot be enforced. |
| Existing n8n cannot support required built-in nodes or persisted restart | Record exact version, test compatibility in isolation. Raise separate environment change; no replacement/upgrade under this plan. |
| Backup is complete but not proven restorable | Report restore testing deferred, as selected; validate manifest coverage and consistency without claiming tested recovery. |
| Persistent loop grows execution data | Bound per-pass data, record only redacted references, inspect size in validation; perform documented manual rotation after safe termination. Do not change instance retention settings. |
| Prompt injection or inaccurate criteria | No tools in model request; delimit untrusted story, schema/semantic validation, human snapshot approval. Never execute generated commands. |
| GitHub cannot record outages | Persist a redacted pending incident in existing execution storage; stop progress and publish after recovery. Uncertain attempt count requires human reconciliation. |

## Complexity Tracking

No constitutional exceptions requested. The extra coordination responsibility lives inside Issue Refinement to retain exactly three workflows. Manual snapshot publication and manual single-writer startup are deliberate Basic A operational constraints; they avoid granting merge-capable credentials or changing shared container settings.
