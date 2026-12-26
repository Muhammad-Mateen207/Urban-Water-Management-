# Progress

## Phase 0 · Repository foundation

Reviewed AGENTS.md, the blueprint (especially §7.1), the research PDF, the architecture document and the instructor lecture before implementation.

### Plan and acceptance tests

1. Preserve all supplied files. Confirm identical SHA-256 digests and lowercase paths in a Git checkout.
2. Create the module layout and record the architecture, data contracts, evaluation protocol and decisions. Check that all required directories survive a clone.
3. Set offline, local-only defaults with blank credentials. Check the population, resources and safety settings, and verify Git exclusions for local data and secrets.
4. Pin only the tools needed for this phase. Check lock consistency, isolated installation, pytest and a strict TypeScript check.
5. Exercise the documented setup from a clean local clone. Record results, limitations and the next gate, then stop.

No application, live calls, datasets or experimental results belong to this gate.

### Verification outcome

The local foundation commit `d6e543c` passed setup in an independent Git checkout. Windows x64 build 26300.9974, PowerShell 7.7.0 (Codex runtime), Git 2.54.0.windows.1, CPython 3.14.3, pip 26.1.1 on the host, SQLite 3.50.4, Node 24.16.0 and npm 11.13.0 were observed. Tool installations are repository-local.

| Check | Outcome |
| --- | --- |
| Original inputs | All five SHA-256 digests unchanged in the fresh checkout |
| Locked installs | uv 0.14.0, pytest 9.2.0 and TypeScript 7.1.2 verified. Python sync check required no changes |
| Configuration and checkout tests | 6 passed in 0.24 s initially and 6 passed in 0.14 s in the fresh clone |
| Compile-time contract checks | Passed in both checkouts |
| Git hygiene | Test clone remained clean. No project remote or publication |

See [commands and inventory](verification.md). No open Phase 0 blocker. Package registry DNS and restricted Git/cache writes required retries. Setup used available package caches. Only Windows was exercised. External references in the supplied proposal have not been independently evaluated.

**Stopped for user verification.** Application build, browser E2E, actual agent communication, provider availability, research fixtures and experimental runs remain untested future work.

## GitHub publication

The original Phase 0 verification describes the private checkout. The public history starts with a separate snapshot that excludes all three course documents. The original commits remain in a local backup. Subsequent verified modules go to `origin/main` after checks. Phase approval remains separate.

## Phase 1 acceptance checklist

Authorized for Phase 1 only. Plan per blueprint §7.1: freeze one deterministic initialization snapshot, expose it through a loopback API, then render a navigable city from those records. Check the seeded contract in pytest and use Playwright to click all 100 actual buildings, compare inspections to the API, exercise the camera, retry errors and check smaller viewports. Verify the build and private-source exclusions before pushing.

- [x] Start FastAPI on loopback with a health check and seeded synthetic snapshot, without provider credentials.
- [x] Return 100 unique, repeatable household IDs with the initial 34/33/33 split and varied income groups in every zone.
- [x] Render 3D terrain, roads and 100 selectable homes with matching server IDs using React and React Three Fiber.
- [x] Verify orbit, pan, zoom and inspection against actual snapshot values, including an offline local launch after setup.
- [x] Run applicable backend, type, build and browser checks. Record outcomes and stop for review.

### Phase 1 verification

Windows x64, CPython 3.14.3, Node 24.16.0. The [README](../README.md) lists installation, launch, verification and debugging commands. See [the captured city](city-phase1.png) and [browser suite](../frontend/tests/city.spec.ts).

| Command | Observed result |
| --- | --- |
| `python -m pytest -q backend/tests tests` using the backend environment | 15 passed with all original documents present. A restricted sandbox test run stalled, so the suite was repeated outside it |
| `npm.cmd --prefix frontend run typecheck` | Passed after correcting the camera call and CSS declaration and isolating third-party declarations |
| `npm.cmd --prefix frontend run build` | Passed. Vite warned about the large lazy-loaded 3D chunk and Lucide client directives |
| `npm.cmd --prefix frontend run test:e2e` | Five Chrome tests passed. The direct mouse test clicked all 100 roof locations in north-up view with labels hidden and matched every profile with the API |

