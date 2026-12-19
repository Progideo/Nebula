"""Lot K — trajets croisés (NBL-D206, NBL-D207).

Dans les profils de la garde NBL-D70 (`robotron-combat/1` et successeurs, dont `cargaison-populations/1` à `/3`),
un trajet (« F_f MM m n … o ») accepté au dépôt et résolu seul faisait lever le tour combiné
(`interaction_en_trajet_hors_tranche`) dès qu'une flotte d'un autre joueur arrivait sur un monde traversé, ou le
traversait aussi. Une flotte qui se déplace a reçu un ordre exclusif et ne fait pas d'embuscade (R02 § VII.1.5
p. 40) : la base résout désormais ces trajets comme si chacun était seul. Les flottes présentes avant les
déplacements et les protections d'un autre camp font toujours lever.

Galaxie de `test_robotron_combat.STATE` : J0 – M0 – N, E0 – M0, E0 – N, K0 – N.
"""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    POPULATION_CARGO_PROFILE, Action, Order, RouteOrder, UnsupportedScenario,
)
from nebula._route_turn import transit_outside_slice
import test_robotron_cargaison as r8
import test_robotron_combat as r2
import tours_combines_mesure as mesure
from parite_fuzz import before_d
from test_missionnaire_conversion import war
from test_tours_combines import restore_forged

ROUTE_J = RouteOrder("j1", "J", Action.ROUTE, "FJ", None, None, ("M0", "N"))
MOVE_E = Order("e1", "E", Action.MOVE, "FE", "M0")
ROUTE_E = RouteOrder("e1", "E", Action.ROUTE, "FE", None, None, ("M0", "J0"))
LOTS_ARRIVAL = (("J", (ROUTE_J,)), ("E", (MOVE_E,)))
LOTS_CROSSING = (("J", (ROUTE_J,)), ("E", (ROUTE_E,)))


def crossing_state(*extra, base=r2.STATE, **worlds):
    # FJ (3 VC de J) part de J0 par M0 vers N ; FE (2 VC d'E) part d'E0 vers M0 (ou par M0 vers J0). M0 est à J, qui
    # en connaît les liaisons (dépôt) ; en paix, chacune peut arriver sur un monde que son joueur n'observe pas.
    worlds = {"M0": dict(owner="J")} | worlds
    return r2.setup(war("FJ", "J", "J0", 3, peaceful=True), war("FE", "E", "E0", 2, peaceful=True), *extra,
                    state=base, **worlds)


def bases():
    yield "robotron-combat/1", r2.STATE
    yield "robotron-cargaison/1", r8.STATE
    yield "cargaison-populations/1", replace(r8.STATE, profile=POPULATION_CARGO_PROFILE, robot_cargo=None,
                                             population_loading_grants=None, population_unloading_grants=None)


def hops(result):
    return [(e.kind, e.subject, e.target) for e in result.events
            if e.phase == "14" and e.kind in ("saut_trajet", "deplacement")]


def where(result, ident):
    return next(f.world for f in result.final.fleets if f.id == ident)


