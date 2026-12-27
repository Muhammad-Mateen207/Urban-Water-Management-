"""Immutable within-protocol comparison of disjoint, terminal pilot trajectories."""
import json
from itertools import product

from app.research.analysis import compare
from app.research.laboratory import LabError, encode, now
from app.research.protocol import PROTOCOL, digest, Pilot


def freeze(store, ids):
    if not 2 <= len(ids) <= 100 or len(set(ids)) != len(ids):
        raise LabError("Select 2–100 distinct pilot IDs")
    common = None
    blocks, sources, observations = {}, {}, []
    trajectories = set()
    for bid in sorted(ids):
        batch = store.inspect(bid)
        frozen = batch["manifest"]
        cfg = frozen["config"]
        if batch["status"] not in ("complete", "incomplete"):
            raise LabError("Wait for a terminal batch before matching")
        if frozen["version"]["protocol"] != PROTOCOL:
            raise LabError("Legacy pilots remain available for separate inspection")
        conditions = {k:v for k,v in cfg.items()
                      if k not in ("scenarios", "seeds", "arms", "free_confirmed")}
        fingerprint = digest([conditions, frozen["version"], frozen["settings"]])
        if common is not None and fingerprint != common:
            raise LabError("Different protocol, provider, supervision, horizon, code or settings")
        common = fingerprint
        for block in frozen["blocks"]:
            key = (block["scenario"], block["seed"])
            if blocks.setdefault(key, block) != block:
                raise LabError("Mismatched initial state or calendar")
        for key in product(cfg["scenarios"], cfg["seeds"], cfg["arms"]):
            if key in trajectories:
                raise LabError("Duplicate scenario, seed and mode")
            trajectories.add(key)
        seen = set()
        for row in batch["rows"]:
            point = row["scenario"], row["seed"], row["arm"], row["day"]
            if point in seen:
                raise LabError("Duplicate observation")
            seen.add(point)
            observations.append({**row, "batch":bid})
        sources[bid] = dict(status=batch["status"], created=batch["created"],
                            config=cfg, rows_hash=digest(batch["rows"]),
                            manifest_hash=digest(frozen), actions=batch["actions"])
    axes = [sorted({key[i] for key in trajectories}) for i in range(3)]
    if len(axes[1]) > 30 or len(trajectories) != len(axes[0])*len(axes[1])*len(axes[2]):
        raise LabError("Select a full grid of scenario, seed and mode with at most 30 seeds")
    combined = Pilot(**conditions, scenarios=axes[0], seeds=axes[1], arms=axes[2])
    config = combined.model_dump()
    uid = digest([common, sources])
    result = dict(id=uid, created=now(), status="incomplete" if any(
        s["status"]=="incomplete" for s in sources.values()) else "complete",
        sources=sources, match_hash=common, rows=observations,
        manifest=dict(config=config, version=frozen["version"], settings=frozen["settings"],
                      blocks=list(blocks.values()), workload=combined.workload()),
        analysis=compare(config, observations))
    with store.connect() as db:
        db.execute("INSERT OR IGNORE INTO matches VALUES(?,?,?)", (uid,result["created"],encode(result)))
    return get_match(store, uid)


def get_match(store, uid):
    with store.connect() as db:
        row = db.execute("SELECT result FROM matches WHERE id=?", (uid,)).fetchone()
        if row is None:
            raise LabError("Unknown comparison")
        return json.loads(row[0])
