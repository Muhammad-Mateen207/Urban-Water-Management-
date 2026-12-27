# Phase 7.5 verification

The [audit](phase7.5-audit.md) distinguishes the owner-approved live Day 1 transaction from the unexecuted Day 2 proposal. Both use synthetic data. The visual comparison opens the stored live run in a separate browser profile. The regression suite creates separate supervised mock or offline runs on loopback. Test clicks never approve the stored live proposal.

## Visual review

The three requested sizes are 1366×768, 1440×900 and 1920×1080. Each link opens a screenshot of the running production frontend. The baseline is the intermediate multi-workspace build before the light redesign. The [original Phase 7 map](phase7-audit-city.png) remains archived.

| Workspace | Before | 1366 | 1440 | 1920 |
| --- | --- | --- | --- | --- |
| Command center | [1366](phase7.5/before/1366-city.png) | [1366](phase7.5/after/1366-city.png) | [1440](phase7.5/after/1440-city.png) | [1920](phase7.5/after/1920-city.png) |
| Configuration | [1366](phase7.5/before/1366-configuration.png) | [1366](phase7.5/after/1366-configuration.png) | [1440](phase7.5/after/1440-configuration.png) | [1920](phase7.5/after/1920-configuration.png) |
| AI operations | [1366](phase7.5/before/1366-agents.png) | [1366](phase7.5/after/1366-agents.png) | [1440](phase7.5/after/1440-agents.png) | [1920](phase7.5/after/1920-agents.png) |
| Approval | [1366](phase7.5/before/1366-supervisor.png) | [1366](phase7.5/after/1366-supervisor.png) | [1440](phase7.5/after/1440-supervisor.png) | [1920](phase7.5/after/1920-supervisor.png) |
| Analytics | [1366](phase7.5/before/1366-overview.png) | [1366](phase7.5/after/1366-overview.png) | [1440](phase7.5/after/1440-overview.png) | [1920](phase7.5/after/1920-overview.png) |
| History | [1366](phase7.5/before/1366-history.png) | [1366](phase7.5/after/1366-history.png) | [1440](phase7.5/after/1440-history.png) | [1920](phase7.5/after/1920-history.png) |
| Lab scope | [1366](phase7.5/before/1366-lab.png) | [1366](phase7.5/after/1366-lab.png) | [1440](phase7.5/after/1440-lab.png) | [1920](phase7.5/after/1920-lab.png) |

Additional views show [pending intervention markers](phase7.5/after/1440-interventions.png), [city activity](phase7.5/after/1440-activity.png), [the fairness inspector](phase7.5/after/1440-inspector.png), [decision formation](phase7.5/after/1440-timeline.png), [a recorded exchange](phase7.5/after/1440-communication.png), [replay controls](phase7.5/after/1440-replay.png) and [household distribution](phase7.5/after/1440-distribution.png).

## Application architecture

The [earlier interface](phase7-audit-city.png) put role records, configuration, metrics and approval into one map sheet. The light shell keeps a compact Operations shortcut and exposes dedicated hash routes. The React city remains mounted while a lazily loaded workspace takes focus. A single run hook owns the current session, event cursor and recovery logic. The technical entry points are `frontend/src/components/Navigation.tsx`, `views/Workspace.tsx`, `components/Operations.tsx`, `state/useRun.ts` and `api/runs.ts`.

The command center shows combined source inventory, consumption relative to essential demand, and the committed trip count. Map layers include storage, budget remaining, satisfaction, the pipe schematic and actual recorded tanker paths. Source gauges reflect reported current stock divided by capacity. The community vessel's internal water column follows this fraction. Pulses trace schematic links between the source and destination of each committed municipal or community transfer. Pulse timing is illustrative. The model records daily transfer quantities and does not measure hydraulic travel times. Truck playback uses the archived route coordinates. Changing playback speed leaves modeled day length intact.

Each new run can have a duration of 1–3650 days. The UI suggests seven days. Existing unbounded records keep their original horizon. The server enforces the horizon inside its SQLite reservation transaction. Auto start queues a proposal when the run is ready and waits for a human decision each day. Pause blocks new work. Rejection, failure and fallback stop automatic preparation. The request and revision controls persist in the browser session. The server records each proposal's actual limits and outcomes. Starting over from a run with a pending proposal or executed day asks for confirmation.

