"""Embuscades à plusieurs, protections d'un monde qui embusquent, et trésor à bord d'une flotte embusquée (NBL-D242 à
NBL-D249)."""

import gc
from dataclasses import replace
import unittest

from nebula.regles import ambush_turn
from nebula.regles.duel import resolve_ambush_attack
from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles import (
    test_ambush_suppression_turn as suppression, test_protection_fire_turn as protection, test_robotron_combat as
    robotron_combat, test_trajets_croises as croises, test_treasure_route_turn as treasure,
)
from tests.regles.test_ambush_turn import ROUTE, STATE, run
from tests.regles.test_research_turn import record
from tests.regles.test_trajets_lancables import restore_forged


def tearDownModule():
    gc.collect()


def ambush_trail(result, subject):
    return [(e.kind, e.target, e.amount) for e in result.events if e.phase == "14" and e.subject == subject
            and (e.kind in ("saut_trajet", "embuscade") or e.kind.endswith("_embuscade"))]


class ConcentratedAmbushTests(unittest.TestCase):
    """Plusieurs auteures, tir concentré à CAtt doublé, embuscades dans l'ordre du trajet (NBL-D223, NBL-D243)."""

    def test_two_fleets_on_one_world_fire_together(self):
        state = avec(STATE, fleets=STATE.fleets + (Fleet("FC", "B", "N", 2, 0, 0, False),))
        result = run(ROUTE, state=state)
        trail = ambush_trail(result, "FA")
        self.assertEqual(trail[:2], [("saut_trajet", "N", None), ("embuscade", "N", None)])
        self.assertEqual({t for kind, t, _ in trail if kind.startswith("perte_")}, {"FB", "FC"})
        lost = sum(a for kind, _, a in trail if kind in ("perte_vc_embuscade", "perte_vt_embuscade"))
        self.assertEqual(record(result.final.fleets, "FA").vc, 12 - lost)

    def test_ambushes_follow_the_route_on_the_survivor(self):
        route = replace(ROUTE, path=("N", "S", "X"))
        state = avec(STATE, fleets=STATE.fleets + (Fleet("FC", "B", "S", 1, 0, 0, False),))
        result = run(route, state=state)
        trail = ambush_trail(result, "FA")
        self.assertEqual([t for kind, t, _ in trail if kind == "embuscade"], ["N", "S"])
        # Chaque embuscade se calcule sur la flotte laissée par la précédente.
        players = {p.id: p for p in state.players}
        first = resolve_ambush_attack(engine_force(state, "FB", players), engine_force(state, "FA", players))[0]
        survivor = replace(record(state.fleets, "FA"), vc=first.vc, vt=first.vt, cargo_mp=first.cargo)
        second = resolve_ambush_attack(engine_force(state, "FC", players),
                                       engine_force(avec(state, fleets=(survivor,)), "FA", players))[0]
        final = record(result.final.fleets, "FA")
        self.assertEqual((final.world, final.vc, final.vt, final.cargo_mp), ("X", second.vc, second.vt, second.cargo))

    def test_emptied_between_two_worlds_stops_at_the_first(self):
        route = replace(ROUTE, path=("N", "S", "X"))
        small = avec(STATE, fleets=(replace(STATE.fleets[0], vc=2, cargo_mp=0), STATE.fleets[1],
                                       Fleet("FC", "B", "S", 4, 0, 0, False)))
        result = run(route, state=small)
        self.assertEqual([t for kind, t, _ in ambush_trail(result, "FA") if kind in ("saut_trajet", "embuscade")],
                         ["N", "N"])
        fleet = record(result.final.fleets, "FA")
        self.assertEqual((fleet.world, fleet.vc + fleet.vt), ("N", 0))
        outcome = record(result.outcomes, route.id)
        self.assertEqual((outcome.applied, outcome.reason), (False, "flotte_vide"))


def engine_force(state, ident, players):
    from nebula.regles.combat_turn import _force
    fleet = record(state.fleets, ident)
    return _force(fleet, players[fleet.owner])


class ShieldAmbushTests(unittest.TestCase):
    """Les VI et VP d'un monde traversé embusquent (NBL-D223, NBL-D244)."""

    def test_allied_or_suppressed_shields_do_not_ambush(self):
        batteries = suppression.change(suppression.STATE, "N", vi=1, vp=2)
        safe = suppression.run(suppression.ROUTE, suppression.SUPPRESS, state=batteries)
        self.assertNotIn("embuscade", {e.kind for e in safe.events})
        # Alliance déclarée par le propriétaire des protections : aucune embuscade (§ VII.3.1 p. 42).
        worlds = {w.id: w for w in batteries.worlds}
        fleets = {f.id: f for f in batteries.fleets}
        players = {p.id: p for p in batteries.players}
        moves = ((suppression.ROUTE, suppression.ROUTE.path),)
        plan = ambush_turn.plan_fleet_ambushes
        self.assertIn("FA", plan(moves, fleets, worlds, players, {"FA"}))
        self.assertEqual(plan(moves, {"FA": fleets["FA"]}, worlds, players, {"FA"},
                              alliances=frozenset({("B", "A")})), {})

    def test_shields_ambush_in_profiles_without_fleet_ambush(self):
        # Garde NBL-D70 (`robotron-combat/1`) : les VI de M sur M0, que FJ traverse, embusquent.
        state = croises.crossing_state(M0=dict(owner="M", vi=1))
        orders = (croises.ROUTE_J, croises.MOVE_E)
        result = robotron_combat.finish(*orders, state=state)
        self.assertEqual(ambush_trail(result, "FJ")[:3],
                         [("saut_trajet", "M0", None), ("embuscade", "M0", None), ("perte_vc_embuscade", "M0", 1)])
        # M est Robotron : 2 points par vaisseau que ses VI détruisent (R02 § VI.5 p. 31, NBL-D67, NBL-D69).
        self.assertEqual(dict(next(s for s in result.scores if s.player == "M").motives)["vaisseaux_detruits"], 2)


