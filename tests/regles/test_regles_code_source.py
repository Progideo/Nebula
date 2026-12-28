"""Règles relevées dans le code source du programme d'origine (NBL-D436 à NBL-D489)."""

import unittest
from collections import Counter
from dataclasses import replace
from unittest.mock import patch

from nebula.creation.launch import Seat, prepare_start
from nebula.creation.start_balance import surroundings, worth
from nebula.creation.treasure_setup import place_treasures
from nebula.regles import thing_turn as thing
from nebula.regles.combat_turn import split_in_turn
from nebula.regles.conversion import resolve_faith, standing_faiths
from nebula.regles.logistics_turn import fleet_rank
from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.population import shared_opening_losses
from nebula.regles.protection_turn import _halved_protection_losses
from nebula.regles.report_mentions import report_mentions
from nebula.regles.research import CLASSES
from nebula.regles.result import Event, following_snapshot
from nebula.regles.shared_scores import StartingWorldPotential, settle_starting_world_potential
from nebula.regles.state import BombLedger, Converts, Fleet, PopulationCargo, RobotCargo
from nebula.regles.treasure_inventory import SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides import partie_complete_mesure as mesure
from tests.aides.parties import avec, resoudre
from tests.regles import test_regles_moteur_original as moteur_original


A = Action


class SourceCase(moteur_original.OriginalCase):
    def resolve(self, state, *orders):
        return resoudre(state, mesure.frozen(state, orders), mesure.robots_mi_partie.seeded_draws(5))

    def refused(self, state, order):
        return next(o.reason for o in self.resolve(state, order).outcomes if o.id == order.id)

    def points(self, result, player, motive):
        return self.motives(result, player).get(motive, 0)


class FaithTests(SourceCase):

    # NBL-D474
    def test_des_convertis_de_deux_foi_se_departagent_a_l_arrivee(self):
        rival = avec(self.state, players=tuple(replace(p, role="missionnaire") if p.id == self.empire else p for p in self.state.players))
        own = next(w.id for w in self.state.worlds if w.owner == self.missionary)
        rich = dict(population=20, cap=40, industries=15, mp=15)
        for here, winners in ((3, {self.empire, self.missionary}), (12, {self.missionary})):
            found = Counter()
            for seed in range(12):
                with patch.object(self, "state", rival):
                    state = self.build({self.home: rich, own: rich, self.near: dict(self.neutral, vp=0, population=20)},
                                       converts=tuple(sorted((Converts(self.home, self.empire, 9), Converts(self.near, self.missionary, here)), key=lambda c: c.world)))
                order = Order("a", self.empire, A.EMIGRATE_CONVERTS, self.home, self.near, 3)
                result = resoudre(state, mesure.frozen(state, (order,)), mesure.robots_mi_partie.seeded_draws(seed))
                fights = [e for e in result.events if e.kind == "conflit_de_foi"]
                self.assertEqual([(e.phase, e.subject) for e in fights], [("5", self.near)])
                loser, lost = ((self.missionary, here) if fights[0].player == self.empire else (self.empire, 3))
                self.assertIn(Event("5", "convertis_perdus", self.near, loser, fights[0].player, lost), result.events)
                self.assertEqual(next(c.faith for c in result.converts if c.world == self.near), fights[0].player)
                found[fights[0].player] += 1
            self.assertEqual(set(found), winners)


    def test_les_foi_ne_se_departagent_pas_quand_les_robots_l_emportent(self):
        roles = tuple(replace(p, role="missionnaire") if p.id == self.empire else p for p in self.state.players)
        rich = dict(population=20, cap=40, industries=15, mp=15)
        for robots, both in ((3, False), (15, True)):
            with patch.object(self, "state", avec(self.state, players=roles)):
                state = self.build({self.home: rich, self.near: dict(self.neutral, vp=0, population=20), self.factory: dict(population=30, cap=60, industries=30, mp=30)},
                                   converts=tuple(sorted((Converts(self.home, self.empire, 9), Converts(self.near, self.missionary, 8)), key=lambda c: c.world)),
                                   robots=tuple(sorted({*self.state.robots, self.factory})))
            state = avec(state, worlds=tuple(replace(w, links=tuple(sorted({*w.links, end}))) if end else w for w in state.worlds
                                                for end in [{self.factory: self.near, self.near: self.factory}.get(w.id)]))
            result = self.resolve(state, Order("a", self.empire, A.EMIGRATE_CONVERTS, self.home, self.near, 8),
                                  Order("b", self.robotron, A.EMIGRATE_ROBOTS, self.factory, self.near, robots))
            martyrs = {p for p in (self.empire, self.missionary) if self.points(result, p, "martyrs")}
            self.assertEqual((len(martyrs) == 2, any(e.kind == "conflit_de_foi" for e in result.events)), (both, not both))

    def test_les_foi_trop_faibles_sont_ecartees_l_une_apres_l_autre(self):
        for before, after in (((10, 3, 3), (10,)), ((10, 5, 3), (10, 5)), ((30, 10), (30,)), ((31, 11), (31, 11)),
                              ((12, 5, 5, 5, 5), (12, 5, 5, 5, 5)), ((60, 21, 10, 0), (60, 21)), ((4,), (4,)), ((0, 0), ())):
            names = dict(zip("ABCDE", before))
            self.assertEqual(standing_faiths(names), {n: v for n, v in names.items() if v in after and v}, before)
        key = ("jeu", 1, "conversion", "conflit_de_foi", "N", 0)
        certain = lambda *_: self.fail("aucun tirage attendu")
        self.assertEqual(resolve_faith({"A": 10, "B": 3, "C": 3}, 50, key, certain).winner, "A")


