"""Lot M — flottes présentes sur un monde croisé (NBL-D211 à NBL-D213).

Après L, un trajet croisé (NBL-D208) levait encore `interaction_en_trajet_hors_tranche` dès qu'une flotte d'un autre
camp restait sur un monde traversé, ou que le trajet subissait une embuscade. Seules les flottes en embuscade
interagissent avec un trajet (R02 § VII.1.5 pp. 39-40) : une flotte en paix (§ VII.3.4 p. 43) ou d'un joueur qui a
déclaré la victime alliée (§ VII.3.1 p. 42) le laisse passer (NBL-D211) ; une embuscade ordinaire sur un trajet croisé
se calcule comme seule, le mouvement croisant ne faisant que passer (NBL-D213). Une flotte en guerre avec un ordre
exclusif faisait toujours lever (NBL-D212) ; depuis le lot Q, bloc D (Q20, NBL-D242), elle n'interagit pas.
"""

from dataclasses import replace
import unittest

from nebula import _ambush_turn, _checkpoint
from nebula import coloniser as engine
from nebula.coloniser import Action, Event, Fleet, Order, UnsupportedScenario
import parite_fuzz
from parite_fuzz import before_d, before_m
from test_ambush_turn import ROUTE, STATE, run
from test_research_turn import record
from test_trajets_lancables import crossed_route, resolve, restore_forged
import test_trajets_croises as k

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
LEAVE = Order("partir", "B", Action.MOVE, "FB", "B0")


def valid(state, orders, result):
    """Lot Q, bloc D : les embuscades et flottes restées d'un trajet croisé sont contrôlées par `_valid_result_routes`."""
    return (_checkpoint._valid_crossed_routes(state, orders, result)
            and _checkpoint._valid_result_routes(state, orders, result))


def m_case(name, seed):
    """Tour d'une galaxie de `parite_fuzz` où joue la règle de M : (graine, instantané, lots)."""
    return next(parite_fuzz.l_cases(PROFILES[name], (seed,), played=parite_fuzz.m_rule_played))


def edit_frames(change):
    """Contrefaçon : `change(flotte)` appliqué à chaque flotte de chaque cadre."""
    def forge(r):
        return replace(r, phases=tuple(replace(p, fleets=tuple(change(f) for f in p.fleets)) for p in r.phases))
    return forge


def flatten(f):
    def forge(r):
        forged, events = f(r), []
        for e in forged.events:
            events.extend(e if isinstance(e, tuple) else (e,))
        return replace(forged, events=tuple(events))
    return forge


