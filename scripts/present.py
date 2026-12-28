"""Run an isolated, credential-free copy of the simulator. No study worker or network inference."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "experiments/outputs"
BACKUP = OUTPUT / "checkpoints/UWI-F01-before-phase9"
RECORD = "132d4aec92634ac7b16e63983224b56c"
COMPARISON = "51b4f57f14308c9815bc53aa51fba802582f530c54751d09126bfa14313434db"
sys.path.insert(0, str(ROOT/"backend"))


def source(relative, expected):
    path = BACKUP / relative
    with path.open("rb") as f:
        from hashlib import file_digest
        if file_digest(f, "sha256").hexdigest() != expected[relative]:
            raise ValueError("Changed archive. Reconcile the private checkpoint first.")
    return sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)


def seed_demo(store, lab):
    manifest = BACKUP / "checkpoint.json"
    if not manifest.exists():
        print("Private recordings absent. Offline simulation and local replay are available.")
        return
    if sha256(manifest.read_bytes()).hexdigest()!="4d300fbd9ce108a149d32fc1c70416181eff30cadba3779fbb8c8cf6f2717162":
        raise ValueError("Checkpoint index changed")
    expected = json.loads(manifest.read_bytes())["files"]
    with source("phase6-runs.sqlite", expected) as old, store.connect() as db:
        if not db.execute("SELECT 1 FROM runs WHERE id=?", (RECORD,)).fetchone():
            for table in ("runs","events","days","candidates","decisions"):
                key = "id" if table=="runs" else "run_id"
                for row in old.execute(f"SELECT * FROM {table} WHERE {key}=?", (RECORD,)):
                    db.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})", row)
    with source("lab-v1/pilot.sqlite", expected) as old, lab.connect() as db:
        row = old.execute("SELECT * FROM matches WHERE id=?", (COMPARISON,)).fetchone()
        if not row:
            raise ValueError("Feasibility comparison absent")
        db.execute("INSERT OR IGNORE INTO matches VALUES(?,?,?)", row)


def application(test=False):
    os.environ.pop("GROQ_API_KEY", None)
    os.environ["OPENBLAS_NUM_THREADS"]="1"
    from app import main
    from app.api import lab
    from app.persistence.runs import RunStore
    from app.research.laboratory import Laboratory
    from fastapi.responses import JSONResponse

    folder = OUTPUT/("phase9-tests" if test else "presentation")
    store = RunStore(folder/"city.sqlite")
    laboratory = Laboratory(folder/"lab")
    if not test:
        seed_demo(store, laboratory)
    # Redirect only persistence in this standalone process. Keep the frozen engine unchanged.
    main.run_store = lambda: store
    lab._lab = laboratory

    @main.app.middleware("http")
    async def protect_recording(request, call_next):
        if request.method!="GET" and request.url.path.startswith("/api/v1/runs/"+RECORD):
            return JSONResponse({"detail":"Read-only presentation recording."},status_code=409)
        return await call_next(request)

    return main.app


if __name__=="__main__":
    import uvicorn
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if not (ROOT/"frontend/dist/index.html").is_file():
        raise SystemExit("Build the client with npm.cmd --prefix frontend run build first.")
    uvicorn.run(application(args.test), host="127.0.0.1", port=8791 if args.test else 8090)
