# Phase 6 verification record

Phase 6 implements a local candidate-to-supervisor workflow. It does not connect the city explorer to operations or establish research superiority. All input data are synthetic. No live plan was approved or committed during provider checks.

## Commands and observed results

| Command or check | Actual outcome |
| --- | --- |
| `.\.tools\Scripts\uv.exe add --directory backend 'langgraph==1.3.6'` | First sandbox attempt could not write its external cache and then could not resolve PyPI. Using a workspace cache and authorized network access resolved 59 packages and installed the pinned dependency. |
| `backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests` through the repository verifier | 98 passed at the first full gate. |
| `pwsh -NoProfile -File .\scripts\verify.ps1` | Offline lock/environment checks passed, 98 Python tests passed, npm dependency listing and TypeScript passed, production build passed, five Chrome tests passed. |
| `backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests` after run identity, event, concurrency and conflict cases | 102 passed. The focused Phase 6 suite has 13 tests. |
| Capped E3 live Free-tier call (`max_requests=1`, `max_revisions=0`) | Valid coordinator response, feasible pending plan, zero balance residual, no commit. A final one-call run after per-session context binding also confirmed the role's run ID matches the SQLite run ID. |
| Paced E4 live Free-tier call (`max_requests=7`, `max_revisions=0`) | Six valid roles in order: coordinator, household, tanker, government, community, fairness. The first community call was invalid; one retry passed. Seven live requests in total, 12,397 reported prompt tokens and 1,259 completion tokens. The independent plan review was feasible with zero balance residual; no commit. The service did not report an actual cost, so cost remains unknown. |
| Tracked-files-only clean checkout of the Phase 6 commit; locked Python/npm install; `pwsh -NoProfile -File .\scripts\verify.ps1` | Dependency checks passed; 101 Python tests passed and the private-course-original integrity test skipped as expected. TypeScript, production build and five Chrome tests passed. The same existing Vite warnings appeared. |

The successful six-role E4 provider check used the code immediately before the final per-session run-ID correction. The subsequent one-request E3 check verified the corrected live binding. The final code's six-role path, revision loop, physical review and SQLite commit were verified with deterministic mock tests. A fresh E5 live multi-day cohort has not been run.

Phase 6 tests covered E3/E4/E5 request and revision limits, explicit conflict routes, a labeled live-provider failure fallback, applied numeric role terms, independent conservation review, rejection, modification, stale review, repeated and competing approvals, persistent day replay, source ledger, previous-day memory, separate run contexts, REST review and ordered WebSocket reconnect. Mock requests are recorded as mock. No experiment result was substituted for a live response.

Known limitations: the government priority order is logged but does not yet drive the objective; baseline scenario sensitivity, multi-day optimizer behavior and all research objective coverage remain open before full experiments. The browser city still presents Day 0 read-only records. The production build retains its existing large 3D chunk and Lucide directive warnings, and software Chrome results do not establish frame rates on the demonstration device. Phase 7 owns UI/operations integration; Phase 8 owns matched experiments, exports and fifteen versioned ground-truth cases.
