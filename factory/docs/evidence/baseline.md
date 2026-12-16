# T003 — Existing environment baseline

**Issue:** [#8 — Record existing application and n8n environment baseline](https://github.com/moha4733/PropertyScout-AI-Factory/issues/8)
**Branch:** `basic-a/issue-8-t003-baseline`
**Source commit:** `df2c139d72e0fede7ca45badc02eb9b8e826e023`
**Evidence date:** 2026-11-21 (UTC)
**Status:** T003 approved by the Product Owner after PR #9 was merged and administratively closed in Issue #8. Future backup and recovery completeness work is tracked separately below. This document does not authorize implementation, backup, restore or production changes.

## Authority and provenance

Read against Constitution v2.0.0, `specs/001-basic-a-factory/spec.md` (now `factory/docs/history/001-basic-a-factory/spec.md`), `tasks.md` (T003), `plan.md`, `quickstart.md`, and the preservation/security contracts. [Bootstrap approval](bootstrap-approval.md) and [Project setup](project-setup.md) provide the existing prerequisite evidence; their presence is not a claim that every T001/T002 checklist obligation has been independently revalidated here.

The bootstrap snapshot SHA-256 was reread locally and matches `00e6b13d8e0f454336e3b002b06d6736500e811f7577d9aff39f754e71fdf896`. The [approval comment](https://github.com/moha4733/PropertyScout-AI-Factory/issues/3#issuecomment-7062692574) was read through GitHub: author ID `201289042`, created/updated `2026-11-21T12:37:05Z`, unchanged approval of that digest. Issue #8 was read as OPEN with a personal-submission attestation and `factory:ideas`; no Issue lifecycle or Project Status was changed by this task.

Evidence classifications:

- **Direct observation:** allowlisted Docker metadata, package version reads, file metadata and application hashes collected during this task.
- **User-confirmed:** prior n8n API/UI observations explicitly supplied by the operator in this conversation. Original API/UI exports and individual records were not supplied to this checkout.
- **Not verified:** missing record-level detail, unavailable completeness evidence or future actions. Never inferred from aggregate counts.

The operator explicitly prohibited execution of `t003-read-metadata.py`, manual SQLite/WAL reconstruction and copying the live database. That script is not part of this deliverable and its output is not used as evidence. No live database was opened through SQLite for this baseline. No workflow parameters, credential payloads, tokens, passwords, encryption-key values or raw database/export files are included.

## Application structure and SHA-256 manifest

Initial manifest observation: `2026-11-21T20:10:00.098050+00:00`. All 22 tracked application files were read as bytes and hashed with Python `hashlib.sha256`; file contents were not printed. The paths below constitute the tracked file tree. No non-ignored untracked application files were reported at collection. This is a source-file baseline, not a dependency installation or build result; Git-ignored runtime/dependency files are outside the hash manifest.

```text
application/.env.example
application/.gitignore
application/App.js
application/LICENSE
application/README.md
application/app.json
application/assets/android-icon-background.png
application/assets/android-icon-foreground.png
application/assets/android-icon-monochrome.png
application/assets/favicon.png
application/assets/icon.png
application/assets/splash-icon.png
application/data/danmark_statistik
application/docs/Procesflow for ejendomsinvestering med JM.png
application/docs/arkitektur.md
application/docs/brugerflow.md
application/docs/er-diagram.md
application/docs/krav.md
application/docs/teknisk-plan.md
application/index.js
application/package-lock.json
application/package.json
```

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `application/.env.example` | 133 | `4baadfe2807244e8b00c3b35235236b370cfb716f0c6367846559341322c1ac9` |
| `application/.gitignore` | 492 | `58fd5716ebd1bf3f8a3ddae34fab002df8ce2cef6648bcd10b2efa518fd11757` |
| `application/App.js` | 454 | `8f5c4da6157b8f8f741f6e3fba1d072358a518a44fa5838aa8f72fedb5fe507b` |
| `application/LICENSE` | 1152 | `6bf0253774836094c54268caa7bf0edf3faac9cf1fcc164e67bfd2e6f0de4f1f` |
| `application/README.md` | 1685 | `c0390fb5d7ae4224b5b2f67076901ac7040232d2d6e46a26462222f572c00405` |
| `application/app.json` | 603 | `6ef48661b51b9c0f2788a8257ab25d123a48a202d86dce055ae06b3548ece66d` |
| `application/assets/android-icon-background.png` | 17549 | `fb139c2dee362ebf2070e23b96da6fc0d43f8492de38b8af1fd7223e19b5861d` |
| `application/assets/android-icon-foreground.png` | 78796 | `9e3d0315a33c6799de601dd34cd8bf8cc3a8d16f3bf75592baec2ceb7240b391` |
| `application/assets/android-icon-monochrome.png` | 4140 | `6371fc2c12e33ad2215a86c281db3d682a81bebe7c957a842c13b8bf00cceb83` |
| `application/assets/favicon.png` | 1129 | `a4e030697a7571b3e95d31860e4da55d2f98e5e861e2b55e414f45a8556828ba` |
| `application/assets/icon.png` | 393493 | `119462bb78eb240a65c869fc067ee599639b3cb5a41953f25c07b17d2a8c7e0f` |
| `application/assets/splash-icon.png` | 17547 | `5f4c0a732b6325bf4071d9124d2ae67e037cb24fcc9c482ef82bea742109a3b8` |
| `application/data/danmark_statistik` | 7 | `165cf9c4406a0ee365e0463e9196eaa0a5b6565d6e8be4f2f9badb3d67fecaad` |
| `application/docs/Procesflow for ejendomsinvestering med JM.png` | 1135614 | `2785b3d1c463397c63261f3cd1a67e6ee07d49adda1cb242b01d924812703145` |
| `application/docs/arkitektur.md` | 2061 | `895c9c38ec1d8074f2a4df0222ed3079f8ed08644c68bb8b650ef9e2ad8def6b` |
| `application/docs/brugerflow.md` | 1011 | `0d75d47fd262ba8acbd40652660367e7b40bbdae46570238c6f4a0a933875956` |
| `application/docs/er-diagram.md` | 1526 | `f458c8aba37a0fca3a1ad3f1e7985fdefb676f9d38ced0e1f8652774aa152817` |
| `application/docs/krav.md` | 1850 | `dc0cb2b77991667b59a72c8bbc0ce210831c90e49d1c2abd02300bbf066d487a` |
| `application/docs/teknisk-plan.md` | 2256 | `07045d385f5add398807ea0f1e62ed4f4735b022b73685dd651870e983eb672f` |
| `application/index.js` | 307 | `5c157f4d44972d9c84415e1e4bda595b3abcd8cf733f8a9cd20935bec3eccc42` |
| `application/package-lock.json` | 233564 | `90e2e099c98e208c0b5f81b44734b86205cc014487f9c9bae5c0c4cd2b331a80` |
| `application/package.json` | 573 | `d2bc13be6261104e8e9da2014977edeec5dabc977a4adb71bd1b47d1807843fa` |

Hashes are per-file bytes, not Git blob hashes. Later comparisons must enumerate the tracked paths again to detect additions/deletions as well as changed hashes. No application files, lockfiles or dependency installations were changed.

## Docker and n8n observations

| Property | Value | Evidence |
| --- | --- | --- |
| Docker Engine | `29.7.2` | Direct: formatted `docker version` |
| Container name | `n8n` | Direct: targeted inspect |
| Container ID | `0deca3eda454cece0201e1066538c6c840c9141f4c9afeb02323fd6091d7bef1` | Direct: targeted inspect |
| Observed state | `running` | Direct; point-in-time observation, not uptime proof |
| Image reference | `n8nio/n8n:latest` | Direct; mutable tag, not a reproducibility pin |
| Image ID | `sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d` | Direct: container/image inspect |
| Repository digest | `n8nio/n8n@sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d` | Direct: image RepoDigests |
| n8n | `2.45.7` | Direct: read installed package version; n8n CLI not started |
| Node.js in container | `v26.12.1` | Direct: `process.version` |
| Volume | `ai-automatisering_n8n_data` | Direct: named local volume |
| Mount destination | `/home/node/.n8n` | Direct: existing `rw` mount, not changed |
| Docker-side mount source | `/var/lib/docker/volumes/ai-automatisering_n8n_data/_data` | Direct; Docker VM path, not evidence of macOS access |
| Database | SQLite, WAL files present | Direct file metadata plus user confirmation; no database query |
| `DB_TYPE` / binary-data-mode override | Both reported `default` by selected environment read | Does not establish external-storage completeness |
| Available container tool | `/bin/tar` | Direct: executable lookup only; no archive created |
| `python3` / `sqlite3` in container | Not found on PATH | Direct: executable lookup; not a scan of all installed files |
| Host Python SQLite | SQLite `3.53.4` | Direct: imported host Python module; no source database opened |

The following metadata was observed under `/home/node/.n8n`; sizes can change during normal n8n operation and are not checksums or backup evidence:

| Entry | Kind | Observed bytes |
| --- | --- | ---: |
| `config` | File | 56 |
| `database.sqlite` | File | 9527296 |
| `database.sqlite-wal` | File | 4342512 |
| `database.sqlite-shm` | File | 32768 |
| `crash.journal` | File | 0 |
| `n8nEventLog.log` | File | 5755 |
| `n8nEventLog-1.log` | File | 526 |
| `n8nEventLog-2.log` | File | 526 |
| `n8nEventLog-3.log` | File | 79603 |
| `nodes` | Directory | Not inventoried recursively |
| `storage` | Directory | Not inventoried recursively |

No log contents were collected. Normal n8n activity can continue writing while this documentation is prepared; this task does not claim to have frozen the environment.

### Nonsecret configuration fingerprint

SHA-256: `fddc4344f2abfd8cdddb7d2b4b17001275d0193854029061dc35a1117f9e144d`.

Input is the exact UTF-8 JSON below, without a trailing newline. It is serialized with sorted keys and separators `(',', ':')`. Only the explicitly listed nonsecret values and presence flags are covered; this is **not** a fingerprint of the complete configuration, secret values, workflow parameters or database.

```json
{"binary_data_mode_env":"default","config_encryption_key_present":true,"container_id":"0deca3eda454cece0201e1066538c6c840c9141f4c9afeb02323fd6091d7bef1","container_name":"n8n","db_type_env":"default","docker_engine":"29.7.2","encryption_key_env_present":false,"image_id":"sha256:9a8d8dcea75667496695d7810d7e1fe018a65efb36cc499d347f3931b3957b5d","image_reference":"n8nio/n8n:latest","mount":{"destination":"/home/node/.n8n","name":"ai-automatisering_n8n_data","read_write":true,"type":"volume"},"n8n":"2.45.7","node":"v26.12.1"}
```

The initial fingerprint above is retained unchanged. Additional nonsecret configuration observations and a separate fingerprint follow. Complete environment values and existing workflow definitions are not fingerprinted; no digest of a password or encryption-key value is published.

### Follow-up configuration inventory

Observed on `2026-11-21T20:22:45.154185+00:00` through allowlisted Docker inspection, host file-existence checks and container filesystem metadata reads:

| Property | Observed value / limit |
| --- | --- |
| Restart policy | `unless-stopped`; maximum retry count `0` |
| Network mode and attached network | `ai-automatisering_default` |
| Published port | Container `5678/tcp` → host `5678`, bindings `0.0.0.0` and `::`; network reachability/firewall behavior not tested |
| Compose project / service | `ai-automatisering` / `n8n` |
| Compose working directory | `/Users/osman/ai-automatisering` |
| Compose configuration path | `/Users/osman/ai-automatisering/docker-compose.yml`; file exists; contents and interpolation sources not exported |
| Selected environment overrides | None of the seven keys in the fingerprint below is configured in container `Config.Env`; this does not exclude all possible external storage/configuration mechanisms |
| `/home/node/.n8n/storage` | Empty: zero files/directories/symlinks, zero file bytes at observation |
| `/home/node/.n8n/nodes` | One file, 72 bytes; zero subdirectories/symlinks |
| Custom-node package dependencies | Existing `nodes/package.json` reports an empty dependency object; custom extensions outside this directory are not exhaustively ruled out |

Supplemental SHA-256: `3630f450ccbe97b41e95ed74deb9340a9d8a0a9e546e207ada31d8dc245ea062`. Same canonical JSON method as the original fingerprint; exact input follows. Only this allowlist is covered, not the complete configuration or secret values.

```json
{"compose":{"config_file":"/Users/osman/ai-automatisering/docker-compose.yml","config_file_exists":true,"project":"ai-automatisering","service":"n8n","working_dir":"/Users/osman/ai-automatisering"},"custom_node_dependencies":{},"env_presence":{"DB_TYPE":false,"N8N_BINARY_DATA_STORAGE_PATH":false,"N8N_CUSTOM_EXTENSIONS":false,"N8N_DEFAULT_BINARY_DATA_MODE":false,"N8N_ENCRYPTION_KEY":false,"N8N_EXTERNAL_STORAGE_S3_HOST":false,"N8N_USER_FOLDER":false},"network_mode":"ai-automatisering_default","networks":["ai-automatisering_default"],"nodes":{"bytes":72,"directories":0,"files":1,"symlinks":0},"ports":{"5678/tcp":[{"HostIp":"0.0.0.0","HostPort":"5678"},{"HostIp":"::","HostPort":"5678"}]},"restart_policy":{"MaximumRetryCount":0,"Name":"unless-stopped"},"storage":{"bytes":0,"directories":0,"files":0,"symlinks":0}}
```

## Workflow inventory — previously collected API results

The operator supplied this sanitized inventory from earlier read-only n8n API results. It was **not reverified in this documentation pass**. The 17 individual IDs and states agree with the previously reported totals: four active and 13 inactive. The original API response and collection timestamp were not supplied; these rows are operator-provided prior evidence.

| Workflow-ID | Name | Active |
| --- | --- | --- |
| `43xqyK834ivpgoJn` | My workflow 2 | Nej |
| `4SSkyaI9Pd0F80GU` | nyheder | Nej |
| `4xvVVqRsCbwLhFBI` | Værktøj – find ambassade | Ja |
| `7LmsUOjpWlAIvQqR` | My workflow 5 | Nej |
| `I620ioj2ytUKTZxL` | Rejseassistent - dataimport | Nej |
| `Iyw1hEfZ2Qe8BKq8` | Værktøj – søg rejseinformation | Ja |
| `PKUaWnjWzvcCpPzo` | My workflow 3 | Nej |
| `cByzw4Vfldtz9cdx` | Rejseassistent - formular | Nej |
| `e2p2XXvhTjB1QiBU` | My workflow | Nej |
| `k76q1K7q5KYmx4rf` | Neo4j-node | Nej |
| `kvZVL3nlVfenjl86` | My workflow 6 | Nej |
| `neoilz9hqXcfTuhd` | gmail | Ja |
| `oQTwFsEBjf5nJ64Z` | Automatisk n8n-backup | Nej |
| `ohGlF5bRKDDZgzM3` | ai agent for gmail | Ja |
| `rejseimport2026` | Rejseassistent – dataimport (aflevering) | Nej |
| `vhSE7fdYFIhWtl1x` | Rejseassistent - vektorsøgning | Nej |
| `y0f4HCVhdH2xP284` | My workflow 4 | Nej |

`Automatisk n8n-backup` (`oQTwFsEBjf5nJ64Z`) is **inactive**. Its presence does not establish that any backup has run. No actual recovery or restore test has been performed.

The operator subsequently ran the 17 approved read-only GET requests and supplied sanitized JSON for every workflow listed above. The API calls succeeded according to the operator; their raw responses and credentials were not provided to this checkout. The table below transcribes **all distinct node type/typeVersion pairs returned per workflow**. It omits node parameters, credential references and individual node names. Three workflows returned empty node lists; this is an observed empty result, not missing evidence. Because the collection deduplicated pairs within each workflow, these rows do **not** establish node-instance counts.

| Workflow-ID | Observed node type — typeVersion pairs |
| --- | --- |
| `43xqyK834ivpgoJn` | **Empty node list (`[]`)** |
| `4SSkyaI9Pd0F80GU` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.chatTrigger` — `1.4`<br>`@n8n/n8n-nodes-langchain.lmChatOllama` — `1`<br>`@n8n/n8n-nodes-langchain.memoryBufferWindow` — `1.4`<br>`n8n-nodes-base.aggregate` — `1`<br>`n8n-nodes-base.gmail` — `2.2`<br>`n8n-nodes-base.rssFeedRead` — `1.2` |
| `4xvVVqRsCbwLhFBI` | `n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.executeWorkflowTrigger` — `1.2`<br>`n8n-nodes-base.httpRequest` — `4.5` |
| `7LmsUOjpWlAIvQqR` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.chatTrigger` — `1.4`<br>`@n8n/n8n-nodes-langchain.lmChatOllama` — `1`<br>`@n8n/n8n-nodes-langchain.toolCalculator` — `1` |
| `I620ioj2ytUKTZxL` | `n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.html` — `1.2`<br>`n8n-nodes-base.httpRequest` — `4.5`<br>`n8n-nodes-base.manualTrigger` — `1`<br>`n8n-nodes-base.set` — `3.5` |
| `Iyw1hEfZ2Qe8BKq8` | `n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.executeWorkflowTrigger` — `1.2`<br>`n8n-nodes-base.httpRequest` — `4.5` |
| `PKUaWnjWzvcCpPzo` | **Empty node list (`[]`)** |
| `cByzw4Vfldtz9cdx` | `n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.form` — `2.5`<br>`n8n-nodes-base.formTrigger` — `2.6`<br>`n8n-nodes-base.httpRequest` — `4.5`<br>`n8n-nodes-base.if` — `2.3` |
| `e2p2XXvhTjB1QiBU` | **Empty node list (`[]`)** |
| `k76q1K7q5KYmx4rf` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.lmChatOllama` — `1`<br>`n8n-nodes-base.httpRequest` — `4.5`<br>`n8n-nodes-base.manualTrigger` — `1` |
| `kvZVL3nlVfenjl86` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.chatTrigger` — `1.4` |
| `neoilz9hqXcfTuhd` | `@n8n/n8n-nodes-langchain.chainLlm` — `1.9`<br>`@n8n/n8n-nodes-langchain.lmOllama` — `1`<br>`n8n-nodes-base.dataTable` — `1.1`<br>`n8n-nodes-base.formTrigger` — `2.6`<br>`n8n-nodes-base.if` — `2.3`<br>`n8n-nodes-base.noOp` — `1`<br>`n8n-nodes-base.set` — `3.5` |
| `oQTwFsEBjf5nJ64Z` | `n8n-nodes-base.aggregate` — `1`<br>`n8n-nodes-base.convertToFile` — `1.1`<br>`n8n-nodes-base.gmail` — `2.2`<br>`n8n-nodes-base.googleDrive` — `3`<br>`n8n-nodes-base.n8n` — `1`<br>`n8n-nodes-base.scheduleTrigger` — `1.3` |
| `ohGlF5bRKDDZgzM3` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.chatTrigger` — `1.4`<br>`@n8n/n8n-nodes-langchain.lmChatOllama` — `1`<br>`@n8n/n8n-nodes-langchain.memoryBufferWindow` — `1.4`<br>`n8n-nodes-base.dataTableTool` — `1.1` |
| `rejseimport2026` | `n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.html` — `1.2`<br>`n8n-nodes-base.httpRequest` — `4.5`<br>`n8n-nodes-base.manualTrigger` — `1`<br>`n8n-nodes-base.set` — `3.5` |
| `vhSE7fdYFIhWtl1x` | `@n8n/n8n-nodes-langchain.chatTrigger` — `1.4`<br>`n8n-nodes-base.code` — `2`<br>`n8n-nodes-base.httpRequest` — `4.5`<br>`n8n-nodes-base.set` — `3.5` |
| `y0f4HCVhdH2xP284` | `@n8n/n8n-nodes-langchain.agent` — `3.1`<br>`@n8n/n8n-nodes-langchain.chatTrigger` — `1.4`<br>`@n8n/n8n-nodes-langchain.lmChatOllama` — `1` |

**Coverage:** 17 of 17 previously inventoried workflow IDs, including three empty lists; 26 distinct type/typeVersion pairs across the 14 nonempty workflows. This is complete for the **pairs returned by these 17 requests**, not an independent assertion that n8n has no inaccessible, newly created or subsequently changed workflows. Workflow active states come from the earlier inventory and were not rechecked by this node-version command.

The earlier evidence search in the repository found no record-level inventory. A prior unauthenticated workflow-list GET returned HTTP 401. The operator later used their existing key for 17 successful read-only workflow GET requests and supplied only sanitized node metadata. **This documentation update did not make API or Docker calls.** No workflow definition, parameters, connection payload, credential reference payload or execution data was exported.

## Credential metadata — prior operator verification

The following six entries are **UI-confirmed by the operator**, as explicitly supplied in the follow-up instruction. They were not independently reread through the UI during this task. Labels below preserve the operator's wording; exact API credential type identifiers and user-assigned display names are not inferred.

| Observed UI credential label/type | Evidence | Credential ID |
| --- | --- | --- |
| Neo4j Basic Auth | Operator-confirmed n8n UI observation | **Not verified** |
| Google Drive OAuth2 | Operator-confirmed n8n UI observation | **Not verified** |
| n8n API | Operator-confirmed n8n UI observation | **Not verified** |
| Gmail OAuth2 | Operator-confirmed n8n UI observation | **Not verified** |
| Ollama | Operator-confirmed n8n UI observation | **Not verified** |
| Google Gemini(PaLM) API | Operator-confirmed n8n UI observation | **Not verified** |

Six visible entries do not establish the instance-wide credential total, ownership or sharing. Credential values, access scope, validity and decryption were not read or tested. The existence of an n8n API credential in the UI does not make its key available to this agent or authorize extracting/decrypting it. No credentials were created, revealed, exported or changed.

Encryption configuration was checked only for presence: `N8N_ENCRYPTION_KEY` was not set to a nonempty value in the inspected process environment, and the existing `config` JSON contained a nonempty `encryptionKey` field. Its value was never printed, hashed or copied into this artifact. This indicates a file-held key is present; successful decryption, alternative key sources and completeness of the recovery material have not been tested.

## Future backup strategy — separate authorization required

**Backup performed:** No. **Completeness verified:** No. **Restore performed/tested:** No. **Restorability demonstrated:** No. Restore trials remain deferred in Basic A. The concrete mechanism below is a **planned, offline capture of the existing container's volume**, requiring separate authorization for a maintenance window. It has not been exercised here.

1. **Preflight and approval.** The Product Owner separately approves a brief stop/start of the **same** container `n8n`, a protected destination outside Git, access to the original encryption material and the exact operator procedure. Refresh container ID, image digest, mount, workflow/credential inventory and storage dependencies immediately before capture. Identify any other processes/containers writing `ai-automatisering_n8n_data`; all writers must be quiescent. If they cannot be identified or safely quiesced, do not take or claim a consistent backup. Do not use the inactive `Automatisk n8n-backup` workflow as evidence.
2. **Quiesce the source.** Stop intake/operations in the approved maintenance window, then perform a graceful `docker stop n8n` and verify that the **same container ID** is stopped and the volume has no remaining writer. Respect the configured `unless-stopped` restart policy; a stop/start is an explicit, temporary runtime action requiring approval. If graceful shutdown times out or another writer remains, abort the capture and decide recovery separately. Never run `docker compose down -v`, remove/recreate the volume, or change the existing configuration. [Docker stop](https://docs.docker.com/reference/cli/docker/container/stop/)
3. **Capture from the Docker-managed mount.** With writers stopped, use `docker cp n8n:/home/node/.n8n/. <protected-destination>/n8n-user-folder/` to read the mounted volume through the existing container. Docker documents `cp` for running **or stopped** containers. This avoids assuming direct macOS access to Docker's Linux VM volume path and avoids a new helper container or SQLite connection to the live source. The destination is a dedicated, access-restricted, encrypted location outside the repository; verify owner-only permissions, adequate free space and encryption **before** copying. No secret or raw archive is committed or attached to GitHub. [Docker cp](https://docs.docker.com/reference/cli/docker/container/cp/)
4. **Keep the SQLite state together.** Capture `database.sqlite` and any existing `database.sqlite-wal` as one quiescent directory image, along with the other `.n8n` files. WAL can hold committed transactions not yet checkpointed. Do not copy only the main database or manually reconstruct WAL. A clean stop may checkpoint/remove WAL; record which files actually exist at capture. `database.sqlite-shm` may be present in the captured directory but is coordination data, not proof of an additional committed transaction. Do not run checkpoint or integrity commands against the source. [SQLite WAL files](https://www.sqlite.org/walformat.html)
5. **Include encryption and other recovery assets.** The observed `config` file contains a nonempty `encryptionKey` field; capture that file in the protected user-folder copy without printing or hashing the key itself. Confirm at capture that this is the effective key source, and include any additional key material if later evidence shows another source. Record protected references only. Include `storage/`, `nodes/`, relevant execution/binary files, and the original Compose/deployment configuration and any external binary/database stores **if verified to exist**. These assets may live outside the named volume and need a coordinated point in time. If their location or consistency cannot be established, mark backup completeness blocked; a volume copy alone is insufficient.
6. **Validate the destination before resuming.** Inventory captured paths, sizes and SHA-256 checksums; verify coverage against the refreshed asset manifest, protected key presence and archive readability. Run SQLite integrity checks **only on a separate working copy of the captured database/WAL set**, preserving the original backup bytes; do not open the live source with SQLite. Record container/image identity, capture time, operator, destination reference, checksums and any excluded assets in a sanitized GitHub evidence summary. Then start the same container with `docker start n8n` only under the approved procedure and verify its identity and health. Backup completeness remains distinct from a restore trial.

This is technically feasible with the already observed named mount and Docker's copy-from-stopped-container capability. It requires a planned interruption, protected storage and verification of other writers and off-volume assets before use. **T003 documents the mechanism; T058 performs and verifies the separately authorized backup.**

## Future restore strategy — separate authorization required

A later approved restore procedure should use a new isolated recovery location, never overwrite the running production volume as a test. Restore a coherent database artifact and its matching original encryption material and required storage dependencies. Do not mix a restored database with unrelated stale WAL/SHM sidecars. WAL belongs to the database state; SHM is SQLite coordination data and must be handled by the documented recovery method, not manually reconstructed. [SQLite WAL files](https://www.sqlite.org/walformat.html)

Use the recorded n8n version/image digest for compatibility. Prevent workflow triggers and outbound side effects before starting any restored instance; production credentials must not be exercised against real services during a trial. A separately authorized validation would check integrity, expected workflow/credential metadata, required binary assets and authorized credential decryption without displaying secrets. Switching production to restored data requires its own explicit decision, recovery-point assessment and rollback plan.

Preserve the original encryption key: restoring encrypted credentials without the corresponding key does not establish usable recovery. Do not generate or replace that key. [n8n encryption-key configuration](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/)

## Remaining T003 requirements and Issue #8 acceptance

| Requirement | Current evidence | Remaining action / gate |
| --- | --- | --- |
| Baseline document and application tree/hashes | This file lists 22 tracked files with sizes and SHA-256 values. | Documentation present; review against current checkout before accepting. |
| Existing container, image, versions, storage and mounts | Direct observations and two nonsecret fingerprints above. | Compose interpolation sources and any external recovery dependencies remain unverified. Do not treat the fingerprints as complete configuration coverage. |
| Workflow IDs and active states | All 17 rows supplied from earlier API results; four active, 13 inactive. | Original API export/timestamp and independent recheck not included. These are recorded as supplied prior evidence, not fresh verification. |
| Node typeVersions | Per-workflow pairs are documented for all 17 known IDs, including three empty node lists; 26 distinct pairs across 14 nonempty workflows. | T003 technical inventory evidence is present from operator-supplied sanitized output. Individual node counts and any later changes are outside this snapshot. |
| Credential metadata without secrets | Six UI-observed labels/types above. | Credential IDs, exact API type identifiers, names/ownership and instance-wide completeness remain unverified. Unknown IDs are not invented. |
| Available consistent backup mechanism | Concrete offline method documented: separately approved graceful stop of the same container, verify no writers, `docker cp` of the full mounted user folder to protected encrypted storage, capture off-volume dependencies, destination-only checks, then approved restart. | Method is documented, **not executed**. Protected destination, effective key source, other writers and off-volume assets require preflight before T058; their completeness is not claimed in T003. |
| Backup and recovery test | No backup was performed; `Automatisk n8n-backup` is inactive. | **No actual recovery/restore test has occurred.** A restore trial is deferred under Basic A and is not itself a T003 acceptance gate. Later T058 must perform the separately authorized backup and completeness verification; never claim proven restorability from this baseline. |
| No app, Docker or n8n changes; no secrets in GitHub | Documentation-only changes and targeted checks below; PR #9 was merged by the Product Owner. | The targeted scan is not a comprehensive secrets audit. |
| Product Owner review of Issue #8 evidence | The Product Owner confirmed T003 approval in the project conversation after personally merging [PR #9](https://github.com/moha4733/PropertyScout-AI-Factory/pull/9). The communicated decision and administrative closure are recorded in [Issue #8](https://github.com/moha4733/PropertyScout-AI-Factory/issues/8#issuecomment-7069142591). | No remaining T003 approval gate. The Issue comment is an agent's record of the Product Owner's communication, not a Product Owner-authored GitHub approval comment. |

T003 technical documentation is complete against the supplied baseline inventory. After the Product Owner merged PR #9 and confirmed approval, Issue #8 was changed from `factory:ideas` to `factory:done`, mirrored to Project #6 Status Done and closed. The planned offline backup path is concrete but unexecuted; source-writer, destination and recovery-asset preflight remain gates for T058, not evidence of an existing backup or proven restorability.

## Collection and documentation checks

Safe collection used Git read commands, Python byte hashing of application files, formatted Docker inspection, selected Node filesystem/package reads, and executable lookups. No database export, SQLite connection to the source, WAL reconstruction, workflow/credential change, container stop/restart/update or application write is part of this deliverable.

Validation results are recorded after generation: application manifest reread, path coverage, Markdown/local-link checks, nonsecret fingerprint reproduction, targeted secret-pattern scan and `git diff --check`. These are documentation checks, not application tests, n8n functional tests, backup verification or restore proof. Filesystem reads may update access timestamps depending on the underlying mount; no claim of a frozen live-volume byte image is made.

Recorded validation at `2026-11-21T20:16:17.660620+00:00`:

- PASS: 22/22 tracked application paths, byte sizes and SHA-256 hashes match the initial manifest; no tracked application diff.
- PASS: published nonsecret configuration fingerprint reproduces from its exact JSON input.
- PASS: Markdown fences and local links in baseline/task evidence are valid.
- PASS: targeted private-key, GitHub-token, API-key and bearer-header pattern scan found no matches; this is a limited scan, not proof against every possible secret format.
- PASS: `git diff --check`; T003 remains unchecked.
- NOT RUN: application/runtime tests, backup capture/completeness testing and restore testing.

Follow-up validation at `2026-11-21T20:24:04.016142+00:00`:

- PASS: all 22 tracked application hashes and byte sizes remain unchanged; both published nonsecret configuration fingerprints reproduce.
- PASS: six operator-confirmed credential labels are recorded; every credential ID remains explicitly not verified.
- PASS: Markdown fences/local links, targeted secret-pattern scan and `git diff --check`.
- API ACCESS BLOCKER: workflow-list GET returned HTTP 401 without a key; no authenticated workflow inventory was obtained.
- T003 remains unchecked. No runtime modification, backup, restore or database read/copy was performed in this follow-up.
