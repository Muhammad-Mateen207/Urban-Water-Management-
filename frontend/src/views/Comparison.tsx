import { useState } from "react";
import type { Pilot } from "../api/lab";
type Group=Pilot["analysis"]["groups"][number];
type Value=number|null;
const colors:Record<string,string>={E1:"var(--ink)",E2:"var(--gold)",E3:"var(--moss)",E4:"var(--signal)",E5:"var(--pine)",E6:"var(--warning)"};
const fmt=(v:Value,d=1)=>v===null?"—":v.toLocaleString("en-US",{maximumFractionDigits:d});
const pct=(v:Value)=>v===null?"—":fmt(v*100,4)+"%";
const measures:Record<string,(g:Group)=>Value>={
  "Unmet demand · L":g=>g.unmet.mean,
  "Demand satisfied · %":g=>g.unmet_fraction===null?null:(1-g.unmet_fraction)*100,
  "Income burden · %":g=>g.burden.mean===null?null:100*g.burden.mean,
  "Access Gini":g=>g.access_gini,
  "Income group gap · %":g=>g.satisfaction_gap===null?null:100*g.satisfaction_gap,
  "Spending · PKR":g=>g.expenditure_paisa===null?null:g.expenditure_paisa/100,
  "Tanker capacity · %":g=>g.tanker_capacity_utilization===null?null:100*g.tanker_capacity_utilization,
  "Tanker efficiency · %":g=>g.tanker_efficiency===null?null:100*g.tanker_efficiency,
  "Community use · %":g=>g.community_use_fraction===null?null:100*g.community_use_fraction,
  "Community fill · %":g=>g.community_capacity_utilization===null?null:100*g.community_capacity_utilization,
  "Water loss · L":g=>g.physical_loss_l,
  "Completion · %":g=>100*g.completion_rate,"Valid responses · %":g=>g.valid_rate===null?null:100*g.valid_rate,
  "Messages":g=>g.messages,"Revisions":g=>g.revisions,"Provider time · ms":g=>g.latency_ms,
  "Input tokens":g=>g.tokens_in,"Output tokens":g=>g.tokens_out,"Solver time · ms":g=>Object.keys(g.statuses).length?g.solver_ms:null,
  "Failed attempts · %":g=>g.attempted?100*g.failures/g.attempted:null,
  "Fallbacks · %":g=>g.calls?100*g.fallbacks/g.attempted:null,
};
function Lines({groups}:{groups:Group[]}){
  const top=Math.max(1,...groups.flatMap(g=>g.daily.map(v=>v??0)));
  const x=(i:number,n:number)=>64+i*465/Math.max(n-1,1);
  const y=(v:number)=>193-165*v/top;
  return <svg role="img" aria-label="Daily unmet litres across completed seeds" viewBox="0 0 560 230">
    {[1,.75,.5,.25,0].map(t=><g key={t}>
      <text x={55} y={y(t*top)+4} textAnchor="end">{fmt(t*top,0)}</text>
      <path d={"M64 "+y(t*top)+"h465"} stroke="var(--line)"/></g>)}
    {groups[0]?.daily.map((_,i,a)=>(i%Math.ceil(a.length/10)===0)&&<text key={i} x={x(i,a.length)} y="216" textAnchor="middle">D{i+1}</text>)}
    {groups.map(g=><g key={g.arm} stroke={colors[g.arm]}>
      <polyline fill="none" strokeWidth="2.5" strokeDasharray={g.arm==="E5"?"6 5":undefined}
        points={g.daily.map((v,i,a)=>v===null?"":x(i,a.length)+","+y(v)).join(" ")}/>
      {g.daily.map((v,i,a)=>v!==null&&<circle key={i} cx={x(i,a.length)} cy={y(v)} r={g.arm==="E4"?4:2.6} fill={colors[g.arm]}>
        <title>{g.arm} · Day {i+1} · {fmt(v)} L</title></circle>)}
    </g>)}
  </svg>;
}
function Matrix({heads,rows}:{heads:string[];rows:string[][]}){
  return <div className="labScroll"><table><thead><tr>{heads.map(h=><th key={h}>{h}</th>)}</tr></thead>
    <tbody>{rows.map(r=><tr key={r[0]}>{r.map((v,i)=><td key={i}>{v}</td>)}</tr>)}</tbody></table></div>;
}
export function Comparison({pilot:p}:{pilot:Pilot}){
  const cfg=p.manifest.config;
  const [scenario,set]=useState(cfg.scenarios[0]);
  const [metric,change]=useState("Unmet demand · L");
  const [primary,pick]=useState("unmet_l");
  const groups=p.analysis.groups.filter(g=>g.scenario===scenario);
  const value=measures[metric]!;
  const top=Math.max(.0000001,...groups.map(g=>value(g)??0));
  const display=(n:Value)=>primary==="unmet_l"?fmt(n):pct(n);
  return <>
    <div className="labTools"><label>Scenario <select aria-label="Comparison scenario" value={scenario} onChange={e=>set(e.target.value)}>
      {cfg.scenarios.map(s=><option key={s}>{s}</option>)}</select></label>
      <span>{cfg.days} days · {cfg.seeds.length} seeds · {cfg.arms.length} modes</span>
      <span>Descriptive pilot · complete runs for water outcomes · all attempts for diagnostics</span>
    </div>
    <div className="labPlots">
      <section><select aria-label="Comparison metric" value={metric} onChange={e=>change(e.target.value)}>{Object.keys(measures).map(m=><option key={m}>{m}</option>)}</select>
        <div className="barList">{groups.map(g=><div key={g.arm}>
          <b>{g.arm}</b><span>{g.mode}</span><div><i style={{width:100*(value(g)??0)/top+"%",background:colors[g.arm]}}/></div>
          <strong>{fmt(value(g),4)}</strong></div>)}</div>
      </section>
      <section><h2>Daily unmet demand <small>Litres</small></h2><Lines groups={groups}/></section>
    </div>
    <h2>Outcomes <small>Daily means by seed</small></h2>
    <Matrix heads={["Mode","Complete","Satisfied","Unmet L","SD · L","Burden","SD · burden","Gini","PKR","Tankers","Storage use","Loss L"]}
      rows={groups.map(g=>[g.arm+" · "+g.mode,g.completed+"/"+g.planned,pct(g.unmet_fraction===null?null:1-g.unmet_fraction),fmt(g.unmet.mean),fmt(g.unmet.sd),pct(g.burden.mean),pct(g.burden.sd),fmt(g.access_gini,4),fmt(g.expenditure_paisa===null?null:g.expenditure_paisa/100,2),pct(g.tanker_capacity_utilization),pct(g.community_use_fraction),fmt(g.physical_loss_l)])}/>
    <h2>Collaboration and reliability <small>Attempt totals</small></h2>
    <Matrix heads={["Mode","Days tried","Failed","Fallback","Valid / calls","Invalid","API errors","Messages","Revisions","Overrides","Equity Δ / checks","Solver results"]}
      rows={groups.map(g=>[g.arm,String(g.attempted),String(g.failures),g.calls?String(g.fallbacks):"—",g.calls?g.valid+" / "+g.calls:"—",fmt(g.invalid),fmt(g.provider_errors),fmt(g.messages),fmt(g.revisions),String(g.overrides??"—"),g.equity_checks?g.equity_changes+" / "+g.equity_checks:"—",Object.entries(g.statuses).map(([k,v])=>v+" "+k).join(" · ")||"—"])}/>
    <Matrix heads={["Mode","Compute s","Solver s","Provider ms","p50 ms","p95 ms","Review ms","Tokens in","Tokens out","Actual USD"]}
      rows={groups.map(g=>[g.arm,g.compute_ms===null?"—":fmt(g.compute_ms/1000,2),Object.keys(g.statuses).length?fmt(g.solver_ms/1000,2):"—",fmt(g.latency_ms),fmt(g.latency_median_ms),fmt(g.latency_p95_ms),fmt(g.wait_ms),fmt(g.tokens_in),fmt(g.tokens_out),fmt(g.cost,6)])}/>
    <div className="labTools"><h2>Paired differences</h2><select aria-label="Paired outcome" value={primary} onChange={e=>pick(e.target.value)}><option value="unmet_l">Unmet litres</option><option value="affordability_fraction">Burden · percentage points</option></select></div>
    <Matrix heads={["Contrast","n","Matched seeds","Mean Δ","Sample SD","95% interval","Paired dz"]}
      rows={p.analysis.pairs.filter(r=>r.scenario===scenario&&r.metric===primary).map(r=>[r.contrast,String(r.n),r.seeds.join(", "),display(r.mean),display(r.sd),r.interval?.map(display).join(" to ")??"—",fmt(r.dz,3)])}/>
    <p>Each contrast uses shared completed seeds. Intervals and standardized differences require at least five pairs. Dashes indicate unavailable or undefined results. Overlapping curves can coincide.</p>
  </>;
}
