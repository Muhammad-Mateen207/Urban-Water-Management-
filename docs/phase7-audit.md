# Phase 7 implementation audit

**Decision: CONDITIONALLY READY for Phase 8 planning, not ready for final research experiments.** The integrated city, supervised mock/offline pathways and conservation checks passed. A complete genuine-live, multi-day E5 workflow did not pass, and some visual and policy requirements remain partial. This audit did not implement Phase 8.

This review used `AGENTS.md`, the finalized blueprint, all three **local private** course documents, [the Phase 2–4 audit](phase2-4-audit.md), the Phase 7 readiness report in the project conversation, and [the Phase 7 implementation record](phase7-verification.md). The private originals and extracted working text remain ignored locally. The observations below concern a synthetic fictional city; test-only automated approvals are not human reviews or paper results.

## Requirement results

`PASS` means an executed test or API/browser observation supports the claim. `PARTIAL` marks a working portion with a specified gap. `FAIL` means an exercised expected outcome failed. Locations are repository-relative.

| Requirement | Status | Evidence and location |
| --- | --- | --- |
| All 100 homes selectable; correct zones | PASS | `frontend/tests/city.spec.ts:48` ray-picked every roof and matched its ID with FastAPI. The API audit asserted 100 unique current records and E-9/F-11/I-8 counts 34/33/33 in all 20 runs. `frontend/src/city/Island.tsx:121`, `backend/app/persistence/runs.py:154`. |
| Camera, zone focus, roads and city features | PASS | Chrome exercised orbit, pan, zoom, search, focus, reset, reload, touch and narrow layouts in `frontend/tests/city.spec.ts`. Zone highlights and counts are generated from current API profiles. See [city screenshot](phase7-audit-city.png). |
| Municipal source, two tanks, three tanker sites/vehicles | PASS | Six source records asserted in every initial run; source selection and corresponding geometry are in `frontend/src/city/Infrastructure.tsx:40`. Pipe display is a fictional schematic, covered below. |
| Scenario, strategy, seed and new run | PASS | `frontend/src/components/Operations.tsx` config and `backend/app/main.py:94-109`; Chrome selected combined/E5 and E2, reset to separate run IDs. Matched API audit created 20 independent runs across two scenarios/two seeds/five arms. See [configuration](phase7-audit-configuration.png). |
| Step, pause, resume, reset, speed | PARTIAL | Step advances one modeled day, pause disables a new step, resume restores it, reset creates an independent run, and the visual speed control did not alter Day 0 stocks (`frontend/tests/operations.spec.ts`, `frontend/src/state/useRun.ts`). No continuous automatic play loop exists; pause does not cancel an already-running day. The UI's Start action starts a new run, then Step drives days. See [running state](phase7-audit-active.png). |
| Run isolation, duplicate execution | PASS | Each matched run kept its own state; 40 same-key approval retries returned the original response, while a second key after commit got HTTP 409. Existing concurrent/stale/reset cases passed in `backend/tests/unit/test_workflow.py:48,169` and `test_operations.py:126`. Atomic gate: `backend/app/persistence/runs.py:422`. |
| Backend authority and current household/zone data | PASS | `GET /runs/{id}/snapshot` was checked before and after every day. Before review stocks remained unchanged; after commit the snapshot matched the archived day. For all 40 days, sums of household consumption/spending/unmet and zone unmet matched system metrics. `backend/app/persistence/runs.py:154`, `frontend/src/components/Inspector.tsx:39`. The frontend formats and counts backend values; it does not solve allocations. See [updated household](phase7-audit-household.png). |
| Six roles, real public messages and revisions | PASS for mock; PARTIAL for live | Chrome displayed all six **mock** roles, ten actual messages including revision messages, provider labels, sequence IDs and critic/negotiation records. `frontend/src/components/Operations.tsx`, `backend/app/orchestration/workflow.py`. The capped live E5 attempt persisted four validated live roles and two rejected community calls; it did not complete fairness or a live plan. See [agent room](phase7-audit-agents.png). |
| Provider failure attribution and credential privacy | PASS | Live calls were labeled `live` or `invalid_proposal`; mock/offline/fallback remain distinct. Local key availability and model endpoint HTTP 200 were checked without printing the key. Sanitization/error tests passed (`backend/tests/unit/test_agents.py:228`). No key is part of browser contracts, screenshots, CSV or Git. |
| OR-Tools, solver status and independent validation | PASS | E3–E5 audit candidates carried actual solver status (`OPTIMAL` or `FEASIBLE`) and feasible independent reviews. E1/E2 correctly reported `RULES`. Every archived day had zero water-balance residual and each source/system ledger balanced. `backend/app/optimization/allocation.py`, `backend/app/validation/plan.py`, `backend/tests/unit/test_optimizer.py`. |
| Human gate, modify/reject/stale/invalid/duplicate | PASS | Chrome confirmed stocks unchanged before approval, after structured modification and after rejection; modification produced a new reviewed candidate. API/unit tests rejected stale, invalid and competing approvals. One explicit approval committed each day in the audit-only protocol. The live invalid community attempt remained uncommitted. `backend/app/persistence/runs.py:422`, `frontend/tests/operations.spec.ts:95`. See [supervisor review](phase7-audit-review.png). |
| Executed tanker route animation | PASS with visual limit | Chrome approved a mock E5 candidate with nonempty backend `tanker_routes`, then captured [delivery start](phase7-audit-delivery-start.png) and [delivery 1.8 seconds later](phase7-audit-delivery-progress.png). A sampled pixel comparison found 219 changed city pixels within x=587–959/y=284–670. `frontend/src/city/Infrastructure.tsx:7-38` consumes only the fresh `plan_committed` event. This confirms replay on software WebGL, not frame rate or exact physical vehicle timing. |
| Municipal/community flow visualization and water levels | PARTIAL | Backend source ledgers, current stocks and household receipts update; house status rings change after commit. The visible pipes and tank mesh levels are static (`frontend/src/city/Infrastructure.tsx:40-65`), so they do not animate municipal/community transfers or 3D fill levels. The UI labels pipes as schematic. |
| Pending/rejected/reconnect animation safety | PASS for tested paths | No delivery banner before approval; rejection/modification did not change stock. On reload, event cursor restored the same stock/history and did not replay an old `plan_committed` event (`frontend/src/state/useRun.ts:29-88`, `frontend/tests/operations.spec.ts:3`). |
| E1–E5 integrated two-day API paths | PASS as an audit pilot | `scripts/audit_phase7.py` ran 4 matched scenario/seed blocks, all five arms, two days each: **20 runs, 40 committed days**. All opening stocks and per-day exogenous calendars matched within each block; 40 source/system balances were exact. See [all 40 rows](phase7-audit-matched-v1.csv). E1/E2 were offline; E3–E5 were mock. Approval was automated and labeled **audit-only**. |
| Multi-day genuine live E5 | FAIL | `scripts/audit_phase7_live.py` made six Free-plan requests: coordinator, household, tanker and government passed; two community responses failed `unbounded_community_request`. Workflow returned `pending_fallback_review`, Day 0, no approval/commit, no fairness call. No HTTP 429 occurred in this attempt. Ignored local raw record: `experiments/outputs/phase7-audit/live-e5-v1.json`. Cost is unknown. |
| API failure, rate limit, empty resources, reconnect | PASS for tests; PARTIAL for real quota | The 111 Python tests cover provider timeout/429 sanitization, zero resources, invalid plans, stale review, concurrency, replay and progress. Chrome recovered from a simulated 404 and reconnected after reload. A real 429 was not observed in this audit, so account-level quota behavior was not established by the current live run. |

