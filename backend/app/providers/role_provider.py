"""Explicit Groq or mock role generation. No implicit provider fallback."""

from dataclasses import dataclass
import json
import os
import re
import socket
from time import perf_counter
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.agents.contracts import Role, SCHEMAS

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-20b"
MAX_COMPLETION_TOKENS = 1200
BACKEND_FIELDS = {"schema_version", "run_id", "context_id", "state_version", "day", "role"}


def groq_schema(role: Role) -> dict:
    """Reduce Pydantic's schema to Groq's strict JSON Schema subset."""
    def clean(node):
        if isinstance(node, list):
            return [clean(item) for item in node]
        if not isinstance(node, dict):
            return node
        kept = {key: clean(value) for key, value in node.items()
                if key not in {"title", "default", "pattern", "minimum", "maximum",
                               "minLength", "maxLength", "minItems", "maxItems"}}
        if "const" in kept:
            kept["enum"] = [kept.pop("const")]
        if "prefixItems" in kept:
            kept["items"] = kept.pop("prefixItems")[0]
        if kept.get("type") == "object":
            kept["additionalProperties"] = False
            kept["required"] = list(kept.get("properties", {}))
        return kept
    schema = clean(SCHEMAS[role].model_json_schema())
    schema["properties"] = {key: value for key, value in schema["properties"].items()
                            if key not in BACKEND_FIELDS}
    schema["required"] = list(schema["properties"])
    return schema


@dataclass(frozen=True)
class ProviderResult:
    content: str
    provider: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: float
    actual_cost_usd: float | None
    request_id: str | None = None


class ProviderFailure(Exception):
    """A public error code; never carries credentials or raw HTTP bodies."""

    def __init__(self, code: str, http_status: int | None = None,
                 safe_message: str | None = None):
        super().__init__(code)
        self.code = code
        self.http_status = http_status
        self.safe_message = safe_message


def sanitized_error_message(error: HTTPError) -> str | None:
    """Keep a short provider explanation without logging a response body or key."""
    try:
        payload = json.loads(error.read(4096))
        message = payload.get("error", {}).get("message")
        if not isinstance(message, str):
            return None
        message = re.sub(r"gsk_[A-Za-z0-9_-]+", "[redacted]", message)
        message = re.sub(r"org_[A-Za-z0-9_-]+", "[organization]", message)
        message = re.sub(r"Bearer\s+\S+", "Bearer [redacted]", message,
                         flags=re.IGNORECASE)
        message = message.split("Need more tokens?")[0].strip()
        return message[:240]
    except (ValueError, TypeError, AttributeError):
        return None


class RoleProvider(Protocol):
    mode: str

    def generate(self, role: Role, messages: list[dict[str, str]]) -> ProviderResult: ...


