"""Précisions de la FAQ, points du Marchand et points ambigus des règles (NBL-D353 à NBL-D358)."""

import unittest
from dataclasses import replace
from types import SimpleNamespace

from nebula.partie.known_treasures import treasure_destinations, treasure_transfer_limited
from nebula.regles.jihad_turn import Jihad
from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.state import BombLedger, ConvertCargo, Converts, Fleet, PopulationCargo, RobotCargo
from nebula.regles.treasure_inventory import TreasureLocation, load_treasure_piece
from tests.aides import partie_complete_mesure as mesure
from tests.aides.parties import resoudre
from tests.regles import test_neutre_mines_robots as neutre


A = Action


class FaqTests(neutre.RulesCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.merchant, cls.missionary, cls.antiquary = (cls.role[r] for r in ("marchand", "missionnaire", "antiquaire"))
        cls.trader, cls.preacher = (next(f.id for f in cls.state.fleets if f.owner == p)
                                    for p in (cls.merchant, cls.missionary))
        cls.empty = dict(cls.neutral, vp=0, population=5)

    def scores(self, result, player):
        return dict(next(s.motives for s in result.scores if s.player == player))

    def route(self, *path):
        return RouteOrder("r", self.empire, A.ROUTE, self.guard, None, None, path or (self.near, self.far))

    # NBL-D353 — FAQ I05 et J02.
    def test_un_largage_declenche_les_tirs_conditionnels(self):
        bomber = Fleet(self.army, self.robotron, self.near, 10, 0, 0, False)
        watcher = Fleet(self.guard, self.empire, self.near, 10, 0, 0, False)
        reply = Order("c", self.empire, A.CONDITIONAL_FIRE, self.guard, self.army)
        drop = Order("d", self.robotron, A.DROP_BOMB, self.army)
        for owner, fired in ((self.empire, True), (self.pirate, False), (None, False)):
            state = self.build({self.near: dict(self.neutral, owner=owner)}, bomber, watcher,
                               bombs=BombLedger((self.army,), ()))
            result = resoudre(state, mesure.frozen(state, (drop, reply)), mesure.robots_mi_partie.seeded_draws(5))
            self.assertEqual(self.lost(result, "perte_vc_combat") > 0, fired, owner)
            self.assertEqual(self.scores(result, self.robotron)["bombes_larguees"], 200)  # Largage jamais empêché.

    # NBL-D354, étendue au Robotron par NBL-D441.
    def test_populations_tuees_a_bord_sans_penalite_ni_martyr(self):
        cargo = dict(population_cargo=(PopulationCargo(self.preacher, 2),),
                     convert_cargo=(ConvertCargo(self.preacher, self.missionary, 2),))
        target = Fleet(self.preacher, self.missionary, self.near, 4, 0, 0, True)
        for player, fleet in ((self.empire, self.guard), (self.pirate, self.raider), (self.robotron, self.army)):
            state = self.build({self.near: self.empty}, target, Fleet(fleet, player, self.near, 30, 0, 0, False), **cargo)
            _, _, result = self.play(state, Order("a", player, A.FIRE, fleet, self.preacher))
            self.assertEqual(self.lost(result, "populations_detruites_en_cargaison"), 4)
            self.assertEqual(self.scores(result, player).get("populations_detruites", 0), 0)
            self.assertNotIn("martyrs", self.scores(result, self.missionary))

    # NBL-D463 — remplace NBL-D355 sur ce point.
    def test_une_flotte_offerte_n_embusque_pas(self):
        traveller = Fleet(self.guard, self.empire, self.home, 20, 0, 0, False)
        state = self.build({self.near: self.empty, self.far: self.empty}, traveller,
                           Fleet(self.raider, self.pirate, self.near, 5, 0, 0, False))
        _, fleets, result = self.play(state, self.route(),
                                      Order("g", self.pirate, A.GIFT_FLEET, self.raider, self.merchant))
        self.assertEqual(self.lost(result, "perte_vc_embuscade"), 0)
        self.assertGreater(self.lost(self.play(state, self.route())[2], "perte_vc_embuscade"), 0)
        self.assertEqual((fleets[self.raider].owner, fleets[self.raider].peaceful), (self.merchant, True))

    def route_end(self):
        return next(i for i in self.worlds[self.far].links if i not in (self.home, self.near))

    def test_une_flotte_offerte_apres_l_arret_n_annule_pas_le_trajet(self):
        after = self.route_end()
        state = self.build({self.near: self.empty, self.far: self.empty, after: self.empty},
                           Fleet(self.guard, self.empire, self.home, 3, 0, 0, False),
                           Fleet(self.preacher, self.missionary, self.near, 15, 0, 0, False),
                           Fleet(self.raider, self.pirate, self.far, 5, 0, 0, False),
                           Fleet(self.army, self.robotron, self.far, 5, 0, 0, False))
        for gift in ((Order("g", self.pirate, A.GIFT_FLEET, self.raider, self.merchant),), ()):
            orders = (self.route(self.near, self.far, after), Order("m", self.robotron, A.MOVE, self.army, self.near), *gift)
            result = resoudre(state, mesure.frozen(state, orders), mesure.robots_mi_partie.seeded_draws(5))
            stopped = next(f for f in result.final.fleets if f.id == self.guard)
            self.assertEqual((stopped.world, stopped.vc), (self.near, 0))
            self.assertEqual({o.id: o.reason for o in result.outcomes}["r"], "flotte_vide")

    def test_deux_embuscades_se_partagent_la_cargaison_restante(self):
        after = self.route_end()
        traveller = Fleet(self.guard, self.empire, self.home, 60, 0, 10, False)
        state = self.build({self.near: dict(self.empty, vp=5), self.far: self.empty, after: self.empty}, traveller,
                           Fleet(self.army, self.robotron, self.near, 8, 0, 0, False),
                           Fleet(self.raider, self.pirate, self.far, 9, 0, 0, False),
                           population_cargo=(PopulationCargo(self.guard, 35),), robot_cargo=(RobotCargo(self.guard, 15),))
        _, fleets, result = self.play(state, self.route(self.near, self.far, after))
        left = sum(c.count for c in (*result.population_cargo, *result.robot_cargo))
        dead = {k: self.lost(result, f"perte_{k}_embuscade") for k in ("vc", "mp", "n", "r")}
        fleet = fleets[self.guard]
        self.assertEqual((fleet.vc + dead["vc"], fleet.cargo_mp + dead["mp"], left + dead["n"] + dead["r"]), (60, 10, 50))
        self.assertEqual(fleet.cargo_mp + left, fleet.vc)
        self.assertGreater(fleet.cargo_mp, 0)  # Les MP gardent leur part (NBL-D464).
        mine = sum(e.amount for e in result.events if e.kind == "perte_n_embuscade" and e.target == self.army)
        self.assertGreater(mine, 0)
        self.assertEqual(self.scores(result, self.robotron)["populations_detruites"], 0)  # NBL-D441.
        self.assertNotIn("populations_detruites", self.scores(result, self.pirate))

    def test_les_vp_du_missionnaire_convertissent_pas_ses_vi(self):
        own = dict(self.empty, owner=self.missionary, population=40, cap=60)
        gained = {}
        for ships in ("vp", "vi"):
            _, _, result = self.play(self.build({self.near:
                                                 {**own, "vi": 0, "vp": 0, ships: 8}}))
            gained[ships] = {c.world: c.count for c in result.converts}.get(self.near, 0)
        self.assertEqual(gained, {"vp": 2, "vi": 0})

    # NBL-D356 — R02 § VI.4.1 p. 29, § VII.1.2 p. 37, § VII.1.5 p. 40.
    def test_le_jihad_renforce_une_embuscade(self):
        traveller = Fleet(self.guard, self.empire, self.home, 40, 0, 0, False)
        state = self.build({self.near: self.empty, self.far: self.empty}, traveller,
                           Fleet(self.preacher, self.missionary, self.near, 10, 0, 0, False))
        lost = []
        state = replace(state, turn=2)
        for aims in ((), (Jihad(self.missionary, self.empire, 1),)):
            _, _, result = self.play(replace(state, jihad=replace(state.jihad, jihads=aims)), self.route())
            lost.append(self.lost(result, "perte_vc_embuscade"))
        self.assertEqual(lost, [11, 15])  # 20 VC à CAtt 0,61, puis 0,89 (ATT 3, puis 7), DEF 3.
        self.assertEqual(self.scores(result, self.missionary)["destructions_en_jihad"], 30)

    def test_les_populations_a_bord_defendent_et_perissent_en_embuscade(self):
        traveller = Fleet(self.guard, self.empire, self.home, 20, 0, 6, False)
        ambusher = Fleet(self.army, self.robotron, self.near, 8, 0, 0, False)
        worlds = {self.near: self.empty, self.far: self.empty}
        _, fleets, result = self.play(self.build(worlds, traveller, ambusher), self.route())
        self.assertEqual((fleets[self.guard].vc, fleets[self.guard].cargo_mp), (9, 6))
        cargo = dict(population_cargo=(PopulationCargo(self.guard, 8),), robot_cargo=(RobotCargo(self.guard, 4),))
        _, fleets, result = self.play(self.build(worlds, traveller, ambusher, **cargo), self.route())
        fleet, left = fleets[self.guard], sum(c.count for c in (*result.population_cargo, *result.robot_cargo))
        self.assertEqual((fleet.world, fleet.vc, fleet.cargo_mp, left), (self.far, 4, 1, 3))
        dead = {k: self.lost(result, f"perte_{k}_embuscade") for k in ("vc", "mp", "n", "r")}
        self.assertEqual(dead, {"vc": 16, "mp": 5, "n": 6, "r": 3})
        points = self.scores(result, self.robotron)
        # Rien pour ce qui périt à bord (NBL-D441).
        self.assertEqual((points["vaisseaux_detruits"], points["populations_detruites"]), (32, 0))

    # NBL-D357 — R02 § VI.7 p. 35.
    def test_le_marchand_livre_a_un_monde_neutre_ou_pris_dans_le_tour(self):
        trader = Fleet(self.trader, self.merchant, self.near, 9, 0, 9, False)
        unload = Order("u", self.merchant, A.UNLOAD_MP, self.trader, None, 9)
        _, _, result = self.play(self.build({self.near: self.neutral}, trader), unload)
        self.assertEqual(self.scores(result, self.merchant), {"livraisons_mp": 28})  # 2 industries : 4 MP payées.
        shooter = Fleet(self.guard, self.empire, self.near, 40, 0, 0, False)
        worlds, _, result = self.play(
            self.build({self.near: dict(self.neutral, owner=self.pirate, vp=0, industries=3)}, replace(trader, peaceful=True),
                       shooter), unload)
        self.assertEqual(worlds[self.near].owner, self.empire)
        self.assertEqual(self.scores(result, self.merchant), {"livraisons_mp": 42})
        # Son propre monde, même pris ensuite par un autre, ne paie pas.
        _, _, result = self.play(
            self.build({self.near: dict(self.neutral, owner=self.merchant, vp=0)}, replace(trader, peaceful=True), shooter),
            unload)
        self.assertEqual(self.scores(result, self.merchant), {})

    def test_points_des_pc_du_marchand(self):
        trader = Fleet(self.trader, self.merchant, self.near, 6, 0, 6, True)
        unload = Order("u", self.merchant, A.UNLOAD_PC, self.trader, None, 6)
        _, _, result = self.play(self.build({self.near: self.neutral}, trader), unload)
        self.assertEqual(self.scores(result, self.merchant), {"dechargements_pc": 6})
        _, _, result = self.play(self.build({self.near: dict(self.neutral, population=20)}, trader,
                                            converts=(Converts(self.near, self.missionary, 9),)), unload)
        done = self.lost(result, "pc_efficaces")
        self.assertGreater(done, 0)
        self.assertEqual(self.scores(result, self.merchant), {"dechargements_pc": 6 + 14 * done})
        # Un autre joueur déconvertit sans marquer.
        other = Fleet(self.guard, self.empire, self.near, 6, 0, 6, True)
        _, _, result = self.play(self.build({self.near: self.neutral}, other),
                                 Order("u", self.empire, A.UNLOAD_PC, self.guard, None, 6))
        self.assertNotIn("dechargements_pc", self.scores(result, self.empire))


class TreasureTests(unittest.TestCase):
    """NBL-D358, amendée par NBL-D450 : R02 § V.3 pp. 24-25."""
    @classmethod
    def setUpClass(cls):
        import random
        cls.state, _, _ = mesure.make_start(random.Random(11), 11, treasures="mondes")
        cls.role = {p.role: p.id for p in cls.state.players}
        cls.roles = {p.id: p.role for p in cls.state.players}

    def test_un_antiquaire_recoit_de_tous_et_donne_a_tous(self):
        piece, world = self.state.treasures[0], next(w for w in self.state.worlds if w.kind == "ordinaire")
        antiquary, pirate, empire = (self.role[r] for r in ("antiquaire", "pirate", "empereur"))
        fleets = {i: Fleet(i, o, world.id, 1, 0, 0, True) for i, o in (
            ("a1", antiquary), ("a2", antiquary), ("p1", pirate), ("p2", pirate), ("e1", empire))}

        def moves(donor, holder, target):
            place = TreasureLocation.WORLD if holder == world.id else TreasureLocation.FLEET
            worlds = {world.id: replace(world, owner=donor)}
            return load_treasure_piece(replace(piece, location=place, holder=holder), donor, target, worlds, fleets,
                                       self.roles) is not None

        cases = ((pirate, world.id, "p1", True), (pirate, world.id, "a1", True), (pirate, world.id, "e1", False),
                 (pirate, "p1", "p2", False), (pirate, "p1", "a1", True), (pirate, "p1", "e1", False),
                 (antiquary, "a1", "a2", True), (antiquary, "a1", "p1", True), (antiquary, world.id, "p1", True))
        for donor, holder, target, allowed in cases:
            self.assertEqual(moves(donor, holder, target), allowed, (donor, holder, target))

    def test_le_formulaire_n_offre_que_les_destinations_permises(self):
        world = SimpleNamespace(id="W")
        view = SimpleNamespace(worlds=(world,), own_fleets=tuple(SimpleNamespace(id=i, world="W") for i in ("f1", "f2")))
        foreign = (SimpleNamespace(id="g1", world="W", owner="J9"),)
        for role, place, holder, expected in (("pirate", TreasureLocation.FLEET, "f1", ["g1"]),
                                              ("antiquaire", TreasureLocation.FLEET, "f1", ["f2", "g1"]),
                                              ("pirate", TreasureLocation.WORLD, "W", ["f1", "f2", "g1"])):
            piece = SimpleNamespace(location=place, holder=holder, world="W")
            limited = treasure_transfer_limited(role)
            self.assertEqual([f.id for f in treasure_destinations(view, foreign, piece, limited=limited)], expected)


if __name__ == "__main__":
    unittest.main()