class CrossedRouteTests(unittest.TestCase):
    """NBL-D206 : arrivée ou traversée d'un autre joueur sur un monde traversé."""

    def test_each_lot_is_accepted_and_resolves_alone(self):
        for name, base in bases():
            state = crossing_state(base=base)
            for pid, lot in LOTS_ARRIVAL:
                with self.subTest(name, pid=pid, order=lot[0].action):
                    self.assertEqual(r8.deposit(state, pid, *lot), set())
                    self.assertIsNone(r2.chain(state, lot, 0, 3))
            # Le trajet d'E par M0 n'est pas connu de son rapport (M0 non observé) : seulement résolu seul.
            self.assertIsNone(r2.chain(state, (ROUTE_E,), 0, 3))

    def test_arrival_on_a_crossed_world_resolves(self):
        for name, base in bases():
            for lots in (LOTS_ARRIVAL, LOTS_CROSSING):
                with self.subTest(name, other=lots[1][1][0].action):
                    state = crossing_state(base=base)
                    orders = tuple(o for _, lot in lots for o in lot)
                    result = r2.finish(*orders, state=state)
                    self.assertEqual(where(result, "FJ"), "N")
                    self.assertEqual(where(result, "FE"), lots[1][1][0].path[-1] if lots is LOTS_CROSSING else "M0")
                    self.assertIn(("saut_trajet", "FJ", "M0"), hops(result))
                    self.assertTrue(all(o.applied for o in result.outcomes))
                    # Chaque trajet se résout comme seul ; l'ordre de saisie ne change rien.
                    alone = r2.finish(ROUTE_J, state=state)
                    self.assertEqual([h for h in hops(result) if h[1] == "FJ"], hops(alone))
                    self.assertEqual(r2.finish(*reversed(orders), state=state), result)
                    self.assertTrue(mesure.k_rule_played(orders, result))
                    self.assertFalse(mesure.k_rule_played((ROUTE_J,), alone))

    def test_static_fleet_or_protections_still_raise(self):
        cases = {
            "flotte_tierce_en_orbite": crossing_state(war("FM", "M", "M0", 1)),
            "flotte_tierce_en_paix": crossing_state(war("FM", "M", "M0", 1, peaceful=True)),
            "flotte_tierce_qui_part": crossing_state(war("FK", "K", "M0", 1)),
            "protections": crossing_state(M0=dict(owner="M", vi=1)),
        }
        for name, state in cases.items():
            orders = (ROUTE_J, MOVE_E) + ((Order("k1", "K", Action.MOVE, "FK", "J0"),)
                                          if name == "flotte_tierce_qui_part" else ())
            with self.subTest(name):
                with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                    r2.finish(*orders, state=state)
                if name == "flotte_tierce_en_orbite":
                    # En guerre, immobile, sans ordre exclusif : elle ferait l'embuscade que ce profil n'a pas.
                    with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                        r2.finish(*orders, state=state)
                else:
                    # Lot Q, bloc D : en paix ou partie (Q25, NBL-D246), elle n'interagit pas ; les VI de M
                    # embusquent (Q22, NBL-D244).
                    result = r2.finish(*orders, state=state)
                    self.assertEqual(name == "protections", "embuscade" in {e.kind for e in result.events})

    def test_other_profiles_still_raise(self):
        # Hors de la garde NBL-D70 (ici `trajet-ordinaire/1` et sa base), rien ne change (NBL-D55).
        state = crossing_state()
        fleets = {f.id: f for f in state.fleets}
        worlds = {w.id: w for w in state.worlds}
        moves = ((ROUTE_J, ROUTE_J.path), (MOVE_E, (MOVE_E.target,)))
        self.assertTrue(transit_outside_slice(moves, fleets, worlds))
        self.assertFalse(transit_outside_slice(moves, fleets, worlds, crossings=True))
        self.assertTrue(transit_outside_slice(moves, fleets, worlds | {"M0": replace(worlds["M0"], owner="M", vp=1)},
                                              crossings=True))
        # Le moteur de `trajet-ordinaire/1` lève toujours : `test_route_turn`
        # (`test_arrival_of_foreign_fleet_during_route_is_conservatively_outside_slice`), inchangé.


def edit_events(f):
    return lambda r: replace(r, events=tuple(x for x in (f(e) for e in r.events) if x is not None))


def move_fleet(ident, world):
    """Contrefaçon de la position d'une flotte au cadre « 14 » et aux cadres suivants."""
    def forge(r):
        labels = [p.phase for p in r.phases]
        frames = list(r.phases)
        for i in range(labels.index("14"), len(frames)):
            frames[i] = replace(frames[i], fleets=tuple(replace(f, world=world) if f.id == ident else f
                                                        for f in frames[i].fleets))
        return replace(r, phases=tuple(frames))
    return forge


class CrossedRouteCheckpointTests(unittest.TestCase):
    """NBL-D207 : le point de reprise recalcule les trajets croisés ; contrefaçons refusées."""

    def test_restore_is_exact(self):
        for name, base in bases():
            with self.subTest(name):
                self.assertIsNone(restore_forged(crossing_state(base=base), LOTS_ARRIVAL, lambda r: r))

    def test_forgeries_are_refused(self):
        forges = {
            "saut_retire": edit_events(lambda e: None if e.kind == "saut_trajet" and e.target == "M0"
                                       and e.subject == "FJ" else e),
            "saut_deplace": edit_events(lambda e: replace(e, target="E0") if e.kind == "saut_trajet"
                                        and e.target == "M0" and e.subject == "FJ" else e),
            "trajet_arrete": lambda r: move_fleet("FJ", "M0")(edit_events(
                lambda e: None if e.kind == "saut_trajet" and e.target == "N" else e)(r)),
            "arrivee_deplacee": move_fleet("FE", "N"),
            "deplacement_retire": lambda r: move_fleet("FE", "E0")(edit_events(
                lambda e: None if e.kind == "deplacement" else e)(r)),
            "trajet_vers_E0": move_fleet("FJ", "E0"),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(crossing_state(), LOTS_ARRIVAL, forge), "point_de_reprise_incoherent")

    def test_turn_that_should_have_raised_is_refused(self):
        # Une flotte de M posée sur M0 aurait fait lever le tour : un résultat publié est une contrefaçon. On le
        # fabrique depuis le tour sans elle, en ajoutant la flotte aux cadres.
        from nebula.coloniser import Fleet

        def plant(r):
            # Lot Q, bloc D (Q25, NBL-D246) : vide ou en paix, elle n'interagirait plus ; armée et en guerre, si.
            fm = Fleet("FM", "M", "M0", 1, 0, 0, False)
            return replace(r, phases=tuple(replace(p, fleets=tuple(sorted(p.fleets + (fm,), key=lambda f: f.id)))
                                           for p in r.phases))
        self.assertEqual(restore_forged(crossing_state(), LOTS_ARRIVAL, plant), "point_de_reprise_incoherent")


if __name__ == "__main__":
    unittest.main()
