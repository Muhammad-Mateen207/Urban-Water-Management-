import { lazy, Suspense, useEffect, useState } from "react";
import { Activity, AlertCircle, ChevronDown, CircleCheck, Pause, Play, RefreshCw, Settings2, ShieldCheck, Users } from "lucide-react";
import { isWorking, useRun } from "../state/useRun";
import type { Replay } from "../views/Collaboration";
import type { RunEvent } from "../api/runs";

export type Control = ReturnType<typeof useRun>;
type View = "overview" | "agents" | "supervisor" | "configuration";
export const armNames: Record<string,string> = {E1:"Fixed municipal rules", E2:"Traditional stakeholder ABM", E3:"Single AI coordinator", E4:"One-round multi-agent", E5:"Multi-agent with critic feedback"};
const Workspace = lazy(() => import("../views/Workspace"));
import { Navigation, CityBar, type Route } from "./Navigation";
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
    ["Affordability burden", metric?.affordability_fraction == null ? null : (Number(metric.affordability_fraction)*100).toFixed(4), "%"],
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

export function Agents({control}: {control:Control}) {
  const messages = control.events.filter(item => item.kind === "role_message");
  const calls = control.events.filter(item => item.kind === "agent_call");
  const negotiation = control.events.filter(item => ["negotiation_issue","policy_negotiated","revision_requested"].includes(item.kind));
  return <div className="opsContent">
    <p className="opsNote">{control.run?.mode === "live" ? "Live Groq Free tier" : control.run?.mode === "mock" ? "Mock role provider · no live inference" : "Offline rule policy · no AI calls"}. Messages appear as each role finishes and remain in the run log.</p>
    <div className="roleGrid">{roles.map(role => {
      const latest = [...calls].reverse().find(item => item.payload.role === role);
      return <div key={role}><b>{role}</b><span>{latest ? String(latest.payload.provider_status ?? "attempted") : "awaiting call"}</span></div>;
    })}</div>
    {control.run?.pending?.workflow.error && <p role="alert">{control.run.pending.workflow.status} · {control.run.pending.workflow.error}</p>}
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

export function Supervisor({control}: {control:Control}) {
  const [decision,setDecision]=useState("");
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
  const send = async (action:"approve"|"reject"|"modify") => {
    if(run?.mode==="live" && !confirm("Confirm "+action+" for live day "+(run.day+1)+"? "+(action==="approve"?"This commits the validated allocation.":"This returns the proposal for revision.")))return;
    setDecision(action);
    try {
      await control.review(action,actionReason,changes);
      setReason("");
    } catch {
      // The shared control reports the server error in the persistent toast.
    } finally {
      setDecision("");
    }
  };
  return <div className="opsContent">
    <p className="opsNote">Only a feasible, current plan can be approved. A displayed plan does not change stocks until approval commits it.</p>
    {pending?.plan ? <>
      <div className="reviewState"><ShieldCheck size={18}/><b>{pending.workflow.review?.feasible ? "Validated candidate" : "Infeasible candidate"}</b><span>{pending.workflow.provider_mode} · {pending.workflow.status}</span></div>
      <p className="opsTiny">Plan {pending.plan.plan_id} · state version {pending.expected_day} · solver {pending.plan.solver_status}</p>
      {pending.workflow.error && <p role="alert">Workflow: {pending.workflow.error}</p>}
      {pending.workflow.review?.reason && <p role="alert">{pending.workflow.review.reason}</p>}
      <details><summary>Planned transfers · {pending.plan.transfers.length}</summary>{pending.plan.transfers.length ? <div className="transferList">{pending.plan.transfers.map((move,index) => <div key={index} className="opsRow"><b>{move.source} → {move.destination}</b><span>{move.litres} L · loss {move.loss_l} L{move.slot ? ` · slot ${move.slot}` : ""}</span></div>)}</div> : <p className="opsEmpty">Zero-delivery candidate.</p>}</details>
      <h3>Review evidence</h3><div className="opsRow"><b>Independent validator</b><span>{pending.workflow.review?.feasible ? "feasible" : "failed"}</span></div>
      <div className="opsRow"><b>Requests / revisions</b><span>{pending.workflow.requests_used} / {pending.workflow.revisions}</span></div>
      {pending.workflow.critic && <details><summary>Fairness critique</summary><pre>{JSON.stringify(pending.workflow.critic.proposal ?? pending.workflow.critic,null,2)}</pre></details>}
      {pending.workflow.negotiation?.map((record,index) => <details key={index}><summary>Negotiation round {index+1}</summary><pre>{JSON.stringify(record,null,2)}</pre></details>)}
      <label className="opsField">Reason for rejection or modification<textarea value={actionReason} maxLength={500} onChange={e=>setReason(e.target.value)} placeholder="Explain the change"/></label>
      {run?.arm !== "E1" && run?.arm !== "E2" && <div className="changeFields"><p className="opsTiny">Changes apply only through Modify and re-optimize. Approval accepts the displayed plan.</p><h3>Policy changes for re-optimization</h3>
        <label><input type="checkbox" checked={allowTanker} onChange={e=>setAllowTanker(e.target.checked)}/> Allow tankers</label>
        <label><input type="checkbox" checked={allowCommunity} onChange={e=>setAllowCommunity(e.target.checked)}/> Allow community storage</label>
        <label>Maximum tanker price (paisa/L)<input type="number" min="0" max="100" value={price} onChange={e=>setPrice(e.target.value)} placeholder="No override"/></label>
        <label>Municipal cap (L/household)<input type="number" min="0" max="1000" value={municipal} onChange={e=>setMunicipal(e.target.value)} placeholder="No override"/></label>
      </div>}
      <div className="reviewActions"><button onClick={()=>void send("approve")} disabled={control.acting || !pending.workflow.review?.feasible}>{decision==="approve"?"Executing…":"Approve and execute"}</button>
        <button onClick={()=>void send("reject")} disabled={control.acting || actionReason.trim().length<3}>Reject</button>
        {run?.arm !== "E1" && run?.arm !== "E2" && <button onClick={()=>void send("modify")} disabled={control.acting || actionReason.trim().length<3}>Modify and re-optimize</button>}</div>
    </> : <p className="opsEmpty">{isWorking(run ?? null) ? "The plan is being prepared. Role events will appear in Agent control." : "No plan is awaiting review. Use Step day to prepare one."}</p>}
    <h3>Decision history</h3>{!control.decisions.length&&<p className="opsTiny">No decisions recorded for this run.</p>}{control.decisions.map((decision,index) => <details key={index}><summary>{decision.action} · {decision.review_id.slice(0,8)}</summary><p>{decision.reason || "No reason recorded"}</p><pre>{JSON.stringify(decision.result,null,2)}</pre></details>)}
  </div>;
}

const conditions:Record<string,string> = {
  normal:"Base offer",moderate:"75% of base offer",severe:"50% offer · more outages",
  "price-shock":"Tanker prices +30%",storage:"Refill limit +50%",combined:"Severe + tanker shock"
};

const help:Record<string,string>={
  E1:"Each home may receive up to 75 municipal litres in ID order. No tankers or community withdrawals.",
  E2:"Fixed household rules combine municipal supply, storage and priced tanker requests.",
  E3:"One coordinator proposes terms for the optimizer. There is no separate critic.",
  E4:"Six roles negotiate once. The critic can flag a problem but cannot start another round.",
  E5:"Six roles can revise the plan after criticism. Check whether a revision actually changed the schedule."
};
export function Configuration({control,expanded=false}: {control:Control;expanded?:boolean}) {
  const run = control.run;
  const [duration,setDuration] = useState(run?.duration ?? 7);
  const [seed,setSeed] = useState(run?.seed ?? 42);
  const [scenario,setScenario] = useState(run?.scenario ?? "moderate");
  const [arm,setArm] = useState(run?.arm ?? "E5");
  const [mode,setMode] = useState(run?.mode === "live" ? "live" : "mock");
  useEffect(() => { if(run) {setDuration(run.duration ?? 7);setSeed(run.seed);setScenario(run.scenario);setArm(run.arm);setMode(run.mode === "live" ? "live" : "mock");} },[run?.run_id]);
  const offline = arm === "E1" || arm === "E2";
  return <div className="opsContent">
    <p className="opsNote">A new run starts at Day 0 with synthetic households and estimated source limits.</p>
    {expanded && <div className="scenarioList">{control.capabilities?.scenarios.map(key=>
      <button key={key} aria-pressed={scenario===key} onClick={()=>setScenario(key)}>
        <strong>{key.replaceAll("-"," ")}</strong><span>{conditions[key]}</span>
      </button>)}</div>}
    {expanded&&<div className="setupHint"><b>{arm} / {armNames[arm]}</b><p>{help[arm]}</p></div>}
    <label className="opsField">Duration (days)<input type="number" min={1} max={3650} value={duration || ""} onChange={e=>setDuration(e.target.valueAsNumber)}/></label>
    <label className="opsField">Seed<input type="number" min="0" max="2147483647" value={Number.isNaN(seed)?"":seed} onChange={e=>setSeed(e.target.valueAsNumber)}/></label>
    <label className="opsField">Scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{control.capabilities?.scenarios.map(name => <option key={name} value={name}>{name}</option>)}</select></label>
    <label className="opsField">Allocation arm<select value={arm} onChange={e=>setArm(e.target.value)}>{control.capabilities?.arms.map(name => <option key={name} value={name}>{name} · {armNames[name]}</option>)}</select></label>
    <label className="opsField">Provider mode<select value={offline ? "offline" : mode} disabled={offline} onChange={e=>setMode(e.target.value)}><option value="offline" hidden={!offline}>Offline rules</option><option value="mock">Mock</option><option value="live" disabled={!control.capabilities?.groq_key_available}>Live Groq Free tier</option></select></label>
    <p className="opsTiny">{offline?"This baseline runs with offline rules.":mode==="live"?"Groq calls use the server account.":"Deterministic fixtures simulate role responses."}{!offline&&!control.capabilities?.groq_key_available?" Live mode requires a server key.":""}</p>
    {(!Number.isInteger(duration)||duration<1||duration>3650||!Number.isInteger(seed)||seed<0||seed>=2**31)&&
      <p role="alert">Use whole numbers. Duration is 1–3,650 days and seed is 0–2,147,483,647.</p>}
    <p className="configSummary">{scenario} · {arm} · {offline?"offline":mode} · {duration || "—"} days · seed {Number.isNaN(seed)?"—":seed}</p>
    <button className="primary" disabled={!run || isWorking(run) || !Number.isInteger(seed) || seed<0 || seed>=2**31 || !Number.isInteger(duration) || duration<1 || duration>3650 || (!offline && mode==="live" && !control.capabilities?.groq_key_available)} onClick={()=>{
      if ((run?.day || run?.pending) && !confirm("Stop this run and discard any pending proposal? Committed days stay in history.")) return;
      void control.reset({seed,scenario,arm,duration,mode:offline?"offline":mode}).catch(()=>{});
    }}>Start new run with these settings</button>
    <p className="opsTiny">Current run {run?.run_id ?? "loading"} · version {run?.day ?? 0}</p>
    <p className="opsTiny">Groq key: {control.capabilities?.groq_key_available ? "available on server" : "unavailable"}. Model: {control.capabilities?.provider_model ?? "unavailable"}. The key is never sent to this page.</p>
    <h3>Input provenance</h3><p className="opsTiny">Dataset city-v1 · synthetic households · configured source capacities, prices and reserves. All currency is paisa internally; 100 paisa = PKR 1.</p>

  </div>;
}

export function Operations({route, control, pipes, setPipes, speed, setSpeed}: {route:Route;control:Control;pipes:boolean;setPipes:(v:boolean)=>void;speed:number;setSpeed:(v:number)=>void}) {
  const [open,setOpen] = useState(false);
  const [view,setView] = useState<View>("overview");
  const [requests,setRequests] = useState(()=>Number(sessionStorage.getItem("requests") ?? 10));
  const [revisions,setRevisions] = useState(()=>Number(sessionStorage.getItem("revisions") ?? 2));
  const run = control.run;
  const pending = run?.pending;
  const [replay,setReplay]=useState<Replay|null>(null);
  const [auto,setAuto] = useState(false);
  useEffect(()=>{if(replay)setAuto(false)},[replay]);
  const complete = Boolean(run?.duration && run.day >= run.duration);
  useEffect(() => {if(route!=="city")setOpen(false)},[route]);
  useEffect(() => {
    sessionStorage.setItem("requests",String(requests));
    sessionStorage.setItem("revisions",String(revisions));
  },[requests,revisions]);
  useEffect(() => {
    if (!auto || !run || control.acting) return;
    if (complete || control.error || ["failed","needs_revision","stopped","pending_fallback_review"].includes(run.status)) {
      setAuto(false);
      return;
    }
    if (run.status !== "ready" || run.paused || pending) return;
    const timer = setTimeout(()=>void control.step(requests,revisions)?.catch(()=>setAuto(false)), 1200);
    return ()=>clearTimeout(timer);
  },[auto,run,control.acting,control.error,requests,revisions,complete,pending]);
  const limits = <>
    <label>Requests <input type="number" min="1" max="12" value={requests} onChange={e=>setRequests(Math.max(1,Math.min(12,Math.trunc(Number(e.target.value)))))}/></label>
    <label>Revisions <input type="number" min="0" max="2" value={revisions} onChange={e=>setRevisions(Math.max(0,Math.min(2,Math.trunc(Number(e.target.value)))))}/></label>
  </>;
  return <div className="opsDock">
    <Navigation route={route} pending={Boolean(pending)}/>
    {route==="city" ? <CityBar control={control} auto={auto} setAuto={setAuto} complete={complete}/> :
      <Suspense fallback={<div className="workspacePage">Opening workspace…</div>}>
        <Workspace onReplay={setReplay} replay={replay} key={route} route={route} control={control} limits={limits}/>
      </Suspense>}
    <div className="opsBar"><div className="opsStatus" aria-live="polite"><span className={run ? "signal ready" : control.error ? "signal fault" : "signal waiting"}/><div><strong>{replay?"Replay D"+replay.day:"Day "+(run?.day ?? 0)}</strong><span>{replay?replay.source:complete ? `${run?.mode} · complete` : run?.paused ? `${run.mode} · paused` : run ? `${run.mode} · ${run.status.replaceAll("_"," ")}` : control.error ? "API unavailable" : "connecting"}</span></div></div>
      <button title="Step one day" aria-label="Step day" onClick={()=>void control.step(requests,revisions)?.catch(()=>{})} disabled={!!replay || control.acting || complete || auto || !run || run.paused || isWorking(run) || Boolean(pending)}><Play size={15}/><span>Step day</span></button>
      <button title={run?.paused ? "Resume simulation" : "Pause simulation"} aria-label={run?.paused ? "Resume" : "Pause"} onClick={()=>void control.pause(!run?.paused)?.catch(()=>{})} disabled={!!replay || control.acting || !run}>{run?.paused ? <Play size={15}/> : <Pause size={15}/>}<span>{run?.paused ? "Resume" : "Pause"}</span></button>
      <button className="opsOpen" aria-label="Operations" aria-expanded={open} onClick={()=>{if(route!=="city") location.hash="city"; setOpen(!open)}}><Settings2 size={15}/><span>Operations</span><ChevronDown size={14}/></button></div>
    {control.error && <div className="opsToast surface" role="alert"><AlertCircle size={19}/><div><strong>{run ? "Simulation needs attention" : "Simulator API unavailable"}</strong><p>{control.error}</p></div><button aria-label="Retry simulation connection" title="Retry connection" onClick={control.retryConnection}><RefreshCw size={17}/></button></div>}
    {open && route==="city" && <section className="opsPanel surface" aria-label="Water operations">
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
        {limits}
      </div>
    </section>}
    {control.lastCommit && route==="city" && <div className="deliveryBanner surface" role="status"><CircleCheck size={16}/>Day {control.lastCommit.day} committed · {Object.keys(control.lastCommit.payload.tanker_routes ?? {}).length} tanker trips</div>}
  </div>;
}
