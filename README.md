# Urban Water Intelligence

**Phase 9 · Supervised city, offline presentation and research lab** | Agent Based Modelling, UET Lahore

*An Agentic AI-Based Framework for Equitable and Adaptive Urban Water Distribution Under Scarcity*

Can supervised coordination improve essential water access and affordability during shortages? The simulator combines a fully 3D browser city, 100 persistent synthetic households, six AI roles and an independently validated daily water model. All comparisons require observed results. Nothing here connects to municipal infrastructure.

## Classroom presentation

After the locked setup below, start the isolated classroom server from the repository root.

```powershell
npm.cmd --prefix frontend run build
.\backend\.venv\Scripts\python.exe scripts/present.py
```

Open [the demo](http://127.0.0.1:8090/) and select **Guide**. This server uses separate practice stores and removes the provider key in its own process. On the prepared laptop, AI operations also replays an actual two-day Groq record and Research lab opens a saved feasibility comparison. Public checkouts support offline and mock practice without the private recordings. Use the regular server on port 8000 for normal local operation.

[Illustrated Word manual](docs/Urban%20Water%20Intelligence%20-%20User%20Manual.docx) · [Eight-minute walkthrough](docs/presentation-guide.md) · [Audit](docs/phase9-audit.md) · [Verification and screenshots](docs/phase9-verification.md)

**Study status.** Phase 8 software and the offline campaign are complete. Formal live collection and the behavioral screen are suspended. Two seed 201 E1 projections have decisions. Day 3 awaits separate review. Preserve [the checkpoint and frozen controller](docs/research-resumption.md). Phase 10 has not started.

**Run a supervised day.** FastAPI owns a seeded synthetic population across E-9, F-11 and I-8, current stocks, plans and decisions. The React Three Fiber city displays 100 selectable homes, source structures, pipes and tanker routes in Coastal City. Open **Operations** to step a day, inspect role messages, review a feasible candidate and explicitly approve its execution. The map and metrics update from committed backend results.

![Coastal City with the supervised Day 1 outcome](docs/phase9/distribution.png)

**Explore the workspaces.** Choose the scenario, seed, duration and strategy in Configuration. Auto start prepares the next day and waits for explicit approval. In AI operations select a role, inspect the decision timeline or replay a committed day. Orange diamonds in Map layers identify proposed household destinations. Analytics shows committed outcomes only. Audit trail searches prior runs and their decisions. Research lab runs isolated synthetic pilots. Formal collection is gated.

![Role diagram and public recommendations](docs/phase9/recording.png)

See the [Phase 7.5 verification and screenshots](docs/phase7.5-verification.md) and [live review record](docs/phase7.5-audit.md).

![Phase 1 city explorer with all three synthetic zones](docs/city-phase1.png)

<details>
<summary>Inspect HH-027 in golden hour lighting</summary>

![Household HH-027 in E-9 with rooftop tanks, streetlights and its synthetic Day 0 profile](docs/city-golden-hour.png)

</details>

## Windows setup

Use PowerShell 7.4+ in the repository root with Git, CPython 3.14 (including pip and venv), Node 24 and npm 11 on PATH. Use a WebGL 2 browser. Browser tests use an installed Google Chrome. Verified versions are in the [journal](docs/progress.md).

```powershell
git clone https://github.com/Muhammad-Mateen207/Urban-Water-Management-.git .\uwi-check
Set-Location .\uwi-check
```

Skip the clone step if already in a checkout. Install from the committed locks. The first setup requires access to PyPI and the npm registry or a populated package cache. No global package installation, virtual environment activation, provider account or .env file is needed.

```powershell
python -m venv .tools
.\.tools\Scripts\python.exe -m pip install --disable-pip-version-check --only-binary=:all: uv==0.14.0
.\.tools\Scripts\uv.exe --version
.\.tools\Scripts\uv.exe sync --project backend --locked --no-python-downloads --no-build --link-mode=copy
npm.cmd --prefix frontend ci --ignore-scripts --no-audit --no-fund
```

The bootstrap tool lives in `.tools`, Python test packages in `backend/.venv` and TypeScript in `frontend/node_modules`. Repeat the last two install commands when the locks change. Use [uv locked sync](https://docs.astral.sh/uv/concepts/projects/sync/) and [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/) for routine setup.

## Run the city

Build before starting FastAPI. Both commands run offline after setup.

```powershell
npm.cmd --prefix frontend run build
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open [the city](http://127.0.0.1:8000/) or [a different seed](http://127.0.0.1:8000/?seed=17). Stop the server with Ctrl+C. For development, keep the API running and use `npm.cmd --prefix frontend run dev` in a second terminal. The [Vite client](http://127.0.0.1:5173/) proxies the API locally.

The day, mode and run status live in the header beside **Step day**, **Pause/Resume** and **Operations**. The view toggles share that header; the operations sheet opens on demand. If the page reports that the local API is an older build, stop the running FastAPI process and start it again with the command above. Uvicorn without `--reload` keeps its original route table in memory even after the source files change. Confirm [capabilities](http://127.0.0.1:8000/api/v1/config/capabilities) returns JSON, then use the page's automatic reconnect or Retry control. The initial Day 0 state needs this endpoint and `/api/v1/runs`; a 404 from either prevents a run from being created.

- Click a house to inspect residents, income, budget, essential requirement, current storage and, after execution, delivered, consumed, unmet and spent amounts. Search an ID such as HH-027 to center the camera. On smaller screens, open City overview to search.
- Drag to orbit, right-drag to pan and scroll to zoom. Use one finger to rotate or two to pan and pinch. On the focused map, use Q/E, arrow keys, +/− and Home.
- Select a zone to focus. Top view and the label toggle give unobstructed access to roofs. Colors identify zones. After an approved day, rings indicate actual essential-demand status: green satisfied, amber partial and red unmet. Day 0 has no satisfaction outcome.
- Selecting E-9, F-11 or I-8 outlines the houses in that zone and shows the count on the map. Clear the highlight with the close button.
- For a demonstration, choose **Golden hour**, then **Auto orbit** above the compass. Drag on the map or press **Pause orbit** to take control. Search for `HH-027` to approach the house from the street. **Daylight** restores the original lighting and **Reset view** returns to the city.
- The lighting presets, rooftop fittings, parked vehicles and shoreline are illustrative. Changing the lighting or moving the camera leaves the snapshot unchanged.
- **Operations → Overview** shows executed metrics, zone outcomes and current source stocks. **Agents** shows six role profiles, progressive public messages, negotiation, provider status and archived candidates. **Supervisor** shows the current plan, validator result, critique and recorded decisions. Approve to commit once, or reject/modify with a reason; a modification sets bounded policy terms for re-optimization of the same day.
- **Step day** prepares one candidate and leaves all stocks unchanged until an explicit approval. **Pause** blocks starting another day; **Resume** allows it. **Configuration** starts a fresh run with a chosen seed, scenario and E1–E5 arm. E1/E2 use offline rules; E3–E5 can use mock or explicitly selected Groq Free-tier calls when the server has a key. No live call happens by default. Requests and revisions are capped. Visual speed changes only route replay timing.
- A committed event starts tanker route replay from the executed route record. Source structures can be selected to inspect their current stock, reserve and price. The pipe overlay is a schematic of the fictional network; it is not measured infrastructure. Reloading reconnects to the durable run and audit history.
- Check [health](http://127.0.0.1:8000/api/v1/health) or read the [snapshot](http://127.0.0.1:8000/api/v1/snapshot). The optional seed is an integer from 0 through 2147483647, default 42. See [input assumptions](data/provenance/city-v1.md).

## Replay the Phase 2 daily water model

From the repository root, run the seven-day numerical fixture. The first day includes a municipal refill of a tanker and a community tank, two household deliveries, and an explicit transit loss. Later days consume available inventory. The command prints JSON with settings, calendar, source and household ledgers, routes, expenditure, unmet demand and closing stocks.

```powershell
Push-Location backend
try {
    $audit = .\.venv\Scripts\python.exe -m app.simulation.replay --seed 42 --days 7 --fixture ../data/synthetic/phase2-fixture.json | ConvertFrom-Json
    $audit.days[0].system
    $audit.days[0].households.'HH-001'
} finally {
    Pop-Location
}
```

Omit `--fixture` for a zero-transfer run. Use `--scenario` for a scenario family or `--settings` for a complete source configuration. Fixtures must be feasible under the chosen conditions. See the [model assumptions and ledger definitions](data/provenance/water-v1.md).

## Run the Phase 3 baselines

Run E1 and E2 with the same seed, scenario and horizon. Each command prints observed offline household records, source ledgers, transfers and daily metrics as JSON. These are exploratory runs on synthetic inputs.

```powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.research.baseline_replay --arm E1 --scenario moderate --seed 42 --days 7
    .\.venv\Scripts\python.exe -m app.research.baseline_replay --arm E2 --scenario moderate --seed 42 --days 7
} finally {
    Pop-Location
}
```

See the [declared policy rules and metric denominators](data/provenance/baselines-v1.md).

## Review a Phase 4 allocation candidate

Run the integer optimizer on the Day 0 synthetic fixture. The JSON contains the solver status, bound, plan, independent review and projected metrics.

```powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.optimization.replay --seed 42 --scenario moderate
} finally {
    Pop-Location
}
```

The [model and validator assumptions](data/provenance/optimization-v1.md) describe hard constraints and objective priorities. The plan remains a projection and is not applied to the city.

## Phase 2–4 audit

The [technical audit](docs/phase2-4-audit.md) records the requirement matrix, actual tests, defects, six-scenario E1/E2 pilot cohort and optimizer reviews. Reproduce its offline cohort from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe scripts\audit_phase2_4.py
```

