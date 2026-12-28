"""Seal local F01 evidence, audit source archives and derive descriptive tables."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import isclose
import os
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from campaign import (ARMS, CONFIG, ENGINE, ID, OUT, Laboratory, SCENARIOS, digest, encode,
                      exclusive, file_hash, load, now, require)
from app.research.analysis import describe
from app.research.cases import run_cases, VERSION
from app.research.export import archive, csv_rows
from app.research.laboratory import coordinates
from app.research.matching import freeze
import verify_pilot

ARCHIVES = OUT / "evidence"
COLUMNS = ("unmet_l", "affordability_fraction", "access_gini", "expenditure_paisa")
GROUPS = ("Lower", "Middle", "Higher")
VARIANTS = ("equity-common", "equity-roles")
DIMENSIONS = [*COLUMNS, *[f"{g}_{k}" for g in GROUPS for k in ("coverage", "burden", "unmet_l")]]


def write(path, data):
    with path.open("xb") as stream:
        stream.write(data if isinstance(data, bytes) else data.encode())


def check_zip(path):
    with ZipFile(path) as z:
        checks = json.loads(z.read("checksums.json"))["sha256"]
        require(len(z.namelist()) == len(checks)+1 and set(z.namelist()) == set(checks)|{"checksums.json"},
                "Archive file list")
        for name, checksum in checks.items():
            require(sha256(z.read(name)).hexdigest() == checksum, name)
        require(z.read("protocol.json")==CONFIG.read_bytes(), "Protocol mismatch")


def seal(path, files):
    # Finish and verify under a temporary name before publishing the immutable local archive.
    with TemporaryDirectory(dir=ARCHIVES) as temp:
        staging = Path(temp)/path.name
        with ZipFile(staging, "x", compression=ZIP_DEFLATED) as z:
            hashes = {}
            for name, data in files:
                require(name not in hashes, "Duplicate file")
                hashes[name] = sha256(data).hexdigest()
                z.writestr(name, data)
            z.writestr("checksums.json", encode(dict(exported=now(), sha256=hashes)))
        check_zip(staging)
        require(not path.exists(), "Existing archive")
        staging.rename(path)


def export(tag, **kwargs):
    path = ARCHIVES / (tag+".zip")
    if not path.exists():
        with TemporaryDirectory(dir=ARCHIVES) as temp:
            with ZipFile(archive(Path(temp), **kwargs)) as z:
                def files():
                    yield "protocol.json", CONFIG.read_bytes()
                    for name in z.namelist():
                        if name == "checksums.json":
                            continue
                        data = z.read(name)
                        if name == "README.txt":
                            data = (f"{ID} / {tag}. Synthetic engineering observations. E1, E2, E6 offline. "
                                    "E3, E4, E5 mock only. No human decisions or provider inference. "
                                    "Separate primary, sensitivity, replication and guard tests. "
                                    "Daily litres and paisa, ratios in fractions. Blanks are unavailable. "
                                    "Match each row to batch and attempt key. See phase8-protocol.md.").encode()
                        if name.endswith(".svg"):
                            data = data.replace(b"Synthetic pilot", b"F01 synthetic").replace(b"Pilot ", b"F01 ")
                        yield name, data
                seal(path, files())
    check_zip(path)
    return path


def record(row, brief, pop):
    require(row["mode"]==("offline" if row["arm"] in {"E1","E2","E6"} else "mock"), "Provider")
    require(brief["calls"]<=12 and brief["revisions"]<=2, "Budget")
    workflow = row.get("workflow", {})
    require(all(c["provider_status"]!="live" for c in workflow.get("calls", [])), "Live contamination")
    data = dict(status=row["status"], mode=row["mode"], compute_ms=brief["compute_ms"],
                solver_ms=sum(s["wall_time_seconds"]*1000 for s in brief["solves"]),
                calls=brief["calls"], revisions=brief["revisions"], critic=brief["critic"],
                equity=brief["equity"], solves=brief["solves"], error=row.get("error"))
    if row["status"]!="accepted":
        return data
    result = row["projection"]
    homes = result["households"]
    metrics = result["metrics"]
    require(row["supervision"]["method"]=="projection" and not row.get("human"), "Supervision")
    require(len(homes)==100 and len(result["ledger"])==106 and
            all(verify_pilot.check_water(a) for a in [*result["ledger"].values(),result["system"]]),
            "Water balance")
    require(result["transfers"]==workflow["plan"]["transfers"], "Transfers")
    require(all(metrics[k]==brief["metrics"][k] for k in COLUMNS), "Summary")
    floor = {h:max(0,r["demand_l"]-pop[h]["storage_capacity_l"]) for h,r in homes.items()}
    require(all(homes[h]["unmet_l"]>=v for h,v in floor.items()), "Capacity floor")
    ids = [e["payload"]["plan_id"] for e in row["events"] if e["kind"]=="plan_validated"
           and e["payload"].get("plan_id")]
    data.update({k:metrics[k] for k in COLUMNS}, floor_l=sum(floor.values()),
                floor_homes=sum(v>0 for v in floor.values()), projection=digest(result),
                transfers=digest(result["transfers"]), plan=digest(workflow["plan"]),
                policy=digest(workflow["policy"]), rounds=ids, opening=digest(row["opening"]))
    for g in GROUPS:
        members = [h for h in homes if pop[h]["income_group"]==g]
        need = sum(homes[h]["demand_l"] for h in members)
        gap = sum(homes[h]["unmet_l"] for h in members)
        income = sum(pop[h]["daily_income_paisa"] for h in members)
        expense = sum(homes[h]["spent_paisa"] for h in members)
        require(income>0 and need>0 and isclose(expense/income,metrics["affordability_by_income_group"][g]),
                "Group denominator")
        data[g+"_coverage"] = 1-gap/need
        data[g+"_burden"] = expense/income
        data[g+"_unmet_l"] = gap
    return data


def collect(lab, tag, bid, cfg):
    batch = lab.inspect(bid, raw=True)
    path = export(tag, batch=batch)
    if batch["status"]=="complete":
        verify_pilot.checked(path)
    results = {}
    with ZipFile(path) as z:
        m = batch["manifest"]
        require(json.loads(z.read("manifest.json"))["manifest"]==m and m["config"]==cfg,
                "Frozen batch")
        for row,brief in zip(batch["raw"],batch["rows"],strict=True):
            require(json.loads(z.read(f'raw/attempt-{row["key"]}.json'))==row, "Raw record mismatch")
            key = tuple(row[k] for k in ("scenario","seed","arm","day"))
            require(key not in results, "Duplicate")
            results[key] = dict(batch=bid, key=row["key"], **record(row,brief,m["populations"][str(row["seed"])]))
        for key in coordinates(cfg):
            results.setdefault(key, dict(batch=bid,status="missing"))
    return results, m["blocks"]


def usable(x):
    return x["status"]=="accepted"


def primary_tables(primary, match):
    seed_rows, pairs, checks = [], [], []
    runs = {}
    for scenario in SCENARIOS:
        for seed in range(101,111):
            for arm in ARMS:
                days = [primary[scenario,seed,arm,d] for d in range(1,8)]
                complete = all(map(usable,days))
                vals = {k:mean(day[k] for day in days) for k in DIMENSIONS+["floor_l","floor_homes"]} if complete else {}
                runs[scenario,seed,arm] = vals
                seed_rows.append(dict(scenario=scenario,seed=seed,arm=arm,mode=days[0].get("mode"),
                                      accepted=sum(map(usable,days)),**vals))
            for a,b in combinations(ARMS,2):
                left,right = runs[scenario,seed,a],runs[scenario,seed,b]
                diff = {k:left[k]-right[k] for k in DIMENSIONS} if left and right else {}
                pairs.append(dict(scenario=scenario,seed=seed,contrast=a+" minus "+b,
                                  complete=bool(diff),**diff))
    for group in match["analysis"]["pairs"]:
        b,a = group["contrast"].split(" − ")
        s,k = group["scenario"],group["metric"]
        rows = [r for r in pairs if r["scenario"]==s and r["contrast"]==a+" minus "+b and r["complete"]]
        desc = describe([r[k] for r in rows])
        require([r["seed"] for r in rows]==group["seeds"] and desc["n"]==group["n"] and
                (not rows or isclose(desc["mean"],-group["mean"])), "Paired audit")
        checks.append(dict(scenario=s,contrast=a+" minus "+b,metric=k,**desc))
    return dict(seed_means=seed_rows, paired_observations=pairs, contrasts=checks)


def compare_days(primary, others):
    rows = []
    for tag,data in others.items():
        for key,right in data.items():
            left = primary[key]
            scenario,seed,arm,day = key
            item = dict(dataset=tag,scenario=scenario,seed=seed,arm=arm,day=day,
                        reference=left["status"],observation=right["status"])
            if usable(left) and usable(right):
                item.update({k:right[k]-left[k] for k in DIMENSIONS})
                item.update({k+"_same":left[k]==right[k] for k in ("opening","plan","projection","transfers")})
                item["equity"] = right["equity"]
            rows.append(item)
    return rows


def diagnose(primary):
    rows = []
    for arm in ARMS:
        days = [r for k,r in primary.items() if k[2]==arm]
        valid = [r for r in days if usable(r)]
        reviews = [r for r in valid if r["revisions"]]
        statuses = Counter(s["status"] for r in days for s in r.get("solves",[]))
        timed = [r for r in days if r.get("compute_ms") is not None]
        rows.append(dict(arm=arm,accepted=len(valid),statuses=statuses,
                         calls=sum(r.get("calls",0) for r in days),
                         revisions=sum(r.get("revisions",0) for r in days),
                         revised_days=len(reviews),
                         repeat_all_rounds=sum(len(r["rounds"])==r["revisions"]+1 and
                                               len(set(r["rounds"]))==1 for r in reviews),
                         final_revise=sum(r["critic"]=="revise" for r in valid),
                         median_compute_ms=median(r["compute_ms"] for r in timed) if timed else None,
                         median_nonsolver_ms=median(r["compute_ms"]-r["solver_ms"] for r in timed) if timed else None,
                         timed=len(timed),compute_ms=mean(r["compute_ms"] for r in timed) if timed else None,
                         solver_ms=mean(r["solver_ms"] for r in timed) if timed else None))
    equality = []
    for a,b in (("E3","E6"),("E4","E5")):
        for (s,n,arm,d), left in primary.items():
            if arm!=a:
                continue
            right = primary[s,n,b,d]
            eq = {k:left[k]==right[k] for k in ("projection","transfers","policy","plan")} if (
                usable(left) and usable(right)) else {}
            equality.append(dict(scenario=s,seed=n,day=d,arms=a+"/"+b,paired=bool(eq),**eq))
    changes = []
    for (s,n,a,d),r in primary.items():
        ref = primary["normal",n,a,d]
        if s!="normal" and usable(ref) and usable(r):
            changes.append(dict(scenario=s,seed=n,arm=a,day=d,
                                changed=r["transfers"]!=ref["transfers"],
                                delta_unmet_l=r["unmet_l"]-ref["unmet_l"],
                                delta_spent_paisa=r["expenditure_paisa"]-ref["expenditure_paisa"]))
    return dict(diagnostics=rows, equality=equality, versus_normal=changes)


def figure(groups, key):
    # Keep labels independent of colour and all panels on the same zero-based scale.
    burden = key=="burden"
    factor = 100 if burden else 1
    label = "Daily spending as a share of income" if burden else "Unmet essential demand"
    units = "% of household income" if burden else "litres per city per day"
    limit = max([(g[key]["mean"] or 0)+(g[key]["sd"] or 0) for g in groups]+[1e-12])
    titles = ["Normal supply","Moderate shortage","Severe shortage","Tanker price shock",
              "Shared storage","Combined crisis"]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 922" width="1240" height="922">',
           f'<title>{label} in synthetic engineering runs</title>',
           '<rect width="1240" height="922" fill="#fff"/>',
           '<g font-family="Arial, sans-serif" fill="#192925">',
           f'<text x="40" y="53" font-size="32" font-weight="bold">{label}</text>',
           f'<text x="41" y="87" font-size="19">Seven-day seed means  /  {units}  /  bars show ±1 sample SD across complete seeds</text>']
    for index,s in enumerate(SCENARIOS):
        x,y = 40+index%2*602, 143+index//2*246
        svg.append(f'<g transform="translate({x},{y})"><text font-size="21" font-weight="bold">{titles[index]}</text>')
        svg.append('<path d="M86 18v188" stroke="#99a49e"/>')
        for i,arm in enumerate(ARMS):
            stats = next(g[key] for g in groups if g["scenario"]==s and g["arm"]==arm)
            avg,sd,n = stats["mean"],stats["sd"],stats["n"]
            color = "#a43f26" if arm in {"E3","E4","E5"} else "#155747"
            value = "N/A" if avg is None else (f"{avg*factor:.4f}%" if burden else f"{avg:,.1f}")
            row = 34+31*i
            svg.append(f'<g transform="translate(0,{row})"><text y="6" font-size="17">{arm}</text>'
                       f'<text x="503" y="6" font-size="17" text-anchor="end">{value}</text>'
                       f'<text x="519" y="6" font-size="14">n={n}</text>')
            if avg is not None:
                pos = 86+310*avg/limit
                if sd is not None:
                    w = 310*sd/limit
                    svg.append(f'<path stroke="{color}" stroke-width="2" d="M{pos-w} -5v10m0 -5h{2*w}m0 -5v10"/>')
                svg.append(f'<circle cx="{pos}" r="5.6" fill="{color}"/>')
            svg.append('</g>')
        svg.append('</g>')
    svg.append('<path d="M40 860h1155" stroke="#ccc"/><text x="40" y="893" font-size="17">'
               'UWI-F01    /    E1, E2, E6 deterministic    /    E3, E4, E5 mock    /    Shared zero baseline    /    Synthetic data only</text></g></svg>')
    return "".join(svg)


def main():
    os.environ.pop("GROQ_API_KEY", None)
    spec = load()
    ARCHIVES.mkdir(exist_ok=True)
    lab = Laboratory(OUT/"engineering")
    batches = lab.list()
    require(len(batches)==9 and all(b["status"] in ("complete","incomplete") for b in batches),
            "Wait for all blocks")
    ids = {}
    for b in batches:
        m = lab.inspect(b["id"])["manifest"]
        require(m["version"]["git"]==ENGINE and m["campaign"]["config_sha256"]==file_hash(CONFIG),
                "Wrong engine")
        ids[m["campaign"]["tag"]] = b["id"]
    match = freeze(lab, [ids[s] for s in SCENARIOS])
    path = export("matched", match=match)
    with ZipFile(path) as z:
        require(json.loads(z.read("matched.json"))==match, "Comparison mismatch")
    primary, other, blocks = {}, {}, {}
    for tag in [*SCENARIOS, *VARIANTS, "replication"]:
        data,inputs = collect(lab, tag, ids[tag], spec["offline"][tag])
        if tag in SCENARIOS:
            primary.update(data)
            for v in inputs:
                blocks[v["scenario"],v["seed"]] = v
        else:
            other[tag] = data
            for v in inputs:
                ref = blocks[v["scenario"],v["seed"]]
                require(v["initial"]==ref["initial"] and v["opening"]==ref["opening"]
                        and v["calendar"]==ref["calendar"][:len(v["calendar"])], "Prefix mismatch")
    require(len(primary)==2520 and len(blocks)==60, "Missing primary cells")
    if not (ARCHIVES/"truth.zip").exists():
        export("truth", cases=dict(id=ID+"-guards",version=VERSION,rows=run_cases()))
    check_zip(ARCHIVES/"truth.zip")
    with ZipFile(ARCHIVES/"truth.zip") as z:
        cases = json.loads(z.read("raw/cases.json"))["rows"]
        print("Guard checks", sum(r["passed"] for r in cases), "/", len(cases))
    tables = primary_tables(primary, match) | diagnose(primary)
    tables["sensitivity"] = compare_days(primary,{k:other[k] for k in VARIANTS})
    tables["replication"] = compare_days(primary,{"replication":other["replication"]})
    tables["groups"] = match["analysis"]["groups"]
    tables["missing"] = [dict(dataset=t,scenario=s,seed=n,arm=a,day=d,**r)
                         for t,rows in {"primary":primary,**other}.items()
                         for (s,n,a,d),r in rows.items() if not usable(r)]
    tables["overruns"] = [dict(dataset=t,scenario=s,seed=n,arm=a,day=d,index=i,**v)
                           for t,rows in {"primary":primary,**other}.items()
                           for (s,n,a,d),r in rows.items() for i,v in enumerate(r.get("solves",[]))
                           if v["wall_time_seconds"]>10]
    results = OUT/"analysis"
    results.mkdir(exist_ok=True)
    for k,rows in tables.items():
        target = results/(k+".csv")
        content = csv_rows(rows).encode()
        if not target.exists():
            write(target,content)
        require(target.read_bytes()==content, "Changed analysis "+k)
    for k in ("unmet","burden"):
        path = results/(k+".svg")
        content = figure(tables["groups"], k).encode()
        if not path.exists():
            write(path,content)
        require(path.read_bytes()==content, "Changed figure")
    print("Match",match["id"],"missing",len(tables["missing"]))
    print(encode(tables["diagnostics"]))
    for dataset in ("sensitivity","replication"):
        print(dataset,Counter((r["dataset"],r.get("projection_same")) for r in tables[dataset]))


if __name__=="__main__":
    with exclusive():
        main()
