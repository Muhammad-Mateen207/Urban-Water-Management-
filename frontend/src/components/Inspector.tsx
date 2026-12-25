import { useState } from "react";
import { ArrowLeft, ChevronRight, Crosshair, Droplets, House, MapPin, Search, Users, X } from "lucide-react";
import { zones, type Household, type Snapshot, type Zone } from "../api/snapshot";
import { accents } from "../city/model";

interface Props {
  data: Snapshot;
  selected: Household | null;
  choose: (home: Household | null) => void;
  focus: (homes: Household[]) => void;
  close: () => void;
}

export function Dot({ zone }: {zone: Zone}) {
  return <span className="dot" style={{ backgroundColor: accents[zone] }} />;
}

function Details({ home, focus }: {home: Household; focus: Props["focus"]}) {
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
    <div className="stock"><Droplets size={17} />Opening storage</div>
    <strong>{home.opening_stock_l} L</strong> <span>of {home.storage_capacity_l} L</span>
    <progress aria-label="Opening storage" max={home.storage_capacity_l} value={home.opening_stock_l} />
    <button className="primary" onClick={() => focus([home])}><Crosshair size={17} />Focus on house</button>
  </div>;
}

export function Inspector({ data, selected, choose, focus, close }: Props) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState(false);
  const matches = data.households.filter(h => h.id.includes(query.trim().toUpperCase()));
  const pick = (home: Household) => {
    setSearch(false);
    setQuery("");
    choose(home);
    focus([home]);
  };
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
      {selected ? <Details home={selected} focus={focus}/> : <>
        <p className="location"><MapPin size={15}/>Fictional coastal city</p>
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
        <div className="meta">Initial snapshot <span>Seed {data.seed}</span></div>
      </>}
    </section>
  </aside>;
}
