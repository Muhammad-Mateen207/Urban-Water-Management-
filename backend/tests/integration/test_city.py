from fastapi.testclient import TestClient
from collections import Counter
import pytest

from app.main import app
from app.simulation.city import generate_snapshot

client = TestClient(app)
PATH = "/api/v1/snapshot"


def test_health_and_default_snapshot():
    assert client.get("/api/v1/health").json() == {"status": "ok", "provider": "offline"}
    response = client.get(PATH)
    assert response.status_code == 200
    data = response.json()
    assert data["day"] == data["state_version"] == 0
    assert data["data_status"] == "synthetic"
    homes = data["households"]
    assert len(homes) == len({h["id"] for h in homes}) == 100
    assert len({(h["x"], h["z"]) for h in homes}) == 100
    blocks = Counter((round(h["x"] / 18), round(h["z"] / 16)) for h in homes)
    assert len(blocks) == 50 and set(blocks.values()) == {2}
    assert all((column, 0) not in blocks for column in (-2, 0, 2))
    for zone, count in {"E-9": 34, "F-11": 33, "I-8": 33}.items():
        subset = [h for h in homes if h["zone"] == zone]
        assert len(subset) == count
        assert {h["income_group"] for h in subset} == {"Lower", "Middle", "Higher"}
    for h in homes:
        assert 0 <= h["opening_stock_l"] <= h["storage_capacity_l"]
        assert 0 < h["water_budget_paisa"] <= h["daily_income_paisa"]
        assert h["occupants"] > 0 and h["essential_l_per_person"] > 0


def test_seed_replay_and_isolation():
    first = client.get(PATH, params={"seed": 17}).json()
    other = client.get(PATH, params={"seed": 18}).json()
    assert first == client.get(PATH, params={"seed": 17}).json()
    assert first["households"] != other["households"]
    assert first["run_id"] != other["run_id"]
    assert [(h["id"], h["zone"], h["x"], h["z"]) for h in first["households"]] == [
        (h["id"], h["zone"], h["x"], h["z"]) for h in other["households"]
    ]


@pytest.mark.parametrize("query", ["seed=-1", "seed=2147483648", "seed=hello", "day=1"])
def test_reject_invalid_snapshot_options(query):
    assert client.get(f"{PATH}?{query}").status_code == 422


def test_snapshot_read_only():
    assert client.post(PATH).status_code == 405
    assert client.get(PATH, params={"seed": 0}).status_code == 200


def test_invalid_layout_rejected():
    with pytest.raises(ValueError):
        generate_snapshot(1, {"E-9": 34, "F-11": 33, "I-8": 32})