The command writes raw run records and a provenance manifest under ignored `experiments/outputs/phase2-4-audit/`. Committed per-run summaries are [baselines](docs/audit-phase2-4-baselines.csv) and [optimizer reviews](docs/audit-phase2-4-optimizer.csv). These are synthetic pilot observations, not final research comparisons. The city retains its single-run supervised interface. Matched developmental pilots use a separate laboratory database.

## Run the Phase 5 role slice

The backend has six separate role contracts. The first three exchange structured coordinator, household and tanker messages; `--roles all` also exercises government, community storage and fairness roles against an independently reviewed projected plan. Both commands produce proposals only. They do not approve or execute water allocations. The browser now has a separate supervisor gate for executing a single run.

For an offline fixture run, from the repository root:

```powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.agents.demo --mode mock --roles all --seed 42 --scenario moderate --out ../experiments/outputs/phase5-mock.json
} finally {
    Pop-Location
}
```

For a genuine provider check, first confirm that your Groq account is on the **Free plan** and make `GROQ_API_KEY` available to the local Python process through a private environment variable. Keep its value out of commands, chat, files committed to Git and browser code. Then opt in explicitly:

```powershell
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.agents.demo --mode live --roles first3 --seed 42 --scenario moderate --max-requests 3 --out ../experiments/outputs/phase5-live.json
} finally {
    Pop-Location
}
```

