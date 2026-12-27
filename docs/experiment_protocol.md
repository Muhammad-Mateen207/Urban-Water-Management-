# Evaluation plan · Formal collection pending

The research proposal asks whether supervised coordination improves access and affordability. The architecture document specifies the daily cycle. The lecture requires a single-agent comparison and original evidence. The [manifest](source/SHA256SUMS) identifies these private sources. Follow [blueprint §6](Urban_Water_Intelligence_Blueprint.md) for detailed case designs and definitions. Improvement and novelty remain hypotheses.

## Matched comparisons

| Arm | Decision process |
| --- | --- |
| E1 | Conventional fixed rules and ordering |
| E2 | Traditional ABM with predefined stakeholder behaviour |
| E3 | Single LLM, same available information and common optimization and validation |
| E4 | One round of multi-agent coordination without iterative critic feedback |
| E5 | Six-role hybrid with critic, bounded revision and prior-day memory |
| E6, optional | Optimization only with E5 objective and hard constraints |

Test E1–E5. Preserve E1, E2 and E5 as the original comparison. Keep E1 and E2 policies independent of E5. Enforce physical validation in every arm. Disclose differences in objectives, constraints, information, supervision and inference budget.

Clone each starting state. Match population, routes, source constraints, horizon, scenario calendar and seed. Key independent exogenous draws by seed, day and entity. Compare normal supply, moderate shortage, severe shortage, tanker price shock, community storage intervention and combined crisis. Pilot small matched blocks before freezing configuration, analysis and primary outcomes. Report paired differences, number of matched runs, failures and between-seed variability. Households and days in the same run are dependent.

Live plans require human approval. Match the declared review policy across arms. Label any predetermined automated experiment review as evaluation-only. Keep fresh inference, replay, cache, mock, fallback and failed results separate. Record quota-blocked cohorts as incomplete.

## Measures and evidence

| Measure | Basis |
| --- | --- |
| **Unmet essential demand** | Litres unmet and share of total essential demand using actual essential consumption |
| **Affordability burden** | Household charges divided by income over the same period, by income group. Flag nonpositive income |
| Expenditure | Actual household payments per day and horizon, excluding public subsidies |
| Allocation inequality | Per-person essential access Gini and income-group satisfaction gap alongside unmet need |
| Tanker efficiency | Successful eligible litres over feasible planned litres, completions and capacity use |
| Community storage | Withdrawals over opening usable stock plus eligible refills, reserves, depletion and demand served |
| Wastage and balance | Physical losses over opening stock plus inflow, retained stock separately, source and system residuals |

Use N/A for undefined ratios and all-zero Gini. Record numerators and denominators. Track task success, invalid proposals, errors, violations, revisions, latency with human wait separated, calls, retries, per-role tokens and actual cost or unknown.

The [Phase 8 pilot protocol](phase8-protocol.md) governs development. The lab implements 15 versioned fixtures, five each for standard, boundary or unavailable, and adversarial or invalid cases. E3, E4 and E5 use matched mock inputs in the lab. Separate deterministic rejections from agent behaviour. A supplemental blinded 1–5 judge may score explanations against verified facts with a fixed rubric, recorded model and prompt, plus manual spot checks.

Preserve immutable CSV and JSON evidence for household, tanker and storage days, ledgers, proposed and executed plans, decisions, solver status, public communications, usage, exceptions, fixtures, run summaries and failures. Include seeds, scenario, dataset, Git and lockfile revisions, provider, model, sampling settings and prompt/schema versions. Exclude authentication data and private reasoning. Verify literature independently before making paper claims. Synthetic inputs support controlled comparisons only.
