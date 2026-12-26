"""NBL-D359 à NBL-D365 : tirs des VI et des VP, tirs conditionnels sur un monde, « Z », espions, statistiques et traces
(`complet/1`)."""

import unittest
from dataclasses import replace

from nebula._checkpoint import _decode, _encode_extra
from nebula.coloniser import (
    COMPLETE_ACTIONS, Action, Converts, Fleet, Order, Resolution, RouteOrder, action_supported, exclusive_conflicts,
    resolve_turn,
)
from nebula.drafts import DRAFT_ACTIONS, choices
from nebula.espionage import Survey, published_survey, spy_error, statistics
from nebula.knowledge import Knowledge, WorldDetails, WorldIntel, preview, project_report, validate
from nebula.report_mentions import FleetTrail

import json
import partie_complete_mesure as M
import test_regles_neutre_mines_robots as L1

A = Action


class TacticsCase(L1.RulesCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.missionary = cls.role["missionnaire"]
        cls.preacher = next(f.id for f in cls.state.fleets if f.owner == cls.missionary)
        cls.empty = dict(cls.neutral, vp=0, population=5)
        cls.fort = dict(cls.neutral, owner=cls.empire, vi=6, vp=10, population=40, cap=60)

    def resolve(self, state, *orders):
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(5))
        return ({w.id: w for w in result.final.worlds}, {f.id: f for f in result.final.fleets}, result,
                {o.id: o.reason for o in result.outcomes})

    def scores(self, result, player):
        return dict(next(s.motives for s in result.scores if s.player == player))

    def own(self, action, target=None, amount=None, ident="v", player=None, world=None):
        return Order(ident, player or self.empire, action, world or self.near, target, amount)


