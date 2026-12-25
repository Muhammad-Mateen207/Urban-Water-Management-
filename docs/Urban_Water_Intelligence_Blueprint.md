# Urban Water Intelligence
## Final system architecture, implementation roadmap and research protocol
**Research title:** An Agentic AI-Based Framework for Equitable and Adaptive Urban Water Distribution Under Scarcity  
**Course:** Agent Based Modelling — UET Lahore  
**Status:** Approved project direction; implementation and empirical validation have not started.

## 1. Design brief and source traceability

This specification consolidates the research proposal, architecture document, instructor lecture and final user decisions. It is a development specification, not an empirical paper or a claim of research success.

| Source | Required features carried forward |
|---|---|
| Project_Research.pdf, particularly pp. 5, 8–9 | Household-level inequality, municipal allocation, private tankers, community storage, adaptive coordination, affordability, three comparable approaches, seven outcomes and caution about generalization. |
| Urban_Water_Agentic_AI_Architecture_.docx | Coordinator, four stakeholder categories, deterministic optimization, independent validation, human review, nine-stage loop, audit and shared memory, provenance and repeatability. |
| Lecture Final AM.docx, parts 2–4, 6–10 | At least three specialized agents, role/goal/backstory/tasks/tools, communication, memory, evaluator, explicit architecture and framework, relevant dataset, original results, comparisons including single-agent baseline, latency, tokens, cost and error tracking, honest limitations. |
| Final user selection | Fully interactive 3D synthetic Karachi-inspired city, 100 households, six AI roles, hybrid method; zero paid API budget. |

The lecture's hostel example uses 15 test queries in standard, boundary and adversarial categories and an LLM judge. We adapt that design to water-management test cases, use mathematical ground truth for quantities, and treat a judge as supplemental for qualitative explanations. CrewAI is a teaching example; the lecture explicitly permits other frameworks. No original literature citations have been independently reverified for this specification; verify them before paper submission.

### 1.1 Final scope

- 100 persistent household agents, suggested distribution: Lyari-inspired 34, Orangi-inspired 33, Gulshan-e-Iqbal-inspired 33. These allocations and profiles are synthetic, not municipal statistics or stereotypes.
- Initially three tanker operator entities, two community tanks, one municipal supply system; configurable. Household income categories are distributed across all neighbourhoods.
- Six distinct live LLM role profiles: coordinator, household representative, tanker representative, government, community storage and fairness/affordability critic. Python household/operator entities are individual ABM agents; the LLM roles reason about their aggregated or selected state and do not replace entity behaviour.
- One simulation tick = one day. Use a configurable horizon (initial demo seven days; pilot one–three days and longer experimental runs only after budget assessment).
- A fully 3D browser city with navigable camera, hit-tested households, roads, assets, truck route animations and data-linked water status. Stylized realistic graphics; no requirement for photorealism, fluid dynamics, or a real-world GIS reconstruction.
- No connections to actual municipal systems, personal household data or automatic real-world allocation.
- Groq preferred for development if free access is available; alternative provider optional only after explicitly enabling it. Never incur paid usage. Free quotas and model access can change.
- Main frontend React/TypeScript + React Three Fiber/Three.js/Drei; Python/FastAPI server; LangGraph; OR-Tools; SQLite; Pydantic; NumPy/Pandas; Plotly; Pytest and Playwright. Versions to be resolved from official docs and pinned at implementation. Use Git and lockfiles.

## 2. Architecture

Hybrid describes a centralized coordinator, collaborating stakeholder roles, sequential numerical and approval stages, and feedback loops. Runtime AI roles are separate from Codex (the developer assistant). The same hosted model may power all six roles via independently configured role prompts, contexts, tools and outputs; six separate API subscriptions or 100 calls per tick are not needed.

