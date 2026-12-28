import { useState } from "react";
import { ArrowLeft, ChevronRight, Crosshair, Droplets, House, MapPin, Search, Users, X } from "lucide-react";
import { zones, type Household, type Snapshot, type Zone } from "../api/snapshot";
import { accents } from "../city/model";
import type { RunSnapshot } from "../api/runs";

interface Props {
  data: Snapshot;
  selected: Household | null;
  choose: (home: Household | null) => void;
  focus: (homes: Household[]) => void;
  close: () => void;
  current?: RunSnapshot | null;
}

export function Dot({ zone }: {zone: Zone}) {
  return <span className="dot" style={{ backgroundColor: accents[zone] }} />;
}

function Details({ home, focus, current }: {home: Household; focus: Props["focus"]; current: RunSnapshot | null | undefined}) {
  const water = current?.household_state.find(item => item.id === home.id);
  return <div className="details">
    <h2>{home.id}</h2>
    <p className="location"><Dot zone={home.zone} />{home.zone}</p>
    <dl>
      <dt>Residents</dt><dd>{home.occupants}</dd>
      <dt>Income group</dt><dd>{home.income_group}</dd>
      <dt>Daily income</dt><dd>PKR {home.daily_income_paisa / 100}</dd>
      <dt>Daily water budget</dt><dd>PKR {home.water_budget_paisa / 100}</dd>
      <dt>Daily need per person</dt><dd>{home.essential_l_per_person} L</dd>
    </dl>
    <div className="stock"><Droplets size={17} />{current?.day ? "Current storage" : "Opening storage"}</div>
    <strong>{water?.current_stock_l ?? home.opening_stock_l} L</strong> <span>of {home.storage_capacity_l} L</span>
    <progress aria-label={current?.day ? "Current storage" : "Opening storage"} max={home.storage_capacity_l} value={water?.current_stock_l ?? home.opening_stock_l} />
    {water?.outcome && <div className="waterOutcome">
      <strong>Day {current?.day} · {water.satisfaction}</strong>
      <span>Essential need {water.essential_demand_l} L · consumed {water.outcome.consumed_l} L · unmet {water.outcome.unmet_l} L</span>
      <span>Delivered {water.outcome.delivered_l} L · spent PKR {(water.outcome.spent_paisa / 100).toFixed(2)}</span>
      <span>Received: {Object.entries(water.received_by_source_l).map(([source, litres]) => `${source} ${litres} L`).join(", ") || "none"}</span>
    </div>}
    <button className="primary" onClick={() => focus([home])}><Crosshair size={17} />Focus on house</button>
  </div>;
}

export function Inspector({ data, selected, choose, focus, close, current }: Props) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState(false);
  const matches = data.households.filter(h => h.id.includes(query.trim().toUpperCase()));
  const pick = (home: Household) => {
    setSearch(false);
    setQuery("");
    choose(home);
    focus([home]);
  };
  const worst=current?.household_state.filter(h=>h.outcome?.unmet_l).sort((a,b)=>b.outcome!.unmet_l-a.outcome!.unmet_l)[0];
  return <aside aria-label="City information">
    <form className="search surface" role="search" onSubmit={e => {
      e.preventDefault();
      const exact = matches.find(h => Number(h.id.slice(3)) === Number(query));
      if (matches.length) pick(exact ?? matches[0]!);
    }} onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setSearch(false); }}
      onKeyDown={e => { if (e.key === "Escape") { e.stopPropagation(); setSearch(false); e.currentTarget.querySelector("input")?.blur(); } }}>
      <Search size={19}/>
      <input placeholder="Search household ID" aria-label="Search household ID" value={query}
        onChange={e => { setQuery(e.target.value); setSearch(true); }}
        onFocus={() => setSearch(true)} onClick={() => setSearch(true)} />
      {search && <button type="button" aria-label="Close search" onClick={() => { setSearch(false); setQuery(""); }}><X size={16}/></button>}
      {search && <div className="results surface">
        {matches.length === 0 && <p role="status">No household found</p>}
        {matches.map(h => <button type="button" key={h.id} onClick={() => pick(h)}>
          <Dot zone={h.zone} />{h.id}<small>{h.zone}</small>
        </button>)}
      </div>}
    </form>
    <section className="panel surface" aria-live="polite">
      <div className="panelTop">
        {selected ? <button className="back" onClick={() => choose(null)}><ArrowLeft size={16}/>City overview</button>
          : <h2>City overview</h2>}
        <button aria-label="Hide panel" className="icon" onClick={close}><X size={17}/></button>
      </div>
      {selected ? <Details home={selected} focus={focus} current={current}/> : <>
        <p className="location"><MapPin size={15}/>Coastal City</p>
        <div className="stats">
          <div><House size={18}/><strong>{data.households.length}</strong><span>Households</span></div>
          <div><Users size={18}/><strong>{data.households.reduce((n, h) => n + h.occupants, 0)}</strong><span>Residents</span></div>
        </div>
        <h3>Zones</h3>
        {zones.map(zone => {
          const homes = data.households.filter(h => h.zone === zone);
          return <button className="zone" key={zone} aria-label={"Focus " + zone} onClick={() => focus(homes)}>
            <Dot zone={zone}/>{zone}<span>{homes.length}</span><ChevronRight size={15}/>
          </button>;
        })}
        {worst&&<button className="shortFocus" onClick={()=>{const h=data.households.find(item=>item.id===worst.id);if(h){choose(h);focus([h])}}}>
          <span>Largest shortfall<br/><strong>{worst.id} · {worst.outcome!.unmet_l} L</strong></span><Crosshair size={18}/>
        </button>}
        <div className="meta">{current?.day ? `Executed day ${current.day}` : "Initial snapshot"} <span>Seed {data.seed}</span></div>
      </>}
    </section>
  </aside>;
}
