"""Autoriser un pillage, et le droit du Pirate évincé (R02 § VII.3 et VI.2.1)."""

from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.checkpoint_format import encode_record
from nebula.partie.durable import DurableGame
from nebula.partie.next_turn import next_snapshot, open_next
from nebula.partie.projection import project_report
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import Mode, TurnFlowError
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, WorldNameOrder
from nebula.regles.published_names import NamesFreeze
from nebula.regles.result import Event
from nebula.regles.state import FrozenOrdersWithNames
from tests.aides.parties import resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_piracy_turn import report_seed
from tests.regles.test_pirate_plunder_turn import PLUNDER, situation_pillage
from tests.regles.test_published_names_turn import MEMBERS, known
from tests.regles.test_research_turn import record


STATE = replace(situation_pillage(), profile=COMPLETE_PROFILE, plunder_grants=())
CAPTURE = Order("prise-B", "B", Action.MOVE, "FB", "P")
PI = Order("pi-B", "B", Action.DECLARE_PLUNDERER, "B", "A")
NPI = Order("npi-B", "B", Action.REVOKE_PLUNDERER, "B", "A")
NAME = WorldNameOrder("nom-A", "A", Action.NAME_WORLD, "P", name="nom refusé")


def published(state=STATE):
    observed = {"A": ("B",), "B": ("A",), "C": ("A",)}
    return tuple(replace(report_seed(state, player), known_names=known(player, observed[player], turn=state.turn - 1))
                 for player in sorted(observed))


def resolve(*orders, initial=STATE, sources=None):
    sources = tuple(report.known_names for report in published(initial)) if sources is None else sources
    binding = NamesFreeze.bind("a" * 64, sources, tuple(MEMBERS.values()), game=initial.game, turn=initial.turn)
    batch = FrozenOrdersWithNames(initial.game, initial.turn, initial.revision, orders, binding)
    return resoudre(initial, batch, lambda _key, bound: bound - 1)


class PlunderDeclarationsTests(unittest.TestCase):
    def test_pi_is_effective_at_weight_one_and_allows_only_the_lost_worlds_plunder(self):
        orders = (CAPTURE, PLUNDER, PI, NAME)
        result = resolve(*orders)
        self.assertEqual(result, resolve(*reversed(orders)))
        self.assertEqual(result.plunder_grants, (("B", "A"),))
        self.assertIn(Event("1", "declarer_pilleur", "A", "B"), result.events)
        self.assertTrue(record(result.outcomes, PI.id).applied)
        self.assertEqual(record(result.outcomes, PI.id).phase, "1")
        self.assertEqual((record(result.phase("capture").worlds, "P").owner,
                          record(result.phase("capture").worlds, "P").population), ("B", 30))
        pillaged = record(result.final.worlds, "P")
        self.assertEqual((pillaged.owner, pillaged.population, pillaged.plunder_count), ("B", 20, 1))
        self.assertTrue(record(result.outcomes, PLUNDER.id).applied)
        self.assertEqual(record(result.outcomes, NAME.id).reason, "nommage_monde_non_possede")
        self.assertEqual(dict(result.score("A").motives)["pillages"], 80)
        self.assertNotIn("pillages", dict(result.score("B").motives))

    def test_private_permission_survives_sqlite_and_replays_after_publication(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pi-et-reprise.sqlite3"
            with DurableGame.create(path, MEMBERS, published(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertTrue(db.submit("compte-B", 4, (PI,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                for player, source in (("A", published()[0]), ("C", published()[2])):
                    without = project_report(resolve(), source.knowledge, prior_names=source.known_names)
                    self.assertEqual(db.report(f"compte-{player}", 4).orders, ())
                    self.assertEqual(db.report(f"compte-{player}", 4).knowledge.worlds, without.knowledge.worlds)
                    self.assertNotIn("plunder_grants", encode_record(db.report(f"compte-{player}", 4)))
                self.assertEqual(record(db.report("compte-B", 4).orders, PI.id).applied, True)
                following = next_snapshot(db, 4, "tour-5")
                deadline = H + timedelta(hours=1)
                self.assertEqual(following.plunder_grants, (("B", "A"),))
                with self.assertRaisesRegex(TurnFlowError, "declarations_pilleurs_differentes_du_resultat"):
                    db.open(replace(following, plunder_grants=()), deadline)
                open_next(db, 4, deadline, "tour-5")
                self.assertTrue(db.submit("compte-A", 5, (PLUNDER,)).review.accepted)
                self.assertTrue(db.submit("compte-B", 5, (CAPTURE,)).review.accepted)
                now = deadline
                db.close(5)
                db.prepare_draws(5, {})
                db.resolve(5)
                db.publish(5)
                self.assertTrue(record(db.report("compte-A", 5).orders, PLUNDER.id).applied)
                self.assertEqual(db.report("compte-B", 5).orders[0].id, CAPTURE.id)
                payload = capture_replay(db, 5)
                frozen_result = db._read()[0]._publication._resolved[5].result
            path.unlink()
        self.assertEqual(json.loads(payload)["dossier"]["instantane"]["plunder_grants"], [["B", "A"]])
        self.assertEqual(replay(payload), frozen_result)
