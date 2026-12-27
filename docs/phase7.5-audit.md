# Phase 7.5 assessment

## Final Phase 7.5 gate

This section supersedes the pending status in the original verification below. The preserved screenshots and original report describe the earlier point in time. The review used AGENTS.md, the blueprint's accounting, approval and experimental gates, the three local course and research originals, and the previous audit, verification and progress records. The [final evidence](phase7.5-verification.md) gives test commands, outcomes and presentation captures.

### Live E5 Day 2 — RESOLVED for execution, PARTIAL for equity

Run `132d4aec92634ac7b16e63983224b56c` used moderate shortage and seed 42. Two days are now committed through separate human decisions on six-role live Groq proposals. No third day was requested. These are synthetic verification observations.

| Separate audit record | Observation |
| --- | --- |
| Revision 1 | A coordinator conflict about tanker capacity triggered coordinator and tanker responses. The reviewed plan `b54d731392f5e2d632788f1a` was FEASIBLE, with 4,216 L unmet, access Gini 0.107380 and an affordability fraction of 0.000692358. |
| Revision 2 | A fairness finding triggered coordinator and household responses. Both revisions were used. The negotiated numerical caps stayed the same. The new FEASIBLE plan retained the shortage and Gini. Its affordability fraction fell to 0.000685426. Neither solve established optimality. |
| Final critic | **Revise**. The critic cited unmet water, inequality and a high burden. The last model message repeated 0.000692 despite receiving the revised metric. Its qualitative label has no preregistered threshold. The application preserves that statement separately from validated totals. |
| Independent validation | The predecision inspection deserialized the exact stored plan through the strict JSON contract and confirmed the current state hash and version. A fresh `validate` and `measure` matched all projected metrics. All 106 account residuals and the system residual were zero. |
| Explicit owner decision | The owner specifically approved plan `c3d35b776c03c8cd95d88327`, review `34132aabd2c03445f19f3483`, version 1 despite the advisory verdict. The decision record includes the reasoning and restriction against Day 3. The stored critic was not changed. |
| Atomic execution | The normal decisions endpoint independently revalidated and committed the plan once as event 2285. Day 2 closed at version 2. Exactly two approved candidates, two decisions and two daily records exist. The local evidence folder `experiments/outputs/phase75-c3d35b776c03c8cd95d88327/` keeps the predecision candidate, critique, revisions, validation, approval and execution separately. |

The system opened with 41,326 L, received 12,825 L externally, consumed 21,234 L and closed with 32,917 L. Physical loss and outflow were zero. The 115 transfers include internal movements. Six tanker trips delivered 1,049 L. Community withdrawal was 3,500 L and refill was 1,437 L. Actual spending was PKR 237.32. Unmet demand affected 34 homes and represented 16.566% of 25,450 L. The lower-income burden was 0.13253%, middle 0.08239% and higher 0.04640%. A technically successful execution leaves a material access gap.

| Zone | Homes | Demand L | Consumed L | Unmet L | Spending PKR |
| --- | ---: | ---: | ---: | ---: | ---: |
| E-9 | 34 | 8,800 | 7,004 | 1,796 | 71.83 |
| F-11 | 33 | 8,200 | 6,873 | 1,327 | 82.41 |
| I-8 | 33 | 8,450 | 7,357 | 1,093 | 91.08 |

### Stakeholder influence — PARTIAL

Checked `agents/slice.py`, `orchestration/workflow.py`, `optimization/allocation.py` and `validation/plan.py` under `backend/app`. A proposal can restrict the feasible set without necessarily changing the solution.

