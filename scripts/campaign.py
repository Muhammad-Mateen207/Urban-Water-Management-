"""Frozen research blocks. The engineering worker has no provider credentials."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.research.laboratory import Laboratory, encode, now
from app.research.protocol import Pilot, block, digest, manifest, provenance, ARMS
from app.simulation.daily import SCENARIOS

ID = "UWI-F01"
ENGINE = "79d0e25f91194061feb05743b5861f5801f24ab8"
CONFIG = ROOT / "experiments/configs" / (ID + ".json")
OUT = ROOT / "experiments/outputs" / ID


def require(ok, message):
    if not ok:
        raise ValueError(message)


def file_hash(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def runtime():
    info = provenance()
    require(info["solver"] == "9.15.6755" and info["model"] == "openai/gpt-oss-20b",
            "Unapproved solver or model")
    info.pop("git")
    packages = ["ortools", "langgraph", "pydantic", "fastapi", "uvicorn", "numpy",
                "pandas", "protobuf", "pytest"]
    return dict(engine=ENGINE, implementation=info, python=platform.python_version(),
                versions={p: version(p) for p in packages}, platform=platform.platform(),
                config_sha256=file_hash(ROOT/"backend/app/defaults.toml"),
                runner_sha256=file_hash(__file__))


def specification():
    arms = list(ARMS)
    offline = {}
    for scenario in SCENARIOS:
        offline[scenario] = Pilot(arms=arms, scenarios=[scenario], seeds=list(range(101,111)),
                                  days=7).model_dump()
    for policy in ("equity-common", "equity-roles"):
        offline[policy] = Pilot(arms=arms[2:], scenarios=list(SCENARIOS), seeds=[101],
                                days=3, policy=policy).model_dump()
    offline["replication"] = Pilot(arms=arms, scenarios=["moderate"], seeds=[101],
                                    days=7).model_dump()
    live = []
    # Three rotations put each live role in each of the early, middle and late slots.
    for i, seed in enumerate((201,202,203)):
        agents = ["E3","E4","E5"]
        rules = ["E1","E2","E6"]
        order = [a for j in range(3) for a in (rules[(j+i)%3], agents[(j+i)%3])]
        for pos, arm in enumerate(order):
            live.append(dict(seed=seed, arm=arm, window=2*i+1+int(pos>=4),
                             config=Pilot(arms=[arm], scenarios=["moderate"], seeds=[seed],
                                          days=3, provider="live", supervision="human",
                                          purpose="feasibility").model_dump()))
    return dict(protocol=ID, runtime=runtime(), offline=offline, live=live,
                data="synthetic", operational_commit=False,
                objective=["maximize essential L", "maximize capped first-half L", "minimize paisa"],
                arms=dict(E1="fixed", E2="traditional ABM", E3="coordinator", E4="single round",
                          E5="iterative six roles", E6="default optimizer, no inference"),
                independent_validation="exact zero residual per account and system, daily budget and physical checks",
                inference=dict(temperature=0.2, reasoning_effort="low", max_completion_tokens=1200,
                               interval_seconds=35, calls_per_ai_day=12, revisions_E5=2),
                supervision="projection for engineering, human for all exploratory days, explicit Revise overrides",
                failures="retain attempted and interrupted records, no restarts, no fallback advancement, no substitution",
                matching="one observation per cohort/scenario/seed/arm/day; identical context and calendar, complete pairs only",
                analysis="equal seed weights, mean daily shortage L and daily spending/income, E5 minus E6 primary, report all paired deltas and sample SD, descriptive only",
                sensitivity="seed 101 days 1-3 within each scenario vs corresponding primary prefix, separate both variants",
                behavior=dict(cases=["S2","B4","A5"], arms=["E3","E5"], separate_quota=True))


def freeze_protocol():
    require(not CONFIG.exists() and not OUT.exists(), "Existing campaign must be retained")
    require(subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()==ENGINE,
            "Engine revision mismatch")
    require(not subprocess.check_output(["git","status","--porcelain","--","backend/app",
                                          "backend/uv.lock","frontend/package-lock.json"],cwd=ROOT),
            "Uncommitted simulator changes")
    spec = specification()
    OUT.mkdir(parents=True)
    payload = (json.dumps(spec, indent=2, sort_keys=True)+"\n").encode()
    with CONFIG.open("xb") as f:
        f.write(payload)
    (OUT/"protocol.json").write_bytes(payload)
    print(ID, file_hash(CONFIG), flush=True)


def load():
    require(CONFIG.read_bytes()==(OUT/"protocol.json").read_bytes(), "Protocol drift")
    spec = json.loads(CONFIG.read_bytes())
    require(spec["runtime"]==runtime(), "Source, model or dependency drift")
    return spec


@contextmanager
def exclusive():
    # A process crash releases this OS lock. Never attach a second worker to the DB.
    with (OUT/"worker.lock").open("a+b") as lock:
        if os.name=="nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def register(store, tag, cfg, dataset):
    bid = digest([ID, dataset, tag, file_hash(CONFIG)])[:32]
    with store.connect() as db:
        if db.execute("SELECT 1 FROM batches WHERE id=?", (bid,)).fetchone():
            saved = store.batch(db,bid)["manifest"]
            require(saved["config"] == cfg.model_dump(), "Batch already frozen differently")
            return bid
        frozen = manifest(cfg)
        frozen["campaign"] = dict(id=ID, dataset=dataset, tag=tag, config_sha256=file_hash(CONFIG),
                                  simulator_commit=ENGINE)
        db.execute("INSERT INTO batches VALUES(?,?,?,?,?)",
                   (bid, now(), encode(frozen), "queued", ""))
        store.change(db, bid, "queued", ID+" "+dataset+" "+tag)
    return bid


def offline():
    os.environ.pop("GROQ_API_KEY", None)
    spec = load()
    with exclusive():
        store = Laboratory(OUT/"engineering")
        order = [*SCENARIOS, "equity-common","equity-roles","replication"]
        bids = {}
        for tag in order:
            cfg = Pilot.model_validate(spec["offline"][tag])
            require(cfg.provider=="mock" and cfg.workload()["live_cap"]==0 and
                    not cfg.workload()["blocked"], "Unsafe offline configuration")
            dataset = "engineering" if tag in SCENARIOS else tag
            bids[tag] = register(store, tag, cfg, dataset)
        for tag, bid in bids.items():
            with store.connect() as db:
                entry = store.batch(db,bid)
            if entry["status"] in ("complete","incomplete"):
                continue
            require(entry["status"] in ("queued","paused") and
                    not entry["note"].startswith(("Worker error","MODEL_INVALID")),
                    "Manual investigation required")
            print(now(), "start", tag, bid, flush=True)
            store.start(bid)
            with store.lock:
                pass
            report = store.inspect(bid)
            print(now(), tag, report["status"], report["resolved"],report["note"], flush=True)
            require(report["status"] in ("complete","incomplete"), "Worker stopped, inspect evidence")


def status():
    with sqlite3.connect((OUT/"engineering/pilot.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for bid, flags, data in db.execute("SELECT id,status,manifest FROM batches ORDER BY rowid"):
            f = json.loads(data)
            counts = dict(db.execute("SELECT status,count(*) FROM observations WHERE batch=? GROUP BY status",(bid,)))
            print(f["campaign"]["tag"], flags, counts, "/", f["workload"]["slots"])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command",choices=["freeze","offline","status"])
    args=parser.parse_args()
    {"freeze":freeze_protocol,"offline":offline,"status":status}[args.command]()
