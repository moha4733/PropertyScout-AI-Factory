# PropertyScout Basic A — GitHub Project Setup

## Project
- Name: PropertyScout — AI Factory (renamed; it was "PropertyScout — Basic A" when this setup was recorded. The title was confirmed live on 15 Dec 2026.)
- Owner: moha4733
- Project number: 6
- Project node ID: PVT_kwHOC_9tUs4BsnGa
- URL: https://github.com/users/moha4733/projects/6
- Repository: moha4733/PropertyScout-AI-Factory
- Project type: GitHub Projects v2
- Initial maintenance: Manual until US4

## Lifecycle
Exactly nine Status values:

1. Ideas
2. Refining
3. Ready for approval
4. Approved
5. Building
6. Waiting for you
7. Stuck
8. Your QA
9. Done

The matching repository lifecycle labels use the `factory:` prefix.
Exactly one lifecycle label is authoritative for a managed Issue.

## Custom Fields
- Phase: Single select, option Basic A
- Specification: Text
- Approval record: Text
- Run ID: Text
- Blocker: Text
- Delivery PR: Text

## Configuration Evidence
See `project-fields.json` for actual GitHub field and option IDs.

## Operational Rules
- GitHub Issue labels are authoritative.
- Project Status mirrors the validated lifecycle label.
- Automatic status changes from GitHub workflows are disabled.
- The board is maintained manually until US4 implements reconciliation.
- Existing repository and n8n resources must be preserved.

## Bootstrap
- Current T001 bootstrap Issue: https://github.com/moha4733/PropertyScout-AI-Factory/issues/12
- Historical bootstrap Issue: https://github.com/moha4733/PropertyScout-AI-Factory/issues/3 (not the current personal submission)
- T001 approval evidence: bootstrap-approval.md
- T002 Project setup PRs: [#6](https://github.com/moha4733/PropertyScout-AI-Factory/pull/6), [#7](https://github.com/moha4733/PropertyScout-AI-Factory/pull/7), and [#11](https://github.com/moha4733/PropertyScout-AI-Factory/pull/11)

## Permission preflight (current verification)

**Observed:** 2026-11-21 via authenticated, read-only GitHub CLI/API calls. The active viewer was `moha4733`, stable account ID `201289042`. `gh auth status --hostname github.com` reported token scopes `delete_repo`, `gist`, `project`, `read:org`, `repo`, and `workflow`; the token itself was not recorded. The repository API reported `admin: true` (also `maintain`, `push`, `triage`, and `pull`) for `moha4733`. Project #6 is owned by `moha4733`; Projects v2 GraphQL returned `viewerCanUpdate: true`. This establishes current update access for the viewer. It does not establish least privilege because the active CLI token has broad scopes, and it is not a historical preflight from initial Project creation.

## Current read-only Project verification

Verified 2026-11-21 against Project #6 (`PVT_kwHOC_9tUs4BsnGa`) through authenticated Projects v2 GraphQL and the repository labels API:

- **Status options:** Ideas, Refining, Ready for approval, Approved, Building, Waiting for you, Stuck, Your QA, Done (all nine; IDs are in `project-fields.json`).
- **Lifecycle labels:** `factory:ideas`, `factory:refining`, `factory:ready-for-approval`, `factory:approved`, `factory:building`, `factory:waiting-for-you`, `factory:stuck`, `factory:your-qa`, `factory:done` (all nine returned by the repository labels API).
- **Custom fields:** Phase (single select, Basic A), Specification (text), Approval record (text), Run ID (text), Blocker (text), Delivery PR (text); all six were present. Field IDs are in `project-fields.json`.
- **Issue #12:** present on Project #6 as item `PVTI_lAHOC_9tUs4BsnGazhKyA6Y`, current Status Ideas. This read does not establish the label transition history.
- **Access:** viewer `moha4733` / ID `201289042`; Project owner `moha4733`; API reported `viewerCanUpdate: true`; repository API reported admin permission.
- **Automation conflicts:** verified manually by the Product Owner on 2026-11-21 in Project → Workflows; all listed workflows were Off. This is a human UI attestation, not an API result.

**Limits:** This is current access evidence, not a contemporaneous preflight before Project creation. Repository permissions and token scopes do not independently identify the Project-specific permission grant or prove least privilege. No permission/configuration was changed. The original permission-preflight result, source of Project write access at creation, and evidence that write rights were tested remain unverified. A future preflight record should identify the operator, stable account ID, Project/repository, exact action tested, result, UTC time and method without retaining a token.

## Manual UI verification (Product Owner attestation)

On **2026-11-21**, the Product Owner personally inspected GitHub Project #6 and attested that:

- The board displays all nine Status columns, including empty columns.
- All six required custom fields are present.
- Issue #12 is in Ideas.
- Every workflow shown under **Project → Workflows** is Off.

This is a personal UI attestation recorded from the Product Owner's statement. Screenshots were not supplied or archived; no screenshot evidence is claimed. The API verification above independently confirms the configured Status options, fields, Issue #12 membership/Status and current viewer update access. Visual rendering and the Off state are established by the Product Owner's manual inspection.

## T002 acceptance evidence review

- **Verified by current API and existing setup record:** Project #6 identity, all nine Status values, nine lifecycle labels, six named custom fields, Issue #12 on the board at Ideas, Issue #8 at Done, and current viewer update/repository admin access.
- **Verified by Product Owner UI attestation dated 2026-11-21:** all nine columns render, including empty columns; all six fields are visible; Issue #12 is in Ideas; all Project → Workflows entries are Off. Screenshots were not archived.
- **Existing documented policy:** Issue lifecycle labels are authoritative; Status mirrors validated labels manually until automation is qualified; conflicting GitHub Status automation is intended to be disabled.
- **Permission limits:** current repository admin and Project `viewerCanUpdate` are verified; no separate historical preflight from Project creation is available. The active CLI token had broad scopes, so this does not demonstrate least-privilege credentials for future automation.
- **Visual evidence limit:** the 2026-11-21 UI checks are personally attested by the Product Owner; no screenshots were archived for them. Current captures of the Project #6 board (2026-12-16) are in [visual-documentation.md](../visual-documentation.md#4-github-project-6-board); they do not replace the 2026-11-21 attestation.
- T002 evidence covers the documented acceptance criteria through API verification and the Product Owner's UI attestation. This does not claim automatic label-to-Status synchronization; that remains planned for a later workflow.
