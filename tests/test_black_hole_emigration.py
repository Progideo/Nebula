"""Oracles R02 IV.2 p.14–15, sans traversée ni découverte par les habitants."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Event, FrozenOrders, InvalidTurn, MINING_WORKFORCE_PROFILE, Order, Profile,
    UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel, WorldIntel, preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_local_mining_workforce_turn import STATE as MINES
from test_observation_research_turn import A_REPORT, B_REPORT, prior_view
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


PROFILE = Profile(slice="emigration-trou-noir/1")
HOLE = World("BH", ("A0", "N", "RX"), (70, 71), None, 0, 0, 0, 0, 0, 0, kind="trou_noir")
HIDDEN = World("RX", ("BH",), (80, 81), None, 0, 7, 0, 0, 0, 0)
STATE = replace(
    MINES, profile=PROFILE,
    players=tuple(replace(p, rad=2) if p.id == "A" else p for p in MINES.players),
    worlds=tuple(replace(w, links=tuple(sorted((*w.links, "BH"))), cap=5) if w.id in ("A0", "N") else w
                 for w in MINES.worlds) + (HOLE, HIDDEN),
    fleets=tuple(f for f in MINES.fleets if f.id != "FA"),
)


def previous_report(view, role, base):
    known = prior_view(view, STATE, role)
    return replace(known, worlds=tuple(replace(item, links=record(STATE.worlds, base).links)
                                       if item.id == base else item for item in known.worlds) + (WorldIntel("BH"),),
                   own_fleets=tuple(f for f in known.own_fleets if f.id != "FA"))


A = previous_report(A_REPORT, "empereur", "A0")
B = previous_report(B_REPORT, "antiquaire", "N")
SEND = Order("emigres-a", "A", Action.EMIGRATE, "A0", "BH", amount=1)
B_SEND = Order("emigres-b", "B", Action.EMIGRATE, "N", "BH", amount=1)
PROBE = Order("sonde-a", "A", Action.PROBE_VC, "SONDE", "BH")
MOVE = Order("passage", "A", Action.MOVE, "SONDE", "BH")
GROWTH = (STATE.game, 4, "mise_au_point", "croissance", "A0", 0)


def change(state, ident, **patch):
    return replace(state, worlds=tuple(replace(w, **patch) if w.id == ident else w for w in state.worlds))


def run(*orders, state=STATE):
    def draw(key, bound):
        if key != GROWTH or bound != 10:
            raise AssertionError((key, bound))
        return 9

    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


class BlackHoleEmigrationTests(unittest.TestCase):
    def test_weight_five_debits_and_d13_uses_only_population_locally_remaining(self):
        result = run(SEND)
        for weight, population, stock in (("4", 5, 4), ("5", 4, 3), ("mise_au_point", 4, 7)):
            source = record(result.phase(weight).worlds, "A0")
            self.assertEqual((source.population, source.mp), (population, stock))
        before = {w.id: w for w in result.phase("4").worlds}
        after = {w.id: w for w in result.phase("5").worlds}
        self.assertEqual({ident for ident in before if before[ident] != after[ident]}, {"A0"})
        self.assertEqual((after["BH"].population, after["BH"].owner, after["RX"].population), (0, None, 0))
        self.assertEqual(tuple(e for e in result.events if e.phase == "5"),
                         (Event("5", "emigration_perdue", "A0", "A", "BH", 1),))
        self.assertTrue(result.outcomes[0].applied)
        self.assertEqual(tuple(d.key for d in result.draws), (GROWTH,))
        self.assertEqual(result.final.fleets, result.phase("4").fleets)
        for ident in ("BH", "RX"):
            empty = record(result.final.worlds, ident)
            self.assertEqual((empty.owner, empty.population, empty.mp), (None, 0, 0))

    def test_two_departures_have_no_leader_and_do_not_mix_with_ordinary_arrival(self):
        other = replace(SEND, id="normal", target="N")
        state = change(STATE, "A0", industries=2)
        result = run(SEND, B_SEND, other, state=state)
        self.assertEqual(result, run(other, B_SEND, SEND, state=state))
        frame = result.phase("5")
        self.assertEqual(record(frame.worlds, "A0").population, 3)
        self.assertEqual(record(frame.worlds, "N").population, 5)
        self.assertIsNone(record(frame.worlds, "BH").owner)
        self.assertNotIn("capture_emigration", tuple(e.kind for e in result.events))
        author = project_report(result, A)
        self.assertEqual(record(author.knowledge.worlds, "N").seen_turn, 4)
        self.assertEqual(record(author.knowledge.worlds, "BH"), WorldIntel("BH"))

    def test_preview_uses_public_knowledge_and_only_a_separate_probe_identifies(self):
        ordinary = change(STATE, "BH", kind="ordinaire", cap=9)
        # Le premier rapport est volontairement le même dans les deux états réels.
        previews, author_reports = [], []
        for initial in (STATE, ordinary):
            views = tuple(PublishedReport(view) for view in (A, B))
            now = H - TICK
            with TemporaryDirectory() as folder:
                with DurableGame.create(Path(folder) / "tour.db", MEMBERS, views, clock=lambda: now,
                                        mode=Mode.AUTOMATED, first_turn=(initial, H)) as db:
                    context = db.player_turn("compte-A")
                    previews.append(preview(context.knowledge, context.profile, (SEND,)))
            author_reports.append(project_report(run(SEND, state=initial), A))
        self.assertEqual(previews[0], previews[1])
        self.assertTrue(previews[0].review.accepted)
        self.assertEqual(previews[0].certain, ())
        self.assertEqual(record(author_reports[0].knowledge.worlds, "BH"), WorldIntel("BH"))
        self.assertEqual(record(author_reports[1].knowledge.worlds, "BH").details.population, 1)
        self.assertFalse(author_reports[0].knowledge.encounters)
        self.assertFalse(author_reports[0].captures)
        self.assertEqual(tuple((o.id, o.phase, o.applied) for o in author_reports[0].orders),
                         ((SEND.id, "5", True),))
        self.assertNotIn("RX", {w.id for w in author_reports[0].knowledge.worlds})
        b_report = project_report(run(SEND), B)
        self.assertEqual(b_report, project_report(run(), B))
        self.assertFalse(b_report.orders)

        independently_probed = PublishedReport._from_candidate(project_report(run(SEND, PROBE), A)).knowledge
        intel = record(independently_probed.worlds, "BH")
        self.assertEqual(intel, BlackHoleIntel("BH", 4))
        self.assertFalse(independently_probed.encounters)
        self.assertFalse(preview(independently_probed, PROFILE, (SEND,)).review.accepted)

    def test_existing_guards_and_old_profile_are_unchanged(self):
        with self.assertRaisesRegex(UnsupportedScenario, "emigration_trou_noir_hors_tranche"):
            run(SEND, state=replace(STATE, profile=MINING_WORKFORCE_PROFILE))
        with self.assertRaisesRegex(UnsupportedScenario, "traversee_trou_noir_hors_tranche"):
            run(MOVE)
        for order in (replace(SEND, target="RX"), replace(SEND, subject="N")):
            with self.assertRaisesRegex(InvalidTurn, "emigration_source_ou_liaison_invalide"):
                run(order)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(SEND, amount=2))
        ordinary = replace(SEND, target="N")
        vacant = change(STATE, "N", cap=6)
        new = run(ordinary, state=vacant)
        old = run(ordinary, state=replace(vacant, profile=MINING_WORKFORCE_PROFILE))
        self.assertEqual(replace(new, profile=MINING_WORKFORCE_PROFILE), old)

    def test_sqlite_publication_two_private_reports_and_replay_without_base(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(view) for view in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "rejeu.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertEqual(db.submit("compte-A", 4, (SEND,)).receipt.order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, {GROWTH: (10, 9)})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual((db.report("compte-A", 3), db.report("compte-B", 3)), reports)
                for account, view in (("compte-A", A), ("compte-B", B)):
                    live = db.report(account)
                    self.assertEqual(live, PublishedReport._from_candidate(project_report(run(SEND), view)))
                    self.assertEqual(record(live.knowledge.worlds, "BH"), WorldIntel("BH"))
                package = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(package), expected)
            self.assertEqual(replay(package).events, run(SEND).events)
