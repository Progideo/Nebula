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

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from tests.regles import test_robotron_cargaison as r8, test_robotron_combat as r2
from tests.regles.test_missionnaire_conversion import war
from tests.regles.test_tours_combines import restore_forged

ROUTE_J = RouteOrder("j1", "J", Action.ROUTE, "FJ", None, None, ("M0", "N"))
MOVE_E = Order("e1", "E", Action.MOVE, "FE", "M0")
ROUTE_E = RouteOrder("e1", "E", Action.ROUTE, "FE", None, None, ("M0", "J0"))
LOTS_ARRIVAL = (("J", (ROUTE_J,)), ("E", (MOVE_E,)))


def crossing_state(*extra, base=r2.STATE, **worlds):
    # FJ (3 VC de J) part de J0 par M0 vers N ; FE (2 VC d'E) part d'E0 vers M0 (ou par M0 vers J0). M0 est à J, qui
    # en connaît les liaisons (dépôt) ; en paix, chacune peut arriver sur un monde que son joueur n'observe pas.
    worlds = {"M0": dict(owner="J")} | worlds
    return r2.setup(war("FJ", "J", "J0", 3, peaceful=True), war("FE", "E", "E0", 2, peaceful=True), *extra,
                    state=base, **worlds)


def bases():
    yield "robotron-combat/1", r2.STATE
    yield "robotron-cargaison/1", r8.STATE
    yield "cargaison-populations/1", replace(r8.STATE, profile=COMPLETE_PROFILE, robot_cargo=(),
                                             population_loading_grants=(), population_unloading_grants=())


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


        # Le moteur de `trajet-ordinaire/1` lève toujours : `test_route_turn`
        # (`test_arrival_of_foreign_fleet_during_route_is_conservatively_outside_slice`), inchangé.


class CrossedRouteCheckpointTests(unittest.TestCase):
    """NBL-D207 : le point de reprise recalcule les trajets croisés ; contrefaçons refusées."""

    def test_restore_is_exact(self):
        for name, base in bases():
            with self.subTest(name):
                self.assertIsNone(restore_forged(crossing_state(base=base), LOTS_ARRIVAL, lambda r: r))


if __name__ == "__main__":
    unittest.main()
