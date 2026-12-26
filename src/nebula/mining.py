"""Extraction et ancienneté du propriétaire, avec l'avance des MEVA CM (T09z-e)."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MineResult:
    capacity: int
    possession_turns: Optional[int]
    extracted: int


def settle_ordinary_mine(capacity: int, possession_turns: Optional[int], available_workers: int, *,
                         gifted: bool = False, neutral: bool = False, extracts: bool = False) -> MineResult:
    """Décompte pur R02 III.1.6 et A5, sur une main-d'œuvre déjà déterminée.

    Le changement de propriétaire par capture ne passe pas par cette fonction.
    Le cadeau ordinaire ne transfère pas de crédit de possession ni de MEVA ;
    `extracts` (NBL-D386, `complet/1`) : le monde offert extrait ses MP au tour du cadeau.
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
        return MineResult(capacity, 0, min(capacity, available_workers) if extracts else 0)
    turns = possession_turns + 1
    new_capacity = min(10, capacity + (turns % 7 == 0))
    return MineResult(new_capacity, turns, min(new_capacity, available_workers))


def transfer_mine(capacity: int, possession_turns: int, advance_before: int, advance_after: int) -> tuple[int, int]:
    """NBL-D390 (`complet/1`) : capacité et avance restante d'un monde neutre, pris, offert ou devenu neutre ce tour.

    Le gain d'une MEVA CM est acquis au poids 12 : un point par multiple de 7 que l'avance du tour fait franchir au
    compteur lu à l'ouverture (`possession_turns`, 0 pour un monde neutre). Le compteur de possession repart ensuite de
    0. Le nouveau propriétaire garde l'avance si elle n'a encore fait franchir aucun multiple (R02 § VI.6.2 p. 34 :
    « seule la différence de compteur n'ayant pas encore servi »), sinon elle est perdue.
    """
    after = (possession_turns + advance_after) // 7
    gained = after - (possession_turns + advance_before) // 7
    return min(10, capacity + gained), 0 if after > possession_turns // 7 else advance_after


@dataclass(frozen=True)
class MevaMineResult:
    capacity: int
    possession_turns: Optional[int]  # None : capacité nulle, le compteur reste dans le registre.
    advance: int
    extracted: int


def settle_meva_mine(capacity: int, possession_turns: Optional[int], advance_before: int, advance_after: int,
                     available_workers: int, *, immediate: bool = False) -> MevaMineResult:
    """Mise au point d'un monde possédé dont le compteur a été avancé par des effets CM.

    R02 § VI.6.2 p. 34 : chaque VC CM avance de trois tours la prochaine
    augmentation. `advance_before` est l'avance à l'ouverture et
    `advance_after` celle qui sort du poids 12 du même tour.

    - Capacité positive (NBL-D37) : le compteur effectif vaut
      `possession_turns + avance`. La capacité augmente d'un point par
      multiple de 7 franchi pendant ce tour, jusqu'à 10.
    - Capacité nulle (R02, exemple M_55) : l'avance est le compteur. Il
      augmente d'un tour à chaque mise au point qui suit le tour de la MEVA.
      Au premier multiple de 7, la mine s'ouvre avec un compteur de
      possession 0 et une avance égale au compteur, ce qui garde le compteur
      effectif continu.

    `immediate` (NBL-D460, `complet/1`, code d'origine) : sur une capacité nulle, le tour de la MEVA compte déjà comme un
    tour de possession.

    L'extraction utilise la capacité actualisée, comme `settle_ordinary_mine`.
    """
    if type(capacity) is not int or not 0 <= capacity <= 10:
        raise ValueError("capacite_miniere_invalide")
    if type(available_workers) is not int or available_workers < 0:
        raise ValueError("main_d_oeuvre_miniere_invalide")
    if (type(advance_before) is not int or type(advance_after) is not int
            or not 0 <= advance_before <= advance_after or advance_after < 1):
        raise ValueError("avance_miniere_meva_invalide")
    if capacity:
        if type(possession_turns) is not int or possession_turns < 0:
            raise ValueError("compteur_mine_invalide")
        before = possession_turns + advance_before
        turns = possession_turns + 1
        after = turns + advance_after
    else:
        if possession_turns is not None or advance_before >= 7:
            raise ValueError("compteur_mine_invalide")
        # Le tour de la MEVA n'ajoute pas de tour de possession (M_55 : compteur 3 après 1 VC).
        before = advance_before
        after = advance_after + (1 if advance_before or immediate else 0)
        turns = None
    new_capacity = min(10, capacity + after // 7 - before // 7)
    if capacity:
        return MevaMineResult(new_capacity, turns, advance_after, min(new_capacity, available_workers))
    if not new_capacity:
        return MevaMineResult(0, None, after, 0)
    return MevaMineResult(new_capacity, 0, after, min(new_capacity, available_workers))
