"""Un duel entre flottes dans un tour entier : pertes, ripostes et ce que chacun en apprend."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet, TotalFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.turn_records import Mode
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK


STATE = etat(
    "duel", 4, "r02", COMPLETE_PROFILE, 10,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 1, att=4, defence=2),
     ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 2, att=2, defence=1)),
    (World("N", ("A0",), (3, 4), None, 0, 0, 0, 0, 0, 0),
     World("A0", ("N",), (2, 4), "A", 10, 10, 1, 2, 0, 0)),
    (Fleet("FA", "A", "N", 18, 0, 0), Fleet("FB", "B", "N", 4, 13, 12)),
)
INTEL_N = WorldIntel("N", 3, ("A0",), None, WorldDetails(None, 0, 0, 0, 0, 0, 0, 0))
INTEL_A0 = WorldIntel("A0", 3, ("N",), (2, 4), WorldDetails("A", 10, 10, 1, 2, 0, 0, 0))
A = Knowledge("duel", "A", 3, 3, (INTEL_N, INTEL_A0), (OwnFleet("FA", "N", 18, 0, 0),))
B = Knowledge("duel", "B", 3, 3, (INTEL_N, WorldIntel("A0")), (OwnFleet("FB", "N", 4, 13, 12),))
SEEN_B = (DetailedFleet("FB", "B", "N", 4, 13),)
SEEN_A = (TotalFleet("FA", "A", "N", 18),)
FIRE_A = Order("z-tir-A", "A", Action.FIRE, "FA", "FB")
FIRE_B = Order("a-tir-B", "B", Action.FIRE, "FB", "FA")
IF_A = replace(FIRE_A, action=Action.CONDITIONAL_FIRE)
IF_B = replace(FIRE_B, action=Action.CONDITIONAL_FIRE)
MOVE_B = Order("b-fuite", "B", Action.MOVE, "FB", "A0")


def resolve(orders, state=STATE):
    draw = Mock(side_effect=AssertionError("le duel ne consomme pas de tirage"))
    result = resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
    draw.assert_not_called()
    return result


def counts(frame):
    return tuple((fleet.vc, fleet.vt, fleet.cargo_mp) for fleet in frame.fleets)


class CombatTour(unittest.TestCase):
    def test_duel_r02_coefficients_attestes_effets_simultanes_et_trace(self):
        result = resolve((FIRE_A, FIRE_B))
        self.assertEqual(CATALOGUE[Action.FIRE].historical, "F_f * F_g")
        self.assertEqual(CATALOGUE[Action.CONDITIONAL_FIRE].historical, "F_f ? F_g")
        self.assertEqual(counts(result.phase("11")), ((18, 0, 0), (4, 13, 12)))
        self.assertEqual(counts(result.phase("14")), ((11, 0, 0), (0, 2, 4)))
        self.assertEqual(result, resolve((FIRE_B, FIRE_A)))
        self.assertEqual(result.draws, ())
        self.assertEqual({(o.id, o.phase, o.applied) for o in result.outcomes},
                         {(FIRE_A.id, "14", True), (FIRE_B.id, "14", True)})
        losses = [(e.kind, e.subject, e.amount) for e in result.events if e.kind.startswith("perte_")]
        self.assertCountEqual(losses, (
            ("perte_vc_combat", "FA", 7), ("perte_vc_combat", "FB", 4),
            ("perte_vt_combat", "FB", 11), ("perte_mp_combat", "FB", 8),
        ))
        self.assertTrue(all(f.peaceful for f in result.final.fleets))
        self.assertEqual(result.final.worlds, resolve(()).final.worlds)
        self.assertEqual(result.scores, resolve(()).scores)

    def test_tir_direct_sans_feu_automatique_et_riposte_conditionnelle(self):
        one = resolve((FIRE_A,))
        self.assertEqual(counts(one.final), ((18, 0, 0), (0, 2, 4)))
        both = resolve((FIRE_A, IF_B))
        self.assertEqual(counts(both.final), ((11, 0, 0), (0, 2, 4)))
        none = resolve((IF_A, IF_B))
        self.assertEqual(counts(none.final), ((18, 0, 0), (4, 13, 12)))
        self.assertTrue(all(not o.applied and o.reason == "condition_non_remplie" for o in none.outcomes))
        self.assertFalse(any(e.kind == "tir_flotte" for e in none.events))

    def test_riposte_par_joueur_sur_autre_flotte_sans_cascade(self):
        state = avec(STATE, fleets=(*STATE.fleets,
                        Fleet("FA1", "A", "N", 5, 0, 0), Fleet("FB1", "B", "N", 5, 0, 0),
                        Fleet("FA2", "A", "N", 5, 0, 0), Fleet("FB2", "B", "N", 5, 0, 0)))
        reply = Order("a-riposte-B", "B", Action.CONDITIONAL_FIRE, "FB1", "FA1")
        cascade = Order("b-pas-de-cascade", "A", Action.CONDITIONAL_FIRE, "FA2", "FB2")
        r = resolve((reply, FIRE_A, cascade), state)
        self.assertEqual({o.id for o in r.outcomes if o.applied}, {FIRE_A.id, reply.id})
        acts = {e.subject for e in r.events if e.kind == "tir_flotte"}
        self.assertEqual(acts, {"FA", "FB1"})
        self.assertEqual(r, resolve((cascade, FIRE_A, reply), state))


    def test_technologies_et_mauvaises_cibles_ne_sont_pas_inventees(self):
        for attributes in ({"att": 0}, {"defence": 11}, {"att": True}):
            invalid = avec(STATE, players=(replace(STATE.players[0], **attributes), STATE.players[1]))
            with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
                resolve((FIRE_A,), invalid)
        for order in (replace(FIRE_A, target="FA"), replace(FIRE_A, target="cible-absente"),
                      replace(FIRE_A, subject="FB")):
            with self.assertRaisesRegex(InvalidTurn, "tir_flottes_ou_orbite_invalide"):
                resolve((order,))
        far = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="A0")))
        with self.assertRaisesRegex(InvalidTurn, "tir_flottes_ou_orbite_invalide"):
            resolve((FIRE_A,), far)


    def test_relecture_sqlite_et_rejeu_de_l_instantane_avec_att_def(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "r02.sqlite"
            now = H - TICK
            clock = lambda: now
            reports = (rapport(A, SEEN_B), rapport(B, SEEN_A))
            with DurableGame.create(path, {"a": "A", "b": "B"}, reports, clock=clock,
                                    mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                self.assertEqual(game.submit("a", 4, (FIRE_A,)).receipt.order_count, 1)
                self.assertEqual(game.submit("b", 4, (IF_B,)).receipt.order_count, 1)
                now = H
                batch = game.close(4)
                game.prepare_draws(4, {})
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(batch, game.close(4))
                game.resolve(4)
                game.publish(4)
                seen = (game.report("a"), game.report("b"))
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual((game.report("a"), game.report("b")), seen)
        self.assertEqual((seen[0].knowledge.own_fleets[0].vc,
                          seen[1].knowledge.own_fleets[0].vt,
                          seen[1].knowledge.own_fleets[0].cargo_mp), (11, 2, 4))


if __name__ == "__main__":
    unittest.main()
