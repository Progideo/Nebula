"""T10d : provenance des noms au gel, sans nouvel ordre diplomatique."""

from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.arbitration_replay import FORMAT, NAMES_FORMAT, ReplayError, _digest, capture_replay, replay
from nebula.coloniser import (
    Action, FROZEN_NAMES_PROFILE, FrozenOrders, FrozenOrdersWithNames, InvalidTurn, Order, resolve_turn,
    UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.local_pilot import open_next
from nebula.publication import GamePublication, PlayerAccessDenied, PublicationError
from nebula.published_names import NamesFreeze
from nebula.turns import AuthorizationDenied, GameTurns, Mode
from test_published_names_turn import MEMBERS, MOVE, STATE, known, seed
from test_route_turn import no_draw
from test_turns import H, TICK


BOUND = replace(STATE, profile=FROZEN_NAMES_PROFILE)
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

    def test_missing_forged_stale_or_mixed_sources_are_rejected_at_the_right_boundary(self):
        reports = seed()
        empty = tuple(replace(report, known_names=None) for report in reports)
        game = GameTurns(MEMBERS, empty, clock=lambda: H, mode=Mode.AUTOMATED)
        with self.assertRaisesRegex(PublicationError, "noms_publies_non_rattaches"):
            game.open(BOUND, H)
        app = GamePublication(MEMBERS, reports)
        context = BOUND.game, 4, BOUND.revision
        official = tuple(report.known_names for report in reports)
        proof = NamesFreeze.bind("a" * 64, official, PLAYERS, game=BOUND.game, turn=4)
        baseline = FrozenOrdersWithNames(*context, (MOVE,), proof)
        with self.assertRaisesRegex(InvalidTurn, "noms_geles_requis"):
            resolve_turn(BOUND, FrozenOrders(*context, (MOVE,)), no_draw)
        with self.assertRaisesRegex(InvalidTurn, "noms_geles_hors_profil"):
            resolve_turn(STATE, baseline, no_draw)
        for rubrics in ((), official[:-1], (replace(official[0], game="autre"), *official[1:]),
                        (known("A", turn=4), *official[1:]), (official[1], *official[1:]),
                        (known("A", ("inconnu",)), *official[1:]), (known("A", ("B", "B")), *official[1:])):
            with self.subTest(rubrics=rubrics), self.assertRaises(InvalidTurn):
                resolve_turn(BOUND, replace(baseline, name_binding=replace(proof, reports=rubrics)), no_draw)
        with self.assertRaisesRegex(InvalidTurn, "noms_geles_incoherents"):
            resolve_turn(BOUND, replace(baseline, name_binding=replace(proof, names_sha256="1" * 64)), no_draw)
        forged = NamesFreeze.bind(proof.base_sha256, (known("A", ("B",)), *official[1:]), PLAYERS,
                                  game=BOUND.game, turn=4)
        with self.assertRaisesRegex(PublicationError, "noms_geles_differents_de_la_publication"):
            app._resolve(BOUND, replace(baseline, name_binding=forged), no_draw)
        # Même un nom légitime est une entrée de confiance, pas une activation de l'ordre.
        gift = Order("cadeau", "C", Action.GIFT_FLEET, "FC", "A")
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            app._resolve(BOUND, replace(baseline, orders=(gift,)), no_draw)

    def test_checkpoint_rejects_substitution_and_restores_the_same_once_sealed_batch(self):
        now = H - TICK
        clock = lambda: now
        game = GameTurns(MEMBERS, seed(), clock=clock, mode=Mode.AUTOMATED)
        game.open(BOUND, H)
        game.submit(ACCOUNT, 4, (MOVE,))
        now = H
        first = game.close(4)
        payload = _checkpoint.capture(game, {})
        with self.subTest("source publiée substituée"):
            changed = json.loads(payload)
            changed["initial_reports"][0]["known_names"]["names"] = ["B"]
            with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(json.dumps(changed), clock)
        with self.subTest("preuve absente"):
            changed = json.loads(payload)
            changed["turns"][0]["freeze"].pop("name_binding")
            with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(json.dumps(changed), clock)
        restored, plans = _checkpoint.restore(payload, clock)
        self.assertEqual(restored.close(4), first)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)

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
        bad["liaison_noms"] = _checkpoint._encode_extra(mixed)
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps({"dossier": bad, "sha256": _digest(bad)}, default=_checkpoint._encode_extra))
        bad.pop("liaison_noms")
        bad["format"] = FORMAT
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps({"dossier": bad, "sha256": _digest(bad)}))
