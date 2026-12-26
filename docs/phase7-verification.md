# Phase 7 verification · Operational 3D city

Phase 7 connects the existing synthetic 100-household city to the Phase 2–6 backend. The backend remains the only authority for water, costs, plan feasibility and day advancement. The browser starts a candidate, displays public role events, and requires a human decision before execution. The four images below are from an actual Chrome test of one **mock E5** run in the synthetic combined-crisis scenario; they are not measured city data or research comparisons.

| Browser evidence | What it shows |
| --- | --- |
| [Pending plan](phase7-pending.png) | Independent review and transfer schedule before any stock change. |
| [Agent control](phase7-agents.png) | Six separate role messages, explicit mock attribution and durable sequence numbers. |
| [Executed city](phase7-executed.png) | Day 1 backend metrics, source stocks and household satisfaction rings after approval. |
| [Household inspection](phase7-household.png) | A selected household's actual consumed, delivered, unmet, spent and current stock values. |

## Integrated functionality

| Requirement | Verified implementation |
| --- | --- |
| Versioned current state | `GET /runs/{id}/snapshot` returns run ID, day/state version, 100 profiles, current household/source stocks, latest outcomes, zone totals and metrics. Day 0 has no invented outcome. |
| Progressive communication | A role call and public message are persisted as soon as that role finishes. WebSocket and event-cursor polling feed the city while later roles are still running. The UI shows provider, status, evidence and messages with live/mock/offline labels. |
| Durable audit and memory | SQLite retains each candidate, modification/rejection/approval, ordered event and executed day. Reload reconnects to the same run. The next day receives a bounded summary of the previous verified outcome. |
| Negotiation and revision | Coordinator ceiling, stakeholder offers and concerns, government cap, community bounds and critic feedback enter a bounded negotiation record. At a 12-request budget E5 can reconsult the coordinator and affected household/tanker specialist. |
| Supervisor gate | Only an independently feasible, current plan can be approved. Bounded tanker/community/price/municipal changes return to re-optimization; reason and new review are recorded. Approval revalidates and commits once. Rejection and modification do not change stocks. |
| Operational modes and controls | E1/E2 offline rules and E3/E4/E5 mock/live all use the review/commit gate. Step, pause, resume and new-run reset are available. Pause blocks a *new* day and does not cancel a request already in progress. Visual speed alters route replay only. |
| 3D state and deliveries | Original 100 homes, camera and zone selection remain. Municipal, two community and three tanker sites are visible; pipe display is a labeled fictional schematic. House rings use executed essential-demand outcomes. Vehicles move only on road paths from a committed `plan_committed` event. |

## Commands and observed checks

| Command or action | Actual result |
| --- | --- |
| `npm run typecheck` and `npm run build` from `frontend` | Passed. Vite retained its existing large-chunk and Lucide directive warnings. |
| `.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests` | 110 passed before the final reset case; the documented verifier later passed **111**. |
| `pwsh -NoProfile -File .\scripts\verify.ps1` | Pinned uv lock/environment checks passed, **111 Python tests passed**, npm dependency check, TypeScript and production build passed, and **8 Chrome E2E tests passed**. Chrome used the local 127.0.0.1 test server and software WebGL. |
| Fresh tracked-file clone of the Phase 7 commit; locked Python/npm install; same verifier | **110 Python tests passed, one private-original integrity test skipped**, TypeScript/build passed and **8 Chrome tests passed**. Only `docs/source/SHA256SUMS` was present under `docs/source`. |
| Phase 7 Chrome supervised E5 case | Prepared six mock roles; confirmed the Day 0 stock map was unchanged before approval; approved a feasible combined-crisis plan; verified Day 1, 100 current records, nonempty tanker routes and zero system balance residual; reloaded and recovered the same stocks, role history and event connection. |
| Phase 7 Chrome modification case | Pause disabled Step; modification of the tanker price bound returned the run to `needs_revision` without changing stocks; a new reviewed plan carried the bound; rejection also left stocks unchanged. |
| Phase 7 Chrome offline E2 case | E2 selected `offline` mode, prepared a `RULES` candidate without agent messages, required explicit approval, then committed a water-balanced Day 1. |
| Existing Chrome city cases | All 100 roofs remained ray-pickable; camera, focus, search, zone counts, touch layouts, reload and snapshot error recovery passed. |

The local browser verifier initially failed two new tests because they used the previous run ID after reset and a five-second candidate wait. After those test waits were corrected, the next attempt reached the end of the approved run but needed more time for the reload state to restore. The final documented verifier passed all eight cases. A Windows socket-close diagnostic appeared when a test page disconnected its WebSocket; it did not fail the browser suite or change run state.

The first fresh checkout needed one uncached pinned npm artifact, fetched with `npm ci`; its Python install completed from the local pinned cache. An early clean Chrome run found a five-second camera-anchor wait too short on software rendering, and a separate screenshot capture returned a transient Chrome protocol error. The test still checks the same anchor position with a 30-second startup window. A later clean full verifier passed all eight Chrome cases without changing the rendering assertion or removing a screenshot check.

## Live-provider boundary and open research work

Two capped Free-tier E5 attempts used `openai/gpt-oss-20b` and the synthetic combined-crisis scenario. In the first, coordinator and household proposals passed state-bound validation, while two tanker responses failed `invalid_tanker_price`: **four real requests, two validated roles**. After the prompt explicitly listed the verified scenario-adjusted prices, the second attempt validated coordinator, household, tanker and government, then twice rejected community proposals as `unbounded_community_request`: **six real requests, four validated roles**. Neither attempt reached fairness, negotiation/critic completion or a full live E5 plan. Neither encountered HTTP 429. Groq did not report an actual cost, so the cost is unknown; no paid provider or billing was enabled.

Both runs remained at Day 0 as explicitly labeled feasible **fallback candidates**, with no approval or commit. The public call statuses and runs remain in ignored local `tmp/phase7-live.sqlite`; no credential or prompt body was published. The prior Phase 6 six-role E4 live verification remains separate evidence. We did not substitute its result or the mock E5 trace for a successful live E5 result.

The pipe display is schematic, and browser software rendering does not establish frame rates on the instructor's hardware. A full live E5 multi-day result must not be inferred from mock tests or partial provider messages. Government group-priority text remains advisory; baseline scenario sensitivity, multi-day optimizer behavior and coverage of all research objectives still require the planned tests before final experiments. Phase 8 retains matched cohorts, 15 versioned ground-truth cases, result exports and the experiment lab. Phase 9 retains complete integration and visual polish. No superiority or real-world deployment claim follows from this gate.

## Changed files

- Backend: `app/agents/slice.py`, `app/main.py`, `app/optimization/allocation.py`, `app/orchestration/workflow.py`, `app/persistence/runs.py`; `backend/tests/unit/test_operations.py`.
- Frontend: `src/api/{snapshot,runs}.ts`, `src/state/useRun.ts`, `src/city/{Island,Infrastructure,terrain}`, `src/components/{Inspector,Operations}.tsx`, `src/views/Explorer.tsx`, `src/main.tsx`, `src/style.css`; `frontend/tests/{city,operations}.spec.ts`.
- Documentation: `README.md`, `docs/{decisions,progress,phase7-verification}.md` and the four actual Chrome screenshots above.
