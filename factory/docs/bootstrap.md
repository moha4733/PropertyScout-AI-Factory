# Basic A manual bootstrap procedure

This runbook records the human-operated bootstrap already used for Basic A. It is governance and documentation; it does not authorize implementation or change runtime configuration.

## Recorded bootstrap evidence

- Human-created bootstrap Issue: [Issue #3](https://github.com/moha4733/PropertyScout-AI-Factory/issues/3).
- Immutable Basic A specification snapshot: SHA-256 `00e6b13d8e0f454336e3b002b06d6736500e811f7577d9aff39f754e71fdf896`, archived at commit `859b743c34b846bdadb819d69ffc7552c12039da`; see [PR #4](https://github.com/moha4733/PropertyScout-AI-Factory/pull/4).
- Product Owner: `moha4733`, stable GitHub account ID `201289042`.
- Snapshot registration: [Issue #3 comment](https://github.com/moha4733/PropertyScout-AI-Factory/issues/3#issuecomment-7062691335).
- Revision-specific approval: [Issue #3 comment](https://github.com/moha4733/PropertyScout-AI-Factory/issues/3#issuecomment-7062692574).
- Approval evidence record: [bootstrap-approval.md](evidence/bootstrap-approval.md), added through [PR #5](https://github.com/moha4733/PropertyScout-AI-Factory/pull/5).
- Project setup evidence was documented through [PR #6](https://github.com/moha4733/PropertyScout-AI-Factory/pull/6) and [PR #7](https://github.com/moha4733/PropertyScout-AI-Factory/pull/7).

These are historical records, read from GitHub on 2026-11-21. PR merges and snapshot comments establish the referenced actions; they do not establish facts absent from those records.

## Procedure for a bootstrap Issue

1. A human collaborator personally creates the GitHub Issue with original intent, Basic A scope and exclusions, measurable acceptance criteria, design links and a personal-submission attestation. Record the author's stable account ID, collaborator eligibility evidence, designated Product Owner ID and the distinct operator identity. An agent may draft text but must not submit the Issue or attest for its author.
2. The human prepares a canonical UTF-8 JSON snapshot faithfully containing the approved specification and uniquely identified criteria. Resolve every open question first. Use trusted existing tooling for deterministic object-key ordering, preserved array order, no insignificant whitespace, and SHA-256. Independently reread and hash the archived bytes. Do not write a factory validator to approve itself.
3. Publish the exact snapshot bytes at `factory/specifications/issues/<issue>/snapshots/<sha256>.json` on a retained archive ref. Use a reviewed documentation-only branch and PR where repository protections require it. Record the full commit ID and permanent file link; verify archive force-push/deletion protections and retain source-document revisions. Snapshot publication is not approval.
4. Register the snapshot in the Issue using `factory snapshot sha256:<digest> <full-commit> <path>`. The Product Owner personally retrieves and reviews those bytes, then posts a fresh, unedited `factory approve sha256:<digest>` comment. A human verifies the comment author’s stable account ID, exact digest, creation/update times, unchanged body and archive bytes. A label or PR review is not a substitute.
5. If bytes change, approval is edited, deleted or withdrawn, the archive is unavailable, or the digest/identity does not match, stop. Create a new snapshot and obtain fresh Product Owner approval for changed content. Never infer approval from silence.
6. Maintain one validated lifecycle label and manually mirror the Project Status from Issue evidence until synchronization is implemented and qualified. Preserve unrelated labels. Record state transitions, actor, time, reason and source decision; conflicts or board drift require reconciliation from the Issue.
7. For each manual execution, recheck approval and record the Issue, run ID, handoff/scope, branch/base/head, start/end, elapsed time, tests, evidence, failures, retries and human interventions in GitHub. Questions or stop requests pause affected work. Resumption requires a recorded human decision and current approval; material scope changes require renewed approval.
8. Only the Product Owner accepts QA and merges. For n8n workflow changes, import only the merged revision manually and record importer, time, revision and preservation checks. Do not mark such work Done before required import evidence.

## Evidence gaps for Issue #3

The current Issue #3 text and its comments do not contain an explicit personal-submission attestation. This runbook does not assert one. The Product Owner/human author must personally confirm in Issue #3 whether they created and submitted it, and that it was not submitted by an agent. Until that confirmation is recorded by the human, the corresponding T001 acceptance criterion remains unverified and T001 must remain incomplete.

The archive protection/retention policy, original collaborator-membership preflight, separate operator identity, and a full task-to-Issue mapping for T001/T002 are also not established by the snapshot approval comments alone. Record only evidence actually verified; identify historic evidence as historic and current checks as current.
