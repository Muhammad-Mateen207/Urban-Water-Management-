import { Component, lazy, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { CircleHelp, Database, X } from "lucide-react";
import "@fontsource-variable/instrument-sans/index.css";
import "@fontsource/space-mono/latin-400.css";
import "./style.css";
import "./workspaces.css";
import "./presentation.css";
import { fetchSnapshot, type Snapshot } from "./api/snapshot";

const Explorer = lazy(() => import("./views/Explorer"));

function Guide() {
  const modal = useRef<HTMLDialogElement>(null);
  return <>
    <button className="guide" aria-label="City guide" onClick={() => modal.current?.showModal()}>
      <CircleHelp size={19}/><span>Guide</span>
    </button>
    <dialog ref={modal} aria-labelledby="guide-title">
      <button className="icon" aria-label="Close guide" onClick={() => modal.current?.close()}><X size={18}/></button>
      <h2 id="guide-title">Explore the city</h2>
      <p>Can 100 households meet their needs when water is scarce? Compare access and spending after a supervised allocation.</p>
      <nav className="guideSteps" aria-label="Demonstration shortcuts" onClick={e=>{if((e.target as Element).closest("a"))modal.current?.close()}}>
        <a href="#configuration">1. Set up a mock day</a><a href="#agents">2. Replay a recording</a>
        <a href="#supervisor">3. Check a proposal</a><a href="#overview">4. Inspect outcomes</a>
        <a href="#lab">5. Compare modes</a><a href="#history">6. Trace a decision</a>
      </nav>
      <p>In AI operations, choose a recorded run. Replay cannot approve a proposal. Return to Current run for the rehearsal.</p>
      <p>Choose a building or search an ID such as HH-027 to inspect its starting household profile. Select a zone to zoom in.</p>
      <p>On touch screens, drag with one finger or pan and pinch with two.</p>
      <p>With the map focused, use Q/E to orbit, arrows to pan, +/− to zoom and Home to reset.</p>
      <p>Try Golden hour and Auto orbit for a slow turn around the city or a focused house. Drag to stop. These visual controls leave the day and household records unchanged.</p>
      <p>The city starts from a synthetic Day 0 snapshot. Open Operations to step a day, inspect role proposals and approve a validated plan. Households and vehicles update from committed backend events.</p>
    </dialog>
  </>;
}

class GraphicsBoundary extends Component<{children: ReactNode}> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed ? <div className="message" role="alert">
      <h2>Could not open the 3D map</h2><p>Check WebGL 2 and browser graphics acceleration.</p>
      <button className="primary" onClick={() => location.reload()}>Reload</button>
    </div> : this.props.children;
  }
}

function App() {
  const [data, setData] = useState<Snapshot>();
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchSnapshot(controller.signal).then(setData).catch(e => {
      if (!controller.signal.aborted) setError(e instanceof RangeError ?
        "Use a seed between 0 and 2147483647." : "Check that the local API is running and the snapshot is valid.");
    });
    return () => controller.abort();
  }, [attempt]);
  const loading = <div className="message" role="status">Loading the 3D city…</div>;
  return <>
    <header className="appHeader">
      <div className="brand"><svg className="watermark" width="42" height="42" viewBox="0 0 42 42" aria-hidden="true">
          <path fill="currentColor" d="M2 6h9v19a10 10 0 0 0 20 0V6h9v19a19 19 0 0 1-38 0z"/>
          <path fill="currentColor" d="M16 6h10v19a5 5 0 0 1-10 0z"/>
          <circle fill="var(--signal)" cx="35.5" cy="6" r="5"/>
        </svg>
        <div><span className="brandEyebrow">Coastal City / Simulation</span><h1>Urban Water Intelligence</h1></div>
      </div>
      <div id="view-slot" className="headerViews"/>
      <div id="control-slot" className="headerControls"/>
      <span className="source"><Database size={15}/>Synthetic model</span>
      <Guide/>
    </header>
    {error ? <div className="message" role="alert"><h2>City unavailable</h2><p>{error}</p>
      <button className="primary" onClick={() => { setError(""); setAttempt(a => a + 1); }}>Try again</button>
      <a href="/">Open default city</a>
    </div> : !data ? loading : <GraphicsBoundary><Suspense fallback={loading}><Explorer data={data}/></Suspense></GraphicsBoundary>}
  </>;
}

createRoot(document.getElementById("root")!).render(<App/>);
