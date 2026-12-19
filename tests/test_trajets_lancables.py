"""Lot L — trajets des profils lançables (NBL-D208, NBL-D209).

Hors des profils de la garde NBL-D70 (lot K), un trajet accepté au dépôt faisait lever le tour combiné
(`interaction_en_trajet_hors_tranche`) dès qu'une flotte d'un autre joueur arrivait sur un monde traversé, le
traversait aussi ou, dans les profils à embuscade, en partait. Une flotte qui se déplace a reçu un ordre exclusif et ne
fait pas d'embuscade (R02 § VII.1.5 p. 40) : `crossed_routes_supported` étend la règle de K aux profils lançables.
"""

from dataclasses import replace
import unittest

from nebula import _checkpoint
from nebula import coloniser as engine
from nebula.coloniser import (
    Action, Event, Fleet, MP_LOAD_REPORT_PROFILE, Order, TRADE_PILOT_PROFILE, UnsupportedScenario,
    crossed_routes_supported,
)
import parite_fuzz
from parite_fuzz import before_d, before_l
from test_ambush_turn import ROUTE, STATE, run
from test_research_turn import record
import test_trajets_croises as k

# Matrice des profils (NBL-D208) : profils qui changent avec L, et ceux qui restent comme avant.
CHANGED = (
    "trajet-ordinaire/1", "fin-pilote-sans-tresors/1", "capture-ordinaire/1", "pilote-ordinaire/3",
    "mines-conventions/1", "pilote-ordinaire/4", "pilote-ordinaire/5", "mines-population-locale/1",
    "pilote-ordinaire/6", "pilote-ordinaire/7", "neutralisation-mines/1", "rapport-chargements-mp/1",
    "piratage-automatique/1", "tresors-statiques/3", "alliances/1", "embuscade-orbite/1",
    "traversee-trou-noir/1", "robotron-destructions/1",
)
ALREADY_K = ("robotron-combat/1", "robotron-cargaison/1", "cargaison-populations/3")
UNCHANGED = (
    "missionnaire-possession/1", "missionnaire-convertis/1", "missionnaire-conversion/1", "missionnaire-jihad/1",
    "missionnaire-tirs/1", "explorateur-decouvertes/1", "explorateur-meva/1", "pilote-ordinaire/2",
    "blocage-industriel/1", "flottes-videes/1", "fuite-directe/1",
)
PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}


def case(profile, seed):
    """Tour d'une galaxie de `parite_fuzz` où joue la règle de L : (graine, instantané, lots)."""
    return next(parite_fuzz.l_cases(profile, (seed,)))


def resolve(state, lots, seed):
    return parite_fuzz.outcome_of(state, tuple(o for _, lot in lots for o in lot), seed)


def restore_forged(seed, state, lots, forge):
    """Cycle réel (ouverture de `parite_fuzz`), résultat contrefait par `forge`, puis point de reprise : None si la
    reprise est acceptée, sinon le code de refus."""
    from test_missionnaire_conversion import seeded_draws
    from test_turns import H, TICK

    now = [H - TICK]
    app = parite_fuzz._open_game(state, clock=lambda: now[0])
    for pid, orders in lots:
        assert app.submit("compte-" + pid.lower(), state.turn, orders).receipt is not None, pid
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(seed))
    stored = app._publication._resolved[state.turn]
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(stored.result.draws, key=lambda d: d.key)))
    app._publication._resolved[state.turn] = replace(stored, result=forge(stored.result))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    try:
        _checkpoint.restore(payload, lambda: H)
    except ValueError as exc:
        return str(exc)
    return None


def crossed_route(state, lots):
    """Premier trajet du lot dont un monde traversé reçoit le mouvement d'un autre joueur."""
    orders = [o for _, lot in lots for o in lot]
    fleets = {f.id: f.world for f in state.fleets}
    for route in (o for o in orders if o.action is Action.ROUTE):
        crossing = set(route.path[:-1])
        for o in orders:
            if o.player != route.player and o.action in (Action.MOVE, Action.ROUTE) and (
                    crossing & set(o.path if o.action is Action.ROUTE else (o.target,))
                    or fleets[o.subject] in crossing):
                return route
    raise AssertionError("aucun trajet croisé")


