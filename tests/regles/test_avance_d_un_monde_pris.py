"""Un monde sans mine que des MEVA ont avancé vers sa première mine, puis pris par un autre joueur (NBL-D390)."""

import unittest
from dataclasses import replace

from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import Fleet, FrozenOrders, World
from tests.aides.parties import etat, joueur, resoudre, tirages

A = World("A", ("M",), (1, 1), "Ana", 20, 50, 10, 30, 0, 2, 3)
M = World("M", ("A",), (2, 1), "Bob", 5, 50, 0, 3, 0, 0, 0)
CONQUERANTE = Fleet("FA", "Ana", "M", 3, 0, 0, False)


def fin_de_tour(*flottes):
    """Le monde M et les avances en fin de tour, alors que Bob y avait 6 tours d'avance sur les 7 nécessaires."""
    state = etat("essai", 2, "r2", COMPLETE_PROFILE, 20, (joueur("Ana"), joueur("Bob")), (A, M), flottes)
    state = replace(state, exploration=replace(state.exploration, mining=(("M", "Bob", 6),)))
    result = resoudre(state, FrozenOrders("essai", 2, "r2", ()), tirages(1))
    return next(w for w in result.phases[-1].worlds if w.id == "M"), result.exploration.mining


class CapturedAdvanceTests(unittest.TestCase):
    def test_garder_le_monde_ouvre_la_mine(self):
        monde, avances = fin_de_tour()
        self.assertEqual((monde.owner, monde.mining_capacity, avances), ("Bob", 1, (("M", "Bob", 7),)))

    def test_le_preneur_garde_l_avance_mais_attend_un_tour(self):
        monde, avances = fin_de_tour(CONQUERANTE)
        self.assertEqual((monde.owner, monde.mining_capacity, avances), ("Ana", 0, (("M", "Ana", 6),)))


if __name__ == "__main__":
    unittest.main()
