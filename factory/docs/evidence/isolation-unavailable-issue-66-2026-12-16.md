# Evidence: isolation_unavailable for run issue-66-7765034468

Collected 2026-12-16 09:13 UTC, read-only before restore. No key, token or credential value read.

## State before restore
- container factory-model-proxy: status=exited, exit code 255, finished 2026-12-15T20:54:41.92077546Z, restart policy "no"
- network factory-agent-private: internal=true, attached containers=0, gateway_mode_ipv4=isolated, IPv6=false
- image factory-model-proxy:1 present
- image factory-agent:0.172.0 present
- worktree for the run was prepared at 10:10 local (/Users/Shared/factory-work/issue-66-7765034468); no agent container exists

## Cause

`isolation_unavailable` is raised when the launcher's preflight (`factory/runner/container/launcher.py`, `preflight`) fails. It requires the model proxy to be running and healthy, and to be the only container on the isolated network at `172.30.245.2`. After the Docker restart on 15 Dec (about 20:54 UTC) the proxy container stayed `exited (255)` because its restart policy is `no`, and the isolated network had no attached container. The network configuration, the agent image and the proxy image were all intact. The run therefore failed before any agent container started. Its worktree had already been prepared. The runner's own failure record is in its unreadable state directory, so the exact error text was not read; the cause above is derived from the launcher code and the live Docker state.

## Restore (documented step only)

`docker start factory-model-proxy` on the existing container, as in the runner README (step 4 of the container setup). No container was recreated, no key file was read or changed, no script that prompts for a key was run, and nothing in n8n or the runner was touched.

## Verification before retry (no model call)

- Proxy: running, health `healthy`, attached to `factory-agent-private` (172.30.245.2) and `factory-proxy-egress`, no published ports.
- Isolated network `factory-agent-private`: internal, gateway mode `isolated`, IPv6 off, proxy the only member (matches the launcher's preflight).
- Probe from the agent image on that network, restricted like an agent (non-root, no capabilities, read-only, limits): internet `http://1.1.1.1` refused; proxy `GET /v1/responses` answered 404 (only `POST /v1/responses` is forwarded); model key file absent. The probe contacted only the local proxy and made no OpenAI request.
- No agent container remains.
