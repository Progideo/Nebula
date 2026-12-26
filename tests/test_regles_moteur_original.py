"""NBL-D383 à NBL-D401 : règles relevées sur les archives du moteur original (`complet/1`)."""

import json
import unittest
from dataclasses import replace

from nebula._checkpoint import _decode, _encode_extra
from nebula._draft_html import _form
from nebula._draft_web import _order
from nebula.coloniser import (
    Action, ConvertCargo, Converts, Fleet, MiningWorld, Order, PopulationCargo, RobotCargo, resolve_turn,
)
from nebula.drafts import Draft, choices, world_of
from nebula.duel import NavalForce, resolve_ambush_attack, resolve_concentrated, resolve_concentrated_ambush
from nebula.exploration import MevaMinesLedger
from nebula.knowledge import validate
from nebula.mining import transfer_mine

import partie_complete_mesure as M
import test_regles_neutre_mines_robots as L1

A = Action


class OriginalCase(L1.RulesCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.explorer, cls.missionary = cls.role["explorateur"], cls.role["missionnaire"]
        cls.scout = next(f.id for f in cls.state.fleets if f.owner == cls.explorer)
        cls.open = dict(cls.neutral, vp=0)

    def motives(self, result, player):
        return dict(next(s for s in result.scores if s.player == player).motives)

    def advances(self, result):
        return {ident: (owner, advance) for ident, owner, advance in result.exploration.mining}


class FireTests(OriginalCase):
    # NBL-D383 — amende NBL-D11 ; NBL-D12 et la FAQ R-J04 ne changent pas.
    def test_chaque_tir_est_arrondi_puis_les_pertes_s_ajoutent(self):
        shooter, target = NavalForce(1, 0, 0, 25, 40, 1), NavalForce(50, 0, 0, 25, 60, 1)
        self.assertEqual(resolve_concentrated((shooter,) * 4, target)[1].vc_lost, 1)
        self.assertEqual(resolve_concentrated((shooter,) * 4, target, each=True)[1].vc_lost, 4)
        self.assertEqual(resolve_concentrated((shooter,) * 4, replace(target, vc=3), each=True)[1].vc_lost, 3)
        self.assertEqual(resolve_concentrated_ambush((shooter,), target, each=True), resolve_ambush_attack(shooter, target))

    def test_plusieurs_flottes_sur_une_flotte_un_monde_et_ses_protections(self):
        state = self.build({self.near: dict(self.neutral, vi=9, vp=9, population=40, industries=0)},
                           Fleet(self.guard, self.empire, self.near, 1, 0, 0, True),
                           Fleet(self.army, self.robotron, self.near, 1, 0, 0, True),
                           Fleet("57-9", None, self.near, 30, 0, 0, False))
        for action, target, kinds in ((A.FIRE, "57-9", ("perte_vc_combat",)),
                                      (A.FIRE_PROTECTIONS, None, ("perte_vi_combat", "perte_vp_combat")),
                                      (A.FIRE_POPULATIONS, None, ("perte_vp_combat", "populations_tuees_par_tir"))):
            shots = (Order("a", self.empire, action, self.guard, target), Order("b", self.robotron, action, self.army, target))
            both = self.lost(self.play(state, *shots)[2], *kinds)
            self.assertEqual((both, [self.lost(self.play(state, s)[2], *kinds) for s in shots]), (2, [1, 1]), action)

    def test_les_vi_et_les_vp_embusquent_en_deux_tirs(self):
        losses = {}
        for vi, vp in ((1, 0), (0, 1), (1, 1)):
            state = self.build({self.near: dict(self.neutral, vi=vi, vp=vp), self.far: self.open},
                               Fleet(self.guard, self.empire, self.home, 20, 0, 0, False))
            route = L1.RouteOrder("a", self.empire, A.ROUTE, self.guard, None, None, (self.near, self.far))
            losses[vi, vp] = self.lost(self.play(state, route)[2], "perte_vc_embuscade")
        self.assertEqual(losses[1, 1], losses[1, 0] + losses[0, 1])


class BuildTests(OriginalCase):
    # NBL-D384 — R02 § IV.1 p. 13.
    def test_construire_sur_la_flotte_d_un_autre_joueur_ou_du_neutre(self):
        for owner in (self.pirate, None):
            state = self.build({}, Fleet(self.raider, owner, self.home, 1, 0, 0, owner is not None))
            for action, field in ((A.BUILD_VC, "vc"), (A.BUILD_VT, "vt")):
                order = Order("a", self.empire, action, self.home, self.raider, 2)
                _, fleets, _ = self.play(state, order)
                built = fleets[self.raider]
                self.assertEqual((built.owner, getattr(built, field)), (owner, 3 if field == "vc" else 2))
        away = self.build({}, Fleet(self.raider, self.pirate, self.near, 1, 0, 0, True))
        with self.assertRaisesRegex(Exception, "construction_source_ou_flotte_invalide"):
            self.play(away, Order("a", self.empire, A.BUILD_VC, self.home, self.raider, 2))

    # NBL-D389 — R02 § VI.5.1 pp. 31-32 ; population et robots des cas réels, croissance mise à part.
    def test_robots_construits_sur_son_monde_humain(self):
        for people, robots, left, robotized in ((38, 3, 26, False), (16, 3, 4, False), (18, 1, 14, False),
                                                (5, 3, 2, True), (1, 1, 1, True)):
            state = self.build({self.factory: dict(population=people, cap=people, industries=9, mp=9)}, robots=())
            worlds, _, result = self.play(state, Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, robots))
            site = worlds[self.factory]
            self.assertEqual((site.owner, self.factory in result.robots), (self.robotron, robotized), people)
            self.assertEqual(site.population, min(people, left + result_growth(result, self.factory)))
            self.assertEqual(self.motives(result, self.robotron)["populations_detruites"], 2 * min(people, 4 * robots))

    def test_robots_construits_quand_des_populations_arrivent(self):
        second = dict(self.open, owner=self.robotron, population=20, cap=30, industries=9, mp=9)
        state = self.build({self.factory: dict(population=4, cap=30, industries=9, mp=9), self.target: second}, robots=())
        worlds, _, result = self.play(state, Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, 1),
                                      Order("b", self.robotron, A.EMIGRATE, self.target, self.factory, 6))
        self.assertEqual(self.lost(result, "populations_tuees"), 4)
        self.assertEqual(worlds[self.factory].population, 6 + result_growth(result, self.factory))

    # NBL-D392 — des VC versés aux protections d'un monde neutre l'empêchent d'être pris.
    def test_verser_des_protections_a_un_monde_neutre(self):
        state = self.build({self.near: self.open}, Fleet(self.guard, self.empire, self.near, 9, 0, 0, False),
                           Fleet(self.raider, self.empire, self.near, 0, 0, 0, False))
        worlds, _, _ = self.play(state)
        self.assertEqual(worlds[self.near].owner, self.empire)
        for action, stock in ((A.TRANSFER_VC_TO_VI, (1, 0)), (A.TRANSFER_VC_TO_VP, (0, 1))):
            worlds, fleets, _ = self.play(state, Order("a", self.empire, action, self.guard, None, 1))
            site = worlds[self.near]
            self.assertEqual((site.owner, site.vi, site.vp, fleets[self.guard].vc), (None, *stock, 8))
            # Un seul joueur en guerre, mais les protections du neutre comptent : l'enveloppe vide devient neutre.
            self.assertIsNone(fleets[self.raider].owner)


