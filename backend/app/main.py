"""Local Phase 1 API. Serve the compiled client if built before startup."""

from pathlib import Path
import tomllib
from typing import Annotated

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app.simulation.city import Snapshot, generate_snapshot

HERE = Path(__file__).resolve().parent
DEFAULTS = tomllib.loads((HERE / "defaults.toml").read_text(encoding="utf-8"))
PREFIX = DEFAULTS["service"]["api_prefix"]
app = FastAPI(title="Urban Water Intelligence", docs_url=None, redoc_url=None)


class SnapshotQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=42, ge=0, le=2**31 - 1)


@app.get(f"{PREFIX}/health")
def health():
    return {"status": "ok", "provider": "offline"}


@app.get(f"{PREFIX}/snapshot")
def snapshot(options: Annotated[SnapshotQuery, Query()]) -> Snapshot:
    return generate_snapshot(options.seed, DEFAULTS["city"]["households_by_zone"])


dist = HERE.parents[1] / "frontend/dist"
if (dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=dist, html=True), name="city")
