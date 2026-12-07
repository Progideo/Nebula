"""Oracles T05 (R02 V.4, VIII.1, H99, décision A1)."""

from dataclasses import asdict, replace
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from nebula.coloniser import (
    Action, CATALOGUE, Fleet, FrozenOrders, InvalidTurn, Order, Player, PROBE_PROFILE,
    Snapshot, TRANSFER_PROFILE, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import (
    Knowledge, OwnFleet, TotalFleet, WorldDetails, WorldIntel, preview, project_report, validate,
)
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_turns import H, TICK


STATE = Snapshot(
    "transferts", 4, "t05", TRANSFER_PROFILE, 12,
    (Player("A", "empereur", 0, 1, 1, 1), Player("B", "antiquaire", 0, 1, 1, 1),
     Player("C", "antiquaire", 1, 1, 1, 1)),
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
FLEETS_A = (TotalFleet("FB", "B", "A0", 0), TotalFleet("FC", "C", "A0", 0))
FLEETS_B = (TotalFleet("FA", "A", "A0", 1), TotalFleet("FC", "C", "A0", 0))
DETAILS = WorldDetails("A", 4, 4, 1, 2, 0, 0, 0)


def view(player, vc):
    coords = (0, 0) if player == "A" else None
    return Knowledge("transferts", player, 3, 1,
                     (WorldIntel("A0", 3, ("X",), coords, DETAILS), WorldIntel("X")),
                     (OwnFleet(f"F{player}", "A0", vc, 0, 0),))


A, B, C = view("A", 1), view("B", 0), view("C", 0)


def resolve(orders, state=STATE):
    draw = Mock(side_effect=AssertionError("aucun aléa attendu"))
    result = resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
    draw.assert_not_called()
    return result


def stock(frame):
    return tuple((fleet.vc, fleet.vt) for fleet in frame.fleets)


class TransfertsT05(unittest.TestCase):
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
        fleets = replace(STATE, fleets=(replace(STATE.fleets[0], vc=3, vt=2),
                                        replace(STATE.fleets[1], vc=1, vt=1), STATE.fleets[2]))
        orders = (A_TO_B, B_TO_C, replace(A_TO_C, amount=2), A_VT_TO_B)
        result = resolve(orders, fleets)
        self.assertEqual(stock(result.phase("11")), ((0, 0), (1, 3), (3, 0)))
        self.assertEqual(sum(x.vc for x in result.final.fleets), 4)
        self.assertEqual(sum(x.vt for x in result.final.fleets), 3)
        self.assertTrue(all(o.applied for o in result.outcomes))
        for order in permutations(orders):
            self.assertEqual(result, resolve(order, fleets))

    def test_conflit_de_cumul_et_capacite_sont_refuses_sans_arbitrage_invente(self):
        fleets = replace(STATE, fleets=(replace(STATE.fleets[0], vc=2), *STATE.fleets[1:]))
        for orders in permutations((A_TO_B, replace(A_TO_C, amount=2))):
            with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert_flotte"):
                resolve(orders, fleets)
        cargo = replace(STATE, fleets=(replace(STATE.fleets[0], cargo_mp=1), *STATE.fleets[1:]))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            resolve((A_TO_B,), cargo)
        donor_with_vt = replace(cargo, fleets=(replace(cargo.fleets[0], vt=1), *cargo.fleets[1:]))
        result = resolve((A_TO_B,), donor_with_vt)
        self.assertEqual(result.final.fleets[0].cargo_mp, 1)
        self.assertEqual(result.final.fleets[1].cargo_mp, 0)

    def test_dernier_vc_sonde_est_deja_perdu_au_transfert(self):
        result = resolve((A_TO_B, PROBE))
        self.assertEqual(stock(result.phase("2")), ((0, 0), (0, 0), (0, 0)))
        self.assertEqual(stock(result.phase("11")), ((0, 0), (0, 0), (0, 0)))
        self.assertEqual([(line.id, line.applied, line.reason) for line in result.outcomes],
                         [(PROBE.id, True, None), (A_TO_B.id, False, "vc_insuffisants")])

    def test_apercu_planning_sans_stock_adverse_ni_identifiant_inconnu(self):
        self.assertTrue(validate(A, TRANSFER_PROFILE, (A_TO_B,), foreign_fleets=FLEETS_A).accepted)
        self.assertFalse(validate(A, TRANSFER_PROFILE, (A_TO_B,)).accepted)
        self.assertEqual(validate(A, TRANSFER_PROFILE, (A_TO_B,)),
                         validate(A, TRANSFER_PROFILE, (replace(A_TO_B, target="inconnu"),)))
        richer = (replace(FLEETS_A[0], total=999), FLEETS_A[1])
        estimate = preview(A, TRANSFER_PROFILE, (A_TO_B,), foreign_fleets=FLEETS_A)
        self.assertFalse(estimate.certain)
        self.assertEqual(estimate.conditional[0].order, A_TO_B.id)
        self.assertEqual(estimate, preview(A, TRANSFER_PROFILE, (A_TO_B,), foreign_fleets=richer))
        self.assertFalse(validate(B, TRANSFER_PROFILE, (B_TO_C,), foreign_fleets=FLEETS_B).accepted)

    def test_transferer_ne_change_ni_possession_ni_destination_et_debloque_un_saut(self):
        result = resolve((A_TO_B, MOVE_B))
        b = result.phase("11").fleets[1]
        self.assertEqual((b.owner, b.world, b.vc), ("B", "A0", 1))
        self.assertEqual(result.phase("14").fleets[1].world, "X")
        self.assertTrue(validate(B, TRANSFER_PROFILE, (MOVE_B,), foreign_fleets=FLEETS_B).accepted)
        self.assertFalse(validate(B, TRANSFER_PROFILE, (MOVE_B,)).accepted)
        for bad in (replace(A_TO_B, subject="FB"), replace(A_TO_B, target="FA"),
                    replace(A_TO_B, target="inconnu")):
            with self.assertRaisesRegex(InvalidTurn, "transfert_flottes_ou_orbite_invalide"):
                resolve((bad,))
        bad_orbit = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="X"),
                                           STATE.fleets[2]))
        with self.assertRaisesRegex(InvalidTurn, "transfert_flottes_ou_orbite_invalide"):
            resolve((A_TO_B,), bad_orbit)
        neutral = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], owner=None, peaceful=False),
                                         STATE.fleets[2]))
        with self.assertRaisesRegex(InvalidTurn, "transfert_flottes_ou_orbite_invalide"):
            resolve((A_TO_B,), neutral)

    def test_profils_anciens_interdisent_l_action_et_rendu_prive(self):
        old = replace(STATE, profile=PROBE_PROFILE)
        self.assertFalse(validate(A, PROBE_PROFILE, (A_TO_B,), foreign_fleets=FLEETS_A).accepted)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            resolve((A_TO_B,), old)
        result = resolve((A_TO_B,))
        projected_a, projected_b, projected_c = (project_report(result, data) for data in (A, B, C))
        self.assertEqual(tuple(o.id for o in projected_a.orders), (A_TO_B.id,))
        self.assertEqual(projected_b.knowledge.own_fleets, (OwnFleet("FB", "A0", 1, 0, 0),))
        self.assertNotIn(A_TO_B.id, str(asdict(projected_b)))
        self.assertFalse(projected_c.orders)

    def test_depot_et_reouverture_sqlite_lisent_le_rapport_autorise(self):
        reports = (PublishedReport(A, FLEETS_A), PublishedReport(B, FLEETS_B), PublishedReport(C))
        diff = GameTurns(MEMBERS, (PublishedReport(A), PublishedReport(B), PublishedReport(C)),
                         mode=Mode.AUTOMATED, clock=lambda: H - TICK)
        diff.open(STATE, H)
        self.assertIsNone(diff.submit("compte-a", 4, (A_TO_B,)).receipt)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t05.sqlite"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, MEMBERS, reports, mode=Mode.AUTOMATED, clock=clock) as game:
                game.open(STATE, H)
                self.assertEqual(game.submit("compte-a", 4, (A_TO_B,)).receipt.order_count, 1)
                self.assertEqual(game.submit("compte-b", 4, (MOVE_B,)).receipt.order_count, 1)
                now = H
                batch = game.close(4)
                game.prepare_draws(4, {})
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), batch)
                game.resolve(4)
                game.publish(4)
                self.assertEqual(game.report("compte-b").knowledge.own_fleets, (OwnFleet("FB", "X", 1, 0, 0),))
                self.assertFalse(game.report("compte-b").captures)


if __name__ == "__main__":
    unittest.main()