| Input | Actual route into a decision | Scope and unresolved question |
| --- | --- | --- |
| Coordinator | Conflicts trigger negotiation or fallback. The ceiling can disable tanker access. | Priority text has no objective coefficient. The gate compares with the cheapest available configured rate globally. Current operators have the same price. Unequal prices would require per-operator enforcement before treating this as an individual price cap. |
| Household | Essential gap summaries inform other roles. Concerns are recorded. | Hard household budgets and demand derive from the model. The concern flags, group order and exception list do not impose minimum allocations or differential cost weights. |
| Tanker | Accepted offers restrict dispatch and eligible slot counts. Omitted operators get zero caps when a tanker proposal is present. | Rates must match configured scenario-adjusted prices. Offers cannot set arbitrary charges. One household per occupied slot is a binding modeling choice. |
| Government | The per-home municipal ceiling constrains municipal deliveries unless the supervisor overrides it. | Group priority and safeguard text are advisory. A group quota or weighted objective would be a protocol change. |
| Community | The selected tank's dispatch and refill ceilings enter CP-SAT. The proposed protected reserve limits permissible withdrawal in role validation. | Physical reserve and availability apply to both tanks. Other tanks do not inherit the selected tank's proposal. |
| Fairness | Revise can trigger another bounded negotiation and solve. The first finding helps choose participants. | No veto, automatic fairness constraint or guaranteed improvement. A human must still decide. Critic figures must be checked against that revision's metrics. |
| Supervisor | Can reject or request changes to tanker eligibility, community use, municipal limit and price ceiling. Approval binds the specific review, plan, state and idempotency key. | The independent validator checks physical and monetary feasibility. It does not independently rederive every negotiated policy bound. Record a policy-compliance check separately before making policy-adherence claims. |

### Baseline and objective findings

**ACCEPTABLE LIMITATION — E1 sensitivity.** `policies/baselines.py::fixed_rules` attempts up to 75 municipal litres per home in fixed order, subject to need, affordability and feasibility. It has no tanker purchase or community withdrawal. For seed 42, all six three-day paths dispatched 3,046 / 5,161 / 6,041 L and left 4,328 / 11,896 / 15,948 L unmet. Normal and severe Day 3 municipal closing stocks were 48,852 and 22,302 L. None of these draws produced an outage. As a separate diagnostic, seed 3 Day 1 normal offered 17,820 L and delivered 3,008 L with 3,902 L unmet. Severe had an outage, delivered zero and left 6,910 L unmet. This deliberately chosen positive control demonstrates sensitivity, not prevalence. Preserve E1 and report when its quota binds. Include prespecified scarcity and outage strata rather than tuning the comparator after seeing results.

**PARTIAL — Objective coverage.** The current integer weights maximize total essential consumption first, then the sum of litres credited up to each home's first half of demand, then minimize total spending. This does not optimize Gini, the worst household, income-normalized burden, group priorities, tanker efficiency, future availability, storage use or losses directly. Enforced constraints and reported metrics differ from optimization targets. FEASIBLE incumbents need not reach even the first optimum. Freeze this ordering for the core comparison or version a separate sensitivity arm. Consider a matched optimization-only comparison to separate the solver contribution.

### Solver repeatability and controlled execution

