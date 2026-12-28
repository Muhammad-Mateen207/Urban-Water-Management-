# UWI-F01 · Engineering results · 27–28 December 2026

**Collection suspended by owner on 28 December 2026.** Phase 8 software and offline engineering are complete. Formal live collection and behavioral evaluation are postponed. E1 seed 201 Days 1 and 2 were human-approved. Day 3 is pending review. No formal inference was attempted. Historical counts below describe the initial freeze. See [checkpoint and resumption](research-resumption.md).

**Complete offline grid. No formal live observations.** Synthetic city, 100 households per trajectory. E1, E2 and E6 are offline controls. Every E3, E4 and E5 result in this section is from scripted mock roles. The genuine feasibility results further down use different seeds, horizon and supervision. They are excluded.

[Protocol](phase8-protocol.md) · [Audit](phase8-audit.md) · [Archive hashes](phase8/formal/index.json) · [180 paired summaries](phase8/formal/contrasts.csv) · [Runtime and solver counts](phase8/formal/diagnostics.csv)

## Primary evidence

Each scenario has ten complete matched seeds, 101–110. Mean daily unmet essential demand in litres is shown below. The final two columns give paired E5 minus E6 means ± sample SD. The burden difference uses percentage points of aggregate daily household income. Lower is preferable for both primary outcomes. Comparisons are descriptive.

| Scenario | E1 | E2 | E3 mock | E4 mock | E5 mock | E6 | Δ L/day | Δ burden pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal | 14,613.8 | 5,297.9 | 2,108.3 | 6,663.9 | 6,663.9 | 2,108.3 | +4,555.5 ± 779.7 | −0.00142 ± 0.00950 |
| Moderate | 14,613.8 | 6,647.2 | 5,654.6 | 6,668.2 | 6,668.2 | 5,654.6 | +1,013.6 ± 528.7 | −0.00264 ± 0.00663 |
| Severe | 15,199.9 | 11,214.4 | 10,370.8 | 10,351.6 | 10,351.6 | 10,370.8 | −19.2 ± 175.5 | −0.00302 ± 0.00848 |
| Price shock | 14,613.8 | 5,297.9 | 2,152.8 | 6,639.3 | 6,639.3 | 2,152.8 | +4,486.5 ± 755.5 | +0.00324 ± 0.01354 |
| Shared storage | 14,613.8 | 5,259.9 | 2,145.2 | 6,617.0 | 6,617.0 | 2,145.2 | +4,471.8 ± 528.9 | +0.00010 ± 0.00648 |
| Combined | 15,199.9 | 12,378.3 | 11,591.7 | 11,581.5 | 11,581.5 | 11,591.7 | −10.2 ± 34.2 | +0.00766 ± 0.01042 |

![Mean shortage and seed dispersion](phase8/formal/unmet.svg)

![Mean spending burden and seed dispersion](phase8/formal/burden.svg)

In moderate shortage, mock E5 spent a smaller share of income while leaving about 1,014 L more unmet per day than E6. The corresponding mean per-capita consumption Gini was 0.1702 versus 0.1157. In severe shortage the small mean access advantage coexisted with higher inequality (0.2605 versus 0.2472). In the combined crisis, mock E5 had a slightly smaller mean gap but a higher burden. Low spending can also indicate lack of access. No general ranking or genuine model capability follows.

### Where the differences came from