def result_growth(result, world):
    return sum(e.amount for e in result.events if e.kind == "croissance" and e.subject == world)


class EconomyTests(OriginalCase):
    # NBL-D385.
    def test_un_monde_neutre_ne_croit_pas(self):
        worlds, _, _ = self.play(self.build({self.near: dict(self.neutral, population=10)}))
        self.assertEqual(worlds[self.near].population, 10)
        worlds, _, _ = self.play(self.build({self.near: dict(self.neutral, population=10, owner=self.empire)}))
        self.assertEqual(worlds[self.near].population, 11)

    # NBL-D386 — amende NBL-D09.
    def test_le_compteur_d_une_mine_prise_repart_de_zero(self):
        taker = Fleet(self.guard, self.empire, self.near, 9, 0, 0, False)
        worlds, _, _ = self.play(self.build({self.near: dict(self.mine, vp=0)}, taker))
        self.assertEqual((worlds[self.near].owner, worlds[self.near].possession_turns), (self.empire, 0))
        free = dict(self.open, mining_capacity=2)
        worlds, _, _ = self.play(self.build({self.near: free}), Order("a", self.empire, A.EMIGRATE, self.home, self.near, 1))
        self.assertEqual((worlds[self.near].owner, worlds[self.near].possession_turns), (self.empire, 0))

    def test_un_monde_offert_extrait_ses_mp(self):
        own = dict(self.mine, owner=self.empire, mp=5)
        worlds, _, _ = self.play(self.build({self.near: own}), Order("a", self.empire, A.GIFT_WORLD, self.near, self.pirate))
        site = worlds[self.near]
        self.assertEqual((site.owner, site.mp, site.possession_turns), (self.pirate, 7, 0))

    # NBL-D387 — amende NBL-D08 et NBL-D13.
    def test_extraction_avant_les_naissances_et_industries_actives(self):
        poor = dict(self.mine, owner=self.empire, population=10, industries=11, mp=20, mining_capacity=10)
        worlds, _, result = self.play(self.build({self.near: poor}), Order("a", self.empire, A.BUILD_VP, self.near, None, 2))
        site = worlds[self.near]
        self.assertEqual((self.lost(result, "extraction_mp"), site.mp), (8, 26))  # 10 habitants, 2 au travail.
        self.assertEqual((site.population, site.active), (11, 11))

    # NBL-D388 — amende NBL-D337.
    def test_la_bombe_rase_la_capacite_miniere(self):
        state = self.build({self.near: self.mine}, Fleet(self.guard, self.empire, self.near, 9, 0, 0, False),
                           bombs=replace(self.state.bombs, fleets=(self.guard,)),
                           exploration=replace(self.state.exploration, mining=((self.near, self.pirate, 3),)))
        worlds, _, result = self.play(state, Order("a", self.empire, A.DROP_BOMB, self.guard))
        self.assertEqual((worlds[self.near].mining_capacity, self.advances(result)), (0, {}))