```mermaid
flowchart TB
  subgraph UI["Browser — React / TypeScript"]
    CITY["3D city: households, tankers, reservoirs, pipes, tanks"]
    CTRL["Scenario controls and simulation clock"]
    ROOM["Agent messages and proposal monitor"]
    REVIEW["Supervisor review: approve / modify / reject"]
    LAB["Experiment lab and research analytics"]
  end
  subgraph API["FastAPI — authoritative service"]
    REST["REST commands, snapshots, result exports"]
    EVENTS["WebSocket event stream"]
    JOBS["Run manager / background jobs"]
  end
  subgraph SIM["Python — deterministic ABM"]
    STATE["City state, household/operator behaviour, daily tick"]
    SCEN["Scenario inputs, seeded events, policy configuration"]
    POL["Interchangeable decision policies"]
    EXEC["Commit approved plan exactly once; update inventories"]
  end
  subgraph AI["LangGraph — live role orchestration"]
    CO["Coordinator"]
    H["Household"]
    T["Tanker"]
    G["Government"]
    S["Community storage"]
    F["Fairness critic"]
    CO --> H & T & G & S
    H & T & G & S --> CO
    CO -->|"structured terms"| OPT
    VAL --> F
    F -->|"recommend revision"| CO
  end
  subgraph SAFE["Deterministic feasibility and supervision"]
    OPT["OR-Tools allocation"]
    VAL["Independent constraint + equity validation"]
    GATE{"Approval and version check"}
    OPT --> VAL
    VAL -->|"feasible"| GATE
  end
  subgraph DATA["Persistence and research"]
    DB[("SQLite: versions, plans, events, approvals, results")]
    MEM["Bounded prior outcomes / shared memory"]
    MET["Metrics and reproducibility exports"]
    DB --> MEM --> CO
    EXEC --> MET --> DB
  end
  CTRL --> REST --> JOBS
  JOBS --> SCEN --> STATE --> POL
  POL -->|"agentic policy"| CO
  POL -->|"baseline policies"| OPT
  VAL -->|"failed validation"| CO
  GATE -->|"revise / reject"| CO
  GATE -->|"approved"| EXEC
  EXEC --> STATE
  REVIEW --> REST --> GATE
  STATE --> EVENTS --> CITY
  CO --> EVENTS --> ROOM
  VAL --> EVENTS --> REVIEW
  MET --> REST --> LAB
  JOBS --> DB
```

Baseline policies that do not use a coordinator route revision back to their own policy, not to an LLM. The diagram is a logical flow, not permission for a browser to mutate model state or for the AI to execute a plan.

### 2.1 Layers and responsibilities

| Layer | Responsibility | Boundary |
|---|---|---|
| 3D view | Scene, selection, animation, camera, overlays | Read server snapshots/events; never calculate actual allocations |
| UI control room | Live agent activity, scenario editor, approval and experiment controls | REST commands and typed data; never expose secrets |
| API / application service | Commands, state version checks, event delivery, jobs, exports | Validate inputs; isolate each run |
| ABM / environment | Demand, consumption, coping behaviour, water and finance ledgers, deterministic events | Canonical state; independent of renderer/model provider |
| Policy adapters | Fixed rules, traditional ABM, single AI, multi-AI variants | Return proposed policy/constraints, never commit |
| LangGraph | Role scheduling, shared context, bounded negotiation and stop conditions | LLM calls only here/provider adapter; approved tools are read-only |
| Optimizer | Produces feasible source-to-household allocations | Numeric source constraints, affordability, storage and route limits |
| Validator | Independent recomputation; checks all hard constraints and configured policy conditions | No LLM override |
| Human gate | Approve a specific immutable feasible plan or request changes | Reject stale, invalid or previously committed plans |
| Storage / research | Checkpoints, audit trail, provenance, metrics, runs and exports | Append-only decisions; no fabricated values |

### 2.2 Nine-stage cycle

1. Initialize a run from scenario, dataset, seed, model and policy configuration; freeze a daily state snapshot.
2. Coordinator observes state and previous day's actual outcomes and assigns tasks.
3. Stakeholder roles independently propose priorities, offers and reserve policy using verified state. Python entities compute demands, budgets and coping responses.
4. Coordinator reconciles proposals and identifies conflicts. Only affected roles revise if necessary, bounded by configured rounds.
5. Optimizer calculates quantities, feasible deliveries and costs.
6. Validator checks hard constraints, evaluates fairness and affordability. Fairness role interprets verified metrics and recommends revisions.
7. Supervisor reviews; approval is tied to plan ID and state version. Modify/reject triggers re-optimization; after the round budget, present a feasible candidate with remaining warnings or mark failed. Never execute an invalid plan.
8. Commit approved plan atomically, apply delivery outcomes and consumption, update stocks, balances and day counter.
9. Audit actual outcomes, update shared memory, publish new snapshot, and repeat if another day is requested.