class ShieldFireTests(TacticsCase):
    # NBL-D359 — R02 § VII.1.1 p. 36, § III.5.1 p. 10.
    def test_les_vi_et_les_vp_tirent_comme_des_vc(self):
        raider = Fleet(self.raider, self.pirate, self.near, 30, 0, 0, True)
        state = self.build({self.near: self.fort}, raider)
        alone = {}
        for action in (A.FIRE_VI, A.FIRE_VP):
            _, fleets, result = self.play(state, self.own(action, self.raider))
            alone[action] = 30 - fleets[self.raider].vc
            self.assertEqual(self.lost(result, "perte_vc_combat"), alone[action])
        self.assertTrue(0 < alone[A.FIRE_VI] < alone[A.FIRE_VP])
        for kind, action in (("vi", A.FIRE_VI), ("vp", A.FIRE_VP)):
            ships = self.build({self.near: dict(self.fort, vi=0, vp=0)}, raider,
                               Fleet(self.guard, self.empire, self.near, self.fort[kind], 0, 0, True))
            _, fleets, _ = self.play(ships, Order("f", self.empire, A.FIRE, self.guard, self.raider))
            self.assertEqual(30 - fleets[self.raider].vc, alone[action])

    def test_les_tirs_des_protections_et_d_une_flotte_se_concentrent(self):
        raider = Fleet(self.raider, self.pirate, self.near, 60, 0, 0, True)
        orders = (self.own(A.FIRE_VI, self.raider), self.own(A.FIRE_VP, self.raider, ident="w"),
                  Order("f", self.empire, A.FIRE, self.guard, self.raider))
        ship = Fleet(self.guard, self.empire, self.near, 14, 0, 0, True)
        _, fleets, result = self.play(self.build({self.near: self.fort}, raider, ship), *orders)
        self.assertEqual(self.lost(result, "tir_concentre"), 3)
        # NBL-D383 : chaque tir est arrondi à part, puis les pertes s'ajoutent.
        apart = 0
        for order in orders:
            _, single, _ = self.play(self.build({self.near: self.fort}, raider, ship), order)
            apart += 60 - single[self.raider].vc
        self.assertEqual(60 - fleets[self.raider].vc, apart)
        self.assertEqual(M.oracle_points(self.build({self.near: self.fort}, raider, ship), result), {})

    def test_les_protections_tirent_avant_d_etre_detruites(self):
        attacker = Fleet(self.army, self.robotron, self.near, 200, 0, 0, False)
        worlds, fleets, result = self.play(self.build({self.near: self.fort}, attacker),
                                           self.own(A.FIRE_VP, self.army),
                                           Order("p", self.robotron, A.FIRE_PROTECTIONS, self.army))
        self.assertEqual((worlds[self.near].vi, worlds[self.near].vp), (0, 0))
        self.assertGreater(self.lost(result, "perte_vc_combat"), 0)

    def test_tirs_sans_effet_sans_agression(self):
        raider = Fleet(self.raider, self.pirate, self.near, 30, 0, 0, True)
        reply = Order("c", self.pirate, A.CONDITIONAL_FIRE, self.raider, self.guard)
        ship = Fleet(self.guard, self.empire, self.near, 5, 0, 0, True)
        for change, reason in ((dict(vp=0), "flotte_vide"),
                               (dict(owner=self.missionary), "monde_non_admissible_au_poids_14")):
            state = self.build({self.near: dict(self.fort, **change)}, raider, ship)
            _, _, _, why = self.resolve(state, self.own(A.FIRE_VP, self.raider), reply)
            self.assertEqual(why, {"v": reason, "c": "condition_non_remplie"})
        # Un tir des VP est bien une agression.
        _, _, _, why = self.resolve(self.build({self.near: self.fort}, raider, ship),
                                    self.own(A.FIRE_VP, self.raider), reply)
        self.assertEqual(why, {"v": None, "c": None})

    def test_un_ordre_exclusif_par_groupe_de_protections(self):
        self.assertEqual(exclusive_conflicts((self.own(A.FIRE_VI, "x"), self.own(A.FIRE_VP, "x", ident="w"))), ())
        self.assertEqual(exclusive_conflicts((self.own(A.FIRE_VP, "x"), self.own(A.CONDITIONAL_VP_CONVERTS, ident="w"))),
                         (("v", "w"),))

    # NBL-D361 — R02 § VII.1.1 p. 36 ; § VI.4 p. 29 ; § VII.4 p. 44.
    def test_les_vp_tirent_sur_les_habitants_de_leur_monde(self):
        state = self.build({self.near: self.fort}, converts=(Converts(self.near, self.missionary, 25),))
        worlds, _, result = self.play(state, self.own(A.FIRE_VP_CONVERTS))
        dead = self.lost(result, "convertis_tues_par_tir")
        self.assertGreater(dead, 0)
        self.assertEqual(self.lost(result, "populations_tuees_par_tir"), dead)
        self.assertEqual({c.world: c.count for c in result.converts}[self.near],
                         25 - dead + self.lost(result, "conversion"))
        self.assertEqual(self.scores(result, self.missionary)["martyrs"], 2 * dead)
        self.assertEqual(self.scores(result, self.empire)["populations_detruites"], -dead)
        self.assertEqual(M.oracle_points(state, result), {})
        worlds, _, result = self.play(state, self.own(A.FIRE_VP_NONCONVERTS))
        self.assertEqual({c.world: c.count for c in result.converts}[self.near],
                         25 + self.lost(result, "conversion"))
        self.assertNotIn("martyrs", self.scores(result, self.missionary))

    def test_un_monde_vide_par_ses_vp_devient_neutre(self):
        state = self.build({self.near: dict(self.fort, population=3)})
        worlds, _, result = self.play(state, self.own(A.FIRE_VP_NONCONVERTS))
        self.assertEqual((worlds[self.near].population, worlds[self.near].owner, worlds[self.near].vp), (0, None, 10))
        _, _, _, why = self.resolve(state, self.own(A.FIRE_VP_CONVERTS))
        self.assertEqual(why, {"v": "cible_vide"})

    def test_un_monde_ou_deux_foi_se_rencontrent(self):
        # Une émigration de convertis d'une autre Foi arrive au poids 5 ; les deux Foi se départagent aussitôt (NBL-D474).
        rival = self.role["marchand"]
        roles = tuple(replace(p, role="missionnaire") if p.id == rival else p for p in self.state.players)
        state = replace(self.build(
            {self.near: self.fort, self.home: dict(owner=rival, population=40, mp=30, industries=30, cap=60)},
            converts=tuple(sorted((Converts(self.near, self.missionary, 10), Converts(self.home, rival, 10)),
                                  key=lambda c: c.world))), players=roles)
        landing = Order("e", rival, A.EMIGRATE_CONVERTS, self.home, self.near, 5)
        _, _, result, why = self.resolve(state, landing, self.own(A.FIRE_VP_NONCONVERTS))
        self.assertIsNone(why["v"])
        self.assertGreater(self.lost(result, "populations_tuees_par_tir"), 0)
        self.assertEqual(self.lost(result, "convertis_tues_par_tir"), 0)
        _, _, result, why = self.resolve(state, landing, self.own(A.FIRE_VP_CONVERTS))
        self.assertIsNone(why["v"])
        dead = {e.target: e.amount for e in result.events if e.kind == "convertis_tues_par_tir"}
        self.assertEqual(set(dead), {next(e.player for e in result.events if e.kind == "conflit_de_foi" and e.phase == "5")})
        self.assertEqual(sum(dead.values()), self.lost(result, "populations_tuees_par_tir"))
        self.assertEqual({e.player: e.amount for e in result.events if e.kind == "martyrs_tir_populations"}, dead)

    def test_le_missionnaire_en_jihad_sur_un_monde_corrompu_qu_il_possede(self):
        # NBL-D361 — R02 § VI.4.1 p. 29 : le monde pris d'abord par la cible reste corrompu.
        state = self.build({self.near: dict(self.fort, owner=self.missionary)})
        state = replace(state, jihad=self.build({self.near: self.fort}).jihad)  # L'Empereur, premier propriétaire.
        shot = self.own(A.FIRE_VP_NONCONVERTS, player=self.missionary)
        _, _, result, _ = self.resolve(state, shot, Order("j", self.missionary, A.DECLARE_JIHAD, self.missionary,
                                                          self.empire))
        self.assertEqual(self.scores(result, self.missionary)["destructions_en_jihad"],
                         2 * self.lost(result, "populations_tuees_par_tir"))

    def test_tir_conditionnel_des_vp_sur_les_convertis(self):
        preacher = Fleet(self.preacher, self.missionary, self.near, 10, 0, 0, True)
        ship = Fleet(self.guard, self.empire, self.near, 5, 0, 0, True)
        state = self.build({self.near: self.fort}, preacher, ship, converts=(Converts(self.near, self.missionary, 25),))
        watch = self.own(A.CONDITIONAL_VP_CONVERTS)
        self.assertEqual(self.resolve(state, watch)[3], {"v": "condition_non_remplie"})
        _, _, result = self.play(state, watch, Order("a", self.missionary, A.FIRE, self.preacher, self.guard))
        self.assertGreater(self.lost(result, "convertis_tues_par_tir"), 0)


