import { useEffect, useState } from "react";
import { Building2, House, Network, Scale, Truck, Warehouse } from "lucide-react";
import type { RunEvent } from "../api/runs";
import type { Control } from "../components/Operations";

const nodes = [
  ["coordinator","Coordinator",50,45,Network,"Coordinates assignments and the tanker price ceiling."],
  ["household","Household",18,19,House,"Reports verified essential gaps and budget concerns."],
  ["tanker","Tanker",82,19,Truck,"Offers volumes, prices and delivery slots."],
  ["government","Government",17,71,Building2,"Sets the municipal cap and suggests priority groups."],
  ["community","Storage",83,71,Warehouse,"Protects reserves and proposes refill and withdrawal limits."],
  ["fairness","Fairness",50,83,Scale,"Reviews projected access and affordability and requests revisions."]
] as const;

type Data = Record<string,unknown>;
type Input = {sender:string;message_id:string};
const title=(key:unknown)=>nodes.find(n=>n[0]===key)?.[1] ?? String(key??"Workflow");
const time=(event:RunEvent)=>event.timestamp?new Date(event.timestamp).toLocaleTimeString("en-GB"):"—";
const roleOf=(e:RunEvent)=>String(e.payload.from_role??e.payload.role??"");
export const dayOf=(e:RunEvent)=>["plan_committed","run_created","run_paused","run_resumed","run_stopped"].includes(e.kind)?e.day:e.day+1;
const from=(e:RunEvent)=>e.payload.proposal as Data|undefined;

function recommendation(p:Data) {
  if(p.role==="community")return p.source_id+" · withdraw "+p.proposed_withdrawal_l+" L · protect "+p.protected_reserve_l+" L · refill "+p.proposed_refill_l+" L";
  if(p.role==="tanker")return (p.offers as Data[]).map(o=>o.source_id+" · "+o.available_l+" L at "+o.price_paisa_per_l+" paisa/L").join(" / ");
  if(p.role==="government")return "Municipal cap "+p.municipal_cap_l_per_household+" L per home · advisory order "+String(p.priority_groups);
  if(p.role==="coordinator")return "Price ceiling "+p.max_tanker_price_paisa_per_l+" paisa/L";
  if(p.role==="household")return (p.requests as Data[]).map(o=>o.income_group+" gap "+o.essential_gap_l+" L").join(" / ");
  return String(p.verdict)+" · "+(p.findings as string[]).join(" · ");
}

function inputs(events:RunEvent[],e:RunEvent):Input[] {
  if(e.kind==="context_received")return e.payload.inputs as Input[];
  // Older records can establish only explicit, validated message references.
  const p=from(e);
  if(!p || events.some(m=>m.kind==='context_received' && roleOf(m)===roleOf(e) && m.sequence<e.sequence))return [];
  const refs=[p.responds_to,p.coordinator_message_id,p.household_message_id];
  return events.filter(m=>m.kind==="role_message" && m.sequence<e.sequence && refs.includes(m.payload.message_id))
    .map(m=>({sender:roleOf(m),message_id:String(m.payload.message_id)}));
}

function state(events:RunEvent[],role:string) {
  const last=events.slice().reverse().find(e=>roleOf(e)===role || (e.kind==="revision_requested" && (e.payload.roles as string[])?.includes(role)));
  if(!last)return "Waiting";
  if(last.kind==="context_received")return (last.payload.inputs as Input[]).length?"Input received":"Context received";
  if(last.kind==="role_message" && last===events.at(-1))return "Sending proposal";
  if(last.kind==="agent_started")return "Processing";
  if(last.kind==="revision_requested")return "Revision requested";
  if(last.payload.provider_status==="invalid_proposal")return "Invalid proposal";
  if(last.payload.provider_status==="provider_error")return "Provider failed";
  return "Completed";
}

