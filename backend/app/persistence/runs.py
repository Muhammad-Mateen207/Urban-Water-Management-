"""Local SQLite run store and exactly-once supervisor decision boundary."""

from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tomllib
from uuid import uuid4

from app.domain.water import defaults
from app.optimization.allocation import Plan, state_hash
from app.orchestration.workflow import prepare
from app.providers.role_provider import GroqProvider, MockProvider
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, SCENARIOS, State
from app.validation.plan import validate

ROOT = Path(__file__).resolve().parents[3]
COUNTS = tomllib.loads((ROOT / "backend/app/defaults.toml").read_text(
    encoding="utf-8"))["city"]["households_by_zone"]
DEFAULT_DB = ROOT / "experiments/outputs/phase6-runs.sqlite"


class RunError(ValueError):
    pass


def encode(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


class RunStore:
    def __init__(self, path: Path = DEFAULT_DB):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, seed INTEGER NOT NULL, scenario TEXT NOT NULL,
                    arm TEXT NOT NULL, mode TEXT NOT NULL, day INTEGER NOT NULL,
                    state_json TEXT NOT NULL, status TEXT NOT NULL,
                    pending_json TEXT, review_id TEXT, feedback TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    review_id TEXT NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL,
                    result_json TEXT NOT NULL, UNIQUE(run_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL,
                    day INTEGER NOT NULL, kind TEXT NOT NULL, payload_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS days (
                    run_id TEXT NOT NULL, day INTEGER NOT NULL, plan_id TEXT NOT NULL,
                    result_json TEXT NOT NULL, PRIMARY KEY(run_id, day)
                );
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        return db

    def _row(self, db, run_id: str):
        row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            raise RunError("Unknown run")
        return row

    def _environment(self, row):
        city = generate_snapshot(row["seed"], COUNTS).model_copy(
            update={"run_id": row["id"]})
        return Environment(city, defaults(), row["scenario"])

    def _state(self, row):
        data = json.loads(row["state_json"])
        return State(data["day"], tuple((k, v) for k, v in data["stocks"]),
                     data["context_id"])

    def create(self, *, seed: int = 42, scenario: str = "moderate",
               arm: str = "E5", mode: str = "mock") -> dict:
        if not 0 <= seed < 2**31 or scenario not in SCENARIOS or arm not in (
                "E3", "E4", "E5") or mode not in ("mock", "live"):
            raise RunError("Invalid run configuration")
        run_id = uuid4().hex
        city = generate_snapshot(seed, COUNTS).model_copy(update={"run_id": run_id})
        environment = Environment(city, defaults(), scenario)
        state = environment.initial()
        with self.connect() as db:
            db.execute("INSERT INTO runs(id,seed,scenario,arm,mode,day,state_json,status) "
                       "VALUES(?,?,?,?,?,?,?,?)",
                       (run_id, seed, scenario, arm, mode, 0, encode(asdict(state)), "ready"))
            self._event(db, run_id, 0, "run_created", {"arm": arm, "mode": mode,
                                                         "scenario": scenario, "seed": seed})
        return self.get(run_id)

    def get(self, run_id: str) -> dict:
        with self.connect() as db:
            row = self._row(db, run_id)
            return {"run_id": run_id, "seed": row["seed"], "scenario": row["scenario"],
                    "arm": row["arm"], "mode": row["mode"], "day": row["day"],
                    "state": json.loads(row["state_json"]), "status": row["status"],
                    "pending": json.loads(row["pending_json"]) if row["pending_json"] else None,
                    "review_id": row["review_id"], "feedback": row["feedback"]}

    def events(self, run_id: str, after: int = 0) -> list[dict]:
        with self.connect() as db:
            self._row(db, run_id)
            return [{"sequence": row["sequence"], "day": row["day"],
                     "kind": row["kind"], "payload": json.loads(row["payload_json"])}
                    for row in db.execute("SELECT * FROM events WHERE run_id=? AND sequence>? "
                                          "ORDER BY sequence", (run_id, after))]

    def _event(self, db, run_id, day, kind, payload):
        db.execute("INSERT INTO events(run_id,day,kind,payload_json) VALUES(?,?,?,?)",
                   (run_id, day, kind, encode(payload)))

    def propose(self, run_id: str, *, max_requests: int = 10,
                max_revisions: int = 2) -> dict:
        with self.connect() as db:
            row = self._row(db, run_id)
            if row["pending_json"] or row["status"] not in ("ready", "needs_revision"):
                raise RunError("Run is not ready for a proposal")
            environment, state = self._environment(row), self._state(row)
            fingerprint, feedback = state_hash(state), row["feedback"]
            arm, mode = row["arm"], row["mode"]
            previous = db.execute("SELECT result_json FROM days WHERE run_id=? AND day=?",
                                  (run_id, state.day)).fetchone()
            prior_outcome = None
            if previous:
                observed = json.loads(previous[0])
                prior_outcome = {
                    "day": state.day, "status": "committed_verified",
                    "unmet_essential_l": sum(h["unmet_l"] for h in observed["households"].values()),
                    "household_expenditure_paisa": sum(
                        h["spent_paisa"] for h in observed["households"].values()),
                    "system_balance_residual_l": (observed["system"]["opening"] +
                        observed["system"]["external"] - observed["system"]["loss"] -
                        observed["system"]["consumed"] - observed["system"]["outflow"] -
                        observed["system"]["closing"]),
                }
        provider = MockProvider() if mode == "mock" else GroqProvider()
        result = prepare(environment, state, provider, arm=arm,
                         max_requests=max_requests, max_revisions=max_revisions,
                         feedback=feedback, prior_outcome=prior_outcome)
        candidate = {"workflow": result, "plan": result.get("plan"),
                     "expected_day": state.day, "expected_state_hash": fingerprint}
        review_id = sha256((uuid4().hex + encode(candidate)).encode()).hexdigest()[:24]
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = self._row(db, run_id)
            if (current["pending_json"] or current["status"] not in ("ready", "needs_revision")
                    or state_hash(self._state(current)) != fingerprint):
                raise RunError("State changed during proposal")
            db.execute("UPDATE runs SET pending_json=?,review_id=?,status=?,feedback='' WHERE id=?",
                       (encode(candidate), review_id, result["status"], run_id))
            for index, call in enumerate(result["calls"]):
                self._event(db, run_id, state.day, "agent_call",
                            {key: value for key, value in call.items() if key != "evidence"})
                if (index < len(result["messages"]) and
                        call["role"] == result["messages"][index]["from_role"]):
                    self._event(db, run_id, state.day, "role_message",
                                result["messages"][index])
            self._event(db, run_id, state.day, "policy_negotiated", result["policy"])
            self._event(db, run_id, state.day, "plan_validated",
                        {"plan_id": result["plan"]["plan_id"] if result.get("plan") else None,
                         "review": result.get("review"), "critic": result.get("critic"),
                         "revisions": result["revisions"]})
            self._event(db, run_id, state.day, "candidate_reviewed",
                        {"review_id": review_id, "plan_id": result["plan"]["plan_id"]
                         if result.get("plan") else None, "status": result["status"],
                         "mode": mode, "requests_used": result["requests_used"]})
        return self.get(run_id)

    def decide(self, run_id: str, *, review_id: str, plan_id: str,
               expected_state_version: int, idempotency_key: str,
               action: str, reason: str = "") -> dict:
        if (action not in ("approve", "reject", "modify") or
                not idempotency_key or len(idempotency_key) > 128 or
                len(reason) > 500 or (action != "approve" and len(reason.strip()) < 3)):
            raise RunError("Invalid supervisor decision")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT * FROM decisions WHERE run_id=? AND idempotency_key=?",
                                  (run_id, idempotency_key)).fetchone()
            if previous:
                prior_result = json.loads(previous["result_json"])
                if (previous["review_id"] != review_id or previous["action"] != action
                        or previous["reason"] != reason or prior_result["plan_id"] != plan_id
                        or prior_result["expected_state_version"] != expected_state_version):
                    raise RunError("Idempotency key reused for another decision")
                return prior_result
            row = self._row(db, run_id)
            if not row["pending_json"] or row["review_id"] != review_id:
                raise RunError("No current matching review")
            candidate = json.loads(row["pending_json"])
            plan_data = candidate["plan"]
            if (plan_data is None or plan_data["plan_id"] != plan_id or
                    row["day"] != expected_state_version or
                    candidate["expected_day"] != row["day"] or
                    candidate["expected_state_hash"] != state_hash(self._state(row))):
                raise RunError("Stale or mismatched plan")
            if action == "approve" and not candidate["workflow"]["review"]["feasible"]:
                raise RunError("Cannot decide on an infeasible candidate")
            if action == "approve":
                environment, state = self._environment(row), self._state(row)
                review = validate(environment, state, Plan.model_validate_json(encode(plan_data)))
                if not review.feasible or review.projected is None:
                    raise RunError("Plan failed independent revalidation")
                day = review.projected
                result = {"run_id": run_id, "action": action, "plan_id": plan_id,
                          "review_id": review_id, "day": day.state.day,
                          "expected_state_version": expected_state_version,
                          "state_version": day.state.day, "status": "committed",
                          "event_sequence": None}
                db.execute("INSERT INTO days(run_id,day,plan_id,result_json) VALUES(?,?,?,?)",
                           (run_id, day.state.day, plan_id, encode({
                               "state": asdict(day.state), "calendar": asdict(day.calendar),
                               "system": asdict(day.system),
                               "ledger": {k: asdict(v) for k, v in day.ledger.items()},
                               "households": {k: asdict(v) for k, v in day.households.items()},
                               "transfers": [m.model_dump() for m in day.transfers],
                               "revenue_paisa": day.revenue_paisa,
                               "operating_cost_paisa": day.operating_cost_paisa,
                               "tanker_routes": day.tanker_routes})))
                db.execute("UPDATE runs SET day=?,state_json=?,status='ready',"
                           "pending_json=NULL,review_id=NULL WHERE id=?",
                           (day.state.day, encode(asdict(day.state)), run_id))
                self._event(db, run_id, day.state.day, "plan_committed",
                            {"plan_id": plan_id, "review_id": review_id,
                             "transfers": [m.model_dump() for m in day.transfers],
                             "tanker_routes": day.tanker_routes,
                             "system_balance_residual_l": day.system.residual()})
                result["event_sequence"] = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            else:
                result = {"run_id": run_id, "action": action, "plan_id": plan_id,
                          "review_id": review_id, "day": row["day"],
                          "expected_state_version": expected_state_version,
                          "state_version": row["day"], "status": "needs_revision"}
                db.execute("UPDATE runs SET status='needs_revision',pending_json=NULL,"
                           "review_id=NULL,feedback=? WHERE id=?", (reason.strip(), run_id))
                self._event(db, run_id, row["day"], "plan_" + action,
                            {"plan_id": plan_id, "review_id": review_id,
                             "reason": reason.strip()})
            db.execute("INSERT INTO decisions(run_id,idempotency_key,review_id,action,reason,"
                       "result_json) VALUES(?,?,?,?,?,?)",
                       (run_id, idempotency_key, review_id, action, reason, encode(result)))
            return result

    def day(self, run_id: str, day: int) -> dict:
        with self.connect() as db:
            self._row(db, run_id)
            row = db.execute("SELECT result_json FROM days WHERE run_id=? AND day=?",
                             (run_id, day)).fetchone()
            if row is None:
                raise RunError("Day not committed")
            return json.loads(row[0])