class ConditionalTests(TacticsCase):
    # NBL-D360 — R02 § VII.1.3 pp. 38-39.
    def setUp(self):
        self.watcher = Fleet(self.raider, self.pirate, self.near, 40, 0, 0, True)
        self.victim = Fleet(self.army, self.robotron, self.near, 9, 0, 0, True)
        self.place = {self.near: self.fort}

    def test_les_tirs_conditionnels_sur_un_monde(self):
        state = self.build(self.place, self.watcher, self.victim)
        for direct, answer in ((A.FIRE_PROTECTIONS, A.CONDITIONAL_PROTECTIONS),
                               (A.FIRE_POPULATIONS, A.CONDITIONAL_POPULATIONS),
                               (A.FIRE_INDUSTRIES, A.CONDITIONAL_INDUSTRIES)):
            wait = Order("c", self.pirate, answer, self.raider)
            self.assertEqual(self.resolve(state, wait)[3], {"c": "condition_non_remplie"})
            # Agression contre un tiers non allié, puis contre l'auteur.
            other = self.own(A.FIRE_VP, self.army)
            self.assertEqual(self.resolve(state, wait, other)[3], {"c": "condition_non_remplie", "v": None})
            shot = self.own(A.FIRE_VI, self.raider)
            worlds, _, _ = self.play(state, wait, shot)
            expected, _, _ = self.play(state, Order("c", self.pirate, direct, self.raider), shot)
            self.assertEqual(worlds[self.near], expected[self.near], answer)

    def test_un_allie_agresse_declenche_le_tir(self):
        state = self.build(self.place, self.watcher, self.victim)
        orders = (Order("c", self.pirate, A.CONDITIONAL_INDUSTRIES, self.raider), self.own(A.FIRE_VP, self.army),
                  Order("d", self.pirate, A.DECLARE_ALLY, self.pirate, self.robotron))
        self.assertEqual(self.resolve(state, *orders)[3]["c"], None)

    def test_un_tir_conditionnel_n_est_pas_une_agression(self):
        ship = Fleet(self.guard, self.empire, self.near, 9, 0, 0, True)
        state = self.build(self.place, self.watcher, ship)
        why = self.resolve(state, Order("c", self.pirate, A.CONDITIONAL_PROTECTIONS, self.raider),
                           self.own(A.CONDITIONAL_VP, self.raider))[3]
        self.assertEqual(set(why.values()), {"condition_non_remplie"})
        # L'Empereur agresse avec ses VI : le tir conditionnel du Pirate part, celui des VP de l'Empereur non.
        why = self.resolve(state, Order("c", self.pirate, A.CONDITIONAL_PROTECTIONS, self.raider),
                           self.own(A.CONDITIONAL_VP, self.raider), self.own(A.FIRE_VI, self.raider, ident="w"))[3]
        self.assertEqual(why, {"c": None, "v": "condition_non_remplie", "w": None})


