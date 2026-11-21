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
- Issue: https://github.com/moha4733/PropertyScout-AI-Factory/issues/3
- Initial label: factory:ideas
- Bootstrap approval evidence: bootstrap-approval.md
