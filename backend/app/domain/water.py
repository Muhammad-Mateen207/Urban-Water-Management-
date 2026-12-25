"""Synthetic Phase 2 input parameters. Quantities are integer litres and paisa."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.simulation.city import Record, Zone, ZONES

Litres = Annotated[int, Field(ge=0)]
Positive = Annotated[int, Field(gt=0)]
Scenario = Literal["normal", "moderate", "severe", "price-shock", "storage", "combined"]


class Source(Record):
    id: str
    kind: Literal["municipal", "tanker", "community"]
    zones: tuple[Zone, ...]
    capacity: Positive
    opening: Litres
    reserve: Litres = 0
    refill_limit: Litres
    withdrawal_limit: Litres
    price: Litres
    vehicle_l: Litres = 0
    slots: Litres = 0
    max_roundtrip_units: Positive = 600
    operating_paisa_per_l: Litres = 0

    @model_validator(mode="after")
    def feasible(self):
        if self.reserve > self.opening or self.opening > self.capacity:
            raise ValueError("Require reserve <= opening <= capacity")
        if not self.zones or len(set(self.zones)) != len(self.zones):
            raise ValueError("Provide distinct service zones")
        if self.kind == "tanker" and not (self.vehicle_l and self.slots):
            raise ValueError("Tanker requires vehicle capacity and daily slots")
        return self


class Settings(Record):
    sources: tuple[Source, ...]
    external_offer_l: Litres = 18000
    pipe_limit_per_zone_l: Litres = 8000

    @model_validator(mode="after")
    def unique(self):
        ids = [s.id for s in self.sources]
        if len(set(ids)) != len(ids) or sum(s.kind == "municipal" for s in self.sources) != 1:
            raise ValueError("Require unique sources and one municipality")
        return self


def defaults():
    municipal = Source(id="M1", kind="municipal", zones=ZONES, capacity=60000,
                       opening=10000, refill_limit=30000, withdrawal_limit=24000, price=1)
    tankers = tuple(Source(id=f"V{i}", kind="tanker", zones=(zone,), capacity=4000,
                           opening=1500, refill_limit=4000, withdrawal_limit=4000,
                           price=8, vehicle_l=2000, slots=2, operating_paisa_per_l=3)
                    for i, zone in enumerate(ZONES, 1))
    tanks = tuple(Source(id=f"C{i}", kind="community", zones=zones, capacity=6000,
                         opening=2000, reserve=500, refill_limit=2000,
                         withdrawal_limit=2000, price=2)
                  for i, zones in enumerate((ZONES[:2], ZONES[1:]), 1))
    return Settings(sources=(municipal, *tankers, *tanks))


class Transfer(Record):
    source: str
    destination: str
    litres: Positive
    loss_l: Litres = 0
    slot: Positive | None = None

    @model_validator(mode="after")
    def check_loss(self):
        if self.loss_l > self.litres:
            raise ValueError("Transit loss exceeds dispatched water")
        return self