## Previous limitation disposition

| Limitation | State | Evidence and remaining work |
| --- | --- | --- |
| Stakeholder negotiation | PARTIAL | Structured coordinator, household, tanker, government and community terms feed a negotiation record and bounded critic revisions; ten mock messages appeared in Chrome. Live E5 negotiation did not complete, and the policy is not a general bilateral bargaining mechanism. |
| Previous-day feedback and bounded shared memory | RESOLVED for the implemented contract | `backend/tests/unit/test_workflow.py:125` checks next-day verified outcome, and the two-day E5 mock API pilot passed. Memory is a small previous-outcome summary; broader long-horizon usefulness is untested. |
| Government policy expressiveness | PARTIAL | Municipal cap and price constraints bind the optimizer; `priority_groups` is recorded but does not impose group quotas or a full rationing safeguard. `backend/app/orchestration/workflow.py:130-160`. |
| Optimizer multi-day scenario sensitivity | PARTIAL | Two-day E3–E5 runs differed by scenario in some outcomes: E5 mean Day 2 unmet was 4,257 L (moderate) versus 4,717 L (combined) across seeds 17/42. E1's Day 1 and Day 2 unmet values were identical across these labels (4,998.5 L and 12,277 L means), repeating the earlier baseline concern. The two-seed/two-day pilot is too short for conclusions. |
| Optimization objective coverage | OPEN | Essential access and expenditure are active; tanker utilization, storage-use efficiency and physical loss are measured but not separately optimized. Explicitly declare these choices before research comparisons. |
| Durable proposal and execution history | RESOLVED | SQLite candidate, decision, day and event archives survived reload. Each audit run had two candidates, two decisions and two committed-day events. `backend/app/persistence/runs.py`. |
| Progressive, versioned communication | RESOLVED for tested paths | `backend/tests/unit/test_operations.py:96` delayed a role and observed earlier events; the live attempt stored coordinator/household/tanker messages before later calls finished. Cursor-based WebSocket and polling restored ordered run/state-version events in Chrome. |

