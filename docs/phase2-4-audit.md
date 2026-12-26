# Phase 2–4 technical audit

## Decision and scope

**CONDITIONALLY READY.** Phase 2's daily numerical engine and Phase 3's E1/E2 offline baselines passed the tested conservation, repeatability and matched-condition checks. Phase 4's CP-SAT allocation and separate validator passed the tested feasibility checks. Its policy controls and objective coverage are narrower than the full research specification; see the partial rows and open items below. This is an offline verification cohort on synthetic inputs, not evidence that an AI system improves distribution. No Phase 5 provider or agent workflow was run.

The audit reviewed `AGENTS.md`, the blueprint, and all three locally supplied research/course documents before changes. The private originals remain outside Git. Current user decisions name the fictional map Coastal City and its zones E-9, F-11 and I-8.

## Requirement verification matrix

`PASS` means exercised by the cited tests or cohort, `PARTIAL` means an implemented slice has a documented gap, and `FAIL` means an expected check failed. Code locations are repository-relative.

| Requirement | Status | Code location | Verification method and observed result |
| --- | --- | --- | --- |
| 100 persistent, varied households in three zones | PASS | `backend/app/simulation/city.py:16`, `:57` | API/browser tests selected all 100 unique IDs; cohort used 34/33/33 in every seed with varied profiles. |
| Essential demand, inventory, consumption, unmet demand and household finance | PASS | `backend/app/simulation/daily.py:60`, `:107` | Hand-worked, zero-stock, full-storage and budget tests; 36 seven-day runs had no negative or unbalanced account. |
| Municipal supply, shortage, pipe capacity and service area | PASS | `backend/app/simulation/daily.py:23`, `:107` | Outage and capacity tests plus six matched scenario families; actual admitted external inflow and outgoing transfers appear in ledgers. |
| Tanker price, stock, slots, vehicle capacity, route and operating cost | PASS | `backend/app/domain/water.py:13`, `backend/app/simulation/daily.py:107` | Slot, range, budget and route tests; tanker deliveries occur in E2 cohort, and source transactions balance. |
| Community capacity, reserve, refill and no double count | PASS | `backend/app/simulation/daily.py:107` | Refill/withdrawal tests and source/system residual checks; internal refill cancels at system level. |
| One-day ticks, multi-day replay and independent seeds/scenarios | PASS | `backend/app/simulation/daily.py:23`, `:83` | 36 runs × 7 days; matched E1/E2 event calendars. State now has a context fingerprint; cross-seed/scenario states are rejected. |
| Source, household and system conservation | PASS | `backend/app/simulation/daily.py:44`, `:107` | 252 executed baseline days, each with 106 zero-residual account ledgers and zero system residual. |
| E1 explicit fixed conventional rule | PASS | `backend/app/policies/baselines.py:100` | Tested 75 L municipal quota in ID order and feasible transfer execution, without inference. |
| E1 configurable priority variants | PARTIAL | `backend/app/policies/baselines.py:100` | The declared ID-order priority is deterministic and tested, but quota and order are code-defined rather than run-configurable. This pilot verifies the declared fixed policy only. |
| E2 distinct stakeholder behaviours | PASS | `backend/app/policies/baselines.py:109` | Household shortage/budget, public supply, tanker and storage rules tested; schedule and outcomes differ from E1. No inference. |
| Matched comparisons in six scenario families | PASS | `scripts/audit_phase2_4.py` | Three seeds, two arms, seven days per scenario; equal initial profiles/settings and identical daily external-event calendars per paired run. |
| Seven research metric families and zero denominators | PASS | `backend/app/research/metrics.py:8`, `:50` | Unit tests and raw outcomes: unmet, expenditure, affordability, per-person access inequality, tanker, community, physical loss and exact balance. Undefined ratios return null. |
| Metric interpretation for operational efficiency | PARTIAL | `backend/app/research/metrics.py:90` | Tanker delivery efficiency is usable litres / dispatched litres. It does not measure timeliness or economic efficiency; capacity use is reported separately. |
| Raw baseline retrieval/export | PASS | `backend/app/research/baseline_replay.py`, `scripts/audit_phase2_4.py` | CLI JSON and 36 local raw run files, plus committed per-run CSV summaries. |
| Real OR-Tools CP-SAT and household-level decisions | PASS | `backend/app/optimization/allocation.py:54` | Small hand-solvable cases, full-city optimizer, infeasible and forced-time-limit cases; 18 cohort solves reported `OPTIMAL`, each with a plan. |
| Hard physical/financial/eligibility constraints | PASS | `backend/app/optimization/allocation.py:54`, `backend/app/validation/plan.py:27` | Budget, storage, source reserve/withdrawal, pipe, route, trip and no-negative tests. All 18 cohort plans independently passed review with zero projected residual. |
| Configured public allocation policy | PARTIAL | `backend/app/optimization/allocation.py:14` | Policy can set minimum consumption and tanker/community permission. It cannot yet encode zone quotas, group priority or other negotiated government safeguards. |
| Objective priorities: essential access, fairness and affordability | PASS | `backend/app/optimization/allocation.py:156` | Lexicographic-style bounded integer weights prioritize total essential consumption, then first-half access, then household expenditure; tiny fixture confirms the second priority. |
| Objective coverage: tanker, storage and physical loss | PARTIAL | `backend/app/optimization/allocation.py:156` | Feasible use follows essential-access and cost objectives. No separate tanker utilization or storage-use objective. Optimizer creates loss-free transfers, so loss minimization is implicit for its candidates; the simulator and validator support explicit loss. |
| Independent validation and fabricated/stale plan rejection | PASS | `backend/app/validation/plan.py:27` | Validator recomputes stocks, constraints and conservation; tests reject unknown IDs, capacity/budget/route errors, changed opening state and altered plan IDs. |
| Solver failure, missing resources and malformed input | PASS | `backend/app/optimization/allocation.py:54`, `backend/tests/unit/test_optimizer.py` | Tests exercised `OPTIMAL`, `INFEASIBLE`, `UNKNOWN` timeout, zero supplies/budgets, foreign state and malformed opening balances. The zero-delivery fallback has an explicit label. |
| Invalid plan prevented from live commit | PARTIAL | `backend/app/validation/plan.py:27` | Plans and reviews are projections; no live commit endpoint or approval transaction exists yet. Exactly-once approval belongs to Phase 6 and is not claimed here. |
| Current 3D UI and server data contract | PASS | `frontend/src/city`, `frontend/tests/city.spec.ts` | Five Chrome tests passed: all 100 roofs mapped to FastAPI records, selection, camera, zone focus, reload, offline recovery and touch layouts. |
| Day results and allocation shown in city | PARTIAL | `frontend/src/main.tsx:23` | City displays the backend's synthetic Day 0 snapshot. It now explicitly labels daily results and plans as offline-only. Live day controls and execution views are later-phase work. |

