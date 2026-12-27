"""Single-host pilot queue. A lab never mutates the operational RunStore."""
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import sqlite3
from threading import Lock, Thread
import time
from uuid import uuid4
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from app.optimization.allocation import Plan
from app.persistence.runs import ROOT
from app.providers.role_provider import GroqProvider
from app.research.analysis import compare
from app.research.evaluation import evaluate, projection, summary
from app.research.protocol import Pilot, block, digest, manifest, provenance
from app.simulation.daily import State


class LabError(ValueError):
    pass


def encode(data):
    return json.dumps(data, default=lambda obj: obj.model_dump(), allow_nan=False)


def now():
    return datetime.now(timezone.utc).isoformat()


def coordinates(config):
    for scenario in config["scenarios"]:
        for seed in config["seeds"]:
            for arm in sorted(config["arms"]):
                for day in range(1, config["days"]+1):
                    yield scenario, seed, arm, day


def restore(env, previous):
    if not previous:
        return env.initial()
    data = previous["state"]
    return State(data["day"], tuple(map(tuple, data["stocks"])), data["context_id"])


class Laboratory:
    def __init__(self, folder: Path = ROOT / "experiments/outputs/lab-v1"):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS batches(
                    id TEXT PRIMARY KEY, created TEXT, manifest TEXT, status TEXT, note TEXT);
                CREATE TABLE IF NOT EXISTS observations(
                    batch TEXT, position INTEGER, status TEXT, detail TEXT, brief TEXT,
                    PRIMARY KEY(batch,position));
                CREATE TABLE IF NOT EXISTS review_keys(batch TEXT, token TEXT, PRIMARY KEY(batch,token));
                CREATE TABLE IF NOT EXISTS actions(batch TEXT, at TEXT, action TEXT);
                CREATE TABLE IF NOT EXISTS matches(id TEXT PRIMARY KEY, created TEXT, result TEXT);
                CREATE TABLE IF NOT EXISTS evaluations(id TEXT PRIMARY KEY, created TEXT, result TEXT);
            """)
            db.execute("BEGIN IMMEDIATE")
            # Local FastAPI runs with one process. Never reissue an uncertain inference.
            for row in db.execute("SELECT id FROM batches WHERE status IN ('running','pausing')").fetchall():
                bid = row["id"]
                for rec in db.execute("SELECT detail FROM observations WHERE batch=? AND status='working'",
                                      (bid,)).fetchall():
                    item = json.loads(rec[0])
                    item.update(status="interrupted", error="Process stopped during attempt")
                    self.save(db, bid, item)
                self.change(db, bid, "paused", "Process restarted. Interrupted attempts are retained.")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.folder / "pilot.sqlite", timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def change(db, bid, status, note=""):
        db.execute("UPDATE batches SET status=?,note=? WHERE id=?", (status,note,bid))
        db.execute("INSERT INTO actions VALUES(?,?,?)", (bid,now(),status+" "+note))

    @staticmethod
    def save(db,bid,item):
        db.execute("INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?)",
                   (bid,item["key"],item["status"],encode(item),encode(summary(item))))

    @staticmethod
    def batch(db,bid):
        row = db.execute("SELECT * FROM batches WHERE id=?", (bid,)).fetchone()
        if not row:
            raise LabError("Unknown pilot")
        return dict(row) | {"manifest": json.loads(row["manifest"])}

    def list(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id,created,status,note FROM batches ORDER BY created DESC")]

    def inspect(self,bid,raw=False):
        with self.connect() as db:
            data = self.batch(db,bid)
            rows = [json.loads(r[0]) for r in db.execute(
                "SELECT brief FROM observations WHERE batch=? ORDER BY position",(bid,))]
            data["actions"] = [dict(r) for r in db.execute(
                "SELECT at,action FROM actions WHERE batch=? ORDER BY rowid",(bid,))]
            if raw:
                data["raw"] = [json.loads(r[0]) for r in db.execute(
                    "SELECT detail FROM observations WHERE batch=? ORDER BY position",(bid,))]
        cfg = data["manifest"]["config"]
        data["rows"] = rows
        if not raw:
            data["manifest"].pop("populations", None)
        data["analysis"] = compare(cfg, rows)
        data["resolved"] = sum(cfg["days"]-r["day"]+1 if r["status"] in
                               ("failed","rejected","interrupted") else int(r["status"]=="accepted")
                               for r in rows)
        return data

    def detail(self,bid,key):
        with self.connect() as db:
            row = db.execute("SELECT detail FROM observations WHERE batch=? AND position=?",
                             (bid,key)).fetchone()
            if row is None:
                raise LabError("Unknown pilot attempt")
            return json.loads(row[0])

    def launch(self,cfg):
        load = cfg.workload()
        if load["blocked"]:
            raise LabError(load["blocked"])
        if load["live_cap"] and (not cfg.free_confirmed or not GroqProvider().api_key):
            raise LabError("A confirmed Free plan and server key are required")
        bid = uuid4().hex
        frozen = manifest(cfg)
        with self.connect() as db:
            db.execute("INSERT INTO batches VALUES(?,?,?,?,?)",
                       (bid,now(),encode(frozen),"queued",""))
            self.change(db,bid,"queued",cfg.purpose+" pilot")
        return bid

    def start(self,bid):
        if not self.lock.acquire(blocking=False):
            raise LabError("Another job is active. Resume the queued pilot when it finishes.")
        try:
            with self.connect() as db:
                batch = self.batch(db,bid)
                if batch["status"] not in ("queued","paused"):
                    raise LabError("Pilot is not resumable")
                v = batch["manifest"]["version"]
                current = provenance()
                if any(v[k] != current[k] for k in ("source","locks","counts","model","solver")):
                    raise LabError("Code, provider or dependency drift. Start a new pilot.")
                self.change(db,bid,"running")
            Thread(target=self.worker,args=(bid,),daemon=True).start()
        except Exception:
            self.lock.release()
            raise

    def pause(self,bid):
        with self.connect() as db:
            if self.batch(db,bid)["status"]!="running":
                raise LabError("No active computation")
            self.change(db,bid,"pausing","Stop after the current attempt")

    def worker(self,bid):
        try:
            self.run(bid)
        except Exception as exc:
            with self.connect() as db:
                for row in db.execute("SELECT detail FROM observations WHERE batch=? AND status='working'",
                                      (bid,)).fetchall():
                    item=json.loads(row[0])
                    item.update(status="failed",error=type(exc).__name__)
                    self.save(db,bid,item)
                self.change(db,bid,"paused","Worker error · "+type(exc).__name__)
        finally:
            self.lock.release()

    def run(self,bid):
        with self.connect() as db:
            frozen = self.batch(db,bid)["manifest"]
            prior = {r["position"]:r["status"] for r in db.execute(
                "SELECT position,status FROM observations WHERE batch=?",(bid,))}
        cfg = Pilot.model_validate(frozen["config"])
        failed = False
        for key,(scenario,seed,arm,day) in enumerate(coordinates(frozen["config"])):
            if day == 1:
                skip = False
                previous = None
                env, matching = block(scenario,seed,cfg.days)
                if matching not in frozen["blocks"]:
                    raise LabError("Calendar or state drift")
            if skip:
                continue
            if key in prior:
                if prior[key] != "accepted":
                    failed = skip = True
                else:
                    previous = self.detail(bid,key)["projection"]
                continue
            mode = "offline" if arm in ("E1","E2","E6") else cfg.provider
            state = restore(env,previous)
            item = dict(key=key,scenario=scenario,seed=seed,arm=arm,day=day,mode=mode,
                        status="working", opening=asdict(state), started=now(),
                        calendar=matching["calendar"][day-1], initial=matching["initial"],
                        decision=None, events=[])
            with self.connect() as db:
                if self.batch(db,bid)["status"]=="pausing":
                    self.change(db,bid,"paused")
                    return
                self.save(db,bid,item)

            def progress(kind, payload):
                item["events"].append(dict(kind=kind,payload=payload))
                if kind == "agent_call":
                    item.setdefault("workflow",{}).setdefault("calls",[]).append(payload)
                if mode == "live":
                    with self.connect() as db:
                        self.save(db,bid,item)

            try:
                item.update(evaluate(env,state,arm,cfg,previous,observe=progress))
                if item["projection"] and item["projection"]["calendar"] != item["calendar"]:
                    raise LabError("Calendar inconsistency")
            except Exception as exc:
                item.update(error=type(exc).__name__, projection=None)
            item["finished"] = now()
            if not item["projection"]:
                item.update(status="failed",decision="excluded · no admissible projection")
                failed = skip = True
            elif mode == "live" or cfg.supervision == "human":
                item.update(status="review",review_id=uuid4().hex,submitted=time.time())
            else:
                item.update(status="accepted",decision="evaluation only · validated projection")
                previous = item["projection"]
            verdict = ((item.get("workflow", {}).get("critic") or {}).get("proposal") or {}).get("verdict")
            item["supervision"] = dict(
                scope="research", method="human" if mode == "live" or cfg.supervision == "human"
                else "projection", status=item["status"], verdict=verdict, override=False,
                reviewer=None, at=item["finished"], reason=item["decision"])
            with self.connect() as db:
                self.save(db,bid,item)
                if item["status"]=="review":
                    self.change(db,bid,"review","Human decision required")
                    return
                if any(s["status"]=="MODEL_INVALID" for s in summary(item)["solves"]):
                    self.change(db,bid,"paused","MODEL_INVALID · inspect solver before continuing")
                    return
                if mode=="live" and item["status"]=="failed":
                    self.change(db,bid,"paused","Live failure retained. Check provider before continuing.")
                    return
        with self.connect() as db:
            self.change(db,bid,"incomplete" if failed else "complete")

    def decide(self,bid,request):
        with self.connect() as db:
            batch = self.batch(db,bid)
            if batch["status"] != "review":
                raise LabError("No pending review")
            row = db.execute("SELECT detail FROM observations WHERE batch=? AND status='review'",
                             (bid,)).fetchone()
            item = json.loads(row[0])
            plan = Plan.model_validate_json(encode(item["workflow"]["plan"]))
            if (request.review_id != item["review_id"] or request.plan_id != plan.plan_id
                    or request.version != item["day"]-1 or not request.reason.strip()):
                raise LabError("Stale review, mismatched plan or missing reason")
            verdict = item["supervision"]["verdict"]
            required = request.action == "approve" and verdict == "revise"
            if required != request.override:
                raise LabError("Explicit override is required only when approving Revise")
            if request.action == "reject":
                code = "rejected"
            elif required:
                code = "override_revise"
            else:
                code = "validated_acceptance"
            reason = request.reason.strip()
            secret = GroqProvider().api_key
            if len(reason) < 3 or re.search(r"(?i)gsk_|bearer |api[_ -]?key|sk-", reason) or (
                    secret and secret in reason):
                raise LabError("Use a short non-sensitive reason")
            try:
                db.execute("INSERT INTO review_keys VALUES(?,?)",(bid,request.idempotency_key))
            except sqlite3.IntegrityError:
                raise LabError("Duplicate decision key") from None
            if request.action == "approve":
                frozen = batch["manifest"]
                if frozen["version"]["source"] != provenance()["source"]:
                    raise LabError("Code drift since proposal")
                env, _ = block(item["scenario"],item["seed"],item["day"])
                state = State(request.version,tuple(map(tuple,item["opening"]["stocks"])),env.context_id)
                reviewed = json.loads(encode(projection(env,state,plan)))
                if digest(reviewed) != digest(item["projection"]):
                    raise LabError("Revalidation discrepancy")
            item.update(status="accepted" if request.action=="approve" else "rejected",
                        decision="human · "+request.action, human=request.model_dump(),
                        decided=now(), wait_ms=round((time.time()-item["submitted"])*1000))
            item["supervision"].update(status=request.action, at=item["decided"],
                    reviewer=request.reviewer, reason=reason, code=code, override=request.override,
                    wait_ms=item["wait_ms"])
            self.save(db,bid,item)
            self.change(db,bid,"paused","Decision recorded. Resume to continue.")




class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["approve","reject"]
    reviewer: str = Field(pattern=r"^R-[0-9]{3,6}$")
    override: bool = False
    version: int
    review_id: str
    plan_id: str
    reason: str = Field(min_length=3,max_length=300)
    idempotency_key: str = Field(pattern=r"^[a-f0-9-]{32,36}$")
