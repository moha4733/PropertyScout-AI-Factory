> **Historical planning artifact, not a current specification.** Written before the factory was built (Basic A planning, November 2026). The deployed system and its current documentation are described in the [README](../../../../README.md) and [architecture.md](../../architecture.md); where this file differs, the README, architecture and evidence records are authoritative. Content is preserved unchanged below.

# Exam-aligned delivery tasks

**Status:** Proposed active plan; work begins after the governance PR is merged. All tasks below remain incomplete.

**Supersession:** This replaces the former 65-task Spec Kit backlog. That backlog is **superseded, not completed**; its history remains in Git. Its historical T004 is stopped incomplete, and T005 was not started. No old task is reclassified as complete by this replacement.

**Working rules:** One repository contains `factory/` and the existing `application/` separately. GitHub Issues and lifecycle labels are authoritative. Reuse suitable existing infrastructure; T004 and GitHub Projects API access are not prerequisites. Keep host administration outside the agent runtime. Apply least privilege, task branches, protected base branches, focused tests and demonstrations from the start. Store the three Basic A workflows as JSON in `factory/workflows/`; human review and merge precede manual import.

## Basic A — manual factory

- [ ] **BA-01 Refine Task:** Implement and demonstrate `factory/workflows/refine-task.json`, including the custom specification template and Ollama refinement prompt. Keep model and GitHub credentials in the appropriate credential store; never include secrets in workflow JSON.
- [ ] **BA-02 Start Task:** Implement and demonstrate `factory/workflows/start-task.json`. Require human approval recorded on the Issue, create a bounded task handoff and feature branch, and leave Codex execution manual.
- [ ] **BA-03 Track Pull Requests:** Implement and demonstrate `factory/workflows/track-pull-requests.json` to link PRs to Issues and reflect review/delivery state. It must not approve or merge PRs.
- [ ] **BA-04 Integrate Basic A:** Run focused checks for the three workflows and demonstrate the complete path with a real human task Issue and PR. Human-review and merge workflow JSON before manually importing the merged files.
- [ ] **BA-05 Process five real tasks:** Process at least five real tasks through the factory. Each task must have its corresponding GitHub Issue and pull request. Do not count synthetic fixtures.

## Basic B — automated runner

- [ ] **BB-01 Python runner:** Build and demonstrate the Python HTTP runner and its connection to the factory.
- [ ] **BB-02 Automated execution:** Add automated Codex execution for only human repository owner-created Issues. Enforce one active task at a time.
- [ ] **BB-03 Collect Results and recovery:** Add the `Collect Results` workflow; handle questions and failures visibly, stop for human intervention when needed, and enforce the 30-minute execution timeout.
- [ ] **BB-04 Automated pull requests:** Add automated PR creation after results are collected. Preserve human PR review and merge; never enable auto-merge.
- [ ] **BB-05 Demonstrate Basic B:** Demonstrate the working factory and Python runner, including serial task handling, question/failure behavior, and timeout behavior.

## Exam submission deliverables

- [ ] **EX-01 Architecture diagram:** Add a clear architecture diagram to the repository README showing the application and factory as separate directories and the Basic A/Basic B components.
- [ ] **EX-02 Report:** Submit a report of at most five pages evaluating architecture, model choice, actual costs, limitations, security, failures, and human intervention.
- [ ] **EX-03 Public submission:** HUMAN ACTION — after review and a secret/content check, the Product Owner makes the repository public for submission. Keep it private until then.
- [ ] **EX-04 Oral demonstration:** Demonstrate the working system at the oral exam, including the required five real Issue/PR tasks.

## Advanced — optional, only after Basic B works

- [ ] **ADV-01 Independent validation and Docker isolation.**
- [ ] **ADV-02 Neo4j memory and vector search.**
- [ ] **ADV-03 Authenticated MCP tools.**
- [ ] **ADV-04 AI code review and metrics**, with human review and merge authority unchanged.

Advanced tasks are optional and are not prerequisites for Basic A, Basic B, or the required exam deliverables.
