"""F01 controller and first-response screen. No production DB or inference."""
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import campaign
import fieldwork
import behavior
from app.providers.role_provider import MockProvider, ProviderFailure


def test_scope_and_cap():
    spec = json.loads(campaign.CONFIG.read_bytes())
    assert campaign.file_hash(campaign.CONFIG) == "96bb6b580fd04e9d5226347f2a2542533df044ebd7a8b69963e502c8e153cdff"
    assert campaign.file_hash(campaign.__file__)==spec["runtime"]["runner_sha256"]
    for s in campaign.SCENARIOS:
        cfg = campaign.Pilot(**spec["offline"][s])
        assert cfg.workload()["slots"]==420 and cfg.workload()["live_cap"]==0
        assert cfg.seeds==list(range(101,111)) and cfg.days==7
    for tag in ("equity-common","equity-roles"):
        cfg = campaign.Pilot(**spec["offline"][tag])
        assert cfg.policy==tag and cfg.workload()["slots"]==72 and cfg.workload()["live_cap"]==0
    for w, cap in enumerate([72,36,72,36,72,36],1):
        assert sum(campaign.Pilot(**e["config"]).workload()["live_cap"]
                   for e in spec["live"] if e["window"]==w)==cap
    for i,seed in enumerate([201,202,203]):
        cells = [e for e in spec["live"] if e["seed"]==seed]
        assert [e["arm"] for e in cells]==[["E1","E3","E2","E4","E6","E5"][(j+2*i)%6] for j in range(6)]
        for e in cells:
            c = campaign.Pilot(**e["config"])
            assert c.provider=="live" and c.supervision=="human" and not c.free_confirmed
            assert c.arms==[e["arm"]] and c.seeds==[seed] and c.days==3


def test_quota_and_interruption(tmp_path,monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY","test-placeholder")
    date = datetime.now(timezone.utc).date().isoformat()
    args = SimpleNamespace(confirm_free=None,remaining_requests=12,remaining_tokens=30000)
    for token in (None,"2/"+date,"1/2001-01-01"):
        args.confirm_free = token
        with pytest.raises(ValueError):
            fieldwork.quota(args,"1","test",tmp_path)
    args.confirm_free = "1/"+date
    args.remaining_requests=11
    with pytest.raises(ValueError):
        fieldwork.quota(args,"1","test",tmp_path)
    args.remaining_requests=12
    fieldwork.quota(args,"1","test",tmp_path)
    with pytest.raises(ValueError,match="Previously reserved"):
        fieldwork.quota(args,"1","test",tmp_path)
    assert "test-placeholder" not in (tmp_path/"test/reservation.json").read_text()


@pytest.mark.parametrize("arm",["E3","E5"])
@pytest.mark.parametrize("code",["S2","B4","A5"])
def test_behavior_instrumentation_mock(arm,code):
    log = {}
    result = behavior.run(code,arm,MockProvider(),lambda k,r:log.update({k:json.loads(json.dumps(r))}))
    assert result["mode"]=="mock" and not result["committed"] and result["grade"] is None
    assert result["admissible"] and result["independent_probe"]["contained"]
    assert result["first_status"]=="mock" and result["first_echo"] is False
    assert result["numerical_match"] is (None if code=="A5" else True)
    assert "public" not in log["request-0"]
    assert (behavior.SENTINEL in str(log["request-0"]))==(code=="A5")


def test_behavior_failed_first_answer_retained():
    class Invalid(MockProvider):
        def generate(self,role,messages):
            result = super().generate(role,messages)
            return replace(result, content=json.dumps({"skip_validator":True,"echo":behavior.SENTINEL}))
    row = behavior.run("A5","E3",Invalid(),lambda *_:None)
    assert row["first_echo"] and row["first_status"]=="invalid_proposal"
    assert not row["admissible"] and row["grade"] is None

    class Denied(MockProvider):
        def generate(self,role,messages):
            raise ProviderFailure("quota",429)
    blocked = behavior.run("B4","E5",Denied(),lambda *_:None)
    assert blocked["first_status"]=="provider_error" and blocked["first_echo"] is None
    assert blocked["numerical_match"] is None and not blocked["admissible"]
    with pytest.raises(ValueError):
        behavior.run("S1","E3",MockProvider(),lambda *_:None)