class GroqProvider:
    mode = "live"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 timeout_seconds: float = 45, opener=urlopen):
        self.api_key = api_key if api_key is not None else os.getenv("GROQ_API_KEY", "")
        self.model = model or os.getenv("GROQ_MODEL") or DEFAULT_MODEL
        self.timeout_seconds = timeout_seconds
        self.opener = opener

    def generate(self, role: Role, messages: list[dict[str, str]]) -> ProviderResult:
        if not self.api_key:
            raise ProviderFailure("missing_free_plan_key")
        body = json.dumps({
            "model": self.model, "messages": messages,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": f"{role}_proposal_v1", "strict": True,
                "schema": groq_schema(role)}},
            "reasoning_format": "hidden", "temperature": 0.2,
            "reasoning_effort": "low",
            "max_completion_tokens": MAX_COMPLETION_TOKENS,
            "stream": False,
        }).encode("utf-8")
        request = Request(GROQ_CHAT_URL, body, method="POST", headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "UrbanWaterIntelligence/0.1",
        })
        started = perf_counter()
        try:
            with self.opener(request, timeout=self.timeout_seconds) as response:
                raw = response.read(256_001)
        except HTTPError as error:
            safe_message = sanitized_error_message(error)
            if error.code == 429:
                raise ProviderFailure("http_429_rate_limited", 429, safe_message) from None
            if error.code == 401:
                raise ProviderFailure("http_401_unauthorized", 401, safe_message) from None
            if error.code == 403:
                raise ProviderFailure("http_403_forbidden", 403, safe_message) from None
            raise ProviderFailure(f"http_{error.code}", error.code, safe_message) from None
        except (TimeoutError, socket.timeout):
            raise ProviderFailure("request_timeout") from None
        except URLError as error:
            code = "request_timeout" if isinstance(error.reason, TimeoutError) else "network_error"
            raise ProviderFailure(code) from None
        if len(raw) > 256_000:
            raise ProviderFailure("response_too_large")
        try:
            payload = json.loads(raw)
            content = payload["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise ValueError
            usage = payload.get("usage") or {}
            prompt_tokens = usage.get("prompt_tokens")
            completion_tokens = usage.get("completion_tokens")
            if not all(value is None or type(value) is int and value >= 0
                       for value in (prompt_tokens, completion_tokens)):
                raise ValueError
            return ProviderResult(
                content, "groq", str(payload.get("model") or self.model),
                prompt_tokens, completion_tokens,
                round((perf_counter() - started) * 1000, 3), None,
                str(payload.get("id")) if payload.get("id") else None,
            )
        except (ValueError, TypeError, KeyError, IndexError):
            raise ProviderFailure("malformed_provider_response") from None


class MockProvider:
    """Deterministic fixture responses for offline tests; never called live."""

    mode = "mock"

    def generate(self, role: Role, messages: list[dict[str, str]]) -> ProviderResult:
        request = json.loads(messages[-1]["content"])
        context = request["context"]
        evidence = {entry["evidence_id"]: entry for entry in request["evidence"]}
        base = {"evidence_refs": tuple(evidence)}
        if role == "coordinator":
            output = {**base,
                "public_rationale": "Inspect verified group needs and operator capacity before allocation.",
                "household_task": "Summarize essential gaps and affordability by group.",
                "tanker_task": "Offer capacity-bounded trips in eligible zones.",
                "priority": "essential_access", "max_tanker_price_paisa_per_l": 20,
                "conflicts": [], "revision_requests": [],
            }
        elif role == "household":
            output = {**base,
                "public_rationale": "Group requests use unmet opening need and daily budgets.",
                "responds_to": request["prior_messages"][0]["message_id"],
                "requests": [
                    {"income_group": group["income_group"],
                     "essential_gap_l": group["essential_gap_l"],
                     "affordability_concern": group["income_group"] == "Lower"}
                    for group in evidence["population-v1"]["groups"]],
                "exception_household_ids": [],
            }
        elif role == "tanker":
            output = {**base,
                "public_rationale": "Offers respect opening stock, reserves, dispatch and vehicle slots.",
                "coordinator_message_id": request["prior_messages"][0]["message_id"],
                "household_message_id": request["prior_messages"][1]["message_id"],
                "offers": [
                    {"source_id": source["id"], "zone": source["zones"][0],
                     "available_l": source["max_offer_l"],
                     "slots": source["slots"],
                     "price_paisa_per_l": source["current_price_paisa_per_l"]}
                    for source in evidence["sources-v1"]["sources"]
                    if source["kind"] == "tanker"],
            }
        elif role == "government":
            output = {**base,
                "public_rationale": "Use a bounded public cap and protect essential access across groups.",
                "priority_groups": ["Lower", "Middle", "Higher"],
                "municipal_cap_l_per_household": 150,
                "safeguard": "Review affordability and essential shortage before approval.",
            }
        elif role == "community":
            source = next(item for item in evidence["sources-v1"]["sources"]
                          if item["kind"] == "community")
            output = {**base,
                "public_rationale": "Protect the configured reserve while offering available stored water.",
                "source_id": source["id"],
                "proposed_withdrawal_l": min(
                    source["withdrawal_limit_l"],
                    max(0, source["opening_l"] - source["reserve_l"])),
                "proposed_refill_l": 0,
                "protected_reserve_l": source["reserve_l"],
            }
        elif role == "fairness":
            metrics = evidence["metrics-v1"]["metrics"]
            output = {**base,
                "public_rationale": "Review independently projected shortage and affordability metrics.",
                "verdict": "revise" if metrics["unmet_l"] else "pass",
                "findings": [f"Projected unmet essential demand is {metrics['unmet_l']} litres."],
                "referenced_metric_ids": ["unmet_l", "affordability_fraction"],
            }
        else:
            raise ProviderFailure("role_not_executed_in_phase_5")
        return ProviderResult(json.dumps(output), "mock", "fixture-rules-v1", None, None, 0, 0.0)