## Commands and observed results

Executed from the Windows repository root unless noted:

| Command/action | Observed result |
| --- | --- |
| Read AGENTS/blueprint/audits and extract three private local originals with `pypdf` and DOCX XML | All source files present and readable. Extracted working text remains ignored locally. |
| Read-only authenticated GET to Groq `/openai/v1/models` | HTTP 200; `openai/gpt-oss-20b` available. The key was not printed or logged. |
| `.\backend\.venv\Scripts\python.exe scripts\audit_phase7.py` | 4 blocks, 20 runs, 40 days; exact balances and matched calendars; 40-row CSV and ignored raw JSON/SQLite. |
| `.\backend\.venv\Scripts\python.exe scripts\audit_phase7_live.py` | Six real requests; four validated roles; two bounded-community failures; zero committed days; ignored trace retained. |
| `pwsh -NoProfile -File .\scripts\verify.ps1` | uv lock/install check passed; **111 Python tests passed**; npm dependency listing, TypeScript typecheck and Vite production build passed; **10 Chrome E2E tests passed**. |
| `npm.cmd --prefix frontend run test:e2e -- audit-visual.spec.ts` | First run failed because the audit test expected exactly six messages; the actual valid E5 revision path had ten. Corrected to assert six distinct roles and all recorded messages. Final focused rerun **1 passed**, eight actual screenshots captured. No product assertion was weakened. |
| .NET bitmap sampled comparison of two captured delivery frames | 219 sampled pixels changed inside the city canvas over 1.8 seconds, confined to x=587–959/y=284–670. |

The initial sandboxed API audit stalled on local socket access; the completed audit and Playwright runs used the approved localhost-capable runner. The build still warns about the >500 kB lazy 3D chunk and third-party Lucide directives. Windows emitted a `ConnectionResetError` diagnostic when Chrome closed WebSockets; all ten tests passed and archived run state remained intact. Software WebGL tests do not establish performance on demonstration hardware.

## Visual evidence

These screenshots were captured by Chrome from the locally running application using a real **mock E5** backend run. They are not live Groq results or real-city measurements.

| State | Image |
| --- | --- |
| Initial 3D city | [Day 0](phase7-audit-city.png) |
| Operational configuration | [Combined-crisis selection](phase7-audit-configuration.png) |
| Active simulation | [Day 0 running](phase7-audit-active.png) |
| Agent communication | [Six roles and revision messages](phase7-audit-agents.png) |
| Proposed allocation/human gate | [Feasible supervisor candidate](phase7-audit-review.png) |
| Executed tanker replay | [Start](phase7-audit-delivery-start.png), [1.8 seconds later](phase7-audit-delivery-progress.png) |
| Updated household | [HH-006 Day 1 outcome](phase7-audit-household.png) |

## Defects corrected and next gate

No product defect was confirmed during this audit. The one failed visual audit assertion incorrectly treated six roles as exactly six messages; the test now correctly accepts bounded revisions while requiring every role and all recorded messages. The audit scripts also refuse to overwrite existing v1 evidence. Existing experimental outputs and private originals were preserved.

**Before final research experiments:** achieve and record a fully validated multi-day live E5 run when Free-tier capacity and model output permit; test government priority enforcement or explicitly narrow the policy claim; freeze optimization objectives and study E1 scenario sensitivity; add truthful municipal/community flow and tank-level visuals if these remain Phase 7 acceptance criteria; and measure rendering on presentation hardware. Phase 8 work remains subject to user approval.
