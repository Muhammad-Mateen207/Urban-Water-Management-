import { Canvas } from "@react-three/fiber";
import { createPortal } from "react-dom";
import { useRef, useState } from "react";
import { Box, House, Map, Minus, Mouse, MouseLeft, MouseRight, PanelLeft, Pause, Plus, Rotate3D, Scan, Sun, Sunset, Tags } from "lucide-react";
import { zones, type Household, type Snapshot, type Zone } from "../api/snapshot";
import { Dot, Inspector } from "../components/Inspector";
import { Camera, centroid, type Action, type CameraRef } from "../city/Camera";
import { Island } from "../city/Island";
import { height } from "../city/model";
import { useRun } from "../state/useRun";
import { Operations } from "../components/Operations";

const shortcuts: Record<string, Action> = {
  ArrowLeft: "west", ArrowRight: "east", ArrowUp: "north", ArrowDown: "south",
  "+": "in", "=": "in", "-": "out", q: "left", e: "right", Home: "reset",
};

export default function Explorer({ data }: {data: Snapshot}) {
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
  const [pipes,setPipes] = useState(false);
  const [speed,setSpeed] = useState(1);
  const [selectedSource,setSelectedSource] = useState<string | null>(null);
  const commands: CameraRef = useRef(null);
  const stage = useRef<HTMLDivElement>(null);
  const homes = cityData.households;
  const move = (action: Action) => {
    setOrbiting(false);
    commands.current?.(action);
  };
  const focus = (group: Household[]) => {
    setActiveZone(group.length > 1 ? group[0]!.zone : null);
    move({ focus: group });
    if (window.innerWidth < 900) setOpen(false);
  };
  const choose = (home: Household | null) => { setSelected(home); if (home) setActiveZone(null); setOpen(true); };
  const reset = () => { move("reset"); setSelected(null); setActiveZone(null); };

  return <main className="stage" ref={stage} tabIndex={0} aria-label="3D city map"
    onKeyDown={e => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement || e.target instanceof HTMLTextAreaElement || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") { setSelected(null); setOpen(false); }
      const action = shortcuts[e.key];
      if (action) { e.preventDefault(); move(action); }
    }}>
    <Canvas orthographic frameloop="demand" dpr={[1, 1.75]} shadows flat
      gl={{ antialias: true, alpha: false }}
      camera={{ near: 1, far: 700, position: [84, 148, 154], zoom: 6 }}
      onPointerMissed={() => setSelected(null)}
      fallback={<div role="alert">WebGL 2 is unavailable. Enable browser graphics acceleration and reload.</div>}>
      <Camera commands={commands} stage={stage} onPlan={setPlan}
        orbiting={orbiting} stopOrbit={() => setOrbiting(false)}/>
      <Island homes={homes} selected={selected} activeZone={activeZone} onSelect={choose} evening={evening}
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
      data-y={height(homes.indexOf(selected)) + 2.5}><House size={14}/>{selected.id}</div>}
    {activeZone && <div className="zoneCount surface" role="status">
      <Dot zone={activeZone}/><strong>{activeZone}</strong>
      <span>{homes.filter(h => h.zone === activeZone).length} houses highlighted</span>
      <button aria-label="Clear zone highlight" onClick={() => setActiveZone(null)}>×</button>
    </div>}
    {selectedSource && current?.sources.find(source=>source.id===selectedSource) && <div className="sourceInfo surface" role="status">
      {(() => { const source=current.sources.find(item=>item.id===selectedSource)!; return <><strong>{source.id} · {source.kind}</strong><span>{source.current_stock_l.toLocaleString()} / {source.capacity.toLocaleString()} L · reserve {source.reserve} L · base price {source.price} paisa/L</span></>; })()}
      <button aria-label="Close source details" onClick={()=>setSelectedSource(null)}>×</button>
    </div>}

    {open ? <Inspector data={cityData} current={current} selected={selected} choose={choose} focus={focus} close={() => setOpen(false)}/>
      : <button className="surface reopen" onClick={() => setOpen(true)}><PanelLeft size={17}/>{selected?.id ?? "City overview"}</button>}

    {createPortal(<Operations control={control} pipes={pipes} setPipes={setPipes} speed={speed} setSpeed={setSpeed}/>, document.getElementById("control-slot")!)}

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
    <footer className="surface">
      <span><MouseLeft/>Drag to rotate</span><span><MouseRight/>Right-drag to pan</span>
      <span><Mouse/>Scroll to zoom</span>
    </footer>
  </main>;
}
