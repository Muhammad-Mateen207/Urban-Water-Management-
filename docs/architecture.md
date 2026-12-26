# Target architecture

Design contract for the [blueprint](Urban_Water_Intelligence_Blueprint.md) §§2–5 and the architecture document's nine-stage cycle.

## Implemented in Phase 1

The loopback server exposes `GET /api/v1/health` and `GET /api/v1/snapshot?seed=42`. It also serves a previously built frontend at `/`. No session, write operation, inference or outbound data service is needed. The run ID identifies a reproducible starting fixture. A future mutable run will need its own identity.

FastAPI validates the query, creates synthetic records and serializes a frozen Pydantic snapshot. The client validates the payload before rendering. React Three Fiber batches the island into instanced meshes. Each household has a matching hit volume at its backend coordinates. Selection maps the instance index to the original record. Streets, parked cars, docks, trees and rooftop fittings are scenic. The next sections describe the target system.

## System boundary

The main view will be an interactive React and TypeScript city using React Three Fiber, Three.js and Drei. The camera orbits, pans and zooms over roads, 100 selectable homes, municipal supply, pipes, community tanks and tanker depots. Text and symbols accompany status colors. Show planned and executed deliveries separately. Animate only committed outcomes. Visual speed never advances the model clock.

FastAPI owns the simulation. REST accepts validated commands and exposes snapshots. Ordered WebSocket events follow persistence. Reconnect uses a sequence cursor or reloads a snapshot. Overview, agent control room, supervisor, experiment lab and configuration views share that state. The service runs on loopback only.

```mermaid
flowchart TD
    UI[3D city and research views] -->|commands| API[FastAPI]
    API --> S[Daily Python ABM snapshot]
    S --> P[Selected policy]
    P -->|E5| C[LangGraph coordinator]
    C <-->|tasks and proposals| R[Four stakeholder roles]
    C --> O[OR-Tools]
    P -->|other arms under their own rules| O
    O --> V[Independent validator]
    V -->|verified evidence in E5| F[Fairness and affordability critic]
    F -->|revision| C
    V -->|invalid| P
    V -->|feasible with applicable critique| H[Supervisor gate]
    H -->|reject or modify| P
    H -->|current approval| D[Atomic execution and SQLite audit]
    D -->|ordered events| UI
    D -->|prior outcomes| S
```

The numerical step preserves baseline decisions under common constraints. The critic's advice accompanies review and cannot authorize a plan. The [protocol](experiment_protocol.md) defines the differences between arms.

## Phase 5 implemented boundary

The backend now has six strict public role schemas, separate role profiles and bounded read-only evidence tools. A provider interface supports an explicitly labeled deterministic mock and an opt-in Groq Free-tier adapter. The coordinator, household and tanker roles exchange real structured messages in one straight-line slice; an optional six-role slice also reads an independently reviewed projected result for the fairness role. The backend stamps run, state and day identity and checks proposals against the frozen evidence. These messages are candidate advice only. LangGraph negotiation, previous-day memory, approval, persistence, event delivery and the operational city remain later gates. See [agent provenance](../data/provenance/agents-v1.md) and [Phase 5 verification](phase5-verification.md).

## Six role profiles

| Role | Read-only evidence and task | Public output |
| --- | --- | --- |
| Coordinator | Snapshot, previous outcomes, role proposals | Assignments, conflicts, bounded preferences, revision requests |
| Household representative | Group demand, exceptional shortages, household budgets | Essential access and affordability requests |
| Tanker representative | Available stocks, capacities, costs, routes, allowed prices | Eligible offers, prices and slots |
| Government | Municipal availability, policy bounds and group outcomes | Rationing priorities and safeguards |
| Community storage | Tank stocks, reserves, service eligibility | Refill, withdrawal and reserve terms |
| Fairness and affordability critic | Independently verified measures and violations | Referenced findings, pass or revision advice |

Each future profile requires a goal, backstory, task, input context, read-only tool allowlist and strict Pydantic schema. Record evidence IDs, public rationale and tool outputs. Exclude private reasoning, secrets and arbitrary execution tools. Household entities live in Python. The household representative summarizes them in a bounded request.

## Daily transaction

1. Freeze a versioned snapshot for the dataset, scenario, seed, arm and day.
2. Have the coordinator assign tasks using verified prior outcomes.
3. Collect stakeholder proposals against that snapshot.
4. Reconcile conflicts, with at most two revision rounds initially.
5. Compute quantities, schedules and costs deterministically, retaining solve status and any timeout or gap.
6. Recompute balances, limits and fairness independently. Route failures to the originating policy. The critic interprets verified evidence in E5.
7. Require explicit human review in live operation. Changes and rejections return to that policy for recalculation and validation. An infeasible, duplicate or stale plan cannot execute.
8. Atomically persist one approved execution, actual flows, consumption, charges, balances, version and day. A replay returns the recorded outcome.
9. Audit results, update shared memory and publish ordered events. Reset starts a new run and invalidates prior approvals.

The backend must stop on exhausted budgets or explicitly mark failures and fallback. Even a feasible fallback needs approval. No real-world control, paid inference or automatic alternate provider is allowed.

## Phase 6 implemented workflow boundary

The [versioned workflow](../data/provenance/workflow-v1.md) now runs E3/E4/E5 candidate routes through LangGraph, the common optimizer and independent validator. SQLite holds supervisor review records and atomically commits exactly one validated day per approved review. Rejected and modified reviews retain a reason for the next proposal. The REST API and ordered WebSocket events expose the run, public role messages, plan, decision and executed day to future frontend views. The city explorer has not yet been connected to these events; that is the Phase 7 gate.
