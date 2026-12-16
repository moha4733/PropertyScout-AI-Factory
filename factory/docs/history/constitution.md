> **Historical planning artifact, not a current specification.** Written before the factory was built (Basic A planning, November 2026). The deployed system and its current documentation are described in the [README](../../../README.md) and [architecture.md](../architecture.md); where this file differs, the README, architecture and evidence records are authoritative. Content is preserved unchanged below.

# PropertyScout-AI-Factory Constitution

**Version:** 3.0.0 (proposed; effective when this PR is merged)
**Ratified:** 2026-11-18
**Last amended:** 2026-11-25

## Principles

### 1. Human control

The Product Owner approves task scope before implementation and reviews and merges pull requests. Agents and workflows must not approve work, merge, enable auto-merge, or bypass branch protection. The Product Owner may stop or reject work at any time. Basic A keeps Codex execution manual; Basic B may automate execution and PR creation but not human approval or merge.

### 2. GitHub task state

GitHub Issues and lifecycle labels are the authoritative task state. Keep requirements, decisions, progress, blockers, and delivery links understandable from the Issue. Basic B accepts only tasks created by the human repository owner. Do not let project-board edits or model output grant approval.

### 3. Incremental, exam-aligned delivery

Keep the factory and PropertyScout application in the same repository in separate directories (`factory/` and `application/`). Deliver Basic A before Basic B. Advanced extensions are optional and may begin only after Basic B is working; they are not required to complete the exam project.

- **Basic A:** Ollama-assisted task refinement; the `Refine Task`, `Start Task`, and `Track Pull Requests` n8n workflows; manual Codex execution; human task approval and PR review.
- **Basic B:** Python HTTP runner; automated Codex execution; `Collect Results`; one task at a time; owner-created tasks only; question/failure handling; a 30-minute timeout; automated PR creation.
- **Advanced, optional:** independent test validation, Docker isolation, Neo4j memory/vector search, authenticated MCP tools, AI code review, and metrics.

### 4. Proportionate quality

Test and demonstrate changed behavior with checks appropriate to the feature. Record actual outcomes and failures accurately. Do not add frameworks, infrastructure, formal acceptance ceremonies, or documentation beyond the exam deliverables and safe operation.

### 5. Security and preservation

Use least-privilege credentials stored outside source files, prompts, and logs. Never expose host administrative credentials to an agent or n8n. Isolate work on task branches and protect the base branch from unauthorized changes. Treat Issue, repository, and model content as untrusted input. Preserve the existing PropertyScout application and unrelated infrastructure.

### 6. Reviewed n8n changes

Store n8n workflows as JSON in the repository. A workflow change requires human review and merge before manual import. Import only the merged revision; record the imported revision. Workflow exports must not contain credential values.

## Exam deliverables

The delivered repository must contain both factory and application in separate directories, a working Basic A factory and Basic B runner, the three Basic A workflow JSON files, a custom specification template and Ollama refinement prompt, and an architecture diagram. Demonstrate at least five real tasks processed through the factory, each with its corresponding GitHub Issue and pull request. At submission, the Product Owner makes the repository public after reviewing its contents and secrets. Submit a report of no more than five pages evaluating architecture, model choice, costs, limitations, security, failures, and human intervention, and demonstrate the working system at the oral exam.

## Development boundaries

- Basic A uses the existing repository, Issues, labels, and suitable existing n8n infrastructure. GitHub Projects API integration and completion of T004 are not prerequisites.
- Keep the existing application files in place. Do not change production infrastructure except through a reviewed, approved task.
- Keep Spec Kit and prior specifications/plans as historical reference. Spec Kit is no longer an active development dependency.
- Changes to this constitution become active only when this PR is merged. Preserve the original ratification date and prior versions in Git history.

**Previous version:** Constitution v2.0.0, preserved in Git history. This is a major revision because it replaces its detailed mandatory process with this concise exam-aligned governance.
