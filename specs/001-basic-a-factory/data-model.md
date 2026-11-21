# Basic A Data Model

All records use `schema_version`, UTC ISO-8601 timestamps and repository/Issue identifiers. Numeric GitHub account IDs are serialized as decimal strings to avoid accidental precision loss. IDs, not display names, establish identity. GitHub Issue records remain authoritative; Project and local execution values are derived.

## Entities and Validation

| Entity | Required fields and relationships | Validation / persistence |
| --- | --- | --- |
| Deployment configuration | repository node ID and owner/name, Product Owner account ID, Project owner kind/ID, Project/field/option IDs, bot account ID, credential references, workflow IDs/versions, model ID | Human-reviewed nonsecret configuration; no tokens or keys. Known exact nine-state mapping; missing value fails closed. |
| Story | Issue node ID/number/URL, original author ID/type, original body reference/digest, collaborator check timestamp/result, personal attestation, phase | Repository Issue, never PR or Project draft item. Membership checked at admission using original author's current login resolved from ID. Unverifiable provenance pauses. |
| Specification snapshot | `snapshot_id=sha256:<64 hex>`, canonical bytes, schema version, Issue ID, original story, benefit, scope, exclusions, assumptions, dependencies, edge cases, criteria, unresolved questions, prompt/model revision | Every criterion has unique ID, observable expected result and method. No unresolved questions for Ready for approval. SHA over UTF-8 canonical JSON with deterministic key ordering, preserved array order and no insignificant whitespace; exact bytes archived by human in Git. |
| Snapshot registration | Issue ID, digest, full commit ID, repository-relative path, permanent URL, publisher ID/time | Coordinator fetches exact blob and verifies digest/schema/Issue association. Never accept a moving branch URL alone. Retain old snapshot references. |
| Approval | Issue ID, snapshot digest, comment ID/URL, author stable ID, creation/update times, exact body digest, observed_at, validity/revocation reason | Author equals designated Product Owner; explicit command; comment must be unedited (`updated_at=created_at`) at first acceptance and unchanged thereafter. Comment deletion, editing, withdrawal or any specification change invalidates authorization. |
| Lifecycle transition | transition key, Issue ID, previous/next state, command/evidence references, actor ID, reason, time, previous transition key | Gate-validated append-only record, then label mutation and Project mirror. Label-only edits never manufacture evidence. Preserve non-lifecycle labels. |
| Handoff | key derived from Issue ID + snapshot digest, approval reference, scope, criteria, verification obligations, dependency disposition, stop conditions, suggested branch, status | One current handoff comment per approved snapshot. Invalidate old handoff on changed snapshot; retain history. Human start must cite current key. |
| Run | run ID, Issue/snapshot/handoff IDs, operator, manual start/end, elapsed time, feature branch/base/head, status, tests/log links, intervention references | A new manual execution gets a new run ID. No pending result becomes success. No automation may launch Codex. |
| Operation / attempt | operation key, workflow/stage, Issue/revision IDs, semantic source identity, recovery epoch, attempt 1–4, intent/result, next_attempt_at, effect markers, timing/error class | Persist intent before external mutation, outcome after reconciliation. Unknown result is not failed. Replay retains attempt count. New recovery epoch requires an explicit human decision and links predecessor. |
| Verification result | AC ID, method kind, test identifier/command or manual steps, environment, expected/actual, pass/fail/pending, head SHA, validator, artifact URL, red/green refs | Functional criteria require automated evidence. Manual supplementary evidence includes person and steps. CI results match designated workflow identity and current head. |
| Delivery | Issue ID, required PR set, head SHAs, checks, AC coverage, QA comment/actor/head, merged_by ID/time, import obligations | Only current-head Product Owner QA acceptance qualifies. Every required PR is personally merged by Product Owner; no auto-merge. Changed head invalidates QA. |
| Import / preservation | source merge SHA, workflow IDs, importer/time, container identity, redacted inventory manifest, backup completeness/checksum report, post-import comparison, deferred restore flag | Import only merged source. Exactly three new workflows; no colliding unrelated IDs. Data changes limited to approved additions and normal history. |
| Outage record | correlation/operation key, known attempt, sanitized error/time, pending GitHub publication | Existing n8n persistence only; cannot authorize progression. Publish after access recovery, or human reconstructs incident if persistence is missing. |

## State Mapping

| Issue lifecycle label | Project Status |
| --- | --- |
| `factory:ideas` | Ideas |
| `factory:refining` | Refining |
| `factory:ready-for-approval` | Ready for approval |
| `factory:approved` | Approved |
| `factory:building` | Building |
| `factory:waiting-for-you` | Waiting for you |
| `factory:stuck` | Stuck |
| `factory:your-qa` | Your QA |
| `factory:done` | Done |

Exactly one label from this namespace is authoritative after reconciliation. Other repository labels are preserved. Board fields reflect the validated state, never override it.

## Transitions

- Ideas → Refining: eligible personal story plus refinement request.
- Refining → Ready for approval: complete validated snapshot registered in Git; zero unresolved questions.
- Ready for approval → Approved: current unedited Product Owner approval comment.
- Approved → Building: valid handoff plus recorded human manual-start decision; execution itself remains manual.
- Building → Your QA: non-draft required PRs, current-head verification/security results and complete AC coverage.
- Your QA → Building: human rejection within approved scope; restart manual. Changed scope → Refining.
- Your QA → Done: current QA acceptance, human merge of all required PRs and completed import obligations.
- Any nonterminal → Waiting for you: unresolved question, human stop, missing publication/decision or closed unmerged delivery PR; retain resume stage.
- Any nonterminal → Stuck: technical/permanent failure, exhausted temporary failures, inconsistent records or governance incident.
- Waiting for you/Stuck → prior valid stage: recorded authorized human response/recovery and rechecked gates. Scope edits, approval withdrawal/edit/deletion → Refining with handoff invalidated.
- Done is terminal; later regression is a new linked human Issue. Closing an Issue is not a lifecycle transition.

## Consistency Rules

The operation key hashes repository ID, Issue ID, stage, snapshot/head digest, source command ID/body fingerprint, effect kind and recovery epoch. A repeated poll uses the same key. Generated comments carry a machine-readable marker and are trusted only when authored by the configured automation account, never because a user copied a marker.

One coordinator writes. It reads current Issue records immediately before each mutation, records intent, applies the label set and mirrors Project fields, then records outcome. After partial success, replay only missing effects. Human concurrent edits are reread and validated; incompatible edits cause a stop. There is no atomic transaction across comments, labels and Project fields; consistency is eventual within the healthy-service target.

A content digest detects tampering but does not guarantee retention. Snapshot files must remain reachable through retained human-published Git history, without force-push/deletion of their archive reference. Unavailable or changed bytes block approval use. GitHub cannot prove personal submission from an account ID alone; the attestation and credential-separation rules remain part of the operating contract.