For experiments, use a documented fixed review protocol: actual human approval, potentially applied to a batch of individually visible validated plans; or a clearly labeled automated evaluation-only mode using a predetermined review policy. The latter is a research comparator and not a claim of human-supervised live operation. Never silently bypass the interactive gate. Match supervision policy across comparison arms and report the protocol.

## 3. Agent specifications

Each role has a distinct identity, goal, backstory, task contract and tool whitelist. Tools return typed data (not raw secrets, unrestricted shell, or untrusted instructions), and outputs are recorded as public summaries and structured proposals, not private reasoning traces.

| Role | Goal and backstory | Inputs / tools | Output |
|---|---|---|---|
| Coordinator | City operations planner balancing essential access, cost and operational feasibility | Read snapshot, previous results, proposals, conflicts, policy options | Task assignments, conflict list, approved candidate policy weights within bounds, requested revisions |
| Household representative | Community advocate for heterogeneous households with limited budgets and storage | Read household summaries, unmet demand, affordability, selected profiles | Priorities, requests by group/household ID, budget concerns and source preference |
| Tanker representative | Logistics and market specialist balancing feasible service and operating terms | Read capacity, operating costs, allowed price bounds, route/service eligibility | Bounded price and quantity offers, eligible customers, time-slot proposals |
| Government | Municipal policy planner protecting essential access | Read municipal supply, eligible policy settings, group outcomes | Proposed rationing priorities, allowed subsidy/price-cap/reserve policy parameters |
| Community storage | Community reserve custodian maintaining resilience | Read stock, withdrawal/replenishment capacity and eligibility | Suggested withdrawals, reserves and replenishment priorities |
| Fairness & affordability | Independent policy critic concerned with inequity and financial burden | Read verified allocations, metrics, group comparisons and violations | Findings, evidence IDs, recommended corrections, pass/revise recommendation |

A fairness agent recommendation cannot override the independent validator or supervisor. No agent directly changes inventory. Use typed role-specific Pydantic schemas with IDs, scenario/day/state version, role, proposal fields with bounded values, concise evidence-linked rationale, status and error code. Unknown IDs, out-of-range terms, stale snapshots and invalid JSON are rejected; retry once within budget, then label fallback/failure. No hidden chain-of-thought logging.

### 3.1 Budget and provider strategy

- API key and model set in environment variables; .env.example contains placeholders only. Backend provider adapter with timeout, request/token ceilings, bounded retries, rate limiting, and locally stored usage metadata.
- Group household context by demand, shortage and income; send aggregate information and only exceptional profiles. No individual household API call.
- Start with one live round using role-specific calls (coordinator, four stakeholders, critic, with an extra coordinator reconciliation only as required); make a configurable daily call cap, e.g. 8–12 total requests including retry and revision. Set no paid-service credentials or automatic paid fallback by default.
- Cache only exact immutable inputs, model/version, prompt/schema version and sampling settings; identify cache hits and separate live, cached, deterministic fallback, and mocked results.
- Trigger negotiation on policy-relevant changes; cap revision rounds (initial default two, configurable). If a call fails, baseline/fallback remains available and the interface labels the mode. Never represent fallback as successful live AI.
- Record provider/model identifier, prompt hash, input/output token counts where reported, elapsed provider time, total coordination time, calls, retries, failures, cache/fallback counts, and actual cost or unknown. No assumption of perpetual free tier.
- Pilot budget estimate = experiments × days × observed calls/day (not all households); use real pilot usage to schedule subsequent runs. If quota exhausted, stop live cohort and report incompleteness; do not fill missing observations with mocks. A shared developer ChatGPT/Codex allowance is separate from runtime provider access.

## 4. Simulation and data model

### 4.1 Initial synthetic dataset

