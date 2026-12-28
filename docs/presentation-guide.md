# Instructor demonstration · eight minutes

**Question for the class** — When a city cannot meet everyone's needs, who receives water, who pays and who remains short?

Use the prepared Windows laptop with Chrome, hardware acceleration and WebGL 2. Bring the [illustrated manual](Urban%20Water%20Intelligence%20-%20User%20Manual.docx) in case a projector or graphics driver fails. The city, households and incomes are synthetic.

## Prepare before class

Open PowerShell in the repository root. Use the [locked setup](../README.md) once if the dependencies are absent. With the built client and environment present, only the second command is necessary. Skip both if the demo is already running.

```powershell
npm.cmd --prefix frontend run build
.\backend\.venv\Scripts\python.exe scripts/present.py
```

1. Open [the local presentation](http://127.0.0.1:8090/) in a fresh browser window. Keep the terminal open. Use **Guide** for six navigation shortcuts. Set browser zoom to 100%. Select **Map layers → Laptop rendering** for a lower resolution canvas. Try Golden hour and Auto orbit, then restore Daylight and Reset view.
2. In AI operations check that Recording offers E5, Moderate, seed 42, ID beginning `132d4aec`. In Research lab → Match batches check the saved feasibility comparison beginning `51b4f57f`. Return to Command center. These private artifacts stay on the prepared PC. A public checkout without the checkpoint can demonstrate mock runs and their playback. Use the [recorded screenshot](phase9/recording.png) if the historical example is missing.
3. Keep the port at 8090. This launcher removes the provider key in its own process, uses separate practice databases and protects the imported run. Leave the research controller closed. No provider login, billing or network inference is required.

## Walkthrough

| Time | Show and explain |
|---|---|
| 0:00–1:00 | [Command center](phase9/city.png). Select E-9, then search HH-027. Compare residents, income, stock and daily need. The zones contain 34, 33 and 33 homes. Point out the public source, two shared tanks and three tanker operators. |
| 1:00–2:00 | [Configuration](phase9/configuration.png). Start a new **Combined · E5 · Mock · seed 42** run with 12 requests and two allowed revisions. Keep Auto start off. Combined adds a price shock to severe scarcity. Leave the new run on Day 0. |
| 2:00–3:30 | [AI operations](phase9/recording.png). Choose the recorded E5 example, Day 2. Say “This is playback of a previous Groq session under moderate shortage.” Play, pause, use stage selection and inspect a role. The coordinator reconciles offers, households voice needs, government proposes safeguards, tankers offer deliveries, storage manages reserves and the critic scrutinizes results. |
| 3:30–4:30 | [Decision timeline](phase9/timeline.png). Jump to Validation, Fairness and Approval. OR-Tools computes flows. An independent check tests feasibility. The critic still requested revision after two attempts. A human accepted 4,216 L unmet across 34 homes with zero balance residual. Conservation cannot establish fairness. Playback changes no stocks. |
| 4:30–5:30 | Switch Recording to **Current run**. Say “This example now uses scripted roles.” Press Step day once. Inspect [the proposal](phase9/supervisor.png), terms, solver status, trips, shortage, costs and criticism. Show proposed interventions on the map. Rejection leaves stock unchanged. Modify requires a fresh solve and review. |
| 5:30–6:30 | On the city enable Executed routes. Open Operations → Supervisor, set visual speed to 0.5× and approve the validated **practice** plan if acceptable. Close the drawer. Follow [approved trips](phase9/distribution.png). Inspect [a short household](phase9/household.png), [Analytics](phase9/analytics.png) and [Audit trail](phase9/history.png). Read the actual figures. The animation speed has no effect on model time. |
| 6:30–7:15 | [Research lab](phase9/lab.png). Show the six modes, scenarios, workload and review rules. Use the existing [practice ledger](phase9/ledger.png) and [fixture checks](phase9/cases.png). Optional rehearsal only — select all six modes, Moderate alone, seed 42, one day, Engineering, Primary and Mock. Check six arm-days before launching. This evaluates projections in isolation. |
| 7:15–8:00 | [Match batches](phase9/comparison.png). Select the saved two-day feasibility study. Compare unmet litres and burden. E1 uses fixed rules, E2 scripted stakeholders, E3 one coordinator, E4 six roles in one round, E5 feedback and memory, E6 the optimizer alone. Show Export comparison. Explain the limits below. |

## Close with the evidence

The saved pilot combined genuine E3–E5 responses with offline controls and used different supervision across groups. One seed over two days tests feasibility. Separately, in the [frozen offline grid](phase8-verification.md), mock E5 under moderate scarcity left **1,013.6 L/day more unmet** than E6 on average but spent a slightly smaller share of income. Mock revisions often repeated the same plan. These results cannot establish that live agents outperform rules or improve fairness. Formal inference and behavioral evaluation are postponed.

If an operation appears slow, check the current status or Audit trail before acting again. Refresh to reconnect. Never approve twice. If a solver returns UNKNOWN, show that the gate withheld execution and use the recorded evidence. For keyboard use, Tab through controls, Enter to activate, Escape to close Guide and Home or End on the replay slider. On narrow screens scroll the navigation row. Exit with Ctrl+C in the presentation terminal. Leave the [research checkpoint](research-resumption.md) untouched.
