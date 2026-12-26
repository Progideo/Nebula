"""NBL-D366 à NBL-D368 : trajets qui repassent à leurs extrémités ou par un trou noir, cargaisons vivantes, bombe et robots
sur une même flotte (`complet/1`)."""

import json
import random
import unittest
from collections import Counter
from dataclasses import replace

from nebula._black_hole_turn import BlackHolePassage
from nebula._checkpoint import _decode, _encode_extra
from nebula._draft_html import _route_form
from nebula._draft_route import RouteSelection, next_steps, route_origin
from nebula.coloniser import (
    ALLIANCES_PROFILE, COMPLETE_PROFILE, Action, BombLedger, Fleet, Order, PopulationCargo, RobotCargo, RouteOrder,
    resolve_turn,
)
from nebula.drafts import Draft, choices
from nebula.knowledge import (
    BlackHoleIntel, Knowledge, OwnBombFleet, OwnLoadedBombFleet, OwnPosturedFleet, WorldDetails,
    WorldIntel, _unload_pool, project_report, validate,
)

import partie_complete_mesure as M
import test_regles_neutre_mines_robots as L1

A = Action


class TripCase(L1.RulesCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.empty = dict(cls.neutral, vp=0, population=5)
        cls.fort = dict(cls.neutral, owner=cls.pirate, vp=4)

    def resolve(self, state, *orders, seed=5):
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(seed))
        return {f.id: f for f in result.final.fleets}, result

    def route(self, *path, fleet=None, player=None):
        return RouteOrder("r", player or self.empire, A.ROUTE, fleet or self.guard, None, None, path)


class ExtremityTests(TripCase):
    # NBL-D436 — R02 § VII.1.5 p. 40 ; un monde de départ ou d'arrivée traversé en route embusque aussi.
    def test_un_depart_retraverse_embusque_mais_pas_l_arrivee(self):
        traveller = Fleet(self.guard, self.empire, self.near, 20, 0, 0, False)
        state = self.build({self.near: self.fort, self.far: self.empty}, traveller)
        fleets, result = self.resolve(state, self.route(self.far, self.near, self.far))
        self.assertEqual((fleets[self.guard].world, fleets[self.guard].vc), (self.far, 16))
        self.assertEqual(self.lost(result, "perte_vc_embuscade"), 4)
        fleets, _ = self.resolve(self.build({self.near: self.fort, self.far: self.empty}, replace(traveller, world=self.far)),
                                 Order("m", self.empire, A.MOVE, self.guard, self.near))
        self.assertEqual(fleets[self.guard].vc, 20)
        # Un monde seulement traversé embusque toujours.
        moved = replace(traveller, world=self.home)
        fleets, _ = self.resolve(self.build({self.near: self.fort, self.far: self.empty}, moved),
                                 self.route(self.near, self.far))
        self.assertEqual(fleets[self.guard].vc, 16)

    def test_deux_trajets_croises_qui_reviennent(self):
        traveller = Fleet(self.guard, self.empire, self.near, 20, 0, 0, False)
        other = Fleet(self.raider, self.pirate, self.far, 9, 0, 0, False)
        waiting = Fleet(self.army, self.robotron, self.near, 7, 0, 0, False)
        state = self.build({self.near: self.fort, self.far: self.empty}, traveller, other, waiting)
        fleets, _ = self.resolve(state, self.route(self.far, self.near, self.far),
                                 RouteOrder("s", self.pirate, A.ROUTE, self.raider, None, None,
                                            (self.near, self.far, self.near)))
        self.assertEqual((fleets[self.guard].vc, fleets[self.raider].vc), (8, 1))  # Chacune subit la flotte et le monde de l'autre.