class FireTests(SourceCase):
    # NBL-D438
    def test_chaque_tir_marque_ce_qu_il_detruit_a_son_tour(self):
        self.assertEqual(split_in_turn(3, (("a", 2), ("b", 2), ("c", 2))), {"a": 2, "b": 1, "c": 0})
        self.assertEqual(split_in_turn(9, (("a", 2), ("b", 2))), {"a": 2, "b": 2})

    # NBL-D439
    def test_le_tir_conditionnel_ne_repond_que_sur_le_monde_de_l_agression(self):
        ally = next(f.id for f in self.state.fleets if f.owner == self.empire and f.id != self.guard)
        counter = Order("b", self.empire, A.CONDITIONAL_FIRE, self.guard, self.raider)
        attack = Order("a", self.pirate, A.FIRE, self.raider, ally)
        for site, fires in ((self.near, True), (self.far, False)):
            other = next(f.id for f in self.state.fleets if f.owner == self.pirate and f.id != self.raider)
            state = self.build({self.near: self.open, self.far: self.open}, Fleet(self.guard, self.empire, self.near, 9, 0, 0, True),
                               Fleet(ally, self.empire, site, 9, 0, 0, True), Fleet(self.raider, self.pirate, site, 9, 0, 0, True),
                               Fleet(other, self.pirate, self.near, 9, 0, 0, True))
            result = self.resolve(state, attack, replace(counter, target=other))
            self.assertEqual(any(e.kind == "tir_flotte" and e.subject == self.guard for e in result.events), fires, site)

    # NBL-D440
    def test_tirer_sur_ses_propres_populations(self):
        state = self.build({self.home: dict(population=40, cap=60, vp=4)}, Fleet(self.guard, self.empire, self.home, 10, 0, 0, True))
        result = self.play(state, Order("a", self.empire, A.FIRE_POPULATIONS, self.guard))[2]
        # Dix vaisseaux touchent sept fois ; la défense du propriétaire n'en arrête aucun, ses VP passent d'abord.
        self.assertEqual([self.lost(result, kind) for kind in ("perte_vp_combat", "populations_tuees_par_tir")], [4, 3])

    # NBL-D458
    def test_les_vi_et_les_vp_perdent_moitie_moitie(self):
        for before, lost in (((5, 5, 3), (1, 2)), ((0, 5, 3), (0, 3)), ((5, 0, 3), (3, 0)), ((9, 1, 6), (5, 1)), ((2, 9, 8), (2, 6))):
            self.assertEqual(_halved_protection_losses(*before), lost)


class LateAmbushTests(SourceCase):
    # NBL-D436
    def test_un_monde_vide_par_un_tir_embusque_encore_pour_son_proprietaire(self):
        nest = dict(self.open, owner=self.robotron, population=1, industries=0, vi=5, vp=0)
        state = self.build({self.near: nest, self.far: dict(self.open, population=0)},
                           Fleet(self.raider, self.pirate, self.near, 9, 0, 0, True), Fleet(self.guard, self.empire, self.home, 20, 0, 0, True))
        result = self.play(state, Order("a", self.pirate, A.FIRE_POPULATIONS, self.raider),
                           RouteOrder("b", self.empire, A.ROUTE, self.guard, None, None, (self.near, self.far)))[2]
        lost = self.lost(result, "perte_vc_embuscade")
        self.assertGreater(lost, 0)
        self.assertEqual(self.points(result, self.robotron, "vaisseaux_detruits"), 2 * lost)