class PassiveFleetTests(unittest.TestCase):
    """NBL-D211 : flotte immobile en paix ou alliée sur un monde d'un trajet croisé."""

    def test_peaceful_fleet_staying_resolves_as_alone(self):
        state = replace(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0),))
        with before_m(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, LEAVE, state=state)
        crossed = run(ROUTE, LEAVE, state=state)
        alone = run(ROUTE, state=replace(STATE, fleets=STATE.fleets[:1]))
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        self.assertEqual(record(crossed.final.fleets, "FP"), Fleet("FP", "B", "N", 1, 0, 0))
        self.assertNotIn("embuscade", {e.kind for e in crossed.events})

    def test_allied_fleet_does_not_raise_but_committed_war_fleet_does(self):
        victim, departing = STATE.fleets[0], STATE.fleets[1]
        standing = Fleet("FP", "B", "N", 1, 0, 0, False)
        fleets = {f.id: f for f in (victim, departing, standing)}
        worlds = {w.id: w for w in STATE.worlds}
        players = {p.id: p for p in STATE.players}
        moves = ((ROUTE, ROUTE.path), (LEAVE, (LEAVE.target,)))

        def plan(exclusive=frozenset(), alliances=frozenset()):
            return _ambush_turn.plan_fleet_ambushes(moves, fleets, worlds, players, {"FA", "FB"} | exclusive,
                                                    alliances=alliances, crossings=True)
        self.assertEqual(plan(alliances=frozenset({("B", "A")})), {})
        with before_m(), self.assertRaisesRegex(_ambush_turn.AmbushOutsideSlice, "interaction_en_trajet"):
            plan(alliances=frozenset({("B", "A")}))
        # NBL-D212 : en guerre, avec un ordre exclusif, elle ne fait pas d'embuscade mais levait (sans `extended`) ;
        # lot Q, bloc D (Q20, NBL-D242) : elle n'interagit plus.
        with self.assertRaisesRegex(_ambush_turn.AmbushOutsideSlice, "interaction_en_trajet"):
            plan(exclusive={"FP"})
        self.assertEqual(_ambush_turn.plan_fleet_ambushes(moves, fleets, worlds, players, {"FA", "FB", "FP"},
                                                          crossings=True, extended=True), {})
        # En guerre sans ordre : embuscade ordinaire (NBL-D213), la victime survit.
        attacks = plan()
        self.assertEqual((attacks["FA"].world, attacks["FA"].defender), ("N", "FP"))

    def test_galaxy_resolves_restores_and_refuses_forgeries(self):
        seed, state, lots = m_case("embuscade-orbite/1", 105)
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        with before_m():
            self.assertEqual(resolve(state, lots, seed)[1], "interaction_en_trajet_hors_tranche")
        route = crossed_route(state, lots)
        self.assertEqual(tuple(e.target for e in result.events if e.subject == route.subject
                               and e.kind == "saut_trajet"), route.path)
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))
        # La flotte F1, en paix sur W1, passée en guerre dans les cadres : elle aurait fait l'embuscade.
        self.assertEqual(restore_forged(seed, state, lots,
                                        edit_frames(lambda f: replace(f, peaceful=False) if f.id == "F1" else f)),
                         "point_de_reprise_incoherent")


