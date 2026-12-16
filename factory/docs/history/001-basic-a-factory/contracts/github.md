# GitHub Collaboration Contract

This is a design contract, not executable configuration. Field schemas are in [data-model.md](../data-model.md).

## Project Setup and Mirror

The human operator creates one Project named `PropertyScout — Basic A`, selects a board view grouped by Status, and replaces default status options with the exact nine values in the data model. Do not alter unrelated Projects. Disable Project automation that would change lifecycle Status on PR merge/Issue closure; this mirror must have a single writer. Ensure all nine columns are visible, including empty columns. Link the repository and add eligible Issues, not draft Project items.

| Field | Type | Source / behavior |
| --- | --- | --- |
| Status | Single select | Nine exact names; validated Issue lifecycle label only. |
| Phase | Single select | `Basic A` for this workflow. |
| Specification | Text | Current immutable snapshot digest. |
| Approval record | Text | Current approval comment URL or empty when invalid. |
| Run ID | Text | Current manual execution correlation ID. |
| Blocker | Text | Short redacted reason; full details linked in Issue. |
| Delivery PR | Text | Primary PR URL; complete required PR set remains in Issue. |

Persist Project, field and option node IDs in reviewed nonsecret configuration. Verify type/name agreement at startup. Unknown or renamed options block mirror writes and raise a configuration incident rather than silently creating a tenth state. Runtime uses `addProjectV2ItemById` and `updateProjectV2ItemFieldValue` separately. Resolve existing item by Issue node ID before adding, paginate all items, and reconcile uncertain mutation responses. Do not remove/re-add items during ordinary status updates.

For direct board edits, restore the current validated label-derived status and post one drift explanation per observed change. Approval/dependency checks occur before accepting manual label edits. Missing/multiple lifecycle labels with a valid prior transition are repaired to that validated state; conflicting authoritative evidence stops for human reconciliation. A known partial write is repaired, not treated as a new human conflict.

## Authentication and Permissions

| Principal / credential | Permitted capability | Excluded capability |
| --- | --- | --- |
| Repository App installation | Selected repository only; Metadata read, Issues write, Contents read, Pull requests read, Checks read, Commit statuses read | Contents write, PR write, Actions write, Administration, merge/bypass, workflow editing |
| Organization Project App | Projects write for the chosen owner, tested against selected Project | Repository write scopes beyond repository App above |
| Personal Project credential | Separate PAT with `project` scope, no `repo` scope, held in n8n credential store; limit account Project access | Sharing Product Owner repository token or passing token to Codex |
| Model API credential | Dedicated project credential for draft generation with usage limits | GitHub or shell authority |
| Human operator | Personally publish snapshots, push branches, create PRs and import merged workflows | Delegating credentials to Codex |
| Product Owner | Personally approve snapshot/QA and merge | Agent impersonation |
| Codex | Local task checkout and tests only | GitHub tokens, SSH agent, operator home credentials, n8n credentials, Docker socket or approval/merge capability |

Store credentials in the existing n8n credential store with its existing encryption key; workflow exports reference credentials but contain no values. Installation tokens expire and must be renewed using the supported installed credential facility or an operator-provided renewal process; never hardcode a token. If automatic App signing is unavailable without installing modules/changing runtime, use operator-managed short-lived tokens for bounded sessions and pause at expiry. Rotation and revoked access are explicit recorded interventions.

HTTP Request nodes use credential references, allowlisted GitHub/API hosts and a pinned supported REST API version at implementation. Never follow an arbitrary Issue-provided URL with attached credentials. Fetch snapshot and evidence only from configured repository/artifact hosts, with bounded size and safe redirects. Model requests receive sanitized story text, no credential/context dump.

During bootstrap, verify repository App reads metadata, checks collaborator access, writes test Issue labels/comments, reads PR/check results, and is denied a test merge. If collaborator verification cannot work with the minimum installation permission, stop and resolve access explicitly; do not interpret 403 as “not a collaborator” or automatically grant Contents write.

## Human Command Grammar

Commands are standalone Issue comments with a fixed `factory` prefix. Parse exact commands, not prose, quotes or model output. Validate actor using GitHub response metadata. Unknown/malformed commands produce an explanation and no state advance. Approval commands must be new unedited comments; corrections require a new comment.

