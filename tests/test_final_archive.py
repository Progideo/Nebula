"""Fin de partie fictive, avec vraie reprise SQLite de part et d'autre de la publication."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.coloniser import COMPLETION_PROFILE, ROUTE_PROFILE, FrozenOrders, UnsupportedScenario, resolve_turn
from nebula.durable import DurableGame
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import next_snapshot, open_next, provision_pilot
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.runner import Progress, run_due
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import Mode, TurnFlowError
from test_turns import H, TICK


class FinalArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "final.sqlite"
        self.now = H - TICK
        self.clock = lambda: self.now
        galaxy = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
        self.accounts = ("compte-prive-a", "compte-prive-b", "compte-prive-c")
        names = ("Aster", "Boreal", "Cedre")
        entries = tuple(ChosenEntry(account, (EntryChoice(
            "antiquaire" if name == "Boreal" else "empereur", name, 2),), 0)
                        for name, account in zip(names, self.accounts))
        settings = StartSettings("final-recette", Resources(20, 20, 3, 9, 0),
                                 Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=1,
                                 duration_min=2, duration_max=2, mode=Mode.AUTOMATED)
        self.start = freeze_start(galaxy, settings, entries, tuple(zip(names, galaxy.starts)))

    def test_fin_privee_jusqua_publication_et_lecture_seule_apres_reprise(self):
        first, second, third = self.accounts
        with provision_pilot(self.db, self.start, COMPLETION_PROFILE, H, "r1", clock=self.clock) as game:
            self.assertIsNone(game.own_archive(first))
            self.now = H
            self.assertEqual(run_due(game, 1, seed="15" * 32), Progress.PUBLISHED)
            self.assertIsNone(game.own_archive(first))
            deadline = H + timedelta(days=7)
            state = open_next(game, 1, deadline, "r2")
            self.assertEqual(state.turn, 2)
            self.assertNotIn("final_turn", asdict(game.player_turn(first)))
            self.now = deadline
            game.close(2)
            game.prepare_seed(2, "25" * 32)
            game.resolve(2)
            # Un moteur qui a fini n'a encore rien révélé à la frontière joueur.
            self.assertIsNone(game.own_archive(first))
            with self.assertRaises(PlayerAccessDenied):
                game.report(first, 2)
            with self.assertRaises(PlayerAccessDenied):
                game.own_archive("Aster")
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertIsNone(game.own_archive(first))
            with patch("nebula.publication.resolve_turn") as engine:
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                engine.assert_not_called()
            self.assertEqual(game.own_archive(first), OwnArchive(2, "Aster", 1, 16, True, (2, 1, 0)))
            self.assertEqual(game.own_archive(second), OwnArchive(2, "Boreal", 3, 0, False, (2, 1, 0)))
            self.assertEqual(game.own_archive(third), OwnArchive(2, "Cedre", 1, 16, True, (2, 1, 0)))
            self.assertEqual(game.report(first, 0), self.start.report(first))
            self.assertIsNone(game.player_turn(first))
            self.assertNotIn("Boreal", repr(asdict(game.own_archive(first))))
            with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                next_snapshot(game, 2, "r3")
            with self.assertRaisesRegex(TurnFlowError, "partie_terminee"):
                game.open(replace(state, turn=3, revision="r3"), H + timedelta(days=14))
            with self.assertRaisesRegex(TurnFlowError, "tour_non_ouvert"):
                game.submit(first, 3, ())
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertEqual(game.own_archive(first).total, 16)

    def test_ancien_profil_et_bonus_non_representes_toujours_hors_tranche(self):
        with provision_pilot(self.db, self.start, ROUTE_PROFILE, H, "r1", clock=self.clock) as game:
            self.now = H
            self.assertEqual(run_due(game, 1, seed="31" * 32), Progress.PUBLISHED)
            self.assertIsNone(game.own_archive(self.accounts[0]))
            first = game._read()[0]._turn(1).initial
        final = replace(first, turn=2, revision="r2")
        batch = FrozenOrders(final.game, final.turn, final.revision, ())
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve_turn(final, batch, None)
        with self.assertRaisesRegex(UnsupportedScenario, "mecanismes_hors_tranche:tresors"):
            resolve_turn(replace(final, profile=COMPLETION_PROFILE, other_mechanics=("tresors",)), batch, None)