export function stageText(e:RunEvent) {
  const d=e.payload;
  if(e.kind==="work_started")return "Preparing day "+d.target_day+" · "+d.arm+" / "+d.mode;
  if(e.kind==="policy_negotiated")return "Policy round "+d.round+" · "+(String(d.issues||"")||"Terms consolidated");
  if(e.kind==="role_message")return title(roleOf(e))+" · "+String(from(e)?.public_rationale);
  if(e.kind==="context_received")return title(d.role)+" received "+String(d.tools);
  if(e.kind==="agent_started")return title(d.role)+" processing · "+d.provider;
  if(e.kind==="agent_call")return title(d.role)+" · "+d.provider_status+" · "+(d.latency_ms??"—")+" ms";
  if(e.kind==="optimizer_result")return "OR-Tools · "+d.status;
  if(e.kind==="plan_validated")return "Independent validator · "+((d.feasible??(d.review as Data)?.feasible)?"feasible":"failed");
  if(e.kind==="plan_committed")return "Human approval · "+(d.transfers as Data[]).length+" transfers committed";
  if(e.kind==="revision_requested")return "Revision "+d.round+" · "+d.feedback;
  return String(d.issue??d.reason??d.status??d.scenario??d.error_type??e.kind.replaceAll("_"," "));
}

