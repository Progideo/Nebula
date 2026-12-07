"""R02 VII.3.6 et VIII.1 : cadeau raccordé au poids 17."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, FLEET_GIFT_PROFILE, Order, action_supported
from nebula.durable import DurableGame
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied
from nebula.published_names import PublishedNames
from nebula.turns import Mode
from test_published_names_turn import MEMBERS, STATE, seed
from test_piracy_turn import report_seed, situation
from test_research_turn import record
from test_turns import H, TICK


GIFT_STATE = replace(STATE, profile=FLEET_GIFT_PROFILE)
MOVE = Order("approche", "A", Action.MOVE, "FA", "N")
GIFT = Order("cadeau", "A", Action.GIFT_FLEET, "FA", "B")
REVERSE = Order("retour", "B", Action.GIFT_FLEET, "FB", "A")


class FleetGiftTurnTests(unittest.TestCase):
    def test_first_contact_does_not_authorize_an_anticipated_gift(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "cadeau.sqlite3"
            with DurableGame.create(path, MEMBERS, seed(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(GIFT_STATE, H)) as db:
                refused = db.submit("compte-A", 4, (GIFT,))
                self.assertIsNone(refused.receipt)
                for target in ("C", "inconnu", "A"):
                    self.assertEqual(db.submit("compte-A", 4, (replace(GIFT, target=target),)), refused)
                self.assertTrue(db.submit("compte-A", 4, (MOVE,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                db.publish(4)
                later = H + timedelta(hours=1)
                open_next(db, 4, later, "deuxieme")
                self.assertIsNone(db.submit("compte-B", 5, (REVERSE, replace(
                    MOVE, id="demarre", player="B", subject="FB", target="H"),)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 5, (REVERSE,)).receipt)
                now = later
                db.close(5)
                db.prepare_draws(5, {})
                db.resolve(5)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(5)
                recipient = record(db.report("compte-A", 5).knowledge.own_fleets, "FB")
                self.assertEqual((recipient.vc, recipient.vt, recipient.cargo_mp, recipient.peaceful), (4, 6, 12, True))
                self.assertNotIn("FB", {f.id for f in db.report("compte-B", 5).knowledge.own_fleets})
                self.assertEqual(db.report("compte-A", 5).orders, ())
                self.assertTrue(record(db.report("compte-B", 5).orders, REVERSE.id).applied)
                proof = capture_replay(db, 5)
            path.unlink()
            result = replay(proof)
            self.assertEqual(record(result.phase("piratage").fleets, "FB").owner, "B")
            self.assertEqual(record(result.phase("17").fleets, "FB").owner, "A")
        self.assertFalse(action_supported(STATE.profile, Action.GIFT_FLEET))

    def test_ownership_is_read_after_piracy_before_the_gift(self):
        state = replace(situation(), profile=FLEET_GIFT_PROFILE)
        known = tuple(replace(report_seed(state, player), known_names=PublishedNames(
            state.game, 3, player, ("C",) if player == "B" else ())) for player in "ABC")
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "apres-piratage.sqlite3"
            with DurableGame.create(path, MEMBERS, known, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as db:
                self.assertIsNotNone(db.submit("compte-B", 4, (replace(REVERSE, target="C"),)).receipt)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                db.publish(4)
                self.assertFalse(record(db.report("compte-B", 4).orders, REVERSE.id).applied)
                self.assertNotIn("FB", {f.id for f in db.report("compte-C", 4).knowledge.own_fleets})
                proof = capture_replay(db, 4)
            result = replay(proof)
            self.assertEqual(record(result.phase("piratage").fleets, "FB").owner, "A")
            self.assertEqual(record(result.phase("17").fleets, "FB").owner, "A")
            self.assertEqual(record(result.outcomes, "1:Bretour").reason, "flotte_non_possedee")
            self.assertEqual(result.score("A").delta, 10)