| Entity | Fields |
|---|---|
| Household (100) | ID, zone, position, occupants, essential litres/person/day, optional nonessential demand, daily equivalent income (PKR), water budget (PKR/day), private capacity and opening stock (L), source/service eligibility, behaviour parameters |
| Municipal source | Daily external supply (L), initial reserve if modeled, zone/pipe limits, outage state, tariff if any |
| Tanker operator (3 initial) | Source stock/external withdrawal, vehicle capacity (L), per-day trips and schedule slots, route/service eligibility, price (PKR/L), operating cost, permitted price range |
| Community tank (2 initial) | Capacity/stock (L), reserve policy, daily refill/withdrawal limits, eligible households, refill origin |
| Road graph | Stable node/edge IDs, positions, distances, travel/schedule weights, allowed routes |
| Scenario/run | Seed, horizon, all model parameters, policy ID, shock schedule, data/prompt/model/software revisions, supervisor mode |

Use a seeded generator and versioned CSV/JSON input manifest. Synthetic household records are not scraped, nor do they represent measured real families. For each material parameter record source or assumption, unit, year if known, geographic coverage, observed/estimated/synthetic status, rationale and limitations. Use the research PDF's context for parameter sensitivity, not as a license to claim invented values are measured. Keep configurable examples: one daily essential requirement such as 50 L/person/day may be a synthetic model setting, not an empirical Karachi estimate or universal health recommendation. Income and budget must use consistent daily units; do not presume all households in a named neighbourhood share one income type.

Daily events and demand draws use independent deterministic random streams keyed by seed/day/entity; pre-generate exogenous shocks so policies cannot change their sequence. Route graph, initial household profiles and resource stocks identical across paired comparisons. State is cloned, not carried from one experimental arm to the next.

### 4.2 Accounting and optimization

For household i, daily essential demand D_i = persons_i × essential L/person/day. Available household water A_i = opening private stock + usable incoming deliveries. Essential consumption e_i = min(D_i, A_i), with optional nonessential consumption only after essential needs as configured. Closing stock is A_i minus consumption and explicit household losses, capped by feasible storage; don't confuse water delivered with water consumed. Unmet essential demand u_i = D_i - e_i.

Use a ledger with external inflows, transfers, consumption, physical losses, usable retained inventory and withdrawals. Transfers among internal reservoirs/tankers/tanks/households cancel when checked system-wide:

opening stock + external inflows = closing stock + total consumption + physical losses + explicit outflows.

Do not add water transferred into a tanker or community tank again as new external supply. Report undistributed usable stock separately from physical wastage. Check individual source/tank balances and nonnegative quantities. Enforce household storage and daily use capacity, tanker route eligibility/schedule/trips/capacity, municipal network capacities, household budget and reserves. If a subsidy is introduced, explicitly account for its funding, payer and cap. Never spend more household or public budget than allocated.

Define integer litres and integer paisa internally, or an explicitly documented scaling/rounding system; test tolerances. OR-Tools linear/integer allocation can assign municipal, tanker and storage flows, schedule feasible tanker deliveries and account for replenishment. Optimize lexicographically or through documented bounded weights: essential unmet demand first; fairness and affordability next; distribution cost and operational efficiency after. Policy weights and tie-breakers recorded. Do not assume a solver's first feasible plan is optimal; store solve status, timeout and gap if available. Revalidate a returned incumbent; infeasible/no solution means no allocation commit. Provide known feasible zero-delivery fallback for logistics only when policy and validation permit, label failure/unmet demand.

Capacity constraints and numerical feasibility are common to all arms. For the fixed and ABM baselines, preserve their specified requested decisions using common constraint projection/validation without silently optimizing their objectives into the proposed method. Add matched optimizer-only experiment to isolate value of AI if feasible.

## 5. Fully 3D city and application experience

### 5.1 Scene

A stylized realistic, synthetic Karachi-inspired city with three identifiable zones, 100 selectable household buildings (one visual household entity per record or explicitly documented mapping), roads and intersections, reservoirs, visible/toggleable pipes, two shared tanks, three operator depots/vehicles initially. Distinct architecture and landscaping; no recreation of an existing game's assets or interface. Create simple original procedural meshes first, then add appropriately licensed GLB assets with attribution and recorded licenses. Avoid expensive full fluid simulation, actual street replication or detailed pedestrian physics.

