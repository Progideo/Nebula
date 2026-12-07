"""Extraction et ancienneté du propriétaire, sans MEVA ni occupation implicite."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MineResult:
    capacity: int
    possession_turns: Optional[int]
    extracted: int


def settle_ordinary_mine(capacity: int, possession_turns: Optional[int], available_workers: int, *,
                         gifted: bool = False, neutral: bool = False) -> MineResult:
    """Décompte pur R02 III.1.6 et A5, sur une main-d'œuvre déjà déterminée.

    Le changement de propriétaire par capture ne passe pas par cette fonction.
    Le cadeau ordinaire ne transfère pas de crédit de possession ni de MEVA.
    """
    if type(capacity) is not int or not 0 <= capacity <= 10:
        raise ValueError("capacite_miniere_invalide")
    if type(available_workers) is not int or available_workers < 0:
        raise ValueError("main_d_oeuvre_miniere_invalide")
    if neutral and gifted:
        raise ValueError("cadeau_mine_neutre_invalide")
    if not capacity or neutral:
        if possession_turns is not None:
            raise ValueError("compteur_mine_invalide")
        return MineResult(capacity, None, 0)
    if type(possession_turns) is not int or possession_turns < 0:
        raise ValueError("compteur_mine_invalide")
    if gifted:
        return MineResult(capacity, 0, 0)
    turns = possession_turns + 1
    new_capacity = min(10, capacity + (turns % 7 == 0))
    return MineResult(new_capacity, turns, min(new_capacity, available_workers))
