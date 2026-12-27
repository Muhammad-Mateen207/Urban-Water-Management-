"""Frozen, synthetic pilot inputs. No formal-collection mode."""
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
import subprocess
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.agents.slice import PROMPT_VERSION
from app.domain.water import Scenario, defaults
from app.persistence.runs import COUNTS, ROOT
from app.providers.role_provider import GroqProvider
from app.simulation.city import generate_snapshot
from app.simulation.daily import Environment, events

ARMS = ("E1", "E2", "E3", "E4", "E5", "E6")
PROTOCOL = "pilot-v2"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Pilot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    arms: list[Literal["E1", "E2", "E3", "E4", "E5", "E6"]] = Field(min_length=1, max_length=6)
    scenarios: list[Scenario] = Field(min_length=1, max_length=6)
    seeds: list[int] = Field(min_length=1, max_length=30)
    days: int = Field(ge=1, le=30)
    provider: Literal["mock", "live"] = "mock"
    requests: int = Field(default=12, ge=1, le=12)
    revisions: int = Field(default=2, ge=0, le=2)
    work: float = Field(default=0.3, ge=0.01, le=5)
    seconds: int = Field(default=10, ge=1, le=60)
    policy: Literal["primary", "equity-common", "equity-roles"] = "primary"
    supervision: Literal["projection", "human"] = "projection"
    purpose: Literal["engineering", "feasibility"] = "engineering"
    free_confirmed: bool = False

    @model_validator(mode="after")
    def check(self):
        for values in (self.arms, self.scenarios, self.seeds):
            if len(set(values)) != len(values):
                raise ValueError("Duplicate block or arm")
        if not all(0 <= s < 2**31 for s in self.seeds):
            raise ValueError("Invalid seed")
        if self.purpose == "feasibility" and (
                self.policy != "primary" or self.work != 0.30 or self.seconds != 10
                or self.requests != 12 or self.revisions != 2):
            raise ValueError("Feasibility settings are frozen")
        return self

    def workload(self):
        blocks = len(self.scenarios) * len(self.seeds)
        ai = len(set(self.arms) & {"E3", "E4", "E5"})
        n = blocks * self.days
        attempts = n * ai * self.requests
        slots = n * len(self.arms)
        solves = n * (ai + ("E6" in self.arms) + self.revisions * ("E5" in self.arms))
        if self.policy != "primary":
            solves *= 2
        nominal = n * sum({"E3":1, "E4":6, "E5":6}.get(a,0) for a in self.arms)
        live = attempts if self.provider == "live" else 0
        return dict(blocks=blocks, runs=blocks * len(self.arms), slots=slots,
                    nominal=nominal, request_cap=attempts, live_cap=live, solves=solves,
                    solver_seconds=solves * self.seconds,
                    blocked=("Split pilots above 600 arm-days into smaller blocks" if slots > 600
                             else "Split live pilots above 100 requested calls" if live > 100
                             else None))


def provenance():
    try:
        git = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                      stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        git = None
    locks = {p: sha256((ROOT / p).read_bytes()).hexdigest()
             for p in ("backend/uv.lock", "frontend/package-lock.json")}
    files = sorted((ROOT / "backend/app").rglob("*.py"))
    source = digest({p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                     for p in files})
    return dict(protocol=PROTOCOL, git=git, source=source, locks=locks, dataset="city-v1",
                counts=COUNTS, prompt=PROMPT_VERSION, model=GroqProvider().model,
                solver=version("ortools"), solver_seed=1, workers=1,
                objective="essential litres, first half of need, then minimum paisa",
                inputs="synthetic", review="research-v2 / projection or explicit human / live always human",
                control="E6 · default Policy, zero inference", objectives_version="essential-half-cost-v1")


def block(scenario, seed, days):
    env = Environment(generate_snapshot(seed, COUNTS), defaults(), scenario)
    calendar = [asdict(events(seed, day, scenario, env.settings)) for day in range(1, days+1)]
    return env, dict(scenario=scenario, seed=seed, initial=env.context_id,
                     opening=digest(env.initial().stocks), calendar=calendar,
                     calendar_hash=digest(calendar))


def manifest(cfg):
    return dict(config=cfg.model_dump(), version=provenance(), workload=cfg.workload(),
                settings=defaults().model_dump(),
                populations={str(n):{h.id:h.model_dump(mode="json")
                                    for h in generate_snapshot(n,COUNTS).households} for n in cfg.seeds},
                blocks=[
                    block(s, n, cfg.days)[1] for s in cfg.scenarios for n in cfg.seeds])