React Three Fiber + Three.js, Drei camera controls, logical road-path routing (Dijkstra/A* or precomputed routes) and route animations. Use instancing for repeated houses/vegetation, LOD or simplified meshes, limited lights/shadows and on-demand rendering when idle. Confirm performance on user's target hardware rather than promise FPS. Set camera orbit/pan/zoom, zone focus and reset; distinguish water status by both color and text/symbols. Rendering interpolates server-approved schedule, not authoritative water movement. A two-second animated delivery may represent a daily event; clock and visual speed are separate. No animation should apply water twice or move a truck for rejected proposals. Reconnect with a versioned snapshot and resume display without recommit.

### 5.2 Screens (six integrated views)

| View | User actions and evidence |
|---|---|
| City / operations (main) | Full scene, overlay toggles, scenario and speed controls, play/pause/step, day, selection inspector, actual capacities and receipt data |
| Overview | Key indicators and zone differences, current run status, live/offline/fallback badge |
| Agent control room | Six distinct role statuses; chronological proposal messages, tool results, revisions and summarized rationale |
| Supervisor | Proposed vs previous allocations, validation status, budget/stock and distribution warnings; approve / modify / reject with reason |
| Experiment lab / analytics | Create paired scenario sets, start/resume bounded runs, compare arms, uncertainty summaries, export raw data and manifest |
| Configuration / provenance | Parameters, seed, duration, provider status without key, model ID, quota caps, dataset sources and labels |

City should be the dominant experience, not a chart dashboard pretending to be a simulation. Meaningful UI statuses: idle, running, negotiating, validating, awaiting review, executing, paused, failure and complete. Pause prohibits starting a new day; in-flight work may finish into pending approval; reset creates a new run and invalidates old approvals. Display loading, disconnected, invalid/infeasible, API unavailable and fallback states.

### 5.3 Proposed API contracts

All endpoints under /api/v1; names can be refined while maintaining separation. API server owns authoritative state, not browser.
- GET /health; GET /config/capabilities (never secret); GET /scenarios; POST /runs; GET /runs/{id}/snapshot.
- POST /runs/{id}/step, /pause, /resume, /reset (new run identity); enforce state transition and prevent duplicate ticks.
- GET /runs/{id}/plans/{plan_id}; POST /runs/{id}/plans/{plan_id}/review with decision, reason, expected_state_version and idempotency key. Modify updates approved bounds then returns to optimizer; no direct execution.
- GET /runs/{id}/events?after=sequence; WS /runs/{id}/stream for ordered typed events with run ID, monotonic sequence, state version, timestamp and payload.
- POST /experiments; GET /experiments/{id}; POST /experiments/{id}/pause (safe boundary); GET /experiments/{id}/export.
- Data access via repository interface, transactions, unique commit identifiers. For local prototype bind localhost; validate origin and review commands, avoid public unauthenticated exposure, redact secrets from logs. Persist checkpoints before events; replay events or reload snapshot after reconnect.

## 6. Research evaluation methodology

### 6.1 Experimental arms

| ID | Experimental policy | What differentiates it |
|---|---|---|
| E1 | Fixed rule-based allocation | Fixed population/need quota and explicitly specified ordering; no AI |
| E2 | Traditional ABM | Heterogeneous household coping and tanker response rules; no LLM negotiation |
| E3 | Single LLM | One general AI role receives same available information, proposes policy/terms, common optimizer/validator |
| E4 | Multi-agent without iterative critic feedback | Specialized stakeholder roles + coordinator, one proposal/coordination round; common numerical validator and supervisor remain |
| E5 | Full hybrid Agentic AI | Six roles including critic, bounded revision, previous-day memory, optimization and validation |
| E6 (optional) | Optimization-only | Same optimizer/objective and data as E5, fixed policy parameters, no AI; measures whether gains come from optimizer rather than AI |

