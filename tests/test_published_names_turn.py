"""R02 VII.3 / VIII.1 : rubrique des noms et frontière de publication."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import Action, Fleet, Order, PIRACY_PROFILE, PUBLISHED_NAMES_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import project_report
from nebula.local_pilot import open_next
from nebula.publication import GamePublication, PlayerAccessDenied, PublicationError
from nebula.published_names import PublishedNames
from nebula.turns import Mode
from test_piracy_turn import MOVE, PLAYERS, VICTIM, report_seed, situation
from test_route_turn import finish
from test_turns import H, TICK


MEMBERS = {f"compte-{player}": player for player in "ABC"}
RETURN = Order("retour", "A", Action.MOVE, "FA", "P")
STATE = replace(situation(ready=False, victim=replace(VICTIM, peaceful=True), players=(
    replace(PLAYERS[0], role="empereur"), *PLAYERS[1:]), extra=(Fleet("FC", "C", "H", 1, 0, 0),)),
    profile=PUBLISHED_NAMES_PROFILE)


def known(player, names=(), turn=3):
    return PublishedNames(STATE.game, turn, player, names)


def seed():
    return tuple(replace(report_seed(STATE, player), known_names=known(player, ("A",) if player == "C" else ()))
                 for player in "ABC")


class PublishedNamesTurnTests(unittest.TestCase):
    def test_contact_is_acquired_at_the_end_but_not_by_a_sighting_or_older_encounter_record(self):
        a, _, c = seed()
        probe = Order("sondage", "A", Action.PROBE_VC, "FA", "N")
        result = finish(STATE, (probe,))
        prior = replace(a.knowledge, encounters=("B",))  # ancien registre web, pas une rubrique officielle
        projected = project_report(result, prior, prior_names=a.known_names)
        self.assertEqual(projected.known_names, known("A", turn=4))
        self.assertEqual(projected.knowledge.encounters, ("B",))

        arrival = finish(STATE, (MOVE,))
        self.assertEqual(project_report(arrival, a.knowledge, prior_names=a.known_names).known_names,
                         known("A", ("B",), turn=4))
        self.assertEqual(project_report(arrival, c.knowledge, prior_names=c.known_names).known_names,
                         known("C", ("A",), turn=4))
        self.assertEqual(project_report(arrival, c.knowledge, prior_names=c.known_names).knowledge.encounters, ())

    def test_official_section_is_private_persists_and_cannot_anticipate_a_rendezvous(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "noms.sqlite3"
            with DurableGame.create(path, MEMBERS, seed(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertTrue(db.submit("compte-A", 4, (MOVE,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertFalse(db.report("compte-A").known_names.permits_reference(
                    "B", game=STATE.game, turn=4, player="A"))
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                with self.assertRaises(PlayerAccessDenied):
                    db.authorize_exchange("compte-C", ("A",))
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                self.assertEqual(db.report("compte-A", 3).known_names, known("A"))
                self.assertEqual(db.report("compte-B", 4).known_names, known("B", ("A",), turn=4))
                self.assertTrue(db.report("compte-A", 4).known_names.permits_reference(
                    "B", game=STATE.game, turn=5, player="A"))
                db.authorize_exchange("compte-A", ("B",))
                with self.assertRaises(PlayerAccessDenied):
                    db.authorize_exchange("compte-C", ("A",))
                with self.assertRaises(PlayerAccessDenied):
                    db.report("inconnu", 4)
                deadline = H + timedelta(hours=1)
                open_next(db, 4, deadline, "retour")
                self.assertTrue(db.submit("compte-A", 5, (RETURN,)).review.accepted)
                now = deadline
                db.close(5)
                db.prepare_draws(5, {})
                db.resolve(5)
                db.publish(5)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 5).known_names, known("A", ("B",), turn=5))
                self.assertEqual(db.report("compte-C", 5).known_names, known("C", ("A",), turn=5))
                self.assertEqual(db.report("compte-A", 3).known_names, known("A"))

    def test_report_bindings_fail_closed_and_old_format_keeps_its_shape(self):
        a, b, c = seed()
        for invalid in (replace(a, known_names=None), replace(a, known_names=b.known_names),
                        replace(a, known_names=known("A", ("inconnu",))),
                        replace(a, known_names=known("A", ("A",))),
                        replace(a, known_names=known("A", turn=2))):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(PublicationError, "noms_publies_non_rattaches"):
                GamePublication(MEMBERS, (invalid, b, c))
        old = replace(STATE, profile=PIRACY_PROFILE)
        old_report = report_seed(old, "A")
        self.assertNotIn("known_names", _checkpoint._encode_extra(old_report))
        projected = project_report(finish(old, (MOVE,)), old_report.knowledge)
        self.assertIsNone(projected.known_names)
