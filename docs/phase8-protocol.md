# Research protocol for approval · pilot-v1

**Status — development only.** The site offers isolated synthetic pilots. There is no formal-collection switch. The owner must sign off on the decisions below before collecting paper data. Freeze a new protocol ID and Git revision after any amendment, including a changed time limit, provider model, intervention or supervision policy. Keep developmental examples out of that dataset.

## 1. Matched design

The unit of replication is a seed within a scenario. A block fixes one synthetic 100-household city (34 E-9, 33 F-11, 33 I-8), incomes, demands, stocks, prices, three tanker operators, two tanks, municipality, road graph and a seven-day calendar. Freeze initial state and calendar hashes, settings, scenario, population, code and locks. Each arm receives a fresh opening state. Only its own previously accepted close can open the next day. Shocks are common. Realized inflow can differ when stock headroom differs.

Run normal supply, moderate shortage, severe shortage, tanker price shock, shared storage intervention and combined crisis. Do not tune a scenario against a preferred result. Use ascending arm order in pilot-v1. Preassign balanced order across live blocks before formal use to reduce provider time or quota bias. Lab batches currently sort arm IDs. Single-arm batches can be scheduled in the preassigned order with identical documented inputs. Preserve partial sets and report order, time of day, model availability and drift.

| Mode | Decision path | Controlled differences |
|---|---|---|
| E1 | Fixed conventional rules | No solver or inference. A nonbinding supply shock may leave quota deliveries unchanged. |
| E2 | Prescribed ABM behaviour | Stock-aware deterministic rules. No solver or inference. |
| E3 | Single coordinator | Same physical system, optimizer and validator. No stakeholder round or critic. |
| E4 | Coordinator, four stakeholders and critic | One round, no feedback revision. |
| E5 | Same six roles | Bounded negotiation and critic revisions. At most two revisions. |

The pilot gives AI workflows the same previous-day summary interface when available, including prior service and closing sources. E5's feedback loop and extra calls are part of the treatment. Do not claim a separately randomized memory effect. The request ceiling is 12 per AI day including retries. E4 and E5 have different effective call and solver opportunities even with equal per-call and per-solve caps. Record actual use. Never pool deterministic, mock, fallback, cached, replay or fresh inference observations as live AI.

## 2. Equity and objectives

**Recommendation — retain the current numerical hierarchy for the primary comparison.** The existing bounded integer objective maximizes essential consumption, then total consumption capped per household at half its need rounded up, then minimizes household expenditure in paisa. This protects some early coverage. It does not directly minimize Gini, income burden, group gaps or multiday deprivation.

Hard feasibility includes non-negative stocks, capacity, service zones, road range, tanker trips, withdrawal and refill bounds, reserves, configured prices, household budgets, horizon and state identity. Every admissible candidate must balance in integer litres with exactly zero system and account residuals. Household expenditure must remain within the daily budget in paisa. Independent arithmetic validation precedes admission.

The negotiated municipal cap, tanker dispatch and slot offers, coordinator price eligibility, and selected community withdrawal/refill caps can change feasible flows. The existing price switch uses the cheapest configured offer to enable the tanker class. It is not a separate price ceiling for each operator. Configured source prices and minimum reserves remain authoritative. Government group order and household affordability concerns enter negotiation, evidence and review as advice. They do not add a numerical reward. An agent can still alter a later bounded policy after feedback.

**Amendment proposed for a separate sensitivity study only.** After fixing the same three objective optima, consider a fourth, soft tie-break. Validate group names against the three configured groups and deduplicate. Allow a binary bonus per served litre below half need for at most one priority group. For each independently verified budget concern, discourage excess above 80% of that household's existing daily water budget, bounded by one budget per home. Normalize the two terms by city demand and total eligible budget, with equal weights and an explicit zero-denominator rule. The 80% is an experimental trigger, not an empirical affordability threshold. Require validated checked integer scaling and hand-solvable counterexamples before use. No new hard exclusions, extra stocks, budget relaxation or displacement of essential litres. No tie-break when primary optima cannot be certified. Record no-op frequency.

Apply the same mapping, frozen signal source and computation allowance across solver arms, including an optimizer control. Separately cross the presence of agent-supplied signals with mode if testing their contribution. Predefine a common deterministic signal source or a symmetric null for arms without the role. Do not grant E5 exclusive access to this objective. Report changes to feasible sets, group outcomes and solve success. Keep rule baselines unchanged and describe them as whole-system comparators.

## 3. Supervision and failure accounting

