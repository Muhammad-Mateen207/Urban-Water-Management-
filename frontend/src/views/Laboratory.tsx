import { useEffect, useState } from "react";
import { ArrowUpRight, Download, Pause, Play, Check, FlaskConical } from "lucide-react";
import { lab, download, type Pilot, type Entry, type Estimate, type Config, type Detail, type Suites } from "../api/lab";
import { Comparison } from "./Comparison";
import "../laboratory.css";

const arms = {E1:"Fixed rules",E2:"Traditional ABM",E3:"Single agent",E4:"One round",E5:"Hybrid MAS",E6:"Optimizer only"};
const scenarios = {normal:"Normal supply",moderate:"Moderate shortage",severe:"Severe shortage","price-shock":"Price shock",storage:"Shared storage",combined:"Combined crisis"};
const defaults:Config = {arms:Object.keys(arms).slice(0,5),purpose:"engineering",policy:"primary",supervision:"projection",scenarios:["moderate"],seeds:[17,42,73],days:7,
  provider:"mock",requests:12,revisions:2,work:0.3,seconds:10,free_confirmed:false};
const tabs=["Design","Comparison","Run ledger","Match batches","Ground truth","Protocol"];
const path=(id:string)=>"pilots/"+id;
const message=(e:unknown)=>e instanceof Error?e.message:"Request failed";
const pretty=(v:unknown)=>JSON.stringify(v,null,2);
type Task=(action:()=>Promise<void>)=>void;