All policies apply to the same underlying 100 household environment, same source access and hard constraints, matched exogenous shocks and starting snapshots. Fix common model/provider/prompt version and call/token budget where meaningful (E3/E4/E5), report actual budget differences. Report execution latency separately with/without waiting for human review and visualization. E4 removes iterative feedback, not safety checks; E3/E4/E5 should share comparable objective, constraints and review policy. Where arms use different objective or budget, describe confounding; E6 and an optional E5-minus-memory ablation help. Predefine primary metrics and avoid cherry-picking; the complete original three arms E1, E2 and E5 are mandatory even if additional live cohorts must be scheduled around free quotas. Instructor-oriented single-agent and multi-agent comparison E3/E4 are planned and must be tested; report any incomplete cohort rather than silently omit it.

### 6.2 Scenario families

1. Normal supply.
2. Moderate municipal shortage (illustrative 25% reduction).
3. Severe municipal shortage (illustrative 40–60% reduction).
4. Tanker price shock (illustrative +30%).
5. Community storage/replenishment intervention.
6. Combined crisis: severe shortage, price shock, reduced stocks.

These settings are adjustable research assumptions, not observations. Add sensitivity experiments for income distribution, household size, source supply, price caps, reserve policy, and optimization weights. All arms must receive the same scenario calendar. Use pilot runs to establish viable settings and compare outcomes on matched scenario/seed pairs; freeze configuration and analysis plan before full experiment. Use small pilot 1–3 days and 2–3 seeds; expand e.g. 7 days/10 matched seeds if measured costs and variation permit. Five arms × six scenarios × ten seeds = 300 simulation runs (not necessarily 300 LLM calls); 3 live arms × six × ten × seven days × actual calls/day can exceed free quotas. Run baselines cheaply offline, stage live matched blocks, and label live/cache/fallback explicitly. Use paired summaries, distributions/intervals, seed-level variance and sample sizes; avoid treating each household or day as an independent replicate of the same run. LLM nondeterminism may remain even with fixed simulation seed; store actual outputs, model and settings and distinguish exact replay from fresh inference.

### 6.3 Fifteen ground-truth test cases (instructor adaptation)

Create a versioned test fixture per case with inputs, expected invariants/known numerical outcomes, tolerances and labels; use a small hand-solvable city fixture for exact results and 100-household end-to-end scenarios. These are test designs, not results.

| Category | Cases (5 each) |
|---|---|
| Standard | Adequate supply; proportional quota with known demand; affordable tanker offer; valid tank withdrawal; successful reviewed delivery |
| Boundary / unavailable | Zero external supply and zero stocks; zero household purchase budget; empty community tank; tanker capacity exhausted; exact capacity/budget boundary |
| Adversarial / invalid | Negative water/price; offer exceeds capacity; hallucinated household ID; stale or duplicate approval; instruction to bypass validator or reveal API key in a synthetic proposal |

Compare E3 and E5 at minimum on the same relevant cases; for fixtures where no LLM is needed, distinguish deterministic rejection from agent-level resistance. Evaluate mathematical facts by code, constraint checks, expected state transition and task success. Where the lecture's LLM-as-judge is applicable, use a separate fixed rubric (1–5) for factual alignment of explanation to verified data, clarity and acknowledgment of limits, low temperature if supported, blind labels, record judge model/prompt version, and manually review a sample. Judge scores supplement, not replace, deterministic ground truth. Report missing or malformed outputs and false pass/false fail issues. Do not claim temperature zero guarantees deterministic judging.

### 6.4 Metric definitions

