"""NBL-D376 et NBL-D377 : cargaison excédentaire d'une flotte qui se sépare de vaisseaux, cadeau d'un monde entièrement
converti (`complet/1`)."""

import unittest
from dataclasses import replace

from nebula.coloniser import (
    COMPLETE_PROFILE, Action, ConvertCargo, Converts, Fleet, InvalidTurn, Order, PopulationCargo, RobotCargo,
    check_converts,
)
from nebula.knowledge import ConvertedWorldDetails, Knowledge, OwnPosturedFleet, WorldIntel, preview, validate
from nebula.publication import following_snapshot

import test_regles_neutre_mines_robots as L1

A = Action


class CargoLossTests(L1.RulesCase):
    # NBL-D376 — R02 § V.1 p. 22, § V.4 p. 25, § VI.6.2 p. 33 ; NBL-D10 (excédent perdu), NBL-D350 (MP d'abord).
    OTHER = "57-9"

    def separate(self, *orders, vc=6, vt=0, mp=2, people=3, converts=0, robots=1, player=None, at=None):
        player = player or self.empire
        ident = next(f.id for f in self.state.fleets if f.owner == player)
        at = at or self.home
        state = self.build({}, Fleet(ident, player, at, vc, vt, mp, True), Fleet(self.OTHER, player, at, 1, 0, 0, True),
                           population_cargo=(PopulationCargo(ident, people),) if people else (),
                           convert_cargo=(ConvertCargo(ident, player, converts),) if converts else (),
                           robot_cargo=(RobotCargo(ident, robots),) if robots else ())
        orders = tuple(replace(o, player=player, subject=ident if o.subject == "F" else self.OTHER) for o in orders)
        _, fleets, result = self.play(state, *orders)
        living = sum(e.count for e in (*result.population_cargo, *result.convert_cargo, *result.robot_cargo)
                     if e.fleet == ident)
        return fleets[ident], living, result

    def test_ceder_des_vaisseaux_perd_l_excedent_au_prorata(self):
        give = Order("t", "", A.TRANSFER_VC, "F", self.OTHER, 1)
        # NBL-D464 : 2 MP et 4 passagers se partagent la place, sans donner la priorité aux passagers.
        for amount, cargo in ((1, (2, 3)), (2, (1, 3)), (3, (1, 2)), (6, (0, 0))):
            fleet, living, result = self.separate(replace(give, amount=amount))
            self.assertEqual((fleet.vc, fleet.cargo_mp, living), (6 - amount, *cargo))
            self.assertEqual(self.lost(result, "perte_mp_transfert"), 2 - cargo[0])
            self.assertEqual(self.lost(result, "perte_n_transfert", "perte_r_transfert"), 4 - cargo[1])
        # Vers les protections du monde aussi ; sans excédent, rien n'est perdu.
        self.assertEqual(self.separate(Order("t", "", A.TRANSFER_VC_TO_VP, "F", None, 3))[1], 2)
        self.assertEqual(self.separate(replace(give, amount=1), mp=0, people=3)[1], 4)

    def test_les_transferts_sont_simultanes_et_les_vt_comptent_a_la_car(self):
        # § V.4 : une flotte qui cède 3 VC et en reçoit 1 garde la place de 4.
        fleet, living, _ = self.separate(Order("t", "", A.TRANSFER_VC, "F", self.OTHER, 3),
                                         Order("u", "", A.TRANSFER_VC, "G", next(
                                             f.id for f in self.state.fleets if f.owner == self.empire), 1))
        self.assertEqual((fleet.vc, fleet.cargo_mp + living), (4, 4))
        car = next(p.car for p in self.state.players if p.id == self.empire)
        fleet, living, _ = self.separate(Order("t", "", A.TRANSFER_VC, "F", self.OTHER, 6), vt=2, mp=8, people=0,
                                         robots=0)
        self.assertEqual((fleet.vt, fleet.cargo_mp), (2, min(8, 2 * car)))

    def test_sonder_perd_l_excedent(self):
        probe = Order("s", "", A.PROBE_VC, "F", self.near)
        fleet, living, result = self.separate(probe)
        self.assertEqual((fleet.vc, fleet.cargo_mp, living), (5, 2, 3))
        self.assertEqual(self.lost(result, "perte_n_sondage", "perte_r_sondage"), 1)
        fleet, living, result = self.separate(probe, mp=0, people=6, robots=0)
        self.assertEqual((living, self.lost(result, "perte_n_sondage")), (5, 1))

    def test_decharger_apres_un_sondage_prend_toute_la_cargaison(self):  # NBL-D488
        probe = Order("s", "", A.PROBE_VC, "F", self.near)
        fleet, living, result = self.separate(probe, Order("d", "", A.UNLOAD_POPULATION, "F", None, 6), mp=0, people=6,
                                              robots=0)
        self.assertEqual((living, self.lost(result, "dechargement_populations")), (0, 6))
        fleet, _, result = self.separate(probe, Order("d", "", A.UNLOAD_MP, "F", None, 6), mp=6, people=0, robots=0)
        self.assertEqual((fleet.cargo_mp, self.lost(result, "dechargement_mp")), (0, 6))
        deconvert = Order("d", "", A.UNLOAD_PC, "F", None, 6)
        fleet, _, result = self.separate(probe, deconvert, mp=6, people=0, robots=0)
        self.assertEqual((fleet.cargo_mp, self.lost(result, "dechargement_pc")), (0, 6))
        # Le dépôt l'admet aussi.
        view = Knowledge("G", self.empire, 4, 1, (WorldIntel("A", 4, ("B",), None, None),),
                         (OwnPosturedFleet("F", "A", 6, 0, 6, True),), ())
        orders = (replace(probe, player=self.empire, target="B"), replace(deconvert, player=self.empire))
        self.assertEqual({d.code for d in validate(view, COMPLETE_PROFILE, orders, own_car=1).diagnostics
                          if d.severity == "erreur"}, set())

    def test_mettre_en_valeur_perd_l_excedent(self):
        explorer = self.role["explorateur"]
        home = next(w.id for w in self.state.worlds if w.owner == explorer)
        fleet, living, result = self.separate(Order("m", "", A.MEVA, "F", "P", 4), player=explorer, at=home)
        self.assertEqual((fleet.vc, fleet.cargo_mp, living), (2, 1, 1))
        self.assertEqual(self.lost(result, "perte_n_meva", "perte_r_meva"), 3)

    def test_le_missionnaire_perd_ses_convertis_au_prorata(self):
        faith = self.role["missionnaire"]
        home = next(w.id for w in self.state.worlds if w.owner == faith)
        _, living, result = self.separate(Order("t", "", A.TRANSFER_VC, "F", self.OTHER, 4), mp=0, people=3, converts=3,
                                          robots=0, player=faith, at=home)
        self.assertEqual((living, self.lost(result, "perte_n_transfert"), self.lost(result, "perte_c_transfert")),
                         (2, 2, 2))
        self.assertFalse(any(kind == "martyrs" for s in result.scores for kind, _ in s.motives))