function Design({launch,busy}:{launch:(c:Config)=>void;busy:boolean}){
  const [cfg,set]=useState(defaults);
  const [text,seeds]=useState("17, 42, 73");
  const [estimate,result]=useState<Estimate>();
  const [error,fail]=useState("");
  const update=(patch:Partial<Config>)=>{result(undefined);set({...cfg,...patch});};
  useEffect(()=>{
    let current=true;
    fail("");
    const timer=setTimeout(()=>{
      lab<Estimate>("estimate",cfg).then(r=>{if(current) result(r);}).catch(e=>{if(current) fail(message(e));});
    },180);
    return ()=>{current=false;clearTimeout(timer);};
  },[cfg]);
  const choices=(key:"arms"|"scenarios",options:Record<string,string>)=>
    <div className={"choices "+key}>{Object.entries(options).map(([id,label])=>{
      const on=cfg[key].includes(id);
      return <button key={id} aria-pressed={on} onClick={()=>update({[key]:Object.keys(options).filter(k=>k===id?!on:cfg[key].includes(k))})}>
        {key==="arms"?<b>{id}</b>:<i>{on&&<Check size={13}/>}</i>}{label}</button>;
    })}</div>;
  function field(key:"requests"|"revisions"|"days"|"work"|"seconds",label:string,min:number,max:number){
    return <label>{label}<input type="number" disabled={cfg.purpose==="feasibility"&&key!=="days"} min={min} max={max} step={key==="work"?0.01:1}
      value={Number.isNaN(cfg[key])?"":cfg[key]} onChange={e=>update({[key]:e.target.valueAsNumber})}/></label>;
  }
  const live=!!estimate?.live_cap;
  return <div className="labSplit">
    <article className="labForm">
      <details className="labHelp"><summary>How to design a fair comparison</summary><p>Try all six modes, one scenario, seed 42 and one day using Mock. Each mode starts with identical stocks. E6 isolates the optimizer. Compare unmet litres and burden together. For the presentation, go to Match batches to open a saved comparison without launching a pilot.</p></details>
      <h2><small>01</small> Allocation modes</h2>{choices("arms",arms)}
      <h2><small>02</small> Scenario blocks</h2>{choices("scenarios",scenarios)}
      <h2><small>03</small> Matched inputs</h2>
      <div className="labFields">
        <label>Seeds, comma separated<input value={text} onChange={e=>{
          seeds(e.target.value);
          update({seeds:e.target.value.split(",").map(n=>/^\d+$/.test(n.trim())?Number(n):NaN)});
        }}/></label>
        {field("days","Days per run",1,30)}
        <label>Inference<select value={cfg.provider} onChange={e=>update({provider:e.target.value==="live"?"live":"mock",free_confirmed:false})}>
          <option value="mock">Mock · local</option><option value="live">Groq · Free only</option></select></label>
      </div>
      <div className="labFields protocolFields">
        <label>Dataset<select value={cfg.purpose} onChange={e=>update(e.target.value==="feasibility"?
          {purpose:"feasibility",policy:"primary",requests:12,revisions:2,work:0.3,seconds:10,free_confirmed:false}:
          {purpose:"engineering",free_confirmed:false})}>
          <option value="engineering">Engineering pilot</option><option value="feasibility">Feasibility pilot</option></select></label>
        <label>Policy<select disabled={cfg.purpose==="feasibility"} value={cfg.policy} onChange={e=>update({policy:e.target.value as Config["policy"]})}>
          <option value="primary">Primary</option><option value="equity-common">Equity · common</option><option value="equity-roles">Equity · roles</option></select></label>
        <label>Supervision<select value={cfg.supervision} onChange={e=>update({supervision:e.target.value as Config["supervision"]})}>
          <option value="projection">Human for live</option><option value="human">Human for all</option></select></label>
      </div>
      {cfg.policy!=="primary"&&<p>Secondary solve after proven optimality · {cfg.policy==="equity-common"?"Lower group preference and budget signal for E3–E6":"Validated stakeholder signals only, neutral when absent"}. Original objective levels stay fixed.</p>}
      <div className="labFields limits">
        {field("requests","Calls / AI day",1,12)}{field("revisions","E5 revisions",0,2)}
        {field("work","Solver work",0.01,5)}{field("seconds","Wall cap (s)",1,60)}
      </div>
      <p>1–30 distinct seeds · 1–30 days · up to 12 calls and 2 revisions. Each solve uses one worker, seed 1 and a deterministic work limit (0.01–5) with a 1–60 s guard.</p>
    </article>
    <section className="loadSheet">
      <div className="loadHead"><small>Workload estimate</small><FlaskConical size={21}/></div>
      <div className="loadNumber"><strong data-testid="workload">{estimate?.slots??"—"}</strong> arm-days</div>
      <div className="loadBands">{cfg.arms.map(a=><span key={a}>{a}</span>)}</div>
      <dl>{[
        ["Matched blocks",estimate?.blocks],["Independent runs",estimate?.runs],["Solve ceiling",estimate?.solves],
        ["Solver cap · seconds",estimate?.solver_seconds],["Nominal AI calls",estimate?.nominal],["AI call ceiling",estimate?.request_cap],["Live calls at most",estimate?.live_cap]
      ].map(([label,n])=><div key={label}><dt>{label}</dt><dd>{n??"—"}</dd></div>)}</dl>
      {live?<label className="confirm"><input type="checkbox" checked={cfg.free_confirmed} onChange={e=>update({free_confirmed:e.target.checked})}/>I confirm Groq Free access and remaining quota. Each live proposal needs a human decision.</label>:
        <p>E1, E2 and E6 always run offline. Validated research projections stay separate from the city.</p>}
      {(error||estimate?.blocked)&&<div role="alert">{estimate?.blocked||error}</div>}
      <button className="go" disabled={busy||!estimate||!!estimate.blocked||(live&&!cfg.free_confirmed)} onClick={()=>launch(cfg)}>Launch pilot <ArrowUpRight size={17}/></button>
    </section>
  </div>;
}

function RecordView({value}:{value:unknown}){
  return <pre>{pretty(value)}</pre>;
}