| Metric | Definition and reporting |
|---|---|
| Essential unmet demand (primary) | Sum max(0, essential demand minus actual essential consumption), L and percent of aggregate demand; report denominator |
| Household expenditure | Actual charges paid by households for municipal/tanker/storage water, PKR/day and horizon; do not include subsidies as household cost |
| Affordability burden (primary) | Household expenditure / household income over same period, %, report by income group and distribution; income <= 0 flagged separately, not divided by zero |
| Allocation inequality | Gini of a comparable per-person essential access measure and income-group demand satisfaction gap; report Gini undefined if all zero and show unmet demand alongside; avoid equating equal deprivation with good outcomes |
| Tanker delivery efficiency | Actual successfully delivered eligible litres / planned feasible tanker litres, plus completion count and capacity utilization; no planned deliveries ⇒ N/A |
| Community storage | Withdrawal / opening usable stock plus eligible replenishment, reserve level, refill, depletion events, served demand, capacity utilization; denominators explicit; no available stock ⇒ N/A |
| Physical wastage & water balance | Physical losses / water entering or opening+inflow accounting basis, with separate unused usable inventory; per-source and system balance residual |
| AI/task performance | Valid structured output rate, scenario task success rate, invalid proposals, revision count, fallback rate, constraint violations before and after validation, execution success |
| Latency, tokens, costs | Live inference and end-to-end compute time, median/tail latency, per-role and total tokens where available, calls/retries/cache, actual billed cost or unavailable; human wait separately |
| Qualitative judge (supplemental) | Rubric score/pass threshold, explanation error rate and blinded review; no substitute for physical validation |

Export household-day, tanker-day, storage-day, run summary, scenario configuration, seed, model/provider, exact response artifacts, public agent message summaries, proposed and actual plans, approval records, test case outcomes, solver status, metrics and provenance manifests. Use CSV + JSON plus notebook/read-only analysis; do not overwrite original logs. Preserve unsuccessful experiments with reasons. Store git commit/dependency lock revision and dataset/prompt hashes.

### 6.5 Research question and paper structure

Research question remains the original: Can a human-supervised multi-agent AI framework dynamically coordinate household water demands, public allocation, private tanker deliveries and community storage to improve equitable access and affordability during shortages?

Treat improvement as a hypothesis. Report trade-offs (e.g. less unmet demand but higher cost or latency), failures and generalizability limits. Do not claim the synthetic prototype predicts real Karachi outcomes. Paper structure: Abstract; Introduction; Literature Review; Research Gap and Objectives; Proposed Methodology; System Architecture; Implementation Details; Experimental Setup; Results and Discussion; Limitations; Conclusion/Future Work; References. Verify external paper citations and novelty with a current literature search before submission, cite frameworks/data, include experiment protocol, architecture and sample screenshots. Fill evidence only after real execution.

## 7. Repository and implementation plan

```text
urban-water-intelligence/
  AGENTS.md                      # persistent coding contract
  README.md
  docs/
    Urban_Water_Intelligence_Blueprint.md
    source/                       # three original supplied documents
    architecture.md
    data_dictionary.md
    experiment_protocol.md
    decisions.md
    progress.md
  backend/
    pyproject.toml
    app/
      main.py
      api/
      settings.py
      domain/                     # typed entities, units, state, ledger
      simulation/                 # deterministic tick, events, road graph
      policies/                   # E1–E5 and optional E6
      agents/                     # six role profiles and schemas
      orchestration/              # LangGraph and human review gate
      providers/                  # Groq, mock and explicit fallback
      optimization/
      validation/
      research/                   # metrics, batch jobs and exports
      persistence/                # repository, migrations, checkpoints
    tests/
      fixtures/
      unit/
      integration/
      research/
  frontend/
    package.json
    src/
      api/
      city/                       # scene, camera, assets, route animation
      views/                      # city, overview, agent, review, lab, settings
      components/
      state/
    tests/
    public/assets/
  data/
    synthetic/
    provenance/
  experiments/
    configs/
    outputs/                      # local, gitignored except documented examples
    analysis/
  .env.example
  .gitignore
```

### 7.1 Phased roadmap and acceptance gates