class ProductionTests(SourceCase):
    # NBL-D443
    def test_un_ordre_trop_grand_prend_ce_qui_reste(self):
        state = self.build({self.home: dict(population=20, cap=60, industries=8, mp=30)})
        built = []
        for amounts in ((8, 0), (5, 99)):
            orders = [Order(f"o{i}", self.empire, action, self.home, target, n) for i, (action, target, n) in enumerate(
                ((A.BUILD_VC, self.guard, amounts[0]), (A.BUILD_VP, None, amounts[1]))) if n]
            _, _, result = self.play(avec(state, fleets=tuple(
                Fleet(f.id, f.owner, self.home, 1, 0, 0, True) if f.id == self.guard else f for f in state.fleets)), *orders)
            built.append(sum(e.amount for e in result.events if e.kind in ("construction_vc", "construction_vp")))
        self.assertEqual(built, [8, 8])

    # NBL-D443
    def test_des_robots_construits_ce_tour_ne_servent_pas_encore(self):
        beyond = self.worlds[self.factory].links[0]
        plant = dict(population=10, cap=60, industries=10, mp=40, mining=True, possession_turns=3, mining_capacity=9)
        state = self.build({self.factory: plant, beyond: dict(self.open, population=0)},
                           Fleet(self.army, self.robotron, self.factory, 1, 0, 0, True))
        build = Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, 6)
        for action, target, kind in ((A.ROBOTS_TO_VC, self.army, "transformer_robots_en_vc"),
                                     (A.ROBOTS_TO_VI, None, "transformer_robots_en_vi"),
                                     (A.ROBOTS_TO_VP, None, "transformer_robots_en_vp")):
            with self.subTest(action=action):
                worlds, _, result = self.play(state, build, Order("b", self.robotron, action, self.factory, target, 16))
                self.assertEqual(self.lost(result, kind), 10)
                self.assertEqual((worlds[self.factory].owner, worlds[self.factory].population), (self.robotron, 6))
        result = self.play(state, replace(build, amount=4), Order("b", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 8),
                           Order("c", self.robotron, A.EMIGRATE_ROBOTS, self.factory, beyond, 6))[2]
        self.assertEqual(self.lost(result, "emigration_robots"), 2)  # Huit des dix robots présents sont déjà des VC.

    # NBL-D444
    def test_ceux_qui_ont_construit_peuvent_partir(self):
        beyond = self.worlds[self.factory].links[0]
        plant = dict(population=30, cap=60, industries=30, mp=40, mining=True, possession_turns=3, mining_capacity=9)
        state = self.build({self.factory: plant, beyond: dict(self.open, population=0)},
                           Fleet(self.army, self.robotron, self.factory, 1, 0, 0, True))
        for leaving in (2, 6):  # Vingt-quatre robots travaillent ou se transforment : ce sont eux qui partent.
            result = self.play(state, Order("a", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 12),
                               Order("b", self.robotron, A.BUILD_VC, self.factory, self.army, 12),
                               Order("c", self.robotron, A.EMIGRATE_ROBOTS, self.factory, beyond, leaving))[2]
            self.assertEqual([e.amount for e in result.events if e.kind == "extraction_mp" and e.subject == self.factory], [9])

    # NBL-D445
    def test_la_part_des_convertis_s_arrondit_vers_le_bas(self):
        state = self.build({self.home: dict(population=20, cap=60, industries=9, mp=30), self.near: dict(self.open, population=0)},
                           converts=(Converts(self.home, self.missionary, 7),))
        result = self.play(state, Order("a", self.empire, A.EMIGRATE_POPULATIONS, self.home, self.near, 5))[2]
        self.assertEqual({c.world: c.count for c in result.converts}[self.near], 1)  # 5 × 7 / 20 = 1,75.

    # NBL-D461
    def test_emigrer_au_dela_du_plafond(self):
        state = self.build({self.home: dict(population=40, cap=60, industries=30, mp=60), self.near: dict(self.open, population=0, cap=5)})
        worlds, _, result = self.play(state, Order("a", self.empire, A.EMIGRATE, self.home, self.near, 25))
        self.assertEqual((worlds[self.near].owner, worlds[self.near].population), (self.empire, 25))
        after_turn = following_snapshot(state, result, "suite")
        after = resoudre(after_turn, mesure.frozen(after_turn, ()), mesure.robots_mi_partie.seeded_draws(3))
        self.assertTrue(any(e.kind == "mortalite_surpopulation" and e.subject == self.near for e in after.events))

    def test_un_habitant_en_trop_sur_deux_meurt(self):
        loss = shared_opening_losses(100, 30, 40, lambda index, bound: index % 2)
        self.assertEqual((loss.nonconverted, loss.converted), (21, 9))
        self.assertEqual(shared_opening_losses(4, 1, 9, None).nonconverted, 0)


