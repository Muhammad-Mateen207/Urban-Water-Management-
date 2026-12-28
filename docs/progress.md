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

## Phase 5 · AI communication slice

Authorized after the Phase 2–4 audit. Plan: define six bounded role contracts and read-only evidence tools, add an explicit Groq/fixture provider boundary, then run coordinator → household → tanker messages against one frozen synthetic state. Accept only Pydantic-valid, context-bound public proposals. Cap requests, report usage/failure/mode, and keep all plans uncommitted. Verify malformed output, role tools, budget, timeout/rate-limit and mock/live attribution; run the full backend/frontend regression suite. If no Free plan key is available, record the live blocker and do not present mock output as live. Phase 6 workflow, approval and mutation are outside this gate.

Carry forward the audit's government-policy, scenario-sensitivity, multi-day optimizer and objective-coverage work to their planned gates before final research runs. Preserve the city/operations, overview, agent room, supervisor, lab and configuration integration requirements for Phases 6–9.

### Local checkpoint before Groq verification

Completed source work: six separate Phase 5 role profiles and strict public Pydantic proposal schemas; bounded read-only evidence summaries; a deterministic mock provider and an opt-in Groq chat adapter with JSON mode, timeout/error codes and usage metadata; a straight-line coordinator → household → tanker exchange; optional six-role exchange using independently reviewed projected metrics; a CLI that saves only local ignored run traces. Proposals are state-bound and checked against evidence, capacities, prices and message references. No proposal executes water or invokes approval. `.env.example` retains blank placeholders.

Observed checks: `python -m pytest -q backend/tests/unit/test_agents.py` first found four test-harness assertion/cwd errors, which were corrected; the latest run passed **14 tests in 7.43 s**. The mock CLI completed three-role and six-role runs with 3 and 6 labeled mock requests, respectively. The earlier Phase 2–4 suite passed 70 Python and 5 Chrome tests before these Phase 5 changes. The full repository verification has **not** been rerun after them. No actual Groq request or live role output has occurred.

Pending Phase 5 work: verify a capped first-three-role exchange with a user-provided Groq Free plan key; inspect actual structured messages, provider usage and failure status; finish relevant error/budget coverage, run the documented full backend/frontend verification and clean-start checks, and update README/technical documentation. Then report Phase 5 acceptance for user review. Do not begin Phase 6 automatically.

Blockers and known limits: `GROQ_API_KEY` is absent from this Codex process and no local `.env` exists. The user plans to set a local Free plan key without sharing it in chat. Groq account tier, network access, current model response and quota remain unverified. Mock output is explicitly labeled and is not a substitute for live evidence. The six-role path is a communication fixture, not LangGraph negotiation, supervisor approval or a committed run. The previously audited government policy, scenario sensitivity, multi-day optimizer and objective coverage limits remain tracked for later gates before final experiments.

**Exact next development step after restart:** check only whether `GROQ_API_KEY` is available in the new process and confirm the key is on the Free plan; then run the existing `python -m app.agents.demo --mode live --roles first3 --seed 42 --scenario moderate` from `backend` with the default eight-request ceiling, saving the public trace under `experiments/outputs/`. If the key is still unavailable, continue offline verification and label the live gate blocked. The user requested this local checkpoint without a GitHub push or further implementation.

### Phase 5 verified increment

The local Free-plan key became available without being displayed. [Phase 5 verification](phase5-verification.md) records the environment/header/model checks and the actual HTTP 403, 400 and 429 outcomes. The 403 came from Python urllib's default User-Agent, while a named application header returned 200 on the same models endpoint. JSON generation and local schema failures led to a strict, reduced role-owned schema with trusted context stamped by the backend. The final coordinator → household → tanker live exchange completed three validated messages with three requests and reported 4,296 prompt plus 691 completion tokens. No allocation was approved or committed.

The optional six-role live attempt returned four valid role messages, then stopped at Groq Free-tier HTTP 429 on its fifth request. Six-role mock execution and semantic tests passed, but a complete six-role live trace remains unobserved; no mock data was substituted. The documented `pwsh -NoProfile -File .\scripts\verify.ps1` passed locked environment checks, 89 Python tests, frontend typecheck/build and five Chrome tests. A final backend rerun after sanitizer changes passed 89 tests. Vite's existing size and Lucide warnings persist. Full city operations, LangGraph coordination, supervisor review, events and experimental comparisons remain later phases. Government policy expressiveness, baseline scenario sensitivity, multi-day optimizer behavior and objective coverage remain explicit prerequisites before final research experiments.

