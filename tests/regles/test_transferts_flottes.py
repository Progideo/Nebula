"""Passer des vaisseaux d'une flotte à une autre (R02 § V.4 et VIII.1)."""

from dataclasses import replace
from itertools import permutations
import unittest
from unittest.mock import Mock

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre


STATE = etat(
    "transferts", 4, "t05", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "empereur", 0, 1, 1, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 1, 1),
     ObservationResearchPlayer("C", "antiquaire", 1, 1, 1, 1)),
    (
        World("A0", ("X",), (0, 0), "A", 4, 4, 1, 2, 0, 0),
        World("X", ("A0",), (1, 0), None, 0, 10, 0, 0, 0, 0),
    ),
    (Fleet("FA", "A", "A0", 1, 0, 0), Fleet("FB", "B", "A0", 0, 0, 0),
     Fleet("FC", "C", "A0", 0, 0, 0)),
)
A_TO_B = Order("z-a-b", "A", Action.TRANSFER_VC, "FA", "FB", 1)
B_TO_C = Order("a-b-c", "B", Action.TRANSFER_VC, "FB", "FC", 1)
A_TO_C = Order("m-a-c", "A", Action.TRANSFER_VC, "FA", "FC", 1)
A_VT_TO_B = Order("a-vt", "A", Action.TRANSFER_VT, "FA", "FB", 2)
PROBE = Order("a-sonde", "A", Action.PROBE_VC, "FA", "X")
MOVE_B = Order("b-dep", "B", Action.MOVE, "FB", "X")
MEMBERS = {"compte-a": "A", "compte-b": "B", "compte-c": "C"}
DETAILS = WorldDetails("A", 4, 4, 1, 2, 0, 0, 0)


def view(player, vc):
    coords = (0, 0) if player == "A" else None
    return Knowledge("transferts", player, 3, 1,
                     (WorldIntel("A0", 3, ("X",), coords, DETAILS), WorldIntel("X")),
                     (OwnFleet(f"F{player}", "A0", vc, 0, 0),))


A, B, C = view("A", 1), view("B", 0), view("C", 0)


def resolve(orders, state=STATE):
    draw = Mock(side_effect=AssertionError("aucun aléa attendu"))
    result = resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
    draw.assert_not_called()
    return result


def stock(frame):
    return tuple((fleet.vc, fleet.vt) for fleet in frame.fleets)


class TransferTests(unittest.TestCase):
    def test_transfert_a_b_c_pas_de_retransfert_ni_de_priorite(self):
        self.assertEqual((CATALOGUE[Action.TRANSFER_VC].phase, CATALOGUE[Action.TRANSFER_VC].historical),
                         ("11", "F_f T x VC F_g"))
        self.assertEqual(CATALOGUE[Action.TRANSFER_VT].historical, "F_f T x VT F_g")
        result = resolve((A_TO_B, B_TO_C))
        self.assertEqual(stock(result.phase("5")), ((1, 0), (0, 0), (0, 0)))
        self.assertEqual(stock(result.phase("11")), ((0, 0), (1, 0), (0, 0)))
        self.assertEqual(stock(result.final), ((0, 0), (1, 0), (0, 0)))
        self.assertEqual([(line.id, line.applied, line.reason) for line in result.outcomes],
                         [(B_TO_C.id, False, "vc_insuffisants"), (A_TO_B.id, True, None)])
        self.assertEqual([(e.player, e.target, e.amount) for e in result.events if e.phase == "11"],
                         [("A", "FB", 1)])
        self.assertEqual(result, resolve((B_TO_C, A_TO_B)))
        self.assertEqual(result.draws, ())

    def test_cumuls_receveurs_et_donneurs_et_types_independants(self):
        fleets = avec(STATE, fleets=(replace(STATE.fleets[0], vc=3, vt=2),
                                        replace(STATE.fleets[1], vc=1, vt=1), STATE.fleets[2]))
        orders = (A_TO_B, B_TO_C, replace(A_TO_C, amount=2), A_VT_TO_B)
        result = resolve(orders, fleets)
        self.assertEqual(stock(result.phase("11")), ((0, 0), (1, 3), (3, 0)))
        self.assertEqual(sum(x.vc for x in result.final.fleets), 4)
        self.assertEqual(sum(x.vt for x in result.final.fleets), 3)
        self.assertTrue(all(o.applied for o in result.outcomes))
        for order in permutations(orders):
            self.assertEqual(result, resolve(order, fleets))

    def test_dernier_vc_sonde_est_deja_perdu_au_transfert(self):
        result = resolve((A_TO_B, PROBE))
        self.assertEqual(stock(result.phase("2")), ((0, 0), (0, 0), (0, 0)))
        self.assertEqual(stock(result.phase("11")), ((0, 0), (0, 0), (0, 0)))
        self.assertEqual([(line.id, line.applied, line.reason) for line in result.outcomes],
                         [(PROBE.id, True, None), (A_TO_B.id, False, "vc_insuffisants")])


if __name__ == "__main__":
    unittest.main()