class SameTurnTests(SourceCase):
    """Ordre des actes d'un même tour, relevé en rejouant Ombres, Odysse et RECONF (NBL-D478 à NBL-D489)."""

    # NBL-D478
    def test_le_blocus_du_tour_est_celui_de_l_ouverture(self):
        plant = {self.home: dict(population=20, cap=60, industries=8, mp=30, vi=0, vp=0)}
        for peaceful, declared, built in ((True, A.SET_WAR, 8), (False, A.SET_PEACE, 0)):
            state = self.build(plant, Fleet(self.raider, self.pirate, self.home, 500, 0, 0, peaceful))
            result = self.resolve(state, Order("a", self.empire, A.BUILD_VP, self.home, None, 8),
                               Order("b", self.pirate, declared, self.raider))
            self.assertEqual(sum(e.amount for e in result.events if e.kind == "construction_vp"), built)

    # NBL-D479
    def test_le_proprietaire_charge_ses_mp_avant_les_autres(self):
        merchant = self.role["marchand"]
        allies = [f.id for f in self.state.fleets if f.owner == merchant][:2]
        first, second = sorted((f.id for f in self.state.fleets if f.owner == self.empire), key=fleet_rank)[:2]
        for mp, own, others in ((5, (4, 1), 0), (11, (4, 4), 3), (30, (4, 4), 8)):
            state = self.build({self.home: dict(population=20, cap=60, industries=0, mp=mp, mining=False)},
                               *(Fleet(i, self.empire, self.home, 4, 0, 0, True) for i in (first, second)),
                               *(Fleet(i, merchant, self.home, 4, 0, 0, True) for i in allies))
            result = self.resolve(state, Order("0", self.empire, A.GRANT_LOAD_MP, self.empire, merchant),
                               *(Order(f"a{i}", merchant, A.LOAD_MP, i) for i in allies),
                               Order("y", self.empire, A.LOAD_MP, second), Order("z", self.empire, A.LOAD_MP, first))
            got = Counter({e.subject: e.amount for e in result.events if e.kind == "chargement_mp"})
            self.assertEqual((got[first], got[second]), own)
            self.assertEqual(sum(got[i] for i in allies), others)
        self.assertLess(fleet_rank("F9"), fleet_rank("F10"))

    # NBL-D480
    def test_le_premier_ordre_charge_ses_populations_en_entier(self):
        first, second = [f.id for f in self.state.fleets if f.owner == self.empire][:2]
        for order in ((first, second), (second, first)):
            state = self.build({self.home: dict(population=20, cap=60)},
                               *(Fleet(i, self.empire, self.home, 0, 15, 0, True) for i in (first, second)))
            result = self.resolve(state, *(Order(f"o-{i}", self.empire, A.LOAD_POPULATION, i) for i in order))
            car = next(p.car for p in state.players if p.id == self.empire)
            cargo = {c.fleet: c.count for c in result.population_cargo}
            self.assertEqual([cargo.get(i, 0) for i in order], [min(20, 15 * car), 20 - min(20, 15 * car)])

    def test_mp_et_populations_d_une_flotte_suivent_l_ordre_de_saisie(self):
        other = [f.id for f in self.state.fleets if f.owner == self.empire and f.id != self.guard][0]
        crew = lambda i: Fleet(i, self.empire, self.home, 10, 0, 0, True)
        people = lambda i: Order(f"n{i}", self.empire, A.LOAD_POPULATION, i)
        mp = lambda i: Order(f"m{i}", self.empire, A.LOAD_MP, i)
        state = self.build({self.home: dict(population=40, cap=60, industries=0, mp=10, mining=False)}, crew(self.guard), crew(other))
        held = lambda *orders: {c.fleet: c.count for c in self.resolve(state, *orders).population_cargo}
        self.assertEqual(held(people(self.guard), mp(self.guard)), {self.guard: 10})
        # Les deux flottes ont demandé dix MP ; une seule les obtient, l'autre garde pourtant la place.
        self.assertEqual(held(mp(self.guard), mp(other), people(self.guard), people(other)), {})

    # NBL-D481
    def test_seul_le_cadeau_du_proprietaire_leve_l_embuscade(self):
        state = self.build({self.near: self.open, self.far: self.open}, Fleet(self.guard, self.empire, self.home, 20, 0, 0, False),
                           Fleet(self.raider, self.pirate, self.near, 5, 0, 0, False))
        route = RouteOrder("r", self.empire, A.ROUTE, self.guard, None, None, (self.near, self.far))
        for giver, ambushed in ((self.role["marchand"], True), (self.pirate, False)):
            result = self.resolve(state, route, Order("g", giver, A.GIFT_FLEET, self.raider, self.role["marchand"]))
            self.assertEqual(self.lost(result, "perte_vc_embuscade") > 0, ambushed)

    # NBL-D482
    def test_un_tresor_charge_deux_fois_suit_l_ordre_possible_le_plus_recent(self):
        for role, final in (("antiquaire", 1), ("empereur", 0)):
            roles = tuple(replace(p, role=role) if p.id == self.empire else p for p in self.state.players)
            first, second = [f.id for f in self.state.fleets if f.owner == self.empire][:2]
            with patch.object(self, "state", avec(self.state, players=roles)):
                state = self.build({self.home: dict(population=20, cap=60)},
                                   *(Fleet(i, self.empire, self.home, 4, 0, 0, True) for i in (first, second)))
            state = replace(state, treasures=(SpecialTreasurePiece("7", TreasureLocation.WORLD, self.home, SpecialTreasure.THING),))
            result = self.resolve(state, Order("z", self.empire, A.LOAD_TREASURE, "7", first),
                                  Order("a", self.empire, A.LOAD_TREASURE, "7", second))
            held = result.treasures[0]
            self.assertEqual((held.location, held.holder), (TreasureLocation.FLEET, (first, second)[final]))

    # NBL-D483
    def test_la_bombe_rase_le_monde_que_des_robots_viennent_de_prendre(self):
        army = [f.id for f in self.state.fleets if f.owner == self.robotron][:2]
        state = self.build({self.near: dict(self.neutral, vp=0, population=20, industries=0)},
                           *(Fleet(i, self.robotron, self.near, 20, 0, 0, True) for i in army), bombs=BombLedger((army[0],), ()))
        worlds, _, result = self.play(state, Order("a", self.robotron, A.ROBOT_ATTACK, army[1], None, 20),
                                      Order("b", self.robotron, A.DROP_BOMB, army[0]))
        self.assertEqual((worlds[self.near].owner, worlds[self.near].population, worlds[self.near].cap), (None, 0, 0))
        self.assertNotIn(self.near, result.robots)
        self.assertEqual(self.lost(result, "robots_detruits_par_bombe"), 15)

    # NBL-D489
    def test_une_attaque_de_robots_trop_grande_prend_tous_les_vc(self):
        state = self.build({self.near: dict(self.neutral, vp=0, population=0)}, Fleet(self.army, self.robotron, self.near, 7, 0, 0, True))
        result = self.play(state, Order("a", self.robotron, A.ROBOT_ATTACK, self.army, None, 200))[2]
        self.assertEqual(self.lost(result, "attaque_robots"), 14)

    # NBL-D484
    def test_une_flotte_prise_a_l_arrivee_a_vu_le_monde(self):
        state = self.build({self.near: dict(self.open, population=0)}, Fleet(self.scout, self.explorer, self.home, 1, 0, 0, True),
                           Fleet(self.raider, self.pirate, self.near, 60, 0, 0, False))
        _, fleets, result = self.play(state, Order("a", self.explorer, A.MOVE, self.scout, self.near))
        self.assertEqual(fleets[self.scout].owner, self.pirate)
        self.assertIn(self.near, report_mentions(result, self.explorer).described)

    # NBL-D485
    def test_les_vp_tirent_plus_fort_sur_la_foi_du_jihad(self):
        rival = self.empire
        roles = tuple(replace(p, role="missionnaire") if p.id == rival else p for p in self.state.players)
        home = next(w.id for w in self.state.worlds if w.owner == self.missionary)
        with patch.object(self, "state", avec(self.state, players=roles)):
            state = self.build({home: dict(population=90, cap=100, vp=10)}, converts=(Converts(home, rival, 60),))
        declare = Order("a", self.missionary, A.DECLARE_JIHAD, self.missionary, rival)
        fire = Order("b", self.missionary, A.FIRE_VP_CONVERTS, home)
        dead = [self.lost(self.resolve(state, *orders), "convertis_tues_par_tir") for orders in ((fire,), (declare, fire))]
        self.assertGreater(dead[1], dead[0])

    # NBL-D486
    def test_un_monde_vide_de_ses_robots_se_reprend_comme_un_autre(self):
        plant = dict(population=4, cap=60, industries=0, mp=0, mining=True, possession_turns=3, mining_capacity=2)
        state = self.build({self.factory: plant}, Fleet(self.army, self.robotron, self.factory, 9, 0, 0, True),
                           population_cargo=(PopulationCargo(self.army, 4),))
        worlds, _, result = self.play(state, Order("a", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 4),
                                      Order("b", self.robotron, A.UNLOAD_POPULATION, self.army))
        world = worlds[self.factory]
        self.assertEqual((world.owner, world.population, world.mp, world.possession_turns), (self.robotron, 4, 0, 0))
        self.assertNotIn(self.factory, result.robots)

    def test_l_ancien_proprietaire_ne_construit_plus_sur_un_monde_vide(self):
        state = self.build({self.factory: dict(population=20, cap=60, industries=20, mp=40)}, Fleet(self.army, self.robotron, self.factory, 1, 0, 0, True))
        empty = Order("a", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 20)
        for action in (A.RAISE_POPULATION_CAP, A.BUILD_INDUSTRY, A.BUILD_VP, A.BUILD_ROBOTS):
            result = self.resolve(state, empty, Order("b", self.robotron, action, self.factory, None, 1))
            self.assertEqual({o.id: o.reason for o in result.outcomes}["b"], "possession_requise")
        self.play(state, Order("b", self.robotron, A.BUILD_VP, self.factory, None, 1), empty)

    # NBL-D478
    def test_les_morts_de_l_ouverture_ne_reduisent_pas_la_production(self):
        state = self.build({self.home: dict(population=50, cap=10, industries=50, mp=60, vi=0, vp=0)})
        result = self.resolve(state, Order("a", self.empire, A.BUILD_VP, self.home, None, 50))
        self.assertEqual(self.lost(result, "construction_vp"), 50)

    # NBL-D487
    def test_des_renforts_de_robots_occupent_les_robots_libres(self):
        plant = dict(population=10, cap=60, industries=0, mp=0, mining=True, possession_turns=1, mining_capacity=8)
        for landed, mined in ((0, 8), (4, 8), (10, 0)):
            state = self.build({self.factory: plant}, Fleet(self.army, self.robotron, self.factory, 20, 0, 0, True),
                               **(dict(robot_cargo=(RobotCargo(self.army, landed),)) if landed else {}))
            orders = (Order("a", self.robotron, A.UNLOAD_ROBOTS, self.army),) if landed else ()
            self.assertEqual(self.play(state, *orders)[0][self.factory].mp, mined)

    # NBL-D488
    def test_une_flotte_qui_sonde_decharge_encore_toute_sa_cargaison(self):
        car = next(p.car for p in self.state.players if p.id == self.empire)
        ark = Fleet(self.guard, self.empire, self.home, 1, 5, 0, True)
        state = self.build({self.home: dict(population=20, cap=60)}, ark, population_cargo=(PopulationCargo(self.guard, 5 * car + 1),))
        probe, unload = Order("a", self.empire, A.PROBE_VC, self.guard, self.near), Order("b", self.empire, A.UNLOAD_POPULATION, self.guard)
        landed = self.play(state, probe, unload)[2]
        self.assertEqual(self.lost(landed, "dechargement_populations"), 5 * car + 1)
        kept = self.play(state, probe)[2]
        self.assertEqual((self.lost(kept, "perte_n_sondage"), kept.population_cargo[0].count), (1, 5 * car))


