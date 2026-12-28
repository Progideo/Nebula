"""Un trésor suit toujours son support, monde ou flotte, quoi qu'il arrive à celui-ci (NBL-D338).

R02 § III.6 pp. 12–13 : un trésor est posé sur un monde ou porté par une flotte ; ses points vont au propriétaire du
support. Chaque scène lève `contenant_de_tresor_non_statique` dans les profils antérieurs ; ici la pièce ne bouge pas et
ses points sont recalculés sans le moteur (`partie_complete_mesure.oracle_treasures`).
"""
from dataclasses import replace
import random
import unittest

from nebula.regles.orders import Action, Order
from nebula.regles.state import BombLedger
from nebula.regles.treasure_inventory import TreasureLocation
from tests.aides import partie_complete_mesure as mesure
from tests.aides.parties import avec, resoudre


class CarrierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, _, _ = mesure.make_start(random.Random(11), 11, treasures="mondes")
        cls.roles = {p.id: p.role for p in cls.state.players}
        cls.empire = cls.player("empereur")
        cls.home = next(w for w in cls.state.worlds if w.owner == cls.empire)

    @classmethod
    def player(cls, role):
        return next(p for p, r in sorted(cls.roles.items()) if r == role)

    def fleet(self, player):
        return next(f for f in self.state.fleets if f.owner == player)

    def scene(self, location, holder, worlds=None, fleets=None):
        """L'instantané où la première pièce est sur `holder`, avec les mondes et flottes modifiés."""
        first, *rest = self.state.treasures
        self.piece = first.id
        return avec(
            self.state, treasures=(replace(first, location=location, holder=holder), *rest),
            worlds=tuple(replace(w, **(worlds or {}).get(w.id, {})) for w in self.state.worlds),
            fleets=tuple(replace(f, **(fleets or {}).get(f.id, {})) for f in self.state.fleets))

    def resolve(self, state, *orders):
        result = resoudre(state, mesure.frozen(state, orders), mesure.robots_mi_partie.seeded_draws(5))
        self.assertEqual({o.id: o.reason for o in result.outcomes if not o.applied}, {})
        self.assertEqual(mesure.oracle_treasures(state, result), {})
        return result, next(t for t in result.treasures if t.id == self.piece)

    def test_monde_pris_par_emigration(self):
        target = self.home.links[0]
        state = self.scene(TreasureLocation.WORLD, target, {
            target: {"owner": None, "population": 0, "cap": 20, "industries": 0, "vi": 0, "vp": 0, "mining_capacity": 0}})
        result, piece = self.resolve(state, Order("e", self.empire, Action.EMIGRATE, self.home.id, target, 3))
        self.assertEqual((piece.location, piece.holder), (TreasureLocation.WORLD, target))
        self.assertEqual(next(w for w in result.final.worlds if w.id == target).owner, self.empire)

    def test_monde_bombarde(self):
        bomber = self.fleet(self.empire)
        world = next(w for w in self.state.worlds if w.owner not in (None, self.empire))
        state = self.scene(TreasureLocation.WORLD, world.id, fleets={
            bomber.id: {"world": world.id, "vc": 40, "vt": 0, "peaceful": False}})
        state = replace(state, bombs=BombLedger((bomber.id,)))
        result, piece = self.resolve(state, Order("b", self.empire, Action.DROP_BOMB, bomber.id))
        self.assertEqual((piece.location, piece.holder), (TreasureLocation.WORLD, world.id))
        self.assertIsNone(next(w for w in result.final.worlds if w.id == world.id).owner)

    def test_flotte_cedee_et_agrandie(self):
        fleet = self.fleet(self.empire)
        heir = self.player("pirate")
        state = self.scene(TreasureLocation.FLEET, fleet.id, {self.home.id: {"industries": 6, "mp": 20}},
                           {fleet.id: {"world": self.home.id, "vc": 3, "vt": 0}})
        result, piece = self.resolve(state, Order("c", self.empire, Action.BUILD_VC, self.home.id, fleet.id, 2))
        self.assertEqual((piece.location, piece.holder), (TreasureLocation.FLEET, fleet.id))
        self.assertGreater(next(f for f in result.final.fleets if f.id == fleet.id).vc, 3)
        result, piece = self.resolve(state, Order("d", self.empire, Action.GIFT_FLEET, fleet.id, heir))
        self.assertEqual((piece.location, piece.holder), (TreasureLocation.FLEET, fleet.id))
        self.assertEqual(next(f for f in result.final.fleets if f.id == fleet.id).owner, heir)


if __name__ == "__main__":
    unittest.main()
