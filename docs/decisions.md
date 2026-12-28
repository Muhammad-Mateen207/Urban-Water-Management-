# Decisions · Phase 0

These choices apply to the foundation. Revisit package compatibility at each implementation gate.

1. **Preserve the source record.** Use lowercase `docs/source` for case-sensitive checkouts. The public repository contains the source manifest. Keep the three original course files and the initial private history local. Push verified modules to GitHub after reviewing the staged content and checking the history for private files.
2. **Use the finalized interaction model.** The architecture document suggests a dashboard and the lecture demonstrates CrewAI. The approved direction uses a fully 3D browser city, LangGraph and a separate deterministic Python model. The [architecture](architecture.md) keeps all nine stages and adds the sixth role as a critic alongside independent validation.
3. **Separate entities and roles.** Start with 100 synthetic households across E-9, F-11 and I-8 (34/33/33) with income variation in every zone. Preserve the total when adjusting the split. Start with three tanker operators, two community tanks and one municipal system. Model time advances in days.
4. **Keep local operation offline.** No provider is active. The eventual first live candidate is Groq only with verified free access. No model is preselected. Other providers require opt-in. The initial future live ceiling is eight requests per day including retries, at the low end of the blueprint range. Stop or report explicit fallback on exhaustion. Paid budget stays zero.
5. **Use integer ledger units.** Litres and paisa support exact conservation and budget checks. Define scaling for fractional tariffs before using them. See [data contracts](data_dictionary.md).
6. **Install by phase.** Match this host's CPython 3.14 and Node 24 series. Pin uv in the bootstrap and project metadata. Keep separate tool and project environments and commit both dependency locks. Use pytest and strict TypeScript for Phase 0. Before integrating FastAPI, React, 3D libraries, Playwright, OR-Tools, LangGraph, NumPy, Pandas or Plotly, check their official documentation and compatible versions, then update the relevant lock. SQLite is available via Python. No compatibility claim for deferred packages.
7. **Keep evidence distinct.** The instructor's hostel examples are teaching material. Use mathematical ground truth for water quantities and independent checks. Only measured runs may populate paper tables. Credits for any future visual assets must record origin, license, author and modifications before inclusion.

## Phase 1 · City explorer