class LaunchableProfilesTests(unittest.TestCase):
    """NBL-D208 : prédicat et matrice des profils."""

    def test_matrix(self):
        for name in CHANGED + ALREADY_K:
            with self.subTest(name):
                self.assertTrue(crossed_routes_supported(PROFILES[name]))
        for name in UNCHANGED:
            with self.subTest(name):
                self.assertFalse(crossed_routes_supported(PROFILES[name]))
        for name in ALREADY_K:
            self.assertTrue(engine.robotron_combat_supported(PROFILES[name]))
        # Profils mesurés par `parite_fuzz.py` (lançables et maillons) : tous changent.
        for name, _ in parite_fuzz.PROFILES + parite_fuzz.PIRATE_PROFILES:
            self.assertIn(name, CHANGED)


class AmbushProfileTests(unittest.TestCase):
    """NBL-D208, profils à embuscade : départ, arrivée, et sous-cas qui lèvent toujours (`embuscade-orbite/1`)."""

    def test_departure_and_arrival_resolve_as_alone(self):
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        alone = run(ROUTE, state=replace(STATE, fleets=STATE.fleets[:1]))
        crossed = run(ROUTE, leave, state=STATE)
        self.assertEqual(crossed, run(leave, ROUTE, state=STATE))
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        # Arrivée d'une flotte de B sur N, que FA traverse : sans flotte immobile d'un autre camp, aucune embuscade.
        far = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="B0")))
        arrive = Order("arriver", "B", Action.MOVE, "FB", "N")
        with before_l(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, arrive, state=far)
        arrived = run(ROUTE, arrive, state=far)
        self.assertEqual((record(arrived.final.fleets, "FA"), record(arrived.final.fleets, "FB").world),
                         (record(alone.final.fleets, "FA"), "N"))

    def test_static_foreign_fleet_ambush_or_suppression_still_raise(self):
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        # Lot M (NBL-D211, NBL-D213) : une flotte immobile en paix, et l'auteure d'une embuscade ordinaire, ne font plus
        # lever (`test_flottes_presentes`) ; une flotte en guerre avec un ordre exclusif, si (NBL-D212).
        committed = Fleet("FP", "B", "N", 1, 0, 0, False)
        cases = {
            "flotte_immobile_en_guerre_ordre_exclusif": (
                replace(STATE, fleets=STATE.fleets + (committed, Fleet("poste", "A", "N", 1, 0, 0))),
                (ROUTE, leave, Order("condition", "B", Action.CONDITIONAL_FIRE, "FP", "poste"))),
        }
        for name, (state, orders) in cases.items():
            with self.subTest(name):
                with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                    run(*orders, state=state)
                # Lot Q, bloc D (Q20, NBL-D242) : l'ordre exclusif resté au lot ne fait plus lever.
                self.assertNotIn("embuscade", {e.kind for e in run(*orders, state=state).events})

    def test_ambush_before_the_crossed_world_is_unchanged(self):
        # Rien ne change là où le tour se résolvait : FA, prise en embuscade sur N, continue sans croisement.
        self.assertEqual(run(ROUTE, state=STATE), run(ROUTE, state=STATE))
        with before_l():
            before = run(ROUTE, state=STATE)
        self.assertEqual(run(ROUTE, state=STATE), before)


