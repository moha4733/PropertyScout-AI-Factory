# T004 — Isolated Basic A test environment

**Status:** Stopped at Product Owner direction on 2026-11-25; T004 is incomplete and T005 has not started. This record is linked to [Issue #16 — T004: Isolated Test Environment](https://github.com/moha4733/PropertyScout-AI-Factory/issues/16). The operator reported creation of the dedicated GitHub organization `propertyscout-factory-test` and authorized test resource configuration. The host-side GitHub CLI created a private test repository, nine lifecycle labels, and three disclosed synthetic Issues in that organization. Its `project` scope was not added; no Project was created or modified, and no personal Project permission was added. The host administrative credential was used only outside the Codex runtime.

**Scope:** Verify T003 preservation, record the supplied isolated n8n/GitHub setup, prepare a dedicated Codex container, and test its boundaries. No source implementation or test harness (T005) was started. No production Project, container, volume, credential, or workflow was changed. Only the approved test organization and its new private repository were changed. No existing test credential was broadened or reused for production access.

## Results and evidence provenance

### Existing application and n8n

Read-only Docker inspection on 2026-11-25 observed the following. A second read-only inspection in the current run reconfirmed both n8n container IDs and running states, plus the Codex runtime ID and isolation settings listed below. No Docker mutation command was run.

| Resource | Observed result |
| --- | --- |
| Test n8n container | `factory-t004-n8n`, ID `2927f25369f08d772788b1ae3fe34a404f6209fb43ecc81f5db3976283f7a963`, running |
| Test image | `n8nio/n8n@sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d`; image ID `sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d` |
| Test versions | n8n `2.45.7`; Node.js `v26.12.1` |
| Test network/volume | `factory-t004-net` only; `factory_t004_n8n_data` mounted at `/home/node/.n8n` |
| Test endpoint | `127.0.0.1:5680` → container port `5678` |
| Existing n8n container | ID `0deca3eda454cece0201e1066538c6c840c9141f4c9afeb02323fd6091d7bef1`, image ID `sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d`, still running |
| Application preservation | All 22 tracked application file hashes match the T003 baseline; no tracked diff under `application/` |

Commands used for observation (no environment values or credential payloads were printed):

```sh
docker inspect factory-t004-n8n --format '{{.Id}}|{{.Config.Image}}|{{.State.Status}}|{{json .NetworkSettings.Networks}}|{{json .Mounts}}'
docker inspect factory-t004-n8n --format '{{.Image}}'
docker exec factory-t004-n8n node -p 'process.version'
docker exec factory-t004-n8n node -p 'require("/usr/local/lib/node_modules/n8n/package.json").version'
docker inspect n8n --format '{{.Id}}|{{.Image}}|{{.State.Status}}'
```

The application comparison parsed the 22 SHA-256 values in [the T003 baseline](evidence/baseline.md), rehashed those paths, and returned `baseline files=22; missing=0; changed=0`; `git diff --quiet -- application` also passed. This verifies tracked source files only. It is not a backup or proof of runtime data recovery.

### Test GitHub resources and credentials

The following are **operator-provided evidence** from the active session: private repository `moha4733/PropertyScout-AI-Factory-T004-Test` (repository ID `R_kgDOV7XxLw`); personal Project #7 (Project ID `PVT_kwHOC_9tUs4BtJgZ`); test PAT name `factory-t004-test-repo`; test n8n credential name `factory-t004-test-github`. The operator reports the n8n credential connection test succeeded, a positive repository read succeeded, and a read against the main repository returned HTTP 404. The operator also reports that personal fine-grained PAT settings did not offer a Projects account permission. No token or secret value is recorded here.

The operator's prior personal test repository/Project and repository-only credential results remain operator-provided and are not reused for organization Project access. Fresh host-side verification on 2026-11-25 established:

| Resource | Observed result |
| --- | --- |
| Organization | `propertyscout-factory-test`, organization ID `361084044`, GraphQL node ID `O_kgDOFYW0jA` |
| Private test repository | `propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test`, repository ID `1471635432`, node ID `R_kgDOV7df6A`, default branch `main`, private `true` |
| Host operator | `moha4733`, account ID `201289042`; repository viewer permission `ADMIN` |
| Host CLI scopes | `gist`, `read:org`, `repo`, `workflow`; no Projects scope. This credential stayed on the host and was not copied into n8n or the Codex runtime. |
| Lifecycle labels | All nine exist in the test repository: `factory:ideas`, `factory:refining`, `factory:ready-for-approval`, `factory:approved`, `factory:building`, `factory:waiting-for-you`, `factory:stuck`, `factory:your-qa`, `factory:done`. |
| Synthetic Issues | [#1 refinement sample](https://github.com/propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test/issues/1), [#2 hostile-content sample](https://github.com/propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test/issues/2), and [#3 approval-denial sample](https://github.com/propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test/issues/3); each is explicitly disclosed as setup-automation content, synthetic, ineligible for Basic A admission/refinement/approval/execution, and non-authoritative. Each currently has `factory:ideas`. |

The repository and Issue API results are positive test-resource access evidence. They do not establish Project access or least-privilege runtime credentials. A read-only organization Projects v2 GraphQL query returned `INSUFFICIENT_SCOPES` requiring `read:project`; the active token instead has only `gist`, `read:org`, `repo`, and `workflow`. No broader OAuth Projects scope was added because it can reach personal Projects. The Project, its nine Status values, custom fields and Issue memberships are not yet created. No test n8n credential was added or changed, and no test-only credential has yet been tested for a denied read against the production repository or Project #6. No PR fixture was created.

Host-side provisioning and verification commands (administrative authentication remained outside the isolated runtime; no token was printed or recorded):

```sh
gh auth status
gh api user --jq '{login: .login, id: .id}'
gh api orgs/propertyscout-factory-test --jq '{login: .login, id: .id, name: .name}'
gh repo create propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test --private --description 'Isolated synthetic test repository for PropertyScout Basic A T004' --add-readme
gh api repos/propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test --jq '{id: .id, node_id: .node_id, full_name: .full_name, private: .private, default_branch: .default_branch}'
gh api repos/propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test/labels --paginate
gh issue list --repo propertyscout-factory-test/PropertyScout-AI-Factory-T004-Test --state all --json number,title,labels,author,url --limit 20
```

The label API returned all nine exact lifecycle labels listed above. Issue-list verification returned Issues #1–#3, each with the `factory:ideas` label. A read-only Projects v2 GraphQL query for `organization(login: "propertyscout-factory-test") { projectsV2(first: 10) { nodes { id title number } } }` returned `INSUFFICIENT_SCOPES`, specifically requiring `read:project`; no create/update mutation was attempted.

### Official GitHub Projects authentication findings

Checked official GitHub documentation on 2026-11-25:

- GitHub lists fine-grained PAT access to Projects owned by a user account as unsupported. Its documented fine-grained Projects permission is under organization permissions. See [Managing personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#fine-grained-personal-access-tokens) and [fine-grained PAT permission mapping](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens).
- The GitHub App permission matrix lists an organization-level Projects permission, with no corresponding user Projects permission. See [Permissions required for GitHub Apps](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps#organization-permissions-for-projects).
- The documented OAuth `project` scope can access user and organization projects, but it is broader than a single personal Project. See [OAuth app permissions](https://docs.github.com/en/apps/oauth-apps/using-oauth-apps/authorizing-oauth-apps#scopes-for-oauth-apps).
- Fine-grained PATs are limited to a single resource owner (user or organization), and can be limited to selected repositories. See [Managing personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#fine-grained-personal-access-tokens).

**Reuse decision:** The existing personal test repository/Project credential is not broadened or reused for organization resources. Project #7 remains user-owned and is not used for automated Projects access. The organization-owned repository created above is the approved repository boundary. The organization-owned Project still requires a test-scoped Project credential. Do not replace this with a classic PAT or a broad OAuth grant that reaches the user's other Projects.

The organization and private repository now exist. Repository-level setup used the authenticated host CLI. The host CLI has no Projects permission. The Basic A GitHub contract calls for separate least-privilege GitHub App credentials: a Repository App limited to the selected test repository (Metadata read, Issues write, Contents read, Pull requests read, Checks read, Commit statuses read) and an Organization Project App with Projects write for the test organization. No broad personal Projects scope or production repository permission should be granted. The organization Projects permission is owner-wide, so the dedicated test organization remains the isolation boundary.

### GitHub App Manifest automation investigation

Checked the official GitHub App Manifest documentation and API on 2026-11-25. A manifest can preconfigure an App's permissions and settings, and its registration handshake can be automated around GitHub's user authorization. It does not create an App silently: a human must follow the registration flow, the signed-in creator owns the resulting registration, and an organization owner must still install an App that requests organization Projects access. The conversion endpoint returns the App ID and private key material, so the response must be captured into an approved secret store without printing/logging it. Creating separate repository and Project Apps this way still requires two registrations and organization installation consent; it does not remove the approval boundary or justify broad `project` OAuth scope. See [Registering a GitHub App from a manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest), [Create a GitHub App from a manifest API](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest), and [installing a GitHub App](https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party).

Official GitHub GraphQL documentation supports creating an organization-owned Project, linking it to a repository, configuring fields, and reading each Project workflow's `enabled` value. The published GraphQL mutation list includes deleting a Project workflow but no enable/disable mutation. Therefore the API can verify workflow state, but if any built-in workflow is enabled, the operator must turn it off through the GitHub Project UI; do not delete a workflow as a substitute for disabling it. See [Using the API to manage Projects](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects) and [GraphQL Projects reference](https://docs.github.com/en/graphql/reference/projects).

### Codex egress preflight

Read-only Docker inspection on 2026-11-25 found no running egress proxy. The available Docker networks include `bridge`, the isolated `factory-t004-net`, and `none`; there is no verified allowlisting proxy network. The Codex runtime remains on `network=none`. It was not attached to a general bridge or production network. A restricted egress proxy and task-scoped Codex authentication are still needed before Codex can contact its service.

Before the Product Owner stopped T004, a Squid proxy image was built from the pinned official Node Alpine base and the official Alpine package repository: `factory-t004-codex-egress-proxy:1`, image ID `sha256:0126d15bfaabb702170ccd3437b74a41c93a9a51fd43be3daad8779c942de9e7` (Squid `7.6-r0`). The image contains the proposed hostname allowlist configuration, but **no proxy container was started and no outbound network was created**. A dedicated internal-only network was created: `factory-t004-codex-private`, ID `c83193a03f28dee9620a6d6775990d2a38b3b263b201e1df62da2dd97dec2fc8`. It has no attached container. These partial test artifacts are retained but unqualified; the Codex runtime remains on its original `network=none` mode. No production container or network was changed.

### Dedicated Codex runtime

The Docker host reports Linux `aarch64` and approximately 8 GiB memory; `uname -m` reports `arm64`. The dedicated runtime uses the official Node 24 Alpine base (`node:24-alpine`, pulled content image ID `sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5`) and official `@openai/codex` npm package version `0.172.0`, resolved for Linux arm64 musl. Inside the runtime, Node reports `v24.22.3 arm64 linux`, and Codex reports `codex-cli 0.172.0`. Runtime image ID: `sha256:9feeae26f1e225caf65f64312b3ac3c020ff62b9380fb84d9b20e0c27e717b81`.

The dedicated task checkout is `/private/tmp/factory-t004-task-checkout`, cloned locally at revision `d0242518ffe939435c9327b75ae2b0bf23ae7c11`, with the T004 document copied into it. Its origin is the HTTPS project URL; the clone did not copy the operator's GitHub credential. The active runtime container is `factory-t004-codex-runtime`, ID `7707609b7176707afdf1e6d7190491fa863e83a48ab41d78b568f31d5a123541`.

The actual Codex container was inspected and probed with these settings/results:

| Control | Observed result |
| --- | --- |
| Network | `none` (network access is fully disabled, which is stricter than an allowlist) |
| Root filesystem | Read-only |
| Capabilities/privileges | `CapDrop: ALL`; privileged `false`; no-new-privileges enabled |
| Resource limits | 4 GiB memory, 2 CPUs, 128 PIDs |
| User | UID/GID 1000 (`node`) |
| Persistent mounts | One writable bind mount: `/private/tmp/factory-t004-task-checkout` → `/work`; no volumes |
| Home and temporary data | `/tmp` is ephemeral tmpfs; `HOME=/tmp/codex-home`; no host-home mount |
| Negative checks inside this container | Docker socket, `/host-home`, host user home, SSH paths, GitHub CLI config and Docker config absent; no `GH_TOKEN`, `GITHUB_TOKEN`, `SSH_AUTH_SOCK` or `DOCKER_HOST` environment variable |
| Write checks | `/work` write succeeded; write to `/etc` failed |
| Authentication | `codex login status` returned `Not logged in`; no service call or Codex task execution was attempted |

Read-only runtime inspection and boundary check:

```sh
docker inspect factory-t004-codex-runtime --format '{{.Id}}|{{.Config.Image}}|{{.HostConfig.NetworkMode}}|{{.HostConfig.ReadonlyRootfs}}|{{.HostConfig.Privileged}}|{{json .HostConfig.CapDrop}}|{{.HostConfig.Memory}}|{{.HostConfig.NanoCpus}}|{{json .Mounts}}'
docker exec --user 1000:1000 factory-t004-codex-runtime node /opt/codex/bin/codex.js --version
docker exec --user 1000:1000 factory-t004-codex-runtime node /opt/codex/bin/codex.js login status
```

The probes were run against the actual final Codex container. There is no SSH forwarding, host home, production volume, Docker socket, GitHub credential or other persistent host mount. The only persistent writable host path is the dedicated task checkout; runtime temp/home writes are ephemeral. Network `none` verifies denial, not connectivity to Codex services. Codex is installed and its isolation is prepared, but it cannot authenticate or execute until a task-scoped login and approved restricted service route are arranged. Do not copy ChatGPT/Codex host credentials into the image or mount host `~/.codex`.

## T004 stop record

T004 was stopped at Product Owner direction on 2026-11-25 and remains incomplete. No work is to be resumed solely to satisfy the former 65-task plan. Under the approved exam-aligned direction, T004 completion and GitHub Projects API integration are not prerequisites for Basic A. Keep the partial T004 resources for reference; do not describe them as a qualified runtime or successful access path.

The operator had authorized a temporary host-only `project` OAuth scope, but no scope was added. A refresh attempt was cancelled before authorization; `gh auth status` confirmed the scopes remain `gist`, `read:org`, `repo`, and `workflow`. The private test repository, labels, and synthetic Issues were directly verified. The organization Project, scoped runtime credentials, proxy container, Codex egress, and Codex authentication were not completed. No production resource was changed, no credential was broadened, and no host administrative credential was copied into n8n or the Codex runtime.

## T004 evidence record (incomplete)

| Evidence | Current result |
| --- | --- |
| Test n8n identity/version/network/volume | Directly verified as recorded above |
| Existing n8n container identity/image/state | Directly verified unchanged as recorded above |
| Application tracked-content preservation | 22/22 T003 baseline hashes match; no tracked diff |
| Test repository and labels | Test org/repository identity, private visibility, host admin role, nine labels, and three disclosed ineligible synthetic Issues directly verified. |
| Organization Project and Project Status | Not created; not required for the simplified Basic A plan. |
| Least-privilege test credentials | Not created or added to n8n; prior personal test credential unchanged. |
| Codex runtime architecture/version and negative isolation checks | Directly verified; no authentication or network access |
| Synthetic Issue/PR fixtures | Issues #1–#3 created and verified; no PR fixture created |
| Positive test and negative production API access | Repository positive access verified with host admin credential; scoped positive/negative credential tests remain pending |
| Task-scoped Codex service access | Blocked pending an approved restricted egress route and task-scoped authentication |
| Issue #16 refresh and Product Owner review | No T004 completion or Product Owner acceptance was recorded. |
| Documentation PR | T004 did not produce a completion PR. Its stop status is recorded in this governance PR. |

T004 is not complete. The former T005 task was never started and is superseded by the new plan. Historical task states are not changed by this record.

> **Correction (2026-12-14):** the Node 24 Alpine image ID in the Codex runtime paragraph above was recorded with a one-character typo (`…85d5`); the correct ID is `…85f5`. Verified against the local image (arm64, linux), its repository digest, and the parent of `factory-t004-codex:0.172.0-linux-arm64`, which was built from it. The original value is kept here for traceability.