class CargoTests(SourceCase):
    # NBL-D446
    def test_un_dechargement_s_arrete_dix_au_dessus_du_plafond(self):
        ark = Fleet(self.guard, self.empire, self.home, 0, 40, 0, True)
        state = self.build({self.home: dict(population=20, cap=25)}, ark, population_cargo=(PopulationCargo(self.guard, 30),))
        result = self.play(state, Order("a", self.empire, A.UNLOAD_POPULATION, self.guard))[2]
        self.assertEqual([c.count for c in result.population_cargo if c.fleet == self.guard], [15])

    # NBL-D447
    def test_un_chargement_peut_vider_le_monde(self):
        state = self.build({self.home: dict(population=20, cap=60)}, Fleet(self.guard, self.empire, self.home, 0, 40, 0, True))
        worlds, _, result = self.play(state, Order("a", self.empire, A.LOAD_POPULATION, self.guard))
        self.assertEqual([c.count for c in result.population_cargo if c.fleet == self.guard], [20])
        self.assertEqual((worlds[self.home].owner, worlds[self.home].population), (None, 0))

    # NBL-D449
    def test_transferer_vers_toute_flotte_en_orbite(self):
        for owner, receiver in ((self.pirate, self.raider), (None, "57-9")):
            state = self.build({}, Fleet(self.guard, self.empire, self.home, 9, 0, 0, True), Fleet(receiver, owner, self.home, 1, 0, 0, owner is not None))
            fleets = self.play(state, Order("a", self.empire, A.TRANSFER_VC, self.guard, receiver, 4))[1]
            self.assertEqual((fleets[self.guard].vc, fleets[receiver].vc, fleets[receiver].owner), (5, 5, owner))

    # NBL-D451
    def test_une_meva_ne_consomme_que_les_places_restantes(self):
        worlds = {self.near: dict(self.open, owner=self.explorer, population=10)}
        state = self.build(worlds, Fleet(self.scout, self.explorer, self.near, 30, 0, 0, True))
        counts = tuple((ident, 5 if ident == self.near else n) for ident, n in state.exploration.counts)
        state = replace(state, exploration=replace(state.exploration, counts=counts))
        kinds = {e.kind: e for e in self.play(state, Order("a", self.explorer, A.MEVA, self.scout, "P", 20))[2].events}
        self.assertEqual(kinds["sacrifice_meva"].amount, 3)