**PARTIAL — resource sensitivity.** Both historical Day 2 failures retain `pending_fallback_review` with `solver_unknown`. Their reported solver times were 4.406968 and 6.268436 seconds under a five-second setting. They are distinct inputs, including V3 dispatch caps of 716 and 717 L. Both started with 27,088 L. Neither produced a usable solver incumbent. A solver time limit is not an end-to-end wall-time guarantee. [OR-Tools status definitions](https://developers.google.com/optimization/cp/cp_solver) distinguish UNKNOWN from proven infeasibility. A short time budget reproduces UNKNOWN. No historical resource trace establishes the exact cause of either previous interruption.

Use [the diagnostic script](../scripts/verify_phase75_solver.py) with [frozen synthetic states](phase7.5/gate/solver-inputs.json). The [observed results](phase7.5/gate/solver-results.json) retain settings, statuses, objectives, bounds, identifiers, spending, unmet litres and residuals for every trial. The diagnostic has no provider, database writes, human decisions or selected best-of-N result.

| Input | 1 ms stress | 5 s trial 1 | 5 s trial 2 | 10 s diagnostic |
| --- | --- | ---: | ---: | ---: |
| e5cd894e… | UNKNOWN | 4,397 L | 4,305 L | 4,255 L |
| 201be4c7… | UNKNOWN | 4,456 L | 4,456 L | 4,256 L |

Numbers are unmet demand for independently validated FEASIBLE plans with zero residual. Even the equal 4,456 L results differed in expenditure, PKR 268.93 versus 254.23. No optimality or bitwise repeatability claim follows.

**Proposed protocol for approval before formal collection**

1. Pin the environment and OR-Tools 9.15.6755, one CP-SAT worker, search seed 1 (current library default), one concurrent solve and stable input order. Store separate simulation and solver seeds, build revision, frozen settings and output IDs. The simulator's current limit remains 5 seconds per solve. Cap the operational protocol at two revisions, at most three solves per proposal and 12 provider calls including retries. Declare a separate total budget across supervisor resubmissions.
2. Pilot a uniform 10-second limit on the target machine before choosing the formal limit. It is a candidate setting, not a demonstrated minimum. If exact execution replay is required, replay saved validated plans. For fresh comparisons, test a deterministic work budget under a separate safety timeout and preregister the setting for every applicable arm. Wall-clock limits and live inference can both vary.
3. Run serially with the rendering workload isolated. The verification host has an i7-1355U, 12 logical processors and about 7.5 GiB visible RAM. A live browser session left about 735 MiB free at one observation. Log CPU, memory headroom, paging, worker count and timing before each block. Use a dedicated idle machine with sufficient RAM to avoid paging. Stop a block on memory pressure. No minimum RAM or hardware performance guarantee has been established.
4. Retain all attempts. Validate every returned incumbent independently. Separate OPTIMAL and FEASIBLE, report bound and gap where defined and retain statuses by day and arm. UNKNOWN and INFEASIBLE have no executable solver allocation. MODEL_INVALID is an engineering failure and should halt the block. Treat an independently feasible fallback as a separate labeled proposal requiring review. Never silently replace a failed arm, count fallback as a live success or retry selectively. Predetermine failure denominators, incomplete matched blocks, any uniform retry policy and whether to report a sensitivity analysis.
5. Freeze intervention authority, role observability, matching, horizon, review/override criteria, the seven measures and the two primary endpoints before formal collection. Preserve unresolved Revise verdicts alongside decisions. Separate fresh inference, replay, mock and fallback. Thresholds for describing burden as high or a plan as equitable require an explicit justification.

## Original Phase 7.5 audit before Day 2 approval

The audit covers the synthetic Coastal City model, 100 households in E-9, F-11 and I-8, and a single supervised run. It follows the [blueprint](Urban_Water_Intelligence_Blueprint.md), [Phase 7 verification](phase7-verification.md), [previous audit](phase7-audit.md) and the earlier review of the three private course documents. See the [verification record](phase7.5-verification.md) for test results and captures.

## Live E5 decision record

The operator selected moderate shortage, seed 42, and the configured Groq Free account with `openai/gpt-oss-20b`. Both proposals used prompt `phase7.5-role-v2`, a ceiling of 12 requests and two revisions. The local SQLite run is `132d4aec92634ac7b16e63983224b56c`. Find it by ID in Audit trail. The first day is the only approved day in this verification.

| Observation | Day 1 executed | Day 2 proposed |
| --- | ---: | ---: |
| Valid live calls | 6 | 11 |
| Revisions | 0 | 2 |
| Prompt / completion tokens | 10,580 / 1,182 | 22,652 / 2,520 |
| Solver | OPTIMAL | FEASIBLE |
| Independent validation | Feasible | Feasible |
| Transfers | 62 | 115 |
| Unmet essential demand | 1,479 L | 4,216 L projected |
| Expenditure | PKR 98.91 | PKR 237.32 projected |
| Balance residual | 0 L | 0 L projected |
| Critic verdict | Pass | Revise |

The supervisor approved plan `b44179cd16868724a07ad6d0`, review `1a8f8395ed79cb1e55c66c11`, at version 0 through the explicit chat decision. The normal RunStore decision transaction revalidated and committed it. Demand was 25,450 L. There were two tanker trips and 937 L community withdrawal. The next proposal used the verified prior totals and six source closing stocks. A coordinator conflict triggered a second coordinator and tanker exchange. A fairness finding led to further coordinator and household messages and a second fairness review. Day 2 awaits a separate supervisor decision. No call returned HTTP 429. The provider supplied no measured charge. Billing settings were untouched.

## Findings carried from Phase 7

| Finding | Assessment | Evidence and boundary |
| --- | --- | --- |
| Community bounds | RESOLVED for these calls | The previous prompt mixed maximum withdrawal at minimum reserve with a freely chosen reserve. Invalid raw responses were discarded, so the precise failed number cannot be recovered. The new prompt enumerates source limits, links withdrawal to the selected reserve and excludes future refill. One correction includes the validation reason within the existing request cap. Both live community calls passed on their first attempt. |
| Stakeholder negotiation | PARTIAL | Both days used real proposals and the second exercised conflict and critic routes. The solver applies a municipal cap, operator volume and trip ceilings, price eligibility, and one selected community source's caps. Other storage follows its configured physical limits. Household concerns and government group order remain advisory. |
| Government and affordability | PARTIAL | The negotiation record now names advisory groups and affordability concerns alongside accepted constraints and the price ceiling. Household budgets are hard constraints. No policy-enforced group quotas were introduced. |
| Previous-day feedback | RESOLVED for one transition | The live second day received 1,479 L unmet, 9,891 paisa expenditure and zero balance residual from the first commit. Memory holds one bounded summary. |
| Optimizer sensitivity | PARTIAL | Day 2's feasible solution has no optimality guarantee. The [matched offline and mock pilot](phase7-audit-matched-v1.csv) covers two seeds and two scenarios. The E1 fixed quota produced equal shortages across those scenario labels. Further sensitivity work remains necessary. |
| Objective coverage | PARTIAL | CP-SAT maximizes essential litres consumed, then litres up to the first half of each household's demand, then minimizes expenditure. Tanker utilization, storage use and loss are measurements. Separate utilization objectives and negotiated group priorities would change the protocol. |
| Durable communication | RESOLVED for verified runs | SQLite retains role calls, proposal revisions, reviews, decisions and committed days. A cursor feeds the shared city session. Audit trail reads prior runs independently. |

The critic's descriptions of thresholds and affordability are model judgments. Numerical evidence takes precedence. No inference about research superiority follows from one live run. Freeze objectives, supervision rules, matched scenarios, latency and usage reporting before full experiments. The research laboratory is reserved for Phase 8.

## Product and event audit

The first multi-page implementation retained dense repeated metric panels, equal-width sections, limited evidence navigation and an agent list that hid communication. The [baseline captures](phase7.5/before/) show these problems using the stored live review. The refinement separates operations from historical exploration. It keeps the current run and its pending review available across workspaces.

| Evidence path | What can be established |
| --- | --- |
| `backend/app/agents/slice.py` | A role's public task, evidence identifiers, explicit message inputs and prior day are available before a new call. A separate event marks processing. Only a validated response produces a public role message. |
| `backend/app/orchestration/workflow.py` | The negotiated record identifies consulted roles, caps, advisory terms and supervisor changes. Solver, validation and revision records identify subsequent stages. Consultation alone cannot establish a causal change to the numerical allocation. |
| `backend/app/persistence/runs.py` | A proposed day is evaluated through the validator and metric engine. A durable decision is required for a daily result, stock update and commit event. |
| `frontend/src/views/Collaboration.tsx` | Progress and playback share the event interpretation. Missing historical links stay absent. Replay uses the recent 500-event session window. The durable audit exposes older records. |
| `frontend/src/views/Explorer.tsx`, `city/Island.tsx`, `city/Infrastructure.tsx` | Orange diamonds identify proposed net household destinations, including non-AI strategies. No location is inferred for an advisory group. Water rings, gauges, route lines and pulses use committed records. |

The six-role live record predates the new context events. The new event path was verified with controlled provider responses. Replay uses the saved events without any new provider request.
