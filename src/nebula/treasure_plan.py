"""Lecture d'un plan opérateur local, sans placement ni accès Web."""

import json
from pathlib import Path
from typing import Union

from .treasure_scores import SpecialTreasure
from .treasure_setup import (
    OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup, TreasureSetupError, validate_treasure_setup,
)


_INVALID = "plan_tresors_invalide"


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise TreasureSetupError(_INVALID)
    return result


def _non_json_constant(_):
    raise TreasureSetupError(_INVALID)


def _text(value):
    if type(value) is not str:
        raise TreasureSetupError(_INVALID)
    # JSON autorise des échappements que l'UTF-8 du rapport ne peut pas rendre.
    value.encode("utf-8", errors="strict")
    return value


def _spec(row):
    if type(row) is not dict:
        raise TreasureSetupError(_INVALID)
    if row.keys() == {"type", "id", "nom", "adjectif"} and row["type"] == "ordinaire":
        return OrdinaryTreasureSpec(_text(row["id"]), _text(row["nom"]), _text(row["adjectif"]))
    if row.keys() == {"type", "id", "special"} and row["type"] == "special":
        return SpecialTreasureSpec(_text(row["id"]), SpecialTreasure(_text(row["special"])))
    raise TreasureSetupError(_INVALID)


def load_treasure_plan(path: Union[Path, str]) -> TreasureSetup:
    """Charge le JSON fermé. Toute erreur publique omet le chemin et les données."""
    try:
        with Path(path).open(encoding="utf-8") as stream:
            data = json.load(stream, object_pairs_hook=_unique_fields, parse_constant=_non_json_constant)
        if (type(data) is not dict or data.keys() != {"version", "graine", "catalogue"}
                or type(data["catalogue"]) is not list):
            raise TreasureSetupError(_INVALID)
        plan = TreasureSetup(tuple(_spec(row) for row in data["catalogue"]),
                             data["graine"], data["version"])
        validate_treasure_setup(plan)
    except (OSError, TypeError, ValueError, RecursionError):
        raise TreasureSetupError(_INVALID) from None
    return plan
