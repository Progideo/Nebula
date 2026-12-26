"""Poids 14, conventions D14 pour une traversée directe."""

from dataclasses import dataclass, replace

from ._combat_turn import split_mixed_loss


@dataclass(frozen=True)
class BlackHolePassage:
    fleet: str
    entrance: str
    exit: str
    vc_lost: int
    vt_lost: int
    mp_lost: int
    people_lost: int = 0  # Populations et robots à bord (`complet/1`, NBL-D367).


def plan_black_hole_passage(game, turn, fleet, entrance, ordinary_ids, car, draw, people=0):
    """Prend une flotte non vide et la liste triée complète des mondes ordinaires.

    `people` (`complet/1`, NBL-D367) : populations et robots à bord, perdus au prorata des
    MP, comme sous un tir (NBL-D464)."""
    def pick(kind, bound, index=0):
        return draw((game, turn, "14", f"{kind}_trou_noir_d14", fleet.id, index), bound)

    destination = ordinary_ids[pick("sortie", len(ordinary_ids))]
    vc, vt = fleet.vc, fleet.vt
    losses = pick("nombre_pertes", vc + vt + 1)
    if losses == vc + vt:
        vc = vt = 0
    else:
        for index in range(losses):
            remaining_losses = losses - index
            if not vc:
                vt -= remaining_losses
                break
            if not vt:
                vc -= remaining_losses
                break
            # Un indice uniforme vise une coque parmi celles qui restent. Seul
            # le type de la coque compte, pas son rang à l'intérieur de ce type.
            if pick("coque_perdue", vc + vt, index) < vc:
                vc -= 1
            else:
                vt -= 1
    room = vc + vt * car
    excess = max(0, fleet.cargo_mp + people - room)
    lost_mp, lost_people = split_mixed_loss(excess, (fleet.cargo_mp, people)) if excess else (0, 0)
    kept, mp = people - lost_people, fleet.cargo_mp - lost_mp
    passage = BlackHolePassage(fleet.id, entrance, destination, fleet.vc - vc, fleet.vt - vt, fleet.cargo_mp - mp,
                               people - kept)
    return passage, replace(fleet, world=destination, vc=vc, vt=vt, cargo_mp=mp)
