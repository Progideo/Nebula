"""Lot Q, bloc D — trajets, embuscades, protections et trésor (Q20 à Q26, NBL-D242 à NBL-D249).

Chaque point transforme une levée en résolution, là seulement où le profil levait (NBL-D55) : `parite_fuzz.before_d`
rétablit la résolution d'avant le bloc. Le point de reprise rejoue les fonctions de la résolution
(`_checkpoint._valid_result_routes` pour les trajets, `_checkpoint._valid_protection_fire_idle` pour Q23) : un tour
légitime se reprend exactement, une contrefaçon plausible est refusée (`point_de_reprise_incoherent`).
"""

import gc
from dataclasses import replace
import unittest

from nebula import _ambush_turn, _checkpoint
from nebula import coloniser as engine
from nebula.coloniser import Action, Event, Fleet, Order, RouteOrder, UnsupportedScenario
from nebula.duel import NavalForce, resolve_ambush_attack, resolve_concentrated_ambush
import parite_fuzz as pf
from parite_fuzz import before_d
from test_ambush_turn import ROUTE, STATE, run
from test_flottes_presentes import edit_frames, flatten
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


def routes_valid(state, orders, result):
    return (_checkpoint._valid_crossed_routes(state, orders, result)
            and _checkpoint._valid_result_routes(state, orders, result))


def ambush_trail(result, subject):
    return [(e.kind, e.target, e.amount) for e in result.events if e.phase == "14" and e.subject == subject
            and (e.kind in ("saut_trajet", "embuscade") or e.kind.endswith("_embuscade"))]


def on_events(change):
    """Contrefaçon : `change(évènement)` (None le retire, un tuple en ajoute)."""
    return flatten(k.edit_events(change))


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
        self.assertTrue(routes_valid(state, (ROUTE,), result))
        # Contrefaçons : toute la perte à une seule auteure, perte réduite d'une unité, embuscade retirée.
        forges = {
            "une_seule_auteure": on_events(lambda e: replace(e, target="FB") if e.kind.endswith("_embuscade") else e),
            "perte_reduite": on_events(lambda e: replace(e, amount=e.amount - 1)
                                       if e.kind == "perte_vc_embuscade" and e.target == "FC" else e),
            "embuscade_retiree": on_events(lambda e: None if e.kind.endswith("embuscade") else e),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertFalse(routes_valid(state, (ROUTE,), forge(result)))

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
        self.assertTrue(routes_valid(state, (route,), result))
        swapped = on_events(lambda e: replace(e, target="FC") if e.kind.endswith("_embuscade") and e.target == "FB"
                            else replace(e, target="FB") if e.kind.endswith("_embuscade") and e.target == "FC"
                            else e)
        self.assertFalse(routes_valid(state, (route,), swapped(result)))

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
        self.assertTrue(routes_valid(small, (route,), result))

    def test_fuzz_galaxy_two_players_restore_and_forgeries(self):
        seed, state, lots = fuzz_case("rapport-chargements-mp/1", 78, 7)
        with before_d():
            self.assertEqual(resolve(state, lots, seed)[1], "embuscade_multiple_ou_neutre_hors_tranche")
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        self.assertEqual({t for kind, t, _ in ambush_trail(result, "F1") if kind.startswith("perte_")},
                         {"F2", "FX"})
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))
        forges = {
            "une_seule_auteure": on_events(lambda e: replace(e, target="FX") if e.kind == "perte_vc_embuscade" else e),
            "perte_augmentee": on_events(lambda e: replace(e, amount=e.amount + 1)
                                         if e.kind == "perte_vc_embuscade" and e.target == "F2" else e),
            "auteure_en_paix": edit_frames(lambda f: replace(f, peaceful=True) if f.id == "F2" else f),
            "embuscade_retiree": on_events(lambda e: None if e.subject == "F1" and e.kind.endswith("embuscade")
                                           else e),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(seed, state, lots, forge), REFUSED)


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
        forges = {
            "embuscade_retiree": on_events(lambda e: None if e.subject == "F5" and e.kind.endswith("embuscade")
                                           else e),
            "auteure_flotte": on_events(lambda e: replace(e, target="FX") if e.kind == "perte_vc_embuscade" else e),
            "protections_effacees": _worlds(lambda w: replace(w, vp=0, vi=0) if w.id == "W2" else w),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(seed, state, lots, forge), REFUSED)

    def test_fleet_and_shields_fire_together(self):
        seed, state, lots = fuzz_case("tresors-statiques/3", 148, 99)
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        self.assertEqual({t for kind, t, _ in ambush_trail(result, "F3") if kind.startswith("perte_")}, {"FX", "W0"})
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))
        self.assertEqual(restore_forged(seed, state, lots, on_events(
            lambda e: None if e.kind.endswith("_embuscade") and e.target == "W0" else e)), REFUSED)

    def test_allied_or_suppressed_shields_do_not_ambush(self):
        batteries = suppression.change(suppression.STATE, "N", vi=1, vp=2)
        safe = suppression.run(suppression.ROUTE, suppression.SUPPRESS, state=batteries)
        self.assertNotIn("embuscade", {e.kind for e in safe.events})
        self.assertTrue(routes_valid(batteries, (suppression.ROUTE, suppression.SUPPRESS), safe))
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
        self.assertTrue(routes_valid(state, orders, result))
        # M est Robotron : 2 points par vaisseau que ses VI détruisent (R02 § VI.5 p. 31, NBL-D67, NBL-D69).
        self.assertEqual(dict(next(s for s in result.scores if s.player == "M").motives)["vaisseaux_detruits"], 2)
        removed = on_events(lambda e: None if e.subject == "FJ" and e.kind.endswith("embuscade") else e)
        self.assertFalse(routes_valid(state, orders, removed(result)))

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

    def test_resolves_restores_and_refuses_an_ambush_by_the_committed_fleet(self):
        state, orders = self.state(), (ROUTE, self.LEAVE, self.AIM)
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(*orders, state=state)
        result = run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        self.assertEqual(record(result.final.fleets, "FA").world, "S")
        self.assertTrue(routes_valid(state, orders, result))
        lots = (("A", (ROUTE,)), ("B", (self.LEAVE, self.AIM)))
        self.assertIsNone(restore_forged(1, state, lots, lambda r: r))
        # Contrefaçon : FP embusque malgré son ordre (trajectoire d'une embuscade ajoutée au trajet).
        hit = on_events(lambda e: (e, Event("14", "embuscade", "FA", "A", "N"),
                                   Event("14", "perte_vc_embuscade", "FA", "A", "FP", 1))
                        if e.kind == "saut_trajet" and e.subject == "FA" and e.target == "N" else e)
        self.assertFalse(routes_valid(state, orders, hit(result)))
        self.assertEqual(restore_forged(1, state, lots, hit), REFUSED)
        # Contrefaçon : FP sans ordre exclusif (refus du poids 1 publié à tort) : elle aurait embusqué.
        withdrawn = replace(result, outcomes=tuple(replace(o, applied=False, reason=engine.HIDDEN_BUDGET_REFUSAL)
                                                   if o.id == "c" else o for o in result.outcomes))
        self.assertFalse(routes_valid(state, orders, withdrawn))


