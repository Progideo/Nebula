"""Le placement des trésors au départ (R02 § III.6 et FAQ U-3)."""

from dataclasses import replace
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from nebula.creation.galaxy import VERSION, DraftGalaxy, GalaxySpec, MapWorld
from nebula.creation.start_setup import Resources, StartDossier, StartSettings
from nebula.creation.treasure_setup import (
    TREASURE_SETUP_VERSION, OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup, TreasureSetupError,
    place_treasures,
)
from nebula.regles.state import Fleet, World
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, valid_inventory
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
SEED = "0123456789abcdef" * 4
RESOURCES = Resources(20, 30, 10, 0, 0)
SETTINGS = StartSettings("pilote-tresors", RESOURCES, Resources(5, 12, 1, 0, 0))
# Supports fixes pour que l'oracle ne dépende pas du générateur de carte.
CELLS = (MapWorld("D", (0, 0), ("N", "X")), MapWorld("N", (1, 0), ("D", "Z")),
         MapWorld("X", (0, 1), ("D", "Z"), True), MapWorld("Z", (1, 1), ("N", "X")))
GALAXY = DraftGalaxy(GalaxySpec(2, 2, 4, 1, black_holes=1), 61, VERSION, CELLS, ("D",))
WORLDS = tuple(World(w.id, w.links, w.position, "A" if w.id == "D" else None, 0, 0, 0, 0, 0, 0,
                     kind="trou_noir" if w.black_hole else "ordinaire") for w in CELLS)
FLEETS = (Fleet("FN", None, "N", 0, 0, 0), Fleet("D", "A", "D", 1, 0, 0),
          Fleet("FX", None, "X", 0, 0, 0), Fleet("FZ", None, "Z", 1, 0, 0),
          Fleet("F-vide", "A", "D", 0, 0, 0))
START = StartDossier(GALAXY, SETTINGS, (), 20, (), WORLDS, FLEETS, (), ())
ORDINARY = tuple(OrdinaryTreasureSpec(f"ord-{i:02}", "statue", f"adjectif-{i}") for i in range(8))
DIAMOND = SpecialTreasureSpec("diamant-01", SpecialTreasure.SMALL_DIAMOND)
TOME = SpecialTreasureSpec("tome-01", SpecialTreasure.TOME)
SETUP = TreasureSetup((TOME, *ORDINARY, DIAMOND), SEED)


