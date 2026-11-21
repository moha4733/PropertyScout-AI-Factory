# T003 — Existing environment baseline

**Issue:** [#8 — Record existing application and n8n environment baseline](https://github.com/moha4733/PropertyScout-AI-Factory/issues/8)  
**Branch:** `basic-a/issue-8-t003-baseline`  
**Source commit:** `df2c139d72e0fede7ca45badc02eb9b8e826e023`  
**Evidence date:** 2026-11-21 (UTC)  
**Status:** Partial evidence, ready for documentation review; T003 remains incomplete. Product Owner review and the missing inventory details below are outstanding. This document does not authorize implementation, backup, restore or production changes.

## Authority and provenance

Read against Constitution v2.0.0, `specs/001-basic-a-factory/spec.md`, `tasks.md` (T003), `plan.md`, `quickstart.md`, and the preservation/security contracts. [Bootstrap approval](bootstrap-approval.md) and [Project setup](project-setup.md) provide the existing prerequisite evidence; their presence is not a claim that every T001/T002 checklist obligation has been independently revalidated here.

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

Network settings, ports, restart policy, complete environment configuration, deployment/Compose files and existing workflow definitions were not fingerprinted. No digest of a password or encryption-key value is published.

## Workflow inventory — prior operator verification

| Item | Recorded result | Provenance / limitation |
| --- | --- | --- |
| Total workflows | 17 | User-confirmed prior verification |
| Active | 4 | User-confirmed; individual IDs not supplied |
| Inactive | 13 | User-confirmed; individual IDs not supplied |
| `Automatisk n8n-backup` | Inactive | User-confirmed; ID not supplied; no backup execution implied |
| Node `typeVersion` values | Previously verified via n8n API | User-confirmed verification; exact type/version tuples and per-workflow mapping not supplied |
| Individual workflow IDs/names/states | **Not verified in this evidence artifact** | Aggregate counts are not a substitute for a 17-row inventory |

No workflow definition, parameters, connection payload, credential reference payload or execution data was exported. A future sanitized inventory may contain only workflow ID/name/state and node type/typeVersion (optionally counts), without parameters. Exact IDs and version numbers must not be invented from the installed n8n version.

## Credential metadata — prior operator verification

| Metadata | Recorded result |
| --- | --- |
| UI-visible credential entries | **Six**, user-confirmed through prior n8n UI inspection |
| Exact credential IDs | **Not verified / not supplied** |
| Exact names and credential types | **Not verified / not supplied** |
| Ownership/sharing and total across all projects/users | **Not verified**; six visible entries is not proof of the instance-wide total |
| Credential values, validity and decryption | Not read or tested |

Encryption configuration was checked only for presence: `N8N_ENCRYPTION_KEY` was not set to a nonempty value in the inspected process environment, and the existing `config` JSON contained a nonempty `encryptionKey` field. Its value was never printed, hashed or copied into this artifact. This indicates a file-held key is present; successful decryption, alternative key sources and completeness of the recovery material have not been tested.

## Future backup strategy — separate authorization required

**Backup performed:** No. **Completeness verified:** No. **Restore performed/tested:** No. **Restorability demonstrated:** No. Restore trials remain deferred in Basic A. This section identifies a safe design and prerequisites; it does not establish a ready-to-run backup path.

1. Obtain separate authorization for the exact capture method, protected destination, access controls, retention and any supporting process or maintenance window. Refresh the inventory immediately before capture. No stop, restart, installation, new container, volume mutation or configuration change is authorized by T003.
2. Prefer SQLite's supported **Online Backup API**, for example Python `sqlite3.Connection.backup`, operating against the actual source through a correctly configured SQLite connection. It accounts for committed WAL data through SQLite itself; do not manually replay WAL or copy a changing main database file. Host Python is available, but access to the Linux Docker-volume source and a suitably constrained execution path are **not verified**. Python availability alone does not solve that access problem. [SQLite Backup API](https://www.sqlite.org/backup.html)
3. Before approving that method, establish source access, locking/shared-memory behavior and an independent protected output destination. A read-only SQLite connection can still have shared-memory/locking implications in WAL mode; do not assume it meets a zero-volume-mutation restriction. If the required access cannot be provided safely, stop for a separate operational decision. An approved maintenance-window capture or storage-level atomic snapshot may be considered later; neither is performed or presumed available here.
4. Capture all recovery dependencies, not merely the database: the original n8n encryption configuration/key, relevant user-folder files, binary storage, installed custom-node assets, deployment configuration and any external stores. Coordinate their recovery point; a database-only snapshot does not prove consistency with binary files changing concurrently. Use protected encrypted storage outside this repository and record only sanitized manifest references.
5. Validate the resulting backup artifacts in their separate destination: coverage against inventory, sizes/checksums, archive readability, SQLite integrity on the backup and availability of the original protected encryption material. Do not run integrity/checkpoint commands on the live database for this task. A successful completeness check must remain distinct from a restore trial.

`tar` is available for later authorized packaging of consistent artifacts; it does not make an ordinary live database/WAL copy consistent. The inactive backup workflow does not establish a working backup mechanism.

## Future restore strategy — separate authorization required

A later approved restore procedure should use a new isolated recovery location, never overwrite the running production volume as a test. Restore a coherent database artifact and its matching original encryption material and required storage dependencies. Do not mix a restored database with unrelated stale WAL/SHM sidecars. WAL belongs to the database state; SHM is SQLite coordination data and must be handled by the documented recovery method, not manually reconstructed. [SQLite WAL files](https://www.sqlite.org/walformat.html)

Use the recorded n8n version/image digest for compatibility. Prevent workflow triggers and outbound side effects before starting any restored instance; production credentials must not be exercised against real services during a trial. A separately authorized validation would check integrity, expected workflow/credential metadata, required binary assets and authorized credential decryption without displaying secrets. Switching production to restored data requires its own explicit decision, recovery-point assessment and rollback plan.

Preserve the original encryption key: restoring encrypted credentials without the corresponding key does not establish usable recovery. Do not generate or replace that key. [n8n encryption-key configuration](https://docs.n8n.io/hosting/configuration/configuration-examples/encryption-key/)

## Evidence gaps and task disposition

| Gap | Consequence / next evidence required |
| --- | --- |
| Exact 17 workflow IDs and individual states | Mandatory T003 inventory incomplete; attach sanitized prior API evidence or collect it later through an authorized read-only API/UI path. |
| Exact node type/typeVersion mapping | Prior verification acknowledged, but numerical evidence not available in this artifact. |
| Credential IDs/names/types | Six visible entries acknowledged; metadata remains unverified until supplied safely. |
| Full nonsecret configuration/deployment/storage inventory | Fingerprint covers only the listed subset; external storage/custom nodes and recovery dependencies need confirmation. |
| Executable consistent backup access path | Host capability identified, but volume access/locking/output arrangement must be approved and qualified later. No live-copy workaround is acceptable. |
| Product Owner evidence review | Outstanding; neither this document nor a PR marks Issue #8 Done. |

T003 stays unchecked. This document is reviewable as an honest partial baseline; it does not claim all mandatory evidence has been collected. T058 is responsible for the later authorized backup and completeness evidence, and no restoration trial is added to Basic A.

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
