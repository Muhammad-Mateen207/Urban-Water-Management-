"""Self-contained pilot archives. Every derived table points back to its source rows."""
import csv
from hashlib import sha256
from io import StringIO
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED

from app.persistence.runs import COUNTS
from app.research.laboratory import encode, now
from app.simulation.city import generate_snapshot


def csv_rows(rows):
    stream = StringIO(newline="")
    if not rows:
        return ""
    keys = list(dict.fromkeys(k for row in rows for k in row))
    writer = csv.DictWriter(stream, keys)
    writer.writeheader()
    for row in rows:
        clean = {}
        for key,value in row.items():
            if isinstance(value, (list,dict)):
                value = encode(value)
            if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
                value = "'"+value
            clean[key] = value
        writer.writerow(clean)
    return stream.getvalue()


def chart(batch, metric):
    groups = batch["analysis"]["groups"]
    burden = metric == "burden"
    title = "Household spending / income (%)" if burden else "Unmet essential demand (L/day)"
    top = max([g[metric]["mean"] or 0 for g in groups]+[1e-8])
    height = 140 + 43*len(groups)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="980" height="{height}" viewBox="0 0 980 {height}">',
           '<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" fill="#161614">',
           f'<text x="32" y="36" font-size="23" font-weight="bold">{title}</text>',
           '<text x="32" y="64">Synthetic pilot · equal-weight seed means · complete runs only · zero baseline</text>']
    for i,g in enumerate(groups):
        y = 100+43*i
        value = g[metric]["mean"]
        label = "N/A" if value is None else f"{100*value:.4f}" if burden else f"{value:,.1f}"
        caption = f'{g["scenario"]} / {g["arm"]} / {g["mode"]}'
        svg.extend([f'<text x="32" y="{y}">{caption}</text>',
                    f'<rect x="293" y="{y-15}" width="{480*(value or 0)/top:.2f}" height="18" fill="#1B4332"/>',
                    f'<text x="875" y="{y}" text-anchor="end">{label}</text>',
                    f'<text x="890" y="{y}">n={g["completed"]}/{g["planned"]}</text>'])
    svg.append(f'<text x="32" y="{height-20}" font-size="13">Pilot {batch["id"]} · descriptive only</text></g></svg>')
    return "".join(svg)


def archive(folder, batch=None, cases=None, match=None):
    prefix = (batch or cases or match)["id"]
    path = folder / (prefix+"-"+uuid4().hex[:12]+".zip")
    with ZipFile(path,"x",compression=ZIP_DEFLATED) as z:
        hashes = {}

        def put(name,text):
            z.writestr(name,text)
            hashes[name] = sha256(text.encode()).hexdigest()

        if match:
            put("matched.json",encode(match))
            put("observations.csv",csv_rows(match["rows"]))
            for key,rows in match["analysis"].items():
                put("derived/"+key+".csv",csv_rows(rows))
            for metric in ("unmet","burden"):
                put("derived/"+metric+".svg",chart(match,metric))
        if cases:
            put("raw/cases.json",encode(cases))
            put("derived/scores.csv",csv_rows([{k:v for k,v in row.items() if k!="raw"}
                                                for row in cases["rows"]]))
        if batch:
            raw = batch["raw"]
            put("manifest.json",encode({k:v for k,v in batch.items()
                                        if k not in ("raw","rows","analysis")}))
            put("derived/comparison.json",encode(batch["analysis"]))
            for name,items in batch["analysis"].items():
                put("derived/"+name+".csv",csv_rows(items))
            for metric in ("unmet","burden"):
                put("derived/"+metric+".svg",chart(batch,metric))
            tables = {name:[] for name in ("households","sources","transfers","zones","calls",
                                            "messages","decisions","solves","failures","daily")}
            homes = batch["manifest"].get("populations")
            if homes is None:  # Earliest developmental batch, verify before reconstructing.
                from app.research.protocol import block
                for expected in batch["manifest"]["blocks"]:
                    if block(expected["scenario"], expected["seed"], len(expected["calendar"]))[1] != expected:
                        raise ValueError("Historical dataset mismatch")
                homes = {str(n):{h.id:h.model_dump() for h in generate_snapshot(n,COUNTS).households}
                         for n in batch["manifest"]["config"]["seeds"]}
            put("raw/populations.json",encode(homes))
            for item,r in zip(raw,batch["rows"],strict=True):
                ref = {"batch":prefix, **{k:r[k] for k in
                       ("key","scenario","seed","arm","mode","day","status")}}
                put(f'raw/attempt-{r["key"]}.json',encode(item))
                tables["daily"].append({**ref,**{k:v for k,v in r.items() if k!="metrics"},**r["metrics"]})
                tables["decisions"].append({**ref,"decision":r["decision"],"human":item.get("human"),
                                             "supervision":item.get("supervision")})
                if r["error"] or r["status"]!="accepted" or r["invalid"] or r["provider_errors"]:
                    tables["failures"].append({**ref,"error":r["error"],"invalid":r["invalid"],
                                               "provider_errors":r["provider_errors"]})
                for name in ("messages","calls","solves"):
                    records = r["solves"] if name=="solves" else item.get("workflow",{}).get(name,[])
                    tables[name].extend({**ref,"index":i,**v} for i,v in enumerate(records))
                if r["status"]!="accepted":
                    continue
                result = item["projection"]
                for h,fields in result["households"].items():
                    home = homes[str(r["seed"])][h]
                    tables["households"].append({**ref,"id":h,"zone":home["zone"],
                        "income_group":home["income_group"],"income_paisa":home["daily_income_paisa"],
                        "burden":fields["spent_paisa"]/home["daily_income_paisa"],
                        "opening_l":result["ledger"][h]["opening"],"closing_l":result["ledger"][h]["closing"],
                        **fields})
                tables["sources"].extend({**ref,"id":k,**v} for k,v in result["ledger"].items()
                                         if k not in result["households"])
                tables["transfers"].extend({**ref,**t} for t in result["transfers"])
                tables["zones"].extend({**ref,"zone":k,**v} for k,v in result["zones"].items())
            for name,rows in tables.items():
                put("raw/"+name+".csv",csv_rows(rows))
        put("README.txt","Development pilot only. Synthetic inputs. Offline and mock advances are "
            "validated projections. No formal results. Blanks represent unavailable or inapplicable "
            "values. Failure records are retained. Daily volumes in litres, currency in paisa, "
            "fractions on 0–1 scale. Each key maps to raw/attempt-KEY.json within the batch. "
            "Group means use complete seeds. See protocol in docs/phase8-protocol.md.")
        z.writestr("checksums.json",encode(dict(exported=now(),sha256=hashes)))
    return path