**Gate:** stop for user Phase 5 verification. Phase 6 requires separate authorization.

### Phase 5 clean-checkout and Free-tier follow-up

A tracked-files-only temporary clone completed the documented Python and npm setup. Its verifier passed 88 Python tests with one expected skip for absent private course originals, frontend typecheck/build and five Chrome tests. The root backend suite passed 89 tests after the latest Phase 5 code changes. The first six-role live attempt reached four valid roles then hit Groq Free-tier HTTP 429; paced retries after the rate window reset again reached four roles but stopped at a community proposal outside verified reserve or withdrawal/refill bounds. The final paced run used five requests and did not call fairness. Six-role mock execution passed, but a complete six-role live trace is not claimed. The [verification record](phase5-verification.md) preserves the observed statuses and usage.

The three-role live communication gate remains complete. Do not substitute mock or partial six-role results for a completed E5 experiment. Further community-role prompt and bound work, a live fairness-role check, full LangGraph coordination and approval belong to the next authorized integration gate; the outstanding Phase 2–4 audit limitations remain prerequisites before final experiments. Stop after Phase 5 user verification.

## Phase 6 · Versioned workflow and supervisor review

Authorized by the user after Phase 5. Acceptance plan: implement the E3 single decision maker, E4 one-round six-role coordination and E5 six-role bounded critic loop with the same optimizer and independent validator. Persist a review-bound candidate and public audit. Reject stale or infeasible approvals, make commits atomic and idempotent, retain raw executed days, and publish ordered events. Verify mock routes, a capped live Free-tier route, matched initial conditions, previous-day memory, rejected/modified plans, parallel approval and the prior browser regression. Stop before Phase 7.

Implemented the LangGraph 1.3.6 candidate route with a default ten-request/two-revision cap. A role error or quota produces an explicitly labeled fallback candidate that still needs a supervisor. Validated numeric policy terms bound municipal per-home volume, tanker price/volume/slots and one community source's refill/withdrawal. SQLite stores distinct run IDs, context-bound plans, each review, idempotency decisions, exact source ledgers, household outcomes and ordered role/plan/commit events. REST and WebSocket endpoints expose this record locally. A rejected or modified candidate returns to its own day's coordinator with the reason; next-day prompts receive a small verified prior outcome summary. The city UI still shows the Phase 1 Day 0 snapshot; connecting it to committed events and supervisor controls is Phase 7.

The 35-second live request spacing and optional one-time invalid-output retry preserve the Groq Free-tier budget. Mock results remain labeled mock. No key or private research original is part of the implementation. See [workflow provenance](../data/provenance/workflow-v1.md) and [decisions](decisions.md).

Verification to date: the documented `pwsh -NoProfile -File .\scripts\verify.ps1` passed lock checks, 98 Python tests, TypeScript, production build and five Chrome tests. A later full backend rerun after the run identity, audit-event, concurrency and conflict-route checks passed **102 Python tests**. A one-request live E3 Free-tier call returned a valid coordinator proposal and independently feasible pending candidate; a final one-request call confirmed the corrected per-session run binding. A paced E4 Free-tier call produced all six live roles, including a bounded retry after an invalid community proposal; all seven calls and the independent reviewed projection completed with zero balance residual. Neither run committed water. [The verification record](phase6-verification.md) gives exact outcomes and limitations. Vite retains its existing large 3D chunk and Lucide directive warnings. Software Chrome verification still does not establish presentation-hardware frame rates.

Open limits: government group-priority text remains advisory although the municipal per-household cap is enforced. Baseline scenario sensitivity, optimizer behavior across multiple committed days and coverage of all research objectives still need their planned tests before full experiments. Phase 8 must implement matched cohorts, research exports and the fifteen ground-truth cases. Phase 7 must connect actual run events and review decisions to the 3D city, operations, agent room and supervisor views; Phases 8–9 retain the experiment lab, analytics, configuration/provenance and final integration work. No comparative research claim follows from this gate.

