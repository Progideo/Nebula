"""Deux trajets qui se croisent ne se gênent pas : une flotte en mouvement n'embusque pas (R02 § VII.1.5 p. 40 ;
NBL-D206, NBL-D207)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from tests.regles import test_robotron_cargaison as robotron_cargaison, test_robotron_combat as robotron_combat
from tests.regles.test_missionnaire_conversion import war
from tests.regles.test_ordres_de_plusieurs_joueurs import restore_forged

ROUTE_J = RouteOrder("j1", "J", Action.ROUTE, "FJ", None, None, ("M0", "N"))
MOVE_E = Order("e1", "E", Action.MOVE, "FE", "M0")
ROUTE_E = RouteOrder("e1", "E", Action.ROUTE, "FE", None, None, ("M0", "J0"))
LOTS_ARRIVAL = (("J", (ROUTE_J,)), ("E", (MOVE_E,)))


def crossing_state(*extra, base=robotron_combat.STATE, **worlds):
    # FJ (3 VC de J) part de J0 par M0 vers N ; FE (2 VC d'E) part d'E0 vers M0 (ou par M0 vers J0). M0 est à J, qui
    # en connaît les liaisons (dépôt) ; en paix, chacune peut arriver sur un monde que son joueur n'observe pas.
    worlds = {"M0": dict(owner="J")} | worlds
    return robotron_combat.setup(war("FJ", "J", "J0", 3, peaceful=True), war("FE", "E", "E0", 2, peaceful=True), *extra,
                    state=base, **worlds)


def bases():
    yield "robotron-combat/1", robotron_combat.STATE
    yield "robotron-cargaison/1", robotron_cargaison.STATE
    yield "cargaison-populations/1", replace(robotron_cargaison.STATE, profile=COMPLETE_PROFILE, robot_cargo=(),
                                             population_loading_grants=(), population_unloading_grants=())


def where(result, ident):
    return next(f.world for f in result.final.fleets if f.id == ident)


class CrossedRouteTests(unittest.TestCase):
    """Arrivée ou traversée d'un autre joueur sur un monde traversé (NBL-D206)."""

    def test_each_lot_is_accepted_and_resolves_alone(self):
        for name, base in bases():
            state = crossing_state(base=base)
            for pid, lot in LOTS_ARRIVAL:
                with self.subTest(name, pid=pid, order=lot[0].action):
                    self.assertEqual(robotron_cargaison.deposit(state, pid, *lot), set())
                    self.assertIsNone(robotron_combat.chain(state, lot, 0, 3))
            # Le trajet d'E par M0 n'est pas connu de son rapport (M0 non observé) : seulement résolu seul.
            self.assertIsNone(robotron_combat.chain(state, (ROUTE_E,), 0, 3))


        # Le moteur de `trajet-ordinaire/1` lève toujours : `test_route_turn`
        # (`test_arrival_of_foreign_fleet_during_route_is_conservatively_outside_slice`), inchangé.


class CrossedRouteCheckpointTests(unittest.TestCase):
    """Le point de reprise recalcule les trajets croisés ; contrefaçons refusées (NBL-D207)."""

    def test_restore_is_exact(self):
        for name, base in bases():
            with self.subTest(name):
                self.assertIsNone(restore_forged(crossing_state(base=base), LOTS_ARRIVAL, lambda r: r))


if __name__ == "__main__":
    unittest.main()