class CrossedAmbushTests(unittest.TestCase):
    """NBL-D213 : embuscade ordinaire sur un trajet croisé."""

    def test_ambush_with_crossing_arrival_equals_ambush_alone(self):
        far = Fleet("FV", "B", "B0", 1, 0, 0)
        state = replace(STATE, fleets=STATE.fleets + (far,))
        arrive = Order("arriver", "B", Action.MOVE, "FV", "N")
        with before_m(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, arrive, state=state)
        crossed = run(ROUTE, arrive, state=state)
        alone = run(ROUTE, state=STATE)
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        self.assertEqual([e for e in crossed.events if e.subject == "FA"],
                         [e for e in alone.events if e.subject == "FA"])
        self.assertEqual(record(crossed.final.fleets, "FV").world, "N")

    def test_second_war_fleet_still_raises(self):
        # Une seconde flotte en guerre (de E) sur N : embuscade multiple, le tour lève toujours.
        cases = {
            "seconde_flotte_en_guerre": replace(STATE, fleets=STATE.fleets + (
                Fleet("FV", "B", "B0", 1, 0, 0), Fleet("FS", "E", "N", 1, 0, 0, False))),
        }
        arrive = Order("arriver", "B", Action.MOVE, "FV", "N")
        for name, state in cases.items():
            with self.subTest(name), self.assertRaises(UnsupportedScenario):
                run(ROUTE, arrive, state=state)

    def test_author_with_exclusive_order_left_in_batch_is_refused(self):
        # NBL-D212 : un ordre exclusif resté au lot (issue `condition_non_remplie` d'un tir conditionnel non
        # déclenché) exclut sa flotte des tireurs ; le moteur lève. Le résultat de l'embuscade de FP sans cet ordre,
        # complété de son issue, est une contrefaçon que le point de reprise refuse.
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        guarded = replace(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0, False),))
        state = replace(guarded, fleets=guarded.fleets + (Fleet("poste", "A", "N", 1, 0, 0),))
        aim = Order("c", "B", Action.CONDITIONAL_FIRE, "FP", "poste")
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, leave, aim, state=state)
        # Lot Q, bloc D (Q20, NBL-D242) : FP, en guerre avec un ordre exclusif resté au lot, n'embusque pas et
        # n'interagit plus ; le trajet se résout comme seul.
        committed = run(ROUTE, leave, aim, state=state)
        self.assertNotIn("embuscade", {e.kind for e in committed.events})
        self.assertTrue(valid(state, (ROUTE, leave, aim), committed))
        legit = run(ROUTE, leave, state=guarded)
        self.assertTrue(valid(guarded, (ROUTE, leave), legit))
        peaceful = replace(state, fleets=tuple(replace(f, peaceful=True) if f.id == "FP" else f
                                               for f in state.fleets))
        idle = next(o for o in run(ROUTE, leave, aim, state=peaceful).outcomes if o.id == "c")
        self.assertEqual((idle.applied, idle.reason), (False, "condition_non_remplie"))
        forged = replace(legit, outcomes=legit.outcomes + (idle,))
        self.assertFalse(valid(state, (ROUTE, leave, aim), forged))
        # Seul un refus du poids 1 retire l'ordre du lot, comme dans le moteur.
        withdrawn = replace(legit, outcomes=legit.outcomes + (replace(idle, reason=engine.HIDDEN_BUDGET_REFUSAL),))
        self.assertTrue(valid(state, (ROUTE, leave, aim), withdrawn))

    def test_galaxy_resolves_restores_and_refuses_forgeries(self):
        seed, state, lots = m_case("mines-population-locale/1", 12)
        result, refusal = resolve(state, lots, seed)
        self.assertIsNone(refusal)
        with before_m():
            self.assertEqual(resolve(state, lots, seed)[1], "interaction_en_trajet_hors_tranche")
        route = crossed_route(state, lots)
        self.assertEqual([(e.kind, e.target) for e in result.events if e.subject == route.subject
                          and e.phase == "14"],
                         [("saut_trajet", "W3"), ("embuscade", "W3"), ("perte_vc_embuscade", "F2"),
                          ("saut_trajet", "W2")])
        self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))
        ident = route.subject

        def on(kind, change):
            return k.edit_events(lambda e: change(e) if e.kind == kind and e.subject == ident else e)
        other = next(p for p in ("A", "E", "P") if p not in (route.player, "E"))
        forges = {
            "auteur_change": on("perte_vc_embuscade", lambda e: replace(e, target="F0")),
            "embuscade_retiree": on("embuscade", lambda e: None),
            "embuscade_deplacee": on("embuscade", lambda e: replace(e, target="W2")),
            "perte_negative": on("perte_vc_embuscade", lambda e: replace(e, amount=-2)),
            "perte_mp_avant_vc": on("perte_vc_embuscade", lambda e: (replace(e, kind="perte_mp_embuscade"),
                                                                     e)),
            "auteure_en_paix": edit_frames(lambda f: replace(f, peaceful=True) if f.id == "F2" else f),
            "seconde_flotte_en_guerre": lambda r: replace(r, phases=tuple(replace(p, fleets=tuple(sorted(
                p.fleets + (Fleet("FZ", other, "W3", 1, 0, 0, False),), key=lambda f: f.id))) for p in r.phases)),
            "trajet_arrete": k.move_fleet(ident, "W3"),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(seed, state, lots, flatten(forge)), "point_de_reprise_incoherent")


class CompareTests(unittest.TestCase):
    """`parite_fuzz.py --comparer … --seul-m` : seul un refus `interaction_en_trajet_hors_tranche` peut changer."""

    def test_only_m(self):
        ref = {"p": [[[4, "ordres", "interaction_en_trajet_hors_tranche"]],
                     [[4, "ordres", "surpopulation_a_l_arrivee"]]]}
        cand = {"p": [[[4, "resolu", "x"], [5, "resolu", "y"]], [[4, "resolu", "x"]]]}
        counts, broken = parite_fuzz.compare_traces(ref, cand, only={"m"})
        self.assertEqual((counts["refus_m_resolus"], broken), (1, [("p", 1, "autre_refus_change")]))

    def test_base_seed_option_changes_the_galaxies(self):
        profile = PROFILES["embuscade-orbite/1"]
        self.assertNotEqual(parite_fuzz.run_galaxy(profile, 0)[0],
                            parite_fuzz.run_galaxy(profile, 0, base_seed=1)[0])


if __name__ == "__main__":
    unittest.main()