| Command shape | Authorized actor | Effect after validation |
| --- | --- | --- |
| `factory refine` | Human collaborator | Request eligible story refinement. |
| `factory answer <question-id> <answer>` | Product Owner for scope decisions | Record answer; resume refinement or unchanged approved work. |
| `factory snapshot sha256:<digest> <full-commit> <path>` | Human collaborator/operator | Register archived exact snapshot, verify Issue binding and bytes. |
| `factory approve sha256:<digest>` | Product Owner stable ID only | Approve current complete snapshot. |
| `factory withdraw sha256:<digest> <reason>` | Product Owner | Invalidate approval, pause affected run, return to Refining. |
| `factory start <handoff-id> <run-id> <branch>` | Human collaborator/operator | Record manual-start intent after current gate checks. Human launches Codex. |
| `factory stop <run-id> <reason>` | Product Owner/operator | Waiting for you and human-supervised local stop. |
| `factory resume <run-id> <decision-reference>` | Product Owner | Permit new manual run against unchanged valid approval. |
| `factory recover <operation-key> <reason>` | Product Owner/operator | New linked recovery epoch after stopped execution and reconciliation. |
| `factory delivery <pr-number,...>` | Human operator | Declare complete required PR set, verify each PR belongs to Issue/repository. |
| `factory qa-accept <pr-number> <full-head-sha>` | Product Owner | Accept specific PR head only, not a future revision. |
| `factory qa-reject <pr-number> <reason>` | Product Owner | Corrections in Building or Refining as scope dictates. |
| `factory import <merge-sha> <evidence-reference>` | Human importer | Register verified import and preservation evidence. |

Issue template includes an explicit “I personally reviewed and submitted this Issue; it was not submitted by an agent” attestation. Bot/App authors are rejected; User authors need collaborator verification and attestation. Suspicious/unknown provenance waits for a human decision, not automatic acceptance. Losing collaborator access after admission does not retroactively change historical authorship, but actor authority for each new command is checked again.

Refinement may draft in an Issue comment. To publish, the operator commits exact canonical snapshot bytes under `factory/specifications/issues/<issue>/snapshots/<digest>.json` and retains the commit through an archive reference protected from force-push/deletion. The approval command references the snapshot digest; the commit is its storage locator, not the approval mechanism. This manual publication is required before Ready for approval.

## Required GitHub Interfaces

| Interface | Read/write purpose |
| --- | --- |
| REST Issues and comments | Enumerate managed Issues, fetch original author, commands, labels and ledger; add/update automation-authored records. Filter out PRs returned by Issue listing. |
| REST collaborator check | Check original author's resolved login against repository access; distinguish membership failure from permission/network failure. |
| REST repository contents / Git blobs | Read snapshot at full commit, verify size and digest; never write repository content. |
| REST pull requests | Read state, draft flag, head, base, merged_by and links. No merge endpoint in workflow allowlist. |
| REST check runs / commit statuses | Read required check conclusions for exact head; accepted producer/workflow identity comes from reviewed configuration. |
| GraphQL Projects v2 | Resolve Project/field/options, paginate items, add Issue and update derived field values. Check GraphQL `errors` even on HTTP 200. |

Conditional reads are an optimization; security-gate decisions must be based on current validated records. Required-check names and trusted producer identities are explicit configuration, not inferred from any passing check. PR comments claiming “tests passed” do not replace CI or verifiable run evidence.

## PR and Merge Contract

Human creates `basic-a/issue-<number>-<slug>` from the current protected base, records the base commit and pushes after reviewing Codex output. Use a separate worktree and scoped execution environment. Human PR body links Issue, snapshot, approval, handoff/run, change summary, AC coverage table, red/green tests, regression tests, security checks, logs, manual supplements and rollback notes for factory changes.

Each AC coverage row contains AC ID, automated test ID or supplemental manual method, expected/actual result, head SHA and artifact URL. Functional criteria require automated tests. Current required checks must succeed; missing/skipped/neutral/cancelled results are not success. Operator-declared PR set must all pass and be accepted at their exact heads.

Disable auto-merge and restrict protected-base writes/merges to the Product Owner without bot bypass, using supported repository protections. Review requirements alone do not establish who merged. Tracking verifies `merged_by.id` and QA head binding. If hosting controls cannot enforce the human-only boundary, production activation is blocked. Workflow tracking detects violations but does not itself prevent a privileged administrator from acting.

Workflow imports may occur after merge; until import evidence is verified, an otherwise merged workflow Issue stays Your QA with an explicit import-pending obligation. Closed PR without merge produces Waiting for you, not Done. Never use automatic Issue closure as delivery proof.