Browser coverage also includes zone focus, orbit, pan, zoom, reset, search, reload, API failure and retry, invalid seed, local requests, touch inspection and widths of 320, 390, 768, 1024 and 1440 pixels. Portrait framing was adjusted after screenshot review. Software WebGL tests do not establish device frame rates. No experiments or provider calls ran.

**Next gate, pending user verification.** Phase 2 would add numerical daily behaviour, deterministic draws and per-source and system conservation tests. No Phase 2 code is included.

### Phase 1 visual revision

Plan: keep the read-only snapshot and coordinates fixed, refine the original architecture, street details, greenery, lighting and shoreline, then review the overview and a close-up in Chrome. Recheck every selection against the API, touch layouts, camera controls and offline loading before publication.

The city now has varied facades, rooftop tanks and solar panels, balconies, textured streets, pedestrian crossings, parked cars, palms, docks and coastal shallows. [Daylight](city-phase1.png) and [golden hour](city-golden-hour.png) are captures of the local build. Auto orbit, lighting and the street-facing camera change only the view. The seeded Day 0 records remain unchanged.

The first full Chrome run timed out waiting for household focus on software WebGL. The camera now completes the move on a timer, restores resolution after the transition and allows manual interruption. The original assertion passed on rerun. A separate preview check caught a horizontal scrollbar caused by buttons extending past the panel content. The corrected layout fits the preview window, with regression checks for desktop and touch.

Final verification with `pwsh -NoProfile -File .\scripts\verify.ps1` passed the offline lock and environment checks, 15 Python tests, npm dependency listing, TypeScript, production build and five Chrome tests in 1.6 minutes of browser testing. All 100 roof clicks matched FastAPI. Chrome covered both lighting presets, camera movement, auto orbit and pause, recovery from snapshot failure, and mobile and desktop layouts. Vite still warns about the lazy 3D bundle (974 kB before compression) and Lucide client directives. Software WebGL verification does not measure frame rates on presentation hardware. No provider calls or Phase 2 work occurred.

### Fictional town names

Updated the map, snapshot, configuration, scope and screenshots to use Tidewick, Fernquay and Alderhaven. The local preview returned counts of 34, 33 and 33. The verification script passed 15 Python tests, type checking, the production build and five Chrome tests including all 100 roof selections.

### Expanded city layout

The reference image informed the transition from landscaped residential lots to a taller office district. E-9, F-11 and I-8 contain 100 selectable homes on 50 blocks. Four parks, two school campuses with outdoor courts and six office buildings occupy separate sites. The local preview returned the expected 34/33/33 split. The verification script passed 15 Python tests, type checking, the production build and five Chrome tests in 2.5 minutes of browser testing. The expanded block and park-site checks also passed. Updated screenshots show the built city.

### Phase 2 numerical water environment

Acceptance covered hand-worked internal refills, delivered and consumed quantities, two independent replay processes, matched daily shocks, capacity and budget rejection, immutability on failure, road access and source/system conservation. The engine, CLI and fixture are described in the README and data/provenance/water-v1.md. Source configuration and integers are validated in backend/app/domain/water.py. The transition, road graph and replay command live in backend/app/simulation.

The first outage test assumed at least one outage in 49 days. Seed 42 first produces a normal outage on day 57. The corrected test verifies that event and rejects municipal service during it. The final backend command (backend virtual environment, python -m pytest -q backend/tests tests) passed 42 tests including the fresh-process CLI regression. The full verification script also checked installed locks, TypeScript, the production build and all five Chrome tests against a newly started local server. Browser time was 3.1 minutes. The existing Vite size and Lucide directive warnings persisted.

