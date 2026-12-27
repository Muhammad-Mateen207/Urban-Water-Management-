"""Local SQLite run store and exactly-once supervisor decision boundary."""

from __future__ import annotations

from dataclasses import asdict
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tomllib
from uuid import uuid4

from pydantic import Field

from app.domain.water import defaults
from app.policies.baselines import fixed_rules, traditional_abm
from app.research.metrics import measure
from app.optimization.allocation import Plan, plan_id, state_hash
from app.orchestration.workflow import prepare
from app.providers.role_provider import GroqProvider, MockProvider
from app.simulation.city import generate_snapshot
from app.simulation.city import Record
from app.simulation.daily import Environment, SCENARIOS, State
from app.validation.plan import validate

ROOT = Path(__file__).resolve().parents[3]
COUNTS = tomllib.loads((ROOT / "backend/app/defaults.toml").read_text(
    encoding="utf-8"))["city"]["households_by_zone"]
DEFAULT_DB = ROOT / "experiments/outputs/phase6-runs.sqlite"


class RunError(ValueError):
    pass


class SupervisorChanges(Record):
    """Validated review bounds, never direct transfer or stock edits."""
    allow_tanker: bool | None = None
    allow_community: bool | None = None
    municipal_cap_l_per_household: int | None = Field(default=None, ge=0, le=1000)
    max_tanker_price_paisa_per_l: int | None = Field(default=None, ge=0, le=100)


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
                    pending_json TEXT, review_id TEXT, feedback TEXT NOT NULL DEFAULT '',
                    paused INTEGER NOT NULL DEFAULT 0, override_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    review_id TEXT NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL,
                    result_json TEXT NOT NULL, UNIQUE(run_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL,
                    day INTEGER NOT NULL, kind TEXT NOT NULL, payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS days (
                    run_id TEXT NOT NULL, day INTEGER NOT NULL, plan_id TEXT NOT NULL,
                    result_json TEXT NOT NULL, PRIMARY KEY(run_id, day)
                );
                CREATE TABLE IF NOT EXISTS candidates (
                    review_id TEXT PRIMARY KEY, run_id TEXT NOT NULL,
                    day INTEGER NOT NULL, status TEXT NOT NULL,
                    candidate_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
            """)
            for table, column, definition in (
                    ("runs", "duration", "INTEGER"),
                    ("runs", "paused", "INTEGER NOT NULL DEFAULT 0"),
                    ("runs", "override_json", "TEXT NOT NULL DEFAULT '{}'"),
                    ("events", "created_at", "TEXT NOT NULL DEFAULT ''")):
                existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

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

    @staticmethod
    def _check_config(*, seed: int, scenario: str, arm: str, mode: str) -> None:
        if (not 0 <= seed < 2**31 or scenario not in SCENARIOS or arm not in (
                "E1", "E2", "E3", "E4", "E5") or mode not in ("mock", "live", "offline") or
                (arm in ("E1", "E2")) != (mode == "offline")):
            raise RunError("Invalid run configuration")

    def create(self, *, seed: int = 42, scenario: str = "moderate",
               arm: str = "E5", mode: str = "mock", duration: int | None = None) -> dict:
        self._check_duration(duration)
        self._check_config(seed=seed, scenario=scenario, arm=arm, mode=mode)
        run_id = uuid4().hex
        city = generate_snapshot(seed, COUNTS).model_copy(update={"run_id": run_id})
        environment = Environment(city, defaults(), scenario)
        state = environment.initial()
        with self.connect() as db:
            db.execute("INSERT INTO runs(id,seed,scenario,arm,mode,day,state_json,status,duration) "
                       "VALUES(?,?,?,?,?,?,?,?,?)",
                       (run_id, seed, scenario, arm, mode, 0, encode(asdict(state)), "ready", duration))
            self._event(db, run_id, 0, "run_created", {"arm": arm, "mode": mode,
                                                         "scenario": scenario, "seed": seed, "duration": duration})
        return self.get(run_id)

    @staticmethod
    def _check_duration(duration: int | None):
        if duration is not None and (type(duration) is not int or duration < 1 or duration > 3650):
            raise RunError("Choose a duration of 1 to 3650 days")

    def archive(self) -> list[dict]:
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id AS run_id, seed, scenario, arm, mode, day, status, duration "
                "FROM runs ORDER BY rowid DESC")]

    def trends(self, run_id: str) -> list[dict]:
        with self.connect() as db:
            self._row(db, run_id)
            return [{"day": row["day"], "metrics": json.loads(row["metrics"] or "{}")}
                    for row in db.execute(
                        "SELECT day, json_extract(result_json, '$.metrics') AS metrics "
                        "FROM days WHERE run_id=? ORDER BY day", (run_id,))]

    def get(self, run_id: str) -> dict:
        with self.connect() as db:
            row = self._row(db, run_id)
            return {"run_id": run_id, "seed": row["seed"], "scenario": row["scenario"],
                    "arm": row["arm"], "mode": row["mode"], "day": row["day"],
                    "state": json.loads(row["state_json"]), "status": row["status"],
                    "paused": bool(row["paused"]), "duration": row["duration"],
                    "supervisor_changes": json.loads(row["override_json"]),
                    "pending": json.loads(row["pending_json"]) if row["pending_json"] else None,
                    "review_id": row["review_id"], "feedback": row["feedback"]}

    def snapshot(self, run_id: str) -> dict:
        with self.connect() as db:
            row = self._row(db, run_id)
            environment = self._environment(row)
            state = self._state(row)
            current = db.execute("SELECT result_json FROM days WHERE run_id=? AND day=?",
                                 (run_id, row["day"])).fetchone()
            latest = json.loads(current[0]) if current else None
            stock = dict(state.stocks)
            receipts: dict[str, dict[str, int]] = {home.id: {} for home in environment.city.households}
            if latest:
                for transfer in latest["transfers"]:
                    if transfer["destination"] in receipts:
                        received = transfer["litres"] - transfer["loss_l"]
                        by_source = receipts[transfer["destination"]]
                        by_source[transfer["source"]] = by_source.get(transfer["source"], 0) + received
            household_state = []
            for home in environment.city.households:
                outcome = latest["households"][home.id] if latest else None
                demand = home.occupants * home.essential_l_per_person
                satisfaction = ("not_run" if outcome is None else "satisfied"
                                if outcome["unmet_l"] == 0 else "unmet"
                                if outcome["consumed_l"] == 0 else "partial")
                household_state.append({"id": home.id, "zone": home.zone,
                                        "essential_demand_l": demand,
                                        "current_stock_l": stock[home.id],
                                        "satisfaction": satisfaction,
                                        "outcome": outcome,
                                        "received_by_source_l": receipts[home.id]})
            zones = {}
            for zone in ("E-9", "F-11", "I-8"):
                members = [item for item in household_state if item["zone"] == zone]
                zones[zone] = {"households": len(members),
                               "essential_demand_l": sum(item["essential_demand_l"]
                                                         for item in members),
                               "consumed_l": sum(item["outcome"]["consumed_l"]
                                                 for item in members) if latest else None,
                               "unmet_l": sum(item["outcome"]["unmet_l"]
                                              for item in members) if latest else None,
                               "expenditure_paisa": sum(item["outcome"]["spent_paisa"]
                                                        for item in members) if latest else None}
            return {"run_id": run_id, "seed": row["seed"],
                    "scenario": row["scenario"], "arm": row["arm"], "mode": row["mode"],
                    "dataset": environment.city.dataset, "data_status": "synthetic",
                    "day": state.day, "state_version": state.day,
                    "status": row["status"], "paused": bool(row["paused"]), "duration": row["duration"],
                    "review_id": row["review_id"],
                    "households": [home.model_dump() for home in environment.city.households],
                    "sources": [{**source.model_dump(), "current_stock_l": stock[source.id],
                                 "site": list(environment.depots[source.id])
                                 if source.kind == "tanker" else
                                 ([-72, -32] if source.kind == "municipal" else
                                  ([-90, -16] if source.id == "C1" else [90, -16]))}
                                for source in environment.settings.sources],
                    "stocks": stock, "household_state": household_state,
                    "zones": zones, "metrics": latest.get("metrics") if latest else None,
                    "latest": latest}

    def candidates(self, run_id: str) -> list[dict]:
        with self.connect() as db:
            self._row(db, run_id)
            return [{"review_id": row["review_id"], "day": row["day"],
                     "status": row["status"], "created_at": row["created_at"],
                     "candidate": json.loads(row["candidate_json"])}
                    for row in db.execute("SELECT * FROM candidates WHERE run_id=? "
                                          "ORDER BY rowid", (run_id,))]

    def decisions(self, run_id: str) -> list[dict]:
        with self.connect() as db:
            self._row(db, run_id)
            return [{"review_id": row["review_id"], "action": row["action"],
                     "reason": row["reason"], "result": json.loads(row["result_json"])}
                    for row in db.execute("SELECT * FROM decisions WHERE run_id=? "
                                          "ORDER BY id", (run_id,))]

    def events(self, run_id: str, after: int = 0) -> list[dict]:
        with self.connect() as db:
            self._row(db, run_id)
            return [{"sequence": row["sequence"], "day": row["day"],
                     "state_version": row["day"], "run_id": run_id,
                     "timestamp": row["created_at"] or None,
                     "kind": row["kind"], "payload": json.loads(row["payload_json"])}
                    for row in db.execute("SELECT * FROM events WHERE run_id=? AND sequence>? "
                                          "ORDER BY sequence", (run_id, after))]

    def _event(self, db, run_id, day, kind, payload):
        db.execute("INSERT INTO events(run_id,day,kind,payload_json,created_at) VALUES(?,?,?,?,?)",
                   (run_id, day, kind, encode(payload), datetime.now(timezone.utc).isoformat()))

    def _reserve(self, run_id: str) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._row(db, run_id)
            if row["duration"] is not None and row["day"] >= row["duration"]:
                raise RunError("Run duration reached")
            if (row["pending_json"] or row["paused"] or
                    row["status"] not in ("ready", "needs_revision", "failed")):
                raise RunError("Run is not ready for a new day")
            db.execute("UPDATE runs SET status='running' WHERE id=?", (run_id,))
            self._event(db, run_id, row["day"], "work_started",
                        {"arm": row["arm"], "mode": row["mode"],
                         "target_day": row["day"] + 1})
        return self.get(run_id)

    def start(self, run_id: str) -> dict:
        """Atomically reserve a day before a background proposal begins."""
        return self._reserve(run_id)

    def pause(self, run_id: str) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._row(db, run_id)
            if row["status"] == "stopped":
                raise RunError("Run has been reset")
            db.execute("UPDATE runs SET paused=1 WHERE id=?", (run_id,))
            self._event(db, run_id, row["day"], "run_paused", {})
        return self.get(run_id)

    def resume(self, run_id: str) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._row(db, run_id)
            if row["status"] == "stopped":
                raise RunError("Run has been reset")
            db.execute("UPDATE runs SET paused=0 WHERE id=?", (run_id,))
            self._event(db, run_id, row["day"], "run_resumed", {})
        return self.get(run_id)

    def reset(self, run_id: str, *, seed: int | None = None,
              scenario: str | None = None, arm: str | None = None,
              mode: str | None = None, duration: int | None = None) -> dict:
        self._check_duration(duration)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._row(db, run_id)
            if row["status"] == "stopped":
                raise RunError("Run has already been reset")
            config = {"seed": row["seed"] if seed is None else seed,
                      "scenario": row["scenario"] if scenario is None else scenario,
                      "arm": row["arm"] if arm is None else arm,
                      "mode": row["mode"] if mode is None else mode}
            self._check_config(**config)
            db.execute("UPDATE runs SET status='stopped',pending_json=NULL,review_id=NULL "
                       "WHERE id=?", (run_id,))
            self._event(db, run_id, row["day"], "run_stopped", {})
        return self.create(**config, duration=duration if duration is not None else row["duration"])

    def _progress(self, run_id: str, day: int, kind: str, payload: dict) -> None:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._row(db, run_id)
            if row["status"] == "stopped" or row["day"] != day:
                raise RunError("Run changed during proposal")
            stage = {"agent_call": "negotiating", "role_message": "negotiating",
                     "policy_negotiated": "optimizing", "plan_validated": "validating"}.get(kind)
            if stage:
                db.execute("UPDATE runs SET status=? WHERE id=?", (stage, run_id))
            self._event(db, run_id, day, kind, payload)

    @staticmethod
    def _baseline_candidate(environment: Environment, state: State, arm: str) -> dict:
        selected = fixed_rules if arm == "E1" else traditional_abm
        policy_day = selected(environment, state)
        fingerprint = state_hash(state)
        moves = policy_day.day.transfers
        plan = Plan(plan_id=plan_id(environment.city.run_id, state.day, moves, fingerprint),
                    run_id=environment.city.run_id, expected_day=state.day,
                    expected_state_hash=fingerprint, transfers=moves,
                    solver_status="RULES")
        review = validate(environment, state, plan)
        return {"arm": arm, "provider_mode": "offline", "status": "pending_review"
                if review.feasible else "failed", "error": review.reason,
                "messages": [], "calls": [], "requests_used": 0,
                "completion_tokens": 0, "revisions": 0,
                "policy": {"rule": "fixed_75_l" if arm == "E1" else "traditional_abm_v1"},
                "plan": plan.model_dump(), "solver": {"status": "RULES"},
                "review": {"feasible": review.feasible, "reason": review.reason,
                           "projected_day": review.projected.state.day if review.projected else None,
                           "balance_residual_l": review.projected.system.residual()
                           if review.projected else None},
                "critic": None, "prior_outcome": None,
                "policy_attempted": policy_day.attempted,
                "policy_skipped": policy_day.skipped}

    def propose(self, run_id: str, *, max_requests: int = 10,
                max_revisions: int = 2, reserved: bool = False) -> dict:
        if not reserved:
            self._reserve(run_id)
        with self.connect() as db:
            row = self._row(db, run_id)
            if row["pending_json"] or row["status"] not in (
                    "running", "negotiating", "optimizing", "validating"):
                raise RunError("Run is not ready for a proposal")
            environment, state = self._environment(row), self._state(row)
            fingerprint, feedback = state_hash(state), row["feedback"]
            arm, mode = row["arm"], row["mode"]
            supervisor_changes = json.loads(row["override_json"])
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
                    "source_closing_l": {key: observed["ledger"][key]["closing"]
                                         for key in environment.sources},
                    "metrics": {key: observed.get("metrics", {}).get(key)
                                for key in ("unmet_fraction", "affordability_fraction",
                                            "access_gini", "tanker_efficiency")},
                }
        def progress(kind: str, payload: dict) -> None:
            self._progress(run_id, state.day, kind, payload)

        try:
            if arm in ("E1", "E2"):
                result = self._baseline_candidate(environment, state, arm)
                progress("policy_negotiated", result["policy"])
                progress("plan_validated", {"plan_id": result["plan"]["plan_id"],
                                            "review": result["review"]})
            else:
                provider = MockProvider() if mode == "mock" else GroqProvider()
                result = prepare(environment, state, provider, arm=arm,
                                 max_requests=max_requests, max_revisions=max_revisions,
                                 feedback=feedback, prior_outcome=prior_outcome,
                                 supervisor_changes=supervisor_changes,
                                 on_event=progress)
            if result.get("plan") and (result.get("review") or {}).get("feasible"):
                projected = validate(environment, state, Plan.model_validate(result["plan"])).projected
                if projected:
                    result["projected_metrics"] = asdict(measure(environment, projected))
        except Exception as error:
            with self.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                current = self._row(db, run_id)
                if current["status"] != "stopped":
                    db.execute("UPDATE runs SET status='failed' WHERE id=?", (run_id,))
                    self._event(db, run_id, state.day, "work_failed",
                                {"error_type": type(error).__name__})
            raise
        candidate = {"workflow": result, "plan": result.get("plan"),
                     "expected_day": state.day, "expected_state_hash": fingerprint}
        review_id = sha256((uuid4().hex + encode(candidate)).encode()).hexdigest()[:24]
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = self._row(db, run_id)
            if (current["pending_json"] or current["status"] not in (
                    "running", "negotiating", "optimizing", "validating") or
                    state_hash(self._state(current)) != fingerprint):
                raise RunError("State changed during proposal")
            db.execute("UPDATE runs SET pending_json=?,review_id=?,status=?,feedback='' WHERE id=?",
                       (encode(candidate), review_id, result["status"], run_id))
            db.execute("INSERT INTO candidates(review_id,run_id,day,status,candidate_json,created_at)"
                       " VALUES(?,?,?,?,?,?)", (review_id, run_id, state.day, result["status"],
                       encode(candidate), datetime.now(timezone.utc).isoformat()))
            self._event(db, run_id, state.day, "candidate_reviewed",
                        {"review_id": review_id, "plan_id": result["plan"]["plan_id"]
                         if result.get("plan") else None, "status": result["status"],
                         "mode": mode, "requests_used": result["requests_used"]})
        return self.get(run_id)

    def finish(self, run_id: str, *, max_requests: int = 10,
               max_revisions: int = 2) -> None:
        """Background entry: failure is recorded, never silently retried or mocked."""
        try:
            self.propose(run_id, max_requests=max_requests,
                         max_revisions=max_revisions, reserved=True)
        except Exception:
            return

    def decide(self, run_id: str, *, review_id: str, plan_id: str,
               expected_state_version: int, idempotency_key: str,
               action: str, reason: str = "", changes: dict | None = None) -> dict:
        try:
            bounded = SupervisorChanges.model_validate(changes or {}).model_dump(
                exclude_none=True)
        except ValueError as error:
            raise RunError("Invalid supervisor policy changes") from error
        if (action not in ("approve", "reject", "modify") or
                not idempotency_key or len(idempotency_key) > 128 or
                len(reason) > 500 or (action != "approve" and len(reason.strip()) < 3)
                or (action != "modify" and bounded)):
            raise RunError("Invalid supervisor decision")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT * FROM decisions WHERE run_id=? AND idempotency_key=?",
                                  (run_id, idempotency_key)).fetchone()
            if previous:
                prior_result = json.loads(previous["result_json"])
                if (previous["review_id"] != review_id or previous["action"] != action
                        or previous["reason"] != reason or prior_result["plan_id"] != plan_id
                        or prior_result["expected_state_version"] != expected_state_version
                        or prior_result.get("changes", {}) != bounded):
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
                          "changes": {},
                          "state_version": day.state.day, "status": "committed",
                          "event_sequence": None}
                db.execute("INSERT INTO days(run_id,day,plan_id,result_json) VALUES(?,?,?,?)",
                           (run_id, day.state.day, plan_id, encode({
                               "state": asdict(day.state), "calendar": asdict(day.calendar),
                               "metrics": asdict(measure(environment, day)),
                               "solver_status": plan_data["solver_status"],
                               "review_id": review_id, "mode": row["mode"],
                               "system": asdict(day.system),
                               "ledger": {k: asdict(v) for k, v in day.ledger.items()},
                               "households": {k: asdict(v) for k, v in day.households.items()},
                               "transfers": [m.model_dump() for m in day.transfers],
                               "revenue_paisa": day.revenue_paisa,
                               "operating_cost_paisa": day.operating_cost_paisa,
                               "tanker_routes": day.tanker_routes})))
                db.execute("UPDATE runs SET day=?,state_json=?,status='ready',"
                           "pending_json=NULL,review_id=NULL,override_json='{}' WHERE id=?",
                           (day.state.day, encode(asdict(day.state)), run_id))
                db.execute("UPDATE candidates SET status='approved' WHERE review_id=?",
                           (review_id,))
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
                          "changes": bounded,
                          "state_version": row["day"], "status": "needs_revision"}
                if row["arm"] in ("E1", "E2") and bounded:
                    raise RunError("Offline baseline rules cannot be modified")
                overrides = {**json.loads(row["override_json"]), **bounded}
                db.execute("UPDATE runs SET status='needs_revision',pending_json=NULL,"
                           "review_id=NULL,feedback=?,override_json=? WHERE id=?",
                           (reason.strip(), encode(overrides), run_id))
                db.execute("UPDATE candidates SET status=? WHERE review_id=?",
                           (action, review_id))
                self._event(db, run_id, row["day"], "plan_" + action,
                            {"plan_id": plan_id, "review_id": review_id,
                             "reason": reason.strip(), "changes": bounded})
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
