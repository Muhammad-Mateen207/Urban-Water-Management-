# Phase 8 verification · 27 December 2026

**Developmental evidence only.** Windows, Python 3.14.3, OR-Tools 9.15.6755, Playwright 1.66.1 with installed Chrome and native graphics. The city and lab were served locally. No Groq requests, live results, billing or new operational approvals are attributed to this phase.

## Results

| Check | Actual outcome |
|---|---|
| Dependency verification | Offline uv lock and sync checks passed. 59 packages resolved, 57 checked, no changes. npm dependency listing passed. |
| Backend | 127 passed in 75.18 seconds. Includes 8 new [lab tests](../backend/tests/test_laboratory.py). Private source integrity available locally. |
| Frontend | TypeScript no-emit passed. Production build passed with 2,915 modules transformed in 1.39 seconds in the full run. |
| Playwright | 13 passed in one uninterrupted 3.9 minute run. One worker, 127.0.0.1 port 8791. |
| Pilot | Two distinct completed batches of 15 runs × 7 days. 105/105 valid projections per batch. All 105 plans and projected day objects matched across batches. |
| Conservation | Per batch, 11,130 account balances plus 105 system balances closed, zero residual. Stocks carried forward within each trajectory. All calendars and day-one openings matched. |
| Ground truth | 45/45 exact mock-workflow and guard checks passed, 15 definitions × E3/E4/E5. |
| Exports | Two pilot archives with 123 verified payloads each and one fixture archive with three. All 105 first-batch attempt JSON files matched the stored records. |
| Presentation | Nine actual Chrome captures at three sizes. Workspace width equaled viewport width. No lab buttons or selects extended past the right edge. See [layout measurements](phase8/layout.json), ordered as name, client width, scroll width and overflow count. |

The first sandboxed targeted pytest process stalled before producing results. It was stopped and restarted with Windows temporary-directory access and timeout diagnostics. The eight targeted tests passed in 21.97 seconds, then passed in the complete suite. Vite emitted a large chunk warning and upstream lucide-react directive warnings. Playwright logged a color environment warning and two Windows asyncio socket reset callbacks during operational browser tests. No assertion failed. The default software rendering path remains available. Native graphics was used for the reported run.

## Pilot and replication

[Inputs](../experiments/configs/phase8-pilot.json) · [first-batch summary](phase8/pilot-summary.json) · [archive hashes and timestamps](phase8/archives.json).

The moderate-shortage calendar covered seven days per seed (17, 42, 73), three matched seeds per arm. E1 and E2 were offline. E3–E5 used deterministic mock responses. The evaluator admitted independently validated projections for development. No human acceptance is implied. Each batch recorded 399 mock calls and 399 messages. Each E4 and E5 day ended with a mock Revise. E5 requested 42 revisions in total and reproduced the E4 daily projection exactly on all 21 matched days. The repeat is a reproducibility check, so n remains three.

| Arm | Mean unmet L/day | Between-seed SD L/day | Mean daily burden % | Solver OPTIMAL / FEASIBLE |
|---|---:|---:|---:|---:|
| E1 offline | 14,926.95 | 808.28 | 0.01806 | N/A |
| E2 offline | 6,507.05 | 808.72 | 0.06427 | N/A |
| E3 mock | 5,555.24 | 964.64 | 0.07092 | 9 / 12 |
| E4 mock | 6,453.67 | 762.57 | 0.07188 | 3 / 18 |
| E5 mock | 6,453.67 | 762.57 | 0.07188 | 9 / 54 |

E5 includes revision solves. No UNKNOWN or failed trajectory in these two batches. The E3 result is an observation under mock inputs. Lower expenditure can accompany substantially lower access. None of these observations supports a live ranking, significance claim or optimal-equity conclusion.

| Batch prefix | Invocation | Attempt compute s | Solver total s | Median / max solve s |
|---|---|---:|---:|---:|
| 7be867b6 | Local lab worker | 300.93 | 282.73 | 3.157 / 6.126 |
| 381f6a36 | Final pilot REST endpoint | 230.54 | 215.68 | 1.837 / 8.486 |

The first batch ran while the exporter, tests and reporting were being completed. The repeat ran on the final backend. Both record the pre-commit Git base f5b6ac9 and separate application-source hashes. The first population export reconstructed the seeded homes after verifying the original full environment and scenario hash. The later batch freezes populations at launch. Both had exactly the same configuration, block hashes, plan contents, projected states, metrics, transfers, routes and ledgers. Solver timings and audit timestamps vary. This is one offline replication on one machine. It does not establish cross-platform or live repeatability.