class ScoreTests(SourceCase):
    # NBL-D453 et NBL-D459
    def test_piller_pour_une_autre_classe(self):
        ship = Fleet(self.guard, self.empire, self.near, 9, 0, 0, True)
        plunder = Order("a", self.empire, A.PLUNDER_WORLD, self.near)
        state = self.build({self.near: dict(self.open, owner=self.empire, mp=40, population=20)}, ship)
        self.assertEqual(self.points(self.play(state, plunder)[2], self.empire, "pillages"), -40)

    # NBL-D453
    def test_l_ancien_proprietaire_declare_pilleur_pille_sans_etre_pirate(self):
        taker = Fleet(self.raider, self.missionary, self.near, 9, 0, 0, False)
        plunder = Order("a", self.empire, A.PLUNDER_WORLD, self.near)
        world = {self.near: dict(self.open, owner=self.empire, mp=40, population=20)}
        self.assertEqual(self.refused(self.build(world, taker), plunder), "pillage_monde_non_possede")
        worlds, _, _ = self.play(self.build(world, taker, plunder_grants=((self.missionary, self.empire),)), plunder)
        self.assertEqual(worlds[self.near].owner, self.missionary)


    # NBL-D455
    def test_monde_entierement_converti_quelle_que_soit_la_foi(self):
        full = {self.near: dict(self.open, owner=self.missionary, population=12, cap=12)}
        for count, points in ((12, 20), (5, 0)):
            state = self.build(full, converts=(Converts(self.near, self.missionary, count),))
            base = self.points(self.play(self.build(full))[2], self.missionary, "mondes_convertis")
            self.assertEqual(self.points(self.play(state)[2], self.missionary, "mondes_convertis") - base, points)

    def test_vi_et_vp_observent_le_monde_de_depart_d_un_autre(self):
        world = replace(next(w for w in self.state.worlds if w.id == self.home), owner=self.explorer, vi=0, vp=0)
        starts = {self.home: StartingWorldPotential(self.empire, 500)}

        def share(place):
            (_, award), = settle_starting_world_potential("g", 3, starts, frozenset({self.explorer}), worlds=(place,), fleets=())
            return sum(points for _, points in award.points.points)
        self.assertEqual([share(world), share(replace(world, vp=1)), share(replace(world, vi=1))], [0, 300, 300])


