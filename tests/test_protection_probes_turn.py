"""R02 V.1/VIII.1 : une protection d'ouverture est sacrifiée au poids 2."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CATALOGUE, EMPTY_FLEET_CAPTURE_PROFILE, InvalidTurn, Order, PROTECTION_PROBE_PROFILE as PROFILE,
    TRADE_PILOT_PROFILE, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel, WorldIntel, preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_black_hole_traversal import A as PRIOR_A, B, MEMBERS, STATE as BASE, change, record, run
from test_turns import H, TICK


STATE = change(replace(BASE, profile=PROFILE), "A0", vi=2, vp=1)


def probe(ship, *, ident=None, player="A", source="A0", target="N"):
    action = {"vi": Action.PROBE_VI, "vp": Action.PROBE_VP}[ship]
    return Order(ident or f"sonde-{ship}", player, action, source, target)


def view_initial(state, prior=PRIOR_A):
    return replace(prior, worlds=tuple(
        replace(item, details=replace(item.details, vi=record(state.worlds, item.id).vi,
                                      vp=record(state.worlds, item.id).vp))
        if item.details and item.details.owner == prior.player else item for item in prior.worlds
    ))


A = view_initial(STATE)
BUILD_A = Order("construire-vi-A", "A", Action.BUILD_VI, "A0", amount=1)
BUILD_B = Order("construire-vp-B", "B", Action.BUILD_VP, "N", amount=1)


class ProtectionProbeTests(unittest.TestCase):
    def test_phase_two_uses_opening_stock_and_reports_real_final_target(self):
        vi, vp = probe("vi"), probe("vp", target="BH")
        for order, historical in ((vi, "VI M_m S M_n"), (vp, "VP M_m S M_n")):
            rule = CATALOGUE[order.action]
            self.assertEqual((rule.phase, rule.historical, rule.exclusive), ("2", historical, False))
        result = run(vi, vp, BUILD_A, BUILD_B, state=STATE)
        self.assertEqual(result, run(BUILD_B, BUILD_A, vp, vi, state=STATE))
        for weight, expected in (("1", (2, 1, 4)), ("2", (1, 0, 4)), ("3", (2, 0, 3))):
            source = record(result.phase(weight).worlds, "A0")
            self.assertEqual((source.vi, source.vp, source.mp), expected)
        self.assertEqual(result.phase("1").fleets, result.phase("2").fleets)
        self.assertEqual(tuple((e.kind, e.subject, e.target, e.amount) for e in result.events if e.phase == "2"),
                         (("sondage_vi", "A0", "N", 1), ("sondage_vp", "A0", "BH", 1)))
        self.assertFalse(result.draws)
        seen = project_report(result, A)
        target = record(seen.knowledge.worlds, "N")
        self.assertEqual((target.seen_turn, target.details.vp), (4, 1))
        self.assertEqual(record(seen.knowledge.worlds, "BH"), BlackHoleIntel("BH", 4))
        self.assertNotIn("RX", {w.id for w in seen.knowledge.worlds})
        self.assertFalse(seen.knowledge.encounters)
        b = project_report(result, B)
        self.assertEqual(b, project_report(run(BUILD_A, BUILD_B, state=STATE), B))
        self.assertFalse(b.knowledge.encounters)

    def test_claims_by_type_never_use_construction_and_fail_without_priority(self):
        short = change(STATE, "A0", vi=1)
        first, second = probe("vi", ident="premier"), probe("vi", ident="second", target="BH")
        for orders in ((first, second, BUILD_A), (BUILD_A, second, first)):
            with self.assertRaisesRegex(InvalidTurn, "vi_de_sondage_insuffisants"):
                run(*orders, state=short)
            checked = preview(view_initial(short), PROFILE, orders)
            self.assertFalse(checked.review.accepted)
            shortage = next(d for d in checked.review.diagnostics if d.code == "vi_de_sondage_insuffisants")
            self.assertEqual(set(shortage.orders), {first.id, second.id})

        no_up = change(STATE, "A0", industries=0, mp=0)
        result = run(first, second, probe("vp", target="BH"), state=no_up)
        source = record(result.phase("2").worlds, "A0")
        self.assertEqual((source.vi, source.vp, source.mp, source.industries), (0, 0, 0, 0))
        with self.assertRaisesRegex(InvalidTurn, "vp_de_sondage_insuffisants"):
            run(probe("vp"), probe("vp", ident="bis", target="BH"), state=STATE)

    def test_preview_accounts_for_sacrificed_protections_at_weights_seven_and_eleven(self):
        conversion = Order("industrie", "A", Action.CONVERT_VI_TO_INDUSTRY, "A0", amount=1)
        invest = change(STATE, "A0", vi=4)
        changed = preview(view_initial(invest), PROFILE, (probe("vi"), conversion))
        self.assertFalse(changed.review.accepted)
        self.assertIn("vi_de_conversion_insuffisants", tuple(d.code for d in changed.review.diagnostics))
        transfer = Order("transfert", "A", Action.VI_TO_VP, "A0", amount=2)
        checked = preview(A, PROFILE, (probe("vi"), transfer))
        self.assertFalse(checked.review.accepted)
        self.assertIn("vi_connus_insuffisants", tuple(d.code for d in checked.review.diagnostics))
        moved = run(probe("vi"), transfer, state=STATE)
        self.assertEqual(next(o.reason for o in moved.outcomes if o.id == transfer.id), "vi_insuffisants")

    def test_preview_invariant_to_hidden_type_and_rejects_unpublished_or_foreign_source(self):
        order = probe("vp", target="BH")
        previews = []
        for real in (STATE, change(STATE, "BH", kind="ordinaire", cap=7)):
            with TemporaryDirectory() as folder:
                with DurableGame.create(Path(folder) / "tour.sqlite3", MEMBERS, tuple(map(PublishedReport, (A, B))),
                                        clock=lambda: H - TICK, mode=Mode.AUTOMATED, first_turn=(real, H)) as db:
                    context = db.player_turn("compte-A")
                    previews.append(preview(context.knowledge, context.profile, (order,)))
        self.assertEqual(previews[0], previews[1])
        self.assertTrue(previews[0].review.accepted)
        self.assertFalse(previews[0].certain)

        ordinary = run(order, state=change(STATE, "BH", kind="ordinaire", cap=7))
        self.assertIs(type(record(project_report(ordinary, A).knowledge.worlds, "BH")), WorldIntel)
        unpublished = replace(A, worlds=tuple(w for w in A.worlds if w.id != "BH"))
        self.assertFalse(preview(unpublished, PROFILE, (order,)).review.accepted)
        for bad in (replace(order, amount=1), replace(order, subject="N"), replace(order, target="RX")):
            self.assertFalse(preview(A, PROFILE, (bad,)).review.accepted)
            with self.assertRaises(InvalidTurn):
                run(bad, state=STATE)

    def test_older_profiles_and_variable_blockade_keep_their_guards(self):
        for old in (TRADE_PILOT_PROFILE, EMPTY_FLEET_CAPTURE_PROFILE):
            with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                run(probe("vi"), state=replace(STATE, profile=old))
        fortified = change(STATE, "B0", vi=2)
        blocked = replace(fortified, fleets=tuple(replace(f, world="B0", peaceful=False) if f.id == "SONDE" else f
                                                   for f in fortified.fleets))
        self.assertEqual(record(run(state=blocked).final.worlds, "B0").vi, 2)
        # NBL-D103 : le sondage du poids 2 change la défense relevée (2 VI puis 1, face à 2 VC) ; le
        # relevé est repris, sans UP bloquée : 20 industries actives, au lieu d'un refus.
        probed = run(probe("vi", player="B", source="B0", target="T"), state=blocked)
        self.assertEqual((record(probed.final.worlds, "B0").vi, record(probed.final.worlds, "B0").active), (1, 20))

    def test_sqlite_publication_privacy_and_replay_without_base(self):
        known = A, B
        initial = tuple(map(PublishedReport, known))
        orders = probe("vi"), probe("vp", target="BH")
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tour.sqlite3"
            with DurableGame.create(path, MEMBERS, initial, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertEqual(db.submit("compte-A", 4, orders).receipt.order_count, 2)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                for account in ("compte-A", "compte-B"):
                    with self.assertRaises(PlayerAccessDenied):
                        db.report(account, 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                for account, prior, expected in zip(("compte-A", "compte-B"), initial, known):
                    self.assertEqual(db.report(account, 3), prior)
                    self.assertEqual(db.report(account, 4), PublishedReport._from_candidate(project_report(
                        run(*orders, state=STATE), expected)))
                self.assertFalse(db.report("compte-B").orders)
                result = db._read()[0]._publication._resolved[4].result
                package = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(package), result)
