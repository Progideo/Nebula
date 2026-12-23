"""Lot Q, bloc D — trajets, embuscades, protections et trésor (Q20 à Q26, NBL-D242 à NBL-D249).

Chaque point transforme une levée en résolution, là seulement où le profil levait (NBL-D55) : `parite_fuzz.before_d`
rétablit la résolution d'avant le bloc. Le point de reprise rejoue les fonctions de la résolution
(`_checkpoint._valid_result_routes` pour les trajets, `_checkpoint._valid_protection_fire_idle` pour Q23) : un tour
légitime se reprend exactement, une contrefaçon plausible est refusée (`point_de_reprise_incoherent`).
"""

import gc
from dataclasses import replace
import unittest

from nebula import _ambush_turn
from nebula import coloniser as engine
from nebula.coloniser import Action, Fleet, Order, RouteOrder, UnsupportedScenario
from nebula.duel import NavalForce, resolve_ambush_attack, resolve_concentrated_ambush
import parite_fuzz as pf
from parite_fuzz import before_d
from test_ambush_turn import ROUTE, STATE, run
from test_research_turn import record
from test_trajets_lancables import resolve, restore_forged
import test_ambush_suppression_turn as suppression
import test_protection_fire_turn as protection
import test_robotron_combat as r2
import test_trajets_croises as k
import test_treasure_route_turn as treasure

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
REFUSED = "point_de_reprise_incoherent"


def tearDownModule():
    gc.collect()


def fuzz_case(name, seed, base, pirates=True):
    """Tour d'une galaxie de `parite_fuzz` où joue une règle du bloc D : (graine, instantané, lots)."""
    return next(pf.l_cases(PROFILES[name], (seed,), base_seed=base, pirates=pirates, played=pf.d_rule_played))


def ambush_trail(result, subject):
    return [(e.kind, e.target, e.amount) for e in result.events if e.phase == "14" and e.subject == subject
            and (e.kind in ("saut_trajet", "embuscade") or e.kind.endswith("_embuscade"))]


class ConcentratedAmbushTests(unittest.TestCase):
    """Q21 (NBL-D223, NBL-D243) : plusieurs auteures, tir concentré à CAtt doublé, embuscades dans l'ordre du trajet."""

    def test_concentrated_ambush_is_the_single_ambush_with_one_author(self):
        target = NavalForce(10, 2, 5, 50, 100, 1)
        shooter = NavalForce(4, 1, 0, 55, 90, 1)
        self.assertEqual(resolve_concentrated_ambush((shooter,), target), resolve_ambush_attack(shooter, target))
        # Deux auteures : puissances exactes additionnées, un seul arrondi (NBL-D11).
        two = resolve_concentrated_ambush((replace(shooter, vc=1, vt=0), replace(shooter, vc=1, vt=0)), target)
        self.assertEqual(two[1].hit, 3)  # 2 × (0,55 + 0,55) = 2,2 → 3 ; séparément : 2 + 2.

    def test_two_fleets_on_one_world_fire_together(self):
        state = replace(STATE, fleets=STATE.fleets + (Fleet("FC", "B", "N", 2, 0, 0, False),))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "embuscade_multiple_ou_neutre_hors_tranche"):
            run(ROUTE, state=state)
        result = run(ROUTE, state=state)
        trail = ambush_trail(result, "FA")
        self.assertEqual(trail[:2], [("saut_trajet", "N", None), ("embuscade", "N", None)])
        self.assertEqual({t for kind, t, _ in trail if kind.startswith("perte_")}, {"FB", "FC"})
        lost = sum(a for kind, _, a in trail if kind in ("perte_vc_embuscade", "perte_vt_embuscade"))
        self.assertEqual(record(result.final.fleets, "FA").vc, 12 - lost)

    def test_ambushes_follow_the_route_on_the_survivor(self):
        route = replace(ROUTE, path=("N", "S", "X"))
        state = replace(STATE, fleets=STATE.fleets + (Fleet("FC", "B", "S", 1, 0, 0, False),))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "embuscade_multiple_ou_neutre_hors_tranche"):
            run(route, state=state)
        result = run(route, state=state)
        trail = ambush_trail(result, "FA")
        self.assertEqual([t for kind, t, _ in trail if kind == "embuscade"], ["N", "S"])
        # Chaque embuscade se calcule sur la flotte laissée par la précédente.
        players = {p.id: p for p in state.players}
        first = resolve_ambush_attack(engine_force(state, "FB", players), engine_force(state, "FA", players))[0]
        survivor = replace(record(state.fleets, "FA"), vc=first.vc, vt=first.vt, cargo_mp=first.cargo)
        second = resolve_ambush_attack(engine_force(state, "FC", players),
                                       engine_force(replace(state, fleets=(survivor,)), "FA", players))[0]
        final = record(result.final.fleets, "FA")
        self.assertEqual((final.world, final.vc, final.vt, final.cargo_mp), ("X", second.vc, second.vt, second.cargo))

    def test_emptied_between_two_worlds_stops_at_the_first(self):
        route = replace(ROUTE, path=("N", "S", "X"))
        small = replace(STATE, fleets=(replace(STATE.fleets[0], vc=2, cargo_mp=0), STATE.fleets[1],
                                       Fleet("FC", "B", "S", 4, 0, 0, False)))
        result = run(route, state=small)
        self.assertEqual([t for kind, t, _ in ambush_trail(result, "FA") if kind in ("saut_trajet", "embuscade")],
                         ["N", "N"])
        fleet = record(result.final.fleets, "FA")
        self.assertEqual((fleet.world, fleet.vc + fleet.vt), ("N", 0))
        outcome = record(result.outcomes, route.id)
        self.assertEqual((outcome.applied, outcome.reason), (False, "flotte_vide"))

    def test_fuzz_galaxy_two_players_restore(self):
        seed, state, lots = fuzz_case("rapport-chargements-mp/1", 78, 7)
        with before_d():
            self.assertEqual(resolve(state, lots, seed)[1], "embuscade_multiple_ou_neutre_hors_tranche")
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        self.assertEqual({t for kind, t, _ in ambush_trail(result, "F1") if kind.startswith("perte_")},
                         {"F2", "FX"})
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))


