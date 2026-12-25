# AGENTS.md — Urban Water Intelligence

## 1. Project mission and source of truth

Build **Urban Water Intelligence**, a functional, browser-based, fully 3D, hybrid Agentic AI urban-water-distribution research simulator for the Agent Based Modelling course at UET Lahore.

Research title: **An Agentic AI-Based Framework for Equitable and Adaptive Urban Water Distribution Under Scarcity.**

Question: Can a human-supervised multi-agent AI framework dynamically coordinate household water demand, municipal allocation, private tanker deliveries and community storage to improve equitable access and affordability during shortages?

Before implementation, read:
- docs/Urban_Water_Intelligence_Blueprint.md (final architecture, roadmap, model, experiments, acceptance requirements).
- docs/source/Project_Research.pdf (research problem, literature and comparison objectives).
- docs/source/Urban_Water_Agentic_AI_Architecture_.docx (system requirements and nine-stage cycle).
- docs/source/Lecture Final AM.docx (instructor requirements and empirical evaluation).

If a source is unavailable, report it and ask for the file instead of inventing details. Explicit current user decisions and original research requirements take precedence over optional suggestions. If a conflict cannot be resolved, ask before changing research scope. Keep docs/decisions.md and docs/progress.md current.

The final implementation is not a dashboard-only website, AI chatbot, mock-up, or commercial city-builder clone. It is an academically defensible experiment platform with a functioning 3D city connected to a deterministic ABM and live AI role workflow.

## 2. Locked project scope

- 100 persistent household agents in a synthetically laid-out city inspired by Karachi; three named model zones (Lyari, Orangi, Gulshan-e-Iqbal). Initial split 34/33/33, adjustable; varied income groups in every zone.
- Initial three tanker operators, two community tanks and one municipal supply system, all configurable.
- One simulation tick represents one day. A visual speed adjustment changes animation timing, not modeled demand or resource accounting.
- Fully 3D world: buildings, roads, reservoirs, pipelines, tanker vehicles, community storage, camera orbit/pan/zoom, household inspection, dynamic status and actual approved deliveries. Use original or appropriately licensed assets; keep attribution records.
- Six distinct AI roles with live LLM-powered proposals, at least three specialized roles, shared state, negotiation, reviewer and feedback. Individual households are Python ABM entities, not 100 independent API calls.
- Live operation requires explicit human approval before applying a valid plan. Experiments use a declared review protocol; any automated evaluation-only mode must be clearly labeled and cannot masquerade as human approval.
- Synthetic/estimated/literature-informed data labeled. Do not imply that the city, stocks, incomes or results are real measurements of Karachi.
- No connection to actual municipal infrastructure. No paid API usage. Do not create or expose secrets or enable billing.
- No assumptions that AI improves results; collect and report actual successes, failures and limitations.

## 3. Stack and organization

- React + TypeScript, React Three Fiber / Three.js / Drei for 3D rendering. Prefer simple original procedural geometry first, GLB/GLTF assets after proof of function; use instancing and reasonable visual performance choices.
- Python + FastAPI, validated Pydantic contracts, WebSockets for live events; REST for commands and approval.
- LangGraph for workflow and state; swappable provider interface, Groq initial live provider when free access is available. Alternate providers opt-in only; mock and rule fallback distinctly named.
- OR-Tools for constrained allocation; NumPy/Pandas for calculations and exports; Plotly for research charts; SQLite for persistence. Pytest for backend and Playwright for browser end-to-end tests.
- Verify relevant official library documentation, installed versions and compatible APIs before writing integration code. Pin versions and lockfiles; do not invent package APIs.
- Preserve modular directories: backend/app/{domain,simulation,policies,agents,orchestration,providers,optimization,validation,research,persistence,api}; frontend/src/{city,views,api,state,components}; data/{synthetic,provenance}; experiments/{configs,outputs,analysis}; docs; tests.
- Keep credentials in environment variables, .env ignored and .env.example contains placeholders. Redact authentication data from all logs and never expose it to browser. Localhost-only by default; no unreviewed deployment.

