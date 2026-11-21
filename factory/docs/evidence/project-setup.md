# PropertyScout Basic A — GitHub Project Setup

## Project
- Name: PropertyScout — Basic A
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
- **Automation conflicts:** not verified through the API. The documented intention that automatic Status changes be disabled is not evidence of the current GitHub Project workflow settings.

**Limits:** This is current access evidence, not a contemporaneous preflight before Project creation. Repository permissions and token scopes do not independently identify the Project-specific permission grant or prove least privilege. No permission/configuration was changed. The original permission-preflight result, source of Project write access at creation, and evidence that write rights were tested remain unverified. A future preflight record should identify the operator, stable account ID, Project/repository, exact action tested, result, UTC time and method without retaining a token.

## Visual evidence (awaiting human capture)

No screenshot or other visual capture is included. The connected browser surface was unavailable during the evidence collection, and API/CLI output cannot prove that the board renders all nine columns, displays empty columns, or has conflicting Status automations disabled. These remain unverified T002 acceptance items. The Product Owner must capture dated, redacted Project screenshots through the authenticated GitHub UI showing (1) the entire board with all nine columns, including empty columns, and Issue #12; (2) the Project fields list showing the six required custom fields; and (3) Project settings/workflows showing whether any workflow automatically changes Status. If the UI requires more than one image to show all columns, provide overlapping screenshots that make the Project identity clear. Do not alter Project configuration to manufacture evidence; record discrepancies for review.

## T002 acceptance evidence review

- **Verified by current API and existing setup record:** Project #6 identity, all nine Status values, nine lifecycle labels, six named custom fields, Issue #12 on the board at Ideas, Issue #8 at Done, and current viewer update/repository admin access.
- **Existing documented policy:** Issue lifecycle labels are authoritative; Status mirrors validated labels manually until automation is qualified; conflicting GitHub Status automation is intended to be disabled.
- **Not verified:** initial/historical permission preflight, least-privilege access, visual display of all columns and fields, and current setting that disables conflicting Status automation.
- T002 remains incomplete until the visual evidence is added, the automation setting is visually checked and documented, and all original acceptance evidence is reviewed.