## Executed tests and commands

All commands ran from the Windows repository root using the committed locks and locally installed packages. The final suite contains **75 distinct tests: 70 Python and 5 Chrome, 75 passed, 0 failed, 0 skipped**. The earlier 67-Python run is a pre-fix run of the same suite and is not added to that total. No test was disabled.

| Command | Result |
| --- | --- |
| `pwsh -NoProfile -File .\scripts\verify.ps1` | Offline lock/install checks passed; 67 Python tests passed; `npm ls --depth=0`, TypeScript typecheck and Vite production build passed; 5 Chrome E2E tests passed in 2.1 minutes. |
| `.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests` | Final run after malformed-state regression: **70 passed in 27.80 seconds**, zero failed/skipped. The restricted runner hung on the first FastAPI TestClient case; the completed run used the approved localhost-capable runner. |
| `.\backend\.venv\Scripts\python.exe scripts\audit_phase2_4.py` | 36 seven-day baseline runs and 18 one-day optimizer reviews completed. Final code-hash manifest refreshed after the optimizer fix. |

The browser build emitted warnings for a large lazy-loaded city chunk and third-party Lucide module directives. It exited successfully. Software WebGL tests do not measure presentation-device frame rates. No paid API or live provider request was made.

## Observed offline cohort

All runs used the same synthetic 100-household generator, resource settings in `backend/app/domain/water.py`, seeds **17, 42, 99**, and a **seven-day** horizon. E1 and E2 received matched initial conditions and exogenous daily events for each seed/scenario pair. Values below are the mean of three run-level seven-day totals; expenditure is in **paisa**, water in **litres**. The three-seed sample is descriptive pilot evidence and is too small for a paper superiority claim. Per-run values are in [baseline CSV](audit-phase2-4-baselines.csv). Raw household/day, transfers, ledgers and metrics are in ignored local `experiments/outputs/phase2-4-audit/` JSON, with settings, code/lock hashes and run metadata in its manifest.