## 4. Engineering invariants

1. Backend is sole authority for state, plans, daily ticks, balances and costs. Frontend consumes typed snapshots/events, never makes real allocation calculations.
2. Maintain source-specific and system-wide water ledger: opening stock + actual external inflow = closing stock + consumption + explicit losses + outflows. Internal transfers cancel. Never double-count a replenished tank/tanker or unused water as new supply.
3. Enforce no negative stocks, no over-allocation, no budget overrun, source/route eligibility, tanker capacity/schedule, storage limits, configured price and reserve policies. Use explicit integer-unit or documented numeric tolerance strategy.
4. Calculate essential demand from persons × configured per-person daily requirement. Compute usable water and consumption using opening inventory plus actual incoming water. Unmet demand is based on essential consumption; distinguish planned vs delivered vs consumed vs retained. Use consistent time and monetary units for income and cost.
5. AI proposes bounded policies and terms; optimizer calculates numeric flows. Validator recomputes independently; reject invalid IDs, stale state, malformed/unknown fields and impossible proposals. Never let an LLM write stock, execute allocations or override validators.
6. Approval is bound to a plan ID, expected state version, review record and idempotency key. Approve only a feasible, current plan. Rejected/modified plans return to their own policy/coordination and re-optimization. Exactly one transaction commits per approved plan; event retries/reconnect cannot repeat allocation.
7. No candidacy/approval/animation alone mutates water; commit then emit ordered events. City renders executed/pending states distinctly; animations reflect actual approved schedules and outcomes. Never visually claim an unexecuted delivery occurred.
8. Seed exogenous scenario events with independent entity/day streams so experiment arms see matched conditions. Clone initial state per run. Persist dataset/source metadata, version IDs and all raw results.
9. Never hide fallback, mock, failure, cache or quota exhaustion. Do not replace missing live experimental results with generated numbers. Track status per role/run/day.
10. Scope all work to this repository; no deletion of working code or changes to unrelated files without clear reason. Never install untrusted scripts or expose API keys. Keep user informed of blockers.

## 5. Agent role contracts

Each role must be defined separately with role, goal, backstory, task, input context, read-only tool allowlist, schema, concise public rationale and evidence references. Same LLM may serve different role profiles. Record public proposals, actions, tool outputs and summaries; do not request or store private reasoning traces.

| Role | Goal | Required outputs |
|---|---|---|
| Coordinator | Feasible coordinated policy | Task assignments, conflicts, bounded policy preferences, revision requests |
| Household | Essential and affordable access | Group/exception household requests, budget and shortage concerns |
| Tanker | Feasible supply and delivery terms | Capacity-bounded offers, allowed pricing and eligible delivery slots |
| Government | Transparent public allocation | Priority/rationing policy and bounded safeguards |
| Community storage | Reserve stewardship | Refill, withdrawal and reserve proposals |
| Fairness and affordability | Critique verified outcomes | Findings, referenced metrics, recommended revision/pass |

Use structured Pydantic outputs tied to run ID, state version, day, role and schema version. Include only required verified state in prompts. Tools expose controlled snapshot summaries, operator offers, costs, metrics and prior outcomes. Never provide arbitrary file/network/shell access to runtime agents.

LangGraph stages: initialize → coordinator planning → stakeholder proposals → negotiation → optimizer → independent validator and critic → supervisor gate → atomic commit → audit/shared memory → next day. Implement explicit routes for invalid output, conflict, feasibility failure, rejection, modification, approval and stop. Revision cap initial two; initial total daily request budget configurable (e.g., 8–12 including retries). On quota, timeout or invalid output, retry only within budget, then produce explicit failure/fallback status. A valid fallback candidate still requires supervisor approval. No secretly paid fallback or infinite loops.

Log model/provider, prompt version/hash, schema version, sampling settings, request/error status, per-role usage, actual cost where known, latency, cached versus live/fallback/mock outputs. Never assume unlimited free inference.

