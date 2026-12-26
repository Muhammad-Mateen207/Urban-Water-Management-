# Phase 5 verification record

## Scope and result

Phase 5 implements six bounded role contracts, read-only evidence access, an explicit mock/Groq provider boundary and a straight-line structured exchange. The coordinator, household and tanker roles completed one **genuine Groq Free-plan** exchange on synthetic seed 42, moderate-shortage Day 1. It was a role-communication test, not an experiment, approved allocation or city update. The backend stamped verified identity; every message passed Pydantic and semantic checks. No water was committed.

## Live exchange observed

Command from `backend`:

```powershell
.\.venv\Scripts\python.exe -m app.agents.demo --mode live --roles first3 --seed 42 --scenario moderate --max-requests 3 --out ../experiments/outputs/phase5-live-first3.json
```

The local trace reports `mode=live`, `status=complete`, `requests_used=3`, three validated public messages, `water_committed=false` and model `openai/gpt-oss-20b` for every role. Groq reported **4,296 prompt tokens and 691 completion tokens** in total. Per-role observations:

| Role | Prompt tokens | Completion tokens | Provider latency, ms | Verified public output |
| --- | ---: | ---: | ---: | --- |
| Coordinator | 1,465 | 280 | 1,064.06 | Essential-access preference; household and tanker task fields; price ceiling 8 paisa/L |
| Household | 1,013 | 196 | 863.16 | Three group requests, referring to the coordinator message; reported gaps of 2,753, 1,312 and 3,309 L for Lower, Middle and Higher groups |
| Tanker | 1,818 | 215 | 797.95 | Offers from V1/V2/V3 at 1,500 L, two slots and 8 paisa/L each, referring to both prior messages |

These are model proposals about a synthetic snapshot, not executed deliveries or evidence of improved access. The provider did not report billed cost, so actual cost remains unknown in the trace; the user confirmed a Free-plan key and paid billing was not enabled. The trace is ignored by Git and contains public proposals, evidence and usage without credentials or private reasoning.

## Provider investigation and corrections

- The process and Windows User environment held the same nonempty `GROQ_API_KEY`. It had the expected prefix, no surrounding quotes or whitespace, and no `.env` file overrode it. The adapter used the process value and constructed the expected Bearer header and official `https://api.groq.com/openai/v1/chat/completions` URL. No key value was displayed or logged.
- The models endpoint returned HTTP 200 through PowerShell and listed `openai/gpt-oss-20b`. The same Python key initially received HTTP **403 Forbidden** with urllib's default User-Agent. A named `UrbanWaterIntelligence/0.1` User-Agent made Python's read-only models request return HTTP 200. The adapter now uses that header.
- The first full role request then returned HTTP **400** with sanitized provider message: “Failed to validate JSON. Please adjust your prompt.” A follow-up strict-schema request returned HTTP **400** with sanitized message: “Failed to generate JSON. Please adjust your prompt.” The role-owned schema was simplified, Groq strict JSON-schema mode was used, and verified run/day/role fields were moved to backend stamping.
- Subsequent schema-valid coordinator outputs exposed missing or overlong fields; the contract now requires two named specialist tasks and prompts for concise text. A household call timed out at 20 seconds, so the adapter timeout increased to 45 seconds and timeout versus network status is distinct. A tanker reply initially omitted one prior message ID; the contract now requires both separately. The source evidence now supplies precomputed tanker stock/slot/price bounds. Invalid outputs were rejected and never substituted with mock results.
- HTTP status is recorded as an integer on provider failure. The adapter retains only a short credential-redacted provider error message, not the raw HTTP body. Validation failures record field names/types or a bounded local error code.

## Tests and remaining boundary

`python -m pytest -q backend/tests/unit/test_agents.py` passed **19 tests** after the provider corrections. The full `pwsh -NoProfile -File .\scripts\verify.ps1` passed locked dependency checks, **89 Python tests**, frontend typecheck/build and **five Chrome E2E tests**. The backend suite was rerun after the final error-sanitizer edit and again passed **89 tests**. The existing Vite large-chunk and Lucide directive warnings remain. The offline mock six-role CLI completed with six labeled mock requests against a feasible independently reviewed projection.

An optional `--mode live --roles all --max-requests 6` run returned valid coordinator, household, tanker and government messages. Its fifth request received HTTP **429**. The sanitized provider message identified the Groq Free-plan **8,000 tokens/minute** limit (6,773 used; 3,258 requested). The run stopped at five requests, four messages, `status=failed`, with no retry, mock substitution or water commit. The community and fairness roles remain tested through the mock six-role path and schema/validator tests; a complete six-role live session was **not** observed. The local trace is `experiments/outputs/phase5-live-all.json` and is excluded from Git.

After the rate window reset, a paced six-role run with a 35-second minimum gap avoided HTTP 429 and returned four valid roles. The community proposal then failed its verified reserve bounds and the run stopped with five requests and no commit. Its local trace is `experiments/outputs/phase5-live-all-paced.json`. Community evidence now lists only eligible community sources and supplies explicit configured and opening-reserve bounds; the semantic validator still rejects an invalid amount.

One final paced six-role attempt after another reset again produced four valid live roles. Its community proposal exceeded a verified withdrawal or refill bound (`unbounded_community_request`), so the run stopped after five requests without calling fairness. The local `phase5-live-all-paced-final.json` trace records 8,871 prompt and 1,115 completion tokens reported for those five calls, with four accepted messages, zero committed water and no fallback. The result remains incomplete; the validator did not silently clamp the proposal or count it as a successful role.

Clean setup was tested in a temporary tracked-files-only Git clone. The README commands created a fresh `.tools` venv, installed uv 0.14.0, synchronized 31 locked Python packages and installed 91 npm packages. The clone's `scripts/verify.ps1` passed **88 Python tests**, with one expected skip because the three private course documents are intentionally absent, plus frontend typecheck/build and **five Chrome tests**. The initial uv bootstrap was blocked by sandbox DNS; the authorized registry retry succeeded. The clone contains only the public source manifest under `docs/source`.

After the pacing and community-evidence changes, the root backend suite passed **89 tests** and the focused Phase 5 suite passed **19 tests**. The frontend was unchanged after the clean-clone Chrome run. Pacing is a minimum time gap, not a guarantee against every provider quota. Each live run still stops on HTTP 429 or invalid output and records the failure.

The full six-role path is executable in mock or live mode, but the Free-tier limit prevented a complete six-role live session in this gate. Phase 6 must implement LangGraph coordination, revisions, human approval and exactly-once commit. Phases 7–9 must connect approved events to the 3D city and finish the six integrated views and research lab. The Phase 2–4 audit limitations on government policy expression, baseline scenario sensitivity, multi-day optimizer behavior and objective coverage remain open before final research experiments. No E3/E4/E5 outcome or superiority conclusion is claimed here.
