"""Local, development-only research routes, entirely separate from /runs."""
from threading import Lock
from uuid import uuid4
import json
import os
from app.persistence.runs import ROOT

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.research.cases import run_cases, VERSION
from app.research.export import archive
from app.research.laboratory import Laboratory, LabError, ReviewRequest, encode, now
from app.research.matching import freeze, get_match
from app.research.protocol import Pilot, provenance

router = APIRouter(prefix="/lab")
_guard = Lock()
_lab = None


def lab():
    global _lab
    with _guard:
        if _lab is None:
            _lab = (Laboratory(ROOT / "experiments/outputs/browser-tests")
                    if os.getenv("UWI_BROWSER_TEST") == "1" else Laboratory())
        return _lab


@router.post("/estimate")
def estimate(cfg:Pilot):
    return cfg.workload()


@router.get("/pilots")
def pilots():
    return lab().list()


@router.post("/pilots",status_code=202)
def launch(cfg:Pilot):
    store = lab()
    bid = store.launch(cfg)
    try:
        store.start(bid)
    except LabError:
        if store.inspect(bid)["status"]!="queued":
            raise
    return {"id":bid}


@router.get("/pilots/{bid}")
def inspect(bid:str):
    return lab().inspect(bid)


@router.get("/pilots/{bid}/attempts/{position}")
def detail(bid:str,position:int):
    return lab().detail(bid,position)


@router.post("/pilots/{bid}/pause")
def pause(bid:str):
    lab().pause(bid)
    return {"id":bid}


@router.post("/pilots/{bid}/resume")
def resume(bid:str):
    lab().start(bid)
    return {"id":bid}


@router.post("/pilots/{bid}/review")
def review(bid:str,request:ReviewRequest):
    lab().decide(bid,request)
    return {"id":bid}


def evaluation(eid=None):
    with lab().connect() as db:
        if eid is not None:
            row=db.execute("SELECT result FROM evaluations WHERE id=?",(eid,)).fetchone()
        else:
            row=db.execute("SELECT result FROM evaluations ORDER BY created DESC LIMIT 1").fetchone()
        if not row:
            if eid is not None:
                raise LabError("Unknown evaluation")
            return None
        return json.loads(row[0])


def case_summary(result):
    if result is None:
        return None
    return {**result,"rows":[{k:v for k,v in r.items() if k!="raw"} for r in result["rows"]]}


@router.get("/cases")
def cases():
    return case_summary(evaluation())


@router.post("/cases")
def evaluate_cases():
    store=lab()
    if not store.lock.acquire(blocking=False):
        raise LabError("Pause the active pilot before evaluating fixtures")
    try:
        result=dict(id=uuid4().hex,created=now(),version=VERSION,
                    provenance=provenance(),rows=run_cases())
        with store.connect() as db:
            db.execute("INSERT INTO evaluations VALUES(?,?,?)",
                       (result["id"],result["created"],encode(result)))
        return case_summary(result)
    finally:
        store.lock.release()


@router.get("/cases/{eid}/{index}")
def case_detail(eid:str,index:int):
    rows=evaluation(eid)["rows"]
    if not 0<=index<len(rows):
        raise HTTPException(status_code=404,detail="Unknown fixture")
    return rows[index]


@router.post("/export/{kind}/{uid}")
def export(kind:str,uid:str):
    store=lab()
    if kind=="matches":
        path=archive(store.folder,match=get_match(store,uid))
    elif kind=="cases":
        path=archive(store.folder,cases=evaluation(uid))
    elif kind=="pilots":
        path=archive(store.folder,batch=store.inspect(uid,raw=True))
    else:
        raise LabError("Unknown archive type")
    return FileResponse(path,filename=path.name,media_type="application/zip")


@router.post("/matches")
def combine(ids: list[str]):
    return freeze(lab(), ids)


@router.get("/matches")
def comparisons():
    with lab().connect() as db:
        return [dict(row) for row in db.execute("SELECT id,created FROM matches ORDER BY created DESC")]


@router.get("/matches/{uid}")
def comparison(uid: str):
    return get_match(lab(), uid)
