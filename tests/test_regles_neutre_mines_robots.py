"""NBL-D346 à NBL-D351 : le neutre combat, les mines suivent les règles ordinaires, les robots vont partout (`complet/1`)."""

import random
import unittest
from dataclasses import replace

from nebula._jihad_turn import seed_jihad_ledger
from nebula.coloniser import (
    Action, Fleet, MiningWorld, Order, PopulationCargo, RouteOrder, resolve_turn, retyped_world,
)

import partie_complete_mesure as M

A = Action


class RulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, _, _ = M.make_start(random.Random(11), 11)
        cls.role = {p.role: p.id for p in cls.state.players}
        cls.worlds = {w.id: w for w in cls.state.worlds}
        cls.empire, cls.pirate, cls.robotron = (cls.role[r] for r in ("empereur", "pirate", "robotron"))
        cls.home = next(w.id for w in cls.state.worlds if w.owner == cls.empire)
        cls.near = cls.worlds[cls.home].links[0]
        cls.far = next(i for i in cls.worlds[cls.near].links if i != cls.home)
        cls.factory = next(w.id for w in cls.state.worlds if w.owner == cls.robotron)
        cls.target = cls.worlds[cls.factory].links[0]
        cls.guard, cls.raider, cls.army = (next(f.id for f in cls.state.fleets if f.owner == p)
                                           for p in (cls.empire, cls.pirate, cls.robotron))
        cls.neutral = dict(mining=False, mining_capacity=0, owner=None, population=10, cap=30, industries=2, vi=0, vp=3)
        cls.mine = dict(cls.neutral, mining=True, mining_capacity=2, possession_turns=3, owner=cls.pirate)

    def build(self, worlds, *fleets, **registers):
        changed = tuple(retyped_world(w, **worlds[w.id]) if w.id in worlds else w for w in self.state.worlds)
        moved = {f.id: f for f in self.state.fleets} | {f.id: f for f in fleets}
        return replace(self.state, worlds=changed, fleets=tuple(moved.values()), jihad=seed_jihad_ledger(changed),
                       **registers)

    def play(self, state, *orders):
        """Moteur seul, sans le repli de NBL-D339 : un cas non prévu ferait échouer le test."""
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(5))
        self.assertEqual([o.id for o in result.outcomes if not o.applied], [])
        return ({w.id: w for w in result.final.worlds}, {f.id: f for f in result.final.fleets}, result)

    def lost(self, result, *kinds):
        return sum(e.amount for e in result.events if e.kind in kinds)

    # NBL-D346 — R02 § IV.7 p. 22 ; § VI.1 p. 26.
    def test_les_vc_neutres_bloquent_un_monde_industriel(self):
        guards = [replace(f, vc=0, vt=0, cargo_mp=0) for f in self.state.fleets if f.owner == self.empire]
        active = {}
        for vc in (0, 2, 5):
            _, _, result = self.play(self.build({self.home: dict(vi=0, vp=2)}, *guards,
                                                Fleet("57-9", None, self.home, vc, 0, 0, False)))
            active[vc] = next(w.active for w in result.final.worlds if w.id == self.home)
        self.assertEqual((active[0] - active[2], active[0] - active[5]), (0, 3))  # 2 VP couvrent 2 VC ; 5 VC en bloquent 3.

    # NBL-D347 — R02 § VII.1.1 p. 36, § VII.2 p. 41 ; FAQ.
    def test_tirs_sur_les_protections_les_habitants_et_les_flottes_du_neutre(self):
        shooter = Fleet(self.guard, self.empire, self.near, 10, 0, 0, False)
        state = self.build({self.near: self.neutral}, shooter)
        worlds, _, result = self.play(state, Order("a", self.empire, A.FIRE_PROTECTIONS, self.guard))
        self.assertEqual((worlds[self.near].vp, self.lost(result, "perte_vp_combat")), (0, 3))
        worlds, _, result = self.play(state, Order("a", self.empire, A.FIRE_POPULATIONS, self.guard))
        self.assertEqual(self.lost(result, "populations_tuees_par_tir"), 4)
        target = Fleet("57-9", None, self.near, 5, 0, 0, False)
        _, fleets, result = self.play(self.build({self.near: dict(self.neutral, vp=0)}, shooter, target),
                                      Order("a", self.empire, A.FIRE, self.guard, "57-9"))
        self.assertEqual((fleets["57-9"].vc, self.lost(result, "perte_vc_combat")), (0, 5))

    def test_le_neutre_embusque_un_trajet_sans_marquer(self):
        empty = dict(self.neutral, vp=0, population=5)
        traveller = Fleet(self.guard, self.empire, self.home, 20, 0, 0, False)
        route = RouteOrder("a", self.empire, A.ROUTE, self.guard, None, None, (self.near, self.far))
        for state in (self.build({self.near: dict(empty, vp=4), self.far: empty}, traveller),
                      self.build({self.near: empty, self.far: empty}, traveller,
                                 Fleet("57-9", None, self.near, 4, 0, 0, False))):
            _, fleets, result = self.play(state, route)
            self.assertEqual((fleets[self.guard].world, fleets[self.guard].vc), (self.far, 16))
            self.assertEqual(self.lost(result, "perte_vc_embuscade"), 4)
            self.assertFalse(any(e.kind.startswith("bareme:embuscade") for e in result.events))
        # En paix ou non, sans vaisseau ni protection sur le passage, rien n'arrive.
        _, fleets, _ = self.play(self.build({self.near: empty, self.far: empty}, traveller), route)
        self.assertEqual(fleets[self.guard].vc, 20)

    # NBL-D348 — R02 § III.1.6 p. 8, § VII.1.1 p. 36, § VI.5.1 p. 32.
    def test_une_mine_se_combat_et_se_prend_comme_un_autre_monde(self):
        shooter = Fleet(self.guard, self.empire, self.near, 10, 0, 0, False)
        for action in (A.FIRE_PROTECTIONS, A.FIRE_POPULATIONS):
            worlds, _, _ = self.play(self.build({self.near: self.mine}, shooter),
                                     Order("a", self.empire, action, self.guard))
            taken = worlds[self.near]
            self.assertEqual((type(taken), taken.owner, taken.mining_capacity), (MiningWorld, self.empire, 2), action)
            self.assertLess(taken.possession_turns, 3, action)  # Compteur reparti (D09).
        worlds, _, result = self.play(self.build({self.near: self.mine}, shooter),
                                      Order("a", self.empire, A.FIRE_INDUSTRIES, self.guard))
        self.assertEqual((worlds[self.near].industries, self.lost(result, "industries_detruites_par_tir")), (0, 2))

    def test_robots_sur_une_mine_et_mine_robotisee_sans_reserve(self):
        army = Fleet(self.army, self.robotron, self.target, 12, 0, 0, False)
        worlds, _, result = self.play(self.build({self.target: self.mine}, army),
                                      Order("a", self.robotron, A.ROBOT_ATTACK, self.army, None, 20))
        self.assertEqual((worlds[self.target].owner, worlds[self.target].population), (self.robotron, 18))
        self.assertIn(self.target, result.robots)
        # Cinq robots pour trois industries et une mine : D13 partage, le tour suivant s'ouvre.
        poor = dict(self.mine, owner=self.robotron, population=5, industries=3, vp=0)
        self.play(self.build({self.factory: poor}, robots=(self.factory,)))

    def test_populations_embarquees_et_debarquees_sur_sa_mine(self):
        own = dict(self.mine, owner=self.empire)
        ship = Fleet(self.guard, self.empire, self.near, 6, 0, 0, True)
        _, _, result = self.play(self.build({self.near: own}, ship),
                                 Order("a", self.empire, A.LOAD_POPULATION, self.guard, None, 4))
        self.assertEqual([(c.fleet, c.count) for c in result.population_cargo], [(self.guard, 4)])
        worlds, _, _ = self.play(self.build({self.near: own}, ship, population_cargo=(PopulationCargo(self.guard, 4),)),
                                 Order("a", self.empire, A.UNLOAD_POPULATION, self.guard, None, 4))
        self.assertGreaterEqual(worlds[self.near].population, 14)

    # NBL-D349 — R02 § IV.6 p. 21.
    def test_une_mine_surpeuplee_perd_ses_excedentaires_au_tour_suivant(self):
        full = dict(self.neutral, vp=0, mining_capacity=2, population=3, cap=5)
        worlds, _, _ = self.play(self.build({self.near: full}), Order("a", self.empire, A.EMIGRATE, self.home, self.near, 8))
        self.assertEqual((worlds[self.near].owner, worlds[self.near].population), (self.empire, 11))
        crowded = dict(self.mine, owner=self.empire, population=13, cap=5)
        _, _, result = self.play(self.build({self.near: crowded}))
        self.assertGreater(self.lost(result, "mortalite_surpopulation"), 0)

    # NBL-D350 — R02 § IV.2 p. 15, § VI.5.1 pp. 31-32, § VII.1.4 p. 39, § VII.4 p. 44.
    def test_flotte_entiere_en_robots_et_mp_perdues(self):
        open_world = {self.target: self.neutral}
        attack = Order("a", self.robotron, A.ROBOT_ATTACK, self.army, None, 20)
        worlds, fleets, _ = self.play(self.build(open_world, Fleet(self.army, self.robotron, self.target, 10, 0, 0, False)),
                                      attack)
        self.assertEqual((worlds[self.target].owner, fleets[self.army].vc), (self.robotron, 0))
        _, fleets, result = self.play(self.build(open_world, Fleet(self.army, self.robotron, self.target, 12, 0, 6, False)),
                                      attack)
        self.assertEqual((fleets[self.army].vc, fleets[self.army].cargo_mp), (2, 2))
        self.assertEqual(self.lost(result, "perte_mp_transformation"), 4)

    def test_robots_emigres_chez_un_autre_joueur(self):
        plant = dict(mining=False, mining_capacity=0, owner=self.robotron, population=40, cap=50, industries=30, mp=60)
        victim = dict(self.neutral, owner=self.empire, vp=0)
        worlds, _, result = self.play(
            self.build({self.factory: plant, self.target: victim}, robots=(self.factory,)),
            Order("a", self.robotron, A.EMIGRATE_ROBOTS, self.factory, self.target, 20))
        self.assertEqual(worlds[self.target].owner, self.robotron)
        self.assertEqual(set(result.robots), {self.factory, self.target})

    def test_bombe_de_vingt_cinq_vc_exactement(self):
        _, fleets, result = self.play(self.build({}, Fleet(self.guard, self.empire, self.home, 25, 0, 7, True)),
                                      Order("a", self.empire, A.BUILD_BOMB, self.guard))
        self.assertEqual((fleets[self.guard].vc, fleets[self.guard].cargo_mp), (0, 0))
        self.assertIn(self.guard, result.bombs.fleets)

    # NBL-D351 — R02 § VII.4 p. 44.
    def test_monde_vide_par_son_proprietaire(self):
        small = dict(population=10, cap=30, industries=10, mp=30)
        worlds, _, _ = self.play(self.build({self.home: small, self.near: dict(self.neutral, vp=0)}),
                                 Order("a", self.empire, A.EMIGRATE, self.home, self.near, 10))
        self.assertEqual((worlds[self.home].owner, worlds[self.home].population), (None, 0))
        self.assertEqual(worlds[self.near].owner, self.empire)


class DepositTests(unittest.TestCase):
    """Le dépôt n'annonce plus un refus pour ces ordres."""

    def test_ordres_admis(self):
        RulesTests.setUpClass()
        r = RulesTests("build")
        state, reports, bindings = M.make_start(random.Random(11), 11)
        game = M.Game(state, reports, bindings)
        site = next(w for w in state.worlds if w.owner == r.empire)
        report = game.report(r.empire)
        fleet = next(f for f in report.knowledge.own_fleets if f.vc + f.vt)
        # Une flotte en guerre part vers un monde que le joueur n'a pas observé ce tour.
        seen = {w.id for w in report.knowledge.worlds if w.seen_turn == report.knowledge.turn}
        unseen = next(i for i in site.links if i not in seen)
        accepted, errors = game.submit(r.empire, (Order("g", r.empire, A.SET_WAR, fleet.id),
                                                  Order("d", r.empire, A.MOVE, fleet.id, unseen)))
        self.assertTrue(accepted, errors)


if __name__ == "__main__":
    unittest.main()