- Serve the compiled frontend and two read-only endpoints from one loopback origin. Keep the Vite proxy for development. Avoid remote assets or a provider key. Use Pydantic for server records and Zod to reject malformed snapshots before rendering.
- Seed 42 is the reproducible default. Synthetic assumptions, bands and units are recorded in [city-v1](../data/provenance/city-v1.md). Entity streams keep variation independent of rendering. No day advances or service quality indicators exist at this stage.
- Use an orthographic camera so individual roofs remain identifiable at both ends of the scene. Group original geometry into shared batches, cache static shadows and render on demand. The coastal island is a fictional arrangement of lots, without GIS or measured neighborhood characteristics.
- The visual revision retains all household coordinates. Building style, foliage, tank appearance and parked vehicles vary independently of financial and water attributes. Street-facing focus follows the existing lot orientation. Golden hour is a lighting preset and Auto orbit is opt-in. Neither advances a simulation tick.
- Original mesh and material work lives in `frontend/src/city`. Facade textures, solar grids, paving, palms, vehicle shells, sails, shoreline geometry and the coastal water shader are generated locally. No remote texture pack or model is required. See [BufferGeometry](https://threejs.org/docs/pages/BufferGeometry.html), [CanvasTexture](https://threejs.org/docs/pages/CanvasTexture.html) and [React Three Fiber rendering hooks](https://r3f.docs.pmnd.rs/api/hooks).
- Camera focus is interruptible, uses a short reduced-resolution transition and respects reduced-motion preferences. A timer applies the final pose independently of render frequency. Static views use the regular display pixel ratio and render on demand.
- All procedural assets and the water mark were drawn in this project. Manrope (The Manrope Project Authors, OFL 1.1) and Lucide icons (Lucide contributors, ISC with Feather credits) are bundled from pinned npm dependencies. Vite writes dependency notices to `dist/licenses.md`. The README screenshot comes from the actual Chrome test.
- Use the installed Chrome channel for Windows E2E, with software WebGL confined to test launch settings. Application code remains strict. TypeScript skips checking third-party declaration internals because three-stdlib loader declarations conflict with the installed Three.js types. Keep the application contract assertions.
- Followed the official [FastAPI](https://fastapi.tiangolo.com/tutorial/query-param-models/), [Starlette test client](https://starlette.dev/testclient/), [React](https://react.dev/reference/react-dom/client/createRoot), [R3F](https://r3f.docs.pmnd.rs/api/events), [Drei](https://drei.docs.pmnd.rs/controls/introduction), [Three.js](https://threejs.org/docs/pages/InstancedMesh.html), [Vite](https://vite.dev/config/build-options.html) and [Playwright](https://playwright.dev/docs/test-webserver) references. Pinned the test client to httpx2 after the installed Starlette warned about plain httpx.

The three town names are fictional and fixed across seeds. Results describe the modeled towns only.

E-9, F-11 and I-8 are identifiers in a synthetic coastal layout. Civic buildings and landscaped public spaces provide visual context. The 100 residential profiles supply the modeled population.

Phase 3 defines E1 as a fixed 75 L municipal quota in household ID order and E2 as predefined household, municipal, community and tanker responses. Both submit candidate transfers to the Phase 2 numerical feasibility check. Metrics use executed delivery, consumption, charges and account balances. The full policy definitions and denominator choices are in [baselines-v1](../data/provenance/baselines-v1.md).

Phase 4 uses pinned OR-Tools CP-SAT with integer quantities, explicit time limit and reported status/bound. Objective weights derive from bounded inputs so essential consumption precedes first-half household access and cost. An independent validator recalculates transfer and ledger feasibility before any projected metrics. The public plan remains a candidate for a later review gate. See [optimization-v1](../data/provenance/optimization-v1.md).

Phase 2 uses a pure offline daily transition over immutable opening stocks. Integer litres and paisa give exact balance checks. All refills are internal municipal transfers. Household consumption occurs after delivery and within-day storage checks. The reproducible fixture and synthetic logistics assumptions are documented in data/provenance/water-v1.md.

## Phase 2–4 audit decisions

- Bind `State` to the exact synthetic city, resource settings and scenario through a context hash. The day transition, optimizer and reviewer reject state from another environment, even when account IDs coincide.
- Bind a candidate plan to its opening day and stock fingerprint. The independent reviewer rejects same-day opening-stock changes. This is an offline stale-plan guard; a persisted versioned approval and exactly-once commit remain Phase 6 work.
- Reject malformed opening balances before CP-SAT model construction. Preserve integer-litre and paisa units and explicit solver status.
- Publish the small synthetic pilot as verification evidence with full local raw records and committed per-run summaries. Do not use it for a superiority or city measurement claim. Mark government policy controls and ancillary objective coverage as partial in the [audit](phase2-4-audit.md).

## Phase 5 provider and role slice

- Keep the runtime provider explicit. The deterministic mock runs offline; Groq requires a local Free-plan key and an explicit `--mode live`. A failed live request never becomes a mock success.
- Give each role its own public Pydantic schema and read-only evidence allowlist. The backend stamps trusted run/day/role identity around model-owned fields. Independent semantic checks reject unsupported amounts, prices, references and claims before any later optimizer integration.
- Use Groq's documented strict JSON-schema mode for the pinned default GPT-OSS 20B model, followed by Pydantic and state-bound checks. A named application User-Agent resolves the observed HTTP 403 from Python urllib's default header. Record HTTP status and a short redacted error message without retaining raw error bodies or keys.
- Keep Phase 5 as a bounded communication fixture. The six-role projection remains uncommitted. Full LangGraph flow, review, exactly-once execution and frontend event integration stay in Phases 6–9. Track the four Phase 2–4 audit limits until resolved before final experiments.
- Apply a 35-second minimum gap to optional six-role live requests after observing the Groq Free-tier token-per-minute limit. Stop on a quota or invalid community proposal; never auto-clamp model terms or replace a missing live role with mock output. Preserve the incomplete trace for later prompt and policy-bound work.

## Phase 6 workflow and review

- Pin LangGraph 1.3.6 after checking the current Graph API and Python compatibility. Use its graph for bounded candidate generation and critic routing. Keep durable run and supervisor transactions in local SQLite, where `BEGIN IMMEDIATE`, a unique day record and idempotency keys guard the physical commit.
- E3 uses one coordinator model call as the sole policy decision maker; E4 uses the six roles once; E5 permits at most two critic-driven coordinator revisions. All three submit to the same solver and independent physical validator. A reviewer must explicitly approve even a fallback. The prior committed day's verified outcome summary is supplied to the next day.
- Apply validated numeric policy terms to the solver: tanker price ceiling, operator volume and slot offers, one community source's withdrawal/refill and a municipal per-household cap. Keep group-priority text advisory until a tested objective or constraint interpretation is frozen for experiments. Preserve the other outstanding Phase 2–4 audit limits before final research runs.
- Publish ordered role, plan and commit events over local REST/WebSocket paths. Keep Phase 7 responsible for binding the 3D city and supervisor controls to these events. Store the executed ledger locally and continue ignoring local SQLite and private source documents in Git.

## Phase 7 city operations

- Use a versioned run snapshot for the city and keep `/snapshot` as the original seeded Day 0 contract. The backend supplies current household stocks, executed outcomes, zone totals, source stocks and metrics. Client colour and text are derived from those records; animation begins only after `plan_committed`.
- Persist each review candidate and decision in SQLite. Broadcast role calls and public messages immediately as separate ordered events. A reconnect replays the durable log from its cursor. Close SQLite connections after each transaction so a Windows checkout can be verified and cleaned safely.
- Use one supervisor gate for E1–E5. E1/E2 are labeled offline rules; E3–E5 are explicitly mock or live. A structured modification changes bounded policy terms and requires a new optimization and independent review. It never edits stock or a transfer directly. Keep pause as a gate on starting a new day; it does not cancel a provider request already in flight.
- Add source structures on dedicated procedural utility blocks and a schematic pipe layer. The visible tanker vehicles follow only the committed road paths recorded by the daily model. Visual speed changes replay time only. Preserve the original household coordinates and camera controls.
- Keep the browser as a single supervised run. Matched cohorts, exports and the fifteen ground-truth cases remain Phase 8. A failed or incomplete Free-tier live call retains its status and never becomes a mock result.

## Phase 7 interface repair

- Keep the existing `Canvas`, scene geometry, materials, lighting and camera implementation. Place view toggles and the run dock in the application header. Keep the overview collapsible and camera tools at the viewport edge; show the operations sheet only when requested.
- A 404 from Phase 7 capabilities or run routes is reported as an outdated local server. The client retries startup every five seconds and offers an immediate Retry action. A missing route cannot be fixed in the browser: restart the loopback Uvicorn process so it loads the current FastAPI routes.
- Keep execution status and provider mode visible in the dock. Only backend run/snapshot/events update the day and water state; the error toast and UI controls do not invent deliveries. Preserve the human approval gate.

## Phase 7 audit disposition

- Keep the audit's two-day E1–E5 API cohort separate from research experiments. Its automated approval is a test protocol, and E3–E5 outputs are mock. Preserve the raw local traces and publish only the small labeled summary and screenshots.
- Retain the community-role semantic bound. The capped live E5 attempt failed it twice; do not clamp the model's output, substitute mock responses or claim that a full live E5 day completed.
- Mark the Phase 7 gate conditionally ready for Phase 8 planning, with full live E5, enforceable government group priority, baseline sensitivity, optimization objectives and dynamic municipal/community visuals recorded as unresolved acceptance or research concerns. Phase 8 still requires explicit user approval.

## Phase 7.5 · Supervised workspaces and event evidence

- Keep one active run session, cursor and mounted map across the seven workspaces. Hash navigation permits direct local links without introducing a router dependency.
- Use Warm Alabaster, Paper and Sand as surfaces, Pine and Moss for infrastructure, Gold for cautions and Vermilion for agent activity and proposed interventions. Instrument Sans Variable and Space Mono ship locally through pinned Fontsource packages.
- Draw links from supplied message IDs. New calls report context receipt and processing start. Earlier records can establish fewer links. Replay advances only a display cursor. The public rationale is a model statement and may differ from measured results.
- Show proposal metrics only after the backend independently validates a projected day. Use static diamonds for potential recipients and animate only committed transfers. Keep pending, rejected and historical states separate.
- Enforce optional duration at atomic work reservation. Existing records keep the original unbounded horizon. Auto start has no decision authority. The live supervisor confirms each action.
- Keep group priorities and affordability concerns visible as advisory inputs. Preserve the existing optimizer and comparator definitions for protocol review before experiments.

## Final Phase 7.5 verification gate

- Keep the original public critic statement, revision records, independent metrics and human exception decision separately auditable. The owner approved only the specified second day. Feasibility and human acceptance do not establish equity.
- Use an explicit offline legend and gold diamonds for rule-based proposals. Direct self-references appear as prior recommendations in the inspector, outside the inter-role edge count.
- Preserve the five-second solver limit, baseline rules, stakeholder influence and objectives during this gate. The ten-second diagnostic is a separate trial. Freeze execution budgets, failure accounting and research policy before collecting formal results.

## Phase 8 · Developmental laboratory

- Use a local single-worker SQLite queue isolated from operations. Keep every attempt and its public evidence. Stop a trajectory after a failed, rejected or interrupted attempt. Resume only admissible independent work under the same frozen inputs.
- Reuse the existing E1/E2 policy engines and E3–E5 workflow. Keep the city solver defaults. Lab defaults use one worker, seed 1, 0.30 deterministic work and a 10-second safety cap. This is a proposed formal setting.
- Use validated offline and mock projections for development only. A live lab proposal requires an explicit human decision bound to its review, plan, version and idempotency key. It cannot commit an operational day.
- Preserve the original objectives and advisory group signals. The additional tie-break and E6 remain proposals. The [approval gate](phase8-protocol.md) covers human supervision, effects, inference budgets, seed precision and failure handling.
- Use SVG for printable local charts, the existing React shell for comparison, and standard-library CSV, JSON and ZIP for traceability. No new runtime dependency or paid service.

## Phase 8 refinement · pilot-v2

- The owner authorized E6 and a two-day feasibility check after verifying the Free account. Keep E6 research-only with the identical solver and no AI policy. Preserve E1–E5 and all earlier records.
- Keep the original hierarchy in the primary analysis. Investigate common and validated role signals in separate protocols with a fourth tie-break only after proven optimality. Preserve the original incumbent on a no-op and report the extra solve.
- Record research projections separately from operational execution. All live plans require explicit approval. Structured review codes distinguish acceptance, rejection and a deliberate critic override. The pseudonymous reviewer code identifies a local record without authenticating identity.
- Freeze cross-batch comparisons over disjoint complete grids. Preserve interrupted and unsuccessful trajectories, original coordinates, observed calls and missing values. Use elapsed review wait separately from provider latency.
- Do not redefine the daily storage model after observing the seed 42 capacity gap. Report this structural floor and consider separate stock-timing sensitivity only after approving a new protocol.

## Phase 8 · UWI-F01 · 27–28 December 2026

Freeze the separate engineering study on engine 79d0e25f and the approved objective, solver and supervision settings. Preserve seed 42 as feasibility only. Keep the 144 signal checks at the arm-day level and 42 replication slots separate from the 2,520 primary slots. Use one global lock and segregated local databases under the protocol ID. Publish only scripts, design, reports, charts, checksums and aggregate summaries. Raw ZIPs and reviewer data remain local.

Retain all reported solver durations and schedules, including combined seed 107. Present medians alongside raw means. Never label the equity score as a welfare improvement without checking group outcomes. Preserve exact policy and transfer equality checks. No changes to model rules follow from these results.

Counterbalance the queued exploratory modes using three cyclic rotations. Use human review for all arms. Each confirmed quota window and each eligible decision are separate. Freeze a distinct six-observation constrained behavior screen and first-answer assessment before quota use. No live authorization was inferred from earlier approvals. See [protocol](phase8-protocol.md).

## Phase 9 · Presentation and evidence boundaries

1. Suspend UWI-F01 at the existing pending review before any presentation changes. Preserve the controller revision, original protocol archive, live feasibility comparison, decisions and negative results. Use the [resumption procedure](research-resumption.md) only with authorization.
2. Keep normal operation, browser regression and classroom rehearsal on separate stores. The presentation launcher removes its own key and copies only the selected historical recording and comparison from a verified local checkpoint. No model, solver, prompt, agent contract, review rule or dependency lock changed.
3. Label historical activity by recorded provider evidence. Playback is read-only and uses the original event order. A scripted demonstration and an approved synthetic day illustrate the workflow without making a live research claim.
4. Preserve the city design. Use optional resolution reduction on laptops, responsive spacing, clearer guidance and keyboard playback. Keep the verbatim receipt screenshot and databases private. The newly authored manual uses synthetic application screenshots and original diagrams.