export function Collaboration({control}:{control:Control}) {
  const [focus,setFocus]=useState<string>("coordinator");
  const [timeline,setTimeline]=useState(false);
  const [day,setDay]=useState(0);
  const [cursor,seek]=useState(0);
  const [playing,play]=useState(false);
  const run=control.run!;
  const events=control.events;
  const currentDay=Math.max(1,...events.filter(e=>e.kind==="work_started" || e.kind==="plan_committed").map(dayOf));
  const target=day||currentDay;
  const record=events.filter(e=>dayOf(e)===target || (target===1 && e.kind==="run_created"));
  const visible=day?record.slice(0,cursor):record;
  useEffect(()=>{
    if(!playing)return;
    if(cursor>=record.length){play(false);return}
    const timer=setTimeout(()=>seek(cursor+1),850);
    return ()=>clearTimeout(timer);
  },[cursor,playing,record.length]);
  const last=visible.at(-1);
  const messages=visible.filter(e=>e.kind==="role_message");
  const sent=messages.filter(e=>roleOf(e)===focus);
  const latest=sent.at(-1);
  const call=visible.filter(e=>e.kind==="agent_call" && roleOf(e)===focus).at(-1)?.payload;
  const context=visible.filter(e=>e.kind==="context_received" && roleOf(e)===focus).at(-1)?.payload;
  const links=visible.flatMap(e=>inputs(visible,e).map(input=>({...input,recipient:roleOf(e),sequence:e.sequence})));
  const incoming=links.filter(l=>l.recipient===focus);
  const terms=visible.filter(e=>e.kind==="policy_negotiated").at(-1);
  const status=visible.filter(e=>e.kind==="candidate_reviewed").at(-1)?.payload.status;
  const replayDays=[...new Set(events.filter(e=>e.kind==="plan_committed").map(dayOf))];
  const selected=nodes.find(n=>n[0]===focus)!;
  const active=last && roleOf(last);
  const policyUse=(e:RunEvent)=>{
    if(e.payload.from_role==="fairness")return visible.some(v=>v.kind==="revision_requested" && v.sequence>e.sequence)?"Review followed by revision":"Advisory critique";
    if(e.payload.from_role==="household")return "Advisory needs";
    if(!terms || terms.sequence<e.sequence)return "Awaiting consolidation";
    if(!(terms.payload.roles_consulted as string[])?.includes(roleOf(e)))return "No recorded policy link";
    return roleOf(e)==="government"?"Cap considered · priorities advisory":"Consulted · see negotiated terms";
  };
  return <>
    <div className="agentTools">
      <button aria-pressed={!timeline} onClick={()=>setTimeline(false)}>Collaboration</button>
      <button aria-pressed={timeline} onClick={()=>setTimeline(true)}>Decision timeline</button>
      <select aria-label="Agent history" value={day} onChange={e=>{setDay(Number(e.target.value));seek(1);play(false)}}>
        <option value={0}>Current · day {currentDay}</option>
        {replayDays.map(n=><option key={n} value={n}>Replay · day {n}</option>)}
      </select>
      {day>0 && <><button onClick={()=>{if(cursor===record.length)seek(1);play(!playing)}}>{playing?"Pause replay":"Play replay"}</button>
      <input type="range" min={1} max={record.length} value={cursor} aria-label="Replay position" onChange={e=>{play(false);seek(Number(e.target.value))}}/></>}
    </div>
    <div className="agentLayout">
      <section className="diagram">
        <div className="instrumentLine"><b>{day?"Recorded playback · "+run.mode:run.mode} / {run.arm}{status?.toString().includes("fallback")?" · Fallback":""}</b>
          <span>{String(last?.kind==="candidate_reviewed"?status:last?.kind??"Waiting for proposals").replaceAll("_"," ")}</span></div>
        {timeline?<div className="chronology">{visible.length?visible.map(e=><details key={e.sequence}>
          <summary><time>{time(e)}</time><strong>{e.kind.replaceAll("_"," ")}</strong><span>{stageText(e)}</span></summary>
          <pre>{JSON.stringify(e.payload,null,2)}</pre>
        </details>):<p>Start a day to record decision stages.</p>}</div>:
        <div className="flow">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            {nodes.flatMap(([a,,x,y],i)=>nodes.slice(i+1).map(([b,,u,v])=>{
              const edge=links.filter(l=>l.sender===a&&l.recipient===b || l.sender===b&&l.recipient===a).at(-1);
              if(!edge)return null;
              return <line key={a+b} x1={x} y1={y} x2={u} y2={v} className={edge.sequence===last?.sequence?"transmitting":focus===a||focus===b?"linked":""}/>;
            }))}
          </svg>
          {nodes.map(([key,name,x,y,Icon])=><button key={key} style={{left:x+"%",top:y+"%"}} aria-pressed={focus===key} data-active={active===key} onClick={()=>setFocus(key)}>
            <Icon size={22}/><strong>{name}</strong><small>{run.mode==="offline" || run.arm==="E3" && key!=="coordinator"?"Outside mode":state(visible,key)}</small>
          </button>)}
        </div>}
        <div className="instrumentLine"><span>{links.length?"Recorded context links":"Awaiting recorded links"}</span><b>{messages.length} recommendations</b></div>
      </section>
      <section className="agentInspector">
        <h2>{focus==="community"?"Community storage":focus==="fairness"?"Fairness and affordability":selected[1]}</h2>
        <p>{String(context?.task??selected[5])}</p>
        <blockquote>{latest?String(from(latest)?.public_rationale):"No validated recommendation in this view."}<small>{selected[1].toLowerCase()} · {state(visible,focus)}</small></blockquote>
        {context && <p>Inputs · {(context.tools as string[]).join(", ")}{context.previous_day!=null?" · Day "+context.previous_day+" feedback":""}</p>}
        {latest && <p>{recommendation(from(latest)!)} · {policyUse(latest)}</p>}
        {incoming.length>0 && <details><summary>Received recommendations ({incoming.length})</summary>
          {incoming.map((link,i)=>{
            const origin=messages.find(m=>m.payload.message_id===link.message_id);
            return <p key={i}>{link.sender===focus?"Own previous recommendation":title(link.sender)} · {origin?recommendation(from(origin)!):link.message_id}</p>
          })}
        </details>}
        <dl>{Object.entries({"Received from":[...new Set(incoming.map(l=>l.sender===focus?"Own previous recommendation":title(l.sender)))].join(", ")||"—","Messages sent":sent.length,"Latest response":call?.latency_ms!=null?call.latency_ms+" ms":"—","Tokens in / out":(call?.prompt_tokens??"—")+" / "+(call?.completion_tokens??"—"),"Provider status":String(call?.provider_status??"—")}).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        {call && <details><summary>Evidence, validation and call details</summary><pre>{JSON.stringify({context,call,terms:terms?.payload},null,2)}</pre></details>}
      </section>
    </div>
    <h2 className="streamTitle">Communication record</h2>
    {messages.slice().reverse().map(m=>{
      const recipients=[...new Set(links.filter(l=>l.message_id===m.payload.message_id && l.sequence>m.sequence).map(l=>title(l.recipient)))];
      return <details className="messageRecord" key={m.sequence}>
        <summary><time>D{target} · {time(m)}</time><strong>{title(roleOf(m))} → {recipients.join(", ")||"Shared record"}</strong>
          <span>{recommendation(from(m)!)}</span><small>Validated · {policyUse(m)}</small></summary>
        <p>{String(from(m)?.public_rationale)}</p><pre>{JSON.stringify(m.payload,null,2)}</pre>
      </details>
    })}
    {!messages.length && <p>{run.mode==="offline"?"This strategy uses offline rules.":"Waiting for the first validated recommendation."}</p>}
  </>;
}
