from dataclasses import replace
from itertools import permutations
import unittest

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet, TotalFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre


STATE = etat(
    "tirs-cycle", 4, "r02", COMPLETE_PROFILE, 10,
    (ObservationResearchPlayer("A", "empereur", 1, 0, 3, 1),
     ObservationResearchPlayer("B", "antiquaire", 0, 0, 3, 1, att=2),
     ObservationResearchPlayer("C", "empereur", 0, 0, 3, 1, att=3, defence=2)),
    (World("N", ("S",), (0, 1), None, 0, 0, 0, 0, 0, 0),
     World("S", ("N",), (1, 1), None, 0, 0, 0, 0, 0, 0)),
    (Fleet("FA", "A", "N", 10, 0, 0), Fleet("FB", "B", "N", 12, 0, 0),
     Fleet("FC", "C", "N", 14, 0, 0)),
)
A_TO_B = Order("tour-a", "A", Action.FIRE, "FA", "FB")
B_TO_C = Order("tour-b", "B", Action.FIRE, "FB", "FC")
C_TO_A = Order("tour-c", "C", Action.FIRE, "FC", "FA")


def no_draw(*_):
    raise AssertionError("aucun tirage attendu")


def resolve(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


def own_report(viewer):
    own = next(f for f in STATE.fleets if f.owner == viewer)
    cls = DetailedFleet if viewer == "A" else TotalFleet
    visible = tuple(cls(f.id, f.owner, f.world, f.vc, 0) if viewer == "A"
                    else cls(f.id, f.owner, f.world, f.vc)
                    for f in STATE.fleets if f.owner != viewer)
    knowledge = Knowledge(STATE.game, viewer, STATE.turn - 1, 3,
                          (WorldIntel("N", 3, ("S",)), WorldIntel("S")),
                          (OwnFleet(own.id, own.world, own.vc, 0, 0),))
    return rapport(knowledge, visible)


def counts(frame):
    return tuple(f.vc for f in frame.fleets)


class CombatChainsTests(unittest.TestCase):
    def test_cycle_all_fires_use_initial_strength(self):
        # A attaque à 50%, B à 55%, C à 61%; C défend à 90%.
        # A enlève 5 VC à B, B en enlève 7 à C, C en enlève 9 à A.
        result = resolve(A_TO_B, B_TO_C, C_TO_A)
        self.assertEqual(counts(result.phase("13")), (10, 12, 14))
        self.assertEqual(counts(result.phase("14")), (1, 7, 7))
        self.assertEqual(result.final.fleets, result.phase("14").fleets)
        self.assertEqual({(o.id, o.phase, o.applied) for o in result.outcomes},
                         {(o.id, "14", True) for o in (A_TO_B, B_TO_C, C_TO_A)})
        self.assertCountEqual(
            [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == "perte_vc_combat"],
            [("FB", "B", "FA", 5), ("FC", "C", "FB", 7), ("FA", "A", "FC", 9)],
        )
        for batch in permutations((A_TO_B, B_TO_C, C_TO_A)):
            self.assertEqual(result, resolve(*batch))
        self.assertEqual(result.scores, resolve().scores)

    def test_chain_and_inactive_conditional(self):
        chain = resolve(A_TO_B, B_TO_C)
        self.assertEqual(counts(chain.final), (10, 7, 7))
        inactive = replace(C_TO_A, action=Action.CONDITIONAL_FIRE)
        result = resolve(A_TO_B, B_TO_C, inactive)
        self.assertEqual(result.final, chain.final)
        self.assertEqual(next(o for o in result.outcomes if o.id == inactive.id).reason, "condition_non_remplie")
        triggered = replace(C_TO_A, action=Action.CONDITIONAL_FIRE, target="FB")
        other = resolve(B_TO_C, triggered)
        self.assertEqual(counts(other.final), (10, 3, 7))

    def test_guards_on_concentration_destruction_and_movement(self):
        focused = replace(C_TO_A, target="FB")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, focused)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, replace(focused, action=Action.CONDITIONAL_FIRE))
        destroyed = avec(STATE, fleets=(replace(STATE.fleets[0], vc=9), *STATE.fleets[1:]))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, C_TO_A, state=destroyed)
        mover = Order("fuite", "B", Action.MOVE, "FB", "S")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, mover)
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            resolve(B_TO_C, mover)

    def test_existing_observation_profile_keeps_duels_only(self):
        old = replace(STATE, profile=COMPLETE_PROFILE)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, state=old)
        older, current = resolve(A_TO_B, state=old), resolve(A_TO_B)
        self.assertEqual(replace(current, profile=older.profile), older)
