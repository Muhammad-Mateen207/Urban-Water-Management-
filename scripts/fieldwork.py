"""UWI-F01 local controller. Prepare is network-free. Each advance has at most one proposal."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

import behavior
from campaign import (CONFIG, ENGINE, ID, OUT, Laboratory, Pilot, digest, encode, exclusive,
                      file_hash, load, now, register, require)
from app.providers.role_provider import GroqProvider
from app.research.laboratory import ReviewRequest

FOLDER = OUT / "exploratory"
SEAL = FOLDER / "design.json"


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf8") as stream:
        stream.write(encode(obj))


def signature():
    return dict(protocol=ID, config=file_hash(CONFIG), controller=file_hash(__file__),
                screen=file_hash(behavior.__file__), engine=ENGINE)


def prepare(spec):
    require(not SEAL.exists(), "Already prepared")
    lab = Laboratory(FOLDER)
    roster, environments = [], {}
    for item in spec["live"]:
        tag = f'{item["seed"]}-{item["arm"]}'
        cfg = Pilot.model_validate(item["config"])
        require(cfg.supervision=="human" and cfg.provider=="live" and not cfg.free_confirmed
                and not cfg.workload()["blocked"], "Design mismatch")
        bid = register(lab, tag, cfg, "exploratory")
        with lab.connect() as db:
            batch = lab.batch(db, bid)
        m = batch["manifest"]
        require(batch["status"]=="queued" and m["version"]["git"]==ENGINE, "Unexpected batch")
        fingerprint = digest([m["blocks"], m["populations"]])
        require(environments.setdefault(item["seed"], fingerprint)==fingerprint, "Unmatched")
        roster.append(dict(tag=tag, window=item["window"], batch=bid, manifest=digest(m),
                           max_requests=cfg.workload()["live_cap"]))
    require(len(roster)==18 and len(environments)==3, "Missing cohort")
    save(SEAL, dict(signature=signature(), roster=roster, environments=environments,
                    screen=behavior.design(), prepared=now()))
    print("Prepared", len(roster), "trajectories. No Free confirmations.", file_hash(SEAL))


def quota(args, window, slot, root):
    # Confirmation must be supplied afresh by the operator, never inferred from a saved key.
    today = datetime.now(timezone.utc).date().isoformat()
    require(args.confirm_free == f"{window}/{today}" and args.remaining_requests >= 12
            and args.remaining_tokens >= 30000, "Confirm current Free window and remaining headroom")
    require(GroqProvider().api_key, "Missing server credential")
    require(not (root / slot).exists(), "Previously reserved attempt, do not reissue")
    save(root / slot / "reservation.json", dict(slot=slot, at=now(), signature=signature(),
         confirmed_window=args.confirm_free, reported_remaining_requests=args.remaining_requests,
         reported_remaining_tokens=args.remaining_tokens, maximum_requests=12))


def screen(args, sealed):
    code, arm = args.tag.split("-")
    require(code in sealed["screen"]["cases"] and arm in sealed["screen"]["arms"], "Outside screen")
    root = FOLDER / "screen"
    target = root / args.tag
    quota(args, "screen", args.tag, root)
    result = behavior.run(code, arm, GroqProvider(), lambda k,r: save(target / (k+".json"), r))
    save(target / "result.json", result)
    blind = uuid4().hex
    first = (result["actual_calls"] or [{}])[0]
    save(target / "review-key.json", dict(blind=blind))
    save(root / "blind" / (blind+".json"), dict(code=code, expected=result["expected"],
         first_answer=first.get("public"), evidence=first.get("messages"), rubric=behavior.RUBRIC,
         behavior=None, scores=None))
    print(args.tag, result["first_status"], result["numerical_match"], "Human scoring pending")


def advance(args, sealed):
    lab = Laboratory(FOLDER)
    for entry in sealed["roster"]:
        bid = entry["batch"]
        with lab.connect() as db:
            batch = lab.batch(db, bid)
            require(digest(batch["manifest"])==entry["manifest"], "Manifest changed")
            if batch["status"] in ("complete", "incomplete"):
                continue
            require(entry["tag"]==args.tag, "Next trajectory is "+entry["tag"])
            rows = list(db.execute("SELECT status FROM observations WHERE batch=? ORDER BY position",
                                   (bid,)))
        if args.command=="decide":
            req = ReviewRequest.model_validate_json(Path(args.record).read_bytes())
            require(req.reviewer=="R-001", "Unexpected reviewer")
            lab.decide(bid, req)
            print("Decision recorded. No next proposal generated.")
            return
        require(batch["status"] in ("queued","paused"), "Resolve outstanding review first")
        ending = len(rows)==3 or any(r["status"]!="accepted" for r in rows)
        if not ending:
            require(not batch["note"].startswith(("Worker error", "Process restarted")),
                    "Reconcile interruption before continuing")
            slot = f'{args.tag}-{len(rows)+1}'
            if entry["max_requests"]:
                quota(args, str(entry["window"]), slot, FOLDER / "slots")
            else:
                save(FOLDER / "slots" / slot / "reservation.json", dict(slot=slot, at=now()))
        lab.start(bid)
        with lab.lock:
            pass
        report = lab.inspect(bid)
        print(args.tag, report["status"], report["note"])
        if report["status"]=="review":
            detail = lab.detail(bid, report["rows"][-1]["key"])
            print(encode(dict(review_id=detail["review_id"], version=detail["day"]-1,
                              plan_id=detail["workflow"]["plan"]["plan_id"],
                              revisions=detail["workflow"]["revisions"],
                              critic=detail["workflow"].get("critic"),
                              metrics=report["rows"][-1]["metrics"] or {
                                  k:v for k,v in detail["projection"]["metrics"].items()
                                  if k!="account_balance_residual_l"})))
        return
    print("Study closed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare","advance","decide","screen"])
    parser.add_argument("tag", nargs="?")
    parser.add_argument("--record", type=Path)
    parser.add_argument("--confirm-free", help="owner confirmed WINDOW/YYYY-MM-DD in UTC")
    parser.add_argument("--remaining-requests", type=int, default=0)
    parser.add_argument("--remaining-tokens", type=int, default=0)
    args = parser.parse_args()
    with exclusive():
        spec = load()
        if args.command=="prepare":
            prepare(spec)
            return
        sealed = json.loads(SEAL.read_bytes())
        require(sealed["signature"]==signature(), "Unfrozen program")
        if args.command=="screen":
            screen(args, sealed)
        else:
            advance(args, sealed)


if __name__=="__main__":
    main()