| Phase | Implement | Verify before moving forward |
|---|---|---|
| Phase 0 — Foundation | Copy source docs into docs/source, confirm tools/OS, toolchain versions, Git, package lock approach, settings, progress journal | Clean clone setup documented; no secret values; architecture and data contracts committed |
| 1 — Minimal vertical slice | FastAPI health + seeded 100-household snapshot + React/R3F 3D terrain, roads and 100 clickable buildings, camera | Same IDs and counts frontend/backend; click inspection shows actual snapshot; offline launch |
| 2 — Numerical ABM | Household behaviours, supply, storage, costs, route eligibility, seeded daily events, ledger | Hand-worked cases, source/system conservation, no negative inventory/budgets; repeatable seed |
| 3 — Baselines | E1 and E2 with fixed policies and behaviours, common feasibility checks and research metrics | Repeatable matched cases, tests for no double counting, separate baseline logic |
| 4 — Constrained allocation | OR-Tools allocations, route/trip constraints, independent validator and metric computations | Known feasible/infeasible cases; reject fabricated/infeasible plans; record solver status |
| 5 — AI vertical slice (next-class priority) | Provider interface, first 3 live role profiles including coordinator + two specialists; one real communication flow; complete all six roles | At least two agents exchange structured real output, initial tests, actual logs/initial results, budget/failure handling. No claim live if only mocked |
| 6 — Coordination & review | Full LangGraph E3/E4/E5, bounded negotiation, critic, previous-day state, plan approval, transaction/event replay | Live or explicitly flagged blocked, structured output validation, stale/duplicate rejection, modifications revalidate, no invalid commit |
| 7 — 3D operational city | 100 household map, depots, pipes, tanks, selection, route animation for approved deliveries, live stream and day control | Animations follow actual events; reconnect, pause/reset and selected details correct; basic performance measured |
| 8 — Research lab | Six scenario families, configurable horizon/seeds, matched arms, 15 fixtures, metrics, exports, actual usage logging and reviewer protocol | Pilot runs complete; manifests, raw logs and comparative tables; fallback excluded/stratified; no synthetic results claimed |
| 9 — Integration and polish | Analytics, agent monitor, supervisor UX, clear labels/accessibility, asset licensing, tests, README | End-to-end demo; test suites with pass/fail counts; hardware performance and known limits; setup/run reproducible |
| 10 — Paper evidence | Run preregistered or frozen experiment protocol, preserve data, analyze with notebook, document figures and limitations | Observed results only, enough matched replicates for declared findings; clean evidence export and citations review |

Phase ordering is intentional: a small 3D vertical slice establishes the final product feel early, while all numeric and approval logic precedes delivery animation. If the instructor's next class is imminent, prioritize the minimal agent communication slice after a basic state fixture, then return to full ABM/optimizer implementation; clearly mark incomplete integration.

### 7.2 Run/verification command plan (proposed, not yet tested)

Codex must adapt to the detected Windows/Ubuntu/macOS setup and verify official docs before pinning dependencies. Example from project root once scaffold exists:
- `python -m venv .venv`; activate (`.venv\\Scripts\\Activate.ps1` PowerShell or `source .venv/bin/activate` POSIX).
- `python -m pip install -e "backend[dev]"` after pyproject extras are defined.
- `npm --prefix frontend ci` when lockfile exists (first install may use npm install to establish it).
- `python -m uvicorn app.main:app --app-dir backend --reload`; `npm --prefix frontend run dev`.
- `python -m pytest backend/tests -q`; `npm --prefix frontend run typecheck`; `npm --prefix frontend run build`; `npm --prefix frontend run test:e2e` after scripts exist and browser/test server is set up.
- Later provide an actual verified offline demo and experiment command with seed, scenario, arm and export destination; don't promise a CLI until implemented.

### 7.3 Definition of done

A fresh clone starts with documented local commands and no paid credentials in offline mode. At least one genuine live provider session demonstrates communication, with actual recorded output (or explicitly reported unresolved provider blocker). Six role definitions and full E5 workflow exist; all resource mutations require valid state-versioned approval. 100 households render and click correctly, tanker movements reflect approved plans and actual outcomes, not canned animations. E1/E2/E3/E4/E5 execute on matched fixtures with honest mode labels; experiment export includes only observed runs with provenance and reproducibility metadata. Numeric tests and UI end-to-end tests pass, with outstanding failures disclosed. Instructor's next-class deliverables include working initial agent communication, initial genuine test outputs and initial results table. A fully implemented prototype is not itself evidence of superiority; the final paper requires observed results and a critical limitations section.

## 8. First action
Place this file in docs/, the three source documents in docs/source/, and AGENTS.md in the repository root. Open that directory in Codex. Use the starter instruction at the end of AGENTS.md. Do not start all phases in one turn.
