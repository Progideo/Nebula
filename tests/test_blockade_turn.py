from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, BLOCKADE_PROFILE, EXTENDED_PILOT_PROFILE, FLEE_PROFILE, HIDDEN_BUDGET_REFUSAL, Fleet, InvalidTurn,
    MiningWorld, Order, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, OwnFleet, TotalFleet, preview
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_combat_tour import FIRE_A
from test_flee_turn import A_VIEW, B_VIEW, MOVE as OLD_MOVE, STATE as OLD, run as resolve
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as OBS, prior_view
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


STATE = change(replace(OBS, profile=BLOCKADE_PROFILE), "A0",
               industries=30, population=100, cap=100, mp=25, vi=3, vp=1)
STATE = replace(STATE, fleets=(Fleet("FA", "A", "A0", 2, 0, 0), Fleet("FB", "B", "A0", 10, 0, 0, False)))
RESEARCH = Order("investir", "A", Action.RESEARCH_CAR, "A0", amount=24)
PEACE = Order("fin-du-blocus", "B", Action.SET_PEACE, "FB")
WAR = Order("blocus", "B", Action.SET_WAR, "FB")


def run(*orders, state=STATE):
    return resolve(*orders, state=state)


def refusal(result, ident="investir"):
    """NBL-D160 (lot P7) : motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


def set_fleet(state, ident, **changes):
    return replace(state, fleets=tuple(replace(f, **changes) if f.id == ident else f for f in state.fleets))


def a0(result, phase="mise_au_point"):
    return record(result.phase(phase).worlds, "A0")


class BlockadeTurnTests(unittest.TestCase):
    def test_r02_and_nbl_d07_budgets_and_ordinary_research_cost(self):
        undefended = set_fleet(STATE, "FA", world="N")
        self.assertEqual(a0(run(state=undefended)).active, 22)
        defended = run()
        self.assertEqual(a0(defended).active, 24)
        self.assertEqual(dict(defended.score("A").motives)["industries_actives"], 24)
        self.assertEqual(a0(run(state=set_fleet(STATE, "FA", peaceful=False))).active, 24)
        two = replace(RESEARCH, amount=22)
        direct = run(two, state=undefended)
        self.assertEqual(a0(direct, "3").mp, 3)
        self.assertEqual(a0(direct).active, 0)
        self.assertEqual(next(e.amount for e in direct.events if e.kind == "blocage_industriel"), 3)
        # NBL-D160 (lot P7) : 23 UP tiennent dans le budget d'ouverture (25) mais pas dans les 22 du poids 1 ;
        # l'ordre est refusé sans dépense au lieu du tour entier. 26 UP dépassent tout budget : le tour lève.
        partial = run(replace(RESEARCH, amount=23), state=undefended)
        self.assertEqual(refusal(partial), HIDDEN_BUDGET_REFUSAL)
        self.assertEqual((a0(partial, "3").mp, a0(partial).active), (25, 22))
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(RESEARCH, amount=26), state=undefended)
        accepted = run(RESEARCH)
        self.assertEqual((a0(accepted, "3").mp, a0(accepted).mp, a0(accepted).active), (1, 1, 0))
        self.assertEqual(next(e.amount for e in accepted.events if e.kind == "blocage_industriel"), 1)
        car = record(accepted.players, "A")
        self.assertEqual((car.car, car.car_credit), (3, 4))
        self.assertEqual(refusal(run(replace(RESEARCH, amount=25))), HIDDEN_BUDGET_REFUSAL)

    def test_extended_pilot_can_publish_terminal_blockade_without_changing_baseline_profiles(self):
        terminal = replace(STATE, final_turn=STATE.turn)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            run(RESEARCH, state=terminal)
        terminal = replace(terminal, profile=EXTENDED_PILOT_PROFILE)
        now = H - TICK
        clock = lambda: now
        a = prior_view(A_REPORT, terminal, "empereur")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "blocus-final.sqlite3"
            reports = (PublishedReport(a), PublishedReport(B_REPORT))
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(terminal, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", 4, (RESEARCH,)).receipt)
                now = H
                game.close(4)
                game.prepare_seed(4, "d9" * 32)
                game.resolve(4)
                self.assertIsNone(game.own_archive("compte-A"))
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                archived = game.own_archive("compte-A")
                self.assertEqual((archived.turn, archived.position, archived.report_turns), (4, 1, (4, 3)))
                self.assertIsNone(game.player_turn("compte-A"))
                terminal_result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(a0(terminal_result).mp, 1)
                self.assertEqual(next(e.amount for e in terminal_result.events if e.kind == "blocage_industriel"), 1)
                self.assertEqual(replay(capture_replay(game, 4)), terminal_result)

    def test_declarations_take_effect_before_spending_and_peaceful_enemies_never_block(self):
        full = replace(RESEARCH, amount=25)
        relaxed = run(full, PEACE)
        self.assertEqual(relaxed, run(PEACE, full))
        self.assertTrue(record(relaxed.phase("1").fleets, "FB").peaceful)
        self.assertEqual(a0(relaxed, "3").mp, 0)
        self.assertFalse(any(e.kind == "blocage_industriel" for e in relaxed.events))
        initially_peaceful = set_fleet(STATE, "FB", peaceful=True)
        self.assertEqual(a0(run(state=initially_peaceful)).active, 25)
        self.assertFalse(record(run(WAR, state=initially_peaceful).phase("1").fleets, "FB").peaceful)
        self.assertEqual(a0(run(WAR, state=initially_peaceful)).active, 24)
        self.assertEqual(refusal(run(WAR, full, state=initially_peaceful)), HIDDEN_BUDGET_REFUSAL)
        import parite_fuzz
        with parite_fuzz.before_p5(FLEE_PROFILE):
            with self.assertRaisesRegex(UnsupportedScenario, "blocage_production_hors_tranche"):
                run(state=replace(STATE, profile=FLEE_PROFILE))
        # NBL-D106 (lot P5) : `fuite-directe/1` relève le blocage de `blocage-industriel/1`.
        flee = run(state=replace(STATE, profile=FLEE_PROFILE))
        self.assertEqual(a0(flee).active, a0(run()).active)
        blocked = lambda result: [e for e in result.events if e.kind == "blocage_industriel"]
        self.assertEqual(blocked(flee), blocked(run()))
        self.assertTrue(blocked(flee))

    def test_final_capacity_uses_actual_stocks_and_growth_not_initial_engaged_budget(self):
        unload = Order("mp-ultérieures", "B", Action.UNLOAD_MP, "FB", amount=3)
        stocked = set_fleet(STATE, "FB", cargo_mp=3)
        final = run(RESEARCH, unload, state=stocked)
        self.assertEqual(a0(final, "3").mp, 1)
        self.assertEqual(a0(final, "8").mp, 4)
        self.assertEqual(a0(final).active, 3)
        refused = run(replace(RESEARCH, amount=25), unload, state=stocked)
        self.assertEqual((refusal(refused), refusal(refused, "mp-ultérieures")), (HIDDEN_BUDGET_REFUSAL, None))
        self.assertEqual(a0(refused, "8").mp, 28)

        populous = change(STATE, "A0", population=10, cap=20, mp=25)
        after = run(state=populous)
        self.assertEqual(a0(after).population, 11)
        self.assertEqual(a0(after).active, 10)
        self.assertEqual(refusal(run(replace(RESEARCH, amount=10), state=populous)), HIDDEN_BUDGET_REFUSAL)

    def test_local_preproduction_and_delayed_forces_follow_the_survey(self):
        # NBL-D103 (lot P2) : le budget reste celui du poids 1 (24 UP) ; le relevé est repris après
        # chaque phase pour les industries actives de la mise au point, au lieu du refus
        # `blocage_industriel_variable_hors_tranche` (ou `emigration_et_blocage_hors_tranche`).
        for action, active in (
            (Order("construction-vc", "A", Action.BUILD_VC, "A0", "FA", 1), 24),  # défense 10, 24 MP.
            (Order("construction-vi", "A", Action.BUILD_VI, "A0", amount=1), 24),  # défense 11, 24 MP.
            (Order("sonde", "A", Action.PROBE_VC, "FA", "N"), 23),  # défense 8 : 2 UP bloquées.
            (Order("protection", "A", Action.VP_TO_VI, "A0", amount=1), 25),  # 4 VI : défense 10.
            (Order("depart", "B", Action.MOVE, "FB", "N"), 25),  # plus de siège.
            (Order("départ-pop", "A", Action.EMIGRATE, "A0", "N", amount=1), 23),  # 24 MP, 1 bloquée.
        ):
            with self.subTest(action=action):
                self.assertEqual(a0(run(action)).active, active)
        # FA passe à 9 VC pour que le tir ne la détruise pas entièrement (garde de destruction complète).
        fired = run(Order("tir", "B", Action.FIRE, "FB", "FA"), state=set_fleet(STATE, "FA", vc=9))
        self.assertEqual((record(fired.final.fleets, "FA").vc, a0(fired).active), (4, 25))
        arriving = set_fleet(STATE, "FB", world="N")
        late = Order("arrivee", "B", Action.MOVE, "FB", "A0")
        # Sans siège au poids 1, A engage ses 25 UP ; l'arrivée bloque 1 industrie à la mise au point.
        self.assertEqual(a0(run(late, state=arriving)).active, 24)
        self.assertEqual(a0(run(late, replace(RESEARCH, amount=25), state=arriving)).active, 0)
        # Le départ ne rend pas le budget engagé au poids 1.
        self.assertEqual(refusal(run(Order("depart", "B", Action.MOVE, "FB", "N"), replace(RESEARCH, amount=25))),
                         HIDDEN_BUDGET_REFUSAL)
        mine = MiningWorld(**{**asdict(record(STATE.worlds, "A0")), "mining_capacity": 1}, possession_turns=1)
        mined = replace(STATE, worlds=tuple(mine if w.id == mine.id else w for w in STATE.worlds))
        # NBL-D55 : la mine est relevée comme un monde ordinaire (oracle dans test_parite_depot_resolution).
        self.assertEqual(a0(run(state=mined)).active, 25)
        with self.assertRaisesRegex(UnsupportedScenario, "mecanismes_hors_tranche:alliances"):
            run(state=replace(STATE, other_mechanics=("alliances",)))

    def test_hidden_posture_and_defence_leave_aperçu_on_known_budget(self):
        report = prior_view(A_REPORT, STATE, "empereur")
        a = replace(report, own_fleets=(OwnFleet("FA", "A0", 2, 0, 0),))
        seen = (TotalFleet("FB", "B", "A0", 10),)
        full = replace(RESEARCH, amount=25)
        previews = []
        for i, state in enumerate((STATE, set_fleet(STATE, "FB", peaceful=True))):
            with TemporaryDirectory() as folder:
                path = Path(folder) / f"blocus-{i}.sqlite3"
                reports = (PublishedReport(a, seen), PublishedReport(B_REPORT))
                with DurableGame.create(path, MEMBERS, reports, clock=lambda: H - TICK,
                                        mode=Mode.AUTOMATED, first_turn=(state, H)) as db:
                    player = db.player_turn("compte-A")
                    previews.append(preview(player.knowledge, player.profile, (full,), foreign_fleets=seen))
                    self.assertIsNotNone(db.submit("compte-A", 4, (full,)).receipt)
        self.assertEqual(*previews)
        self.assertTrue(previews[0].review.accepted)
        self.assertEqual(previews[0].certain, ())
        self.assertNotIn("blocage", repr(previews[0].review))

    def test_blockade_replay_and_prior_flight_checkpoint(self):
        now = H - TICK
        clock = lambda: now
        a = prior_view(A_REPORT, STATE, "empereur")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "blocus.sqlite3"
            reports = (PublishedReport(a), PublishedReport(B_REPORT))
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (RESEARCH,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "d9" * 32)
                db.resolve(4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                expected = db._read()[0]._publication._resolved[4].result
                payload = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(payload), expected)
            self.assertEqual(a0(expected).active, 0)

        now = H - TICK
        old = (PublishedReport(A_VIEW, (DetailedFleet("FB", "B", "N", 4, 13),)),
               PublishedReport(B_VIEW, (TotalFleet("FA", "A", "N", 18),)))
        previous = GameTurns(MEMBERS, old, clock=clock, mode=Mode.AUTOMATED)
        previous.open(OLD, H)
        self.assertIsNotNone(previous.submit("compte-A", 4, (FIRE_A,)).receipt)
        self.assertIsNotNone(previous.submit("compte-B", 4, (OLD_MOVE,)).receipt)
        now = H
        frozen = previous.close(4)
        raw = _checkpoint.capture(previous, {})
        self.assertEqual(frozen.reference.digest, "a00594085cc55e298b62545d33efbfae334db413824d99e55b654c3730445851")
        self.assertEqual(sha256(raw.encode()).hexdigest(), "e2f2b7d6fc931578bbac72e5fc62c974dc57e1f2f297e39bee7aa798c1f5a152")
        restored, plans = _checkpoint.restore(raw, clock)
        self.assertEqual(_checkpoint.capture(restored, plans), raw)
