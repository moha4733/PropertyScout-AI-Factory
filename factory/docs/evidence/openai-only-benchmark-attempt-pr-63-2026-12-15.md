# Evidence: OpenAI-only benchmark attempts for PR #63 (no usable result)

Runs on 2026-12-15 between 22:09 and 22:14 UTC. Sanitized: no key, credential value, header value or request header is included.

## Summary of all attempts

| Start | Time (UTC) | Request sent to OpenAI | Result |
|---|---|---|---|
| 1 | 22:09 | No. The CLI process could not start its task broker (port clash); aborted in about 2 seconds | none |
| 2 | 22:10 | Yes, one | HTTP 401 |
| 3 | 22:14 | Yes, one (after the credential was edited) | HTTP 401 |

So **two requests reached OpenAI and both returned HTTP 401**; no model output, tokens, findings or comparison exist. **Cost was not verified:** a 401 should not be billed, and the workflow records no cost, but the OpenAI usage page was not checked.

## Outcome of the first request

The first approved request reached the OpenAI API and was rejected with HTTP 401 ("Missing bearer or basic authentication in header", type `invalid_request_error`). **No model output, no token usage and no comparison against Ollama were obtained.** The 401 carries no usage, so no cost is expected, but the OpenAI usage page should confirm that. The approval was used up. No second request was made.

## Run record

| Item | Value |
|---|---|
| Workflow | "Review Pull Request - OpenAI-only Benchmark" (id `CiJVZ5MVrdmvDt8N`), manual run through the n8n CLI inside the container. The workflow exists only in n8n; its source is deliberately not committed to this repository |
| Pinned input | PR #63 head `5eecd9693e6f865fa04348ecae9d048a2da14bac`, diff SHA-256 `81f90ed81f9469975104a11eb7c9449ab4c49f2ac02ccdb82e0b35e9df02bba4` (3,249 characters) |
| Request | `POST https://api.openai.com/v1/responses`, model `gpt-6.1-terra`, `max_output_tokens` 1000, `reasoning.effort` low, strict `json_schema`, `tools` empty, `store` false, one request node, `retryOnFail` false, `maxTries` 1 |
| Result | `statusCode` 401, outcome `http_401`, latency 287 ms, tokens and cost not available |
| GitHub | No GitHub node exists in this workflow; nothing was posted; no comment, no merge |
| Approval | Set to `APPROVED` only for this run; reset to `NOT_APPROVED` afterwards (verified in the n8n database) |
| State after | Both benchmark workflows inactive; the production workflows are unchanged and still active |

An earlier start of the same command failed in about 2 seconds before any workflow step ran, because the CLI process could not start its own task broker (port 5679 was in use by the running n8n). No request was sent then. The second start used a different broker port for that single CLI process only; the n8n service configuration was not changed.

## Likely cause (not verified)

OpenAI received no usable `Authorization: Bearer ...` header. The n8n Header Auth credential bound to **Ask OpenAI once** is named `Authorization`, which suggests the fields were filled in the wrong place (for example the header Name left empty or different, or the key saved without the `Bearer ` prefix). The credential contents were deliberately not read, so this was not confirmed.

## Baseline kept for the comparison (Ollama `llama3.2:3b`, live run 21:31:37 UTC)

10 findings, 5 distinct; by human verdict 7 false positives, 2 minor true points, 1 misattributed; latency 30.15 s including model load; 1,134 input and 326 output tokens; cost 0. Source: `advisory-review-pr-63-2026-12-15.md` and the Ollama server log.

## Second request (22:14 UTC, after the credential was edited)

A new single request was approved after the space after `Bearer` was fixed. The credential's last-saved time (22:13:44) was before the run (22:14:14), so the edit was in place. The run returned the same HTTP 401, "Missing bearer or basic authentication in header", outcome `http_401`, latency 263 ms, no tokens, no cost, no findings. Same settings as above, same one request node, no retry, nothing posted. Approval was reset to `NOT_APPROVED` (verified), both benchmark workflows are inactive, production workflows unchanged.

OpenAI's wording says the `Authorization` header is missing or not in `Bearer <key>` form. A wrong or revoked key would normally give an "Incorrect API key" message instead, so the cause is probably in how the credential fields are filled, not in the key. Still not verified, because the credential contents were not read.

Temporary files created for the runs were removed from the container and the local scratch directory; the raw run output was deleted after this sanitized summary was written.

## Before another attempt

- Fix the credential, then get a new explicit approval; this attempt used the single approved request.
- A free check that sends no model request and costs nothing is possible only with the key, so it also needs your approval.
