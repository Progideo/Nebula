"""R02 VII.3.6 et VIII.1 : cadeau raccordé au poids 17."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.published_names import PublishedNames
from tests.partie.test_turns import H, TICK
from tests.regles.test_piracy_turn import report_seed, situation
from tests.regles.test_published_names_turn import MEMBERS
from tests.regles.test_research_turn import record


MOVE = Order("approche", "A", Action.MOVE, "FA", "N")
GIFT = Order("cadeau", "A", Action.GIFT_FLEET, "FA", "B")
REVERSE = Order("retour", "B", Action.GIFT_FLEET, "FB", "A")


class FleetGiftTurnTests(unittest.TestCase):

    def test_ownership_is_read_after_piracy_before_the_gift(self):
        state = replace(situation(), profile=COMPLETE_PROFILE)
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
