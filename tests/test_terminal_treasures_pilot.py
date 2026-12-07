"""Recette fictive R02 III.6, VI.3 et VIII.1, décisions D22–D24."""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    STATIC_TREASURES_PROFILE, TERMINAL_TREASURES_PROFILE, InvalidTurn, UnsupportedScenario,
)
from nebula.durable import DurabilityError, DurableGame
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.local_pilot import next_snapshot, provision_pilot
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, resolve, seeds
from test_static_treasures_turn import FLEET, WORLD, STATE as STATIC_STATE
from test_turns import H, TICK
from test_web import request


def pieces_for_museum():
    # Quatre occurrences par nom et par adjectif. Aucun barème de famille
    # ne se déclenche, et aucun objet n'est recherché par A ou B.
    nouns = ("arche", "croix", "machine", "monnaie", "sceptre", "serpe")
    adjectives = ("noir", "perdu", "doré", "brillant", "sacré", "invisible")
    return tuple(OrdinaryTreasure(f"musee-prive-{i}-{j}", WORLD, "N", noun, adjectives[(i + j) % 6])
                 for i, noun in enumerate(nouns) for j in range(4))


TREASURES = tuple(sorted((
    OrdinaryTreasure("collection-privee-a1", WORLD, "P", "couronne", "royal"),
    OrdinaryTreasure("collection-privee-a2", FLEET, "FA", "couronne", "maudit"),
    OrdinaryTreasure("collection-privee-a3", WORLD, "P", "épée", "royal"),
    OrdinaryTreasure("neutre-prive", WORLD, "Z", "statue", "ancien"),
    *(SpecialTreasurePiece(f"tome-prive-{i}", FLEET, "reserve", SpecialTreasure.TOME) for i in range(3)),
    *pieces_for_museum(),
), key=lambda item: item.id))
STATE = replace(
    STATIC_STATE, profile=TERMINAL_TREASURES_PROFILE, final_turn=5, treasures=TREASURES,
    players=(replace(STATIC_STATE.players[0], score=950), *STATIC_STATE.players[1:]),
)


