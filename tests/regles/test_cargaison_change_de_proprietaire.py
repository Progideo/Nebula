"""Les populations à bord suivent la flotte piratée ou offerte (NBL-D341, NBL-D342).

R02 § VI.2.2 p. 28 : « Le pirate capture alors toutes les flottes présentes sur le monde avec leur contenu ». La
place est celle du preneur (sa CAR) : les MP et les passagers perdent chacun leur part, au prorata (NBL-D464).
"""
from dataclasses import replace
import json
import unittest

from nebula.partie.checkpoint_format import encode_record, read_value
from nebula.partie.known_fleets import (
    OwnConvertFleet, OwnMixedFleet, carried_converts, carried_people, carried_population, carried_robots,
)
from nebula.partie.turn_records import TurnFlowError
from nebula.regles.orders import Action, Order
from nebula.regles.result import Event
from nebula.regles.state import ConvertCargo, PopulationCargo, RobotCargo
from nebula.regles.state_checks import _check_snapshot
from tests.aides import partie_complete_mesure as mesure
from tests.aides.parties import avec, resoudre
from tests.regles.test_fraudes_et_cas_rares import Bench


class HandedCargoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench = b = Bench()
        cls.P, cls.V, cls.E, cls.Mi = (b.player(r) for r in ("pirate", "marchand", "empereur", "missionnaire"))
        busy = {f.world for f in b.state0.fleets}
        cls.calm = next(w.id for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire"
                        and not w.vi + w.vp + w.population and w.id not in busy)
        cls.draw = staticmethod(mesure.robots_mi_partie.seeded_draws(5))

    def scene(self, owner, taker_vc, *, people=0, converts=0, robots=0, cars=(2, 2), **berth):
        """Flotte chargée de `owner` face à `taker_vc` VC du Pirate en guerre ; `cars` : CAR de `owner`, du Pirate."""
        b = self.bench
        loaded, pirate = b.fleet(owner), b.fleet(self.P)
        cars = {owner: cars[0], self.P: cars[1]}
        fields = {name: (kind(loaded.id, *args),) for name, kind, args, count in (
            ("population_cargo", PopulationCargo, (people,), people),
            ("convert_cargo", ConvertCargo, (owner, converts), converts),
            ("robot_cargo", RobotCargo, (robots,), robots)) if count}
        berths = {loaded.id: {"vc": 2, "vt": 3, "peaceful": True, **berth}, pirate.id: {"vc": taker_vc, "vt": 0}}
        state = avec(b.state0, fleets=tuple(
            replace(f, **{"world": self.calm, "cargo_mp": 0, "peaceful": False, **berths[f.id]})
            if f.id in berths else f for f in b.state0.fleets),
            players=tuple(replace(p, car=cars.get(p.id, p.car)) for p in b.state0.players), **fields)
        _check_snapshot(state)
        return state, loaded.id

    def resolve(self, state, *orders):
        result = resoudre(state, mesure.frozen(state, orders), self.draw)
        _check_snapshot(mesure.nxt(state, result))  # Le tour suivant s'ouvre sur un état valide.
        return result

    def cargo(self, result, ident):
        fleet = next(f for f in result.final.fleets if f.id == ident)
        aboard = [next((e.count for e in entries if e.fleet == ident), 0) for entries in (
            result.population_cargo, result.convert_cargo, result.robot_cargo)]
        return (fleet.owner, fleet.cargo_mp, *aboard)

    def losses(self, result, ident):
        return [(e.phase, e.kind, e.player, e.amount) for e in result.events
                if e.subject == ident and e.kind.endswith(("_changement_proprietaire", "_sans_foi"))]

    def test_flotte_piratee_avec_ses_populations(self):
        state, ident = self.scene(self.V, 40, people=5, cargo_mp=3)
        result = self.resolve(state)
        self.assertIn(Event("piratage", "piratage_flotte", ident, self.P, self.V), result.events)
        self.assertEqual(self.cargo(result, ident), (self.P, 3, 5, 0, 0))
        self.assertEqual(self.losses(result, ident), [])

    def test_place_du_pirate_les_mp_puis_les_populations_au_prorata(self):
        # Place : 2 + 3 × 3 = 11 au Marchand, 2 + 3 × 1 = 5 au Pirate. 1 MP, 6 non-convertis et 4 robots à bord.
        state, ident = self.scene(self.V, 40, people=6, robots=4, cargo_mp=1, cars=(3, 1))
        result = self.resolve(state)
        self.assertEqual(self.cargo(result, ident), (self.P, 0, 3, 0, 2))
        self.assertEqual(self.losses(result, ident), [
            ("piratage", "perte_mp_changement_proprietaire", self.P, 1),
            ("piratage", "perte_populations_changement_proprietaire", self.P, 3),
            ("piratage", "perte_robots_changement_proprietaire", self.P, 2)])
        # Une perte de place n'est pas une destruction : aucun point.
        self.assertFalse([m for s in result.scores for m, points in s.motives
                          if points and ("detruit" in m or "martyr" in m)])

    def test_convertis_a_bord_redeviennent_non_convertis(self):
        state, ident = self.scene(self.Mi, 40, people=1, converts=4)
        result = self.resolve(state)
        self.assertEqual(self.cargo(result, ident), (self.P, 0, 5, 0, 0))
        self.assertEqual(self.losses(result, ident), [("piratage", "convertis_a_bord_sans_foi", self.P, 4)])

    def test_flotte_trop_defendue_garde_tout(self):
        state, ident = self.scene(self.V, 5, people=5, vc=4, peaceful=False)
        self.assertEqual(self.cargo(self.resolve(state), ident), (self.V, 0, 5, 0, 0))

    def test_cadeau_d_une_flotte_chargee(self):
        # Du Marchand (CAR 3, place 11) à l'Empereur (CAR 1, place 5).
        state, ident = self.scene(self.V, 1, people=9, cargo_mp=2, cars=(3, 1))
        state = avec(state, fleets=tuple(replace(f, peaceful=True) if f.world == self.calm else f
                                            for f in state.fleets),
                        players=tuple(replace(p, car=1) if p.id == self.E else p for p in state.players))
        gift = Order("don", self.V, Action.GIFT_FLEET, ident, self.E)
        result = self.resolve(state, gift)
        self.assertEqual(self.cargo(result, ident), (self.E, 1, 4, 0, 0))  # Au prorata (NBL-D464).
        self.assertEqual(self.losses(result, ident), [
            ("17", "perte_mp_changement_proprietaire", self.E, 1),
            ("17", "perte_populations_changement_proprietaire", self.E, 5)])

    def test_convertis_et_robots_dans_la_meme_flotte(self):
        # Une flotte de robots reçue par un Missionnaire charge ses convertis ; le tour suivant s'ouvre (NBL-D342).
        b = self.bench
        fleet = b.fleet(self.Mi)
        berth = {"vc": 5, "vt": 0, "peaceful": True, "cargo_mp": 1}
        fleets = tuple(replace(f, **berth) if f.id == fleet.id else f for f in b.state0.fleets)
        state = avec(b.state0, fleets=fleets, population_cargo=(PopulationCargo(fleet.id, 1),),
                        robot_cargo=(RobotCargo(fleet.id, 1),), convert_cargo=(ConvertCargo(fleet.id, self.Mi, 2),))
        with self.assertRaisesRegex(TurnFlowError, "publiee_differente"):
            mesure.Game(state, self.published(fleet, OwnConvertFleet(fleet.id, fleet.world, 5, 0, 1, True, 1, 2)), b.bindings)
        g = mesure.Game(state, self.published(fleet, OwnMixedFleet(fleet.id, fleet.world, 5, 0, 1, True, 1, 2, 1)), b.bindings)
        error, _ = g.advance(5)
        self.assertIsNone(error)
        report = g.report(self.Mi)
        own = next(f for f in report.knowledge.own_fleets if f.id == fleet.id)
        self.assertEqual((carried_population(own), carried_converts(own), carried_robots(own), carried_people(own)),
                         (1, 2, 1, 4))
        payload = json.loads(json.dumps(report, default=encode_record))
        self.assertEqual(read_value(type(report), payload), report)

    def published(self, fleet, shown):
        """Rapports de départ où le propriétaire de `fleet` la voit telle que `shown`."""
        return tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
            shown if f.id == fleet.id else f for f in r.knowledge.own_fleets))) for r in self.bench.reports)

    def test_revue_monde_offert_au_pirate_puis_tour_sans_ordre(self):
        # Le Pirate reçoit le monde qu'il assiégeait ; sans ordre, il prend la flotte chargée.
        state, ident = self.scene(self.V, 6, people=3)
        self.assertEqual(self.cargo(self.resolve(state), ident), (self.P, 0, 3, 0, 0))


if __name__ == "__main__":
    unittest.main()