class LaunchableGalaxyTests(unittest.TestCase):
    """NBL-D208 et NBL-D209 sur des galaxies de `parite_fuzz` : résolution, reprise exacte, contrefaçons refusées."""

    CASES = ((MP_LOAD_REPORT_PROFILE, 5), (TRADE_PILOT_PROFILE, 23))

    def test_resolves_where_it_raised_and_restores_exactly(self):
        for profile, seed in self.CASES:
            with self.subTest(profile.slice):
                seed, state, lots = case(profile, seed)
                result, refusal = resolve(state, lots, seed)
                self.assertIsNone(refusal)
                with before_l():
                    self.assertEqual(resolve(state, lots, seed)[1], "interaction_en_trajet_hors_tranche")
                route = crossed_route(state, lots)
                trail = [e.target for e in result.events if e.subject == route.subject and e.kind == "saut_trajet"]
                self.assertEqual(tuple(trail), route.path)
                self.assertNotIn(("embuscade", route.subject), {(e.kind, e.subject) for e in result.events})
                self.assertIsNone(restore_forged(seed, state, lots, lambda r: r))

    def test_forgeries_are_refused(self):
        seed, state, lots = case(MP_LOAD_REPORT_PROFILE, 5)
        route = crossed_route(state, lots)
        ident, first = route.subject, route.path[0]
        forges = {
            "saut_retire": k.edit_events(lambda e: None if e.kind == "saut_trajet" and e.subject == ident
                                         and e.target == first else e),
            "embuscade_ajoutee": k.edit_events(lambda e: (e, replace(e, kind="embuscade"))
                                               if e.kind == "saut_trajet" and e.subject == ident
                                               and e.target == first else e),
            "trajet_arrete": k.move_fleet(ident, first),
        }

        def flatten(f):
            def forge(r):
                forged, events = f(r), []
                for e in forged.events:
                    events.extend(e if isinstance(e, tuple) else (e,))
                return replace(forged, events=tuple(events))
            return forge
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(seed, state, lots, flatten(forge)), "point_de_reprise_incoherent")

        def plant(peaceful):
            def forge(r):
                other = next(p for p in ("A", "E", "P") if p != route.player)
                planted = Fleet("FZ", other, first, 1, 0, 0, peaceful)
                return replace(r, phases=tuple(replace(p, fleets=tuple(sorted(p.fleets + (planted,),
                                                                               key=lambda f: f.id)))
                                               for p in r.phases))
            return forge
        # Flotte d'un autre camp, immobile et en guerre sur le monde traversé, sans embuscade publiée : le tour aurait
        # levé (ou publié l'embuscade). En paix, elle n'interagit pas (lot M, NBL-D211) ; depuis le lot Q, bloc D
        # (NBL-D243), une flotte armée d'un monde traversé absente de l'instantané et du lot gelé est refusée aussi.
        self.assertEqual(restore_forged(seed, state, lots, plant(False)), "point_de_reprise_incoherent")
        self.assertEqual(restore_forged(seed, state, lots, plant(True)), "point_de_reprise_incoherent")


class CompareTests(unittest.TestCase):
    """`parite_fuzz.py --comparer … --seul-l` : seul un refus `interaction_en_trajet_hors_tranche` peut changer."""

    def test_only_l(self):
        ref = {"p": [[[4, "ordres", "interaction_en_trajet_hors_tranche"]],
                     [[4, "ordres", "surpopulation_a_l_arrivee"]]]}
        cand = {"p": [[[4, "resolu", "x"], [5, "resolu", "y"]], [[4, "resolu", "x"]]]}
        counts, broken = parite_fuzz.compare_traces(ref, cand, only={"l"})
        self.assertEqual((counts["refus_l_resolus"], broken), (1, [("p", 1, "autre_refus_change")]))
        counts, broken = parite_fuzz.compare_traces(ref, {"p": [cand["p"][0], ref["p"][1]]}, only={"l"})
        self.assertEqual((counts["refus_l_reference"], counts["identiques"], broken), (1, 1, []))


class CombatAuthorTests(unittest.TestCase):
    """NBL-D209 : une perte de combat d'une flotte en trajet a pour auteur une flotte qui avait un ordre de tir."""

    def test_loss_author_must_have_fired(self):
        state = k.crossing_state(k.war("FM", "M", "J0", 9))
        orders = tuple(o for _, lot in k.LOTS_ARRIVAL for o in lot)
        result = k.r2.finish(*orders, state=state)
        frozen = orders
        self.assertTrue(_checkpoint._valid_crossed_routes(state, frozen, result))

        def shot(author):
            # FJ perd 1 VC au poids 14 sous le tir publié de `author` ; ses sauts et sa position ne changent pas.
            index = next(i for i, e in enumerate(result.events) if e.phase == "14")
            added = (Event("14", "tir_flotte", author, "?", "FJ"), Event("14", "perte_vc_combat", "FJ", "J", amount=1))
            return replace(result, events=result.events[:index] + added + result.events[index:])
        fire = Order("m1", "M", Action.FIRE, "FM", "FJ")
        self.assertTrue(_checkpoint._valid_crossed_routes(state, frozen + (fire,), shot("FM")))
        # Auteur avec un ordre de mouvement (FE saute vers M0), ou sans ordre de tir : contrefaçon.
        self.assertFalse(_checkpoint._valid_crossed_routes(state, frozen, shot("FE")))
        self.assertFalse(_checkpoint._valid_crossed_routes(state, frozen, shot("FM")))
        # Perte publiée sans aucun tir.
        index = next(i for i, e in enumerate(result.events) if e.phase == "14")
        lone = replace(result, events=result.events[:index] + (Event("14", "perte_vc_combat", "FJ", "J", amount=1),)
                       + result.events[index:])
        self.assertFalse(_checkpoint._valid_crossed_routes(state, frozen + (fire,), lone))


if __name__ == "__main__":
    unittest.main()
