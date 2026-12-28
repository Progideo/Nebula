"""L'extraction de MP dans un tour entier."""

import unittest
from dataclasses import replace

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.regles.mining import MineResult, settle_ordinary_mine
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import Fleet, FrozenOrders, MiningWorld, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre


A0 = MiningWorld("A0", ("N",), (0, 0), "A", 20, 25, 0, 5, 2, 0, possession_turns=6)
N = World("N", ("A0", "B0"), (1, 0), None, 4, 4, 0, 9, 3, 0)
B0 = World("B0", ("N",), (2, 0), "B", 5, 5, 0, 0, 0, 0)
STATE = etat(
    "mine", 9, "r02-mines", COMPLETE_PROFILE, 25,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 1)),
    (A0, N, B0), (Fleet("FA", "A", "A0", 2, 0, 0),),
)
A = Knowledge(STATE.game, "A", 8, 3, (WorldIntel("A0", 8, ("N",)), WorldIntel("N")),
              (OwnFleet("FA", "A0", 2, 0, 0),))
B = Knowledge(STATE.game, "B", 8, 3, (WorldIntel("B0", 8, ("N",)), WorldIntel("N")), ())


def no_draw(*_):
    raise AssertionError("pas de tirage attendu")


def resolve(world=A0, orders=(), *, state=STATE, draw=no_draw):
    initial = avec(state, worlds=tuple(world if w.id == world.id else w for w in state.worlds))
    return resoudre(initial, FrozenOrders(initial.game, initial.turn, initial.revision, orders), draw)


def final_world(result, ident="A0"):
    return next(w for w in result.final.worlds if w.id == ident)


class MiningRulesTests(unittest.TestCase):
    def test_r02_two_workers_eight_mines_and_eight_industrial_workers(self):
        self.assertEqual(settle_ordinary_mine(8, 4, 2), MineResult(8, 5, 2))
        self.assertEqual(settle_ordinary_mine(5, 3, 11 - 8), MineResult(5, 4, 3))

    def test_possession_hits_seven_and_fourteen_and_never_exceeds_ten(self):
        for before, capacity, after in ((5, 2, 2), (6, 2, 3), (7, 3, 3),
                                        (12, 3, 3), (13, 3, 4), (14, 4, 4), (20, 10, 10)):
            with self.subTest(before=before):
                self.assertEqual(settle_ordinary_mine(capacity, before, 30), MineResult(after, before + 1, after))


class MondeOffertTests(unittest.TestCase):
    def test_une_mine_offerte_repart_de_zero_sans_gagner_son_septieme_tour(self):
        # Elle extrait au tour du cadeau, mais ce tour ne compte pas pour l'ancienneté (NBL-D386).
        self.assertEqual(settle_ordinary_mine(2, 6, 20), MineResult(3, 7, 3))
        self.assertEqual(settle_ordinary_mine(2, 6, 20, gifted=True), MineResult(2, 0, 2))


class MiningTurnTests(unittest.TestCase):
    def test_same_tour_threshold_adds_one_capacity_and_applies_new_yield(self):
        result = resolve()
        self.assertEqual(final_world(result), replace(A0, population=22, mp=8, mining_capacity=3,
                                                     possession_turns=7, active=0))
        self.assertEqual(tuple((e.kind, e.amount) for e in result.events),
                         (("augmentation_capacite_miniere", 1), ("croissance", 2), ("extraction_mp", 3)))
        self.assertEqual(result, resolve())
        self.assertEqual((final_world(result, "N").mp, final_world(result, "N").mining_capacity), (9, 3))


if __name__ == "__main__":
    unittest.main()
