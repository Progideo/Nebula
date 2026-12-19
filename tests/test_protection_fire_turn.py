from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, BLOCKADE_PROFILE, PROTECTION_FIRE_PROFILE, Fleet, InvalidTurn, Order, RouteOrder, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import Diagnostic, OwnFleet, TotalFleet, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_combat_tour import resolve
from test_industry_turn import revise_view
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as OBS
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_p8
from parite_fuzz import before_d


STATE = change(replace(OBS, profile=PROTECTION_FIRE_PROFILE), "B0", vi=16, vp=0, industries=12, mp=17)
STATE = replace(STATE, fleets=(Fleet("FA", "A", "B0", 26, 0, 0), Fleet("FB", "B", "B0", 8, 0, 0)))
FIRE = Order("tir-protections", "A", Action.FIRE_PROTECTIONS, "FA")
COUNTER = Order("riposte-b", "B", Action.CONDITIONAL_FIRE, "FB", "FA")


def run(*orders, state=STATE):
    return resolve(orders, state=state)


def view(previous, state=STATE):
    known = revise_view(previous, state, role="empereur" if previous.player == "A" else "antiquaire")
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == previous.player)
    visible = {f.world for f in own} | {w.id for w in state.worlds if w.owner == previous.player}
    return replace(previous, own_fleets=own, worlds=tuple(record(known.worlds, w.id) if w.id in visible else w
                                                        for w in previous.worlds))


def update_fleet(state, ident, **fields):
    return replace(state, fleets=tuple(replace(f, **fields) if f.id == ident else f for f in state.fleets))


def target(result, phase="14"):
    return record(result.phase(phase).worlds, "B0")