Pilot admission for deterministic and mock modes is an **automated evaluation-only projection**. It applies independent validation to the plan, records any critic verdict including Revise, and carries the projected close within the lab. No human signature or operational transaction is implied. This bypasses subjective selection for engineering checks and cannot establish live acceptance rates. Live pilot review is explicit and separate from operational approval. A reviewer can reject a projection. No research approval can execute a city delivery.

Proposed formal human rubric, written before outcomes are collected:

| Condition | Decision rule |
|---|---|
| Invalid, stale, unauthorized or infeasible | Never admit. Require correct plan, version and review ID, zero conservation errors, zero budget, capacity and eligibility violations. Record failure. |
| Feasible or optimal with no critic, or Pass | Inspect the same independent metrics and evidence. Human review required for live AI. Pass cannot waive validation. Record the reason, plan, verdict, reviewer code, decision time and wait. |
| Revise | Use only the mode's prescribed revision allowance. No discretionary extra solve. E4 has zero revisions. E5 stops at two or earlier if the request budget binds. |
| Final Revise | Preserve all rounds. Require explicit reason for an override, identifying unresolved harms and why the valid scarce allocation is accepted. Reject on a substantiated arithmetic or protocol defect. Never auto-approve. |
| Provider timeout, quota, bad schema or missing role | Keep each logged failure and only the common bounded in-workflow correction. No outside retry to improve an observation. Stop the dependent trajectory if no complete valid response. Pause live work for operator review. |
| Fallback, failure or rejection | Retain evidence. No advancement, substitution, imputation or denominator deletion. Later dependent days are unobserved. Other seeds and arms can continue. |
| Pause or crash | Finish a current attempt on normal pause. Retain interrupted work on restart. Never reissue an uncertain request. Refuse resume after source, dependency, provider or initial-state drift. |

Exact feasibility thresholds follow the model's integer constraints. A positive shortage by itself is never a protocol failure under scarcity. Flag any group with zero service despite positive need or any positive cost with zero income for explicit review. Review the worst served group and burden every day. Avoid inventing welfare or Gini cutoffs without empirical support. Review all arms against the same rubric in formal work, including logged review of deterministic outcomes. Separate human selection effects, report overrides and reasons by mode. The current automated rule projection alone is insufficient for this proposed human-reviewed formal protocol. Pilot UI permits a reasoned override. Formal reviewer identity, standardized reasons, counterbalancing and sign-off need a frozen record before launch.

## 4. Optimizer-only control

**Recommend E6 as an additional arm subject to approval.** Use the same environment, state, objective, per-solve limits, validation, supervisor rubric, horizon and outcome definitions with one solve per day, default policy, physical caps and no generated recommendations. Zero LLM calls. Compare E6 with E3–E5 to estimate the effect of the whole policy layer above optimization. Extra solves, different caps and human choices can still confound attribution. Report solver work and propose a separate equal-total-compute analysis. E6 is deliberately absent from pilot-v1.

## 5. Solver and reproducibility

