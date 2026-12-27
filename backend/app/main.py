"""Local Phase 1 API. Serve the compiled client if built before startup."""

import asyncio
from pathlib import Path
import tomllib
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app.api.lab import router as lab_router, LabError
from app.simulation.city import Snapshot, generate_snapshot
from app.persistence.runs import RunError, RunStore, SupervisorChanges
from app.domain.water import defaults
from app.simulation.daily import SCENARIOS
from app.providers.role_provider import GroqProvider

HERE = Path(__file__).resolve().parent
DEFAULTS = tomllib.loads((HERE / "defaults.toml").read_text(encoding="utf-8"))
PREFIX = DEFAULTS["service"]["api_prefix"]
app = FastAPI(title="Urban Water Intelligence", docs_url=None, redoc_url=None)


@app.middleware("http")
async def local_origin_guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        expected = str(request.base_url).rstrip("/")
        if origin and origin != expected:
            return JSONResponse({"detail": "Cross-origin mutation denied"}, status_code=403)
    return await call_next(request)


class SnapshotQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=42, ge=0, le=2**31 - 1)


@app.get(f"{PREFIX}/health")
def health():
    return {"status": "ok", "provider": "offline"}


@app.get(f"{PREFIX}/snapshot")
def snapshot(options: Annotated[SnapshotQuery, Query()]) -> Snapshot:
    return generate_snapshot(options.seed, DEFAULTS["city"]["households_by_zone"])


class NewRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=42, ge=0, lt=2**31)
    scenario: str = "moderate"
    arm: str = "E5"
    mode: str = "mock"
    duration: int | None = Field(default=None, ge=1, le=3650)


class ResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int | None = Field(default=None, ge=0, lt=2**31)
    scenario: str | None = None
    arm: str | None = None
    mode: str | None = None
    duration: int | None = Field(default=None, ge=1, le=3650)


class ProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_requests: int = Field(default=10, ge=1, le=12)
    max_revisions: int = Field(default=2, ge=0, le=2)


class DecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_id: str
    plan_id: str
    expected_state_version: int = Field(ge=0)
    idempotency_key: str = Field(min_length=1, max_length=128)
    action: str
    reason: str = ""
    changes: SupervisorChanges | None = None


def run_store() -> RunStore:
    return RunStore()


def run_command(command):
    try:
        return command()
    except RunError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.get(f"{PREFIX}/config/capabilities")
def capabilities():
    provider = GroqProvider()
    return {"scenarios": SCENARIOS, "arms": ("E1", "E2", "E3", "E4", "E5"),
            "data_status": "synthetic", "provider_model": provider.model,
            "groq_key_available": bool(provider.api_key),
            "default_sources": [source.model_dump() for source in defaults().sources],
            "maximum_requests_per_day": 12, "maximum_revisions": 2}


@app.get(f"{PREFIX}/runs")
def list_runs():
    return run_store().archive()


@app.get(f"{PREFIX}/runs/{{run_id}}/trends")
def run_trends(run_id: str):
    return run_command(lambda: run_store().trends(run_id))


@app.post(f"{PREFIX}/runs")
def create_run(body: NewRun):
    return run_command(lambda: run_store().create(**body.model_dump()))


@app.get(f"{PREFIX}/runs/{{run_id}}")
def get_run(run_id: str):
    return run_command(lambda: run_store().get(run_id))


@app.get(f"{PREFIX}/runs/{{run_id}}/snapshot")
def get_run_snapshot(run_id: str):
    return run_command(lambda: run_store().snapshot(run_id))


@app.get(f"{PREFIX}/runs/{{run_id}}/candidates")
def get_candidates(run_id: str):
    return run_command(lambda: run_store().candidates(run_id))


@app.get(f"{PREFIX}/runs/{{run_id}}/decisions")
def get_decisions(run_id: str):
    return run_command(lambda: run_store().decisions(run_id))


@app.post(f"{PREFIX}/runs/{{run_id}}/proposals")
def propose_run(run_id: str, body: ProposalRequest):
    return run_command(lambda: run_store().propose(run_id, **body.model_dump()))


@app.post(f"{PREFIX}/runs/{{run_id}}/step", status_code=202)
def step_run(run_id: str, body: ProposalRequest, background_tasks: BackgroundTasks):
    store = run_store()
    started = run_command(lambda: store.start(run_id))
    background_tasks.add_task(store.finish, run_id, **body.model_dump())
    return started


@app.post(f"{PREFIX}/runs/{{run_id}}/pause")
def pause_run(run_id: str):
    return run_command(lambda: run_store().pause(run_id))


@app.post(f"{PREFIX}/runs/{{run_id}}/resume")
def resume_run(run_id: str):
    return run_command(lambda: run_store().resume(run_id))


@app.post(f"{PREFIX}/runs/{{run_id}}/reset")
def reset_run(run_id: str, body: ResetRequest):
    return run_command(lambda: run_store().reset(run_id, **body.model_dump()))


@app.post(f"{PREFIX}/runs/{{run_id}}/decisions")
def decide_run(run_id: str, body: DecisionRequest):
    return run_command(lambda: run_store().decide(run_id, **body.model_dump()))


@app.get(f"{PREFIX}/runs/{{run_id}}/days/{{day}}")
def get_day(run_id: str, day: int):
    return run_command(lambda: run_store().day(run_id, day))


@app.get(f"{PREFIX}/runs/{{run_id}}/events")
def get_events(run_id: str, after: int = Query(default=0, ge=0)):
    return run_command(lambda: run_store().events(run_id, after))


@app.websocket(f"{PREFIX}/runs/{{run_id}}/events/ws")
async def events_socket(socket: WebSocket, run_id: str, after: int = 0):
    origin = socket.headers.get("origin")
    expected = f"http://{socket.headers.get('host', '')}"
    if origin and origin != expected:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        store = run_store()
        store.get(run_id)
        cursor = max(0, after)
        while True:
            for event in store.events(run_id, cursor):
                await socket.send_json(event)
                cursor = event["sequence"]
            try:
                message = await asyncio.wait_for(socket.receive(), timeout=0.5)
                if message["type"] == "websocket.disconnect":
                    return
            except TimeoutError:
                pass
    except WebSocketDisconnect:
        return
    except RunError:
        await socket.close()


@app.exception_handler(LabError)
async def lab_error(request: Request, exc: LabError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


app.include_router(lab_router, prefix=PREFIX)


dist = HERE.parents[1] / "frontend/dist"
if (dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=dist, html=True), name="city")
