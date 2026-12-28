"""Amorce durable d'un vrai dossier de départ sur une partie fictive."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.coloniser import DEPLETED_FLEET_TREASURES_PROFILE, ROUTE_PROFILE, TREASURE_WEB_PROFILE
from nebula.durable import DurableGame
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import open_next, provision_pilot
from nebula.publication import PlayerAccessDenied, PublishedTreasureReport
from nebula.runner import Progress, run_due
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.treasure_inventory import TreasureLocation, same_treasure_catalogue
from nebula.treasure_scores import SpecialTreasure
from nebula.treasure_setup import (
    OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup, TreasureSetupError, place_treasures,
)
from nebula.turns import Mode, TurnFlowError
from test_turns import H, TICK


SEED = "b1" * 32  # Graine de recette, jamais réutilisée pour un lancement réel.
ADJECTIVES = ("ancien", "brillant", "doré", "invisible", "maudit", "noir", "perdu", "royal")
CATALOGUE = tuple(OrdinaryTreasureSpec(f"lot-{i:02d}", "couronne", adjective)
                  for i, adjective in enumerate(ADJECTIVES)) + (
    SpecialTreasureSpec("tome", SpecialTreasure.TOME),
    SpecialTreasureSpec("diamant", SpecialTreasure.SMALL_DIAMOND),
)
SETUP = TreasureSetup(CATALOGUE, SEED)


def start_dossier(*, fleet_vc=1):
    galaxy = generate_galaxy(GalaxySpec(18, 10, 50, 3, black_holes=3), 99)
    roles = (("Aster", "empereur"), ("Boréal", "antiquaire"), ("Cèdre", "empereur"))
    entries = tuple(ChosenEntry(f"compte-{index}", (EntryChoice(role, name, 2),), 0)
                    for index, (name, role) in enumerate(roles))
    settings = StartSettings("placement-recette", Resources(20, 20, 3, 9, 0),
                             Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=fleet_vc,
                             duration_min=2, duration_max=2, mode=Mode.AUTOMATED)
    return freeze_start(galaxy, settings, entries, tuple(zip((name for name, _ in roles), galaxy.starts)))


class TreasureProvisioningTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "partie.sqlite"
        self.start = start_dossier()
        self.now = H - TICK
        self.clock = lambda: self.now

    def provision(self, profile=TREASURE_WEB_PROFILE, **kwargs):
        return provision_pilot(self.path, self.start, profile, H, "placement-rev1",
                               clock=self.clock, **kwargs)

    def test_placement_materialise_au_tour_zero_sans_graine_et_sans_fuite(self):
        expected = place_treasures(SETUP, self.start)
        worlds = {world.id: world for world in self.start.worlds}
        fleets = {fleet.id: fleet for fleet in self.start.fleets}
        self.assertEqual({item.id for item in expected}, {spec.id for spec in CATALOGUE})
        self.assertEqual({item.location for item in expected}, {TreasureLocation.WORLD, TreasureLocation.FLEET})
        by_player = {p.id: set() for p in self.start.players}
        by_player[None] = set()
        for item in expected:
            holder = (worlds if item.location is TreasureLocation.WORLD else fleets)[item.holder]
            by_player[holder.owner].add(item.id)
        # Cas reproductible avec des objets non encore attribués et plusieurs détenteurs.
        self.assertTrue(by_player[None])
        self.assertGreaterEqual(sum(bool(by_player[p.id]) for p in self.start.players), 2)

        with self.provision(treasure_setup=SETUP) as game:
            app, _, payload = game._read()
            self.assertEqual(app._turn(1).initial.treasures, expected)
            self.assertNotIn(SEED, payload)
            for account, player in self.start.bindings:
                own = game.report(account, 0)
                self.assertIs(type(own), PublishedTreasureReport)
                self.assertEqual({item.id for item in own.own_treasures}, by_player[player])
                self.assertNotIn(SEED, repr(own))
            with self.assertRaises(PlayerAccessDenied):
                game.report("intrus", 0)
        self.assertFalse(any(hasattr(r, "own_treasures") for r in self.start.reports))

        with patch("nebula.local_pilot.place_treasures", side_effect=AssertionError("recalcul interdit")):
            with DurableGame.reopen(self.path, clock=self.clock) as game:
                self.assertEqual(game._read()[0]._turn(1).initial.treasures, expected)
                self.now = H
                self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
                following = open_next(game, 1, H + 3 * TICK, "placement-rev2")
                self.assertTrue(same_treasure_catalogue(following.treasures, expected))
                self.assertEqual({item.id for item in following.treasures}, {spec.id for spec in CATALOGUE})

    def test_placement_et_inventaire_direct_ne_se_combinent_pas(self):
        placed = place_treasures(SETUP, self.start)
        for explicit in ((), placed):
            with self.subTest(explicit=explicit), self.assertRaisesRegex(
                TurnFlowError, "placement_de_tresors_incompatible",
            ):
                self.provision(treasures=explicit, treasure_setup=SETUP)
            self.assertFalse(self.path.exists())
        with self.provision(treasures=placed) as game:
            self.assertEqual(game._read()[0]._turn(1).initial.treasures, placed)

    def test_flotte_vide_neutralisee_au_tour_un_conserve_ses_tresors(self):
        self.start = start_dossier(fleet_vc=0)
        with self.provision(treasure_setup=SETUP) as game:
            placed = game._read()[0]._turn(1).initial.treasures
            aboard = {t.id for t in placed if t.location is TreasureLocation.FLEET}
            self.assertTrue(aboard)
            self.assertEqual({item.id for account, _ in self.start.bindings
                              for item in game.report(account, 0).own_treasures
                              if item.location is TreasureLocation.FLEET}, aboard)
            self.now = H
            self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
            after = open_next(game, 1, H + TICK, "flottes-vides-rev2")
            self.assertEqual(after.treasures, placed)
            self.assertTrue(all(fleet.owner is None for fleet in after.fleets))
            self.assertFalse(any(item.id in aboard for account, _ in self.start.bindings
                                 for item in game.report(account, 1).own_treasures))

    def test_refus_avant_creation_du_fichier_et_pas_de_catalogue_par_defaut(self):
        for profile in (ROUTE_PROFILE, DEPLETED_FLEET_TREASURES_PROFILE):
            with self.subTest(profile=profile), self.assertRaisesRegex(
                TurnFlowError, "placement_de_tresors_incompatible",
            ):
                self.provision(profile, treasure_setup=SETUP)
            self.assertFalse(self.path.exists())
        with self.assertRaises(TreasureSetupError):
            self.provision(treasure_setup=replace(SETUP, seed="courte-et-invalide"))
        self.assertFalse(self.path.exists())
        with self.provision(treasure_setup=replace(SETUP, catalogue=())) as game:
            self.assertEqual(game._read()[0]._turn(1).initial.treasures, ())
            self.assertEqual(game.report("compte-0").own_treasures, ())

    def test_une_projection_modifiee_ne_rend_pas_eligible_un_trou_noir_gele(self):
        hole = next(world for world in self.start.worlds if world.kind == "trou_noir")
        self.start = replace(self.start, worlds=tuple(
            replace(world, kind="ordinaire") if world.id == hole.id else world
            for world in self.start.worlds
        ))
        with self.assertRaisesRegex(TreasureSetupError, "placement_tresors_invalide"):
            self.provision(treasure_setup=SETUP)
        self.assertFalse(self.path.exists())