Pin OR-Tools 9.15.6755, CP-SAT search seed 1 independent of population seeds, one worker, one concurrent lab solve, stable input order, **0.30 deterministic work units and 10 wall seconds per solve**, whichever binds first. See [OR-Tools parameters](https://raw.githubusercontent.com/google/or-tools/v9.15/ortools/sat/sat_parameters.proto). The guard is a solver setting, not a deadline for the whole workflow. Keep the ordinary city limit unchanged. The moderate pilot returned incumbents in 105 of 105 solves, 21 optimal and 84 feasible. Median solve time was 3.157 s and maximum 6.126 s. The repeat produced identical plans and projections, with a maximum of 8.486 s. Cross-scenario and live reliability are unproven.

Archive status, policy, objective, best bound, timing and plan. Where defined report the maximization bound gap as (bound − objective) / |objective|. Accept FEASIBLE only with independent checks, disclose unproven optimality and tabulate optimal-only sensitivity separately. UNKNOWN means no usable incumbent here, INFEASIBLE means no feasible plan and MODEL_INVALID requires suspending the block for engineering review. Preserve prior timeouts. No selective retries. Work units reduce timing dependence. They do not guarantee bitwise equality across processors, builds or server responses. Use saved plans for exact replay.

Use a single local server process, no other active solver or rendering benchmark, AC power, fixed hardware and locks. Record CPU, RAM headroom, paging and time before every formal block. Suspend for memory pressure. This host has about 7.5 GiB visible memory. No minimum hardware guarantee. Lock input and code hashes before starting. A separate SHA-256 digest of application sources supplements the base commit during development.

## 6. Cohort, metrics and statistical plan

Initial developmental block used seeds 17, 42 and 73 over seven moderate days. **Proposed next live feasibility check** uses those three matched seeds with separate IDs, never pooled into final data. Proposed initial formal cohort uses ten new prespecified seeds 101–110 in all six scenarios over seven days. Do not select seeds by outcomes. A separate analysis program and a frozen matching index across small live batches will be needed for combined reporting. Do not describe ten as adequately powered.

The primary descriptive estimands are differences in average daily unmet essential litres and daily household spending divided by income. Report demand denominators and matched contrasts E5 minus E1, E2, E3, E4 and, if approved, E6. Report all contrasts as descriptive. For clarity, for E5 − E2 a negative value means E5's quantity is smaller. Check both endpoints jointly because less spending can accompany worse access.

Average days within run, then give completed seeds equal weight within scenario and mode. Pair on identical scenario, seed and horizon. Report attempted and planned arm-days, failed days, incomplete runs, reasons and actual paired n. Primary complete-case contrasts are vulnerable to selection bias. Report completion alongside them and prespecify missing-outcome bounds (0 to essential need and 0 to total household budget divided by total income). Never substitute bounds into raw data. Undefined secondary ratios omit only undefined days and report available seed counts. Show mean and sample SD. For at least five pairs the lab also shows an exploratory 95% Student t interval on differences and paired dz = mean difference / sample SD when SD is positive. Approximate intervals assume independent, roughly normal paired differences. No significance claim, no household or day pseudoreplication and no pooling correlated scenarios as independent seeds.

Plan precision using observed paired SD from a fresh live pilot, a declared useful half-width and a t-based sample calculation. A starting estimate is ceil((1.96 × paired SD / half-width)²). The mock arm-level shortage SD was 763–965 L/day. E4–E5 mock differences were identically zero, so they cannot power a live contrast. Predeclare targets, for example 500 L/day and 0.01 percentage points, then use the larger required cohort for the two outcomes, account for incomplete pairs, and freeze before collection. If resources cannot support it, present a smaller exploratory study with uncertainty.

Secondary metrics include household and zone shortages, satisfaction, per-capita Gini and income-group satisfaction gap, spending by household and income group, tanker delivered / planned and capacity use, community withdrawals / available stock, refill, reserve, storage fill and depletion, physical loss, usable inventory and account residuals. Use N/A for zero denominators. Report valid structured calls / attempted calls, messages, revisions, provider failures, fallback attempts, solver outcomes, task and trajectory completion, wall and human times, per-role tokens and known costs. Provider p50 and nearest-rank p95 are based on reported live durations only. No dollar estimate from missing charges.

## 7. Free-tier feasibility

Use only an explicitly confirmed Groq Free account and the configured model. [Published Groq limits](https://console.groq.com/docs/rate-limits) for openai/gpt-oss-20b were 10 requests/min, 100/day, 8,000 tokens/min and 200,000/day at review. Actual organization limits, model access, token counts, other use and throttling govern. Confirm remaining quota in the account before every live batch. The application cannot verify billing status. No billing changes or paid fallback. The gate caps live batches at 100 potential requests and all jobs at 600 arm-days. It does not reserve account quota. A seven-day single AI trajectory at 12 requests/day fits the batch cap. Retain a buffer and separate live batches across quota windows.

| Design | Arm-days E1–E5 | Nominal calls | Maximum calls | Minimum request-quota days at nominal / cap |
|---|---:|---:|---:|---:|
| Moderate, 3 seeds × 7 days | 105 | 273 | 756 | 3 / 8 |
| Six scenarios, 10 seeds × 7 days | 2,100 | 5,460 | 15,120 | 55 / 152 |

Nominal = 1 + 6 + 6 calls per matched day with no retries or revisions. Ceiling = 3 × 12. The actual mock pilot used 399 local role calls. This is not a token measurement. Budget at least the greater of request-days and total measured token-days. Existing live pacing is 35 seconds between calls within workflow stages. Human review adds up to 1,260 AI decisions in the ten-seed design. E6 would add 420 solver days and no inference. Measure input and output tokens, rejection rates and human time in feasibility work before confirming the cohort. If blocked, preserve incomplete blocks and seek explicit protocol amendment.

**Approval gate.** Approve or amend the matched design, advisory equity policy and objective, human rubric, E6 recommendation, solver limits, seed and precision plan, and free-tier workload. No formal data or Phase 9 authorization is implied.
