"""Index the sealed source ZIPs, analysis, protocol and verification without exposing raw data."""
import json
from xml.etree import ElementTree
from zipfile import ZipFile

from campaign import ROOT, OUT, CONFIG, ID, exclusive, load, file_hash, require, now
from campaign_results import ARCHIVES, check_zip, seal, write
from fieldwork import SEAL, signature


def main():
    spec = load()
    design = json.loads(SEAL.read_bytes())
    require(design["signature"]==signature(), "Screen drift")
    local = OUT/"analysis"
    for chart in local.glob("*.svg"):
        ElementTree.parse(chart)
    names = [*spec["offline"],"matched","truth"]
    packages = {}
    for name in names:
        path = ARCHIVES/(name+".zip")
        check_zip(path)
        with ZipFile(path) as z:
            packages[name] = dict(sha256=file_hash(path),payloads=len(z.namelist())-1)
    index = dict(protocol=ID,configuration=file_hash(CONFIG),source_archives=packages,
                 preregistration=file_hash(SEAL),signature=signature(),
                 analysis={p.name:file_hash(p) for p in sorted(local.iterdir()) if p.is_file()})
    public = ROOT/"docs/phase8/formal"
    public.mkdir(parents=True,exist_ok=True)
    files = {"protocol.json":CONFIG,"exploratory-design.json":SEAL}
    for name in names:
        files["sources/"+name+".zip"] = ARCHIVES/(name+".zip")
    for name in index["analysis"]:
        files["analysis/"+name] = local/name
    for name in ("campaign","campaign_results","fieldwork","behavior","verify_pilot","package_campaign"):
        files["scripts/"+name+".py"] = ROOT/"scripts"/(name+".py")
    for name in ("phase8-protocol","phase8-audit","phase8-verification"):
        files["docs/"+name+".md"] = ROOT/"docs"/(name+".md")
    for name in ("run.log","check.log"):
        files[name] = OUT/name
    for name in ("unmet.svg","burden.svg","contrasts.csv","diagnostics.csv"):
        path = public/name
        content = (local/name).read_bytes().replace(b"\r\n", b"\n")
        if not path.exists():
            write(path,content)
        require(path.read_bytes()==content,"Public summary mismatch")
        index.setdefault("public_lf",{})[name] = file_hash(path)
    p = public/"index.json"
    if not p.exists():
        write(p,json.dumps(index,indent=2,sort_keys=True)+"\n")
    require(index==json.loads(p.read_bytes()),"Published index mismatch")
    files["index.json"] = p
    bundle = OUT/(ID+".zip")
    if not bundle.exists():
        seal(bundle,((name,path.read_bytes()) for name,path in files.items()))
    check_zip(bundle)
    with ZipFile(bundle) as z:
        for name,path in files.items():
            require(z.read(name)==path.read_bytes(),"Changed "+name)
    print(now(),len(packages),sum(p["payloads"] for p in packages.values()),
          "payloads plus",len(files),"bundle entries",file_hash(bundle))


if __name__=="__main__":
    with exclusive():
        main()