- The 75 L municipal E1 policy was unchanged. Compared with normal, exactly 6/70 daily schedules changed in each of severe and combined and zero in the other three scenarios. The E2 price shock raised mean burden from 0.06752% to 0.07328% with unchanged mean unmet demand. Calendar and stock constraints matter even for non-adaptive rules.
- Across the ten populations, 3–15 homes per seed had capacity below one day's requirement. The structural lower bound on unmet demand ranged from 200 to 1,250 L/day and averaged 650 L/day. Compute this as the sum of positive demand minus capacity gaps. Every household satisfied that lower bound. The reported shortage includes it.
- The E3 and E6 policy objects matched on 420/420 days. Full projections and schedules matched on 419. The exception was combined seed 107 Day 6, affected by a timing anomaly. E4 and E5 had equal final policy objects on 420/420 days, with 415 equal schedules and projections. In the combined block schedules differed on seed 101 Day 7, seed 102 Days 4 and 6, and seed 107 Days 6 and 7.
- All 420 E5 days ended with a mock Revise after two revisions. In 417 the same plan ID appeared in every round. The three exceptions were severe seed 102 Day 6 and combined seed 101 Day 7 and seed 102 Day 6. Solves there ran close to their wall guard. A changed incumbent alone cannot demonstrate successful feedback. The primary model can enforce verified municipal caps, price ceilings, dispatch, slots and reserves. Priority and affordability flags alone are advisory. The result supports measuring unchanged policies and schedules separately from message counts.
- All 7,980 mock calls were valid. No missing projection, provider failure, invalid proposal, fallback or manual approval. Live token use, cost and latency are inapplicable. E5 needed 1,260 solver invocations versus 420 each in E3, E4 and E6. Median workflow times were 6,351 ms for E5, 2,262 for E4, 336 for E3 and 273 for E6. Median time outside solver-reported intervals was 279, 124, 113 and 69 ms respectively. These include preparation, validation and instrumentation. Mock time cannot predict live inference time.
- All 868 OPTIMAL and 1,652 FEASIBLE primary solves retained their status and bounds. A configured wall guard is distinct from elapsed time. Seven reported more than 10 seconds, four by under a millisecond. Combined seed 107 had 1,017.214 s for E3 Day 6, 908.780 s for E4 Day 6 and 22,828.682 s for E4 Day 7. Each returned FEASIBLE. The host clock gaps are consistent with suspension or scheduling delays, but the cause is unconfirmed. The monitoring connection timed out during collection and the same worker continued. No values were discarded or replaced. Raw mean E4 workflow time of 59.6 s is especially affected. See the local overruns table.

### Sensitivity and repeatability

Both separate 72-cell variants used seed 101 across six scenarios, E3–E6, days 1–3. Each generated 108 primary solves including revisions. In each, 80 rounds lacked a certified optimum. Equity-common then had 24 non-improvements and four strict score gains. Equity-roles had 20 rounds without eligible signals, four non-improvements and four strict gains. Including tie solves, common recorded 56 OPTIMAL and 80 FEASIBLE, roles 36 OPTIMAL and 80 FEASIBLE.

In both variants, exactly 2/72 final projections changed from the corresponding primary prefix. These were the same combined-crisis Day 2 E4 and E5 observations. Four successful tie decisions represent one E4 solve plus three E5 solves. Both variants used the same Lower priority and concern. They provide no independent evidence of a role advantage. Lower-group consumption counted toward half-need increased from 3,800 to 3,850 L. Yet actual Lower consumption fell from 6,777 to 6,722 L and spending rose from 5,995 to 6,902 paisa. Lower coverage fell 0.714 percentage points and burden rose 0.01805 points. Middle shortage fell 72 L and Higher shortage rose 17 L. Citywide shortage and spending stayed constant while Gini rose from 0.08854 to 0.08955. The soft score is a poor substitute for measuring group welfare directly. The original comparison remains intact.

All 42 independent moderate seed 101 replication plans, transfer schedules and projected outcomes matched the originals exactly. The repeat produced 20 OPTIMAL and 22 FEASIBLE solves. The check covers this one seed and scenario. It cannot resolve the combined-block timing sensitivity.

### Integrity, provenance and access

- Match `87003fcb948e17184e26d1065ac79b9479374da18ffba10669c285331cc3a436` binds the six primary batches. Each frozen source identifies the engine, profiles, exact opening and calendar. The analysis includes 360 run means, 900 individual seed contrasts and 180 scenario-contrast-outcome summaries, with reverse-sign checks against native pair tables.
- All nine simulation archives were checked against SQLite. All 2,706 system and 286,836 account balances, 270,600 household-day records, budgets, schedules, continuity and primary means passed. Eleven source archives including the matched comparison and truth-v1 hold 2,889 checksummed payloads. The local `experiments/outputs/UWI-F01/UWI-F01.zip` contains the sources, comparisons, charts, code, registration and reports. The public hash index separates native local bytes from LF-normalized public summaries. Source ZIPs retain native CSVs, raw attempt JSON, supervision records, messages, provider and solver diagnostics. Empty failure tables indicate zero failures here.
- Truth-v1 passed 45/45 mock and guard checks across five standard, five boundary and five adversarial cases in E3–E5. The new screen was exercised offline for six case-mode combinations. Invalid structured output and simulated quota refusal were tested separately. No actual live response or qualitative rating was collected.
- The exploratory design SHA-256 is `b60f0d0f1f778c4e319388108f38ce8d4b98d60f20331e3a191c62db6a64ffc1`. The exploratory database has 18 queued trajectories, 0/54 observed days and zero decisions. The first window would cover seed 201 in E1, E3, E2 and E4 with a 72-call maximum. No provider request or plan approval is pending. Confirm Free status and quota separately before proceeding.

