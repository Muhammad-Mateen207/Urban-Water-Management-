import { Component, lazy, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { CircleHelp, Database, X } from "lucide-react";
import "@fontsource-variable/manrope";
import "./style.css";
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
      <p>Choose a building or search an ID such as HH-027 to inspect its starting household profile. Select a zone to zoom in.</p>
      <p>Drag to orbit, right-drag to pan and scroll to zoom. On touch screens, drag with one finger or pan and pinch with two.</p>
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
      <div className="brand"><img src="/water.svg" width="33" height="38" alt=""/>
        <div><span className="brandEyebrow">COASTAL CITY / OPERATIONS</span><h1>Urban Water Intelligence</h1></div>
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
