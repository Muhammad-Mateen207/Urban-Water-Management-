import { useEffect, useState } from "react";
import { Activity, AlertCircle, ChevronDown, CircleCheck, Pause, Play, RefreshCw, Settings2, ShieldCheck, Users } from "lucide-react";
import { isWorking, useRun } from "../state/useRun";
import type { RunEvent } from "../api/runs";

type Control = ReturnType<typeof useRun>;
type View = "overview" | "agents" | "supervisor" | "configuration";
const roles = ["coordinator", "household", "tanker", "government", "community", "fairness"] as const;
const pretty = (value: unknown) => typeof value === "number" ? value.toLocaleString() : value == null ? "N/A" : String(value);
const summary = (event: RunEvent) => `${event.kind.replaceAll("_", " ")} · preparing day ${event.day+1} · #${event.sequence}`;

function Overview({control}: {control:Control}) {
  const city = control.snapshot;
  if (!city) return <p>Loading run state…</p>;
  const metric = city.metrics;
  const fields: [string, unknown, string][] = [
    ["Essential demand", metric?.essential_demand_l, "L"], ["Unmet demand", metric?.unmet_l, "L"],
    ["Expenditure", metric?.expenditure_paisa == null ? null : Number(metric.expenditure_paisa)/100, "PKR"],
    ["Affordability burden", metric?.affordability_fraction == null ? null : (Number(metric.affordability_fraction)*100).toFixed(1), "%"],
    ["Access inequality (Gini)", metric?.access_gini, ""], ["Tanker delivered", metric?.tanker_delivered_l, "L"],
    ["Community withdrawal", metric?.community_withdrawal_l, "L"], ["Physical loss", metric?.physical_loss_l, "L"],
    ["System balance residual", metric?.water_balance_residual_l, "L"]
  ];
  return <div className="opsContent">
    <p className="opsNote">{city.day ? `Verified, executed day ${city.day}` : "No day executed yet. These are synthetic starting stocks."}</p>
    {city.day > 0 && <div className="metricGrid">{fields.map(([label,value,unit]) => <div key={label}><span>{label}</span><strong>{pretty(value)} {unit}</strong></div>)}</div>}
    <h3>Zones</h3>{Object.entries(city.zones).map(([zone,values]) => <div className="opsRow" key={zone}><b>{zone}</b><span>{values.households} homes · {values.unmet_l == null ? "awaiting day" : `${values.unmet_l} L unmet`}</span></div>)}
    <h3>Source stocks</h3>{city.sources.map(source => <div className="opsRow" key={source.id}><b>{source.id} · {source.kind}</b><span>{source.current_stock_l.toLocaleString()} / {source.capacity.toLocaleString()} L</span></div>)}
    {city.latest && <details><summary>Source ledgers and system balance</summary><pre>{JSON.stringify({system:city.latest.system, sources:city.sources.map(source => ({id:source.id, ledger:city.latest?.ledger[source.id]}))},null,2)}</pre></details>}
  </div>;
}