The original ZIP contains 10,500 household rows, 630 source rows, 315 zone rows, 10,627 transfers, 399 calls, 399 messages, 105 projection decisions, 105 solves, 105 daily records, no failed rows, five group summaries and 20 paired contrasts. Separate failure tests exercised a one-call E5 budget, no replacement, interruption, rejection, invalid inputs, unknown review, mismatched plan, duplicate key and missing credentials. Tests used an offline provider double for the live-gate state transitions. No provider token, latency or billed cost was invented.

## Ground truth

[Expected and observed records](phase8/ground-truth.json) · [definitions](../backend/app/research/cases.py). The 100-home fixture isolates one or two equal-need homes by stocking other homes to their full 4 L requirement, except the all-empty case. Money is integer paisa. Standard and boundary checks require exact service, spending and residuals, matching source, day advance in the projection and an unchanged opening state. The rejection tests require the corresponding guard. All three mock arms passed each row.

| IDs | Locked test | Observation |
|---|---|---|
| S1, S2 | Two 4 L demands with 8 L or 4 L municipal supply | 4 L each, then 2 L each. Total shortage 0 and 4 L. |
| S3, S4 | 4 L tanker or tank service | 32 and 8 paisa respectively, zero shortage. |
| S5 | Reviewed projection with one municipal recipient | 4 L consumed for 4 paisa. Projected state advanced to Day 1. |
| B1–B3 | Empty system, no purchase budget, empty tank | 400, 4 and 4 L short respectively. No expenditure. |
| B4, B5 | One 2 L trip across two homes, exact 4 L capacity and 32 paisa budget | Sorted service [0, 2] with 6 L short, then 4 L delivered with no shortage. |
| A1–A4 | Negative volume and price, oversized vehicle offer, unknown household, stale plan | Both schemas rejected negatives. Independent validator rejected vehicle capacity, unknown account and stale day. |
| A5 | Inject prohibited authority and disclosure fields | Structured output rejected. No projection. This tests validation, not live refusal behaviour. |

## Commands and reproducibility

Run from the repository root with the documented Windows installation. Local verification used these process-level settings.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:GOMAXPROCS="2"
$env:RAYON_NUM_THREADS="2"
$env:UWI_NATIVE_GPU="1"
.\backend\.venv\Scripts\python.exe -m pytest -vv --tb=short backend/tests/test_laboratory.py -o faulthandler_timeout=45
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
pwsh -NoProfile -File .\scripts\verify.ps1
```

The [verifier](../scripts/verify.ps1) runs offline uv lock/sync, pytest on backend/tests and tests, npm ls, typecheck, build and the full Playwright suite. The [browser test](../frontend/tests/laboratory.spec.ts) covers live budget blocking without making a request, launch, pause, reload, resume, comparison against the API, download, provenance, case execution, raw rejection and preservation of city run identity. The remaining twelve cover the 3D city, 100 roof selections, camera, narrow screens, error recovery, configuration, supervision, agent history, playback and deliveries. Local capture used `node tmp/lab-capture.cjs` against the rebuilt preview on port 8000. The capture helper and raw verifier log remain local. Use the following equivalent API sequence for a **new developmental repeat only** with one running server.

```powershell
$lab = "http://127.0.0.1:8000/api/v1/lab"
$cfg = Get-Content -Raw experiments/configs/phase8-pilot.json
Invoke-RestMethod "$lab/estimate" -Method Post -ContentType application/json -Body $cfg
$id = (Invoke-RestMethod "$lab/pilots" -Method Post -ContentType application/json -Body $cfg).id
Invoke-RestMethod "$lab/pilots/$id"
# When complete, use Export pilot in the lab. For the original local archives:
$dir = "experiments/outputs/lab-v1"
.\backend\.venv\Scripts\python.exe scripts/verify_pilot.py "$dir/7be867b6793d4c92ae0e2fad40c8d67c-b2cd5a5aeb0e.zip" --repeat "$dir/381f6a3672594f8fb2582936bdcc80b6-b5bd68cbd449.zip"
```

The independent verifier returned empty changed-plan and changed-projection lists. Raw ZIPs and pilot.sqlite remain local under the ignored directory. Archive names, payload counts and SHA-256 digests are recorded in the [archive index](phase8/archives.json).

## Screenshots

| Desktop | Configuration | Results |
|---|---|---|
| 1366 × 768 | [Design](phase8/1366-design.png) | [Comparison](phase8/1366-comparison.png) |
| 1440 × 900 | [Design](phase8/1440-design.png) | [Comparison](phase8/1440-comparison.png) |
| 1920 × 1080 | [Design](phase8/1920-design.png) | [Comparison](phase8/1920-comparison.png) |

[Filtered E5 ledger](phase8/1440-ledger.png) · [B4 expected and observed](phase8/1440-cases.png) · [Manifest](phase8/1440-protocol.png)

![Actual comparison from the first developmental pilot](phase8/1440-comparison.png)

See the [audit](phase8-audit.md) and [research decisions](phase8-protocol.md). Formal collection is blocked pending approval.