class TerminalTreasurePilotTests(unittest.TestCase):
    def test_du_calcul_prive_au_classement_apres_reprise_sans_doublon(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            db = Path(folder) / "pilote-tresors.sqlite"
            initial_reports = seeds(STATE)
            with DurableGame.create(db, MEMBERS, initial_reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertTrue(game.submit("compte-A", 4, ()).review.accepted)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertIsNone(game.own_archive("compte-B"))
                game.publish(4)
                a, b = (game.report(f"compte-{p}", 4).score for p in "AB")
                self.assertEqual((a.total, a.delta), (1038, 88))
                self.assertEqual((b.total, b.delta), (550, 550))
                self.assertEqual(b.motives, (
                    ("tresors_ordinaires", 360), ("tresors_speciaux", 90), ("tresors_musees", 100),
                ))
                self.assertFalse(any(label.startswith("bonus_final_") for label, _ in a.motives))
                self.assertIsNone(game.own_archive("compte-A"))

                final_state = next_snapshot(game, 4, "tresors-r5")
                self.assertEqual(final_state.treasures, TREASURES)
                missing = tuple(x for x in TREASURES if x.id != "neutre-prive")
                with self.assertRaisesRegex(TurnFlowError, "inventaire_de_tresors_different"):
                    game.open(replace(final_state, treasures=missing), H + TICK)
                game.open(final_state, H + TICK)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                self.assertEqual(game.report("compte-A").score, a)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 5)
                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                self.assertEqual(request(app, path="/archive", account="compte-A")["status"], "404 Not Found")
                with patch.object(DurableGame, "_write_row", side_effect=sqlite3.OperationalError("panne fictive")):
                    with self.assertRaisesRegex(DurabilityError, "ecriture_impossible"):
                        game.publish(5)
                self.assertIsNone(game.own_archive("compte-A"))

            with DurableGame.reopen(db, clock=clock) as game:
                self.assertIsNone(game.own_archive("compte-A"))
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(5)
                    game.publish(5)
                    with patch("nebula.publication.project_report", side_effect=AssertionError("rapport recalculé")):
                        game.publish(5)
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(5, "A", 2, 2126, False, (5, 4, 3)))
                self.assertEqual(game.own_archive("compte-B"), OwnArchive(5, "B", 1, 2600, False, (5, 4, 3)))
                self.assertEqual(game.own_archive("compte-C"), OwnArchive(5, "C", 3, 2, False, (5, 4, 3)))
                with self.assertRaises(PlayerAccessDenied):
                    game.own_archive("A")
                with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                    next_snapshot(game, 5, "suite-interdite")
                self.assertEqual(game.report("compte-A", 5).score.motives[-1], ("bonus_final_collections", 1000))
                self.assertEqual(game.report("compte-B", 5).score.motives[-3:], (
                    ("tresors_musees", 100), ("bonus_final_musees", 1000), ("bonus_final_tomes", 500),
                ))

                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                a = request(app, "tour=5", account="compte-A")["body"]
                b = request(app, "tour=5", account="compte-B")["body"]
                c = request(app, "tour=5", account="compte-C")["body"]
                archive = request(app, path="/archive", account="compte-B")
                self.assertEqual(archive["status"], "200 OK")
                self.assertIn("Place 1", archive["body"])
                self.assertIn("Bonus final des collections · +1000", a)
                self.assertNotIn("Bonus final des musées", a)
                self.assertIn("Musées · +100", b)
                self.assertIn("Bonus final des musées · +1000", b)
                self.assertIn("Bonus final des tomes · +500", b)
                self.assertNotIn("Bonus final des collections", b)
                self.assertNotIn("Bonus final", c)
                for html in (a, b, c, archive["body"]):
                    for piece in TREASURES:
                        self.assertNotIn(piece.id, html)
                    for account in MEMBERS:
                        self.assertNotIn(account, html)
                self.assertNotIn("2126", archive["body"])
                with self.assertRaises(TurnFlowError):
                    game.submit("compte-A", 6, ())
                dossier = capture_replay(game, 5)
                expected = game._read()[0]._publication._resolved[5].result

            with DurableGame.reopen(db, clock=clock) as game:
                self.assertEqual(game.own_archive("compte-B").total, 2600)
            db.unlink()
            self.assertEqual(replay(dossier), expected)

    def test_ancienne_version_et_familles_restent_hors_tranche(self):
        old = replace(STATE, profile=STATIC_TREASURES_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
            resolve(old)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve(replace(old, final_turn=old.turn))
        family = tuple(OrdinaryTreasure(f"famille-{n}", WORLD, "N", "statue", adjective)
                       for n, adjective in enumerate(("ancien", "brillant", "doré", "perdu", "royal")))
        with self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
            resolve(replace(STATE, final_turn=STATE.turn, treasures=family))
        outcome = resolve(replace(STATE, final_turn=STATE.turn, treasures=()))
        self.assertFalse(any(motive.startswith(("tresors_", "bonus_final_"))
                             for score in outcome.scores for motive, _ in score.motives))

    def test_amorce_privée_exige_un_inventaire_explicite(self):
        galaxy = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
        entries = tuple(ChosenEntry(f"compte-{name}", (EntryChoice(role, name, 2),), 0)
                        for name, role in (("Aster", "empereur"), ("Boreal", "antiquaire"), ("Cedre", "empereur")))
        settings = StartSettings("final-tresors", Resources(20, 20, 3, 9, 0),
                                 Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=1,
                                 duration_min=2, duration_max=2, mode=Mode.AUTOMATED)
        start = freeze_start(galaxy, settings, entries, tuple(zip(("Aster", "Boreal", "Cedre"), galaxy.starts)))
        pieces = (OrdinaryTreasure("objet-amorce-prive", WORLD, galaxy.starts[0], "couronne", "royal"),)
        with TemporaryDirectory() as folder:
            db = Path(folder) / "amorce-tresors.sqlite"
            args = db, start, TERMINAL_TREASURES_PROFILE, H, "amorce"
            with self.assertRaisesRegex(InvalidTurn, "inventaire_de_tresors_invalide"):
                provision_pilot(*args, clock=lambda: H - TICK)
            self.assertFalse(db.exists())
            with provision_pilot(*args, clock=lambda: H - TICK, treasures=pieces) as game:
                self.assertEqual(game._read()[0]._turn(1).initial.treasures, pieces)
                self.assertNotIn(pieces[0].id, repr(game.report("compte-Aster", 0)))
                self.assertIsNone(game.own_archive("compte-Aster"))