The tracked-files-only clean checkout installed the pinned Python and npm dependencies and passed its full verifier: **101 Python tests passed, one private-document integrity test skipped**, TypeScript/build passed and all five Chrome tests passed. The offline package caches lacked OR-Tools and one npm package, so the clean install fetched pinned artifacts with authorized network access. The private research originals were absent from that checkout by design.

**Next gate:** obtain user verification of Phase 6. Begin Phase 7 only after separate authorization.

## Phase 7 · Operational 3D city (in progress)

Authorized after the Phase 7 readiness audit. Plan: preserve the existing 100-home city and camera; expose versioned current-run state and actual backend metrics; make proposals observable while roles run; retain reviewed plans and decisions; add bounded supervisor modification, negotiation feedback, pause/resume/step/reset and E1–E5 mode access. Then connect typed client state, the six roles, review panel, status overlays, real infrastructure and executed-delivery animation. Keep Phase 8 cohort experiments and exports out of this gate.

Acceptance checks: no stock change before a feasible approved AI plan; exactly one commit per review; current-run snapshot and event replay agree after reload; 100 household IDs and zone counts persist; all displayed litres/costs come from executed backend records; tanker motion uses committed routes only; visual speed never changes a modeled day; pause/reset and stale/duplicate review work; E1/E2 are labeled offline; live Groq, mock and fallback remain distinct. Run backend regression, TypeScript/build, Chrome E2E including approval/rejection/reconnect/animation, clean-start, and one capped live E5 attempt if the Free-tier quota permits. Capture actual browser screenshots and report any limitations.

Phase 7 implementation now includes a current-run versioned snapshot and durable candidate/decision history; progressive persisted role messages; bounded negotiated policy and structured supervisor changes; E1/E2 offline and E3–E5 mock/live execution through the same human gate; pause/resume/step/reset; and a typed event-driven React city. The existing 100-household camera/inspection flow is retained. Current outcomes, ledgers and metrics come from executed backend days. The map adds source facilities, schematic pipes, satisfaction rings and tanker route replay triggered by a committed event. The [Phase 7 verification record](phase7-verification.md) includes screenshots, commands, actual checks and limits.

The documented verifier passed pinned dependency checks, **111 Python tests**, TypeScript, a production build and **8 Chrome E2E tests**. The browser exercised all 100 roof picks, six mock roles, an unchanged preapproval stock map, a feasible approval with actual tanker routes and zero water-balance residual, an offline E2 approval, a structured modification and re-optimization, pause/resume, rejection, reload and event reconnection. Software Chrome does not establish performance on the presentation computer. Vite's pre-existing large-chunk and Lucide warnings remain.

A fresh tracked-file checkout installed the pinned Python and npm dependencies, then passed the same verifier: **110 Python tests passed, one private-document integrity test skipped**, TypeScript/build passed and all **8 Chrome tests passed**. One npm artifact was absent from the offline cache and fetched at its pinned version. The clean checkout contained only the public checksum manifest under `docs/source`. A slow software-rendered camera anchor and a transient Chrome screenshot error appeared in earlier clean attempts; the final clean run passed after preserving the same visual assertions with a longer startup wait.

Two capped live Groq Free-tier E5 attempts were incomplete and never approved. The first used four real requests and validated coordinator and household before two tanker prices failed semantic validation. The second used six real requests and validated coordinator, household, tanker and government before two community requests exceeded verified bounds. Both ended as explicitly labeled unapproved fallback candidates; no HTTP 429 occurred and provider-reported cost is unknown. The earlier six-role E4 live result remains valid separate evidence. A full live E5 exchange, government priority expressiveness, baseline scenario sensitivity, multi-day optimizer behavior and complete objective coverage remain open before final research experiments.

**Gate:** stop for user Phase 7 verification. Phase 8 experiment lab, matched runs, exports and fifteen ground-truth cases require separate authorization.

### Phase 7 interface and local server repair

The reported `Not Found` was an HTTP 404 from the old Uvicorn process on port 8000: `/api/v1/health` and `/api/v1/snapshot` returned 200, while `/api/v1/config/capabilities` and `/api/v1/runs` were absent from its in-memory route table. The process had started before the Phase 7 API routes were added and did not use `--reload`. The client stopped startup on the first 404, leaving Day 0 in `connecting` and disabling run commands. After confirming that PID 22420 belonged to this repository's Uvicorn command, it was restarted as PID 20152. The health, snapshot and capabilities endpoints then returned 200. An actual Chrome smoke run on port 8000 connected, paused, resumed, stepped an E5 mock day, approved its feasible plan, reached Day 1 with 100 households and a 0 L system residual. The run was synthetic and did not call Groq.