class MiningAdvanceTests(OriginalCase):
    # NBL-D390 — amende NBL-D41, NBL-D42 et NBL-D44. Capacités, compteurs et VC des cas réels.
    def test_gain_des_cas_reels(self):
        for turns, counted, now, before, after in ((0, 0, 5, 0, 2), (0, 0, 7, 0, 3), (9, 5, 2, 5, 6), (2, 0, 4, 3, 5),
                                                   (2, 1, 1, 2, 3), (8, 0, 7, 4, 7), (15, 0, 7, 4, 7)):
            self.assertEqual(transfer_mine(before, turns, 3 * counted, 3 * (counted + now)), (after, 0))
        self.assertEqual(transfer_mine(0, 0, 0, 6), (0, 6))  # Aucun multiple franchi : le preneur garde l'avance.
        self.assertEqual(transfer_mine(9, 6, 0, 24), (10, 0))

    def meva(self, amount, world, *others, orders=(), mining=()):
        scout = Fleet(self.scout, self.explorer, self.near, 9, 0, 0, True)
        state = self.build({self.near: world}, scout, *others,
                           exploration=replace(self.state.exploration, mining=mining))
        worlds, _, result = self.play(state, Order("m", self.explorer, A.MEVA, self.scout, "CM", amount), *orders)
        return worlds[self.near], self.advances(result), state, result

    def test_monde_neutre(self):
        site, advances, state, result = self.meva(5, self.open)
        self.assertEqual((site.owner, site.mining_capacity, advances), (None, 2, {self.near: (None, 15)}))
        ledger = result.exploration
        self.assertEqual(_decode(MevaMinesLedger, json.loads(json.dumps(ledger, default=_encode_extra))), ledger)
        # Les VC déjà comptés le restent tant que le monde est neutre : 15 + 6 = 21, un multiple de plus.
        after = replace(state, exploration=ledger, turn=state.turn,
                        worlds=tuple(site if w.id == site.id else w for w in state.worlds))
        worlds, _, again = self.play(after, Order("m", self.explorer, A.MEVA, self.scout, "CM", 2))
        self.assertEqual((worlds[self.near].mining_capacity, self.advances(again)), (3, {self.near: (None, 21)}))

    def test_monde_pris_au_meme_tour(self):
        taker = Fleet(self.guard, self.empire, self.near, 30, 0, 0, False)
        site, advances, _, _ = self.meva(5, self.open, taker)
        self.assertEqual((type(site), site.owner, site.mining_capacity, site.possession_turns, advances),
                         (MiningWorld, self.empire, 2, 0, {}))
        site, advances, _, _ = self.meva(2, self.open, taker)
        self.assertEqual((site.owner, site.mining_capacity, advances), (self.empire, 0, {self.near: (self.empire, 6)}))
        settler = Order("e", self.empire, A.EMIGRATE, self.home, self.near, 1)
        site, advances, _, _ = self.meva(7, self.open, orders=(settler,))
        self.assertEqual((site.owner, site.mining_capacity, site.possession_turns, advances), (self.empire, 3, 0, {}))

    def test_monde_offert_au_meme_tour(self):
        own = dict(self.mine, owner=self.empire, mining_capacity=3, possession_turns=2, mp=0)
        site, advances, _, result = self.meva(4, own, orders=(Order("g", self.empire, A.GIFT_WORLD, self.near, self.pirate),))
        self.assertEqual((site.owner, site.mining_capacity, site.possession_turns, site.mp), (self.pirate, 5, 0, 5))
        self.assertEqual((advances, self.lost(result, "augmentation_capacite_miniere")), ({}, 2))

    def test_monde_garde_sans_changement(self):
        own = dict(self.mine, owner=self.empire, mining_capacity=2, possession_turns=3)
        site, advances, _, _ = self.meva(2, own)
        self.assertEqual((site.mining_capacity, site.possession_turns, advances), (3, 4, {self.near: (self.empire, 6)}))