function Agents({control}: {control:Control}) {
  const messages = control.events.filter(item => item.kind === "role_message");
  const calls = control.events.filter(item => item.kind === "agent_call");
  const negotiation = control.events.filter(item => ["negotiation_issue","policy_negotiated","revision_requested"].includes(item.kind));
  return <div className="opsContent">
    <p className="opsNote">{control.run?.mode === "live" ? "Live Groq Free tier" : control.run?.mode === "mock" ? "Mock role provider · no live inference" : "Offline rule policy · no AI calls"}. Messages appear as each role finishes and remain in the run log.</p>
    <div className="roleGrid">{roles.map(role => {
      const latest = [...calls].reverse().find(item => item.payload.role === role);
      return <div key={role}><b>{role}</b><span>{latest ? String(latest.payload.provider_status ?? "attempted") : "awaiting call"}</span></div>;
    })}</div>
    <h3>Public role messages</h3>{messages.length ? messages.map(item => {
      const proposal = item.payload.proposal as Record<string,unknown> | undefined;
      return <details key={item.sequence} className="messageRecord"><summary><b>{String(item.payload.from_role)}</b><small>day {String(proposal?.day ?? item.day+1)} · #{item.sequence}</small></summary>
        <p>{String(proposal?.public_rationale ?? "No public rationale")}</p>
        <p>Evidence: {Array.isArray(proposal?.evidence_refs) ? proposal.evidence_refs.join(", ") : "none"}</p>
        <pre>{JSON.stringify(proposal,null,2)}</pre></details>;
    }) : <p className="opsEmpty">No role messages for this run.</p>}
    <h3>Negotiation and revisions</h3>{negotiation.length ? negotiation.map(item => <details key={item.sequence}><summary>{summary(item)}</summary><pre>{JSON.stringify(item.payload,null,2)}</pre></details>) : <p className="opsEmpty">No negotiation recorded.</p>}
    <h3>Provider calls</h3>{calls.map(item => <details key={item.sequence}><summary>{String(item.payload.role)} · {String(item.payload.provider_status)} · #{item.sequence}</summary><pre>{JSON.stringify(item.payload,null,2)}</pre></details>)}
    <h3>Earlier candidates</h3>{control.history.map(item => <details key={item.review_id}><summary>Day {item.day+1} · {item.status} · {item.review_id.slice(0,8)}</summary><pre>{JSON.stringify(item.candidate.workflow.negotiation ?? [],null,2)}</pre></details>)}
  </div>;
}

function Supervisor({control}: {control:Control}) {
  const [actionReason,setReason] = useState("");
  const [price,setPrice] = useState("");
  const [municipal,setMunicipal] = useState("");
  const [allowTanker,setAllowTanker] = useState(true);
  const [allowCommunity,setAllowCommunity] = useState(true);
  const run = control.run;
  const pending = run?.pending;
  const changes: Record<string,number|boolean> = {allow_tanker:allowTanker, allow_community:allowCommunity};
  if (price !== "") changes.max_tanker_price_paisa_per_l = Number(price);
  if (municipal !== "") changes.municipal_cap_l_per_household = Number(municipal);
  const send = async (action:"approve"|"reject"|"modify") => { await control.review(action,actionReason,changes).then(() => setReason("")).catch(() => {}); };
  return <div className="opsContent">
    <p className="opsNote">Only a feasible, current plan can be approved. A displayed plan does not change stocks until approval commits it.</p>
    {pending?.plan ? <>
      <div className="reviewState"><ShieldCheck size={18}/><b>{pending.workflow.review?.feasible ? "Validated candidate" : "Infeasible candidate"}</b><span>{pending.workflow.provider_mode} · {pending.workflow.status}</span></div>
      <p className="opsTiny">Plan {pending.plan.plan_id} · state version {pending.expected_day} · solver {pending.plan.solver_status}</p>
      {pending.workflow.error && <p role="alert">Workflow: {pending.workflow.error}</p>}
      {pending.workflow.review?.reason && <p role="alert">{pending.workflow.review.reason}</p>}
      <h3>Planned transfers</h3>{pending.plan.transfers.length ? <div className="transferList">{pending.plan.transfers.map((move,index) => <div key={index} className="opsRow"><b>{move.source} → {move.destination}</b><span>{move.litres} L · loss {move.loss_l} L{move.slot ? ` · slot ${move.slot}` : ""}</span></div>)}</div> : <p className="opsEmpty">Zero-delivery candidate.</p>}
      <h3>Review evidence</h3><div className="opsRow"><b>Independent validator</b><span>{pending.workflow.review?.feasible ? "feasible" : "failed"}</span></div>
      <div className="opsRow"><b>Requests / revisions</b><span>{pending.workflow.requests_used} / {pending.workflow.revisions}</span></div>
      {pending.workflow.critic && <details><summary>Fairness critique</summary><pre>{JSON.stringify(pending.workflow.critic.proposal ?? pending.workflow.critic,null,2)}</pre></details>}
      {pending.workflow.negotiation?.map((record,index) => <details key={index}><summary>Negotiation round {index+1}</summary><pre>{JSON.stringify(record,null,2)}</pre></details>)}
      <label className="opsField">Reason for rejection or modification<textarea value={actionReason} maxLength={500} onChange={e=>setReason(e.target.value)} placeholder="Explain the change"/></label>
      {run?.arm !== "E1" && run?.arm !== "E2" && <div className="changeFields"><h3>Policy changes for re-optimization</h3>
        <label><input type="checkbox" checked={allowTanker} onChange={e=>setAllowTanker(e.target.checked)}/> Allow tankers</label>
        <label><input type="checkbox" checked={allowCommunity} onChange={e=>setAllowCommunity(e.target.checked)}/> Allow community storage</label>
        <label>Maximum tanker price (paisa/L)<input type="number" min="0" max="100" value={price} onChange={e=>setPrice(e.target.value)} placeholder="No override"/></label>
        <label>Municipal cap (L/household)<input type="number" min="0" max="1000" value={municipal} onChange={e=>setMunicipal(e.target.value)} placeholder="No override"/></label>
      </div>}
      <div className="reviewActions"><button onClick={()=>void send("approve")} disabled={!pending.workflow.review?.feasible}>Approve and execute</button>
        <button onClick={()=>void send("reject")} disabled={actionReason.trim().length<3}>Reject</button>
        {run?.arm !== "E1" && run?.arm !== "E2" && <button onClick={()=>void send("modify")} disabled={actionReason.trim().length<3}>Modify and re-optimize</button>}</div>
    </> : <p className="opsEmpty">{isWorking(run ?? null) ? "The plan is being prepared. Role events will appear in Agent control." : "No plan is awaiting review. Use Step day to prepare one."}</p>}
    <h3>Decision history</h3>{control.decisions.map((decision,index) => <details key={index}><summary>{decision.action} · {decision.review_id.slice(0,8)}</summary><p>{decision.reason || "No reason recorded"}</p><pre>{JSON.stringify(decision.result,null,2)}</pre></details>)}
  </div>;
}

function Configuration({control}: {control:Control}) {
  const run = control.run;
  const [seed,setSeed] = useState(run?.seed ?? 42);
  const [scenario,setScenario] = useState(run?.scenario ?? "moderate");
  const [arm,setArm] = useState(run?.arm ?? "E5");
  const [mode,setMode] = useState(run?.mode === "live" ? "live" : "mock");
  useEffect(() => { if(run) {setSeed(run.seed);setScenario(run.scenario);setArm(run.arm);setMode(run.mode === "live" ? "live" : "mock");} },[run?.run_id]);
  const offline = arm === "E1" || arm === "E2";
  return <div className="opsContent">
    <p className="opsNote">Inputs are synthetic or estimated. A new run starts from Day 0; it does not claim measured city data.</p>
    <label className="opsField">Seed<input type="number" min="0" max="2147483647" value={seed} onChange={e=>setSeed(Number(e.target.value))}/></label>
    <label className="opsField">Scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{control.capabilities?.scenarios.map(name => <option key={name} value={name}>{name}</option>)}</select></label>
    <label className="opsField">Allocation arm<select value={arm} onChange={e=>setArm(e.target.value)}>{control.capabilities?.arms.map(name => <option key={name} value={name}>{name}</option>)}</select></label>
    <label className="opsField">Provider mode<select value={offline ? "offline" : mode} disabled={offline} onChange={e=>setMode(e.target.value)}><option value="offline" hidden={!offline}>Offline rules</option><option value="mock">Mock</option><option value="live" disabled={!control.capabilities?.groq_key_available}>Live Groq Free tier</option></select></label>
    <button className="primary" onClick={()=>void control.reset({seed,scenario,arm,mode:offline?"offline":mode}).catch(()=>{})}>Start new run with these settings</button>
    <p className="opsTiny">Current run {run?.run_id ?? "loading"} · version {run?.day ?? 0}</p>
    <p className="opsTiny">Groq key: {control.capabilities?.groq_key_available ? "available on server" : "unavailable"}. Model: {control.capabilities?.provider_model ?? "unavailable"}. The key is never sent to this page.</p>
    <h3>Input provenance</h3><p className="opsTiny">Dataset city-v1 · synthetic households · configured source capacities, prices and reserves. All currency is paisa internally; 100 paisa = PKR 1.</p>
    <h3>Experiment lab</h3><p className="opsTiny">Matched multi-run experiments and exports are scheduled for Phase 8. This control operates one supervised run.</p>
  </div>;
}

export function Operations({control, pipes, setPipes, speed, setSpeed}: {control:Control;pipes:boolean;setPipes:(v:boolean)=>void;speed:number;setSpeed:(v:number)=>void}) {
  const [open,setOpen] = useState(false);
  const [view,setView] = useState<View>("overview");
  const [requests,setRequests] = useState(10);
  const [revisions,setRevisions] = useState(2);
  const run = control.run;
  const pending = run?.pending;
  return <div className="opsDock">
    <div className="opsBar"><div className="opsStatus" aria-live="polite"><span className={run ? "signal ready" : control.error ? "signal fault" : "signal waiting"}/><div><strong>Day {run?.day ?? 0}</strong><span>{run?.paused ? `${run.mode} · paused` : run ? `${run.mode} · ${run.status}` : control.error ? "API unavailable" : "connecting"}</span></div></div>
      <button title="Step one day" aria-label="Step day" onClick={()=>void control.step(requests,revisions)?.catch(()=>{})} disabled={!run || run.paused || isWorking(run) || Boolean(pending)}><Play size={15}/><span>Step day</span></button>
      <button title={run?.paused ? "Resume simulation" : "Pause simulation"} aria-label={run?.paused ? "Resume" : "Pause"} onClick={()=>void control.pause(!run?.paused)?.catch(()=>{})} disabled={!run}>{run?.paused ? <Play size={15}/> : <Pause size={15}/>}<span>{run?.paused ? "Resume" : "Pause"}</span></button>
      <button className="opsOpen" aria-label="Operations" aria-expanded={open} onClick={()=>setOpen(!open)}><Settings2 size={15}/><span>Operations</span><ChevronDown size={14}/></button></div>
    {control.error && <div className="opsToast surface" role="alert"><AlertCircle size={19}/><div><strong>{run ? "Simulation needs attention" : "Simulator API unavailable"}</strong><p>{control.error}</p></div><button aria-label="Retry simulation connection" title="Retry connection" onClick={control.retryConnection}><RefreshCw size={17}/></button></div>}
    {open && <section className="opsPanel surface" aria-label="Water operations">
      <div className="opsTabs" role="tablist">
        {([["overview",Activity],["agents",Users],["supervisor",ShieldCheck],["configuration",Settings2]] as const).map(([name,Icon]) => <button key={name} role="tab" aria-selected={view===name} onClick={()=>setView(name)}><Icon size={16}/>{name}</button>)}
      </div>
      <div className="opsHeadline"><strong>{view === "agents" ? "Agent control" : view[0]!.toUpperCase()+view.slice(1)}</strong><span>{control.connected ? "Event stream connected" : "Reconnecting · history polled"}</span></div>
      {!run && <div className="opsConnection"><AlertCircle size={18}/><p>{control.error || "Connecting to the local simulation service…"}</p><button onClick={control.retryConnection}><RefreshCw size={15}/>Retry connection</button></div>}
      {view === "overview" && <Overview control={control}/>}
      {view === "agents" && <Agents control={control}/>}
      {view === "supervisor" && <Supervisor control={control}/>}
      {view === "configuration" && <Configuration control={control}/>}
      <div className="opsFoot"><label><input type="checkbox" checked={pipes} onChange={e=>setPipes(e.target.checked)}/> Distribution pipes</label>
        <label>Visual speed <select value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value="0.5">0.5×</option><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label>
        <label>Requests <input type="number" min="1" max="12" value={requests} onChange={e=>setRequests(Math.max(1,Math.min(12,Number(e.target.value))))}/></label>
        <label>Revisions <input type="number" min="0" max="2" value={revisions} onChange={e=>setRevisions(Math.max(0,Math.min(2,Number(e.target.value))))}/></label>
      </div>
    </section>}
    {control.lastCommit && <div className="deliveryBanner surface" role="status"><CircleCheck size={16}/>Day {control.lastCommit.day} committed · executed routes</div>}
  </div>;
}