The CLI returns a nonzero status on missing credentials, quota, network, provider or schema failure. It never switches a failed live call to mock. The local JSON records role messages, verified evidence, prompt hashes, usage when supplied, provider status and the explicit mode; it contains no credential. Live cost is recorded as unknown unless the provider reports it. The [role and provider contract](data/provenance/agents-v1.md) describes the checks and current integration boundary.

The [Phase 5 verification record](docs/phase5-verification.md) shows one completed live three-role exchange. The optional six-role live path remains incomplete: the Free-tier limit stopped one run, and later paced runs rejected an out-of-bounds community proposal. `--roles all` applies a 35-second minimum interval between live requests; every invalid or rate-limited run stops without applying water.

## Phase 6 local review workflow

Start the backend using the command above, then create a **mock** E5 run and prepare one day. The candidate is uncommitted. Inspect the returned `pending.workflow` calls, public messages, policy, solver status, independent review and critic before any decision.

```powershell
$apiBase = 'http://127.0.0.1:8000/api/v1'
$run = Invoke-RestMethod -Method Post -Uri "$apiBase/runs" -ContentType 'application/json' -Body '{"arm":"E5","mode":"mock","seed":42,"scenario":"moderate"}'
$candidate = Invoke-RestMethod -Method Post -Uri "$apiBase/runs/$($run.run_id)/proposals" -ContentType 'application/json' -Body '{}'
$candidate.pending.workflow | Format-List status,error,requests_used,revisions,policy,review,critic
```