The surrounding interface now places view toggles, day/mode/status, Step, Pause/Resume and Operations in the header. The left overview and viewport camera controls remain accessible, while an on-demand operations sheet and fixed error toast replace the floating top-right stack and raw error badge. Startup retries a failed API connection every five seconds; explicit Retry is also available. The `Canvas` component, 3D scene, lighting, terrain and camera implementation were not changed. [Day 0 HUD](operations-hud.png) and [approved Day 1 supervisor sheet](operations-hud-supervisor.png) are actual port-8000 browser captures.

Final `pwsh -NoProfile -File .\scripts\verify.ps1` passed the offline locks, **111 Python tests**, TypeScript, the production build and **all 10 Chrome E2E tests**. The browser set includes all 100 roof picks, camera and touch layouts, stale-route recovery, header/viewport geometry, pause/resume, six-role mock E5 approval and actual tanker routes, offline E2 approval, modification/rejection and reload. The additional port-8000 smoke run confirmed actual Day 1 execution and water conservation after restarting the stale server. Early verifier attempts found and fixed a duplicate live-region role, missing mode label and short browser startup wait; the final full run is green. Vite's existing large-chunk and Lucide directive warnings remain. No live Groq call or Phase 8 work was made for this interface repair.

### Comprehensive Phase 7 audit

Reviewed AGENTS.md, the blueprint, all three private local research/course originals, the Phase 2–4 audit and the Phase 7 readiness report. The [requirement-by-requirement audit](phase7-audit.md) records code locations, observed results, screenshots, limitations and the **CONDITIONALLY READY** decision. The audit did not implement Phase 8.

The documented verifier again passed locked dependencies, **111 Python tests**, TypeScript, production build and **10 Chrome tests**. A separate focused Chrome visual test passed after correcting its mistaken exact-six-message assertion: six roles produced ten valid public messages because critic revisions occurred. Eight actual screenshots show the initial map, configuration, running status, messages, review, committed replay and a Day 1 household. The captured delivery frames changed within the city canvas over 1.8 seconds. Software WebGL does not establish presentation-hardware performance.

An isolated API audit ran E1–E5 in four matched scenario/seed blocks for two days each: **20 runs, 40 audit-only approved days** with identical opening stocks and exogenous calendars within blocks, zero source/system balance residuals, and rejected duplicate execution. E1/E2 were offline; E3–E5 were mock. The [40-row summary](phase7-audit-matched-v1.csv) is public; full raw JSON and SQLite remain ignored locally. This is synthetic verification, not a research superiority finding or human-reviewed cohort.

A new capped Free-plan live E5 attempt reached four validated roles (coordinator, household, tanker, government), then rejected two community responses above verified withdrawal/refill bounds. Six genuine requests, no HTTP 429, **zero committed days** and no fairness call; the fallback candidate was not approved. Its ignored local trace is preserved. Live multi-day E5, enforceable government group priority, broad objective coverage, E1 scenario sensitivity and dynamic municipal/community flow visuals remain outstanding. The original private documents and earlier experiment outputs were preserved; audit scripts now refuse to overwrite their v1 evidence.

**Exact next gate:** user review of the Phase 7 audit and a decision on remaining Phase 7 gaps. Do not begin Phase 8 until separately approved.

### Phase 7.5 · Interactive city and agent workspaces

**Redesign PASS across verification runs. Conditional readiness for the next gate.** See the [verification matrix and screenshots](phase7.5-verification.md) and [live audit](phase7.5-audit.md).

Implemented the light visual identity, persistent navigation, city layers and day timeline, run setup, six-role event diagram, recorded replay, decision review, committed analytics, searchable audit history and a read-only lab outline. Added optional server-enforced horizons, an archive and trends API, projection evidence, message links between role inputs and outputs, and bounded community proposal corrections. Removed the three gesture hints. Hidden workspaces suspend map rendering.