class AmbushTests(TacticsCase):
    def test_l_ordre_de_l_ancien_proprietaire_n_engage_pas_le_conquerant(self):
        # NBL-D359 : le Robotron prend le monde au poids 5, ses 20 VP embusquent malgré l'ordre du dépossédé.
        beyond = next(i for i in self.worlds[self.target].links if i != self.factory)
        place = dict(self.fort, population=2, vi=0, vp=20)
        state = self.build({self.target: place, beyond: self.empty, self.factory: dict(
            owner=self.robotron, population=60, mp=60, industries=60, cap=80, mining=False, mining_capacity=0)},
            Fleet(self.raider, self.pirate, self.factory, 60, 0, 0, True), robots=(self.factory,))
        moves = (RouteOrder("r", self.pirate, A.ROUTE, self.raider, None, None, (self.target, beyond)),
                 Order("m", self.robotron, A.EMIGRATE_ROBOTS, self.factory, self.target, 40))
        _, plain, _, _ = self.resolve(state, *moves)
        _, fleets, _, why = self.resolve(state, *moves, self.own(A.FIRE_VP_NONCONVERTS, world=self.target))
        self.assertIsNotNone(why["v"])
        self.assertLess(fleets[self.raider].vc, 60)
        self.assertEqual(fleets[self.raider], plain[self.raider])

    def crossing(self, *orders, world=None, third=True):
        traveller = Fleet(self.raider, self.pirate, self.home, 60, 0, 0, False)
        ship = Fleet(self.guard, self.empire, self.near, 8, 0, 0, False)
        other = Fleet(self.army, self.robotron, self.near, 7 if third else 0, 0, 0, False)
        state = self.build({self.near: world or self.fort, self.far: self.empty}, traveller, ship, other)
        route = RouteOrder("r", self.pirate, A.ROUTE, self.raider, None, None, (self.near, self.far))
        result = self.resolve(state, route, *orders)[2]
        return {(e.target, e.amount > 0) for e in result.events if e.kind == "perte_vc_embuscade"}

    # NBL-D359 — R02 § VII.1.5 p. 40 : un tir reçu, même conditionnel, interdit l'embuscade.
    def test_les_protections_qui_ont_un_ordre_de_tir_n_embusquent_pas(self):
        shielded = dict(self.fort, vi=0)
        self.assertIn((self.near, True), self.crossing(world=shielded))
        self.assertNotIn((self.near, True), self.crossing(self.own(A.CONDITIONAL_VP, self.army), world=shielded))
        self.assertIn((self.near, True), self.crossing(self.own(A.CONDITIONAL_VP, self.army)))  # Ses VI embusquent.

    # NBL-D362 — R02 § VII.1.5 p. 40.
    def test_z_n_annule_que_les_embuscades_de_son_auteur(self):
        truce = Order("z", self.empire, A.SUPPRESS_AMBUSHES, self.empire)
        self.assertEqual({t for t, _ in self.crossing(truce)}, {self.army})  # NBL-D437 : même sur son monde.
        elsewhere = dict(self.fort, owner=self.missionary)
        self.assertEqual({t for t, _ in self.crossing(world=elsewhere)}, {self.near, self.guard, self.army})
        self.assertEqual({t for t, _ in self.crossing(truce, world=elsewhere)}, {self.near, self.army})