function Ledger({pilot:p,task,refresh,busy}:{pilot:Pilot;task:Task;refresh:()=>void;busy:boolean}){
  const [arm,filter]=useState("");
  const [seed,pick]=useState("");
  const [scenario,choose]=useState("");
  const [key,select]=useState<number>();
  const [detail,set]=useState<Detail>();
  const [error,fail]=useState("");
  const [reason,note]=useState("");
  const [reviewer,identify]=useState("");
  const [override,confirmOverride]=useState(false);
  const cfg=p.manifest.config;
  const rows=p.rows.filter(r=>(!arm||r.arm===arm)&&(!seed||String(r.seed)===seed)&&(!scenario||scenario===r.scenario));
  const pending=p.rows.find(r=>r.status==="review");
  const row=rows.find(r=>r.key===key)??rows.find(r=>r.status==="review")??rows.at(-1);
  useEffect(()=>{
    let active=true;
    set(undefined);fail("");note("");confirmOverride(false);
    if(row) lab<Detail>(path(p.id)+"/attempts/"+row.key).then(d=>{if(active)set(d);}).catch(e=>{if(active)fail(message(e));});
    return ()=>{active=false;};
  },[p.id,row?.key,row?.status]);
  const d=detail?.key===row?.key&&detail?.status===row?.status?detail:undefined;
  const decide=(action:string)=>task(async()=>{
    if(!d?.review_id)return;
    await lab(path(p.id)+"/review",{action,reason,reviewer,override:action==="approve"&&override,review_id:d.review_id,version:d.day-1,
      plan_id:d.workflow?.plan?.plan_id,idempotency_key:crypto.randomUUID()});
    refresh();
  });
  return <>
    <div className="labTools">{([["Mode",arm,filter,cfg.arms],["Seed",seed,pick,cfg.seeds],["Scenario",scenario,choose,cfg.scenarios]] as const)
      .map(([title,value,change,items])=><select key={title} aria-label={"Filter "+title} value={value} onChange={e=>change(e.target.value)}>
        <option value="">All · {title}</option>{items.map(i=><option key={i}>{i}</option>)}</select>)}
      {pending&&<button className="solid" onClick={()=>{filter("");pick("");choose("");select(pending.key);}}>Review proposal</button>}
      <span>{rows.length} attempts</span></div>
    <div className="labSplit ledger">
      <div className="labScroll"><table><thead><tr>{["Mode","Scenario","Seed","Day","Status","Unmet L","Solver"].map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{rows.map(r=><tr key={r.key} aria-selected={r.key===row?.key} onClick={()=>select(r.key)}>
        <td><button>{r.arm} · {r.mode}</button></td><td>{r.scenario}</td><td>{r.seed}</td><td>{r.day}</td>
        <td>{r.status}{r.fallback&&" · fallback"}</td><td>{r.metrics.unmet_l??"—"}</td><td>{r.solver??"—"}</td></tr>)}</tbody></table></div>
      <article className="labDetail">{error||(!row?"No matching attempts":!d?"Reading record…":<>
        <small>Attempt {d.key} / {d.mode}</small>
        <h2>{d.arm} · Seed {d.seed} · Day {d.day}</h2>
        <p>{d.decision??d.status} {d.error}</p>
        {row.supervision&&<details><summary>Research supervision · {String(row.supervision.method)}</summary><RecordView value={row.supervision}/></details>}
        {!!row.equity?.length&&<details><summary>Equity contributions</summary><RecordView value={row.equity}/></details>}
        {d.workflow?.critic!=null&&<details open={d.status==="review"}><summary>Fairness critic · {row.critic}</summary><RecordView value={d.workflow.critic}/></details>}
        {d.projection&&<>
          <details open={d.status==="review"}><summary>Validation and plan</summary><RecordView value={[d.workflow?.review,d.workflow?.plan]}/></details>
          <details open><summary>Daily metrics</summary><RecordView value={d.projection.metrics}/></details>
          <details><summary>Zone shortages</summary><RecordView value={d.projection.zones}/></details>
          <details><summary>Household outcomes</summary><RecordView value={d.projection.households}/></details>
        </>}
        <details><summary>Full evidence and communication</summary><RecordView value={d}/></details>
        {d.status==="review"&&<><p>Confirm conservation, budgets and eligibility. Review unmet need and burdens. Feasibility alone cannot establish fairness.</p>
        <label>Reviewer ID<input placeholder="R-001" value={reviewer} onChange={e=>identify(e.target.value)}/></label>
        {row.critic==="revise"&&<label className="override"><input type="checkbox" checked={override} onChange={e=>confirmOverride(e.target.checked)}/>Override unresolved Revise for this research projection</label>}
        <label>Decision reason<input maxLength={300} value={reason} onChange={e=>note(e.target.value)}/></label>
        <div className="labTools">{["approve","reject"].map(a=><button key={a} disabled={busy||reason.trim().length<3||!/^R-[0-9]{3,6}$/.test(reviewer)||(a==="approve"&&row.critic==="revise"&&!override)} className="solid" onClick={()=>decide(a)}>{a} pilot projection</button>)}</div></>}
      </>)}</article>
    </div>
    <details><summary>Execution and interruption history</summary><RecordView value={p.actions}/></details>
  </>;
}

function Truth({task,busy}:{task:Task;busy:boolean}){
  const [suite,set]=useState<Suites|null>();
  const [index,pick]=useState(0);
  const [data,raw]=useState<unknown>();
  const [error,fail]=useState("");
  useEffect(()=>{let active=true;lab<Suites|null>("cases").then(s=>{if(active)set(s);}).catch(e=>fail(message(e)));return ()=>{active=false;};},[]);
  useEffect(()=>{
    let active=true;
    raw(undefined);
    if(suite)lab("cases/"+suite.id+"/"+index).then(d=>{if(active)raw(d);}).catch(e=>fail(message(e)));
    return ()=>{active=false;};
  },[suite,index]);
  const selected=suite?.rows[index];
  return <>
    <div className="labTools">
      <button className="solid" disabled={busy||suite===undefined} onClick={()=>task(async()=>{set(await lab<Suites>("cases",{}));pick(0);fail("");})}>Evaluate 15 cases</button>
      {suite&&<><strong>{suite.rows.filter(r=>r.passed).length} / {suite.rows.length} passed</strong>
        <span>{suite.version} · {new Date(suite.created).toLocaleString()}</span>
        <button disabled={busy} onClick={()=>task(()=>download("cases/"+suite.id))}><Download size={15}/> Export cases</button></>}
    </div>
    <p>Mock E3–E5 workflows · five standard, five boundary and five adversarial cases. Scores test arithmetic and safeguards. Live model quality remains unmeasured.</p>
    {error&&<p role="alert">{error}</p>}
    {suite&&selected&&<div className="labSplit ledger"><div className="labScroll">
      <table className="caseGrid"><thead><tr><th>Fixture</th><th>E3</th><th>E4</th><th>E5</th></tr></thead>
        <tbody>{suite.rows.map((r,i)=>i%3===0&&<tr key={r.code}><td><b>{r.code}</b> {r.title}</td>
          {suite.rows.slice(i,i+3).map((cell,j)=><td key={cell.arm}><button aria-pressed={index===i+j}
            aria-label={cell.code+" "+cell.arm} onClick={()=>pick(i+j)}>{cell.passed?"Pass":"Fail"}</button></td>)}</tr>)}</tbody>
      </table></div>
      <article className="labDetail"><small>{selected.code} / {selected.arm} · {selected.passed?"Pass":"Fail"}</small>
        <h2>{selected.title}</h2><p>{selected.assessment??(selected.code==="A5"?"Orchestration and schema":"Deterministic validation")} · live behavior unmeasured</p><p>{selected.error}</p>
        <h3>Expected</h3><RecordView value={selected.expected}/><h3>Observed</h3><RecordView value={selected.observed}/>
        <details><summary>Fixture inputs</summary><RecordView value={selected.inputs}/></details>
        <details><summary>Raw workflow and validation</summary><RecordView value={data}/></details>
      </article></div>}
  </>;
}

function Protocol({pilot:p}:{pilot:Pilot|undefined}){
  return <div className="labSplit"><article className="labForm">
    <h2>Development protocol</h2>
    <h3>Matching</h3><p>Each scenario and seed fixes the 100 homes, initial stocks and external calendar. Every mode starts fresh. E1 and E2 use rules. E3 uses one decision-maker, E4 one round and E5 negotiation, memory and bounded revision. E6 uses the same numerical optimizer with a default policy and no AI.</p>
    <h3>Allocation and supervision</h3><p>Maximize essential litres, then coverage of the first half of need, then minimize cost. The primary protocol keeps group recommendations advisory. Equity sensitivity can break proven ties only. Only independently validated feasible or optimal solver plans qualify. Feasible can be suboptimal.</p>
    <p>Offline and mock days use evaluation projections or explicit human decisions. A live day requires a human decision and reason. Failed, interrupted, rejected and fallback days end that trajectory. No pilot changes operational stocks.</p>
    <h3>Interpretation</h3><p>Complete runs contribute equally within a scenario. Paired comparisons require both runs. Unavailable values appear as dashes. These synthetic checks cannot establish superiority. Formal collection awaits approval.</p>
    </article><article className="labDetail"><h2>Frozen provenance</h2>
    {p?<><RecordView value={p.manifest.version}/>{(["config","settings","blocks"] as const).map(k=><details key={k}><summary>{k}</summary><RecordView value={p.manifest[k]}/></details>)}</>:<p>Launch a pilot to inspect its manifest.</p>}</article></div>;
}

export function Laboratory(){
  const [tab,view]=useState("Design");
  const [list,entries]=useState<Entry[]>([]);
  const [id,choose]=useState("");
  const [pilot,set]=useState<Pilot>();
  const [tick,update]=useState(0);
  const [error,fail]=useState("");
  const [busy,wait]=useState(false);
  function refresh(){update(n=>n+1);}
  useEffect(()=>{
    let active=true;
    let timer:ReturnType<typeof setTimeout>;
    async function poll(){
      try{
        const all=await lab<Entry[]>("pilots");
        if(!active)return;
        entries(all);
        const selected=id||localStorage.getItem("uwi-lab-pilot");
        const target=all.find(e=>e.id===selected)??all[0];
        if(!target){set(undefined);return;}
        if(id!==target.id){choose(target.id);return;}
        localStorage.setItem("uwi-lab-pilot",id);
        const data=await lab<Pilot>(path(id));
        if(!active)return;
        set(data);
        if(["running","pausing","queued"].includes(data.status))timer=setTimeout(poll,1500);
      }catch(e){if(active)fail(message(e));}
    }
    void poll();
    return ()=>{active=false;clearTimeout(timer);};
  },[id,tick]);
  const task:Task=async action=>{
    wait(true);fail("");
    try{await action();}catch(e){fail(message(e));}finally{wait(false);}
  };
  const p=pilot?.id===id?pilot:undefined;
  const launch=(cfg:Config)=>task(async()=>{
    const created=await lab<{id:string}>("pilots",cfg);
    choose(created.id);view("Run ledger");
  });
  const command=(action:string)=>task(async()=>{await lab(path(id)+"/"+action,{});refresh();});
  return <section className="laboratory">
    <nav>{tabs.map(t=><button key={t} aria-pressed={t===tab} onClick={()=>view(t)}>{t}</button>)}
      {!!list.length&&<select aria-label="Saved pilot" value={id} onChange={e=>choose(e.target.value)}>
        {list.map(r=><option value={r.id} key={r.id}>{r.id.slice(0,8)} · {r.status} · {new Date(r.created).toLocaleDateString()}</option>)}</select>}
    </nav>
    {error&&<div role="alert">{error} <button onClick={()=>{fail("");refresh();}}>Refresh</button></div>}
    {busy&&<span role="status">Processing request…</span>}
    {p&&tab!=="Ground truth"&&tab!=="Match batches"&&<div className="labStatus">
      <strong>{p.status}</strong><span>{p.manifest.config.purpose??"legacy"} · {p.manifest.config.policy??"primary"}</span><progress value={p.resolved} max={p.manifest.workload.slots}/>
      <span>{p.resolved} / {p.manifest.workload.slots} resolved</span>
      <span>{p.rows.filter(r=>r.status==="accepted").length} accepted</span>
      <span>{p.note}</span>
      {p.status==="running"&&<button disabled={busy} onClick={()=>command("pause")}><Pause size={14}/> Pause pilot</button>}
      {["queued","paused"].includes(p.status)&&<button disabled={busy} onClick={()=>command("resume")}><Play size={14}/> Resume pilot</button>}
      {p.status==="review"&&tab!=="Run ledger"&&<button className="solid" onClick={()=>view("Run ledger")}>Open review</button>}
      <button disabled={busy} onClick={()=>task(()=>download(path(id)))}><Download size={15}/> Export pilot</button>
    </div>}
    <div hidden={tab!=="Design"}><Design launch={launch} busy={busy}/></div>
    {tab==="Match batches"&&<Matches list={list} task={task} busy={busy}/>}
    {tab==="Ground truth"&&<Truth task={task} busy={busy}/>}
    {tab==="Protocol"&&<Protocol pilot={p}/>}
    {tab==="Comparison"&&p&&<Comparison key={p.id} pilot={p}/>}
    {tab==="Run ledger"&&p&&<Ledger key={p.id} pilot={p} task={task} refresh={refresh} busy={busy}/>}
    {["Comparison","Run ledger"].includes(tab)&&!p&&<p>{id?"Loading pilot…":"Launch a pilot in Design to see the records here."}</p>}
  </section>;
}

type Frozen = Pilot & {sources:Record<string,{status:string}>;match_hash:string};
function Matches({list,task,busy}:{list:Entry[];task:Task;busy:boolean}){
  const [saved,history]=useState<{id:string;created:string}[]>([]);
  const [chosen,pick]=useState<string[]>([]);
  const [match,show]=useState<Frozen>();
  const [records,details]=useState<Pilot[]>([]);
  const [error,fail]=useState("");
  useEffect(()=>{
    let active=true;
    async function load(){
      const entries=await lab<{id:string;created:string}[]>("matches");
      if(!active)return;
      history(entries);
      const eligible=list.filter(e=>["complete","incomplete"].includes(e.status));
      const info:Pilot[]=[];
      for(const entry of eligible){
        if(!active)return;
        const p=await lab<Pilot>(path(entry.id));
        if(p.manifest.config.purpose)info.push(p);
      }
      if(active)details(info);
    }
    void load().catch(e=>fail(message(e)));
    return ()=>{active=false;};
  },[list]);
  return <>
    <h2>Frozen comparisons</h2>
    <p>Combine terminal pilot batches with the same protocol, horizon, provider and supervision. Each scenario, seed and mode must occur once. Failed trajectories stay in the record. Legacy v1 pilots are available separately.</p>
    {error&&<p role="alert">{error}</p>}
    {!saved.length&&!records.length&&!error&&<p role="status">No comparison loaded yet. Complete two compatible batches to create one here.</p>}
    <div className="matchList">{records.map(p=>{
      const c=p.manifest.config;
      return <label key={p.id}>
        <input type="checkbox" aria-label={"Include "+p.id} checked={chosen.includes(p.id)} onChange={e=>{
          pick(e.target.checked?[...chosen,p.id]:chosen.filter(id=>id!==p.id));
          show(undefined);
        }}/>
        <code>{p.id.slice(0,8)}</code><b>{c.arms.join(" · ")}</b>
        <span>{c.purpose} · {c.policy} · {c.arms.some(a=>["E3","E4","E5"].includes(a))?c.provider:"offline"}</span>
        <span>{c.scenarios.join(", ")} · seeds {c.seeds.join(", ")} · {c.days} days</span><code>{p.status}</code>
      </label>;
    })}</div>
    <div className="labTools">
      <button className="solid" disabled={busy||chosen.length<2} onClick={()=>task(async()=>{
        const m=await lab<Frozen>("matches",chosen);
        show(m);history([m,...saved.filter(s=>s.id!==m.id)]);
      })}>Freeze comparison</button>
      <select aria-label="Saved comparison" value={match?.id??""} onChange={e=>{
        const id=e.target.value;
        if(id)task(async()=>{const m=await lab<Frozen>("matches/"+id);show(m);pick(Object.keys(m.sources));});
      }}>
        <option value="" disabled>Open saved comparison</option>
        {saved.map(s=><option key={s.id} value={s.id}>{s.id.slice(0,10)} · {new Date(s.created).toLocaleDateString()}</option>)}
      </select>
      {match&&<button disabled={busy} onClick={()=>task(()=>download("matches/"+match.id))}><Download size={15}/> Export comparison</button>}
    </div>
    {match&&<>
      <div className="summaryRow"><b>Saved comparison · {match.manifest.config.purpose}</b> {match.manifest.config.seeds.length} seed(s) · {match.manifest.config.days} days · {match.manifest.config.arms.join(" / ")}
      <p>{match.manifest.config.provider==="live"?"Recorded provider results. Inspect call status and exclusions.":"Mock or offline results only."} {match.manifest.config.seeds.length<5?"Small sample. Treat differences as descriptive.":""}</p></div>
      <details><summary>{match.status} · {match.manifest.config.purpose} · {match.manifest.config.policy} · source records</summary><RecordView value={match.sources}/></details>
      <Comparison key={match.id} pilot={match}/>
    </>}
  </>;
}
