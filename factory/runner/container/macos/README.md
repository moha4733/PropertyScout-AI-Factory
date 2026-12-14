# ADV-02 on macOS with Docker Desktop: install, smoke test, rollback

Tested on an Apple-silicon MacBook Air (8 GB) with Docker Desktop 29.7.2 (Linux VM, arm64). The scripts build and install exactly the
commit checked out in this repository (override with `ADV02_COMMIT`), never touch n8n, its volumes, other containers, workflows,
credentials, runner state or either home directory, and keep logs and the key in `~/factory-runtime` (outside the repository).

| Step | Command (run from any directory) | Privileges | API credit |
|---|---|---|---|
| 1 | `zsh 10-build.sh` | none (2 images; checks the Node base image ID) | no |
| 2 | `zsh 20-install.sh` | sudo; prints the plan, asks to confirm; runner must be stopped | no |
| 3 | `zsh 30-network-mock.sh` | none (2 networks, fake model endpoint) | no |
| 4 | `zsh 40-smoke.sh` | sudo (cached) | no (fake endpoint) |
| 5 | `zsh 50-real-proxy.sh` | hidden key prompt | no (one invalid request) |
| 6 | `zsh 60-real-call.sh` | sudo (cached); asks first | a few cents |
| rollback | `zsh 99-rollback.sh` | sudo; runner stopped | no |

Then start the runner in container mode with `~/factory-runtime/start-runner-container.sh` (created by step 2; no model key, the proxy
holds it).

## Design for this machine
- **Docker engine and socket.** Docker Desktop's daemon belongs to the operator; its socket is owner-only and `/Users/<operator>` is
  mode 700, so the runner cannot connect. Only the root-owned launcher (one sudoers entry, fixed argument grammar) talks to it.
  `/usr/local/bin/docker` is a dangling link on this machine, so a signed copy of the Docker CLI is installed root-owned at
  `/usr/local/libexec/factory/docker`; `launcher.py` points there.
- **Shared work root.** `/Users/Shared/factory-work`: owner = runner account, mode 700, exactly two inherited ACL entries (operator,
  runner). Docker Desktop's file sharing runs as the operator, so the ACL keeps agent-created files usable by the runner. The
  installer records both home-directory permissions beforehand and the smoke test proves they are unchanged.
- **Install and rollback only touch their own files.** The installer refuses to overwrite a file it did not install (root-owned
  manifest of SHA-256 hashes at `/usr/local/libexec/factory/adv02.manifest`); rollback removes only unmodified manifest files.
- **Fake endpoint first.** `mock_model.py` speaks Codex's Responses protocol (code-mode `exec` tool call, then a schema-valid
  result), so the whole path, including real Codex 0.172.0 in the container, is tested before any API credit is spent.
- **Key protection.** `keyinput.zsh` reads the key with a hidden prompt, strips terminal paste markers and whitespace, validates
  `^sk-[A-Za-z0-9_-]{17,}$` (covers `sk-`, `sk-proj-`, `sk-svcacct-`), stores it mode 600 in `~/factory-runtime/secrets/model-key`,
  and on rejection prints only length and character-class counts. The proxy container mounts the file read-only; the agent and the
  runner cannot read it.

## Known limits (see also `../../README.md`)
Mount-source race (narrowed, not eliminated), no `git` inside the container, VM memory of about 3.9 GiB shared with other services,
one shared Docker engine. If the proxy reports `EACCES` for `/run/model-key`, re-run step 5 with `PROXY_USER=$(id -u):$(id -g)`.
Sanitized results: `factory/docs/evidence/adv02-docker-isolation-2026-12-14.json`.