| Scenario | E1 unmet L | E2 unmet L | E1 spent paisa | E2 spent paisa | E2 tanker L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal | 105,069 | 35,771.7 | 43,058.3 | 173,838.3 | 5,064.3 |
| Moderate shortage | 105,069 | 45,487.3 | 43,058.3 | 153,534.3 | 4,674.3 |
| Severe shortage | 105,069 | 74,743.7 | 43,058.3 | 115,837.7 | 4,853.7 |
| Tanker price increase | 105,069 | 35,771.7 | 43,058.3 | 189,031.3 | 5,064.3 |
| Storage intervention | 105,069 | 35,771.7 | 43,058.3 | 173,838.3 | 5,064.3 |
| Combined crisis | 105,069 | 82,293 | 43,058.3 | 120,771 | 5,393.7 |

E1's fixed daily quota produced identical outcomes across scenario labels in this cohort, given these available stocks and event draws. The storage intervention changes the refill allowance but did not change the displayed E2 totals over these seeds/horizon. Those observations expose limited sensitivity of this pilot, rather than demonstrating that the scenario has no effect in general. All 36 baseline runs had zero physical transit loss because these policies scheduled none; loss handling is covered by the numerical fixture and tests. Expenditure and shortage move in different directions, so neither arm should be declared universally better.

The [optimizer CSV](audit-phase2-4-optimizer.csv) records all 18 Day 0 reviews. **18/18 `OPTIMAL`; 18/18 validator-feasible; 18/18 zero system residual.** Solves took 0.1196723–0.1786355 seconds (mean 0.1487066 seconds) on this host, with 47–52 scheduled transfers. These timings are pilot wall times, not deployment benchmarks. Infeasible and timeout statuses were tested with separate controlled fixtures; none appeared in this cohort.

## Defects corrected

1. **Cross-run state acceptance.** State previously contained only day and stocks, allowing an equal-ID state from another seed/scenario to be used. Added an environment context fingerprint and checks in the daily transition, optimizer and reviewer. Added cross-context regression tests. A test fixture that intentionally crossed environments was corrected to use its own opening state.
2. **Same-day stale plan acceptance.** Plan identity previously covered run/day/transfers but not the opening balance. Added `expected_state_hash` to the plan and ID, and reviewer verification against the supplied state. Regression confirms stock changes reject an otherwise valid plan.
3. **Malformed optimizer openings.** The solver checked account IDs but not negative, over-capacity or non-integer opening values. It now rejects them before model construction, with three parameterized regression cases.
4. **Unclear city status.** The guide described a Phase 1 preview without saying that daily allocations remained offline. It now explicitly identifies Day 0 and the absence of executed deliveries; Chrome verifies the text.

## Outstanding scope and limitations

- Government policy preferences are only partially expressible by `Policy`; extend bounded safeguards when integrating proposals, and test their effect before research experiments.
- Tanker capacity and community storage efficiency are measured but not separately optimized. Physical loss is modeled in execution, while the current optimizer emits zero-loss transfers. Document these objective choices in any comparison.
- No live AI roles, orchestration, supervisor approval, atomic commit, persistent experiment lab or delivery animation exists in this phase set. The city remains read-only Day 0; a validated candidate is not an executed allocation.
- The three-seed, seven-day audit is a verification pilot. It lacks the planned E3/E4/E5 arms, 15 ground-truth cases and frozen full research protocol. Keep its results separate from final paper tables.
- Full raw audit JSON is local and ignored by Git; the committed CSVs retain per-run summaries. Back up raw files separately before cleaning the workspace.

**Next gate:** user verification of this audit. Do not start Phase 5 automatically.
