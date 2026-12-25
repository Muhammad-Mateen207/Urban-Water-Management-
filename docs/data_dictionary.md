# Data contracts

The Phase 1 [snapshot schema](../backend/app/simulation/city.py) and [client validator](../frontend/src/api/snapshot.ts) cover synthetic starting profiles only. See the [input manifest](../data/provenance/city-v1.md) for generation assumptions. Remaining fields below are planned under [blueprint §4](Urban_Water_Intelligence_Blueprint.md). No measured inputs or experimental results have been generated.

## Units and identity

Use stable, opaque string IDs. Day, state version and per-run event sequence are integers. One tick covers one day. Use integer litres (L), integer paisa and price in paisa/L for accounting. Display PKR at 100 paisa per PKR. Record conversion and rounding before admitting finer-grained input. Keep income and charges on the same time basis.

| Record | Required information and constraints |
| --- | --- |
| Input provenance | Dataset version, field, source or assumption, unit, year if known, geography, observed/estimated/synthetic status, rationale, limitations |
| Run | run_id, arm, seed, scenario, horizon, starting dataset hash, versions, exogenous calendar, review mode |
| Snapshot | run_id, day, state_version, entity records with unique IDs. Household IDs persist across days |
| Household | Zone, synthetic position, occupants, essential L/person/day, optional nonessential L/day, income group, daily income and budget, capacity, opening stock, eligibility, behaviour |
| Municipal supply | Opening stock, actual external inflow, outage, zone and pipe limits, tariff |
| Tanker | Operator, vehicle, source, stock, capacity, trip limit, route and slot eligibility, costs, allowed price interval |
| Community tank | Capacity, opening stock, reserve, withdrawal and refill limits, refill origin, eligible recipients |
| Road network | Node and edge IDs, positions, distances with declared units, travel weights, allowed routes |
| Proposal | Run, day, scenario, state version, schema version, role, bounded terms, evidence IDs, public rationale, status and errors |
| Plan and review | Immutable plan_id, run_id, expected_state_version, schedule, solver and validation records, review ID, decision, reason, reviewer mode, idempotency_key |
| Event | Snapshot identity, monotonic sequence, timestamp, event type and typed payload. Persist before publishing |
| Outcome | Per household and day, planned and actual receipts by source, usable quantity, essential and optional consumption, unmet demand, closing stock, charges |
| Ledger | Source, destination, transfer ID, opening stock, external inflow, internal receipts and dispatches, consumption, explicit losses and external outflows, closing stock |

## Accounting checks for later phases

Essential demand equals occupants multiplied by the configured per-person daily requirement. Usable water includes opening stock and actual usable receipts. Serve essential demand first. Unmet essential demand equals essential demand less essential consumption.

For each store, opening stock plus external inflow and transfers in equals closing stock plus transfers out, consumption, losses and external outflows. Across all stores, internal transfers cancel. Register replenishment once. Retained usable water is separate from physical loss.

Reject unknown fields or IDs, stale versions, negative quantities, insufficient funds, impossible routes, excess trips, and violations of supply, storage, price or reserve constraints. Distinguish planned, delivered, consumed and retained quantities. Record any subsidy separately with its payer and funding cap.