class TreasureSetupTests(TestCase):
    def test_oracle_fixe_deux_familles_avec_remise_et_inventaire_canonique(self):
        self.assertEqual(TREASURE_SETUP_VERSION, "placement-tresors/1")
        result = place_treasures(SETUP, START)
        # Oracles de l'encodage JSON, du SHA-256 du domaine et des deux clés SHAKE
        # par pièce. Les supports neutres, ceux de départ et les flottes vides
        # restent admissibles. Monde et flotte D sont deux supports distincts.
        self.assertEqual(tuple((piece.id, piece.location, piece.holder) for piece in result), (
            ("diamant-01", FLEET, "F-vide"),
            ("ord-00", FLEET, "FN"),
            ("ord-01", FLEET, "FZ"),
            ("ord-02", FLEET, "D"),
            ("ord-03", FLEET, "FZ"),
            ("ord-04", WORLD, "Z"),
            ("ord-05", FLEET, "F-vide"),
            ("ord-06", WORLD, "N"),
            ("ord-07", FLEET, "F-vide"),
            ("tome-01", WORLD, "D"),
        ))
        self.assertEqual(result[0], SpecialTreasurePiece(DIAMOND.id, FLEET, "F-vide", DIAMOND.kind))
        self.assertEqual(result[1], OrdinaryTreasure(ORDINARY[0].id, FLEET, "FN", "statue", "adjectif-0"))
        self.assertTrue(valid_inventory(result))
        self.assertEqual(result, place_treasures(SETUP, START))

    def test_tirage_famille_sur_deux_puis_support_sur_le_seul_pool_choisi(self):
        for choice, location, length, final_holder in ((0, WORLD, 3, "Z"), (1, FLEET, 4, "FZ")):
            with self.subTest(choice=choice), patch("nebula.creation.treasure_setup.joint_seed_value",
                                                   side_effect=(choice, length - 1)) as draw:
                one = place_treasures(TreasureSetup((TOME,), SEED), START)
                self.assertEqual((one[0].location, one[0].holder), (location, final_holder))
                first, second = (call.args for call in draw.call_args_list)
                self.assertEqual((first[0], first[1]), (second[0], second[1]))
                self.assertEqual(first[2:], (("pilote-tresors", 0, TREASURE_SETUP_VERSION, "famille", TOME.id, 0), 2))
                self.assertEqual(second[2:], (("pilote-tresors", 0, TREASURE_SETUP_VERSION, location.value, TOME.id, 0),
                                              length))

    def test_canonicalise_les_entrees_et_lie_la_partie_pas_la_provenance_publique(self):
        baseline = place_treasures(SETUP, START)
        reordered = avec(START, worlds=WORLDS[::-1], fleets=FLEETS[::-1],
                            galaxy=avec(GALAXY, worlds=CELLS[::-1], seed=931))
        self.assertEqual(place_treasures(replace(SETUP, catalogue=SETUP.catalogue[::-1]), reordered), baseline)
        changed_catalogue = replace(SETUP, catalogue=SETUP.catalogue + (
            OrdinaryTreasureSpec("supplément", "couronne", "royal"),
        ))
        self.assertEqual(tuple(t for t in place_treasures(changed_catalogue, START) if t.id != "supplément"),
                         baseline)
        self.assertNotEqual(place_treasures(replace(SETUP, seed="ba" * 32), START), baseline)
        self.assertNotEqual(place_treasures(SETUP, replace(START, settings=replace(SETTINGS, game="autre"))), baseline)
        moved = avec(START, fleets=(replace(FLEETS[0], world="Z"), *FLEETS[1:]))
        self.assertNotEqual(place_treasures(SETUP, moved), baseline)

    def test_catalogue_explicite_de_zero_a_200_avec_la_chose(self):
        ordinary = tuple(OrdinaryTreasureSpec(f"normal-{a:02}-{b:02}", f"nom-{a}", f"adjectif-{b}")
                         for a, b in product(range(13), range(14)))
        specials = tuple(SpecialTreasureSpec(f"special-{kind.value}-{number}", kind)
                         for kind in SpecialTreasure for number in range(9 if kind is SpecialTreasure.TOME else 1))
        self.assertEqual(len(specials), 18)
        maximum = TreasureSetup((*ordinary, *specials), SEED)
        self.assertEqual(len(place_treasures(maximum, START)), 200)
        empty = replace(SETUP, catalogue=())
        self.assertEqual(place_treasures(empty, avec(START, fleets=())), ())
        self.assert_refused(replace(maximum, catalogue=maximum.catalogue + (
            OrdinaryTreasureSpec("trop", "nom-14", "adjectif-0"),
        )))

    def test_refus_generique_catalogue_invalide_et_configuration_privee(self):
        bad_catalogues = (
            list(SETUP.catalogue), (object(),), (replace(DIAMOND, id=TOME.id), TOME),
            (ORDINARY[0], replace(ORDINARY[0], id="autre")), (replace(ORDINARY[0], id=7),),
            (replace(ORDINARY[0], noun="Statue"),), (replace(ORDINARY[0], adjective="  ancien"),),
            (replace(ORDINARY[0], id="de\u0301compose"),), (replace(TOME, kind="la_chose"),),
            (DIAMOND, replace(DIAMOND, id="second-diamant")),
            tuple(replace(TOME, id=f"tome-{n}") for n in range(10)),
        )
        self.assertNotIn(SEED, repr(SETUP))
        self.assertNotIn(TOME.id, repr(SETUP))
        for catalogue in bad_catalogues:
            self.assert_refused(replace(SETUP, catalogue=catalogue))
        for seed in (1, "", SEED.upper(), SEED[:-1], "z" * 64, f"{GALAXY.seed:064x}"):
            self.assert_refused(replace(SETUP, seed=seed))
        self.assert_refused(replace(SETUP, version="placement-tresors/9"))
        self.assert_refused(object())

    def test_refuse_un_dossier_ou_un_des_deux_pools_incoherent(self):
        only_hole = avec(START, worlds=(WORLDS[2],), fleets=(FLEETS[2],))
        for start in (
            object(), replace(START, settings=replace(SETTINGS, chose=True)), only_hole,
            avec(START, fleets=()), avec(START, fleets=(FLEETS[2],)),
            avec(START, fleets=(replace(FLEETS[0], world="introuvable"),)),
            avec(START, worlds=(*WORLDS, WORLDS[0])), avec(START, fleets=(*FLEETS, FLEETS[0])),
        ):
            self.assert_refused(SETUP, start)

    def test_refuse_un_monde_forge_par_rapport_a_la_carte_gelee(self):
        d, n, x, z = WORLDS
        for worlds in ((d, n, replace(x, kind="ordinaire"), z), (d, n, z),
                       (d, replace(n, coordinates=(4, 5)), x, z),
                       (replace(d, coordinates=(False, 0)), n, x, z),
                       (replace(d, links=d.links[::-1]), n, x, z)):
            self.assert_refused(SETUP, avec(START, worlds=worlds))
        self.assert_refused(SETUP, replace(START, galaxy=replace(GALAXY, starts=("X",))))
        self.assert_refused(SETUP, replace(START, galaxy=None))

    def assert_refused(self, setup, start=START):
        with self.assertRaises(TreasureSetupError) as caught:
            place_treasures(setup, start)
        self.assertEqual(str(caught.exception), "placement_tresors_invalide")
