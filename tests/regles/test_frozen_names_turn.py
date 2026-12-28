"""Les noms des joueurs connus au moment du dépôt sont figés avec les ordres."""

from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import FORMAT, NAMES_FORMAT, ReplayError, _digest, capture_replay, replay
from nebula.partie.checkpoint import capture, restore
from nebula.partie.checkpoint_format import encode_record
from nebula.partie.durable import DurableGame
from nebula.partie.next_turn import open_next
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import AuthorizationDenied, Mode
from nebula.partie.turns import GameTurns
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.published_names import NamesFreeze
from tests.partie.test_turns import H, TICK
from tests.regles.test_published_names_turn import MEMBERS, MOVE, STATE, known, seed
from tests.regles.test_route_turn import no_draw


BOUND = replace(STATE, profile=COMPLETE_PROFILE)
PLAYERS = tuple("ABC")
ACCOUNT = "compte-A"
REFEREE = "compte-arbitre-prive"


class FrozenNamesTurnTests(unittest.TestCase):
    def test_binding_includes_onr_priors_and_changes_the_authorized_lot_not_only_a_comment(self):
        now = H - TICK
        clock = lambda: now
        reports = seed()
        counterpart = (replace(reports[0], known_names=known("A", ("B",))), *reports[1:])
        games = tuple(GameTurns(MEMBERS, initial, clock=clock, mode=Mode.REFEREED, referee=REFEREE)
                      for initial in (reports, counterpart, reports[::-1]))
        for game in games:
            game.open(BOUND, H)
            self.assertTrue(game.submit(ACCOUNT, 4, (MOVE,)).review.accepted)
        now = H
        first, changed, reordered = (game.close(4) for game in games)
        self.assertEqual(first, reordered)
        self.assertEqual(games[0].close(4), first)
        self.assertEqual(first.onr, ("B", "C"))
        proof = first.engine_batch.name_binding
        self.assertEqual(proof.reports, tuple(report.known_names for report in reports))
        self.assertFalse(proof.reports[0].permits_reference("B", game=BOUND.game, turn=4, player="A"))
        self.assertEqual(proof.base_sha256, changed.engine_batch.name_binding.base_sha256)
        self.assertNotEqual(proof.names_sha256, changed.engine_batch.name_binding.names_sha256)
        self.assertNotEqual(first.reference, changed.reference)
        self.assertEqual(first.reference.digest, proof.lot_digest())
        with self.assertRaises(AuthorizationDenied):
            games[0].authorize(REFEREE, changed.reference, "référence différente")
        games[0].authorize(REFEREE, first.reference, "lot validé")
        games[0].resolve(4, no_draw)
        self.assertEqual(games[0].report(ACCOUNT).knowledge.turn, 3)
        with self.assertRaises(PlayerAccessDenied):
            games[0].report(ACCOUNT, 4)
        games[0].publish(4)
        self.assertEqual(games[0].report(ACCOUNT).known_names, known("A", ("B",), turn=4))
        self.assertEqual(games[0].close(4), first)


    def test_checkpoint_rejects_substitution_and_restores_the_same_once_sealed_batch(self):
        now = H - TICK
        clock = lambda: now
        game = GameTurns(MEMBERS, seed(), clock=clock, mode=Mode.AUTOMATED)
        game.open(BOUND, H)
        game.submit(ACCOUNT, 4, (MOVE,))
        now = H
        first = game.close(4)
        payload = capture(game, {})
        with self.subTest("source publiée substituée"):
            changed = json.loads(payload)
            changed["initial_reports"][0]["known_names"]["names"] = ["B"]
            with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                restore(json.dumps(changed), clock)
        with self.subTest("preuve absente"):
            changed = json.loads(payload)
            changed["turns"][0]["freeze"].pop("name_binding")
            with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                restore(json.dumps(changed), clock)
        restored, plans = restore(payload, clock)
        self.assertEqual(restored.close(4), first)
        self.assertEqual(capture(restored, plans), payload)

    def test_replay_exports_the_n_minus_1_proof_and_new_name_can_only_enter_the_next_lot(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "noms-geles.sqlite3"
            with DurableGame.create(path, MEMBERS, seed(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(BOUND, H)) as db:
                db.submit(ACCOUNT, 4, (MOVE,))
                now = H
                first = db.close(4)
                db.prepare_seed(4, "c0" * 32)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(first, db.close(4))
                db.resolve(4)
                with self.assertRaises(ReplayError):
                    capture_replay(db, 4)
                db.publish(4)
                expected = db._read()[0]._publication._resolved[4].result
                payload = capture_replay(db, 4)
                deadline = H + timedelta(hours=1)
                open_next(db, 4, deadline, "tour-5")
                now = deadline
                new_sources = db.close(5).engine_batch.name_binding.reports
                self.assertEqual(new_sources[0], known("A", ("B",), turn=4))
                self.assertEqual(first.engine_batch.name_binding.reports[0], known("A"))
            path.unlink()
        body = json.loads(payload)["dossier"]
        self.assertEqual(body["format"], NAMES_FORMAT)
        self.assertEqual(body["liaison_noms"]["reports"][0]["names"], [])
        self.assertEqual(body["reference"]["digest"], first.reference.digest)
        for private in MEMBERS:
            self.assertNotIn(private, payload)
        self.assertEqual(replay(payload), expected)

        changed = json.loads(payload)
        bad = changed["dossier"]
        proof = first.engine_batch.name_binding
        mixed = NamesFreeze.bind(proof.base_sha256, (known("A", ("B",)), *proof.reports[1:]), PLAYERS,
                                 game=BOUND.game, turn=4)
        bad["liaison_noms"] = encode_record(mixed)
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps({"dossier": bad, "sha256": _digest(bad)}, default=encode_record))
        bad.pop("liaison_noms")
        bad["format"] = FORMAT
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps({"dossier": bad, "sha256": _digest(bad)}))
