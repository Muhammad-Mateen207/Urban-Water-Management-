"""Read-only synthetic initialization. See data/provenance/city-v1.md."""

from random import Random
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Zone = Literal["E-9", "F-11", "I-8"]
ZONES: tuple[Zone, ...] = ("E-9", "F-11", "I-8")


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Household(Record):
    id: str = Field(pattern=r"^HH-\d{3}$")
    zone: Zone
    x: float
    z: float
    occupants: int = Field(gt=0)
    income_group: Literal["Lower", "Middle", "Higher"]
    daily_income_paisa: int = Field(gt=0)
    water_budget_paisa: int = Field(ge=0)
    essential_l_per_person: int = Field(gt=0)
    storage_capacity_l: int = Field(gt=0)
    opening_stock_l: int = Field(ge=0)

    @model_validator(mode="after")
    def check_limits(self):
        if self.opening_stock_l > self.storage_capacity_l or self.water_budget_paisa > self.daily_income_paisa:
            raise ValueError("Opening stock or budget exceeds its limit")
        return self


class Snapshot(Record):
    run_id: str
    seed: int
    day: Literal[0] = 0
    state_version: Literal[0] = 0
    dataset: Literal["city-v1"] = "city-v1"
    data_status: Literal["synthetic"] = "synthetic"
    households: tuple[Household, ...] = Field(min_length=100, max_length=100)


def lots():
    # Block centres form a stepped shoreline. Each lot has a street-facing edge.
    rows = [(-2, 2), (-3, 3), (-4, 3), (-4, 4), (-3, 4), (-3, 3), (-2, 3)]
    return [
        (18 * col + side * 3.6, 16 * (row + int(row >= 0 and col in (-2, 0, 2))) + side * 3.0)
        for row, (west, east) in enumerate(rows, start=-3)
        for col in range(west, east + 1)
        for side in (-1, 1)
    ]


def generate_snapshot(seed: int, counts: dict[str, int]) -> Snapshot:
    if set(counts) != set(ZONES) or sum(counts.values()) != 100 or min(counts.values()) < 3:
        raise ValueError("Each zone needs at least three lots and the total must be 100")
    sites = sorted(lots(), key=lambda p: p[0] * 0.72 + p[1])
    west = counts["F-11"]
    north = sites[:west]
    rest = sorted(sites[west:], key=lambda p: p[0] - 0.6 * p[1])
    south = counts["E-9"]
    grouped = (rest[:south], north, rest[south:])
    homes = []
    for zone, positions in zip(ZONES, grouped, strict=True):
        tiers = [i % 3 for i in range(len(positions))]
        Random(f"city-v1/{seed}/{zone}").shuffle(tiers)
        for (x, z), tier in zip(positions, tiers, strict=True):
            uid = f"HH-{len(homes) + 1:03d}"
            rng = Random(f"city-v1/{seed}/{uid}")
            income = rng.randrange(1000 << tier, 2000 << tier)
            capacity = rng.choice((300, 500, 750, 1000))
            homes.append(Household(
                id=uid, zone=zone, x=x, z=z, occupants=rng.randint(2, 8),
                income_group=("Lower", "Middle", "Higher")[tier],
                daily_income_paisa=income * 100,
                water_budget_paisa=income * rng.randint(3, 8),
                essential_l_per_person=50, storage_capacity_l=capacity,
                opening_stock_l=rng.randint(0, capacity),
            ))
    return Snapshot(run_id=f"city-v1-{seed}-{'-'.join(str(counts[z]) for z in ZONES)}",
                    seed=seed, households=tuple(homes))
