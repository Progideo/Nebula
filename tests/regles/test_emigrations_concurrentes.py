"""Lot J (NBL-D203 à NBL-D205) : robots de plusieurs joueurs, ou robots et populations, arrivés sur un même monde au
poids 5.

Carte de R8 (`test_robotron_cargaison`) : M0 robotisé de M (lié à N), N neutre et vide ; M émigre des robots de M0
vers N, J ou P déchargent des robots sur N, E ou P y déchargent des non-convertis. Chaque lot est accepté et se résout
seul (NBL-D70) ; le tour combiné levait `emigrations_robots_concurrentes_hors_tranche` ou
`emigration_robots_et_populations_hors_tranche` (NBL-D93, NBL-D140).
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import Action, Order
from tests.regles import test_attaques_concurrentes as attaques, test_robotron_cargaison as r8
from tests.regles.test_missionnaire_conversion import war
from tests.regles.test_robotron_attaque import attack
from tests.regles.test_tours_combines import restore_forged


def emigrate(ident, amount):
    return Order(ident, "M", Action.EMIGRATE_ROBOTS, "M0", "N", amount)


def neutral(landed=1, people=0):
    """N neutre et vide : FM (M) observe, FJ (J) porte `landed` robots, FP (P) porte `people` non-convertis."""
    fleets = [war("FM", "M", "N", 2), war("FJ", "J", "N", 2, 4)]
    if people:
        fleets.append(war("FP", "P", "N", 2, 4))
    return r8.setup(*fleets, robots=(("FJ", landed),), cargo=(("FP", people),) if people else (), N={"population": 0})


class ConcurrentRobotArrivalTests(unittest.TestCase):
    """NBL-D203 : conflit A4 des robots arrivés, puis les survivants comme une émigration seule."""

    def test_owned_world_is_resolved_since_q14(self):
        # Robots de M (renfort de M0) et de P (déchargeur déclaré) sur M0 : levé jusqu'au lot Q ; bloc C (Q14,
        # NBL-D234) : conflit A4, les robots de M0 comptés avec ceux de M (voir `tests/regles/test_lot_q_robots.py`).
        state = r8.setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                         robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        result = r8.finish(r8.unload_r("a", "M", "FM"), r8.unload_r("b", "P", "FP"), state=state)
        self.assertEqual(r8.owner_pop(result, "M0")[0], "M")


class SingleAttackForgeryTests(unittest.TestCase):
    """NBL-D205 (lacune relevée par la revue du lot I) : l'issue d'une attaque de robots seule est rejouée."""

    def test_single_attack_restores(self):
        lots = (("M", (attack("a", "M", "FM", 20),)),)
        self.assertIsNone(restore_forged(attaques.robotized(), lots, lambda r: r))
        # Monde humain : populations tuées retirées ; monde vidé : évènement retiré.
        human = (("M", (attaques.A4,)),)
        self.assertIsNone(restore_forged(attaques.human(), human, lambda r: r))
        emptied = (("M", (attack("a", "M", "FM", 10),)),)
        self.assertIsNone(restore_forged(attaques.robotized(), emptied, lambda r: r))


if __name__ == "__main__":
    unittest.main()