class GiftTests(OriginalCase):
    # NBL-D452 — remplace NBL-D391.
    def test_une_flotte_offerte_peut_etre_prise_avant(self):
        hunter = Fleet(self.raider, self.pirate, self.near, 40, 0, 0, False)
        gift = Order("g", self.empire, A.GIFT_FLEET, self.guard, self.robotron)
        for ships in (0, 2):
            state = self.build({self.near: self.open}, hunter, Fleet(self.guard, self.empire, self.near, ships, 0, 0, False))
            _, fleets, _ = self.play(state)
            self.assertEqual(fleets[self.guard].owner, self.pirate)  # Sans cadeau, elle est prise.
            result = resolve_turn(state, M.frozen(state, (gift,)), M.rm.seeded_draws(5))
            fleet = next(f for f in result.final.fleets if f.id == self.guard)
            self.assertEqual((fleet.owner, [o.applied for o in result.outcomes]), (self.pirate, [False]))
        safe = self.build({self.near: self.open}, Fleet(self.guard, self.empire, self.near, 2, 0, 0, False))
        self.assertEqual(self.play(safe, gift)[1][self.guard].owner, self.robotron)


class ScoreTests(OriginalCase):
    # NBL-D393 — amende NBL-D36.
    def test_l_explorateur_ne_marque_que_les_mondes_decrits(self):
        _, _, result = self.play(self.state)
        entry = next(e for e in result.exploration.explorers if e.player == self.explorer)
        before = next(e for e in self.state.exploration.explorers if e.player == self.explorer)
        self.assertEqual(set(entry.localized), set(before.localized))  # Rien de neuf : aucun voisin cité ne compte.
        scout = Fleet(self.scout, self.explorer, self.near, 9, 0, 0, True)
        _, _, result = self.play(self.build({}, scout))
        entry = next(e for e in result.exploration.explorers if e.player == self.explorer)
        gained = set(entry.localized) - set(before.localized)
        self.assertEqual(gained, {self.near} - set(before.localized))
        self.assertEqual(self.motives(result, self.explorer)["localisations"], 20 * len(gained))

    # NBL-D394 — amende NBL-D111 et NBL-D133.
    def test_populations_et_convertis_a_bord_comptent(self):
        ship = Fleet(self.guard, self.empire, self.home, 0, 30, 0, True)
        dry = self.motives(self.play(self.build({}, ship))[2], self.empire)["populations"]
        full = self.build({}, ship, population_cargo=(PopulationCargo(self.guard, 20),))
        self.assertEqual(self.motives(self.play(full)[2], self.empire)["populations"], dry + 2)
        carrier = next(f for f in self.state.fleets if f.owner == self.missionary)
        ark = replace(carrier, vc=0, vt=30, cargo_mp=0)
        dry = self.motives(self.play(self.build({}, ark))[2], self.missionary)["convertis"]
        full = self.build({}, ark, convert_cargo=(ConvertCargo(ark.id, self.missionary, 20),))
        self.assertEqual(self.motives(self.play(full)[2], self.missionary)["convertis"], dry + 2)