Two independent seven-day CLI runs of the published fixture produced byte-identical JSON. Each day contained 106 account ledgers. Seed 42 day one balanced exactly in litres: 52,337 opening + 17,280 actual inflow = 51,531 retained + 18,076 consumed + 10 lost. Six scenario families also passed 14-day repeatability and conservation checks. This is fixture evidence for the numerical model. The run used offline computation and zero provider calls. Phase 2 awaits user verification.

### City zone selection refinement

The city overview uses the name Coastal City. Selecting a zone now outlines its member households on the 3D map and displays the zone's actual count from the API snapshot. Browser checks cover all three zone counts and the location label.

### Phase 3 offline baselines

Implemented the declared E1 fixed municipal quota and E2 traditional household, community and tanker response rules. Candidate transfers use the Phase 2 feasibility transition. A common metric engine measures essential shortage, household spending and income burden, per-person access inequality, tanker and community use, physical loss, retained inventory and exact ledger residuals. Undefined ratios are reported as null. The replay command records raw outcomes, settings and daily events for matched seeds and scenarios.

Acceptance checks include hand-worked metric denominators, distinct policy schedules, tanker participation after stocks fall, six matched scenario calendars, three-day replay and two independent CLI processes for each arm. The published commands and synthetic assumptions are in README.md and data/provenance/baselines-v1.md.

The full verification command `pwsh -NoProfile -File .\scripts\verify.ps1` passed the offline lock checks, 52 Python tests, the frontend typecheck and build, and five Chrome tests including all 100 household selections. An additional seven-day seed-42 moderate-shortage replay produced matched E1/E2 event calendars and zero balance residuals. Its day-seven unmet demand was 17,832 L for E1 and 10,400 L for E2, with 0 L and 850 L of tanker delivery respectively. These are single-seed synthetic pilot observations, not comparative research findings. Vite still reports its existing large-chunk and Lucide directive warnings.

### Phase 4 constrained allocation

Pinned and installed OR-Tools 9.15.6755 with a Windows Python 3.14 wheel. Implemented one-day integer allocation with municipal admission and refills, household budgets and storage, source reserves, zone pipe caps, eligible routes, ordered tanker trips and explicit solver status and bound. The validator recomputes opening stock, inflow, each transfer, spending, routes, consumption and water conservation independently before comparing with the Phase 2 transition. A zero-delivery fallback is explicitly labeled and remains a candidate for later review.

The full `pwsh -NoProfile -File .\scripts\verify.ps1` run passed the offline lock and installed-package checks, 62 Python tests, typecheck, build and five Chrome tests. The added tanker slot/range regression raised the final backend total to 63 passing tests. A direct seed-42 moderate-shortage CLI run returned OPTIMAL with 47 transfers; independent review was feasible with zero system residual. Tests also covered hand-solved budgets and capacities, the secondary access priority, replenishment accounting, infeasible minimum service, UNKNOWN on a forced time limit, stale and fabricated plans, invalid IDs, tanker routes and full-city review across four scenario families. No live provider call or approval transaction was made. Existing Vite chunk-size and Lucide directive build warnings remain.

### Phase 2–4 integration audit

The user authorized an audit and regression fixes only. Reviewed AGENTS.md, blueprint and all three locally supplied course documents, then inspected backend, frontend, test, configuration and CLI paths. The [audit report](phase2-4-audit.md) contains the requirement matrix, verified results, corrections and readiness decision. A reproducible script generated 36 seven-day E1/E2 baseline runs across six scenarios and three matched seeds, plus 18 Day 0 optimizer reviews. Source/account/system balances were exact in all reported baseline days and optimizer projections. Raw JSON remains local under ignored `experiments/outputs/phase2-4-audit/`; per-run CSVs are committed in docs.

Added context-bound simulation state, opening-state-bound plans, optimizer input checks and regression cases. Updated the city guide to label its Day 0 scope. The full verification script passed its offline dependency checks, 67 Python tests, frontend typecheck/build and five Chrome tests. The final post-fix Python count and refreshed cohort are recorded in the audit report. No Phase 5 implementation began.