## 6. Product experience

Main page is the interactive 3D city, not analytics. Implement actual select/inspect interaction for every household ID (100), roads and route connectivity, municipal source and visible/toggleable distribution pipes, two tanks and three operator depots/vehicles by default. Scene updates from backend events; bind colors/icons to actual essential-demand satisfaction with both visual and text labels. Show real data rather than example counters.

Required views:
1. City / operations: camera, selectable objects, scenario controls, speed, pause, resume, step, new-run reset, day progress, state labels.
2. Overview: actual supply, demand, consumption, shortages, distribution and zone status.
3. Agent control room: six roles, actual task messages, proposals, negotiations, evidence, critic findings, live/offline status.
4. Supervisor: feasible plan, planned delivery schedule, constraints, fairness, costs; approve, modify or reject with reason.
5. Experiment lab and analytics: configure matched arms, scenarios, seeds/horizon, launch bounded background experiments, progress, failures, actual comparison data and exports.
6. Configuration and provenance: data source/units/status, allowed policy parameters and provider diagnostics without secrets.

Use accessible UI, responsive layout, meaningful loading/error states, readable typography and visual consistency. No unnecessary placeholder cards, decorative metrics or fake agent messages. If functionality is stubbed during an early phase, clearly label as incomplete, do not claim it is finished. Keep existing working interactions intact during later changes.

## 7. Research protocol (mandatory)

Common deterministic environment, population, source constraints, test fixtures, exogenous shocks, horizon and matched seeds. Reference blueprint for detailed definitions and limits.
- E1: conventional fixed rules.
- E2: traditional ABM, predefined stakeholder behaviour.
- E3: single LLM decision-maker with same information and common optimizer/validation.
- E4: multi-agent one-round coordination without iterative critic feedback; retain mandatory physical validation and applicable supervisor review.
- E5: six-role hybrid MAS, critic, bounded revision and previous-day memory.
- E6 (optional): optimization-only using matched E5 objective and hard constraints without LLM, to isolate optimizer contribution.

Do not secretly strengthen or weaken baselines. Report experimental differences in optimization, policies, information, supervision and inference budget. Preserve E1/E2/E5 research objective and instructor-required single-agent comparison. Test all five planned arms; if a free provider blocks a cohort, mark it incomplete. Test baseline logic independently of E5. Match all initial conditions and supervisor protocol.

Scenario families: normal, moderate shortage, severe shortage, tanker price shock, shared storage intervention and combined crisis. Freeze scenario/input configs and primary outcomes before full experiment. Use pilot runs to determine cost/call limits and variability; grow matched blocks, not one huge blind batch. Report random seed and run-level variance. Use deterministic replay and fresh live inference distinctly.

Primary research outcomes: unmet essential demand and affordability burden. Seven measures: unmet demand, expenditure, affordability, allocation inequality, tanker efficiency, community storage use, wastage/water balance. Compute from actual stocks/budgets/deliveries/consumption with correct denominators and N/A for undefined ratios. Include latency (human wait separately), tokens, actual cost or unknown, request count, invalid proposal rate, task success, revisions, errors and fallback status.

Implement 15 versioned ground-truth cases (5 standard, 5 boundary/resource unavailable, 5 adversarial/invalid) from blueprint; use mathematical expectations and invariant assertions, not LLM-generated ground truth. Optional LLM judge has fixed rubric, records model/prompt and grades only qualitative accuracy of explanations against verified facts; include manual spot review. Do not claim LLM judge is inherently deterministic.

Export raw per-household/per-day records, source ledger, proposals, approved and executed plans, agent communication, decisions, solver status, per-run metrics, scenario config, seed, model/prompt version, data/lockfile/git revision, test cases and failures to CSV/JSON. Report sample size, paired results and variability. Never populate paper tables with imagined performance or teacher example results. Label mock/fallback and synthetic inputs; synthetic data is allowed, fabricated experimental observations are not. No paper claim of novelty without updated literature review, nor a real-world Karachi deployment claim.