class CargoRightTests(OriginalCase):
    # NBL-D396 — R02 § V.3 p. 24 ; amende NBL-D121, NBL-D131, NBL-D135 et NBL-D137.
    def setUp(self):
        self.ark = Fleet(self.scout, self.missionary, self.home, 9, 0, 0, True)
        self.flock = {self.home: dict(population=20, cap=60)}
        self.faithful = dict(converts=(Converts(self.home, self.missionary, 8),))

    def grants(self, *players):
        rights = tuple(sorted((self.empire, p) for p in players))
        return dict(population_loading_grants=rights, population_unloading_grants=rights)

    def refused(self, state, order):
        result = resolve_turn(state, M.frozen(state, (order,)), M.rm.seeded_draws(5))
        return next(o.reason for o in result.outcomes if o.id == order.id)

    def held(self, result):
        return tuple(sum(c.count for c in cargo) for cargo in (result.population_cargo, result.convert_cargo))

    def test_charger_chez_un_joueur_qui_l_autorise(self):
        for action, held in ((A.LOAD_CONVERTS, (0, 5)), (A.LOAD_POPULATIONS, (3, 2)), (A.LOAD_POPULATION, (5, 0))):
            order = Order("a", self.missionary, action, self.scout, None, 5)
            state = self.build(self.flock, self.ark, **self.faithful, **self.grants(self.missionary))
            self.assertEqual(self.held(self.play(state, order)[2]), held, action)
            closed = self.build(self.flock, self.ark, **self.faithful)
            self.assertEqual(self.refused(closed, order), "autorisation_chargement_populations_requise")

    def test_les_convertis_restent_reserves_a_leur_missionnaire(self):
        state = self.build(self.flock, Fleet(self.raider, self.pirate, self.home, 9, 0, 0, True), **self.faithful,
                           **self.grants(self.pirate))
        self.assertEqual(self.refused(state, Order("a", self.pirate, A.LOAD_CONVERTS, self.raider, None, 5)),
                         "convertis_reserves_au_missionnaire")
        mixed = Order("a", self.pirate, A.LOAD_POPULATIONS, self.raider, None, 9)
        self.assertEqual(self.held(self.play(state, mixed)[2]), (9, 0))

    def test_plusieurs_joueurs_se_partagent_la_population_chargeable(self):
        ships = (replace(self.ark, vc=30), Fleet(self.raider, self.pirate, self.home, 30, 0, 0, True),
                 Fleet(self.guard, self.empire, self.home, 30, 0, 0, True))
        state = self.build(self.flock, *ships, **self.faithful, **self.grants(self.missionary, self.pirate))
        orders = (Order("a", self.missionary, A.LOAD_POPULATIONS, self.scout),
                  Order("b", self.pirate, A.LOAD_POPULATION, self.raider),
                  Order("c", self.empire, A.LOAD_POPULATION, self.guard))
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(5))
        taken = {c.fleet: c.count for c in result.population_cargo}
        self.assertLessEqual(sum(self.held(result)), 20)  # Le monde peut être vidé (NBL-D447).
        self.assertEqual(sum(taken.values()), 12)  # Tous les non-convertis, sans que l'ordre des joueurs compte.
        self.assertEqual({c.fleet for c in result.convert_cargo}, {self.scout})
        self.assertTrue(all(taken.get(f.id) for f in ships))
        swapped = tuple(replace(o, id=i) for o, i in zip(orders, "cba"))
        again = resolve_turn(state, M.frozen(state, swapped), M.rm.seeded_draws(5))
        self.assertEqual((again.population_cargo, again.convert_cargo), (result.population_cargo, result.convert_cargo))

    def test_l_ordre_des_joueurs_ne_compte_pas_quand_le_monde_suffit(self):
        state = self.build(self.flock, self.ark, Fleet(self.raider, self.pirate, self.home, 30, 0, 0, True),
                           **self.faithful, **self.grants(self.missionary, self.pirate))
        for first, second in ("ab", "ba"):
            _, _, result = self.play(state, Order(first, self.missionary, A.LOAD_POPULATIONS, self.scout, None, 5),
                                     Order(second, self.pirate, A.LOAD_POPULATION, self.raider, None, 8))
            self.assertEqual({c.fleet: c.count for c in result.population_cargo}, {self.scout: 3, self.raider: 8})
            self.assertEqual([c.count for c in result.convert_cargo], [2])

    def test_decharger_des_convertis_chez_autrui_ou_sur_un_monde_vide(self):
        loaded = dict(convert_cargo=(ConvertCargo(self.scout, self.missionary, 5),))
        order = Order("a", self.missionary, A.UNLOAD_CONVERTS, self.scout)
        state = self.build({self.home: dict(population=20, cap=60)}, self.ark, **loaded, **self.grants(self.missionary))
        worlds, _, result = self.play(state, order)
        self.assertEqual((worlds[self.home].owner, result.convert_cargo), (self.empire, ()))
        self.assertTrue(any(c.world == self.home and c.faith == self.missionary for c in result.converts))
        self.assertEqual(self.refused(self.build({}, self.ark, **loaded), order),
                         "autorisation_dechargement_populations_requise")
        ark = replace(self.ark, world=self.near)
        empty = self.build({self.near: dict(self.open, population=0)}, ark, **loaded)
        for action in (A.UNLOAD_CONVERTS, A.UNLOAD_POPULATIONS):
            self.assertEqual(self.play(empty, replace(order, action=action))[0][self.near].owner, self.missionary)
        self.assertEqual(self.refused(self.build({self.near: self.open}, ark, **loaded), order),
                         "dechargement_sur_monde_neutre_peuple")

    def test_robots_charges_par_tout_chargeur_declare(self):
        robotized = {self.home: dict(population=20, cap=60)}
        for player, fleet in ((self.robotron, self.army), (self.pirate, self.raider)):
            state = self.build(robotized, Fleet(fleet, player, self.home, 9, 0, 0, True), robots=(self.factory, self.home),
                               **self.grants(player))
            order = Order("a", player, A.LOAD_ROBOTS, fleet, None, 6)
            self.assertEqual([(c.fleet, c.count) for c in self.play(state, order)[2].robot_cargo], [(fleet, 6)])  # NBL-D448.


