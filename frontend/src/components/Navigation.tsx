import { useEffect, useState } from "react";
import { Activity, ChartNoAxesCombined, ChevronDown, Droplets, FlaskConical, History, Map, Maximize, Network, Repeat, ShieldCheck, SlidersHorizontal, Truck } from "lucide-react";
import { dayOf, stageText } from '../views/Collaboration';
import type { Control } from "./Operations";

const pages = [
  ["city","Command center",Map], ["configuration","Configuration",SlidersHorizontal],
  ["agents","AI operations",Network], ["supervisor","Approval center",ShieldCheck],
  ["overview","Analytics",ChartNoAxesCombined], ["history","Audit trail",History],
  ["lab","Research lab",FlaskConical]
] as const;

export type Route = typeof pages[number][0];
function currentRoute() {
  return pages.find(([id]) => location.hash === "#"+id)?.[0] ?? "city";
}

export function useWorkspace() {
  const [route,setRoute] = useState(currentRoute);
  useEffect(() => {
    const update = () => setRoute(currentRoute());
    window.addEventListener("hashchange",update);
    return () => window.removeEventListener("hashchange",update);
  },[]);
  useEffect(() => {
    const stage = document.querySelector<HTMLElement>(".stage");
    if (stage) stage.inert = route !== "city";
    document.querySelector(".workspaceNav [aria-current]")?.scrollIntoView({block:"nearest",inline:"nearest"});
    document.title = pages.find(([id])=>id===route)![1]+" · Urban Water Intelligence";
  },[route]);
  return route;
}

export function Navigation({route,pending}:{route:Route;pending:boolean}) {
  return <nav className="workspaceNav" aria-label="Workspaces">
    {pages.map(([id,label,Icon])=><a aria-label={label} href={"#"+id} key={id} aria-current={route===id?"page":undefined}>
      <Icon size={16}/>{label}{pending && id==="supervisor" && <i title="Review pending"/>}
    </a>)}
  </nav>;
}

export function CityBar({control,auto,setAuto,complete}:{control:Control;auto:boolean;setAuto:(v:boolean)=>void;complete:boolean}) {
  const {run,snapshot:city,events}=control;
  const [presentation,setPresentation]=useState(false);
  useEffect(()=>{
    document.body.classList.toggle("presentation",presentation);
    const exit = (e:KeyboardEvent)=>{if(e.key==="Escape") setPresentation(false)};
    const resize=()=>{if(!document.fullscreenElement)setPresentation(false)};
    document.addEventListener("fullscreenchange",resize);
    window.addEventListener("keydown",exit);
    return ()=>{document.removeEventListener("fullscreenchange",resize);document.body.classList.remove("presentation");window.removeEventListener("keydown",exit)};
  },[presentation]);
  useEffect(()=>()=>{if(document.fullscreenElement)void document.exitFullscreen().catch(()=>{})},[]);
  const [day,select]=useState<number>();
  const days=[...new Set(events.map(dayOf))];
  const activeDay=day??days.at(-1);
  const record=events.filter(e=>dayOf(e)===activeDay);
  const latest=record.filter(e=>e.kind==="role_message").at(-1);
  const stock=city?.sources.reduce((sum,s)=>sum+s.current_stock_l,0);
  const fraction=city?.metrics?.unmet_fraction;
  return <div className="cityBar">
    <strong>{run ? run.scenario.replaceAll("_"," ")+" · "+run.arm : "Loading run…"}</strong>
    <span><Droplets size={16}/>Source stock <b>{stock?.toLocaleString() ?? "—"} L</b></span>
    <span>Demand met <b>{typeof fraction==="number"?((1-fraction)*100).toFixed(1)+"%":"—"}</b></span>
    <span><Truck size={16}/>Trips <b>{String(city?.metrics?.tanker_completed_trips ?? "—")}</b></span>
    {run?.pending && <a href="#supervisor">{run.status.includes("fallback")?"Review fallback":"Review plan"}</a>}
    <button aria-pressed={auto} disabled={!run || complete || run.status==="stopped"} onClick={()=>setAuto(!auto)}
      title="Prepare each next day after human approval"><Repeat size={16}/>{auto?"Stop auto":"Auto start"}</button>
    <details className="activity"><summary><Activity size={16}/>{["running","negotiating","optimizing","validating"].includes(run?.status??"")?String(events.at(-1)?.payload.role??"Working"):"Events"}<ChevronDown size={13}/></summary>
      <section>
        <h2>{control.connected?"Activity":"Reconnecting"} · {run?.paused?"Paused":run?.status.replaceAll("_"," ")}</h2>
        <div className="dayRail">{days.map(n=><button key={n} aria-pressed={activeDay===n} onClick={()=>select(n===days.at(-1)?undefined:n)}>
          D{n} · {n===0?"Created":n<=(run?.day??0)?"Committed":run?.pending?"Review":"Workflow"}
        </button>)}</div>
        {latest && <blockquote>{stageText(latest)}</blockquote>}
        {record.slice(-8).reverse().map(e=><div className="opsRow" key={e.sequence}><b>#{e.sequence}</b>{stageText(e)}</div>)}
        <a href="#agents">Open AI operations →</a>
      </section>
    </details>
    <button aria-label="Presentation mode" aria-pressed={presentation} onClick={()=>{
      if(!presentation)void document.documentElement.requestFullscreen?.().catch(()=>{});
      else if(document.fullscreenElement)void document.exitFullscreen();
      setPresentation(!presentation);
    }}><Maximize size={16}/></button>
  </div>;
}