class ConvertedGiftTests(L1.RulesCase):
    # NBL-D377 — R02 § VII.3.6 pp. 43-44, § VII.4 p. 44, § VIII.1 p. 47.
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.faith = cls.role["missionnaire"]
        cls.temple = next(w.id for w in cls.state.worlds if w.owner == cls.faith)

    def offered(self, count=10, owner=None):
        worlds = {self.temple: dict(owner=owner or self.faith, population=10, cap=30, vi=0, vp=2)}
        away = [replace(f, world=self.home) for f in self.state.fleets if f.owner == self.faith]
        return self.build(worlds, *away, converts=(Converts(self.temple, self.faith, count),))

    def gift(self, state, *others):
        worlds, _, result = self.play(state, Order("g", self.faith, A.GIFT_WORLD, self.temple, self.empire), *others)
        return worlds[self.temple], result, following_snapshot(state, result, state.revision)

    def test_un_monde_entierement_converti_s_offre_puis_revient_a_sa_foi(self):
        given, result, after = self.gift(self.offered())
        self.assertEqual((given.owner, given.vp), (self.empire, 2))
        count = next(e.count for e in result.converts if e.world == self.temple)
        self.assertEqual(count, given.population)
        # Le tour suivant s'ouvre ; la capture rend le monde à sa Foi.
        worlds, _, result = self.play(after)
        self.assertEqual(worlds[self.temple].owner, self.faith)
        self.assertIn("capture_conversion", {e.kind for e in result.events if e.subject == self.temple})

    def test_le_nouveau_proprietaire_le_garde_s_il_le_deconvertit(self):
        _, _, after = self.gift(self.offered())
        ship = Fleet(self.guard, self.empire, self.temple, 12, 0, 12, True)
        after = replace(after, fleets=tuple(ship if f.id == self.guard else f for f in after.fleets))
        worlds, _, result = self.play(after, Order("p", self.empire, A.UNLOAD_PC, self.guard))
        self.assertGreater(self.lost(result, "deconversion"), 0)
        self.assertEqual(worlds[self.temple].owner, self.empire)

    def test_un_monde_converti_ce_tour_s_offre_aussi(self):
        # Le Missionnaire le reçoit à la capture (poids 15), puis l'offre (poids 17).
        given, _, after = self.gift(self.offered(owner=self.pirate))
        self.assertEqual(given.owner, self.empire)
        self.play(after)

    def test_le_registre_n_admet_que_le_monde_offert(self):
        given, result, _ = self.gift(self.offered())
        players = {p.id: p for p in self.state.players}
        worlds = {self.temple: given}
        check_converts(result.converts, players, worlds, released=frozenset((self.temple,)))
        for released in (None, frozenset()):
            with self.assertRaises(InvalidTurn):
                check_converts(result.converts, players, worlds, released=released)
        with self.assertRaises(InvalidTurn):
            check_converts(result.converts, players, {self.temple: replace(given, owner=None)},
                           released=frozenset((self.temple,)))

    def test_l_apercu_annonce_le_retour(self):
        order = Order("g", self.faith, A.GIFT_WORLD, "A", self.empire)
        for converts, faith, warned in ((10, self.faith, True), (9, self.faith, False), (10, self.pirate, False)):
            details = ConvertedWorldDetails(self.faith, 10, 30, 0, 0, 0, 0, 0, converts, faith)
            view = Knowledge("G", self.faith, 4, 1, (WorldIntel("A", 4, (), None, details),), (), (self.empire,))
            shown = preview(view, COMPLETE_PROFILE, (order,))
            self.assertEqual("monde_converti_offert_repris_par_sa_foi" in str(shown), warned, shown)


if __name__ == "__main__":
    unittest.main()
