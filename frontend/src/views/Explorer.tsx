import { Canvas } from "@react-three/fiber";
import { createPortal } from "react-dom";
import { useRef, useState } from "react";
import { Box, House, Map, Minus, PanelLeft, Pause, Plus, Rotate3D, Scan, Sun, Sunset, Tags } from "lucide-react";
import { zones, type Household, type Snapshot, type Zone } from "../api/snapshot";
import { Dot, Inspector } from "../components/Inspector";
import { Camera, centroid, type Action, type CameraRef } from "../city/Camera";
import { Island, type Layer } from "../city/Island";
import { height } from "../city/model";
import { useRun } from "../state/useRun";
import { useWorkspace } from "../components/Navigation";
import { Operations } from "../components/Operations";

const shortcuts: Record<string, Action> = {
  ArrowLeft: "west", ArrowRight: "east", ArrowUp: "north", ArrowDown: "south",
  "+": "in", "=": "in", "-": "out", q: "left", e: "right", Home: "reset",
};

export default function Explorer({ data }: {data: Snapshot}) {
  const route = useWorkspace();
  const control = useRun(data.seed);
  const current = control.snapshot;
  const cityData: Snapshot = current ? {...data, seed:current.seed, households:current.households} : data;
  const [selected, setSelected] = useState<Household | null>(null);
  const [activeZone, setActiveZone] = useState<Zone | null>(null);
  const [open, setOpen] = useState(() => window.innerWidth >= 900);
  const [labels, setLabels] = useState(true);
  const [plan, setPlan] = useState(false);
  const [evening, setEvening] = useState(false);
  const [orbiting, setOrbiting] = useState(false);
  const [layer,setLayer]=useState<Layer>("satisfaction");
  const [proposed,setProposed]=useState(false);
  const [routes,setRoutes]=useState(false);
  const [pipes,setPipes] = useState(false);
  const [lightweight,lighten]=useState(()=>localStorage.getItem("uwi-lightweight")==="yes");
  const [speed,setSpeed] = useState(1);
  const [selectedSource,setSelectedSource] = useState<string | null>(null);
  const commands: CameraRef = useRef(null);
  const stage = useRef<HTMLDivElement>(null);
  const homes = cityData.households;
  const candidate = control.run?.pending;
  const offline = control.run?.mode==="offline";
  const attribution = offline ? "Offline rules" : control.run?.status==="pending_fallback_review" ? "Fallback" : control.run?.mode==="mock" ? "Mock" : "Live";
  const targets = new Set(candidate?.plan?.transfers.filter(t=>t.litres>t.loss_l).map(t=>t.destination));
  const affected = homes.filter(h=>targets.has(h.id));
  const move = (action: Action) => {
    setOrbiting(false);
    commands.current?.(action);
  };
  const focus = (group: Household[]) => {
    setSelectedSource(null);if(group.length>1)setSelected(null);
    setActiveZone(group.length > 1 ? group[0]!.zone : null);
    move({ focus: group });
    if (window.innerWidth < 900) setOpen(false);
  };
  const choose = (home: Household | null) => { setSelected(home); if (home) {setSelectedSource(null);setActiveZone(null)} setOpen(true); };
  const reset = () => { setSelectedSource(null); move("reset"); setSelected(null); setActiveZone(null); };

  return <main className="stage" ref={stage} tabIndex={0} aria-label="3D city map"
    onKeyDown={e => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement || e.target instanceof HTMLTextAreaElement || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") { setSelected(null); setOpen(false); }
      const action = shortcuts[e.key];
      if (action) { e.preventDefault(); move(action); }
    }}>
    <Canvas orthographic frameloop={route==="city" ? "demand" : "never"} dpr={[1, 1.75]} shadows flat
      gl={{ antialias: true, alpha: false }}
      camera={{ near: 1, far: 700, position: [84, 148, 154], zoom: 6 }}
      onPointerMissed={() => setSelected(null)}
      fallback={<div role="alert">WebGL 2 is unavailable. Enable browser graphics acceleration and reload.</div>}>
      <Camera lightweight={lightweight} commands={commands} stage={stage} onPlan={setPlan}
        orbiting={orbiting} stopOrbit={() => setOrbiting(false)}/>
      <Island offline={offline} proposedHomes={proposed ? affected : []} layer={layer} routes={routes} homes={homes} selected={selected} activeZone={activeZone} onSelect={choose} evening={evening}
        current={current} pipes={pipes} deliveryEvent={control.lastCommit} speed={speed} onSourceSelect={setSelectedSource}/>
    </Canvas>

    <div className={labels && !selected ? "anchors" : "anchors muted"}>
      {zones.map(zone => {
        const group = homes.filter(h => h.zone === zone);
        const center = centroid(group);
        return <button className="marker surface" key={zone} data-anchor data-x={center.x} data-y={8}
          data-z={center.z} onClick={() => focus(group)}><Dot zone={zone}/>{zone}</button>;
      })}
    </div>
    {selected && <div className="pin" data-anchor data-x={selected.x} data-z={selected.z}
      data-y={height(homes.findIndex(h=>h.id===selected.id)) + 2.5}><House size={14}/>{selected.id}</div>}
    {activeZone && <div className="zoneCount surface" role="status">
      <Dot zone={activeZone}/><strong>{activeZone}</strong>
      <span>{homes.filter(h => h.zone === activeZone).length} houses highlighted{current?.day ? " · "+current.zones[activeZone]?.unmet_l+" L unmet":""}</span>
      <button aria-label="Clear zone highlight" onClick={() => setActiveZone(null)}>×</button>
    </div>}
    {selectedSource && current?.sources.find(source=>source.id===selectedSource) && <div className="sourceInfo surface" role="status">
      {(() => { const source=current.sources.find(item=>item.id===selectedSource)!; return <><strong>{source.id} · {source.kind}</strong><span>{source.current_stock_l.toLocaleString()} / {source.capacity.toLocaleString()} L · reserve {source.reserve} L · base price {source.price} paisa/L</span></>; })()}
      <button aria-label="Close source details" onClick={()=>setSelectedSource(null)}>×</button>
    </div>}

    {open ? <Inspector data={cityData} current={current} selected={selected} choose={choose} focus={focus} close={() => setOpen(false)}/>
      : <button className="surface reopen" onClick={() => setOpen(true)}><PanelLeft size={17}/>{selected?.id ?? "City overview"}</button>}

    {createPortal(<Operations route={route} control={control} pipes={pipes} setPipes={setPipes} speed={speed} setSpeed={setSpeed}/>, document.getElementById("control-slot")!)}

    {createPortal(<div className="styleTools surface">
      <button title={evening ? "Daylight" : "Golden hour"} aria-label={evening ? "Daylight" : "Golden hour"}
        onClick={() => setEvening(!evening)}>
        {evening ? <Sun size={18}/> : <Sunset size={18}/>}<span>{evening ? "Daylight" : "Golden hour"}</span>
      </button>
      <button title={plan ? "3D view" : "Top view"} aria-label={plan ? "3D view" : "Top view"}
        onClick={() => move(plan ? "reset" : "plan")}>
        {plan ? <Box size={18}/> : <Map size={18}/>}<span>{plan ? "3D view" : "Top view"}</span>
      </button>
      <button title="Zone labels" aria-label="Zone labels" aria-pressed={labels} onClick={() => setLabels(!labels)}><Tags size={18}/></button>
    </div>, document.getElementById("view-slot")!)}
    <details className="layers surface"><summary><Map size={15}/> Map layers</summary>
      <article>
        <label>Household rings<select aria-label="Household rings" value={layer} onChange={e=>setLayer(e.target.value as Layer)}>
          <option value="satisfaction">Demand satisfaction</option><option value="storage">Storage remaining</option>
          <option value="budget">Water budget remaining</option><option value="off">Hidden</option>
        </select></label>
        {layer!=="off" && <p>{!current?.day && layer!=="storage"?"Awaiting first committed day":layer==="satisfaction"?"Green · met / amber · partial / red · unmet":"Green ≥ 50% / amber below 50% / red empty / gray N/A"}</p>}
        <label><input type="checkbox" checked={pipes} onChange={e=>setPipes(e.target.checked)}/> Schematic pipes · pine</label>
        <label><input type="checkbox" checked={routes} onChange={e=>setRoutes(e.target.checked)}/> Executed routes · gold</label>
        <label className={offline?"ruleKey":"proposalKey"}><input type="checkbox" aria-label="Proposed interventions" checked={proposed} disabled={!affected.length} onChange={e=>setProposed(e.target.checked)}/> Proposed interventions</label>
        <p>{affected.length?attribution+" · "+control.run?.arm+" · "+affected.length+" planned recipients · "+(offline?"gold":"orange")+" diamonds · uncommitted":"No pending household transfers"}</p>
        {current?.latest && <p>Day {current.day} · {current.latest.transfers.length} committed transfers · {Object.keys(current.latest.tanker_routes).length} tanker trips</p>}
        <label><input type="checkbox" checked={lightweight} onChange={e=>{lighten(e.target.checked);localStorage.setItem("uwi-lightweight",e.target.checked?"yes":"no")}}/> Laptop rendering</label>
        <p>Lower pixel density for smoother movement. Water results stay the same.</p>
        <h3>Current stocks</h3>
        {current?.sources.map(s=><button key={s.id} onClick={()=>setSelectedSource(s.id)}>{s.id} · {s.kind}<b>{s.current_stock_l} L</b></button>)}
      </article>
    </details>
    <div className="cameraTools">
      <button className="surface orbit" title={orbiting ? "Pause orbit" : "Auto orbit"}
        aria-label={orbiting ? "Pause orbit" : "Auto orbit"} aria-pressed={orbiting}
        onClick={() => setOrbiting(!orbiting)}>{orbiting ? <Pause size={18}/> : <Rotate3D size={20}/>}</button>
      <button className="compass surface" aria-label="Orient north" title="Orient north" onClick={() => move("plan")}>
        <span>N<i/></span>
      </button>
      <div className="surface zoom">
        <button aria-label="Zoom in" title="Zoom in" onClick={() => move("in")}><Plus size={21}/></button>
        <button aria-label="Zoom out" title="Zoom out" onClick={() => move("out")}><Minus size={21}/></button>
      </div>
      <button className="surface" aria-label="Reset view" title="Reset view" onClick={reset}><Scan size={20}/></button>
    </div>
  </main>;
}