class LateFindingsTests(OriginalCase):
    # NBL-D397 — amende NBL-D82.
    def test_un_reste_de_population_detruit_un_robot(self):
        army = Fleet(self.army, self.robotron, self.target, 12, 0, 0, False)
        for people, robots, owner, left in ((15, 8, self.robotron, 4), (16, 8, self.robotron, 4), (3, 2, self.robotron, 1)):
            state = self.build({self.target: dict(self.open, population=people, cap=40, industries=0)}, army)
            world = self.play(state, Order("a", self.robotron, A.ROBOT_ATTACK, self.army, None, robots))[0][self.target]
            self.assertEqual((world.owner, world.population), (owner, left), (people, robots))
        ship = replace(army, vc=20)
        for people, left in ((15, 4), (16, 4)):
            state = self.build({self.home: dict(population=people, cap=60)}, replace(ship, world=self.home),
                               robot_cargo=(RobotCargo(self.army, 8),),
                               population_unloading_grants=((self.empire, self.robotron),))
            result = self.play(state, Order("a", self.robotron, A.UNLOAD_ROBOTS, self.army))[2]
            self.assertEqual(self.lost(result, "robots_detruits"), 8 - left)

    # NBL-D400.
    def test_populations_et_convertis_dans_la_meme_flotte(self):
        ark = Fleet(self.scout, self.missionary, self.home, 9, 0, 0, True)
        rights = dict(population_loading_grants=((self.empire, self.missionary),),
                      population_unloading_grants=((self.empire, self.missionary),))
        site = {self.home: dict(population=20, cap=60)}
        flock = self.build(site, ark, **rights, converts=(Converts(self.home, self.missionary, 8),))
        full = self.build(site, ark, **rights, population_cargo=(PopulationCargo(self.scout, 4),),
                          convert_cargo=(ConvertCargo(self.scout, self.missionary, 3),))
        for state, actions, held in ((flock, (A.LOAD_POPULATION, A.LOAD_CONVERTS), (3, 2)),
                                     (full, (A.UNLOAD_POPULATION, A.UNLOAD_CONVERTS), (1, 1))):
            orders = tuple(Order(i, self.missionary, a, self.scout, None, n) for i, a, n in zip("ab", actions, (3, 2)))
            _, _, result = self.play(state, *orders)
            self.assertEqual((sum(c.count for c in result.population_cargo), sum(c.count for c in result.convert_cargo)), held)
            self.assertEqual(L1.DepositTests.game(self, state).submit(self.missionary, orders), (True, {}))

    def test_la_paire_ne_reserve_pas_deux_fois_la_place(self):
        ark = Fleet(self.scout, self.missionary, self.home, 5, 0, 0, True)
        state = self.build({self.home: dict(population=32, cap=60)}, ark, Fleet(self.guard, self.empire, self.home, 20, 0, 0, True),
                           converts=(Converts(self.home, self.missionary, 12),),
                           population_loading_grants=((self.empire, self.missionary),))
        orders = (Order("a", self.missionary, A.LOAD_CONVERTS, self.scout, None, 5),
                  Order("b", self.missionary, A.LOAD_POPULATION, self.scout, None, 5),
                  Order("c", self.empire, A.LOAD_POPULATION, self.guard, None, 20))
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(5))
        self.assertEqual([(c.fleet, c.count) for c in result.population_cargo], [(self.guard, 20)])

    # NBL-D401 — R02 § V.3 p. 24.
    def test_populations_dechargees_sur_un_monde_robotise(self):
        ship = Fleet(self.guard, self.empire, self.factory, 30, 0, 0, True)
        rights = dict(population_unloading_grants=((self.robotron, self.empire),))
        for people, robots, left in ((9, 5, 2), (25, 5, 5)):
            state = self.build({self.factory: dict(population=robots, cap=40, industries=0)}, ship, **rights,
                               population_cargo=(PopulationCargo(self.guard, people),))
            order = Order("a", self.empire, A.UNLOAD_POPULATION, self.guard)
            worlds, _, result = self.play(state, order)
            self.assertEqual(self.lost(result, "robots_detruits"), min(robots, -(-people // 4)))
            self.assertEqual((worlds[self.factory].owner, self.factory in result.robots), (self.robotron, people < 20))
            self.assertEqual(L1.DepositTests.game(self, state).submit(self.empire, (order,)), (True, {}))
        own = self.build({self.factory: dict(population=40, cap=20, industries=0)},
                         Fleet(self.army, self.robotron, self.factory, 30, 0, 0, True),
                         population_cargo=(PopulationCargo(self.army, 12),))
        order = Order("a", self.robotron, A.UNLOAD_POPULATION, self.army)
        self.assertEqual(self.lost(self.play(own, order)[2], "robots_detruits"), 3)
        self.assertEqual(L1.DepositTests.game(self, own).submit(self.robotron, (order,)), (True, {}))

    # NBL-D398.
    def test_offrir_une_flotte_prise_dans_le_tour(self):
        prey = Fleet(self.raider, self.pirate, self.near, 0, 0, 0, True)
        hunter = Fleet(self.guard, self.empire, self.near, 9, 0, 0, False)
        gift = Order("a", self.empire, A.GIFT_FLEET, self.raider, self.robotron)
        peace = Order("b", self.pirate, A.MOVE, self.raider, self.home)
        for state, owner, reason in (
                (self.build({self.near: self.open}, prey, hunter), self.robotron, None),
                (self.build({self.near: self.open}, prey, replace(hunter, peaceful=True)), None, "flotte_non_possedee")):
            result = resolve_turn(state, M.frozen(state, (gift, peace)), M.rm.seeded_draws(5))
            self.assertEqual(next(f.owner for f in result.final.fleets if f.id == self.raider), owner)
            self.assertEqual(next(o.reason for o in result.outcomes if o.id == "a"), reason)
        report = L1.DepositTests.game(self, self.build({self.near: self.open}, replace(prey, vc=3), hunter)
                                       ).report(self.empire)
        self.assertTrue(validate(report.knowledge, self.state.profile, (gift,), foreign_fleets=report.foreign_fleets).accepted)
        self.assertFalse(validate(report.knowledge, self.state.profile, (gift,)).accepted)
        offers = choices(report.knowledge, self.near, self.state.profile, foreign_fleets=report.foreign_fleets,
                         recipients=(self.robotron,))
        choice = next(c for c in offers if c.action is A.GIFT_FLEET and c.subject == self.raider)
        line = _order(report.knowledge, self.state.profile,
                      dict(action=A.GIFT_FLEET.value, sujet=self.raider, cible=self.robotron),
                      report.foreign_fleets, (self.robotron,), None, False)
        self.assertEqual((line.subject, line.target), (self.raider, self.robotron))
        self.assertEqual(world_of(report.knowledge, line, (), report.foreign_fleets), self.near)
        self.assertIn("si vous la prenez", _form("/", report.knowledge, self.state.profile, Draft(0, (), None, "x", 1),
                                                 choice, None))

    def test_deux_cadeaux_en_chaine_se_jugent_au_debut_du_poids_17(self):
        for first, second in ("ab", "ba"):
            state = self.build({self.near: self.open}, Fleet(self.guard, self.empire, self.near, 3, 0, 0, True))
            orders = (Order(first, self.empire, A.GIFT_FLEET, self.guard, self.pirate),
                      Order(second, self.pirate, A.GIFT_FLEET, self.guard, self.robotron))
            result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(5))
            self.assertEqual(next(f.owner for f in result.final.fleets if f.id == self.guard), self.pirate)

    # NBL-D399 — amende NBL-D28.
    def test_le_marchand_perd_ce_qu_il_recharge_lui_meme(self):
        merchant = self.role["marchand"]
        ship = next(f.id for f in self.state.fleets if f.owner == merchant)
        state = self.build({self.home: dict(population=20, cap=60, mp=30, industries=9)},
                           Fleet(ship, merchant, self.home, 9, 0, 6, True),
                           Fleet(self.guard, self.empire, self.home, 9, 0, 0, True),
                           mp_loading_grants=((self.empire, merchant),))
        unload, reload = Order("a", merchant, A.UNLOAD_MP, ship), Order("b", merchant, A.LOAD_MP, ship, None, 4)
        other = Order("c", self.empire, A.LOAD_MP, self.guard, None, 9)
        for orders, points in (((unload,), 42), ((unload, other), 42), ((unload, reload), 14)):
            self.assertEqual(self.motives(self.play(state, *orders)[2], merchant).get("livraisons_mp"), points)


class DepositTests(OriginalCase):
    """Chaque ordre permis au moteur l'est aussi au dépôt et dans le formulaire."""

    def offer(self, state, order, role):
        game = L1.DepositTests.game(self, state)
        report = game.report(order.player)
        self.assertEqual(game.submit(order.player, (order,)), (True, {}), order)
        site = (order.subject if any(w.id == order.subject for w in state.worlds)
                else next(f.world for f in state.fleets if f.id == order.subject))
        choice = next(c for c in choices(report.knowledge, site, state.profile, foreign_fleets=report.foreign_fleets,
                                         own_role=role)
                      if c.action is order.action and c.subject == order.subject)
        self.assertTrue(order.target is None or order.target in choice.targets)
        return _form("/", report.knowledge, state.profile, Draft(0, (), None, "x", 1), choice, None)

    def test_le_formulaire_dit_qu_un_chargement_peut_vider_le_monde(self):
        state = self.build({}, Fleet(self.guard, self.empire, self.home, 0, 40, 0, True))
        page = self.offer(state, Order("a", self.empire, A.LOAD_POPULATION, self.guard), "empereur")
        self.assertIn("Un monde vidé devient neutre", page)
        self.assertNotIn("garde au moins", page)

    def test_construire_sur_la_flotte_d_autrui(self):
        state = self.build({}, Fleet(self.raider, self.pirate, self.home, 1, 0, 0, True))
        form = self.offer(state, Order("a", self.empire, A.BUILD_VC, self.home, self.raider, 2), "empereur")
        self.assertIn(f"{self.raider} · Flotte d’un autre joueur", form)

    def test_robots_sur_son_monde_humain(self):
        state = self.build({self.factory: dict(population=30, cap=40, industries=9, mp=9)}, robots=())
        form = self.offer(state, Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, 2), "robotron")
        self.assertIn("ils l’attaquent", form)

    def test_verser_des_protections_a_un_monde_neutre(self):
        state = self.build({self.near: self.open}, Fleet(self.guard, self.empire, self.near, 9, 0, 0, True))
        self.offer(state, Order("a", self.empire, A.TRANSFER_VC_TO_VI, self.guard, None, 2), "empereur")

    def test_cargaisons_chez_autrui_et_sur_un_monde_vide(self):
        ark = Fleet(self.scout, self.missionary, self.home, 9, 0, 0, True)
        rights = dict(population_loading_grants=((self.empire, self.missionary),),
                      population_unloading_grants=((self.empire, self.missionary),))
        flock = self.build({self.home: dict(population=20, cap=60)}, ark, **rights,
                           converts=(Converts(self.home, self.missionary, 8),))
        for action in (A.LOAD_CONVERTS, A.LOAD_POPULATIONS, A.LOAD_POPULATION):
            self.offer(flock, Order("a", self.missionary, action, self.scout, None, 4), "missionnaire")
        loaded = dict(convert_cargo=(ConvertCargo(self.scout, self.missionary, 5),))
        for world, ident in ((dict(population=20, cap=60), self.home), (dict(self.open, population=0), self.near)):
            state = self.build({ident: world}, replace(ark, world=ident), **loaded, **rights)
            for action in (A.UNLOAD_CONVERTS, A.UNLOAD_POPULATIONS):
                self.offer(state, Order("a", self.missionary, action, self.scout), "missionnaire")
        vacant = self.build({self.near: dict(self.open, population=0)}, Fleet(self.guard, self.empire, self.near, 9, 0, 0, True),
                            population_cargo=(PopulationCargo(self.guard, 5),))
        for action in (A.UNLOAD_POPULATION, A.UNLOAD_POPULATIONS):
            self.offer(vacant, Order("a", self.empire, action, self.guard), "empereur")
        army = self.build({self.home: dict(population=20, cap=60)}, Fleet(self.army, self.robotron, self.home, 9, 0, 0, True),
                          robots=(self.factory, self.home),
                          population_loading_grants=((self.empire, self.robotron),))
        self.offer(army, Order("a", self.robotron, A.LOAD_ROBOTS, self.army, None, 4), "robotron")


if __name__ == "__main__":
    unittest.main()
