"""Oracles de la convention D10 avant recherche ou construction."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Order, PROBE_SURPLUS_PROFILE, PROTECTION_FIRE_PROFILE, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, run
from test_radar_projection import PROBE
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


STATE = replace(BASE, profile=PROBE_SURPLUS_PROFILE,
                players=tuple(replace(p, car=2) if p.id == "A" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=2, vt=1, cargo_mp=4) if f.id == "SONDE" else f for f in BASE.fleets))
A = replace(A_REPORT, own_fleets=tuple(replace(f, vc=2, vt=1, cargo_mp=4) if f.id == "SONDE" else f
                                     for f in A_REPORT.own_fleets))
SECOND = replace(PROBE, id="sonde-n", target="N")
CAR = Order("car", "A", Action.RESEARCH_CAR, "A0", amount=10)
BUILD = Order("vc", "A", Action.BUILD_VC, "A0", "SONDE", 1)


def fleet(result, phase):
    return record(result.phase(phase).fleets, "SONDE")


class ProbeSurplusTurnTests(unittest.TestCase):
    def test_only_excess_and_carry_after_actual_car(self):
        result = run(PROBE, state=STATE)
        self.assertEqual((fleet(result, "2").vc, fleet(result, "2").vt, fleet(result, "2").cargo_mp), (1, 1, 3))
        self.assertEqual([(e.phase, e.subject, e.amount) for e in result.events if e.kind == "perte_mp_sondage"],
                         [("2", "SONDE", 1)])
        not_full = replace(STATE, fleets=tuple(replace(f, cargo_mp=3) if f.id == "SONDE" else f for f in STATE.fleets))
        no_loss = run(PROBE, state=not_full)
        self.assertEqual(fleet(no_loss, "2").cargo_mp, 3)
        self.assertFalse(any(e.kind == "perte_mp_sondage" for e in no_loss.events))

    def test_multiple_probes_and_weight_three_do_not_restore_the_excess(self):
        result = run(PROBE, SECOND, CAR, BUILD, state=STATE)
        self.assertEqual(result, run(BUILD, CAR, SECOND, PROBE, state=STATE))
        self.assertEqual((fleet(result, "2").vc, fleet(result, "2").cargo_mp), (0, 2))
        self.assertEqual((fleet(result, "3").vc, fleet(result, "3").cargo_mp), (1, 2))
        self.assertEqual(record(result.players, "A").car, 3)
        self.assertEqual([e.amount for e in result.events if e.kind == "perte_mp_sondage"], [2])

    def test_scope_and_no_hidden_values_in_earlier_report(self):
        estimate = preview(A, PROBE_SURPLUS_PROFILE, (PROBE,))
        self.assertTrue(estimate.review.accepted)
        self.assertEqual(estimate.certain, ())
        self.assertEqual(estimate.review.diagnostics[0].code, "cargaison_apres_sondage_a_verifier")
        previous = replace(STATE, profile=PROTECTION_FIRE_PROFILE)
        self.assertFalse(preview(A, previous.profile, (PROBE,)).review.accepted)
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_sondage_hors_tranche"):
            run(PROBE, state=previous)
        actual = run(PROBE, state=STATE)
        af, bf = project_report(actual, A), project_report(actual, B_REPORT)
        self.assertIsInstance(record(af.knowledge.worlds, "H"), BlackHoleIntel)
        self.assertEqual(record(af.knowledge.own_fleets, "SONDE").cargo_mp, 3)
        self.assertEqual(bf, project_report(run(state=STATE), B_REPORT))

    def test_sealed_replay_preserves_loss_without_database(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sondage.sqlite3"
            with DurableGame.create(path, MEMBERS, (PublishedReport(A), PublishedReport(B_REPORT)),
                                    clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("compte-A", 4, (SECOND, PROBE)).receipt.order_count, 2)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(record(game.report("compte-A").knowledge.own_fleets, "SONDE").cargo_mp, 4)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(record(game.report("compte-A").knowledge.own_fleets, "SONDE").cargo_mp, 2)
                expected = game._read()[0]._publication._resolved[4].result
                bundle = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(bundle), expected)