def engine_force(state, ident, players):
    from nebula._combat_turn import _force
    fleet = record(state.fleets, ident)
    return _force(fleet, players[fleet.owner])


class ShieldAmbushTests(unittest.TestCase):
    """Q22 (NBL-D223, NBL-D244) : les VI et VP d'un monde traversé embusquent."""

    def test_fuzz_galaxy_shields_built_this_turn(self):
        # P construit un VI sur W3 au poids 3 ; F5 (P) traverse W2, monde d'A protégé : les VP d'A l'embusquent.
        seed, state, lots = fuzz_case("piratage-automatique/1", 35, 7)
        with before_d():
            self.assertEqual(resolve(state, lots, seed)[1], "interaction_en_trajet_hors_tranche")
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        self.assertIn(("perte_vc_embuscade", "W2", 1), ambush_trail(result, "F5"))
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))

    def test_fleet_and_shields_fire_together(self):
        seed, state, lots = fuzz_case("tresors-statiques/3", 148, 99)
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        self.assertEqual({t for kind, t, _ in ambush_trail(result, "F3") if kind.startswith("perte_")}, {"FX", "W0"})
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))

    def test_allied_or_suppressed_shields_do_not_ambush(self):
        batteries = suppression.change(suppression.STATE, "N", vi=1, vp=2)
        safe = suppression.run(suppression.ROUTE, suppression.SUPPRESS, state=batteries)
        self.assertNotIn("embuscade", {e.kind for e in safe.events})
        # Alliance déclarée par le propriétaire des protections : aucune embuscade (§ VII.3.1 p. 42).
        worlds = {w.id: w for w in batteries.worlds}
        fleets = {f.id: f for f in batteries.fleets}
        players = {p.id: p for p in batteries.players}
        moves = ((suppression.ROUTE, suppression.ROUTE.path),)
        plan = _ambush_turn.plan_fleet_ambushes
        self.assertIn("FA", plan(moves, fleets, worlds, players, {"FA"}, extended=True, fallback=True))
        self.assertEqual(plan(moves, {"FA": fleets["FA"]}, worlds, players, {"FA"}, extended=True,
                              alliances=frozenset({("B", "A")})), {})

    def test_shields_ambush_in_profiles_without_fleet_ambush(self):
        # Garde NBL-D70 (`robotron-combat/1`) : les VI de M sur M0, que FJ traverse, embusquent (lot K : levée).
        state = k.crossing_state(M0=dict(owner="M", vi=1))
        orders = (k.ROUTE_J, k.MOVE_E)
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            r2.finish(*orders, state=state)
        result = r2.finish(*orders, state=state)
        self.assertEqual(ambush_trail(result, "FJ")[:3],
                         [("saut_trajet", "M0", None), ("embuscade", "M0", None), ("perte_vc_embuscade", "M0", 1)])
        # M est Robotron : 2 points par vaisseau que ses VI détruisent (R02 § VI.5 p. 31, NBL-D67, NBL-D69).
        self.assertEqual(dict(next(s for s in result.scores if s.player == "M").motives)["vaisseaux_detruits"], 2)

    def test_neutral_shields_still_raise(self):
        state = k.crossing_state(M0=dict(owner=None, vi=1, population=0))
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            r2.finish(k.ROUTE_J, k.MOVE_E, state=state)


def _worlds(change):
    def forge(r):
        return replace(r, phases=tuple(replace(p, worlds=tuple(change(w) for w in p.worlds)) for p in r.phases))
    return forge


