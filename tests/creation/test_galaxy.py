"""La galaxie tirée au sort : liaisons, distances entre départs et trous noirs."""

from dataclasses import replace
import unittest

from nebula.creation.galaxy import DraftGalaxy, GalaxyError, GalaxySpec, MapWorld, distances, validate_galaxy
from tests.aides.galaxie_simple import generate_galaxy
from tests.aides.parties import avec


class GalaxyTests(unittest.TestCase):
    def test_meme_graine_carte_egale_nombre_et_separation(self):
        spec = GalaxySpec(18, 12, 74, 3, 5, 16)
        a = generate_galaxy(spec, 1229)
        self.assertEqual(a, generate_galaxy(spec, 1229))
        self.assertNotEqual(a.worlds, generate_galaxy(spec, 1230).worlds)
        self.assertEqual((len(a.worlds), len(a.starts), a.seed), (74, 3, 1229))
        self.assertEqual(sum(w.black_hole for w in a.worlds), 5)
        validate_galaxy(a)
        for start in a.starts:
            tours = distances(a, start)
            self.assertEqual(len(tours), 69)
            self.assertTrue(all(tours[b] >= 6 for b in a.starts if b != start))

    def test_liaison_de_bord_et_retouche_qui_raccourcit_a_cinq(self):
        spec = GalaxySpec(13, 1, 8, 2, 0)
        worlds = tuple(MapWorld(str(i), ((12 + i) % 13, 0),
                                tuple(str(j) for j in (i - 1, i + 1) if 0 <= j < 8))
                       for i in range(8))
        stable = DraftGalaxy(spec, 1, "graphe-torique/1", worlds, ("0", "6"))
        validate_galaxy(stable)
        self.assertEqual(distances(stable, "0")["1"], 1)
        self.assertEqual(distances(stable, "0")["6"], 6)
        with self.assertRaisesRegex(GalaxyError, "departs_trop_proches"):
            validate_galaxy(replace(stable, starts=("0", "5")))

    def test_neuf_liaisons_doublon_et_liaison_pendante_refuses(self):
        spec = GalaxySpec(12, 1, 10, 1, 0)
        hub = MapWorld("0", (0, 0), tuple(str(i) for i in range(1, 10)))
        leaves = tuple(MapWorld(str(i), (i, 0), ("0",)) for i in range(1, 10))
        draft = DraftGalaxy(spec, 3, "graphe-torique/1", (hub, *leaves), ("0",))
        with self.assertRaisesRegex(GalaxyError, "degre"):
            validate_galaxy(draft)
        for invalid_links, reason in ((("1", "1"), "liaisons_dupliquees"),
                                      (("inexistant",), "extremite_invalide")):
            with self.subTest(reason=reason), self.assertRaisesRegex(GalaxyError, reason):
                validate_galaxy(avec(draft, worlds=(replace(hub, links=invalid_links), *leaves)))

    def test_trou_noir_ne_relierait_pas_les_composantes_jouables(self):
        spec = GalaxySpec(3, 1, 3, 1, 1)
        draft = DraftGalaxy(spec, 0, "graphe-torique/1", (
            MapWorld("A", (0, 0), ("H",)),
            MapWorld("H", (1, 0), ("A", "B"), True),
            MapWorld("B", (2, 0), ("H",)),
        ), ("A",))
        self.assertEqual(distances(draft, "A"), {"A": 0})
        with self.assertRaisesRegex(GalaxyError, "mondes_jouables_isoles"):
            validate_galaxy(draft)

    def test_refus_des_parametres_impossibles_sans_reduire_les_departs(self):
        with self.assertRaisesRegex(GalaxyError, "parametres"):
            generate_galaxy(GalaxySpec(2, 2, 5, 2, 0), 5)
        with self.assertRaisesRegex(GalaxyError, "generation_impossible"):
            generate_galaxy(GalaxySpec(3, 1, 3, 2, 0), 5)

    def test_retouche_longue_explicite_valide_sans_fausser_la_toricite_du_generateur(self):
        spec = GalaxySpec(6, 6, 2, 1)
        draft = DraftGalaxy(spec, 0, "graphe-torique/1", (
            MapWorld("A", (0, 0), ("B",)), MapWorld("B", (3, 3), ("A",)),
        ), ("A",))
        validate_galaxy(draft)
        self.assertEqual(distances(draft, "A")["B"], 1)
        with self.assertRaisesRegex(GalaxyError, "liaison_non_reciproque"):
            # Les deux mondes ont des liens mais une liaison de C à A n'est pas réciproque.
            extra = MapWorld("C", (1, 1), ("A",))
            validate_galaxy(avec(draft, spec=avec(spec, worlds=3), worlds=(*draft.worlds, extra)))

    def test_retouche_mal_formee_refusee_sans_fuite_exception(self):
        draft = generate_galaxy(GalaxySpec(5, 5, 8, 1), 3)
        world, *others = draft.worlds
        cases = (
            avec(draft, worlds=list(draft.worlds)),
            replace(draft, starts=list(draft.starts)),
            avec(draft, worlds=(replace(world, position=(1,)), *others)),
            avec(draft, worlds=(replace(world, position=([2], 3)), *others)),
            avec(draft, worlds=(replace(world, black_hole=1), *others)),
            avec(draft, worlds=(replace(world, links="123"), *others)),
        )
        for index, bad in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(GalaxyError):
                validate_galaxy(bad)