## 8. Development gates and testing

After each successful module, run the relevant checks, review the staged files, commit the verified work and push main to origin. Verify that the remote commit matches local HEAD. Keep the three original course documents and private backups local. Never publish them in Git history. Stop at the phase gate for user verification.

Implement one phase at a time unless user explicitly authorizes a scoped combination. Before starting consult blueprint phase checklist. Each phase: inspect existing work; write brief plan and acceptance tests; implement the minimal working increment; run tests and verify product against requirements; fix issues; report commands, outcomes, known limits and files; update README/progress/decisions; propose next phase. Do not advance automatically before the user can verify phase acceptance.

0. Foundation, source documents, environment, git and dependency manifests, CI/test commands.
1. Minimal full-stack 3D vertical slice: FastAPI, seeded 100-household snapshot, clickable buildings, camera.
2. Numerical ABM and source-specific ledgers, repeatable state and scenario draws.
3. Implement E1/E2 policies and common metric engine.
4. OR-Tools and independent validator, feasibility/budget/stock tests.
5. Live role/provider slice; first three roles, at least two exchange real structured messages, initial test case outputs. Extend to six. Prioritize this early with fixture data if next class is imminent; mark integration limits. Never claim live when mock.
6. Full LangGraph orchestration/critic, single-agent and no-feedback variants, versioned review and exactly-once commit, audit/memory and failure routes.
7. Complete interactive 3D city, actual approved delivery animations, live state controls, camera and performance/reconnect tests.
8. Experiment lab, matched runs, 15 test fixtures, result exports and pilot.
9. Complete integration, polish, assets/licensing, tests and documented local run.
10. Full experiments and evidence for paper; no unverified conclusions.

Minimum tests:
- Unit: household demand, stock/budget/conservation, capacity, eligibility, zero denominators, seeded generator, price units and all metrics.
- Optimizer: tiny hand-solvable fixtures, capacity/budget exact edge, feasible/infeasible/timeout, replenishment accounting and invalid ID.
- AI: schema validation, role tool allowlist, malformed/out-of-range outputs, timeouts/rate limiting, mock vs live attribution, bounded loops.
- Workflow: modified/rejected/stale plans, duplicate approval/idempotency, no commitment without feasible review, reset/reconnect and persisted audit.
- Research: initial conditions identical across arms, event schedule independent of policy, no cross-run leakage, export raw values and provenance, same denominator, distinguish live/cache/fallback, reproducible offline results.
- Frontend E2E: city loads and has 100 records, camera/selection, valid state, controls, agent messages, approval/rejection, actual tanker animation, reload and error/offline states.

Only use true test results. Do not delete failing tests or downgrade assertions to claim completion. Explain an unavailable API, dependency or graphical capability and continue with transparent offline development where feasible. Before final handoff, run documented clean-start, backend tests, frontend typecheck/build/E2E and demonstrated live provider run (or report exact blocker).

## 9. First instruction for Codex

Start with **Phase 0 — repository foundation only**. Inspect the open folder, operating system, installed Python/Node/Git and available tools. Read all provided documents and blueprint, preserve their terminology, and do not invent measured data. Establish a maintainable directory skeleton, configuration and secrets placeholders, dependency setup, README with exact platform-specific commands, progress/decision logs and initial validation commands. Verify only what has actually been installed/run. Do not install major engines or start implementing the entire city, AI workflow or experiment arms. Present files created, actual command/test results, missing prerequisites, and Phase 1 acceptance checklist, then stop for user verification.

Suggested first chat message after placing these files:
> Read AGENTS.md and docs/Urban_Water_Intelligence_Blueprint.md and all three supplied research documents. Implement Phase 0 only. Follow the locked project scope, free API constraint and acceptance gates. Do not skip phases. Report actual commands, tests, blockers and files. Stop after Phase 0 verification.