class ExclusiveOrderTests(unittest.TestCase):
    """Flotte en guerre avec un ordre exclusif resté au lot, sur un monde d'un trajet croisé (NBL-D242)."""

    LEAVE = Order("partir", "B", Action.MOVE, "FB", "B0")
    AIM = Order("c", "B", Action.CONDITIONAL_FIRE, "FP", "poste")

    def state(self):
        return avec(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0, False),
                                                     Fleet("poste", "A", "N", 1, 0, 0)))

    def test_resolves_and_restores_by_the_committed_fleet(self):
        state, orders = self.state(), (ROUTE, self.LEAVE, self.AIM)
        result = run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        self.assertEqual(record(result.final.fleets, "FA").world, "S")
        lots = (("A", (ROUTE,)), ("B", (self.LEAVE, self.AIM)))
        self.assertIsNone(restore_forged(1, state, lots, lambda r: r))


class SuppressionTests(unittest.TestCase):
    """`Z m` sur un monde d'un trajet croisé (NBL-D245)."""

    def test_resolves_and_restores(self):
        move = Order("partir", "B", Action.MOVE, "FB", "B0")
        orders = (suppression.ROUTE, suppression.SUPPRESS, move)
        state = suppression.STATE
        result = suppression.run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        stay = avec(state, fleets=state.fleets + (Fleet("FW", "B", "N", 2, 0, 0, False),))
        # Une flotte en guerre du déclarant qui reste laisse passer (« tous les vaisseaux s'y trouvant », § VII.1.5).
        kept = suppression.run(*orders, state=stay)
        self.assertNotIn("embuscade", {e.kind for e in kept.events})


class PresentFleetTests(unittest.TestCase):
    """Flotte d'un autre camp présente sur un monde traversé, profils sans embuscade de flotte (NBL-D246)."""

    def test_peaceful_departing_empty_or_committed_fleets_do_not_interact(self):
        cases = {
            "en_paix": (croises.crossing_state(croises.war("FM", "M", "M0", 1, peaceful=True)), ()),
            "qui_part": (croises.crossing_state(croises.war("FK", "K", "M0", 1)), (Order("k1", "K", Action.MOVE, "FK", "J0"),)),
        }
        for name, (state, extra) in cases.items():
            orders = (croises.ROUTE_J, croises.MOVE_E) + extra
            with self.subTest(name):
                result = robotron_combat.finish(*orders, state=state)
                self.assertEqual(record(result.final.fleets, "FJ").world, "N")


class AbsentShieldsTests(unittest.TestCase):
    """Tir sur des protections absentes, sans effet (`cible_vide`) (NBL-D248)."""

    def test_idle_shot_and_checkpoint(self):
        state = protection.change(protection.STATE, "B0", vi=0)
        fire = protection.FIRE
        result = protection.run(fire, state=state)
        self.assertEqual([(o.applied, o.reason) for o in result.outcomes if o.id == fire.id], [(False, "cible_vide")])


class TreasureCarrierTests(unittest.TestCase):
    """Porteur de trésor pris en embuscade (NBL-D247)."""

    AMBUSHER = Fleet("FA", "A", "P", 1, 0, 0, False)

    def state(self, **carrier):
        fleets = tuple(self.AMBUSHER if f.id == "FA" else replace(f, **carrier) if f.id == "FB" else f
                       for f in treasure.STATE.fleets)
        return avec(treasure.STATE, fleets=fleets)

    def test_carrier_keeps_its_piece_and_the_checkpoint_recalculates_the_ambush(self):
        state = self.state()
        result = treasure.run(treasure.ROUTE, state=state)
        plain = treasure.run(treasure.ROUTE, state=replace(state, treasures=()))
        self.assertEqual(record(result.final.fleets, "FB"), record(plain.final.fleets, "FB"))
        self.assertEqual(result.treasures, (treasure.ON_BOARD,))

    def test_emptied_carrier_stays_with_its_piece(self):
        state = self.state(vc=1, vt=0, cargo_mp=0)
        result = treasure.run(treasure.ROUTE, state=state)
        fleet = record(result.final.fleets, "FB")
        self.assertEqual((fleet.world, fleet.vc + fleet.vt), ("P", 0))
        self.assertEqual(result.treasures, (treasure.ON_BOARD,))


if __name__ == "__main__":
    unittest.main()
