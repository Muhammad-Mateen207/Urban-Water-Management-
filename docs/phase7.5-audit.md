# Phase 7.5 assessment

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