class ExclusiveOrderTests(unittest.TestCase):
    """Q20 (NBL-D242) : flotte en guerre avec un ordre exclusif resté au lot, sur un monde d'un trajet croisé."""

    LEAVE = Order("partir", "B", Action.MOVE, "FB", "B0")
    AIM = Order("c", "B", Action.CONDITIONAL_FIRE, "FP", "poste")

    def state(self):
        return replace(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0, False),
                                                     Fleet("poste", "A", "N", 1, 0, 0)))

    def test_resolves_and_restores_by_the_committed_fleet(self):
        state, orders = self.state(), (ROUTE, self.LEAVE, self.AIM)
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(*orders, state=state)
        result = run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        self.assertEqual(record(result.final.fleets, "FA").world, "S")
        lots = (("A", (ROUTE,)), ("B", (self.LEAVE, self.AIM)))
        self.assertIsNone(restore_forged(1, state, lots, lambda r: r))


class SuppressionTests(unittest.TestCase):
    """Q24 (NBL-D245) : `Z m` sur un monde d'un trajet croisé."""

    def test_resolves_and_restores(self):
        move = Order("partir", "B", Action.MOVE, "FB", "B0")
        orders = (suppression.ROUTE, suppression.SUPPRESS, move)
        state = suppression.STATE
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            suppression.run(*orders, state=state)
        result = suppression.run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        stay = replace(state, fleets=state.fleets + (Fleet("FW", "B", "N", 2, 0, 0, False),))
        # Une flotte en guerre du déclarant qui reste laisse passer (« tous les vaisseaux s'y trouvant », § VII.1.5).
        kept = suppression.run(*orders, state=stay)
        self.assertNotIn("embuscade", {e.kind for e in kept.events})


class PresentFleetTests(unittest.TestCase):
    """Q25 (NBL-D246) : flotte d'un autre camp présente sur un monde traversé, profils sans embuscade de flotte."""

    def test_peaceful_departing_empty_or_committed_fleets_do_not_interact(self):
        cases = {
            "en_paix": (k.crossing_state(k.war("FM", "M", "M0", 1, peaceful=True)), ()),
            "qui_part": (k.crossing_state(k.war("FK", "K", "M0", 1)), (Order("k1", "K", Action.MOVE, "FK", "J0"),)),
        }
        for name, (state, extra) in cases.items():
            orders = (k.ROUTE_J, k.MOVE_E) + extra
            with self.subTest(name):
                with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                    r2.finish(*orders, state=state)
                result = r2.finish(*orders, state=state)
                self.assertEqual(record(result.final.fleets, "FJ").world, "N")

    def test_war_fleet_staying_still_raises(self):
        state = k.crossing_state(k.war("FM", "M", "M0", 1))
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            r2.finish(k.ROUTE_J, k.MOVE_E, state=state)

    def test_transit_outside_slice_with_exclusive(self):
        state = k.crossing_state(k.war("FM", "M", "M0", 1))
        fleets, worlds = {f.id: f for f in state.fleets}, {w.id: w for w in state.worlds}
        moves = ((k.ROUTE_J, k.ROUTE_J.path),)
        from nebula._route_turn import transit_outside_slice
        self.assertTrue(transit_outside_slice(moves, fleets, worlds, crossings=True, exclusive=frozenset()))
        self.assertFalse(transit_outside_slice(moves, fleets, worlds, crossings=True, exclusive=frozenset({"FM"})))
        empty = fleets | {"FM": replace(fleets["FM"], vc=0)}
        self.assertFalse(transit_outside_slice(moves, empty, worlds, crossings=True, exclusive=frozenset()))


class AbsentShieldsTests(unittest.TestCase):
    """Q23 (NBL-D248) : tir sur des protections absentes, sans effet (`cible_vide`)."""

    def test_idle_shot_and_checkpoint(self):
        state = protection.change(protection.STATE, "B0", vi=0)
        fire = protection.FIRE
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "protections_absentes_hors_tranche"):
            protection.run(fire, state=state)
        result = protection.run(fire, state=state)
        self.assertEqual([(o.applied, o.reason) for o in result.outcomes if o.id == fire.id], [(False, "cible_vide")])


class TreasureCarrierTests(unittest.TestCase):
    """Q26 (NBL-D247) : porteur de trésor pris en embuscade."""

    AMBUSHER = Fleet("FA", "A", "P", 1, 0, 0, False)

    def state(self, **carrier):
        fleets = tuple(self.AMBUSHER if f.id == "FA" else replace(f, **carrier) if f.id == "FB" else f
                       for f in treasure.STATE.fleets)
        return replace(treasure.STATE, fleets=fleets)

    def test_carrier_keeps_its_piece_and_the_checkpoint_recalculates_the_ambush(self):
        state = self.state()
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            treasure.run(treasure.ROUTE, state=state)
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


class ToolTests(unittest.TestCase):
    """Outil : `--seul-d` n'admet qu'un changement d'un refus de `D_CODES`."""

    def test_compare_only_d(self):
        ref = {"p": [[[4, "ordres", "interaction_en_trajet_hors_tranche"]]]}
        new = {"p": [[[4, "resolu", "x"]]]}
        counts, broken = pf.compare_traces(ref, new, only={"d"})
        self.assertEqual((counts["refus_d_resolus"], broken), (1, []))
        other = {"p": [[[4, "ordres", "surpopulation_a_l_arrivee"]]]}
        self.assertTrue(pf.compare_traces(other, new, only={"d"})[1])


if __name__ == "__main__":
    unittest.main()
