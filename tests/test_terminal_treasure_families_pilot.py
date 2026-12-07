"""Recette du plafonnement D25 et du classement des familles du pilote /3."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import TERMINAL_TREASURES_PROFILE, TREASURE_FAMILIES_PROFILE, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.local_pilot import next_snapshot
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.treasure_inventory import OrdinaryTreasure
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, resolve, seeds
from test_static_treasures_turn import STATE as STATIC_STATE, WORLD
from test_turns import H, TICK
from test_web import request


def treasure_group():
    shared = (("objet-partage", "statue", "ancien"),)
    names = tuple((f"objet-nom-{i:02}", "statue", f"adjectif-{i:02}") for i in range(1, 14))
    adjectives = tuple((f"objet-adjectif-{i:02}", f"nom-{i:02}", "ancien") for i in range(1, 14))
    return tuple(OrdinaryTreasure(key, WORLD, "N", noun, adjective)
                 for key, noun, adjective in sorted(shared + names + adjectives))


PIECES = treasure_group()
STATE = replace(
    STATIC_STATE, profile=TREASURE_FAMILIES_PROFILE, final_turn=5, treasures=PIECES,
    players=(replace(STATIC_STATE.players[0], score=4000), *STATIC_STATE.players[1:]),
)


class TerminalTreasureFamiliesPilotTests(unittest.TestCase):
    def test_familles_modifient_le_classement_apres_publication(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            db = Path(folder) / "pilote-familles.sqlite"
            with DurableGame.create(db, MEMBERS, seeds(STATE), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                game.publish(4)
                penultimate = game.report("compte-B", 4).score
                self.assertEqual((penultimate.delta, penultimate.total), (1395, 1395))
                self.assertEqual(dict(penultimate.motives), {
                    "tresors_ordinaires": 870, "tresors_musees": 100, "tresors_familles": 425,
                })
                self.assertEqual(game.report("compte-A", 4).score.total, 4073)
                self.assertIsNone(game.own_archive("compte-B"))

                final = next_snapshot(game, 4, "familles-r5")
                self.assertEqual(final.treasures, PIECES)
                game.open(final, H + TICK)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                self.assertIsNone(game.own_archive("compte-B"))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-B", 5)

            with DurableGame.reopen(db, clock=clock) as game:
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(5)
                    game.publish(5)
                    game.publish(5)
                self.assertEqual(game.own_archive("compte-B"), OwnArchive(5, "B", 1, 11040, False, (5, 4, 3)))
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(5, "A", 2, 4146, False, (5, 4, 3)))
                score = game.report("compte-B", 5).score
                self.assertEqual((score.delta, score.total), (9645, 11040))
                self.assertEqual(dict(score.motives), {
                    "tresors_ordinaires": 870, "tresors_musees": 100, "tresors_familles": 425,
                    "bonus_final_musees": 1000, "bonus_final_familles": 4250, "bonus_final_collections": 3000,
                })
                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                own = request(app, "tour=5", account="compte-B")["body"]
                other = request(app, "tour=5", account="compte-A")["body"]
                archive = request(app, path="/archive", account="compte-B")["body"]
                self.assertIn("Familles de trésors · +425", own)
                self.assertIn("Bonus final des familles · +4250", own)
                self.assertIn("Place 1", archive)
                self.assertNotIn("Familles de trésors", other)
                self.assertNotIn("4250", other)
                for html in (own, other, archive):
                    for piece in PIECES:
                        self.assertNotIn(piece.id, html)
                    for account in MEMBERS:
                        self.assertNotIn(account, html)
                dossier = capture_replay(game, 5)
                expected = game._read()[0]._publication._resolved[5].result

            db.unlink()
            self.assertEqual(replay(dossier), expected)

    def test_ancien_profil_refuse_toujours_les_familles(self):
        with self.assertRaisesRegex(UnsupportedScenario, "collection_de_tresors_hors_tranche"):
            resolve(replace(STATE, profile=TERMINAL_TREASURES_PROFILE))

    def test_profil_nouveau_refuse_les_groupes_hors_bareme(self):
        for noun, adjective in (("statue", "adjectif-en-plus"), ("nom-en-plus", "ancien")):
            with self.subTest(noun=noun, adjective=adjective):
                extra = OrdinaryTreasure("z-objet-en-plus", WORLD, "N", noun, adjective)
                with self.assertRaisesRegex(UnsupportedScenario, "famille_de_tresors_hors_tranche"):
                    resolve(replace(STATE, treasures=(*PIECES, extra)))
