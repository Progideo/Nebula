"""Oracles du dossier initial (T01/T13, R02 II, III et VIII)."""

from dataclasses import asdict, replace
from unittest import TestCase

from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.publication import PlayerAccessDenied
from nebula.start_setup import (
    ChosenEntry, EntryChoice, Resources, StartSetupError, StartSettings, freeze_start,
)


class StartSetupTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = generate_galaxy(GalaxySpec(18, 12, 60, 3), 1229)

    def setUp(self):
        self.home = Resources(population=26, capacity=80, industries=14, mp=25,
                              mining=2, vp=1, vi=2)
        self.other = Resources(population=5, capacity=12, industries=1, mp=3, mining=1)
        self.settings = StartSettings("pilote", self.home, self.other)
        self.entries = (
            ChosenEntry("compte-secret-alfa", (EntryChoice("empereur", "Aster", 11),), 0),
            ChosenEntry("compte-secret-beta", (EntryChoice("antiquaire", "Boréal", 14),
                                              EntryChoice("marchand", "Boréal", 12)), 1),
            ChosenEntry("compte-secret-gamma", (EntryChoice("explorateur", "Cygnus", 13),), 0),
        )
        self.assignments = tuple(zip(("Aster", "Boréal", "Cygnus"), self.map.starts))

    def test_attribution_choix_retenu_et_tour_final_secret(self):
        result = freeze_start(self.map, self.settings, self.entries, self.assignments)
        self.assertEqual(result.final_turn, 12)
        self.assertEqual(tuple(p.role for p in result.players), ("empereur", "marchand", "explorateur"))
        self.assertEqual(len(result.fleets), 15)
        self.assertEqual(result.galaxy, self.map)
        for home, data in zip(self.map.starts, result.players):
            world = next(w for w in result.worlds if w.id == home)
            self.assertEqual((world.owner, world.industries, world.mp), (data.id, 14, 25))
        a = result.report(self.entries[0].account)
        self.assertEqual(a.knowledge.turn, 0)
        self.assertEqual(len(a.knowledge.own_fleets), 5)
        self.assertTrue(all(f.world == self.map.starts[0] for f in a.knowledge.own_fleets))
        self.assertTrue(all(f.vc == f.vt == f.cargo_mp == 0 for f in a.knowledge.own_fleets))
        payload = repr(asdict(a))
        self.assertNotIn("final_turn", payload)
        self.assertNotIn("compte-secret", payload)
        self.assertNotIn("Boréal", payload)
        self.assertNotIn("Cygnus", payload)
        self.assertTrue(all(w.coordinates is None for w in a.knowledge.worlds))
        self.assertTrue(all(w.id != self.map.starts[1] for w in a.knowledge.worlds))
        with self.assertRaises(PlayerAccessDenied):
            result.report("Aster")

    def test_rad_un_n_expose_que_la_position_du_depart_propre(self):
        s = replace(self.settings, initial_rad=1)
        result = freeze_start(self.map, s, self.entries, self.assignments)
        for entry, home in zip(self.entries, self.map.starts):
            view = result.report(entry.account).knowledge
            self.assertEqual([w.id for w in view.worlds if w.coordinates is not None], [home])
            self.assertEqual({w.id for w in view.worlds if w.details is not None}, {home})
            self.assertTrue(all(not w.links for w in view.worlds if w.id != home))

    def test_refuse_conflit_etat_incomplet_chose_sans_comportement(self):
        with self.assertRaisesRegex(StartSetupError, "affectation"):
            freeze_start(self.map, self.settings, self.entries, self.assignments[:2])
        with self.assertRaisesRegex(StartSetupError, "comportement"):
            freeze_start(self.map, replace(self.settings, chose=True), self.entries, self.assignments)
        bad = replace(self.entries[0], choices=(EntryChoice("pirate", "Aster", 31),))
        with self.assertRaisesRegex(StartSetupError, "choix"):
            freeze_start(self.map, self.settings, (bad, *self.entries[1:]), self.assignments)

    def test_couronnes_privees_comptees_par_sauts_et_dotations(self):
        result = freeze_start(self.map, self.settings, self.entries, self.assignments)
        summaries = dict(result.crowns())
        direct = next(w for w in self.map.worlds if w.id == self.map.starts[0])
        c1 = summaries[direct.id][0]
        self.assertEqual((c1.jumps, c1.worlds, c1.industries, c1.mining_capacity),
                         (1, len(direct.links), len(direct.links), len(direct.links)))
        self.assertEqual([c.jumps for c in summaries[direct.id]], [1, 2, 3, 4])

    def test_arrondi_du_demi_et_parametres_annonces_de_duree(self):
        two = generate_galaxy(GalaxySpec(18, 12, 55, 2), 412)
        a = self.entries[0]
        b = self.entries[1]
        a = replace(a, choices=(EntryChoice("empereur", "Aster", 12),))
        b = replace(b, choices=(EntryChoice("marchand", "Boréal", 13),), selected=0)
        mapping = tuple(zip(("Aster", "Boréal"), two.starts))
        result = freeze_start(two, self.settings, (a, b), mapping)
        self.assertEqual(result.final_turn, 13)
        self.assertEqual(result.report(a.account).knowledge.turn, 0)
        with self.assertRaisesRegex(StartSetupError, "choix"):
            freeze_start(two, replace(self.settings, duration_max=12), (a, b), mapping)

    def test_pseudonyme_ne_peut_pas_publier_un_compte_prive(self):
        a, b, c = self.entries
        for chosen in (a.account, b.account.upper()):
            a_leaky = replace(a, choices=(EntryChoice("empereur", chosen, 11),))
            assignments = ((chosen, self.map.starts[0]), *self.assignments[1:])
            with self.subTest(alias=chosen), self.assertRaisesRegex(StartSetupError, "compte_prive"):
                freeze_start(self.map, self.settings, (a_leaky, b, c), assignments)
