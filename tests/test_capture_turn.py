from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import parite_fuzz as fuzz

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CAPTURE_PROFILE, COMBAT_CHAINS_PROFILE, Event, Fleet, HIDDEN_BUDGET_REFUSAL, InvalidTurn, MiningWorld,
    Order, RouteOrder, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_observation_research_turn import A_REPORT, B_REPORT, RAD, STATE as OBS, prior_view
from test_radar_projection import change, finish
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_p3, before_p5


STATE = change(replace(OBS, profile=CAPTURE_PROFILE), "B0", population=10, industries=0, mp=11)
STATE = replace(STATE, fleets=(Fleet("FA", "A", "N", 3, 1, 0), Fleet("FB", "B", "B0", 2, 1, 1)))
WAR = Order("z-guerre", "A", Action.SET_WAR, "FA")
PEACE = Order("paix", "A", Action.SET_PEACE, "FA")
MOVE = Order("a-saut", "A", Action.MOVE, "FA", "B0")


def run(*orders, state=STATE):
    return finish(*orders, state=state)


def set_fleet(state, ident, **changes):
    return replace(state, fleets=tuple(replace(f, **changes) if f.id == ident else f for f in state.fleets))


class CaptureTurnTests(unittest.TestCase):
    def test_unique_armed_direct_arrival_captures_only_after_weight_fourteen(self):
        r = run(WAR, MOVE)
        self.assertEqual(r, run(MOVE, WAR))
        f1 = record(r.phase("1").fleets, "FA")
        f14 = record(r.phase("14").fleets, "FA")
        w14, won, settled = (record(r.phase(p).worlds, "B0") for p in ("14", "capture", "mise_au_point"))
        self.assertEqual((f1.world, f1.peaceful, f14.world, f14.vc), ("N", False, "B0", 3))
        self.assertEqual((w14.owner, won.owner, settled.owner, settled.population, settled.mp),
                         ("B", "A", "A", 10, 11))
        self.assertEqual(record(r.final.fleets, "FB"), STATE.fleets[1])
        self.assertEqual({(o.id, o.phase, o.applied) for o in r.outcomes},
                         {(WAR.id, "1", True), (MOVE.id, "14", True)})
        self.assertEqual(next(e for e in r.events if e.kind == "capture_ordinaire").player, "A")
        self.assertFalse(any(e.kind in ("embuscade", "croissance") for e in r.events))
        calm = run(MOVE)
        self.assertEqual(record(calm.final.worlds, "B0").owner, "B")
        self.assertEqual(record(calm.final.worlds, "B0").population, 11)

    def test_protection_keeps_its_owner_and_arrival_is_not_an_ambush(self):
        for stock in ({"vi": 1}, {"vp": 1}):
            with self.subTest(stock=stock):
                protected = change(STATE, "B0", **stock)
                r = run(WAR, MOVE, state=protected)
                self.assertEqual(record(r.final.worlds, "B0").owner, "B")
                self.assertEqual(record(r.final.fleets, "FA"), Fleet("FA", "A", "B0", 3, 1, 0, False))
                self.assertFalse(any(e.kind == "capture_ordinaire" for e in r.events))
                passage = RouteOrder("trajet", "A", Action.ROUTE, "FA", path=("B0", "T"))
                with fuzz.before_d(), self.assertRaisesRegex(UnsupportedScenario,
                                                              "interaction_en_trajet_hors_tranche"):
                    run(WAR, passage, state=protected)
                # Lot Q, bloc D (NBL-D244) : la protection de B embusque FA à B0.
                ambushed = run(WAR, passage, state=protected)
                self.assertIn(("embuscade", "B0"), {(e.kind, e.target) for e in ambushed.events if e.subject == "FA"})

    def test_neutral_populated_world_can_be_captured_but_empty_world_cannot(self):
        neutral = change(STATE, "B0", owner=None)
        r = run(WAR, MOVE, state=neutral)
        self.assertEqual(record(r.phase("capture").worlds, "B0").owner, "A")
        barren = change(neutral, "B0", population=0)
        no_capture = run(WAR, MOVE, state=barren)
        self.assertIsNone(record(no_capture.phase("capture").worlds, "B0").owner)
        self.assertFalse(any(e.kind == "capture_ordinaire" for e in no_capture.events))

    def test_two_armed_owners_neutralize_without_growth_or_fleet_award(self):
        competing = set_fleet(STATE, "FB", peaceful=False)
        r = run(WAR, MOVE, state=competing)
        self.assertIsNone(record(r.final.worlds, "B0").owner)
        self.assertEqual(record(r.final.worlds, "B0").population, 10)
        self.assertEqual(record(r.final.fleets, "FB").owner, "B")
        self.assertEqual(record(r.final.fleets, "FA").owner, "A")
        self.assertTrue(any(e.kind == "neutralisation_monde_dispute" for e in r.events))

    def test_unattested_envelope_posture_and_mining_capture_refuse_results(self):
        envelope = Fleet("FV", None, "B0", 0, 0, 0, False)
        with before_p3(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "posture_enveloppe_capturee_hors_tranche"):
            run(WAR, MOVE, state=replace(STATE, fleets=(*STATE.fleets, envelope)))
        # NBL-D105 (lot P3) : la base, qui refusait, applique D15 : A prend B0 et l'enveloppe, en guerre.
        taken = run(WAR, MOVE, state=replace(STATE, fleets=(*STATE.fleets, envelope)))
        self.assertEqual(record(taken.final.worlds, "B0").owner, "A")
        self.assertEqual((record(taken.final.fleets, "FV").owner, record(taken.final.fleets, "FV").peaceful),
                         ("A", False))
        contested = set_fleet(STATE, "FB", peaceful=False)
        with before_p3(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "enveloppe_plusieurs_camps_hors_tranche"):
            run(WAR, MOVE, state=replace(contested, fleets=(*contested.fleets, envelope)))
        # Deux camps en guerre : B0 neutralisé, l'enveloppe reste neutre et en guerre (D15).
        split = run(WAR, MOVE, state=replace(contested, fleets=(*contested.fleets, envelope)))
        self.assertIsNone(record(split.final.worlds, "B0").owner)
        self.assertEqual((record(split.final.fleets, "FV").owner, record(split.final.fleets, "FV").peaceful),
                         (None, False))
        start = record(STATE.worlds, "B0")
        mine = MiningWorld(**{**asdict(start), "mining_capacity": 2}, possession_turns=0)
        worlds = tuple(mine if w.id == mine.id else w for w in STATE.worlds)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "capture_ordinaire_de_mine_hors_tranche"):
            run(WAR, MOVE, state=replace(STATE, worlds=worlds))
        # NBL-D106 (lot P5) : D09, comme `mines-conventions/1` : A prend la mine au compteur 1, sans extraction.
        taken_mine = record(run(WAR, MOVE, state=replace(STATE, worlds=worlds)).final.worlds, "B0")
        self.assertEqual((taken_mine.owner, taken_mine.possession_turns, taken_mine.mp, taken_mine.mining_capacity),
                         ("A", 1, 11, 2))
        own_empty = replace(envelope, owner="B", peaceful=True)
        settled = run(state=replace(STATE, fleets=(*STATE.fleets, own_empty)))
        post = record(settled.final.fleets, "FV")
        self.assertEqual((post.owner, post.peaceful), (None, False))

    def test_war_posture_cannot_silently_bypass_an_industrial_blockade(self):
        industrial = set_fleet(change(STATE, "B0", industries=2, population=10, cap=10),
                               "FA", world="B0", peaceful=False)
        invest = Order("production", "B", Action.RESEARCH_DEP, "B0", amount=1)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario, "blocage_production_hors_tranche"):
            run(invest, state=industrial)
        # NBL-D106 (lot P5) : blocage IV.7 de `blocage-industriel/1`. 3 VC d'A en guerre contre les 2 VC de B
        # en paix (NBL-D07) : 1 UP bloquée, B engage 1 UP sur 2 ; A prend ensuite B0 (seul camp en guerre).
        blocked = run(invest, state=industrial)
        self.assertIn(Event("1", "blocage_industriel", "B0", "B", amount=1), blocked.events)
        self.assertTrue(blocked.outcomes[0].applied)
        self.assertEqual(record(blocked.final.worlds, "B0").owner, "A")
        # NBL-D160 (lot P7) : 2 UP tiennent dans le budget d'ouverture, pas dans celui du poids 1 ; seul l'ordre est
        # refusé. 3 UP dépassent tout budget : le tour lève.
        partial = run(replace(invest, amount=2), state=industrial)
        self.assertEqual([(o.applied, o.reason) for o in partial.outcomes if o.id == invest.id],
                         [(False, HIDDEN_BUDGET_REFUSAL)])
        self.assertEqual(record(partial.phase("3").worlds, "B0").mp, record(industrial.worlds, "B0").mp)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(invest, amount=3), state=industrial)
        relaxed = run(PEACE, invest, state=industrial)
        self.assertTrue(record(relaxed.phase("1").fleets, "FA").peaceful)
        self.assertEqual(record(relaxed.phase("3").worlds, "B0").mp, 10)
        self.assertEqual(record(relaxed.final.worlds, "B0").owner, "B")
        transport = set_fleet(industrial, "FA", vc=0)
        safe = run(invest, state=transport)
        self.assertEqual(record(safe.phase("3").worlds, "B0").mp, 10)
        self.assertEqual(record(safe.final.worlds, "B0").owner, "A")
        arrival = change(STATE, "B0", industries=2, vi=1)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario, "blocage_production_hors_tranche"):
            run(WAR, MOVE, state=arrival)
        # Arrivée au poids 14 : relevé repris (NBL-D103) ; défense 1 VI × 2 + 2 VC de B ≥ 3 VC : rien de bloqué.
        self.assertEqual(record(run(WAR, MOVE, state=arrival).final.worlds, "B0").active, 2)
        new_industry = set_fleet(change(STATE, "B0", vi=7), "FA", world="B0", peaceful=False)
        convert = Order("conversion", "B", Action.CONVERT_VI_TO_INDUSTRY, "B0", amount=1)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario, "blocage_production_hors_tranche"):
            run(convert, state=new_industry)
        self.assertEqual(record(run(convert, state=new_industry).final.worlds, "B0").active, 1)

    def test_stance_conflicts_old_profiles_and_foreign_fleet(self):
        with self.assertRaisesRegex(InvalidTurn, "postures_incompatibles"):
            run(WAR, PEACE)
        with self.assertRaisesRegex(InvalidTurn, "posture_flotte_non_possedee"):
            run(replace(WAR, subject="FB"))
        with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
            run(replace(WAR, target="B0"))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(WAR, state=replace(STATE, profile=COMBAT_CHAINS_PROFILE))
        forecast = preview(A_REPORT, CAPTURE_PROFILE, (WAR, MOVE))
        self.assertTrue(forecast.review.accepted)
        self.assertEqual(forecast.certain, ())
        self.assertFalse(preview(A_REPORT, CAPTURE_PROFILE, (WAR, PEACE)).review.accepted)
        self.assertFalse(preview(A_REPORT, CAPTURE_PROFILE, (replace(WAR, subject="FB"),)).review.accepted)
        offered = {choice.action for choice in choices(A_REPORT, "N", COMBAT_CHAINS_PROFILE)}
        self.assertTrue({Action.SET_PEACE, Action.SET_WAR}.isdisjoint(offered))

    def test_a_world_taken_twice_has_one_capture_link_for_an_authorized_view(self):
        state = change(change(STATE, "N", cap=5), "B0", industries=1, population=11, cap=11)
        migration = Order("émigrer", "B", Action.EMIGRATE, "B0", "N", amount=1)
        result = run(WAR, migration, state=state)
        self.assertEqual(record(result.phase("5").worlds, "N").owner, "B")
        self.assertEqual(record(result.phase("capture").worlds, "N").owner, "A")
        self.assertEqual(project_report(result, A_REPORT).captures, ("N",))
        self.assertEqual(project_report(result, B_REPORT).captures, ("N",))

    def test_legacy_chain_profile_retains_checkpoint_and_freeze_digest(self):
        now = H - TICK
        reports = tuple(PublishedReport(v) for v in (A_REPORT, B_REPORT))
        game = GameTurns(MEMBERS, reports, clock=lambda: now, mode=Mode.AUTOMATED)
        game.open(replace(OBS, profile=COMBAT_CHAINS_PROFILE), H)
        self.assertIsNotNone(game.submit("compte-A", 4, (RAD,)).receipt)
        now = H
        frozen = game.close(4)
        checkpoint = _checkpoint.capture(game, {})
        self.assertEqual(frozen.reference.digest, "5f6b73da78d61dbd738d958cefa259ad7042992ec17371a34af51eb62592e078")
        self.assertEqual(sha256(checkpoint.encode()).hexdigest(),
                         "7892c321cadd0b4e756bcf1bf691f59a2228c639df1b68e47d380a121cedef52")
        restored, plans = _checkpoint.restore(checkpoint, lambda: now)
        self.assertEqual(_checkpoint.capture(restored, plans), checkpoint)

    def test_published_capture_preserves_previous_observation_rights_and_report_archive(self):
        state = set_fleet(STATE, "FB", world="T")
        b = prior_view(B_REPORT, state, "antiquaire")
        a = prior_view(A_REPORT, state, "empereur")
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "capture.sqlite3"
            reports = tuple(PublishedReport(v) for v in (a, b))
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", 4, (WAR, MOVE)).receipt)
                now = H
                game.close(4)
                game.prepare_seed(4, "2d" * 32)
                game.resolve(4)
                self.assertEqual(game.report("compte-A"), reports[0])
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.report("compte-B", 3), reports[1])
                winner = game.report("compte-A")
                former = game.report("compte-B")
                self.assertIn("B0", winner.captures)
                self.assertNotIn("B0", former.captures)
                self.assertEqual(record(winner.knowledge.worlds, "B0").details.owner, "A")
                self.assertEqual(record(former.knowledge.worlds, "B0"), record(b.worlds, "B0"))
                self.assertFalse(preview(former.knowledge, CAPTURE_PROFILE,
                                         (Order("ancien-monde", "B", Action.RESEARCH_DEP, "B0", amount=1),)).review.accepted)
                dossier = capture_replay(game, 4)
                self.assertEqual(dossier, capture_replay(game, 4))
                self.assertEqual(replay(dossier), game._read()[0]._publication._resolved[4].result)
        observed = project_report(run(WAR, MOVE), prior_view(B_REPORT, STATE, "antiquaire"))
        self.assertEqual(record(observed.knowledge.worlds, "B0").details.owner, "A")
        self.assertIn("B0", observed.captures)
