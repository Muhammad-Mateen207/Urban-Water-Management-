import { Canvas } from "@react-three/fiber";
import { useRef, useState } from "react";
import { Box, House, Map, Minus, Mouse, MouseLeft, MouseRight, PanelLeft, Plus, Scan, Tags } from "lucide-react";
import { zones, type Household, type Snapshot } from "../api/snapshot";
import { Dot, Inspector } from "../components/Inspector";
import { Camera, centroid, type Action, type CameraRef } from "../city/Camera";
import { Island } from "../city/Island";
import { height } from "../city/model";

const shortcuts: Record<string, Action> = {
  ArrowLeft: "west", ArrowRight: "east", ArrowUp: "north", ArrowDown: "south",
  "+": "in", "=": "in", "-": "out", q: "left", e: "right", Home: "reset",
};

export default function Explorer({ data }: {data: Snapshot}) {
  const [selected, setSelected] = useState<Household | null>(null);
  const [open, setOpen] = useState(() => window.innerWidth >= 900);
  const [labels, setLabels] = useState(true);
  const [plan, setPlan] = useState(false);
  const commands: CameraRef = useRef(null);
  const stage = useRef<HTMLDivElement>(null);
  const homes = data.households;
  const move = (action: Action) => commands.current?.(action);
  const focus = (group: Household[]) => {
    move({ focus: group });
    if (window.innerWidth < 900) setOpen(false);
  };
  const choose = (home: Household | null) => { setSelected(home); setOpen(true); };
  const reset = () => { move("reset"); setSelected(null); };

  return <main className="stage" ref={stage} tabIndex={0} aria-label="3D city map"
    onKeyDown={e => {
      if (e.target instanceof HTMLInputElement || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") { setSelected(null); setOpen(false); }
      const action = shortcuts[e.key];
      if (action) { e.preventDefault(); move(action); }
    }}>
    <Canvas orthographic frameloop="demand" dpr={[1, 1.75]} shadows flat
      gl={{ antialias: true, alpha: false }}
      camera={{ near: 1, far: 700, position: [84, 148, 154], zoom: 6 }}
      onPointerMissed={() => setSelected(null)}
      fallback={<div role="alert">WebGL 2 is unavailable. Enable browser graphics acceleration and reload.</div>}>
      <Camera commands={commands} stage={stage} onPlan={setPlan}/>
      <Island homes={homes} selected={selected} onSelect={choose}/>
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

    {open ? <Inspector data={data} selected={selected} choose={choose} focus={focus} close={() => setOpen(false)}/>
      : <button className="surface reopen" onClick={() => setOpen(true)}><PanelLeft size={17}/>{selected?.id ?? "City overview"}</button>}

    <div className="styleTools surface">
      <button title={plan ? "3D view" : "Top view"} aria-label={plan ? "3D view" : "Top view"}
        onClick={() => move(plan ? "reset" : "plan")}>
        {plan ? <Box size={18}/> : <Map size={18}/>}<span>{plan ? "3D view" : "Top view"}</span>
      </button>
      <button title="Zone labels" aria-label="Zone labels" aria-pressed={labels} onClick={() => setLabels(!labels)}><Tags size={18}/></button>
    </div>
    <div className="cameraTools">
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