Historical workspaces use the read-only run directory and daily trend routes in `backend/app/main.py` and `app/persistence/runs.py`. Daily bars and tables use archived results. Income and zone filters scope the household table, while system totals cover the selected day. The audit log includes stored proposals, decisions and events. Users can reopen a previous active run. Reset runs remain available for inspection.

## Commands and verification conditions

- The live check used the installed backend Python and `RunStore.create(mode="live", arm="E5", seed=42, scenario="moderate")`, then `propose(max_requests=12, max_revisions=2)`. The operator reviewed the independently recomputed plan and authorized the versioned `decide` transaction. The next `propose` used the same run. Public evidence is summarized in the audit. SQLite and the key stay local.
- `pwsh -NoProfile -File .\scripts\verify.ps1` checked the offline uv lock and environment, ran `python -m pytest -q backend/tests tests`, listed installed frontend packages, ran `tsc --noEmit`, built the Vite production assets and launched Chrome on loopback. The backend suite passed 119 tests. The production build and typecheck passed. Vite retained warnings about the large lazy city bundle and Lucide module directives.
- The initial Windows run encountered OpenBLAS allocation failure, then Chrome reported insufficient resources. Verification used process-local `OPENBLAS_NUM_THREADS=1`, `GOMAXPROCS=2`, `RAYON_NUM_THREADS=2` and one browser worker. The outdated idle preview was stopped to release its memory. The focused browser run identified a pending badge changing the approval link's accessible name. The link now has a stable label.
- Earlier screenshots stay in place. The previous audit capture test writes fresh output into the ignored browser results directory to protect the archived Phase 7 evidence.


## Interaction and design checks

| Area | Implementation and observations |
| --- | --- |
| Shell | A locally drawn water mark, Instrument Sans Variable, Space Mono and shared tokens in `workspaces.css` unify the views. Chrome reported both font families loaded. The initial inspection identified a clipped long arm label, an out-of-view current archive entry and narrow form spacing. The revision shortens option labels, widens strategy selection and places the active record first. |
| City | Persistent camera tools, an optional stock and layer menu, interactive day and activity disclosure, and a full-screen presentation control. The three gesture hints were removed. Buildings, IDs and camera mappings remain intact. Water and terrain use softer tones. Infrastructure uses pine and moss. |
| Configuration | Scenario choices and a synchronized select, strategy comparison, execution mode, day and seed bounds, browser-session proposal limits, summary, server capability and provenance. E1/E2 explain offline execution. |
| AI operations | Six selectable roles, event-triggered links, validated public proposals, related senders, context, calls, token counts when available and a mode-specific timeline. Replay is labeled and read-only. Older records display fewer relationships. Message IDs establish recorded references, not causation. |
| Approval | Current satisfaction against projected satisfaction, dispatch by source, validator and solver evidence, critic, revision reasons and prior review summaries. An extra confirmation protects live UI decisions. Transfer and technical evidence sections expand on demand. |
| Analytics | Daily demand and shortage bars, affordability comparisons, access Lorenz curve based on household consumption per person, source receipts, utilization history, zone and income heatmap, household distribution and drill-down. These are views of archived results. The backend retains metric and ledger authority. |
| History | Separate run and record searches, active record prioritization, run switching and expandable event, proposal, decision and daily evidence. |
| Lab | A read-only protocol outline. Experiment execution, fixture evaluation and research exports remain gated. |
| Accessibility | Named interactive targets, native controls, keyboard focus outlines, reduced-motion overrides, text alongside colors and keyboard replay seeking. No formal WCAG certification or screen-reader audit. |

## Regression results and assessment

**Redesign assessment — PASS across the full suite and targeted reruns. Phase 8 readiness — CONDITIONAL.** No Phase 8 work was started. Resource-sensitive solves and the research limitations in the [audit](phase7.5-audit.md) remain material. This is a development verification, not a completed experimental cohort.

