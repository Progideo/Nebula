"""R02 A6 : nommer après capture, avec un libellé distinct de l'identifiant."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, COMBAT_PILOT_PROFILE, InvalidTurn, NamedWorld, Order, UnsupportedScenario,
    WORLD_NAMING_PROFILE, WorldNameOrder, order_shape,
)
from nebula.durable import DurableGame
from nebula.knowledge import NamedWorldIntel, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import GameTurns, Mode
from test_mining_conventions_turn import mine_at
from test_mixed_protections_turn import CASE as MIXED, FIRE as FIRE_PROTECTIONS
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view, run
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


STATE = replace(BASE, profile=WORLD_NAMING_PROFILE)
FIRST = WorldNameOrder("z-d'abord", "A", Action.NAME_WORLD, "A0", name="Nom provisoire")
LAST = WorldNameOrder("a-ensuite", "A", Action.NAME_WORLD, "A0", name="Île d’Aurore — « Phare »")


def prior_reports(state=STATE):
    return tuple(PublishedReport(prior_view(view, state, role)) for view, role in (
        (A_REPORT, "empereur"), (B_REPORT, "antiquaire"),
    ))


class WorldNamingTurnTests(unittest.TestCase):
    def test_naming_keeps_the_mixed_protection_decision_in_the_same_turn(self):
        state = replace(MIXED, profile=WORLD_NAMING_PROFILE)
        result = run(LAST, FIRE_PROTECTIONS, state=state)
        protected = record(result.phase("14").worlds, "B0")
        self.assertEqual((protected.vi, protected.vp), (2, 1))
        self.assertEqual(record(result.phase("16").worlds, "A0").name, LAST.name)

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

    def test_naming_looks_at_current_owner_after_ordinary_capture(self):
        state = change(STATE, "B0", industries=0)
        war = Order("guerre-A", "A", Action.SET_WAR, "FA")
        move = Order("arriver-B0", "A", Action.MOVE, "FA", "B0")
        incoming = replace(LAST, subject="B0", name="Nouvelle vigie")
        old = replace(FIRST, player="B", subject="B0")
        result = run(old, incoming, war, move, state=state)
        captured = record(result.phase("capture").worlds, "B0")
        self.assertEqual(captured.owner, "A")
        self.assertNotIsInstance(captured, NamedWorld)
        self.assertEqual(record(result.phase("16").worlds, "B0").name, incoming.name)
        self.assertFalse(record(result.outcomes, old.id).applied)
        self.assertEqual(record(result.outcomes, old.id).reason, "nommage_monde_non_possede")
        self.assertTrue(record(result.outcomes, incoming.id).applied)
        view_a = prior_reports(state)[0].knowledge
        self.assertTrue(preview(view_a, state.profile, (incoming,)).review.accepted)
        self.assertEqual(preview(view_a, state.profile, (incoming,)).certain, ())

    def test_invalid_text_shape_and_older_profiles_are_rejected(self):
        for text in ('un "guillemet"', "adresse@example", "ligne\nsuivante", "ligne\r2", "x\u2028y", "x\x00y", "  ", ""):
            with self.subTest(text=text):
                invalid = replace(LAST, name=text)
                self.assertFalse(order_shape(invalid))
                with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                    run(invalid, state=STATE)
        for invalid in (replace(LAST, amount=1), replace(LAST, target="A0"), Order("sans-nom", "A", Action.NAME_WORLD, "A0")):
            with self.subTest(order=invalid), self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(invalid, state=STATE)
        old = replace(STATE, profile=COMBAT_PILOT_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(LAST, state=old)
        self.assertNotIn("16", {phase.phase for phase in run(state=old).phases})
        self.assertFalse(preview(prior_reports()[0].knowledge, STATE.profile, (replace(LAST, subject="caché"),)).review.accepted)
        self.assertFalse(preview(prior_reports()[0].knowledge, old.profile, (LAST,)).review.accepted)

    def test_projection_shows_only_observed_name_and_old_memory_is_not_refreshed(self):
        a, b = (r.knowledge for r in prior_reports())
        result = run(LAST, state=STATE)
        first, hidden = (project_report(result, prior) for prior in (a, b))
        self.assertIs(type(record(first.knowledge.worlds, "A0")), NamedWorldIntel)
        self.assertEqual(record(first.knowledge.worlds, "A0").name, LAST.name)
        self.assertNotIn(LAST.name, repr(hidden))
        elsewhere = replace(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FB" else f for f in STATE.fleets))
        observed = project_report(run(LAST, state=elsewhere), b)
        self.assertEqual(record(observed.knowledge.worlds, "A0").name, LAST.name)
        self.assertNotIn(LAST.id, repr(observed.orders))
        self.assertEqual(observed.knowledge.encounters, project_report(run(state=elsewhere), b).knowledge.encounters)
        old_news = record(observed.knowledge.worlds, "A0")
        memory = replace(b, turn=4, worlds=tuple(w for w in b.worlds if w.id != "A0") + (old_news,))
        later = replace(STATE, turn=5, revision="suite", worlds=result.final.worlds)
        second = project_report(run(FIRST, state=later), memory)
        self.assertEqual(record(second.knowledge.worlds, "A0"), old_news)
        self.assertNotIn(FIRST.name, repr(second))

    def test_unowned_hidden_mine_does_not_change_preview_or_give_naming_rights(self):
        state = mine_at(STATE, "N", possession=1, owner="B", population=10, cap=10, industries=0, mining_capacity=2)
        attempt = replace(LAST, subject="N")
        published = prior_reports()[0].knowledge
        intention = preview(published, STATE.profile, (attempt,))
        self.assertTrue(intention.review.accepted)
        self.assertEqual(intention.certain, ())
        for outcome in (run(attempt, state=STATE), run(attempt, state=state)):
            self.assertEqual(record(outcome.outcomes, attempt.id).reason, "nommage_monde_non_possede")
            self.assertNotIsInstance(record(outcome.final.worlds, "N"), NamedWorld)
        with self.assertRaisesRegex(UnsupportedScenario, "nommage_monde_hors_tranche"):
            run(replace(attempt, player="B"), state=state)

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
