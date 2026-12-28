"""R02 A6 : nommer après capture, avec un libellé distinct de l'identifiant."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_worlds import NamedWorldIntel
from nebula.partie.next_turn import open_next
from nebula.partie.projection import project_report
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.orders import COMPLETE_PROFILE, Action, WorldNameOrder
from nebula.regles.state import NamedWorld
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view, run
from tests.regles.test_research_turn import MEMBERS, record


STATE = replace(BASE, profile=COMPLETE_PROFILE)
FIRST = WorldNameOrder("z-d'abord", "A", Action.NAME_WORLD, "A0", name="Nom provisoire")
LAST = WorldNameOrder("a-ensuite", "A", Action.NAME_WORLD, "A0", name="Île d’Aurore — « Phare »")


def prior_reports(state=STATE):
    return tuple(rapport(prior_view(view, state, role)) for view, role in (
        (A_REPORT, "empereur"), (B_REPORT, "antiquaire"),
    ))


class WorldNamingTurnTests(unittest.TestCase):

    def test_last_submitted_name_wins_not_the_order_id_and_leaves_world_id_unchanged(self):
        result = run(FIRST, LAST, state=STATE)
        before = record(result.phase("capture").worlds, "A0")
        named = record(result.phase("16").worlds, "A0")
        self.assertNotIsInstance(before, NamedWorld)
        self.assertIs(type(named), NamedWorld)
        self.assertEqual((named.id, named.name, named.links, named.coordinates, named.owner),
                         (before.id, LAST.name, before.links, before.coordinates, before.owner))
        self.assertEqual(record(result.final.worlds, "A0").name, LAST.name)
        self.assertEqual(record(run(LAST, FIRST, state=STATE).final.worlds, "A0").name, FIRST.name)
        self.assertEqual(result.scores, run(state=STATE).scores)
        changes = {o.id: (o.phase, o.applied, o.reason) for o in result.outcomes}
        self.assertEqual(changes, {FIRST.id: ("16", False, "nommage_remplace"), LAST.id: ("16", True, None)})
        self.assertEqual([(e.phase, e.subject, e.player) for e in result.events if e.kind == "nommage_monde"],
                         [("16", "A0", "A")])
        self.assertEqual(record(run(replace(LAST, name="é" * 512), state=STATE).final.worlds, "A0").name, "é" * 512)


    def test_projection_shows_only_observed_name_and_old_memory_is_not_refreshed(self):
        a, b = (r.knowledge for r in prior_reports())
        result = run(LAST, state=STATE)
        first, hidden = (project_report(result, prior) for prior in (a, b))
        self.assertIs(type(record(first.knowledge.worlds, "A0")), NamedWorldIntel)
        self.assertEqual(record(first.knowledge.worlds, "A0").name, LAST.name)
        self.assertNotIn(LAST.name, repr(hidden))
        elsewhere = avec(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FB" else f for f in STATE.fleets))
        observed = project_report(run(LAST, state=elsewhere), b)
        self.assertEqual(record(observed.knowledge.worlds, "A0").name, LAST.name)
        self.assertNotIn(LAST.id, repr(observed.orders))
        self.assertEqual(observed.knowledge.encounters, project_report(run(state=elsewhere), b).knowledge.encounters)
        old_news = record(observed.knowledge.worlds, "A0")
        memory = avec(b, turn=4, worlds=tuple(w for w in b.worlds if w.id != "A0") + (old_news,))
        later = avec(STATE, turn=5, revision="suite", worlds=result.final.worlds)
        second = project_report(run(FIRST, state=later), memory)
        self.assertEqual(record(second.knowledge.worlds, "A0"), old_news)
        self.assertNotIn(FIRST.name, repr(second))


    def test_freeze_binds_submitted_order_and_name_text(self):
        def fingerprint(orders):
            now = H - TICK
            game = GameTurns(MEMBERS, prior_reports(), clock=lambda: now, mode=Mode.AUTOMATED)
            game.open(STATE, H)
            self.assertEqual(game.submit("compte-A", 4, orders).receipt.order_count, len(orders))
            now = H
            return game.close(4).reference.digest

        initial = fingerprint((FIRST, LAST))
        self.assertNotEqual(initial, fingerprint((LAST, FIRST)))
        self.assertNotEqual(initial, fingerprint((FIRST, replace(LAST, name="Autre libellé"))))
        self.assertEqual(initial, fingerprint((FIRST, LAST)))

    def test_sqlite_and_replay_keep_name_in_orders_state_and_only_allowed_reports(self):
        now = H - TICK
        clock = lambda: now
        reports = prior_reports()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "nommage.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertEqual(db.submit("compte-A", 4, (FIRST, LAST)).receipt.order_count, 2)
                now = H
                frozen = db.close(4)
                self.assertEqual([o.name for o in frozen.engine_batch.orders], [FIRST.name, LAST.name])
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                self.assertEqual(db.report("compte-A"), reports[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                own = db.report("compte-A")
                self.assertEqual(record(own.knowledge.worlds, "A0").name, LAST.name)
                self.assertNotIn(LAST.name, repr(db.report("compte-B")))
                self.assertEqual(db.report("compte-A", 3), reports[0])
                state = open_next(db, 4, H.replace(hour=21), "suite")
                self.assertEqual(record(state.worlds, "A0").name, LAST.name)
                expected = db._read()[0]._publication._resolved[4].result
                package = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(package), expected)