119 backend tests, typecheck and production build passed. All 12 Playwright cases passed across the full attempt and focused reruns. The first full pass had three failures. Two mock attempts produced solver UNKNOWN and remained unapproved. The final supervised mock E5 run completed both days with zero balance residuals. Visually reviewed seven workspaces at three desktop sizes plus inspectors, playback and delivery frames.

The original Free-plan evidence is preserved. Six roles generated live Day 1 and Day 2 proposals. The owner approved Day 1 only. The second proposal is independently feasible, the critic requested revision, and the plan remains pending. Government priorities and affordability concerns are advisory. Baseline sensitivity, optimizer coverage and resource variability remain documented research limitations.

**Next gate** — owner review of Phase 7.5. A decision on the pending live plan is separate from approval to begin Phase 8.

### Final Phase 7.5 gate

**READY for Phase 8 development after explicit authorization. Formal data collection is BLOCKED pending the protocol decisions in the [audit](phase7.5-audit.md).** No Phase 8 implementation has started.

- The owner approved the precise live E5 Day 2 candidate despite the preserved Revise verdict after two revisions. Event 2285 committed exactly once. All 106 accounts balanced and the city and history matched. Day 2 left 4,216 L unmet across 34 homes. Equity remains PARTIAL. This is successful live multi-day execution with unresolved concerns. Day 3 was not started.
- A distinct unapproved live run demonstrated 11 genuine context events, 11 calls, six roles, 15 distinct communication links, an inspector self-reference and 56 timeline entries. A canceled live confirmation left no decision. Replayed the owner's completed Day 2 separately.
- The uninterrupted verification suite passed all 119 backend and 12 browser tests, typecheck and production build. Verified 21 desktop workspace and resolution combinations. Default Intel graphics sustained about 32 animation callbacks/s in the orbit sample. Forced software rendering is unsuitable for a smooth presentation.
- Clarified rule-based marker attribution and advisory critique. No experimental semantics were changed. Historical solver timeouts, incumbent variability, advisory equity policy and limited objective coverage remain documented. See the [final verification and captures](phase7.5-verification.md).

**Next step** — await the owner's Phase 8 decision. Do not advance the live run.

## Phase 8 · Research Laboratory development

**Ready for owner verification. Formal collection and Phase 9 remain blocked.**

- Added isolated pilot scheduling and recovery, immutable block matching, E1–E5 projections, independent checks, human-gated live reviews, a five-view laboratory, matched analytics, 15 versioned fixtures and checksummed local archives.
- Repeated a seven-day moderate pilot for seeds 17, 42 and 73. E1/E2 were offline and E3–E5 mock. Both batches completed 105 arm-days. Each had 11,130 balanced account-days, 21 optimal and 84 feasible solver outcomes. No plan or projection differed between batches. The mock E5 revisions produced the same outcomes as E4. No fresh Groq results or charges.
- All 127 backend tests, 13 browser tests, dependency checks, typecheck and build passed. 45/45 mock and guard checks passed. Inspected nine desktop captures. Raw evidence stays under the ignored experiments/outputs/lab-v1 folder.
- The formal cohort, equity and objective policy, supervision, E6, solver settings and Free-tier workload await the owner's decisions. Multi-batch live analysis, human review consistency, limits and variance require confirmation. No formal data, operational city approval or Phase 9 work was started.

**Next step** — review the [protocol](phase8-protocol.md), [audit](phase8-audit.md) and [verification evidence](phase8-verification.md). Obtain explicit research decisions before any formal collection.

## Phase 8 refinement · recovered and verified

**READY for owner review of pilot-v2. Formal collection and Phase 9 are BLOCKED pending explicit approval.**

