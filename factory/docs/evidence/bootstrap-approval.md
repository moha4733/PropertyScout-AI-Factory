# Basic A Bootstrap Approval Evidence

## Current bootstrap record — Issue #12

- Issue: https://github.com/moha4733/PropertyScout-AI-Factory/issues/12
- Submitter: `moha4733`, stable GitHub account ID `201289042`; Issue #12 contains the submitter's personal attestation that they created and submitted it, not an agent.
- Product Owner: `moha4733`, stable GitHub account ID `201289042`.
- Bootstrap operator: `moha4733`, stable GitHub account ID `201289042`, confirmed by the human operator in the project conversation. The operator coordinated and was accountable for the bootstrap process; this role is recorded separately even though the same person was also submitter and Product Owner.
- AI assistant: Codex, technical assistance only; no specification approval, Product Owner authority, or human GitHub identity.
- Phase/scope: Basic A; Basic B and Advanced explicitly excluded.
- T001 mapping: Issue #12.
- T002 mapping: GitHub Project #6 and setup evidence in PRs #6, #7 and #11; Issue #12 also records this mapping.
- Historical prerequisite/design evidence: Issue #3 and PRs #4–#5 below; Project setup PRs #6–#7; T001/T002 evidence updates in PR #11.

### Immutable snapshot and archive

- SHA-256: `bfd5bb52a83e8c44dc0df203a41d7312b18907fc4565e43e4178cffeb454bf6c`
- Archive branch: `archive/basic-a-issue-12`
- Full archive commit: `95025116e7404a45309adf09dc7dc6d1c0625531`
- Repository path: `factory/specifications/issues/12/snapshots/bfd5bb52a83e8c44dc0df203a41d7312b18907fc4565e43e4178cffeb454bf6c.json`
- Permanent file URL: https://github.com/moha4733/PropertyScout-AI-Factory/blob/95025116e7404a45309adf09dc7dc6d1c0625531/factory/specifications/issues/12/snapshots/bfd5bb52a83e8c44dc0df203a41d7312b18907fc4565e43e4178cffeb454bf6c.json
- Publication PR: https://github.com/moha4733/PropertyScout-AI-Factory/pull/13 (merged by the Product Owner).
- Read-only verification: bytes at the full archive commit hash to the SHA-256 above; archive branch observed at that commit.

### Issue registration and Product Owner approval

- Snapshot registration comment: https://github.com/moha4733/PropertyScout-AI-Factory/issues/12#issuecomment-7069597552
- Registration body: `factory snapshot sha256:bfd5bb52a83e8c44dc0df203a41d7312b18907fc4565e43e4178cffeb454bf6c 95025116e7404a45309adf09dc7dc6d1c0625531 factory/specifications/issues/12/snapshots/bfd5bb52a83e8c44dc0df203a41d7312b18907fc4565e43e4178cffeb454bf6c.json`
- Product Owner approval comment: https://github.com/moha4733/PropertyScout-AI-Factory/issues/12#issuecomment-7069616079
- Approval identifies the same digest and full archive commit, scopes approval to this Basic A revision, and requires fresh approval for specification changes.
- GitHub API verification: both comments authored by `moha4733`, stable numeric ID `201289042`; `updated_at` equaled `created_at` for both when checked. Approval created `2026-11-21T21:38:29Z`; registration created `2026-11-21T21:36:52Z` (UTC).
- Evidence was initially recorded directly in Issue #12 before this documentation update; this file now links that source record.

## Bootstrap action and actor record

This table distinguishes GitHub-verifiable actions from the operator's explicit account of the collaboration. The AI assistant is not attributed a human login or stable GitHub account ID.

| Action | Actor and responsibility | Evidence / timing |
| --- | --- | --- |
| Create Issue #12 and submit the personal attestation | Human submitter `moha4733` (ID `201289042`); also the designated Product Owner and confirmed bootstrap operator | GitHub Issue metadata: created `2026-11-21T21:16:35Z`; Issue body contains the personal attestation and T001/T002 mapping. |
| Configure snapshot archive ruleset #27811054 | Human Product Owner/operator `moha4733` (ID `201289042`) | Confirmed by the operator; GitHub API shows active ruleset created `2026-11-21T21:25:42+01:00`, matching archive branch pattern and deletion/non-fast-forward protections. |
| Prepare snapshot bytes, create archive/documentation branches and PR #13, and perform technical hash/rules checks | Codex AI assistant, under the human operator's direction and accountability | Technical actions are recorded in the project conversation and PR #13; Codex had no approval authority and did not merge. |
| Review snapshot bytes, merge PR #13, and post snapshot registration | Human Product Owner/operator `moha4733` (ID `201289042`) | PR #13 merged by `moha4733` at `2026-11-21T21:31:23Z`; registration comment #7069597552 at `2026-11-21T21:36:52Z`, authored by ID `201289042`, unedited when checked. |
| Approve the exact archived snapshot revision | Human Product Owner `moha4733` (ID `201289042`); operator role is recorded separately | Approval comment #7069616079 at `2026-11-21T21:38:29Z` identifies the digest and full archive commit; authored by ID `201289042`, unedited when checked. |
| Update and validate this evidence | Codex AI assistant on the human bootstrap operator's request | Current documentation change is proposed in PR #14; no merge performed by Codex. |

### Archive protection

- Ruleset: [#27811054 — Protect Basic A Snapshots](https://github.com/moha4733/PropertyScout-AI-Factory/settings/rules/27811054).
- Read-only API check reported active enforcement for `refs/heads/archive/basic-a-*`, no exclusions, no bypass actors, and `current_user_can_bypass: never`.
- Effective rules for `archive/basic-a-issue-12` included `deletion` and `non_fast_forward`, sourced from ruleset #27811054. GitHub also reported the branch as protected.
- This establishes deletion and force-push protection for the archive ref at verification time; it does not establish an independent backup of GitHub or protection of other refs.

## Historical evidence — Issue #3 and PRs #4–#5

Issue #3 was an earlier bootstrap attempt, but the Product Owner confirmed they did **not** personally create it. It is not the current personal bootstrap submission and must not be used to satisfy that criterion.

- Issue #3: https://github.com/moha4733/PropertyScout-AI-Factory/issues/3
- Archived earlier snapshot and publication PR #4: https://github.com/moha4733/PropertyScout-AI-Factory/pull/4
- Earlier approval documentation PR #5: https://github.com/moha4733/PropertyScout-AI-Factory/pull/5
- Earlier Issue #3 digest: `00e6b13d8e0f454336e3b002b06d6736500e811f7577d9aff39f754e71fdf896`.
- These records remain useful as provenance for the initial Basic A scope and prior process, but Issue #12 and its distinct digest/approval supersede them as the current personal bootstrap evidence.

## Operator identity and remaining T001 gate

The designated Product Owner, personal Issue submitter, and bootstrap operator are all identified as `moha4733`, stable GitHub account ID `201289042`, based on GitHub metadata plus the human operator's explicit confirmation. Codex is recorded only as an AI assistant performing technical work under that operator's direction, without approval authority. Human approval remained exclusively with the Product Owner.

T001's recorded identity requirement is now documented. Do not mark T001 complete until this evidence PR is reviewed and merged and the remaining checklist evidence is confirmed.