class BlackHoleRouteTests(TripCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.state, _, _ = M.make_start(random.Random(23), 23)  # Une galaxie qui a des trous noirs.
        cls.worlds = {w.id: w for w in cls.state.worlds}
        role = {p.role: p.id for p in cls.state.players}
        cls.empire, cls.pirate = role["empereur"], role["pirate"]
        cls.guard = next(f.id for f in cls.state.fleets if f.owner == cls.empire)
        cls.hole, cls.edge, cls.before = next(
            (w.id, edge, before) for w in cls.state.worlds if w.kind == "trou_noir" for edge in w.links
            for before in cls.worlds[edge].links
            if "trou_noir" not in (cls.worlds[edge].kind, cls.worlds[before].kind))

    def trip(self, *path, seed=5, people=0, robots=0, mp=0, guard=()):
        ship = Fleet(self.guard, self.empire, self.before, 10, 0, mp, False)
        state = self.build({self.before: self.empty, self.edge: dict(self.empty, **dict(guard))}, ship,
                           population_cargo=(PopulationCargo(self.guard, people),) if people else (),
                           robot_cargo=(RobotCargo(self.guard, robots),) if robots else ())
        return self.resolve(state, self.route(*path), seed=seed)

    # NBL-D367 — R02 § III.3 p. 9 ; NBL-D14.
    def test_le_trajet_s_arrete_au_trou_noir_et_sort_au_hasard(self):
        exits, hulls = set(), set()
        for seed in range(12):
            fleets, result = self.trip(self.edge, self.hole, self.edge, seed=seed)
            passage = next(o.passage for o in result.outcomes if o.id == "r")
            self.assertEqual((passage.entrance, passage.exit), (self.hole, fleets[self.guard].world))
            self.assertEqual(fleets[self.guard].vc, 10 - passage.vc_lost)
            self.assertEqual([e.target for e in result.events if e.kind == "saut_trajet"], [self.edge])
            exits.add(passage.exit)
            hulls.add(passage.vc_lost)
        self.assertGreater(min(len(exits), len(hulls)), 3)

    def test_l_embuscade_precede_le_trou_noir(self):
        fleets, result = self.trip(self.edge, self.hole, guard=dict(owner=self.pirate, vp=4))
        passage = next(o.passage for o in result.outcomes if o.id == "r")
        ambushed = self.lost(result, "perte_vc_embuscade")
        self.assertGreater(ambushed, 0)
        self.assertEqual(fleets[self.guard].vc, 10 - ambushed - passage.vc_lost)
        fleets, result = self.trip(self.edge, self.hole, guard=dict(owner=self.pirate, vp=40))
        self.assertEqual((fleets[self.guard].world, fleets[self.guard].vc), (self.edge, 0))
        self.assertEqual([o.reason for o in result.outcomes if o.id == "r"], ["flotte_vide"])

    def test_la_cargaison_vivante_se_perd_au_prorata_des_mp(self):
        seen = Counter()
        for seed in range(12):
            for path in ((self.edge, self.hole),):
                fleets, result = self.trip(*path, seed=seed, people=3, robots=3, mp=4)
                passage = next(o.passage for o in result.outcomes if o.id == "r")
                room = 10 - passage.vc_lost
                kept = sum(e.count for e in (*result.population_cargo, *result.robot_cargo) if e.fleet == self.guard)
                self.assertEqual(kept + fleets[self.guard].cargo_mp, room)
                self.assertAlmostEqual(kept, .6 * room, delta=1)  # NBL-D464.
                self.assertEqual(passage.people_lost, 6 - kept)
                self.assertEqual(self.lost(result, "perte_n_trou_noir", "perte_r_trou_noir"), 6 - kept)
                seen[bool(passage.people_lost)] += 1
        self.assertEqual(len(seen), 2)

    def test_le_saut_direct_suit_la_meme_regle(self):
        ship = Fleet(self.guard, self.empire, self.edge, 10, 0, 0, False)
        state = self.build({self.edge: self.empty}, ship, population_cargo=(PopulationCargo(self.guard, 10),))
        for seed in range(6):
            fleets, result = self.resolve(state, Order("m", self.empire, A.MOVE, self.guard, self.hole), seed=seed)
            self.assertEqual(sum(e.count for e in result.population_cargo if e.fleet == self.guard),
                             fleets[self.guard].vc)

    def test_le_point_de_reprise_garde_les_pertes(self):
        for lost in (0, 3):
            passage = BlackHolePassage("F", "T", "B", 1, 0, 0, lost)
            raw = json.loads(json.dumps(passage, default=_encode_extra))
            self.assertEqual("people_lost" in raw, bool(lost))
            self.assertEqual(_decode(BlackHolePassage, raw), passage)

    def test_depot_et_formulaire(self):
        view = Knowledge(self.state.game, self.empire, 4, 3, (
            WorldIntel("A", 4, ("B",), None, None), WorldIntel("B", 4, ("A", "T"), None, None), BlackHoleIntel("T", 1),
        ), (OwnPosturedFleet("F", "A", 5, 0, 0, True),), ())
        order = RouteOrder("r", self.empire, A.ROUTE, "F", None, None, ("B", "T"))
        for profile, ok in ((COMPLETE_PROFILE, True), (ALLIANCES_PROFILE, False)):
            refused = {d.code for d in validate(view, profile, (order,)).diagnostics if d.severity == "erreur"}
            self.assertEqual("trajet_non_autorise" not in refused, ok, refused)
            self.assertEqual("T" in next_steps(view, profile, "A", ("B",)), ok)
            self.assertEqual(route_origin(view, profile, RouteSelection("F", ("B", "T")), complete=True) == "A", ok)
        self.assertEqual(next_steps(view, COMPLETE_PROFILE, "A", ("B", "T")), ())
        form = _route_form("/ordres", view, COMPLETE_PROFILE, Draft(0, (), None, "jeton", 4), "A",
                           RouteSelection("F", ("B",)), None)
        self.assertIn("Ajouter l’étape T · Trou noir identifié", form)


class MixedLoadTests(TripCase):
    # NBL-D368 — R02 § V.3 p. 23 : « Il est possible de transporter plusieurs types de cargaison sur la même flotte ».
    def test_une_flotte_chargee_lance_des_robots(self):
        army = Fleet(self.army, self.robotron, self.target, 12, 0, 2, False)
        state = self.build({self.target: dict(self.neutral, owner=self.pirate)}, army,
                           population_cargo=(PopulationCargo(self.army, 6),))
        fleets, result = self.resolve(state, Order("a", self.robotron, A.ROBOT_ATTACK, self.army, None, 16))
        kept = sum(e.count for e in result.population_cargo if e.fleet == self.army)
        self.assertEqual((fleets[self.army].vc, fleets[self.army].cargo_mp, kept), (4, 1, 3))
        self.assertEqual(self.lost(result, "perte_n_transformation"), 3)

    def test_une_flotte_chargee_construit_la_bombe_et_la_porte(self):
        ship = Fleet(self.guard, self.empire, self.home, 30, 0, 0, True)
        state = self.build({}, ship, population_cargo=(PopulationCargo(self.guard, 8),))
        _, result = self.resolve(state, Order("b", self.empire, A.BUILD_BOMB, self.guard))
        self.assertEqual(result.bombs.fleets, (self.guard,))
        self.assertEqual([e.count for e in result.population_cargo if e.fleet == self.guard], [5])
        prior = next(r for r in M.make_start(random.Random(11), 11)[1] if r.knowledge.player == self.empire)
        report = project_report(result, prior.knowledge, prior_names=prior.known_names)
        shown = next(f for f in report.knowledge.own_fleets if f.id == self.guard)
        self.assertEqual((type(shown), shown.population, shown.converts, shown.robots), (OwnLoadedBombFleet, 5, 0, 0))
        self.assertEqual(_decode(OwnLoadedBombFleet, json.loads(json.dumps(shown, default=_encode_extra))), shown)
        # « D x P » ne prend que les populations et les convertis, jamais les robots (même compte que le moteur).
        self.assertEqual(_unload_pool(Action.UNLOAD_POPULATIONS,
                                      OwnLoadedBombFleet("F", "A", 15, 0, 0, True, 2, 1, 4)), 3)
        # Le point de reprise n'écrit pas le type : l'union de `own_fleets` doit rendre la même flotte.
        for cargo in ((5, 0, 0), (0, 3, 0), (0, 0, 2), (1, 3, 2)):
            fleet = OwnLoadedBombFleet("F", "A", 15, 0, 0, True, *cargo)
            view = Knowledge("G", self.empire, 4, 1, (), (fleet,), ())
            self.assertEqual(_decode(Knowledge, json.loads(json.dumps(view, default=_encode_extra))), view)
        # Le tour suivant s'ouvre, et la flotte charge encore puis largue.
        following = replace(state, turn=state.turn, bombs=BombLedger((self.guard,)),
                            population_cargo=(PopulationCargo(self.guard, 5),))
        self.play(following, Order("c", self.empire, A.LOAD_POPULATION, self.guard, None, 2))

    def test_le_formulaire_propose_de_charger_la_flotte_porteuse(self):
        details = WorldDetails(self.empire, 20, 30, 5, 2, 0, 0, 0)
        view = Knowledge(self.state.game, self.empire, 4, 1, (WorldIntel("A", 4, (), None, details),),
                         (OwnBombFleet("F", "A", 5, 0, 0, True),), ())
        offered = {c.action for c in choices(view, "A", COMPLETE_PROFILE, own_role="empereur")}
        self.assertTrue({A.LOAD_POPULATION, A.DROP_BOMB} <= offered, offered)


class EmptiedWorldTests(TripCase):
    # NBL-D369 — R02 § VII.4 p. 44 : « Un monde sans population est toujours neutre ».
    def test_les_ordres_d_un_monde_vide_a_l_ouverture_sont_sans_effet(self):
        state = self.build({self.home: dict(population=1, cap=0, vi=9, vp=9, mp=20, industries=20)})
        for action, target, amount in (
                (A.PROBE_VI, self.near, None), (A.PROBE_VP, self.near, None),
                (A.BUILD_VC, self.guard, 1), (A.RESEARCH_DEP, None, 1), (A.SPY, "1", 1), (A.EMIGRATE, self.near, 1),
                (A.RAISE_POPULATION_CAP, None, 1), (A.BUILD_INDUSTRY, None, 1), (A.FIRE_VI, self.raider, None)):
            _, result = self.resolve(state, Order("o", self.empire, action, self.home, target, amount))
            self.assertEqual([(o.applied, o.reason) for o in result.outcomes], [(False, "possession_requise")], action)
        # NBL-D437 : « Z m » vaut sur tout monde.
        _, result = self.resolve(state, Order("o", self.empire, A.SUPPRESS_AMBUSH, self.home))
        self.assertEqual([o.applied for o in result.outcomes], [True])


if __name__ == "__main__":
    unittest.main()