| Verification | Result |
| --- | --- |
| Offline dependency check and backend | PASS. Locked environment required no changes. All 119 Python tests passed in 60.34 s. New coverage includes duration, archive isolation, trends, projections, negotiation metadata and observable context events. |
| Frontend | PASS. Installed dependency listing, TypeScript with compile-time contracts and production build passed. The lazy city chunk remains above Vite's recommended size. |
| Full Playwright attempt | 9 of 12 passed. All five city tests, responsive dock, supervised E5, offline E2 and modification/pause passed. Chrome selected all 100 roofs and compared profiles with FastAPI. Two startup assertions expired at 5 s. The two-day test stopped at a genuine pending fallback. |
| Targeted reruns | PASS across reruns. `npm.cmd --prefix frontend run test:e2e -- audit-visual.spec.ts dashboard.spec.ts workspaces.spec.ts` passed the visual workflow and both dashboard tests. The second-day solve again produced UNKNOWN after the test waited in optimization. The canvas now suspends frames in other workspaces. A subsequent test reached analytics and exposed an exact label locator issue. The final `npm.cmd --prefix frontend run test:e2e -- workspaces.spec.ts` passed in 2.3 min using named comboboxes. All 12 cases have passing observations. The entire suite was not rerun as one uninterrupted pass after these changes. |
| Capture and layout | PASS. A local Playwright helper ran `node tmp/inspect.cjs before` and `node tmp/inspect.cjs after` on port 8788 with a browser-local pointer to the saved live run. It waited for map anchors, active routes, fonts and content. Each size produced seven main views. The final 28 after-captures included seven additional inspections at 1440. No checked page, header, navigation, telemetry or content panel exceeded its available width by more than 2 px. All screenshots were visually inspected. |
| Local start | PASS. The documented Uvicorn loopback command on port 8000 returned HTTP 200 for the frontend and health endpoint. A read-only lookup still showed live day 1 with pending review. |

The visual test now waits up to 30 seconds for the canvas. The stale API test explicitly waits for the simulated 404 before inspecting the recovery message. The two-day test checks for a regular proposal before resizing the WebGL view. The required statuses, solver limits and assertions for approval, stock and household counts are unchanged. One Windows socket close produced a connection reset during browser teardown. The reconnect and state checks passed. Real hardware frame rates were not profiled. The canvas follows the documented [React Three Fiber frame loop options](https://r3f.docs.pmnd.rs/api/canvas) to suspend work when hidden.

### Isolated browser run

The final mock E5 combined-crisis run `70d149de11eb4c4aa48a72533b5629e6`, seed 42, exercised two separate approval clicks. Day 1 remained the only committed day through replay and filtering. The second approval reached the configured horizon, and Step day disabled. The stored daily results were read back from SQLite. The solver returned FEASIBLE for all six solves across both days.

| Day | Demand | Unmet | Household spending | Tanker trips | Residual |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 25,450 L | 811 L | PKR 160.68 | 4 | 0 L |
| 2 | 25,450 L | 4,350 L | PKR 265.79 | 6 | 0 L |

Separate mock captures show the [six-role graph with input events](phase7.5/mock-workspace-agents.png), [layer menu](phase7.5/mock-workspace-layers.png), [delivery start](phase7.5/mock-delivery-start.png), [delivery progress](phase7.5/mock-delivery-progress.png) and the household inspector [before](phase7.5/before/mock-household.png) and [after](phase7.5/mock-household.png) the visual change. These images are browser evidence from mock runs, independent of the saved live review.

### Limits on interpretation

- Two earlier mock attempts produced UNKNOWN during Day 2 optimization. Both routed to pending fallback review and stayed unapproved. An 8 GB Windows machine running software WebGL showed substantial resource pressure. The precise contribution of system load to each timeout is unknown. Time-limited FEASIBLE allocations can vary. Keep failures and solver statuses in future comparisons.
- Prior events cannot recover missing sender references. The communication screenshot shows recorded activity from live Day 1. The new context-event graph is demonstrated separately using mock input. No additional inference was required to take screenshots.
- Human confirmation for a live decision inside the redesigned browser was not exercised on the pending live candidate. The approved live transaction used explicit owner consent through the normal backend gate. No decision on Day 2 is implied.
- The private run database and helper are local. Public screenshots contain synthetic IDs and operational values. Source materials and credentials are excluded.