- Integrated E6, common and role-based tie-break sensitivities, reviewer IDs and explicit overrides, workload estimates and immutable matching. Preserved all v1 evidence. The [amended scientific protocol](phase8-protocol.md) supersedes the earlier proposal.
- All 72 engineering arm-days across six scenarios completed. 44 OPTIMAL and 28 FEASIBLE solves. All 7,632 account-day checks closed. The one-litre case showed both allocation changes and no-ops with identical primary outcomes.
- The owner confirmed Groq Free access. The two-day seed 42 moderate block completed E1–E6. All 32 genuine live calls were valid. Recorded 61,953 prompt and 6,164 completion tokens. No inference was repeated during recovery. E3 Day 2 was already approved. The owner separately overrode E4 and E5 Day 2 Revise verdicts, with both E5 revisions and all historical concerns retained. All 12 days were validated, six by human review after validation and six by offline projection. No further pilot day is pending.
- Frozen comparison 51b4f57f combines four source batches. E3 and E6 projected identical outcomes. E5 repeated the same Day 2 plan in both revisions. A one-seed feasibility result cannot establish AI superiority. Supervision times include the interruption. The 750 L capacity floor needs reporting.
- Full locked checks, 133 backend tests, typecheck, build and 14 browser tests passed. All 45 mock and safeguard checks remain green. [Verification and screenshots](phase8-verification.md) and [audit](phase8-audit.md) include the initial locator timeout, corrected results and remaining limitations. Six private ZIPs with 181 verified payloads are indexed in [archive checks](phase8/refinement/archive-checks.json).

**Next step** — review the proposed three-seed, three-day exploratory live cohort, six-scenario offline engineering campaign and separate S2/B4/A5 live behavioral screen. Obtain explicit approval before any new live campaign or formal collection. No Phase 9 work.

## UWI-F01 · 28 December 2026

The owner approved the offline engineering design and preparation of the live study. The [protocol](phase8-protocol.md), [audit](phase8-audit.md), [verification report](phase8-verification.md) and [aggregate evidence](phase8/formal/) supersede the preceding request for protocol approval.

- All 2,520 primary observations, 144 sensitivity observations and 42 replication observations passed independent projection checks. All 286,836 account balances closed. Mock E3 and offline E6 matched on 419/420 projections. Mock E5 repeated a single plan across all rounds on 417/420 days. Both tie-break variants worsened Lower total coverage in the affected condition. Retain all wall-clock anomalies and avoid general runtime or superiority claims.
- Truth-v1 passed 45/45 checks. The separate S2/B4/A5 behavior harness and 18 exploratory trajectories are sealed. No live observations, API calls, qualitative ratings, approvals or charges in this campaign. All 142 Python and 14 browser tests passed with typecheck and build. Two test-server connection reset warnings remain documented.
- Local records under `experiments/outputs/UWI-F01` include the sealed design, engineering and exploratory stores, source archives, analysis and `UWI-F01.zip`. Read status without reinitializing a running store. Do not repeat completed or uncertain attempts.

**Next gate** — obtain owner approval and current Free plan and remaining quota confirmation before the first seed 201 window. Require each individual decision, including controls. Seek separate permission for the six-case-mode screen and any expansion. No Phase 9.

## Phase 8 checkpoint before Phase 9

**Collection suspended by owner on 28 December 2026.** Phase 8 software and offline engineering are complete. Formal live collection and behavioral evaluation are postponed. E1 seed 201 Days 1 and 2 were human-approved. Day 3 is pending review. No formal inference was attempted. The preceding freeze counts are historical. See [checkpoint and resumption](research-resumption.md).

## Phase 9 · Classroom integration and verification

**Complete for owner review.** The plan was to preserve the campaign first, isolate practice activity, demonstrate genuine agent playback and a supervised mock allocation, then verify all workspaces and document recovery. See the [audit](phase9-audit.md), [test results and screenshots](phase9-verification.md), [manual](Urban%20Water%20Intelligence%20-%20User%20Manual.docx) and [classroom walkthrough](presentation-guide.md).

- Implemented the keyless presentation launcher, archived Groq selector, staged playback with receipts, teaching shortcuts, configuration help, shared visual refinements and optional laptop rendering. The research engine and locks are unchanged.
- Verified 142 Python tests, typecheck, production build and 14 browser tests. Separate walkthrough verified both practice workflows, 45/45 ground-truth outcomes, a 12-row saved comparison, genuine read-only playback and 32 screenshots. Reviewed all 24 Word pages. No fresh Groq calls.
- Rechecked 62 checkpoint files, all eight SQLite stores and the original campaign archive. UWI-F01 remains suspended with two approved E1 days and Day 3 pending. The [next authorized research step](research-resumption.md) will be individual review of that existing projection. Do not regenerate it.
- Remaining limits include host-specific performance, incomplete assistive-technology coverage, historical gaps in event detail and the need for a private backup on another device. Live inference, behavioral evaluation and Phase 10 require new approval.