class ProtectionFireTurnTests(unittest.TestCase):
    def test_only_vp_or_vi_lose_hulls_using_exact_technology_coefficients(self):
        # R02 p. 37 : 26 VC à CAtt 50 touchent 13 fois; la cible n'a pas de cargaison.
        for defence, expected in ((1, 3), (2, 4)):
            for field in ("vi", "vp"):
                with self.subTest(defence=defence, field=field):
                    stack = {"vi": 0, "vp": 0}
                    stack[field] = 16
                    s = change(STATE, "B0", **stack)
                    state = replace(s, players=(s.players[0], replace(s.players[1], defence=defence)))
                    result = run(FIRE, state=state)
                    before, after = target(result, "13"), target(result)
                    self.assertEqual(after, replace(before, **{field: expected}))
                    self.assertEqual(result.final.fleets, state.fleets)
                    self.assertEqual(result.scores, run(state=state).scores)
                    self.assertEqual([(e.kind, e.subject, e.amount) for e in result.events if e.phase == "14"],
                                     [("tir_protections", "FA", None), (f"perte_{field}_combat", "B0", 16-expected)])
                    self.assertEqual(tuple((o.id, o.phase, o.applied) for o in result.outcomes), ((FIRE.id, "14", True),))

    def test_ground_fire_is_an_aggression_and_uses_snapshot_before_counterfire(self):
        r = run(FIRE, COUNTER)
        self.assertEqual(r, run(COUNTER, FIRE))
        self.assertEqual(record(r.final.fleets, "FA").vc, 22)
        self.assertEqual(target(r).vi, 3)  # Calculé avec 26 VC, jamais avec les 22 survivants.
        self.assertTrue(next(o for o in r.outcomes if o.id == COUNTER.id).applied)
        self.assertEqual(record(run(COUNTER).final.fleets, "FA").vc, 26)
        self.assertEqual(record(run(FIRE).final.fleets, "FA").vc, 26)

    def test_mixed_protections_only_when_all_destroyed_r_j03_and_capture_order(self):
        case = change(update_fleet(STATE, "FA", vc=8), "B0", vi=2, vp=2)
        r = run(FIRE, state=case)
        before = target(r, "13")
        self.assertEqual(target(r), replace(before, vi=0, vp=0))
        self.assertEqual(target(r, "capture").owner, "B")  # Tir en paix, pas une mise en guerre implicite.
        partial = change(case, "B0", vi=5, vp=2)
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "repartition_protections_mixtes_hors_tranche"):
            run(FIRE, state=partial)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE, state=partial)

        # 10 VT en guerre frappent 3 fois à CAtt 30, sans déclencher IV.7.
        invasion = change(update_fleet(STATE, "FA", vc=0, vt=10, peaceful=False), "B0", vi=2, vp=1)
        won = run(FIRE, state=invasion)
        self.assertEqual((target(won).vi, target(won).vp, target(won).owner), (0, 0, "B"))
        self.assertEqual(target(won, "capture").owner, "A")
        self.assertEqual((target(won, "mise_au_point").population, target(won, "mise_au_point").industries), (20, 12))

    def test_protections_are_applied_before_an_independent_direct_arrival(self):
        base = change(STATE, "B0", vi=1, vp=1)
        state = replace(base, fleets=(*base.fleets, Fleet("FA2", "A", "N", 0, 3, 0, peaceful=False)))
        land = Order("arrivée", "A", Action.MOVE, "FA2", "B0")
        result = run(land, FIRE, state=state)
        self.assertEqual(result, run(FIRE, land, state=state))
        self.assertEqual([e.kind for e in result.events if e.phase == "14"],
                         ["tir_protections", "perte_vi_combat", "perte_vp_combat", "deplacement"])
        self.assertEqual(record(result.final.fleets, "FA2").world, "B0")
        self.assertEqual(target(result, "capture").owner, "A")

    def test_early_construction_is_in_snapshot_and_excess_never_spills_into_world(self):
        bare = change(STATE, "B0", vi=1)
        built = Order("renfort", "B", Action.BUILD_VI, "B0", amount=4)
        after = run(FIRE, built, state=bare)
        before = target(after, "13")
        self.assertEqual((before.vi, before.mp), (5, 13))
        self.assertEqual(target(after), replace(before, vi=0))
        mixed_built = replace(built, action=Action.BUILD_VP)
        mixed = change(STATE, "B0", vi=14)
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "repartition_protections_mixtes_hors_tranche"):
            run(FIRE, mixed_built, state=mixed)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE, mixed_built, state=mixed)

    def test_scope_guards_for_concentration_route_empty_protections_and_old_profiles(self):
        extra = replace(STATE, fleets=(*STATE.fleets, Fleet("FA2", "A", "B0", 3, 0, 0)))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "tirs_concentres_protections_hors_tranche"):
            run(FIRE, replace(FIRE, id="tir2", subject="FA2"), state=extra)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE, replace(FIRE, id="tir2", subject="FA2"), state=extra)
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            run(FIRE, Order("saut", "A", Action.MOVE, "FA", "N"))
        away = update_fleet(extra, "FA2", world="N")
        route = RouteOrder("trajet", "A", Action.ROUTE, "FA2", path=("B0", "T"))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "traversee_monde_vise_hors_tranche"):
            run(FIRE, route, state=away)
        # Lot P8 (NBL-D166) : la traversée lit l'état d'après le tir ; les VI qu'il laisse sur B0 font toujours
        # refuser le trajet sans embuscade.
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(FIRE, route, state=away)
        # NBL-D103 : 26 VC de A en guerre face à 16 VI et 8 VC de B (défense 40) ; le tir laisse 3 VI
        # (défense 14) : 12 UP au-delà, les 12 industries de B0 sont bloquées à la mise au point.
        sieged = run(FIRE, state=update_fleet(STATE, "FA", peaceful=False))
        self.assertEqual((record(sieged.final.worlds, "B0").vi, record(sieged.final.worlds, "B0").active), (3, 0))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "protections_absentes_hors_tranche"):
            run(FIRE, state=change(STATE, "B0", vi=0))
        # Lot Q, bloc D (Q23, NBL-D248) : tir sans effet, `cible_vide`, comme NBL-D164.
        idle = run(FIRE, state=change(STATE, "B0", vi=0))
        self.assertEqual([(o.applied, o.reason) for o in idle.outcomes if o.id == FIRE.id], [(False, "cible_vide")])
        self.assertFalse([e for e in idle.events if e.kind == "tir_protections"])
        with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
            run(replace(FIRE, target="B0"))
        with self.assertRaisesRegex(InvalidTurn, "tir_protections_ou_orbite_invalide"):
            run(FIRE, state=update_fleet(STATE, "FA", world="N"))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(FIRE, state=replace(STATE, profile=BLOCKADE_PROFILE))

    def test_preview_reads_only_recent_public_protections_and_never_hidden_defence(self):
        current = view(A_REPORT)
        checked = preview(current, PROTECTION_FIRE_PROFILE, (FIRE,))
        self.assertTrue(checked.review.accepted)
        self.assertEqual(checked.certain, ())
        self.assertTrue(checked.conditional)
        self.assertIsNone(checked.conditional[0].amount)
        self.assertFalse(preview(current, BLOCKADE_PROFILE, (FIRE,)).review.accepted)
        self.assertNotIn(Action.FIRE_PROTECTIONS, {o.action for o in choices(current, "B0", BLOCKADE_PROFILE)})
        for world in (replace(record(current.worlds, "B0"), seen_turn=2),
                      replace(record(current.worlds, "B0"), details=None)):
            values = tuple(world if w.id == world.id else w for w in current.worlds)
            rejected = preview(replace(current, worlds=values), PROTECTION_FIRE_PROFILE, (FIRE,))
            self.assertFalse(rejected.review.accepted)
        mixed = view(A_REPORT, change(STATE, "B0", vp=1))
        with before_p8(None):
            maybe = preview(mixed, PROTECTION_FIRE_PROFILE, (FIRE,))
        self.assertTrue(maybe.review.accepted)
        self.assertIn(Diagnostic("condition", "protections_mixtes_destruction_totale_a_verifier", (FIRE.id,)),
                      maybe.review.diagnostics)
        # Lot P8 (NBL-D163) : la résolution applique D12 ; l'aperçu n'annonce plus de levée.
        maybe = preview(mixed, PROTECTION_FIRE_PROFILE, (FIRE,))
        self.assertTrue(maybe.review.accepted)
        self.assertNotIn("protections_mixtes_destruction_totale_a_verifier", {d.code for d in maybe.review.diagnostics})

        secret = replace(STATE, players=(STATE.players[0], replace(STATE.players[1], defence=6)))
        snapshots = (STATE, secret)
        self.assertNotEqual(target(run(FIRE, state=STATE)).vi, target(run(FIRE, state=secret)).vi)
        previews = []
        for s in snapshots:
            with TemporaryDirectory() as folder:
                path = Path(folder) / "test.sqlite"
                reports = (PublishedReport(current), PublishedReport(view(B_REPORT)))
                with DurableGame.create(path, MEMBERS, reports, clock=lambda: H-TICK,
                                        mode=Mode.AUTOMATED, first_turn=(s, H)) as db:
                    context = db.player_turn("compte-A")
                    previews.append(preview(context.knowledge, context.profile, (FIRE,)))
        self.assertEqual(*previews)

    def test_sqlite_replay_and_publication_preserve_the_prior_view(self):
        now = H - TICK
        clock = lambda: now
        old = (PublishedReport(view(A_REPORT)), PublishedReport(view(B_REPORT), (TotalFleet("FA", "A", "B0", 26),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "protections.sqlite"
            with DurableGame.create(path, MEMBERS, old, clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE,)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 4, (COUNTER,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "66" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-A"), old[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 3), old[0])
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "B0").details.vi, 3)
                payload = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), expected)
        source = project_report(run(FIRE), view(B_REPORT))
        self.assertEqual(record(source.knowledge.worlds, "B0").details.vi, 3)
        self.assertFalse(source.orders)
