"""R02 V.2, VI.2.1 et VIII.1 : pillage au poids 16, convention D16."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Event, InvalidTurn, Order, PlunderedMiningWorld, PlunderedNamedWorld, PlunderedWorld,
    UnsupportedScenario, WORLD_NAMING_PROFILE, WORLD_PLUNDER_PROFILE, order_shape,
)
from nebula.durable import DurableGame
from nebula.knowledge import PlunderedNamedWorldIntel, PlunderedWorldIntel, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_mining_conventions_turn import mine_at
from test_observation_research_turn import A_REPORT, B_REPORT, prior_view
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_route_turn import finish
from test_turns import H, TICK
from test_world_naming_turn import LAST as NAME, STATE as BASE, prior_reports


STATE = replace(BASE, profile=WORLD_PLUNDER_PROFILE, final_turn=20)
MINE = mine_at(STATE, "A0", possession=2, population=31, cap=32, industries=2, mp=7, mining_capacity=3)
MINE = replace(MINE, players=(replace(MINE.players[0], role="marchand"), MINE.players[1]))
PLUNDER = Order("pillage-local", "A", Action.PLUNDER_WORLD, "A0")


def run(*orders, state=STATE, draw=lambda _key, bound: bound - 1):
    return finish(state, orders, draw)


def world(result, ident="A0"):
    return record(result.final.worlds, ident)


def next_state(state, result):
    return replace(state, turn=state.turn + 1, revision=f"suite-{state.turn}",
                   worlds=result.final.worlds, fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


class WorldPlunderTurnTests(unittest.TestCase):
    def test_d16_discriminates_rounding_and_keeps_a_last_inhabitant(self):
        for before, expected in ((1, 1), (2, 1), (30, 20), (31, 21), (32, 21)):
            with self.subTest(before=before):
                state = change(STATE, "A0", population=before, cap=35, industries=0, mp=41)
                result = run(PLUNDER, state=state)
                landed = record(result.phase("16").worlds, "A0")
                self.assertIs(type(landed), PlunderedWorld)
                self.assertEqual((landed.population, landed.owner, landed.mp), (expected, "A", 41))
                self.assertEqual((landed.plunder_count, landed.plunder_countdown), (1, 4))
                self.assertEqual(world(result), replace(landed, active=0))
                self.assertEqual(result.events, (Event("16", "pillage_monde", "A0", "A", amount=before - expected),))
                self.assertEqual(result.draws, ())
                self.assertEqual(result.score("A").motives[-1], ("pillages", -40))
                self.assertEqual(result.score("A").delta, expected // 10 - 40)
                self.assertEqual(result.score("B").motives, ())

    def test_four_turns_of_no_extraction_but_no_loss_of_stock_or_industry(self):
        first = run(PLUNDER, state=MINE)
        capped = change(MINE, "A0", possession_turns=6, mining_capacity=10)
        self.assertTrue(record(run(PLUNDER, state=capped).outcomes, PLUNDER.id).applied)
        self.assertIs(type(world(first)), PlunderedMiningWorld)
        self.assertEqual((world(first).population, world(first).possession_turns), (21, 3))
        self.assertEqual(world(first).active, 2)
        state = MINE
        result = first
        for countdown, people in ((3, 23), (2, 25), (1, 27)):
            state = next_state(state, result)
            result = run(PLUNDER, state=state)
            self.assertFalse(record(result.outcomes, PLUNDER.id).applied)
            self.assertEqual(record(result.outcomes, PLUNDER.id).reason, "pillage_monde_en_recuperation")
            site = world(result)
            self.assertEqual((site.plunder_countdown, site.plunder_count, site.population, site.mp, site.active),
                             (countdown, 1, people, 7, 2))
            self.assertNotIn(("pillages", -40), result.score("A").motives)
        state = next_state(state, result)
        recovered = run(state=state)
        site = world(recovered)
        self.assertEqual((site.plunder_countdown, site.plunder_count, site.population, site.mp, site.possession_turns),
                         (0, 1, 29, 11, 7))
        self.assertIn(Event("mise_au_point", "extraction_mp", "A0", "A", amount=4), recovered.events)

        # À historique de pillage égal, une mine loin d'un palier de
        # possession reste repillable dès que le rapport affiche Pi=1/1.
        early = change(state, "A0", possession_turns=2)
        again = run(PLUNDER, state=early)
        site = world(again)
        self.assertEqual((site.plunder_countdown, site.plunder_count, site.population, site.mp), (4, 2, 18, 7))
        self.assertEqual(site.mining_capacity, 3)
        self.assertIn(("pillages", -40), again.score("A").motives)

    def test_ambiguous_mine_interactions_do_not_take_a_decision_in_the_engine(self):
        for possession in (3, 4, 5, 6):
            with self.subTest(possession=possession), self.assertRaisesRegex(UnsupportedScenario, "palier_mine_pillee_hors_tranche"):
                run(PLUNDER, state=change(MINE, "A0", possession_turns=possession))
        first = run(PLUNDER, state=MINE)
        still_blocked = change(next_state(MINE, first), "A0", possession_turns=6)
        with self.assertRaisesRegex(UnsupportedScenario, "palier_mine_pillee_hors_tranche"):
            run(state=still_blocked)
        empire = replace(MINE, players=STATE.players)
        with self.assertRaisesRegex(UnsupportedScenario, "score_empereur_mine_pillee_hors_tranche"):
            run(PLUNDER, state=empire)
        with self.assertRaisesRegex(UnsupportedScenario, "score_empereur_mine_pillee_hors_tranche"):
            run(state=replace(next_state(MINE, first), players=STATE.players))

        for state, possession, diagnostic in (
            (MINE, 2, None),
            *((MINE, n, "palier_mine_pillee_hors_tranche") for n in (3, 4, 5, 6)),
            (empire, 2, "score_empereur_mine_pillee_hors_tranche"),
        ):
            with self.subTest(diagnostic=diagnostic, possession=possession):
                previous = change(replace(state, turn=3), "A0", possession_turns=possession - 1)
                prior = replace(A_REPORT, turn=2)
                official = PublishedReport._from_candidate(project_report(run(state=previous), prior)).knowledge
                self.assertEqual(record(official.worlds, "A0").details.possession_turns, possession)
                trial = preview(official, WORLD_PLUNDER_PROFILE, (PLUNDER,))
                self.assertEqual(trial.review.accepted, diagnostic is None)
                self.assertEqual(tuple(d.code for d in trial.review.diagnostics), (diagnostic,) if diagnostic else ())

    def test_owner_is_decided_after_capture_and_naming_does_not_change_the_pillage(self):
        state = change(STATE, "B0", industries=0, population=32, cap=32)
        old = replace(PLUNDER, id="ancien", player="B", subject="B0")
        new = replace(PLUNDER, id="nouveau", subject="B0")
        orders = (old, new, replace(NAME, subject="B0"), Order("guerre", "A", Action.SET_WAR, "FA"),
                  Order("avance", "A", Action.MOVE, "FA", "B0"))
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        captured = record(result.phase("capture").worlds, "B0")
        self.assertEqual((captured.owner, captured.population), ("A", 32))
        site = world(result, "B0")
        self.assertIs(type(site), PlunderedNamedWorld)
        self.assertEqual((site.owner, site.population, site.name, site.plunder_count), ("A", 21, NAME.name, 1))
        self.assertEqual(record(result.outcomes, old.id).reason, "pillage_monde_non_possede")
        self.assertTrue(record(result.outcomes, new.id).applied)
        self.assertNotIn(("pillages", -40), result.score("B").motives)

    def test_existing_mineral_recovery_is_preserved_after_capture(self):
        state = replace(STATE, players=MINE.players)
        first = run(replace(PLUNDER, player="B", subject="B0"),
                    state=mine_at(state, "B0", possession=2, population=30, cap=30, industries=0,
                                  mp=11, mining_capacity=3))
        second = run(Order("guerre", "A", Action.SET_WAR, "FA"), Order("avance", "A", Action.MOVE, "FA", "B0"),
                     replace(PLUNDER, subject="B0"), state=next_state(state, first))
        site = world(second, "B0")
        self.assertEqual((site.owner, site.possession_turns, site.plunder_count, site.plunder_countdown, site.mp),
                         ("A", 1, 1, 3, 11))
        self.assertEqual(record(second.outcomes, PLUNDER.id).reason, "pillage_monde_en_recuperation")

        unplundered = mine_at(state, "B0", possession=6, population=30, cap=30, industries=0, mp=11, mining_capacity=3)
        captured_and_plundered = run(
            Order("guerre", "A", Action.SET_WAR, "FA"), Order("avance", "A", Action.MOVE, "FA", "B0"),
            replace(PLUNDER, subject="B0"), state=unplundered,
        )
        after = world(captured_and_plundered, "B0")
        self.assertEqual((after.owner, after.possession_turns, after.plunder_countdown), ("A", 1, 4))

        with self.assertRaisesRegex(UnsupportedScenario, "score_empereur_mine_pillee_hors_tranche"):
            incoming_empire = replace(next_state(state, first), players=STATE.players)
            run(Order("guerre", "A", Action.SET_WAR, "FA"), Order("avance", "A", Action.MOVE, "FA", "B0"),
                state=incoming_empire)

    def test_empire_uses_own_published_class_even_for_a_visible_unowned_target(self):
        order = replace(PLUNDER, subject="N")
        for owner in (None, "B"):
            with self.subTest(owner=owner):
                case = replace(STATE, turn=3)
                kwargs = dict(owner=owner, population=10, cap=10, mining_capacity=3)
                case = change(case, "N", **kwargs) if owner is None else mine_at(case, "N", possession=0, **kwargs)
                snapshot = run(state=case)
                official = PublishedReport._from_candidate(project_report(snapshot, replace(A_REPORT, turn=2))).knowledge
                site = record(official.worlds, "N")
                self.assertFalse(hasattr(site.details, "own_role"))
                self.assertEqual(site.details.mining_capacity, 3)
                review = preview(official, WORLD_PLUNDER_PROFILE, (order,)).review
                self.assertEqual(tuple(d.code for d in review.diagnostics), ("score_empereur_mine_pillee_hors_tranche",))
                stale = replace(official, worlds=tuple(replace(w, seen_turn=2) if w.id == "N" else w
                                                       for w in official.worlds))
                self.assertTrue(preview(stale, WORLD_PLUNDER_PROFILE, (order,)).review.accepted)

    def test_input_validation_and_ambiguity_are_separate_from_resolution(self):
        before = prior_reports()[0].knowledge
        for invalid in (replace(PLUNDER, target="N"), replace(PLUNDER, amount=1)):
            with self.subTest(order=invalid), self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                self.assertFalse(order_shape(invalid))
                run(invalid)

        duplicate = replace(PLUNDER, id="deux")
        for pair in ((PLUNDER, duplicate), (duplicate, PLUNDER)):
            self.assertFalse(preview(before, WORLD_PLUNDER_PROFILE, pair).review.accepted)
            with self.assertRaisesRegex(InvalidTurn, "pillages_multiples_meme_monde"):
                run(*pair)

        invisible = replace(PLUNDER, subject="X")
        self.assertFalse(preview(before, WORLD_PLUNDER_PROFILE, (invisible,)).review.accepted)
        unowned = replace(PLUNDER, subject="N")
        intention = preview(before, WORLD_PLUNDER_PROFILE, (unowned,))
        self.assertTrue(intention.review.accepted)
        self.assertEqual(intention.certain, ())
        for state in (STATE, change(STATE, "N", owner="B", population=13, cap=13)):
            self.assertEqual(record(run(unowned, state=state).outcomes, unowned.id).reason, "pillage_monde_non_possede")

        news = record(project_report(run(PLUNDER), before).knowledge.worlds, "A0")
        for observed, current, accepted in ((2, True, False), (2, False, True), (1, True, True)):
            with self.subTest(observed=observed, current=current):
                seen_turn = before.turn if current else before.turn - 1
                intel = replace(news, seen_turn=seen_turn, plunder_countdown=observed)
                prior = replace(before, worlds=tuple(intel if w.id == intel.id else w for w in before.worlds))
                projection = preview(prior, WORLD_PLUNDER_PROFILE, (PLUNDER,))
                self.assertEqual(projection.review.accepted, accepted)
                self.assertEqual(projection.certain, ())

        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(PLUNDER, state=replace(STATE, profile=WORLD_NAMING_PROFILE))
        with self.assertRaisesRegex(UnsupportedScenario, "historique_de_pillage_hors_tranche"):
            run(state=replace(next_state(STATE, run(PLUNDER)), profile=WORLD_NAMING_PROFILE))

    def test_plunder_counters_only_follow_current_or_remembered_observations(self):
        a, b = (r.knowledge for r in prior_reports())
        result = run(PLUNDER, NAME)
        own, hidden = (project_report(result, prior) for prior in (a, b))
        published = record(own.knowledge.worlds, "A0")
        self.assertIs(type(published), PlunderedNamedWorldIntel)
        self.assertEqual((published.plunder_count, published.plunder_countdown), (1, 4))
        self.assertEqual(hidden, project_report(run(), b))

        with_presence = replace(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FB" else f for f in STATE.fleets))
        seen = project_report(run(PLUNDER, NAME, state=with_presence), b)
        self.assertNotIn(PLUNDER.id, repr(seen.orders))
        self.assertNotIn(("pillages", -40), seen.score.motives)
        sighting = record(seen.knowledge.worlds, "A0")
        self.assertIs(type(sighting), PlunderedNamedWorldIntel)
        self.assertEqual((sighting.name, sighting.plunder_count, sighting.plunder_countdown), (NAME.name, 1, 4))
        self.assertFalse(hasattr(sighting.details, "own_role"))
        remembered = replace(b, turn=STATE.turn, worlds=tuple(w for w in b.worlds if w.id != "A0") + (sighting,))
        later = run(state=next_state(STATE, result))
        self.assertEqual(world(later).plunder_countdown, 3)
        self.assertEqual(record(project_report(later, remembered).knowledge.worlds, "A0"), sighting)

    def test_reopen_preserves_private_order_results_score_and_countdown_without_recalculation(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(prior_view(prior, MINE, player.role))
                        for prior, player in zip((A_REPORT, B_REPORT), MINE.players))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pillage.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(MINE, H)) as db:
                self.assertEqual(db.submit("compte-A", 4, (PLUNDER,)).receipt.order_count, 1)
                now = H
                frozen = db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                db.publish(4)
                own = db.report("compte-A", 4)
                site = record(own.knowledge.worlds, "A0")
                self.assertIs(type(site), PlunderedWorldIntel)
                self.assertEqual((site.plunder_count, site.plunder_countdown, site.details.population), (1, 4, 21))
                self.assertEqual(db.report("compte-B", 4).orders, ())
                self.assertIn(("pillages", -40), own.score.motives)
                expected = db._read()[0]._publication._resolved[4].result
                next_turn = open_next(db, 4, H + timedelta(hours=1), "suite")
                self.assertEqual(record(next_turn.worlds, "A0"), world(expected))
                self.assertEqual(record(next_turn.players, "A").score, own.score.total)
                dossier = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(dossier), expected)


if __name__ == "__main__":
    unittest.main()
