"""D12 : pertes partielles mixtes et départage fixe de la FAQ R-J04."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    AMBUSH_SUPPRESSION_PROFILE, COMBAT_PILOT_PROFILE, MIXED_PROTECTIONS_PROFILE, UnsupportedScenario,
)
from nebula._protection_turn import _mixed_protection_losses
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet, preview
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_protection_fire_turn import (
    A_REPORT, B_REPORT, COUNTER, FIRE, MEMBERS, STATE, change, record, run, target, update_fleet, view,
)
from test_turns import H, TICK
from parite_fuzz import before_p8


CASE = change(update_fleet(replace(STATE, profile=MIXED_PROTECTIONS_PROFILE), "FA", vc=8),
              "B0", vi=5, vp=2)


class MixedProtectionTests(unittest.TestCase):
    def test_discriminating_faq_case_never_spends_a_draw_or_hurts_the_world(self):
        result = run(FIRE, state=CASE)
        self.assertEqual(target(result), replace(target(result, "13"), vi=2, vp=1))
        self.assertEqual(result.draws, ())
        self.assertEqual([(e.kind, e.amount) for e in result.events if e.phase == "14"],
                         [("tir_protections", None), ("perte_vi_combat", 3), ("perte_vp_combat", 1)])
        self.assertEqual(target(result, "capture").owner, "B")
        for prior in (AMBUSH_SUPPRESSION_PROFILE, COMBAT_PILOT_PROFILE):
            with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "repartition_protections_mixtes_hors_tranche"):
                run(FIRE, state=replace(CASE, profile=prior))
            # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
            run(FIRE, state=replace(CASE, profile=prior))

    def test_split_matches_each_successive_loss_and_does_not_assume_small_stocks(self):
        for vi in range(10):
            for vp in range(10):
                i, p = vi, vp
                for losses in range(vi + vp + 1):
                    self.assertEqual(_mixed_protection_losses(vi, vp, losses), (vi - i, vp - p))
                    if i > p:
                        i -= 1
                    elif p:
                        p -= 1
        self.assertEqual(_mixed_protection_losses(10**12, 10**12, 10**12 + 1),
                         (5 * 10**11, 5 * 10**11 + 1))

    def test_hidden_defence_changes_result_but_not_the_preview(self):
        altered = replace(CASE, players=(CASE.players[0], replace(CASE.players[1], defence=6)))
        self.assertNotEqual(target(run(FIRE, state=CASE)).vp, target(run(FIRE, state=altered)).vp)
        public = view(A_REPORT, CASE)
        def preview_for(state, profile):
            with TemporaryDirectory() as folder, DurableGame.create(
                Path(folder) / "test.sqlite", MEMBERS, (PublishedReport(public), PublishedReport(view(B_REPORT, CASE))),
                clock=lambda: H - TICK, mode=Mode.AUTOMATED, first_turn=(replace(state, profile=profile), H),
            ) as game:
                context = game.player_turn("compte-A")
                return preview(context.knowledge, context.profile, (FIRE,))

        with before_p8(None):
            narrow = preview_for(CASE, AMBUSH_SUPPRESSION_PROFILE)
        # Lot P8 (NBL-D163) : D12 s'applique aussi là où le profil refusait ; l'aperçu n'annonce plus de levée.
        self.assertNotIn("protections_mixtes_destruction_totale_a_verifier",
                         {d.code for d in preview_for(CASE, AMBUSH_SUPPRESSION_PROFILE).review.diagnostics})
        extended = preview_for(CASE, MIXED_PROTECTIONS_PROFILE)
        self.assertEqual(extended, preview_for(altered, MIXED_PROTECTIONS_PROFILE))
        self.assertTrue(extended.review.accepted)
        self.assertTrue(extended.conditional)
        self.assertIsNone(extended.conditional[0].amount)
        code = "protections_mixtes_destruction_totale_a_verifier"
        self.assertIn(code, {d.code for d in narrow.review.diagnostics})
        self.assertNotIn(code, {d.code for d in extended.review.diagnostics})

    def test_round_replays_private_reports_without_database_or_draws(self):
        now = H - TICK
        clock = lambda: now
        a = PublishedReport(view(A_REPORT, CASE))
        b = PublishedReport(view(B_REPORT, CASE), (TotalFleet("FA", "A", "B0", 8),))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "protections.sqlite"
            with DurableGame.create(path, MEMBERS, (a, b), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(CASE, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", 4, (FIRE,)).receipt)
                self.assertIsNotNone(game.submit("compte-B", 4, (COUNTER,)).receipt)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual((game.report("compte-A"), game.report("compte-B")), (a, b))
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                first, second = (game.report(f"compte-{player}") for player in "AB")
                self.assertEqual(record(first.knowledge.own_fleets, "FA").vc, 4)
                protections = record(second.knowledge.worlds, "B0").details
                self.assertEqual((protections.vi, protections.vp), (2, 1))
                result = game._read()[0]._publication._resolved[4].result
                without_db = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(without_db), result)
