"""Robots de plusieurs joueurs, ou robots et populations, arrivent sur le même monde au même tour (NBL-D203 à
NBL-D205)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import Action, Order
from tests.regles import test_attaques_concurrentes as attaques, test_robotron_cargaison as robotron_cargaison
from tests.regles.test_missionnaire_conversion import war
from tests.regles.test_robotron_attaque import attack
from tests.regles.test_ordres_de_plusieurs_joueurs import restore_forged


def emigrate(ident, amount):
    return Order(ident, "M", Action.EMIGRATE_ROBOTS, "M0", "N", amount)


def neutral(landed=1, people=0):
    """N neutre et vide : FM (M) observe, FJ (J) porte `landed` robots, FP (P) porte `people` non-convertis."""
    fleets = [war("FM", "M", "N", 2), war("FJ", "J", "N", 2, 4)]
    if people:
        fleets.append(war("FP", "P", "N", 2, 4))
    return robotron_cargaison.setup(*fleets, robots=(("FJ", landed),), cargo=(("FP", people),) if people else (), N={"population": 0})


class ConcurrentRobotArrivalTests(unittest.TestCase):
    """Conflit A4 des robots arrivés, puis les survivants comme une émigration seule (NBL-D203)."""

    def test_robots_landing_on_an_owned_world(self):
        # Robots de M (renfort de M0) et de P (déchargeur déclaré) sur M0 : les robots de M0 comptent
        # avec ceux de M (NBL-D234, voir `test_robots_cas_rares`).
        state = robotron_cargaison.setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                         robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        result = robotron_cargaison.finish(robotron_cargaison.unload_r("a", "M", "FM"), robotron_cargaison.unload_r("b", "P", "FP"), state=state)
        self.assertEqual(robotron_cargaison.owner_pop(result, "M0")[0], "M")


class SingleAttackForgeryTests(unittest.TestCase):
    """L'issue d'une attaque de robots seule est rejouée (NBL-D205)."""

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