### Verification commands

Executed from the Windows repository root. These are the recorded steps, not instructions to repeat a completed run. The worker and tests had no Groq key. Read-only SQLite checks, Git status and file hashes were also used. The original freeze was performed once at the pinned simulator revision. Keep the frozen files in place.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:GOMAXPROCS="2"
$env:RAYON_NUM_THREADS="2"
$env:GROQ_API_KEY=$null
.\backend\.venv\Scripts\python.exe -X utf8 scripts/campaign.py freeze
.\backend\.venv\Scripts\python.exe -X utf8 scripts/campaign.py offline
.\backend\.venv\Scripts\python.exe -X utf8 -u scripts/campaign_results.py
.\backend\.venv\Scripts\python.exe -m pytest -q tests/test_campaign.py
.\backend\.venv\Scripts\python.exe -X utf8 scripts/fieldwork.py prepare
$env:UWI_NATIVE_GPU="1"
pwsh -NoProfile -File .\scripts\verify.ps1
.\backend\.venv\Scripts\python.exe -X utf8 scripts/package_campaign.py
```

The nine targeted campaign tests passed. Full locked dependency checks passed. Pytest completed 142 tests in 65.06 s. npm dependency inspection, TypeScript and the production build passed. Playwright passed 14/14 in one 3.2-minute native Chrome run. The Windows test server reported two connection reset callbacks (10054). No browser assertion failed. The local regression log is `tmp/formal-regression.log`. No new live, quota, grading or operational command ran.

---

## Earlier development and feasibility evidence

# Phase 8 refinement verification · 27 December 2026

**The authorized feasibility check ended at Day 2.** One 100-household moderate-shortage block, seed 42, six modes and twelve validated research days. Four disjoint batches were frozen as comparison `51b4f57f14308c9815bc53aa51fba802582f530c54751d09126bfa14313434db`. Six human decisions applied only to E3–E5. E1, E2 and E6 used evaluation-only projections. No formal collection, live ground-truth campaign, further city days or Phase 9 work.

[Feasibility records and timings](phase8/refinement/feasibility.json) · [Archive index](phase8/refinement/archive-checks.json) · [Solver outcomes](phase8/refinement/solver-grid.json) · [Decision gates](phase8-audit.md)

## Measured results

| Arm | Source | Day 1 unmet L | Day 2 unmet L | Mean unmet L/day | Mean PKR/day | Mean burden % | Mean access Gini |
|---|---|---:|---:|---:|---:|---:|---:|
| E1 | Offline | 4,328 | 11,896 | 8,112 | 41.035 | 0.01185 | 0.20940 |
| E2 | Offline | 750 | 2,868 | 1,809 | 155.225 | 0.04483 | 0.04784 |
| E3 | Groq | 750 | 750 | 750 | 114.655 | 0.03311 | 0.01831 |
| E4 | Groq | 1,479 | 5,484 | 3,481.5 | 160.440 | 0.04634 | 0.08842 |
| E5 | Groq | 750 | 5,555 | 3,152.5 | 151.780 | 0.04384 | 0.08010 |
| E6 | Offline optimizer | 750 | 750 | 750 | 114.655 | 0.03311 | 0.01831 |

Each day required 25,450 L. All six modes had identical day-one opening stocks, environment fingerprint and exogenous calendar. Each mode carried its own closing stocks. Independent archive checks verified all 1,272 account-days, 12 system balances, budgets and schedules. Full E3 and E6 projections were equal on each day. These results do not support a general ranking. Each of 30 primary-outcome contrasts has one independent pair, no sample SD, confidence interval or standardized effect. This includes imperfect human-review matching between live and offline modes.

![Frozen comparison of six modes](phase8/refinement/1440-feasibility.png)

### Genuine provider accounting

| Arm | Valid / attempts | Prompt | Completion | Provider total s | Revisions | OPTIMAL / FEASIBLE | Workflow s |
|---|---:|---:|---:|---:|---:|---:|---:|
| E3 | 2/2 | 3,641 | 448 | 1.412 | 0 | 2 / 0 | 1.865 |
| E4 | 12/12 | 22,122 | 2,320 | 9.375 | 0 | 1 / 1 | 358.685 |
| E5 | 18/18 | 36,190 | 3,396 | 14.244 | 2 | 1 / 3 | 577.837 |
| Total | 32/32 | 61,953 | 6,164 | 25.032 | 2 | 4 / 4 | 938.386 |

The owner confirmed Free access for the configured organization. The server used openai/gpt-oss-20b, prompt phase7.5-role-v2, temperature 0.2, a 1,200 completion-token cap per call and existing 35 s pacing. All 32 calls were recorded as live, uncached and valid. Their total 68,117 tokens came from provider usage records. Median response 807.91 ms, nearest-rank p95 967.27 ms. No provider failures, fallback candidates, rejected days or missing observations. The provider did not supply billed dollar costs. No alternate service, billing change or paid usage was authorized. Workflow compute includes pacing and solver work. Human waits are separate.

### Human review and interruption recovery

The application kept six distinct decision keys and bound each decision to the stored plan, review and version. The first three approvals admitted Day 1 only and allowed Day 2 proposals. E3 Day 2 was already accepted when work resumed. No previously completed inference or approval was repeated. After recovery, E4 and E5 still awaited separate decisions. The owner explicitly overrode both Revise verdicts as R-001 for feasibility despite unmet need and equity concerns. The admission endpoint recomputed each projection before accepting it. Finalization checked that both scheduled days had decisions before closing the batches. There was no third day.

| Mode and day | Plan ID | Critic history | Decision | Submission to decision, s |
|---|---|---|---|---:|
| E3 D1 | 4f251cdb3b9b4235f2550e71 | No critic | Approve | 324.742 |
| E3 D2 | a1f4ee975f2110d0299fec70 | No critic | Approve | 207.397 |
| E4 D1 | 498efd7b14a37ee5b45f6ef4 | Pass | Approve | 144.264 |
| E4 D2 | 3352b14d3c21e173a16fe063 | Revise, no feedback round | Override and approve | 12,461.912 |
| E5 D1 | 534825780d649ed17a3a97ee | Pass | Approve | 332.416 |
| E5 D2 | d93b467d89f53756b72ee5f0 | Revise × 3, two revisions exhausted | Override and approve | 12,644.609 |

The final two reviews were pending during the interruption. Their waiting windows overlap. The recorded sum 26,115.340 s cannot be interpreted as active human work. The four other waits averaged 252.205 s, also including unrelated work. Exact decision times, reasons, plan and review identifiers, original criticism and public negotiation events remain in the local source archives.

E4 Day 2 at review `34d005fbb3d141018350b0c7e8d53778` was FEASIBLE with 40 homes short, PKR 221.97 spent and 0.16258% lower-income burden. E5 Day 2 at review `155d82b49450424397dd1ee79a5aef22` was FEASIBLE with 37 homes short, PKR 216.29 spent and 0.18124% lower-income burden. All three E5 proposals had the same ID and zero residual. Neither final incumbent was proven optimal. Human acceptance does not resolve the equity concerns.

## Solver and equity diagnostics

[Engineering inputs](../experiments/configs/phase8-six-scenarios.json) · [All solver records](phase8/refinement/solver-grid.json). Seed 42, two days, all six scenarios and six modes, separate from live feasibility. All 72 arm-days were valid. E3–E5 made 228 mock calls. No genuine inference was used in this grid. The single-worker CP-SAT setting was version 9.15.6755, search seed 1, deterministic limit 0.30 and 10 s guard. Observed median solve 0.055 s and maximum 2.557 s. The grid took 44.99 s of summed attempt compute.

| Scenario | OPTIMAL | FEASIBLE | UNKNOWN | INFEASIBLE | MODEL_INVALID |
|---|---:|---:|---:|---:|---:|
| Normal | 8 | 4 | 0 | 0 | 0 |
| Moderate | 8 | 4 | 0 | 0 | 0 |
| Severe | 8 | 4 | 0 | 0 | 0 |
| Price shock | 8 | 4 | 0 | 0 | 0 |
| Storage | 8 | 4 | 0 | 0 | 0 |
| Combined | 4 | 8 | 0 | 0 | 0 |
| Total | 44 | 28 | 0 | 0 | 0 |

Counts include revisions. The two rule arms have no solver call. No unsuccessful observation was retried or dropped. This short run cannot rule out future UNKNOWN outcomes. All 7,632 account-day balances and 72 system balances closed. In every scenario E6 left 750 L unmet per day. Five homes needed 350 L and five needed 400 L with 300 L capacity each. The structural floor is 5 × 50 + 5 × 100 = 750 L. The calendars still differed. The combined-crisis Day 2 E6 cost was PKR 170.48 against PKR 163.07 in the moderate scenario.

**[One-litre sensitivity check](phase8/refinement/tie-break.json).** Two homes with equal 4 L demands, 1 paisa each and one 1-paisa municipal litre. The other homes opened fully stocked. HH-001 was Lower and HH-002 Middle. The unchanged primary optimum allocated the litre to HH-002. Lower priority moved it to HH-001. Middle priority preserved the incumbent. A concern for Middle moved the charge to HH-001, while a concern for Lower kept it at HH-002. Neutral recommendations made no change. All variants cost 1 paisa, left 7 L unmet and conserved water. This isolated arithmetic probe used the optimizer default wall guard and 0.30 work. The full-size grid used the frozen 10 s guard. Separate role-based mock tests verified signal provenance and no-op behavior. Redistribution alone cannot prove welfare improvement.

## Regression, evidence and commands

- The targeted laboratory tests passed 14/14 in 15.30 s. The first complete verifier passed 133 backend tests, typecheck and build, then 13 browser tests passed and one new control test timed out locating the nested Policy label. The exact named combobox locator replaced that selector. No assertion was removed.
- The final uninterrupted verifier passed offline dependency checks, all **133 backend tests in 80.33 s**, npm dependency checks, TypeScript, production build in 1.30 s and **14/14 Playwright tests in 3.6 minutes**. It finished while the session was interrupted. The logs were recovered without rerunning experiments. Existing bundle/directive and terminal color warnings and two Windows connection reset callbacks were nonfatal.
- The 45 original mock and guard checks remained green. The new browser test exercised E6, frozen feasibility inputs, reviewer fields, separate E1 and E6 decisions in an isolated test laboratory, disjoint matching and archive download. Test records are excluded from researcher evidence.
- The offline ZIP verifier checked each source, recalculated demand and spending burden, checked stock continuity, conservation, schedules and seed means. All 181 payloads across five source archives and one frozen comparison passed SHA-256 verification. The raw JSON attempts matched SQLite. The frozen result matched the stored comparison. Source manifests record Git base fa1261f and application hash f5f2410f507cee07eb835768b708c471c4d662105bd7d6388def03bdc6e56213. Source ZIPs retain Free confirmation. Derived comparisons carry no reusable approval to call a provider.

Commands used during verification, from the repository root on Windows, included the following. The ZIP commands below read saved data only.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:GOMAXPROCS="2"
$env:RAYON_NUM_THREADS="2"
$env:UWI_NATIVE_GPU="1"
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests/test_laboratory.py --tb=short
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
pwsh -NoProfile -File .\scripts\verify.ps1
node tmp/phase8-v2-visual.cjs
node tmp/matched-visual.cjs
$index = Get-Content docs/phase8/refinement/archive-checks.json -Raw | ConvertFrom-Json
foreach ($entry in $index | Where-Object { $_.id.Length -eq 32 }) {
    .\backend\.venv\Scripts\python.exe scripts/verify_pilot.py (Join-Path experiments/outputs/lab-v1 $entry.archive)
}
git diff --check
```

Local capture helpers, raw logs, SQLite and ZIPs stay on the workstation. Prior evidence remains unchanged. Do not rerun a live batch to inspect it. Open Match batches and select the saved comparison beginning 51b4f57f.

### Actual desktop captures

| Desktop | Design | Six-scenario engineering results |
|---|---|---|
| 1366 × 768 | [Design](phase8/refinement/1366-design.png) | [Combined crisis](phase8/refinement/1366-comparison.png) |
| 1440 × 900 | [Design](phase8/refinement/1440-design.png) | [Combined crisis](phase8/refinement/1440-comparison.png) |
| 1920 × 1080 | [Design](phase8/refinement/1920-design.png) | [Combined crisis](phase8/refinement/1920-comparison.png) |

[E6 ledger](phase8/refinement/1440-control.png) · [E5 before the owner override](phase8/refinement/1440-e5-review.png) · [A5 mock result](phase8/refinement/1440-truth.png) · [Four matched sources](phase8/refinement/1440-batches.png) · [Live and offline comparison](phase8/refinement/1440-feasibility.png). No page errors or horizontal workspace overflow were observed. The design form shows a draft sensitivity choice, separate from the selected saved primary batch.

---

## Historical pilot-v1 verification · 27 December 2026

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