After reviewing, submit `approve`, `reject` or `modify`. Rejection and modification require a reason and return the same day to proposal generation. An approval advances the day once and records actual execution and a source ledger. Use a fresh key for each distinct decision. Retrying the exact same request/key returns the original result.

```powershell
$decision = @{
    review_id = $candidate.review_id
    plan_id = $candidate.pending.plan.plan_id
    expected_state_version = $candidate.day
    idempotency_key = [guid]::NewGuid().ToString()
    action = 'approve'
    reason = ''
} | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri "$apiBase/runs/$($run.run_id)/decisions" -ContentType 'application/json' -Body $decision
$executed = Invoke-RestMethod -Uri "$apiBase/runs/$($run.run_id)/days/$($result.day)"
$events = Invoke-RestMethod -Uri "$apiBase/runs/$($run.run_id)/events?after=0"
```

Use `"arm":"E3"` for one model decision maker, `"arm":"E4"` for one six-role round, or `"arm":"E5"` for bounded critic revisions. E1/E2 require `"mode":"offline"`. To opt into Groq Free-tier calls, set `"mode":"live"` only after checking your account is on the Free plan and the private environment key is present. There is no automatic approval or paid fallback. Local SQLite run files are ignored under `experiments/outputs`. The same workflow is now accessible from the city. See [workflow provenance](data/provenance/workflow-v1.md), [Phase 6 verification](docs/phase6-verification.md) and [Phase 7 verification](docs/phase7-verification.md).

## Research Laboratory

**Inspect the completed feasibility check** in Match batches. Select the saved comparison beginning 51b4f57f on the original workstation. Raw data stays local. The [public evidence](docs/phase8-verification.md) includes the comparison, measured provider usage and review limitations.

**Pilot v2** adds E6 as an optional optimizer-only control. Select it alongside E1–E5 for a six-mode comparison. E6 cannot call a language model. The primary allocation hierarchy stays fixed. The two equity sensitivity variants operate only after primary optimality is proven. The feasibility preset locks the solver and inference budgets. The interface can estimate calls, but the account owner must confirm the Free plan and remaining quota before any live use.

**Supervision** supports explicit human review of every mode. Live inference always requires a decision. Enter a pseudonymous reviewer ID such as R-001, a reason and, when approving a Revise, an explicit override. Decisions apply only to the displayed research plan. Resume after a decision to continue or finalize the batch. The global simulation controls refer to the operational city.

**Match batches** combines disjoint terminal v2 records into a frozen comparison. Choose the same provider designation across the whole grid, including separate batches of offline controls. Use identical configurations apart from the selected arms, scenarios and seeds. Every planned cell must appear exactly once. Export the comparison together with its source archives. Old v1 pilots remain separately inspectable.