class SpyTests(TacticsCase):
    def spy(self, category, count, ident="s", player=None, world=None):
        return Order(ident, player or self.empire, A.SPY, world or self.home, category, count)

    # NBL-D363 et NBL-D364 — R02 § IV.4 pp. 18-20.
    def test_sept_espions_donnent_les_valeurs_exactes(self):
        home = {self.home: dict(industries=30, population=50, mp=30, cap=80)}
        state = self.build(home)
        _, _, result = self.play(state, self.spy("2", 4), self.spy("2", 3, "t"), self.spy("6", 1, "u"))
        found = {s.category: s for s in result.surveys}
        real = statistics(result)
        self.assertEqual((found["2"].spies, dict(found["2"].estimates)),
                         (7, {p: s.population for p, s in real.items()}))
        self.assertEqual(sorted(d.key[2] for d in result.draws if d.key[2].startswith("espionnage")),
                         ["espionnage-6"] * (len(real) - 1))
        for player, value in found["6"].estimates:
            exact = real[player].industries
            self.assertLessEqual(abs(value - exact), exact if player != self.empire else 0)
            self.assertLessEqual(2 * abs(value - exact), exact + 1)
        spent = next(w for w in result.phase("3").worlds if w.id == self.home).mp
        self.assertEqual(spent, 30 - 8)

    def test_un_releve_ne_nomme_que_les_joueurs_connus(self):
        self.assertEqual([spy_error(n) for n in (1, 2, 3, 4, 5, 6, 7, 12)], [50, 30, 20, 10, 5, 2, 0, 0])
        survey = Survey("moi", "2", 4, (("a", 453), ("b", 1624), ("c", 896), ("d", 1000), ("moi", 1299)))
        found = published_survey(survey, ("c",))
        self.assertEqual([(e.rank, e.player, e.value) for e in found.entries],
                         [(1, None, 1624), (2, "moi", 1299), (4, "c", 896), (5, None, 453)])
        self.assertEqual((found.error, found.average), (10, 1054))

    def test_le_rapport_porte_les_statistiques_et_le_releve(self):
        state = self.build({self.home: dict(industries=30, population=50, mp=30, cap=80)})
        _, _, result = self.play(state, self.spy("7", 3))
        for player, spied in ((self.empire, 1), (self.pirate, 0)):
            prior = Knowledge(state.game, player, state.turn - 1, 1, (), (), ())
            report = project_report(result, prior)
            self.assertEqual(len(report.surveys), spied)
            stats, mine = report.statistics, [f for f in result.final.fleets if f.owner == player]
            self.assertEqual((stats.worlds, stats.fleets),
                             (sum(w.owner == player for w in result.final.worlds), len(mine)))
            self.assertEqual(stats.ships, sum(f.vc + f.vt for f in mine)
                             + sum(w.vi + w.vp for w in result.final.worlds if w.owner == player))
        text = json.dumps(result, default=_encode_extra)
        self.assertEqual(_decode(Resolution, json.loads(text)), result)
        _, _, quiet = self.play(state)
        self.assertNotIn('"surveys"', json.dumps(quiet, default=_encode_extra))


