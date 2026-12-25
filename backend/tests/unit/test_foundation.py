"""Check the committed configuration without loading environment credentials."""

from pathlib import Path
import tomllib

BACKEND = Path(__file__).resolve().parents[2]
DEFAULTS = tomllib.loads((BACKEND / "app/defaults.toml").read_text(encoding="utf-8"))


def test_offline_local_defaults():
    assert DEFAULTS["service"] == {
        "host": "127.0.0.1",
        "port": 8000,
        "api_prefix": "/api/v1",
    }
    operation = DEFAULTS["operation"]
    assert operation["provider"] == "offline"
    assert operation["paid_api_budget"] == 0
    assert operation["live_approval"] == "human"
    assert operation["max_revision_rounds"] == 2
    assert 8 <= operation["max_daily_requests"] <= 12


def test_synthetic_city_defaults():
    city = DEFAULTS["city"]
    assert city["data_status"] == "synthetic"
    assert city["days_per_tick"] == 1
    assert city["households_by_zone"] == {
        "Lyari": 34, "Orangi": 33, "Gulshan-e-Iqbal": 33,
    }
    assert sum(city["households_by_zone"].values()) == 100
    assert city["tanker_operators"] == 3
    assert city["community_tanks"] == 2
    assert city["municipal_systems"] == 1


def test_example_has_only_empty_provider_placeholders():
    lines = (BACKEND.parent / ".env.example").read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if line and not line.startswith("#")] == [
        "GROQ_API_KEY=",
        "GROQ_MODEL=",
    ]