With the server running, open [Research lab](http://127.0.0.1:8000/#lab). **Design** defaults to three seeds, seven days, moderate shortage and E1–E5 with mock inference. Review the estimate and choose **Launch pilot**. E1 and E2 are deterministic. The lab projects validated outcomes in an isolated database. Nothing advances a city run.

![Matched pilot and allocation modes](docs/phase8/1440-design.png)

- **Run ledger** filters attempts and shows failures, projections, decisions and public communications. Pause takes effect at an attempt boundary. Select the saved ID to resume. A live proposal awaits human review and a reason. A decision leaves the pilot paused. Never start live work without confirming Groq Free access and quota.
- **Comparison** shows seed means, daily curves, matched pairs and diagnostic totals. Outcomes require complete runs. Inspect incomplete trajectories separately. **Protocol** exposes frozen settings and input hashes.
- **Ground truth** evaluates 15 versioned synthetic cases against three mock workflows. Click a result to inspect its evidence. Export the case suite separately.
- **Export pilot** creates a unique ZIP in the ignored local folder `experiments/outputs/lab-v1` and a browser download. Back up the whole folder privately. Run one local API process per lab database. A server restart can interrupt a job. Never launch two servers against the same lab store.

Check a complete ZIP with `backend\.venv\Scripts\python.exe scripts/verify_pilot.py path-to-pilot.zip`. Add `--repeat path-to-second.zip` to compare the same inputs, plans and projections. The verifier uses the Python standard library. Browser tests use an isolated laboratory folder. Set `$env:UWI_NATIVE_GPU="1"` to use Chrome's native graphics path on supported hosts. The default remains software rendering.

Read the [frozen UWI-F01 protocol](docs/phase8-protocol.md), [audit](docs/phase8-audit.md) and [verification evidence](docs/phase8-verification.md) before interpretation. The approved synthetic engineering campaign completed 2,520 primary arm-days, 144 separate sensitivity observations and 42 replication checks. E3–E5 used mock responses. The [figures and aggregate tables](docs/phase8/formal/) are engineering evidence only. Further fieldwork and the behavioral screen require separate authorization and current Free quota confirmation before inference.

Use `.\backend\.venv\Scripts\python.exe scripts/campaign.py status` for a read-only status check on the original workspace. The study databases, raw archives, review records and pre-registration live under ignored `experiments/outputs/UWI-F01`. A public checkout contains the configuration, scripts, tests and aggregate summaries. It cannot resume a private run from the Git files alone. See the verification report for the exact execution and integrity sequence.

## Verify locally or in Windows CI

```powershell
pwsh -NoProfile -File .\scripts\verify.ps1
```

The [script](scripts/verify.ps1) stops on failure. It checks the locks and installed tools, runs pytest, typechecks, builds and launches Playwright against a temporary server on port 8791. Leave that port free. Public checkouts skip the private document integrity test. If any original is present, the test requires all three and verifies each hash. Run these commands individually for diagnosis.

```powershell
.\.tools\Scripts\uv.exe lock --project backend --check --offline --no-cache
.\.tools\Scripts\uv.exe sync --project backend --locked --check --offline --no-cache --no-python-downloads
.\backend\.venv\Scripts\python.exe -m pytest -q backend/tests tests
npm.cmd --prefix frontend ls --depth=0
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run test:e2e
```

## Repository guide

| Path | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) and [blueprint](docs/Urban_Water_Intelligence_Blueprint.md) | Scope, phases and acceptance gates |
| [Source manifest](docs/source/SHA256SUMS) | Checksums only. The original PDF and two Word files stay in the private local workspace |
| [Architecture](docs/architecture.md) and [data dictionary](docs/data_dictionary.md) | Planned responsibilities, approval boundary, units and contracts |
| [Research protocol](docs/experiment_protocol.md) | Matched comparisons, outcomes and evidence requirements |
| [Defaults](backend/app/defaults.toml) and [.env.example](.env.example) | Local-only settings and empty backend placeholders |
| `backend/app`, `frontend/src` | Run API, daily model, supervisor gate, React city and procedural geometry |
| `data/{synthetic,provenance}`, `experiments/{configs,outputs,analysis}` | Future labeled inputs, frozen configurations and local results |
| `backend/tests`, `frontend/tests`, `tests` | API, compile-time, browser and cross-repository checks |
| [Decisions](docs/decisions.md), [progress](docs/progress.md), [verification record](docs/verification.md) | Rationale, next gate, commands and files |

Keep credentials out of the browser, Git and logs. **Paid API budget is zero.** Leave the template blank. The documented verifier uses only offline and mock modes; live inference requires explicit selection. Keep unpublished runs backed up separately because Git ignores their contents.

See the [Phase 2–4 audit](docs/phase2-4-audit.md), [Phase 7 audit](docs/phase7-audit.md) and [project progress](docs/progress.md). Later phases require separate authorization.
