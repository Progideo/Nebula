"""Lot Q, bloc E — dépôt : refus excessifs et fuites (Q27 à Q39, NBL-D250 à NBL-D261).

Le dépôt seul change (NBL-D55) : `parite_fuzz.before_e` rétablit le dépôt d'avant le bloc. Chaque relâchement
n'accepte qu'un sous-cas que la résolution sait résoudre (lot seul, puis trois tours sans ordre, invariant NBL-D70) ;
chaque fuite fermée refuse au dépôt ce que la résolution lèverait. Les mesures massives sont celles de
`tests/gardes_mesure.py` (familles `tout`, `parite`, `parite-pirates`, `dxr`, option `--avant-e`).
"""

import gc
import unittest

from nebula import coloniser as engine
from nebula.coloniser import Action, Fleet, Order, RouteOrder, World
from test_turns import H, TICK
import parties
from parties import avec

PROFILES = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}


def tearDownModule():
    gc.collect()


def world(ident, links, owner=None, population=5, cap=8, industries=0, mp=5, vp=0, vi=0, mining=0):
    return World(ident, tuple(sorted(links)), (1, 2), owner, population, cap, industries, mp, mining, vp, vi)


def deposit(state, player, *orders):
    """Codes d'erreur du vrai dépôt (`GameTurns.submit`) d'une partie ouverte sur l'instantané."""
    app = parties.partie(state, lambda: H - TICK)
    review = app.submit("compte-" + player.lower(), state.turn, tuple(orders)).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def route(ident, fleet, *path, player="A"):
    return RouteOrder(ident, player, Action.ROUTE, fleet, None, None, tuple(path))


class BlockadeBudgetDependentsTests(unittest.TestCase):
    """Q31 (NBL-D261) : dépense sous blocage ; l'ordre d'une autre flotte de l'orbite n'en dépend plus."""

    def test_order_of_another_orbit_fleet(self):
        import test_gardes_relachees as g
        import test_robotron_combat as r2
        state = g.BlockadeBudgetTests.STATE
        state = avec(state, fleets=tuple(sorted(state.fleets + (Fleet("GE", "E", "E0", 2, 0, 0, True),),
                                                   key=lambda f: f.id)))
        orders = (Order("e", "E", Action.BUILD_VP, "E0", None, 2), Order("w", "E", Action.SET_WAR, "GE"))
        self.assertEqual(r2.deposit(state, "E", *orders), set())
        self.assertIsNone(r2.chain(state, orders, 0, 3))
        # Un ordre sur le monde lui-même (conversion des VP construits) en dépend toujours.
        convert = Order("v", "E", Action.VP_TO_VI, "E0", None, 2)
        self.assertIn("budget_sous_blocage_hors_tranche", r2.deposit(state, "E", orders[0], convert))


if __name__ == "__main__":
    unittest.main()