class StartTests(unittest.TestCase):
    # NBL-D466
    def test_ressources_reparties_egalement(self):
        roles = sorted(CLASSES)
        for count in (7, 13):
            start, setup = prepare_start("essai", tuple(Seat(f"c{i}", f"J{i}", roles[i % 7]) for i in range(count)), seed=3)
            worlds = {w.id: w for w in start.worlds}
            fleets = Counter(f.world for f in start.fleets if f.owner is None)
            held = Counter(piece.holder for piece in place_treasures(setup, start))
            near = surroundings(start.galaxy, 2).values()
            self.assertEqual(len(start.fleets), len(start.worlds))
            self.assertEqual(len({sum(fleets[w] for w in names) for names in near}), 1)
            self.assertEqual(len({sum(held[w] for w in names) for names in near}), 1)
            values = [sum(worth(worlds[w], fleets[w]) for w in names) for names in near]
            mean = sum(values) / count
            self.assertTrue(all(0.9 <= v / mean <= 1.1 for v in values), values)


class ThingTests(SourceCase):
    """Chaque action de la Chose, tirages imposés (NBL-D467)."""

    def act(self, action, *more, holder=None, owner=None, **world):
        owner = owner or self.empire
        state = self.build({self.near: dict(self.open, owner=owner if holder is None else holder, population=10, cap=30, **world)})
        worlds, fleets = {w.id: w for w in state.worlds}, {f.id: f for f in state.fleets}
        players, events, rolls = {p.id: p for p in state.players}, [], [1, action - 1, *more]
        piece = SpecialTreasurePiece("200", TreasureLocation.WORLD, self.near, SpecialTreasure.THING)
        before = players[owner]
        found, points = thing.act((piece,), worlds, fleets, players, frozenset(), lambda step, bound: rolls.pop(0),
                                  lambda *event: events.append(event))
        self.assertEqual(rolls, [])
        return found[0], points, worlds[self.near], (before, players[owner]), events

    def test_ressources_du_monde(self):
        for action, name, roll, value in ((1, "industries", 14, 6), (1, "industries", 0, 0), (2, "cap", 0, 10), (3, "population", 39, 29),
                                          (4, "mining_capacity", 10, 5), (14, "vi", 20, 10), (15, "vp", 13, 3)):
            self.assertEqual(getattr(self.act(action, roll)[2], name), value, (name, roll))

    def test_score_et_deplacement(self):
        self.assertEqual([self.act(7, roll)[1] for roll in (0, 1000, 1999)], [-1000, 0, 999])
        piece, points, *_ = self.act(9, 4)
        self.assertNotEqual((piece.holder, points), (self.near, 0))
        self.assertIs(self.state.worlds[0].kind, "ordinaire")

    def test_technologies_sans_depasser_leurs_bornes(self):
        _, _, _, (before, after), _ = self.act(17, 5, 3)
        self.assertEqual(after.car, before.car + 2)
        _, _, _, (before, after), _ = self.act(18, 1, 0)
        self.assertEqual(after.att, max(1, before.att - 2))

    def test_mondes_montres_sauf_a_l_explorateur(self):
        events = self.act(6, 1, 0, 1)[4]
        self.assertEqual([(kind, player) for kind, _, player, _, _ in events], [(thing.SHOWN, self.empire)] * 2)
        self.assertEqual(self.act(6, owner=self.explorer)[4], [])

    def forced(self, action, **steps):
        """Tour puis tour suivant, avec une action imposée à la Chose."""
        steps = {"agir": 1, "action": action - 1, **steps}
        draws = mesure.robots_mi_partie.seeded_draws(5)

        def draw(key, bound):
            return steps.get(key[4], 0) if key[3] == thing.DRAW else draws(key, bound)

        def run(state):
            result = resoudre(state, mesure.frozen(state, ()), draw)
            after = following_snapshot(state, result, "suite")
            resoudre(after, mesure.frozen(after, ()), mesure.robots_mi_partie.seeded_draws(6))
            return after
        return run

    def held(self):
        return dict(treasures=(SpecialTreasurePiece("200", TreasureLocation.WORLD, self.home, SpecialTreasure.THING),))

    def test_la_capacite_miniere_reste_entre_ses_bornes(self):
        world = dict(population=20, cap=60, mining=True, possession_turns=3)
        for capacity, roll, found in ((9, 10, 10), (7, 9, 10), (3, 0, 0)):
            after = self.forced(4, ecart=roll)(self.build({self.home: dict(world, mining_capacity=capacity)}, **self.held()))
            self.assertEqual(next(w.mining_capacity for w in after.worlds if w.id == self.home), found)
        state = self.build({self.home: dict(world, mining_capacity=3)}, **self.held())
        state = replace(state, exploration=replace(state.exploration, mining=((self.home, self.empire, 8),)))
        after = self.forced(4, ecart=0)(state)
        self.assertGreaterEqual(next(w.mining_capacity for w in after.worlds if w.id == self.home), 1)

    def test_une_baisse_de_car_allege_les_flottes(self):
        for people in (0, 15):
            ship = Fleet(self.guard, self.empire, self.home, 0, 10, 30 - people, True)
            cargo = dict(population_cargo=(PopulationCargo(self.guard, people),)) if people else {}
            state = self.build({}, ship, **self.held(), **cargo)
            state = avec(state, players=tuple(replace(p, car=3) if p.id == self.empire else p for p in state.players))
            after = self.forced(17, technologie=5, niveaux=1)(state)
            left = next(f.cargo_mp for f in after.fleets if f.id == self.guard)
            self.assertEqual((left, sum(c.count for c in after.population_cargo)), (20, 0) if not people else (10, 10))

    def test_partie_entiere_a_la_chose(self):
        pieces = (SpecialTreasurePiece("200", TreasureLocation.WORLD, self.home, SpecialTreasure.THING),)
        state, scored = self.build({}, treasures=pieces), 0
        for seed in range(60):
            result = resoudre(state, mesure.frozen(state, ()), mesure.robots_mi_partie.seeded_draws(seed))
            scored += self.points(result, self.empire, "la_chose") != 0
            self.assertEqual(len(result.treasures), 1)
        self.assertGreater(scored, 0)

    def test_chez_un_neutre_elle_part_toujours(self):
        state = self.build({self.near: self.open}, treasures=(
            SpecialTreasurePiece("200", TreasureLocation.WORLD, self.near, SpecialTreasure.THING),))
        places = {resoudre(state, mesure.frozen(state, ()), mesure.robots_mi_partie.seeded_draws(seed)).treasures[0].holder for seed in range(8)}
        self.assertGreater(len(places), 4)


if __name__ == "__main__":
    unittest.main()
