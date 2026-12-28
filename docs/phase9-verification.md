# Phase 9 verification · 28 December 2026

**PASS for classroom use on the prepared Windows laptop.** The demonstration uses a separate local store and requires no API requests to Groq. Read the [audit](phase9-audit.md) and [instructor guide](presentation-guide.md) before presenting. No research trajectory was advanced.

## Reproduction

Use the [locked project setup](../README.md), Chrome and PowerShell 7.4+ in the project root. The first block affects only that PowerShell process. The second command group shows what the verification script runs. Do not run both for a single check.

```powershell
$env:GROQ_API_KEY = $null
$env:OPENBLAS_NUM_THREADS = "1"
$env:GOMAXPROCS = "2"
$env:RAYON_NUM_THREADS = "2"
$env:UWI_NATIVE_GPU = "1"
pwsh -NoProfile -File .\scripts\verify.ps1
```

```powershell
.\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
.\.tools\Scripts\uv.exe sync --project backend --locked --check --offline --no-cache --no-python-downloads
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests
npm.cmd --prefix frontend ls --depth=0
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
```

| Check | Observed result |
|---|---|
| Locked dependency and installed package checks | Passed |
| Python unit, integration, API, research and repository suite | 142 passed in 99.65 s |
| TypeScript | Passed, no emit |
| Vite | 2,916 modules transformed in 2.35 s. Notices generated for 17 packages. |
| Chrome Playwright | 14/14 passed in 4.5 minutes, one worker, uninterrupted. Port 8791 with `scripts/present.py --test`, separate test stores and no private seed. |
| Extra instructor rehearsal | Passed. 32 captured views, zero page errors, no document or workspace overflow beyond 1 px tolerance. |
| Keyboard probe | Passed. Reduced CSS motion, Enter on Guide, Escape and focus return, Tab to replay, Enter and selection, End and Home for each day. Every outbound non-GET or nonlocal HTTP request blocked. Zero blocked attempts. |
| DOCX | Word read-only PDF export produced 24 pages. Reviewed all pages visually. Package integrity passed with 14 native tables, 15 application screenshots, two original diagrams and zero external relationship targets. |

The browser tests covered the supervised audit sequence, local scene assets, 100 roof/API comparisons, camera and reload, failure and retry, narrow touch layout, stale route recovery, responsive dock, interrupted pilot and ground truth, optimizer review and comparison, E5 revision and actual routes, offline E2, pause and modification, and playback, layers and history. Assertions in existing specs were retained.

## Independent demonstration

```powershell
# Terminal A, after building
.\backend\.venv\Scripts\python.exe scripts/present.py
# Terminal B on the prepared machine
node scripts/verify-presentation.cjs
```

This optional walkthrough creates new **practice** records under `experiments/outputs/presentation` and refreshes screenshot files. Save any existing captures first. It needs the private checkpoint and a running keyless port 8090. The check exits if a provider key is available. No automated research approvals occur.

1. **Recorded Groq.** Compared the imported `132d4aec92634ac7b16e63983224b56c` run, 53 events, two candidates, two decisions and two day results row for row to the SQLite backup. All 17 historical call events were live and uncached across six roles. Seventeen role messages, two revision requests and three validator results survived. Checked pause, seek, stage changes and the archived receipt. The current mock city remained on Day 0 with zero POSTs during playback. The keyboard check reached event 19/19 on Day 1 and 34/34 on Day 2. Day 2 retained the Revise outcome, 4,216 L short, PKR 237.32 spending and zero residual. No Day 3.
2. **Practice city.** E5 Combined, seed 42, Mock, 12 requests, two allowed revisions. Run `817458906c4742649ca279eeaae79f35` produced 63 events. Reviewed before execution. FEASIBLE, 71 transfers, six tanker trips carrying 673 L, 2,394 L community withdrawal, 25,450 L demand, 811 L unmet across 11 homes and PKR 158.59 spending. Every account residual and the system residual were zero. Demonstrated a short household, committed analytics and history.
3. **Practice lab.** E1–E6, Moderate, seed 42, one day, Engineering primary, mock where applicable. All six observations accepted by the declared projection policy. The 15-case screen produced 45/45 passes. The stored two-day feasibility comparison exported 12 rows, with all seven payload digests verified. The formal package remained separate.
4. **Graphics.** Core i7-1355U, Windows, Chrome without forced software rendering. Laptop rendering during a four-second automatic orbit at 1440 × 900 yielded 52.25 browser animation callbacks/s. This single scheduling sample does not measure presented GPU frames. Lower canvas resolution is optional. All seven workspaces were also inspected at 1366 × 768 and 390 × 844. Internal tables and navigation may scroll.

## Evidence

| View | Desktop | Laptop | Narrow |
|---|---|---|---|
| Command center | [City](phase9/city.png) · [Zone](phase9/zone.png) · [Golden hour](phase9/evening.png) | [1366](phase9/1366-city.png) | [390](phase9/390-city.png) |
| Configuration | [Run settings](phase9/configuration.png) | [1366](phase9/1366-configuration.png) | [390](phase9/390-configuration.png) |
| AI operations | [Mock](phase9/agents.png) · [Recorded Groq](phase9/recording.png) · [Timeline](phase9/timeline.png) | [1366](phase9/1366-agents.png) | [390](phase9/390-agents.png) |
| Approval center | [Review](phase9/supervisor.png) · [Proposed](phase9/proposal.png) | [1366](phase9/1366-supervisor.png) | [390](phase9/390-supervisor.png) |
| Outcomes | [Routes](phase9/distribution.png) · [Household](phase9/household.png) · [Analytics](phase9/analytics.png) | [1366](phase9/1366-overview.png) | [390](phase9/390-overview.png) |
| Audit trail | [History](phase9/history.png) | [1366](phase9/1366-history.png) | [390](phase9/390-history.png) |
| Research lab | [Design](phase9/lab.png) · [Comparison](phase9/comparison.png) · [Ledger](phase9/ledger.png) · [Fixtures](phase9/cases.png) | [1366](phase9/1366-lab.png) | [390](phase9/390-lab.png) |

The additional local screenshot, `docs/phase9/receipt.png`, contains the original reviewer wording and stays local. The private verification log is `tmp/phase9-verify.log`. The Word layout proof is `tmp/phase9-manual.pdf`.

## Failures, warnings and limits

- The first rehearsal used Moderate. No tanker trip was needed on that day and the nonempty-route assertion failed. The retained practice run is valid. The classroom walkthrough now uses Combined for the route demonstration. The route assertion, scenario definitions and research design remain intact.
- A strict accessible-name locator timed out on the scenario control. Reused the existing browser suite's Scenario label selector. The final full walkthrough passed.
- Vite reported the large Explorer bundle (1,056.77 kB, 287.03 kB gzip) and two Lucide module directive warnings. Windows logged one connection reset callback (10054) during browser teardown or disconnect. No browser test failed. The exact cause of that callback remains unconfirmed.
- No real-time inference, formal collection, behavioral evaluation, accessibility certification or comparison on other hardware was attempted.

## Research integrity

The [private checkpoint manifest](research-resumption.md) matched all 62 file digests. Both copies of each of the eight databases passed integrity checks and matched by ordered logical row digests. The working UWI-F01 non-database files matched their backups. The ZIP hash remained `5c2b7105725805b9266dc4ce152e998c86c2d50c90afec1a1ea406243048f7c0` and all 38 embedded payload hashes passed. The read-only controller signature check passed. Exploratory positions remain accepted, accepted and review, with exactly two review keys. No controller advancement, preparation, repackaging or live request was used.
