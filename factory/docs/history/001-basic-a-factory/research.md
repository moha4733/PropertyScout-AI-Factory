# Basic A Research and Decisions

Date: 2026-11-21. Authority: Constitution v2.0.0 and clarified spec. Research used repository inspection and official platform documentation; no runtime, credentials or external resources were changed. Deployment identifiers and installed versions must be recorded during bootstrap; no unresolved architecture choice requires a specification clarification.

## 1. Existing application boundary

**Decision:** Preserve `application/` and its package-lock. Factory tests and dependencies use a separate package. Repository inspection shows Expo ~58.0.25, React Native 0.88.1, React 19.3.0 and no application test script.

**Rationale:** Factory bootstrap is not authorization to alter the mobile app. Do not report `npm test` as an existing application capability.

**Alternatives considered:** Moving the app or converting the repository into a new monorepo build system adds unnecessary product risk.

The factory test harness targets Node.js 24 LTS, pinned independently of the existing n8n runtime. This introduces no runtime requirement inside the existing container. Source: [Node.js release status](https://nodejs.org/en/about/previous-releases).

## 2. Project synchronization

**Decision:** Use Projects v2, one single-select Status field and the nine exact specification names. Persist node/field/option IDs. Create the board manually; runtime adds Issues and updates derived fields through GraphQL. Treat item addition and field assignment as separate recoverable effects.

**Rationale:** Project fields and Issue labels are different resources and cannot form one transaction. A direct board edit is drift, not a command. Polling also covers user-owned Projects, whose item changes do not have the same organization webhook support.

**Alternatives considered:** Bidirectional synchronization contradicts the clarification. Webhook-only processing requires ingress and misses some ownership cases.

Sources: [Projects API](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects), [board layout](https://docs.github.com/en/issues/planning-and-tracking-with-projects/customizing-views-in-your-project/customizing-the-board-layout), [Project webhook events](https://docs.github.com/en/webhooks/webhook-events-and-payloads#projects_v2_item).

## 3. Least privilege and ownership

**Decision:** Repository GitHub App installation token: Metadata/Contents/Pull requests/Checks/Commit statuses read and Issues write. Organization Project: App organization Projects write. Personal Project: separate project-scoped PAT held only by the coordinator, with no repo scope; prefer a dedicated automation identity with access only to that Project where feasible. Validate actual access before rollout; stop rather than add broader repository rights.

**Rationale:** The merge endpoint requires Contents write. Keeping that permission out of n8n and all GitHub write credentials out of Codex removes an important bypass. A project-scoped PAT is not intrinsically scoped to a single Project; account membership and credential isolation reduce its reach.

**Alternatives considered:** A shared Product Owner PAT or Contents-write App would make runtime authority too broad. Organization migration is not required merely to obtain a preferred token type.

Sources: [Project authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions), [merge permissions](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request), [protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).

## 4. Eligibility and immutable approval

**Decision:** Verify original Issue author stable ID, account type and collaborator access at admission, plus personal-submission attestation. Human publishes canonical snapshot bytes in Git; snapshot identity is SHA-256, with a full-commit permanent file reference. Approval remains an Issue comment naming the digest, not approval of a specification PR.

**Rationale:** A User account does not prove a person typed the submission. Do not infer human provenance solely from account type. An editable comment plus hash does not preserve original bytes; Git snapshot retention provides a retrievable artifact. Before use, verify digest and current approval author, content and edit timestamp.

**Alternatives considered:** Mutable Issue-body specifications make exact approval ambiguous. Automated snapshot commits would require Contents write. PR review approval changes the chosen interaction.

Sources: [collaborator verification](https://docs.github.com/en/rest/collaborators/collaborators#check-if-a-user-is-a-repository-collaborator), [permanent Git links](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files).

## 5. One writer within three workflows

**Decision:** One manually started, bounded 100-cycle coordinator in Workflow 1; 90-second time-based Wait between cycles; sequential child calls with “Wait for Sub-Workflow Completion.” Children permit only Workflow 1 as caller and return read/compute intents. One designated operator checks that no new/running/waiting/resumable parent or child remains before startup. No Schedule Trigger or fourth error workflow.

**Rationale:** Independent polling workflows can race on comment creation and label updates. Waits shorter than 65 seconds do not use the same persisted waiting behavior. Manual/sub-workflow executions are outside production concurrency control; a static-data flag is not an atomic lock. Existing timeout and persistence compatibility must be tested, and failed runs restart through reconciliation rather than replaying a write node.

**Alternatives considered:** Three independent Schedule Triggers, a global concurrency setting, a database lock and a fourth coordinator either leave races, alter the existing instance or expand scope. The chosen singleton is operator-enforced, not an atomic distributed lock. Unauthorized concurrent startup is outside the operating contract and requires a stop; no exactly-once guarantee is claimed under concurrent operators.

Sources: [Wait](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.wait/), [sub-workflows](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executeworkflow/), [concurrency](https://docs.n8n.io/hosting/scaling/concurrency-control/), [execution retention](https://docs.n8n.io/hosting/scaling/execution-data/), [workflow settings](https://docs.n8n.io/workflows/settings/), [static data limitations](https://docs.n8n.io/code/cookbook/builtin/get-workflow-static-data/).

## 6. Recovery and API load

**Decision:** Issue-based intent/attempt ledger, fresh reads before effects, at most four total attempts per operation and explicit human recovery epoch after exhaustion. Temporary failures delay according to Retry-After/reset headers or 90/180/360 seconds. Permanent authorization/schema/approval failures do not retry. Paginate, use conditional REST requests and separate writes by at least one second.

**Rationale:** The polling pass is not a new attempt budget. A timeout does not prove a write failed. GitHub recommends webhooks but documents efficient conditional polling when webhooks cannot be used; local preservation justifies that tradeoff.

**Alternatives considered:** Blind HTTP-node retries hide ambiguous writes and multiply budgets; infinite retries prevent human intervention. n8n static data is unsuitable as the authoritative ledger.

Sources: [GitHub API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api), [HTTP Request node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/).

## 7. Draft refinement service

**Decision:** HTTP Request to OpenAI Responses API with a strict structured-output schema, no tools, bounded input/output and a required deployment model identifier supporting that schema. Pin and record model identifier and prompt revision after a three-story evaluation; credential is independent of GitHub. A refusal, truncation or semantic validation failure cannot reach approval readiness.

**Rationale:** Draft generation needs no shell, repository write or agent runner. Schema conformity supports parsing but does not establish correctness or measurable criteria; semantic validation and human review remain mandatory. No model API call is made during planning.

**Alternatives considered:** Automatically launching Codex or adding a Python service belongs to Basic B. A template-only draft cannot reliably refine varied natural-language stories.

Source: [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).

## 8. Preserve the existing n8n instance

**Decision:** Inventory existing container/storage, create a consistency-safe backup, verify manifest completeness and compare after manual imports. Include database, encryption key, binary data and external storage as applicable. Import new workflow IDs only from merged revisions; do not overwrite unrelated IDs. Restore trial is deferred.

**Rationale:** Workflow exports alone omit instance state. A live SQLite file copy may be inconsistent; use an available consistent snapshot mechanism or stop for a separate operational decision. Do not install tooling, recreate the container or replace its encryption key to satisfy this plan.

**Alternatives considered:** Container replacement, global reconfiguration and compulsory restoration testing conflict with the clarified scope.

Sources: [n8n backup guidance](https://docs.n8n.io/deploy/host-n8n/keep-n8n-running/backup-and-restore.md), [CLI import/export](https://docs.n8n.io/hosting/cli-commands/), [encryption key](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/).

## Deployment facts to collect, not unresolved design questions

Record repository IDs, Project owner/type and IDs, Product Owner numeric ID, installation ID, credential references, installed n8n/Docker/node versions, storage layout, available backup mechanism and provider/model access. None is inferred from a login or guessed in source files. Failure to satisfy the designed permission, backup or node-compatibility contract blocks activation and is raised separately. No constitutional amendment is proposed.