class SuppressionTests(unittest.TestCase):
    """Q24 (NBL-D245) : `Z m` sur un monde d'un trajet croisé."""

    def test_resolves_restores_and_refuses_an_ambush(self):
        move = Order("partir", "B", Action.MOVE, "FB", "B0")
        orders = (suppression.ROUTE, suppression.SUPPRESS, move)
        state = suppression.STATE
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            suppression.run(*orders, state=state)
        result = suppression.run(*orders, state=state)
        self.assertNotIn("embuscade", {e.kind for e in result.events})
        self.assertTrue(routes_valid(state, orders, result))
        stay = replace(state, fleets=state.fleets + (Fleet("FW", "B", "N", 2, 0, 0, False),))
        # Une flotte en guerre du déclarant qui reste laisse passer (« tous les vaisseaux s'y trouvant », § VII.1.5).
        kept = suppression.run(*orders, state=stay)
        self.assertNotIn("embuscade", {e.kind for e in kept.events})
        self.assertTrue(routes_valid(stay, orders, kept))
        hit = on_events(lambda e: (e, Event("14", "embuscade", "FA", "A", "N"))
                        if e.kind == "saut_trajet" and e.subject == "FA" and e.target == "N" else e)
        self.assertFalse(routes_valid(stay, orders, hit(kept)))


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
                self.assertTrue(routes_valid(state, orders, result))
                # Contrefaçon : la flotte passée en guerre et restée aux cadres (le tour aurait levé).
                at_war = edit_frames(lambda f: replace(f, peaceful=False) if f.id in ("FM", "FK") else f)
                moved = k.move_fleet("FK", "M0") if name == "qui_part" else (lambda r: r)
                self.assertFalse(routes_valid(state, (k.ROUTE_J, k.MOVE_E), moved(at_war(result))))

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
        self.assertTrue(_checkpoint._valid_protection_fire_idle(state, (fire,), result))
        # Contrefaçons : VI ajoutés aux cadres (le tir aurait porté) ; issue appliquée ; `cible_vide` d'un tir réel.
        shielded = _worlds(lambda w: replace(w, vi=3) if w.id == "B0" else w)
        self.assertFalse(_checkpoint._valid_protection_fire_idle(state, (fire,), shielded(result)))
        applied = replace(result, outcomes=tuple(replace(o, applied=True, reason=None) if o.id == fire.id else o
                                                 for o in result.outcomes))
        self.assertFalse(_checkpoint._valid_protection_fire_idle(state, (fire,), applied))
        real = protection.run(fire, state=protection.STATE)
        idle = replace(real, outcomes=tuple(replace(o, applied=False, reason="cible_vide") if o.id == fire.id else o
                                            for o in real.outcomes))
        self.assertTrue(_checkpoint._valid_protection_fire_idle(protection.STATE, (fire,), real))
        self.assertFalse(_checkpoint._valid_protection_fire_idle(protection.STATE, (fire,), idle))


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
        self.assertTrue(routes_valid(state, (treasure.ROUTE,), result))
        removed = on_events(lambda e: None if e.kind.endswith("embuscade") else e)
        self.assertFalse(routes_valid(state, (treasure.ROUTE,), removed(result)))

    def test_emptied_carrier_stays_with_its_piece(self):
        state = self.state(vc=1, vt=0, cargo_mp=0)
        result = treasure.run(treasure.ROUTE, state=state)
        fleet = record(result.final.fleets, "FB")
        self.assertEqual((fleet.world, fleet.vc + fleet.vt), ("P", 0))
        self.assertEqual(result.treasures, (treasure.ON_BOARD,))
        self.assertTrue(routes_valid(state, (treasure.ROUTE,), result))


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