class TrailTests(TacticsCase):
    # NBL-D365 — R02 p. 53.
    def test_traces_de_depart_de_passage_et_d_arrivee(self):
        traveller = Fleet(self.raider, self.pirate, self.home, 60, 0, 0, False)
        watcher = Fleet(self.guard, self.empire, self.far, 0, 0, 0, True)
        state = self.build({self.near: dict(self.fort, vp=0, vi=0), self.far: self.empty}, traveller, watcher)
        _, _, result = self.play(state, RouteOrder("r", self.pirate, A.ROUTE, self.raider, None, None,
                                                   (self.near, self.far)))
        report = project_report(result, Knowledge(state.game, self.empire, state.turn - 1, 1, (), (), ()))
        trail = lambda world, origin, destination: FleetTrail(self.raider, self.pirate, world, origin, destination)
        self.assertEqual(report.trails, (trail(self.home, None, self.near), trail(self.near, self.home, self.far),
                                         trail(self.far, self.near, None)))
        own = project_report(result, Knowledge(state.game, self.pirate, state.turn - 1, 1, (), (), ()))
        self.assertEqual(own.trails, ())


class DepositTests(TacticsCase):
    def view(self, **details):
        fields = dict(population=40, cap=60, industries=10, mp=10, mining_capacity=0, vp=5, vi=5) | details
        world = WorldIntel("M_1", 4, ("M_2",), None, WorldDetails(self.empire, *fields.values()))
        return Knowledge("g", self.empire, 4, 3, (world, WorldIntel("M_2")), (), ())

    def test_ces_ordres_se_deposent_et_se_proposent_dans_le_seul_profil_complet(self):
        from nebula.knowledge import TotalFleet
        view, profile = self.view(), self.state.profile
        foes = (TotalFleet("F_9", self.pirate, "M_1", 12),)
        offered = {c.action for c in (*choices(view, "M_1", profile, foreign_fleets=foes), *choices(view, None, profile))}
        self.assertLessEqual({A.FIRE_VI, A.FIRE_VP, A.CONDITIONAL_VI, A.CONDITIONAL_VP, A.FIRE_VP_NONCONVERTS, A.SPY,
                              A.SUPPRESS_AMBUSHES}, offered)
        self.assertNotIn(A.FIRE_VP_CONVERTS, offered)
        self.assertLessEqual(COMPLETE_ACTIONS, DRAFT_ACTIONS)
        orders = (self.own(A.FIRE_VI, "F_9", world="M_1"), self.own(A.CONDITIONAL_VP, "F_9", ident="w", world="M_1"),
                  self.own(A.SPY, "8", 4, "s", world="M_1"), Order("z", self.empire, A.SUPPRESS_AMBUSHES, self.empire))
        self.assertTrue(validate(view, profile, orders, foreign_fleets=foes).accepted)
        shown = preview(view, profile, orders, foreign_fleets=foes)
        self.assertEqual(len(shown.certain + shown.conditional), 4)
        for bad in (self.own(A.FIRE_VI, "F_8", world="M_1"), self.own(A.SPY, "8", 11, world="M_1"),
                    self.own(A.SPY, "10", 1, world="M_1"), self.own(A.FIRE_VP_NONCONVERTS, world="M_2")):
            self.assertFalse(validate(view, profile, (bad,), foreign_fleets=foes).accepted, bad)
        self.assertFalse(any(action_supported(M.rm.PROFILE, a) for a in COMPLETE_ACTIONS))


if __name__ == "__main__":
    unittest.main()
