"""Les tirages au sort d’un tour, fixés avant sa résolution : une graine, ou une liste de tirages."""

from dataclasses import dataclass
from typing import Union

from nebula.regles.result import DrawKey
from nebula.regles.turn_random import SEED_VERSION, joint_seed_value, valid_seed
from .turn_records import BatchRef, is_label


DRAW_VERSION = "tirage-injecte/1"


@dataclass(frozen=True)
class PlannedDraw:
    key: DrawKey
    bound: int
    value: int


@dataclass(frozen=True)
class DrawPlan:
    reference: BatchRef
    version: str
    entries: tuple[PlannedDraw, ...]

    def draw(self, key: DrawKey, bound: int) -> int:
        for entry in self.entries:
            if entry.key == key:
                if entry.bound != bound:
                    raise ValueError("borne_de_tirage_incompatible")
                return entry.value
        raise KeyError(key)


@dataclass(frozen=True)
class SeedPlan:
    reference: BatchRef
    version: str
    seed: str

    def draw(self, key: DrawKey, bound: int) -> int:
        if not valid_key(key, self.reference):
            raise KeyError(key)
        return joint_seed_value(self.seed, self.reference.digest, key, bound)


RandomPlan = Union[DrawPlan, SeedPlan]


def valid_key(key, reference: BatchRef) -> bool:
    return (type(key) is tuple and len(key) == 6
            and key[:2] == (reference.game, reference.turn)
            and is_label(key[0]) and type(key[1]) is int
            and all(is_label(part) for part in key[2:5])
            and type(key[5]) is int and key[5] >= 0)


def valid_plan(plan: RandomPlan, reference: BatchRef) -> bool:
    if type(plan) is SeedPlan:
        return plan.reference == reference and plan.version == SEED_VERSION and valid_seed(plan.seed)
    if plan.reference != reference or plan.version != DRAW_VERSION:
        return False
    keys = set()
    for entry in plan.entries:
        key = entry.key
        if not (valid_key(key, reference)
                and type(entry.bound) is int and type(entry.value) is int
                and 0 <= entry.value < entry.bound and key not in keys):
            return False
        keys.add(key)
    return plan.entries == tuple(sorted(plan.entries, key=lambda entry: entry.key))
