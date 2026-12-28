import { useEffect, useState, type ReactNode } from "react";
import { CircleCheck, FlaskConical, Radio } from "lucide-react";
import { Laboratory } from "./Laboratory";
import { Collaboration, dayOf, type Replay } from "./Collaboration";
import { Configuration, Supervisor, armNames, type Control } from "../components/Operations";
import type { Route } from "../components/Navigation";
import { getArchive, getDay, getTrends, getEvents, getDecisions, getHistory, type Run } from "../api/runs";

const titles = {configuration:"Simulation configuration", agents:"AI agent operations", supervisor:"Decision and approval center", overview:"Analytics and insights", history:"Audit trail", lab:"Research laboratory"};
const fmt = (n:unknown) => typeof n==="number"?n.toLocaleString(undefined,{maximumFractionDigits:4}):"—";
const pct = (n:unknown) => typeof n==="number"?(100*n).toFixed(3)+"%":"—";

function Review({control}:{control:Control}) {
  const pending=control.run?.pending;
  const w=pending?.workflow;
  const m=w?.projected_metrics;
  const terms=w?.negotiation?.at(-1);
  const critic=w?.critic?.proposal as Record<string,unknown>|undefined;
  return <section className="sheet">
    <h2>{pending?"Day "+(pending.expected_day+1)+" proposal":"Supervisor queue"}</h2>
    {!pending?<><p>No allocation awaiting a decision.</p><p>Use Step day to prepare a candidate, then check demand, cost and access before you decide.</p><a href="#agents">Follow the workflow →</a></>:<>
      {m && <div className="forecast"><strong>{pct(1-Number(m.unmet_fraction))}</strong> projected demand met
        <progress value={1-Number(m.unmet_fraction)} max={1}/>
        <p>Committed day {control.run?.day} · {control.snapshot?.metrics?pct(1-Number(control.snapshot.metrics.unmet_fraction)):"No prior outcome"}</p>
        </div>}
      <p>{w?.provider_mode} · {w?.status} · {pending.plan?.transfers.length} planned transfers</p>
      {control.snapshot?.sources.map(s=>{
        const litres=pending.plan?.transfers.filter(t=>t.source===s.id).reduce((sum,t)=>sum+t.litres,0);
        return <div className="opsRow" key={s.id}>{s.id} · {s.kind} dispatch<span className="meter"><i style={{width:100*(litres??0)/Math.max(1,pending.plan?.transfers.reduce((sum,t)=>sum+t.litres,0)??0)+"%"}}/></span><b>{fmt(litres)} L</b></div>
      })}
      <h3>Projected outcomes</h3>
      {m && <div className="metricGrid">{Object.entries({"Unmet demand":fmt(m.unmet_l)+" L","Household spending":fmt(Number(m.expenditure_paisa)/100)+" PKR","Income burden":pct(m.affordability_fraction),"Access Gini":fmt(m.access_gini)}).map(([label,value])=><div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>}
      <p>Balance residual · {fmt(w?.review?.balance_residual_l)} L</p>
      {critic && <blockquote><strong>Advisory critic · {String(critic.verdict)}</strong>
        <p>{Array.isArray(critic.findings)?critic.findings.join(" · "):String(critic.findings)}</p>
        Check the projected metrics above before deciding. Agent estimates can differ from validated results.</blockquote>}
      {terms && <><h3>Policy influence</h3><p>Source and trip limits, municipal cap and tanker eligibility constrain the solver. Group priority and affordability concerns inform review.</p>
        <details><summary>Applied constraints and advisory terms</summary><pre>{JSON.stringify(terms,null,2)}</pre></details></>}
      {control.events.filter(e=>e.kind==="revision_requested"&&e.day===pending.expected_day).map(e=><p key={e.sequence}>Revision {String(e.payload.round)} · {String(e.payload.feedback)}</p>)}
      {control.history.filter(h=>h.day===pending.expected_day && h.review_id!==control.run?.review_id).map(h=><p key={h.review_id}>Earlier {h.status} · {h.candidate.plan?.transfers.length} scheduled transfers · {fmt(h.candidate.workflow.projected_metrics?.unmet_l)} L projected gap</p>)}
      <a href="#agents">Inspect recommendations →</a>
    </>}
  </section>;
}

function useRecord<T>(key:string,fetchData:()=>Promise<T>): {data?:T;error?:string} {
  const [result,setResult]=useState<{key:string;data?:T;error?:string}>();
  useEffect(()=>{
    if(!key) return;
    let active=true;
    fetchData().then(data=>{if(active)setResult({key,data})}).catch(e=>{if(active)setResult({key,error:String(e)})});
    return ()=>{active=false};
  },[key]);
  return result?.key===key?result:{};
}

function Analytics({control}:{control:Control}) {
  const run=control.run!;
  const [selected,select]=useState(0);
  const [zone,setZone]=useState("");
  const [group,setGroup]=useState("");
  const day=selected||run.day;
  const trends=useRecord(run.run_id+"/"+run.day,()=>getTrends(run.run_id));
  const daily=useRecord(day?run.run_id+":"+day:"",()=>getDay(run.run_id,day));
  if(!day) return <section className="sheet"><h2>Awaiting Day 1</h2><p>Approve a feasible allocation to see daily outcomes.</p><a href="#supervisor">Open approval center →</a></section>;
  if(trends.error||daily.error) return <p role="alert">{trends.error??daily.error} <button onClick={()=>location.reload()}>Retry analytics</button></p>;
  if(!trends.data||!daily.data||!control.snapshot) return <p>Loading committed records…</p>;
  const {metrics:m,households}=daily.data;
  const homes=control.snapshot.households.filter(h=>(!zone||h.zone===zone)&&(!group||h.income_group===group));
  const groups=m.affordability_by_income_group as Record<string,number|null>;
  const max=Math.max(1,...trends.data.map(t=>Number(t.metrics.essential_demand_l)||0));
  const incomePeak=Math.max(0,...Object.values(groups??{}).map(v=>v??0));
  const access=control.snapshot.households.map(h=>households[h.id]!.consumed_l/h.occupants).sort((a,b)=>a-b);
  const total=access.reduce((sum,v)=>sum+v,0);
  const peak=Math.max(1,...homes.map(h=>households[h.id]!.delivered_l));
  const byZone=Object.keys(control.snapshot.zones);
  return <>
    <div className="filters summaryRow">
      <label>Committed day<select value={selected} onChange={e=>select(Number(e.target.value))}><option value={0}>Latest · {run.day}</option>{trends.data.map(d=><option key={d.day} value={d.day}>Day {d.day}</option>)}</select></label>
      <span><b>{fmt(m.unmet_l)} L</b> unmet</span>
      <span><b>{Object.values(households).filter(h=>h.unmet_l>0).length} of {Object.keys(households).length}</b> homes short</span>
      <span><b>{fmt(m.water_balance_residual_l)} L</b> balance residual</span>
    </div>
    <div className="split">
      <section className="sheet">
        <h2>Essential access</h2><p>Daily demand in litres · <b>Consumed</b> / <em>Unmet</em></p>
        <div className="trend">{trends.data.map(t=>{
          const need=Number(t.metrics.essential_demand_l), gap=Number(t.metrics.unmet_l);
          return <button key={t.day} aria-pressed={day===t.day} onClick={()=>select(t.day)} title={fmt(need-gap)+" L consumed, "+fmt(gap)+" L unmet"}>
            D{t.day}<span><i style={{width:100*(need-gap)/max+"%"}}/><i style={{width:100*gap/max+"%"}}/></span>{fmt(need)} L
          </button>})}</div>
        <h3>Income spent on water · day {day}</h3>
        {Object.entries(groups??{}).map(([name,value])=><div key={name} className="opsRow">{name}<span className="meter"><i style={{width:incomePeak?100*(value??0)/incomePeak+"%":"0%"}}/></span><strong>{pct(value)}</strong></div>)}
        <h3>Zone shortage · day {day}</h3>
        {byZone.map(name=><div className="opsRow" key={name}>{name}<strong>{fmt(control.snapshot!.households.filter(h=>h.zone===name).reduce((sum,h)=>sum+households[h.id]!.unmet_l,0))} L</strong></div>)}
      </section>
      <section className="sheet"><h2>System totals · day {day}</h2>
        <div className="metricGrid">{Object.entries({
          "Demand":fmt(m.essential_demand_l)+" L","Unmet":fmt(m.unmet_l)+" L",
          "Delivered to homes":fmt(Object.values(households).reduce((s,h)=>s+h.delivered_l,0))+" L","Expenditure":fmt(Number(m.expenditure_paisa)/100)+" PKR",
          "Income burden":pct(m.affordability_fraction),"Access Gini":fmt(m.access_gini),
          "Tanker utilization":pct(m.tanker_capacity_utilization),"Community utilization":pct(m.community_capacity_utilization),
          "Physical loss":fmt(m.physical_loss_l)+" L","Balance residual":fmt(m.water_balance_residual_l)+" L"
        }).map(([key,value])=><div key={key}><span>{key}</span><strong>{value}</strong></div>)}</div>
        {total>0 && <figure className="accessCurve">
          <svg viewBox="0 0 150 80" role="img" aria-label="Lorenz curve of per-person consumption from least to most served households">
            <path d="M1,1V79H149" fill="none" stroke="var(--line)"/>
            <path d="M1,79L149,1" stroke="var(--gold)" strokeDasharray="4 3"/>
            <polyline points={"1,79 "+access.map((_,i)=>[1+148*(i+1)/access.length,79-78*access.slice(0,i+1).reduce((a,b)=>a+b,0)/total].join(",")).join(" ")} fill="none" strokeWidth="2" stroke="var(--pine)"/>
          </svg>
          <figcaption>Access inequality<br/>Cumulative per-person consumption vs. household rank (0–100%). Dashed line shows equality.</figcaption>
        </figure>}
        <details><summary>System and source ledgers</summary><pre>{JSON.stringify([daily.data.system,daily.data.ledger],null,2)}</pre></details>
      </section>
    </div>
    <section className="analysisBand">
      <div><h2>Shortage by zone and income</h2><p>Unmet share of essential litres</p>
      <table><thead><tr><th>Zone</th>{Object.keys(groups??{}).map(g=><th key={g}>{g}</th>)}</tr></thead>
      <tbody>{byZone.map(z=><tr key={z}><th>{z}</th>{Object.keys(groups??{}).map(g=>{
        const members=control.snapshot!.households.filter(h=>h.zone===z&&h.income_group===g).map(h=>households[h.id]!);
        const need=members.reduce((a,h)=>a+h.demand_l,0);
        const share=need?members.reduce((a,h)=>a+h.unmet_l,0)/need:null;
        return <td key={g} style={{background:"color-mix(in srgb,var(--gold) "+Math.round(60*(share??0))+"%,white)"}}>
          <button title={"Filter households to "+z+" / "+g} onClick={()=>{setZone(z);setGroup(g)}}>{share==null?"—":(100*share).toFixed(1)+"%"}</button></td>
      })}</tr>)}</tbody></table></div>
      <div><h2>Delivery mix</h2><p>Net household receipts by source</p>
      {control.snapshot.sources.map(source=>{
        const amount=(daily.data!.transfers as {source:string;destination:string;litres:number;loss_l:number}[]).filter(t=>t.source===source.id && t.destination in households).reduce((a,t)=>a+t.litres-t.loss_l,0);
        return <div className="opsRow" key={source.id}>{source.id}<span className="meter"><i style={{width:100*amount/Math.max(1,Object.values(households).reduce((a,h)=>a+h.delivered_l,0))+"%"}}/></span><b>{fmt(amount)} L</b></div>
      })}</div>
      <div><h2>Capacity use</h2><p>Trips and storage by day</p>
        {trends.data.map(t=><button className="usage" key={t.day} onClick={()=>select(t.day)}>
          D{t.day} · Tankers {pct(t.metrics.tanker_capacity_utilization)} / storage {pct(t.metrics.community_capacity_utilization)}
          <progress max={1} value={Number(t.metrics.tanker_capacity_utilization)}/><progress max={1} value={Number(t.metrics.community_capacity_utilization)}/>
        </button>)}
      </div>
    </section>
    <section className="sheet"><h2>Household distribution · day {day}</h2>
      <div className="filters"><label>Zone<select value={zone} onChange={e=>setZone(e.target.value)}><option value="">All zones</option>{byZone.map(z=><option key={z}>{z}</option>)}</select></label>
      <label>Income group<select value={group} onChange={e=>setGroup(e.target.value)}><option value="">All incomes</option>{Object.keys(groups??{}).map(g=><option key={g}>{g}</option>)}</select></label></div>
      <div className="distribution" aria-label="Delivered litres by household">{homes.map(h=><button key={h.id} title={h.id+" · "+households[h.id]!.delivered_l+" L delivered"} aria-label={"Inspect "+h.id+" · "+households[h.id]!.delivered_l+" L"}
      onClick={()=>{const row=document.getElementById("row-"+h.id);row?.focus();row?.scrollIntoView({block:"center"})}}
      style={{height:Math.max(4,100*households[h.id]!.delivered_l/peak)+"%"}}/>)}</div>
      <div className="tableWrap"><table><thead><tr>{["Household","Zone","Income","Demand L","Delivered L","Consumed L","Unmet L","Spent PKR","Income share"].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{homes.map(h=>{const v=households[h.id]!;return <tr tabIndex={-1} key={h.id} id={"row-"+h.id}><td>{h.id}</td><td>{h.zone}</td><td>{h.income_group}</td><td>{v.demand_l}</td><td>{v.delivered_l}</td><td>{v.consumed_l}</td><td>{v.unmet_l}</td><td>{fmt(v.spent_paisa/100)}</td><td>{pct(h.daily_income_paisa?v.spent_paisa/h.daily_income_paisa:null)}</td></tr>})}</tbody></table></div>
    </section>
  </>;
}

function Archive({run,canUseLive}:{run:Run;canUseLive:boolean}) {
  const [id,pick]=useState(run.run_id);
  const [search,searchRuns]=useState("");
  const [filter,setFilter]=useState("");
  const list=useRecord(run.run_id+":"+run.day+":"+run.status,()=>getArchive());
  const log=useRecord(id+":"+run.day+":"+run.status,()=>Promise.all([getEvents(id),getHistory(id),getDecisions(id),getTrends(id)]));
  if(list.error) return <p role="alert">{list.error} <button onClick={()=>location.reload()}>Reload history</button></p>;
  if(!list.data) return <p>Loading runs…</p>;
  const rows=log.data?.flatMap(items=>items.map(item=>({
    label:"kind" in item?"#"+item.sequence+" · "+item.kind.replaceAll("_"," ")+" · D"+dayOf(item)+" "+String(item.payload.from_role??item.payload.role??""):"candidate" in item?"Plan · "+item.status:"action" in item?"Decision · "+item.action:"Committed day "+item.day,
    raw:JSON.stringify(item,null,2)
  }))).filter(row=>(row.label+row.raw).toLowerCase().includes(filter.toLowerCase()));
  const filtered=list.data.filter(r=>Object.values(r).join(" ").toLowerCase().includes(search.toLowerCase()));
  return <div className="archiveLayout"><section className="runList">
    <label>Find a run<input placeholder="ID, mode, scenario or seed" value={search} onChange={e=>searchRuns(e.target.value)}/></label>
    {!filtered.length&&<p role="status">No runs match. Clear the search to see all runs.</p>}
    {filtered.sort((a,b)=>Number(b.run_id===run.run_id)-Number(a.run_id===run.run_id)).map(r=>
      <button key={r.run_id} aria-pressed={r.run_id===id} onClick={()=>pick(r.run_id)}><strong>{r.arm} / {r.scenario}</strong><b>{r.mode} · D{r.day}{r.run_id===run.run_id?" · Current":""}</b><small>{r.run_id.slice(0,10)} · seed {r.seed}</small></button>)}
    </section><section className="sheet"><div className="filters">
    <label>Simulation run<select value={id} onChange={e=>pick(e.target.value)}>{list.data.map(r=><option value={r.run_id} key={r.run_id}>{r.arm} · {r.mode} · {r.scenario} · seed {r.seed} · day {r.day} · {r.run_id}</option>)}</select></label>
    <label>Search records<input type="search" value={filter} onChange={e=>setFilter(e.target.value)}/></label></div>
    {list.data.some(item=>item.run_id===id&&item.mode==="live"&&item.day>0)&&<p><a href="#agents">Replay past Groq messages in AI operations →</a></p>}
    {id!==run.run_id && list.data.find(item=>item.run_id===id)?.status!=="stopped" && (list.data.find(item=>item.run_id===id)?.mode!=="live"||canUseLive) &&
      <button className="primary" onClick={()=>{
        localStorage.setItem("urban-water-current-run",id);
        history.replaceState(null,"",location.pathname+location.search+"#city");
        location.reload();
      }}>Open this run in command center</button>}
    {log.error??(rows?rows.length?rows.slice().reverse().map((row,i)=><details key={id+row.label+i}><summary>{row.label}</summary><pre>{row.raw}</pre></details>):"No matching records.":"Loading audit records…")}
  </section></div>;
}

export default function Workspace({route,control,limits,replay,onReplay}:{replay:Replay|null;onReplay:(v:Replay|null)=>void;route:Exclude<Route,"city">;control:Control;limits:ReactNode}) {
  const run=control.run;
  return <div className={"workspacePage "+route} role="region" aria-label={titles[route]}><div className="pageInner">
    <div className="pageTitle"><h1>{titles[route]}</h1>{replay?<span>Read-only · {replay.arm} / {replay.source} · Day {replay.day}</span>:route==="lab"?<span><FlaskConical size={16}/>Synthetic · development pilots only</span>:<span><Radio size={15}/>{control.connected?"Connected":"Reconnecting"} · {run?.arm} / {run?.scenario} / {run?.mode}</span>}</div>
    {!run?<p>{control.error||"Loading run…"}</p>:<>
      {route==="configuration" && <div className="split"><Configuration control={control} expanded/><section className="sheet">
        <h2>Daily workflow limits</h2><p>Maximum provider requests and critic revisions per proposal in this browser session.</p>
        <div className="filters">{limits}</div><h3>Participation by mode</h3>
        {Object.entries(armNames).map(([arm,name])=><div className="opsRow" key={arm}><b>{arm}</b><span>{name}</span><small>{arm==="E1"||arm==="E2"?"Offline":arm==="E3"?"1 role":arm==="E4"?"6 roles":"6 + revisions"}</small></div>)}
        <p><CircleCheck size={15}/> Every day requires a supervisor decision.</p>
        <h3>First demonstration</h3>
        <p>Choose Combined, seed 42 and E5 with Mock. Set 12 requests to leave room for revisions. Start a run, then use Step day. Watch AI operations before visiting the approval center.</p>
        <p>The seed recreates a population and supply calendar. A day changes only after approval. E6 is an optimizer-only comparison in the research lab.</p>
      </section></div>}
      {route==="agents" && <Collaboration control={control} onReplay={onReplay}/>}
      {route==="supervisor" && <div className="split"><Review control={control}/><Supervisor key={run.review_id} control={control}/></div>}
      {route==="overview" && <Analytics control={control}/>}
      {route==="history" && <Archive run={run} canUseLive={!!control.capabilities?.groq_key_available}/>}
      {route==="lab" && <Laboratory/>}
    </>}
  </div></div>;
}
