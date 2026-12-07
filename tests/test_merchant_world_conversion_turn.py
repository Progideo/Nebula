"""M15d : VI et VP d'un monde transformés en VT sur une flotte propre."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CATALOGUE, InvalidTurn, MERCHANT_FLEET_CONVERSION_PROFILE, MERCHANT_WORLD_CONVERSION_PROFILE as PROFILE,
    Order, PROBE_CAPTURE_PILOT_PROFILE, TRADE_PILOT_PROFILE, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_merchant_fleet_conversion_turn import DONOR, RECIPIENT, STATE as BASE, fleet
from test_merchant_trade_turn import reports
from test_observation_research_turn import run
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


STATE = change(replace(BASE, profile=PROFILE), "A0", vi=3, vp=2)
LOAD = Order("charger", "A", Action.LOAD_MP, RECIPIENT)
MOVE = Order("partir", "A", Action.MOVE, RECIPIENT, "N")


def conversion(ship, amount=2, *, actor="A", world="A0", target=RECIPIENT):
    action = {"vi": Action.CONVERT_VI_TO_VT_ON_FLEET, "vp": Action.CONVERT_VP_TO_VT_ON_FLEET}[ship]
    return Order(f"transformer-{ship}", actor, action, world, target, amount)


class MerchantWorldConversionTests(unittest.TestCase):
    def test_each_protection_becomes_one_vt_then_the_fleet_loads_and_moves(self):
        vi, vp = conversion("vi"), conversion("vp")
        for order, ship in ((vi, "VI"), (vp, "VP")):
            rule = CATALOGUE[order.action]
            self.assertEqual((rule.phase, rule.historical, rule.exclusive), ("11", f"M_m T x {ship} VT F_f", False))
        result = run(vi, vp, LOAD, MOVE, state=STATE)
        self.assertEqual(result, run(MOVE, vp, LOAD, vi, state=STATE))
        for phase, expected in (("8", (3, 2, 30)), ("11", (1, 0, 30)), ("13", (1, 0, 19))):
            w = record(result.phase(phase).worlds, "A0")
            self.assertEqual((w.vi, w.vp, w.mp), expected)
        for phase, expected in (("8", ("A0", 1, 1, 0)), ("11", ("A0", 1, 5, 0)),
                                ("13", ("A0", 1, 5, 11)), ("14", ("N", 1, 5, 11))):
            f = record(result.phase(phase).fleets, RECIPIENT)
            self.assertEqual((f.world, f.vc, f.vt, f.cargo_mp), expected)
        self.assertEqual(result.draws, ())
        self.assertEqual(result.score("A").delta, 0)

    def test_withdrawals_share_stock_and_no_phase_eleven_cascade(self):
        # Le VP obtenu en échange d'un VI et les VT reçus ne sont pas
        # des stocks de départ pour un deuxième ordre de poids 11.
        limited = change(STATE, "A0", vp=1)
        form_vp = Order("creer-vp", "A", Action.VI_TO_VP, "A0", amount=1)
        forward_vt = Order("retransferer-vt", "A", Action.TRANSFER_VT, RECIPIENT, DONOR, 2)
        vp, vi = conversion("vp"), conversion("vi", 1)
        result = run(form_vp, vp, vi, forward_vt, state=limited)
        outcomes = {o.id: o for o in result.outcomes}
        self.assertEqual((outcomes[vp.id].reason, outcomes[forward_vt.id].reason), ("vp_insuffisants", "vt_insuffisants"))
        self.assertTrue(outcomes[vi.id].applied)
        self.assertEqual(record(result.final.fleets, RECIPIENT).vt, 2)
        self.assertEqual(record(result.final.worlds, "A0").vp, 2)

        ordinary = Order("doubler", "A", Action.TRANSFER_VI_TO_FLEET, "A0", DONOR, 2)
        conflict = conversion("vi"), ordinary
        with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert"):
            run(*conflict, state=STATE)
        checks = preview(next(reports(STATE)).knowledge, PROFILE, conflict)
        self.assertFalse(checks.review.accepted)
        self.assertIn("vi_connus_insuffisants", {d.code for d in checks.review.diagnostics})

    def test_uses_stock_after_sondage_construction_and_industry(self):
        one = change(STATE, "A0", vi=1)
        probe = Order("sondage", "A", Action.PROBE_VI, "A0", "H")
        build = Order("construire", "A", Action.BUILD_VI, "A0", amount=1)
        vi = conversion("vi", 1)
        self.assertFalse(preview(next(reports(one)).knowledge, PROFILE, (probe, vi)).review.accepted)
        self.assertTrue(preview(next(reports(one)).knowledge, PROFILE, (probe, build, vi)).review.accepted)
        result = run(vi, probe, build, state=one)
        self.assertEqual(tuple(record(result.phase(p).worlds, "A0").vi for p in ("2", "3", "7", "11")), (0, 1, 1, 0))

        plenty = change(STATE, "A0", vi=8)
        industry = Order("industries", "A", Action.CONVERT_VI_TO_INDUSTRY, "A0", amount=1)
        demanding = conversion("vi", 3)
        result = run(demanding, industry, state=plenty)
        self.assertEqual(record(result.phase("7").worlds, "A0").vi, 2)
        self.assertEqual(next(o.reason for o in result.outcomes if o.id == demanding.id), "vi_insuffisants")
        self.assertFalse(preview(next(reports(plenty)).knowledge, PROFILE, (demanding, industry)).review.accepted)

    def test_new_possession_at_five_can_supply_but_not_without_acquisition(self):
        staged = fleet(change(STATE, "N", cap=10, vp=2), RECIPIENT, world="N")
        transform = conversion("vp", world="N")
        migrate = Order("emigrer", "A", Action.EMIGRATE, "A0", "N", 10)
        prior = next(reports(staged)).knowledge
        self.assertFalse(preview(prior, PROFILE, (transform,)).review.accepted)
        prospective = preview(prior, PROFILE, (migrate, transform))
        self.assertTrue(prospective.review.accepted)
        self.assertIn("possession_et_vaisseaux_a_verifier", {d.code for d in prospective.review.diagnostics})
        self.assertFalse(prospective.certain)
        refused = run(transform, state=staged)
        self.assertEqual(refused.outcomes[0].reason, "possession_requise")
        result = run(transform, migrate, state=staged)
        self.assertEqual(record(result.phase("5").worlds, "N").owner, "A")
        self.assertEqual((record(result.phase("11").worlds, "N").vp,
                          record(result.phase("11").fleets, RECIPIENT).vt), (0, 3))

    def test_world_id_never_relaxes_distinct_fleet_cargo_guard(self):
        # Le même identifiant A0 est légal pour un monde et pour une flotte.
        aliased = fleet(STATE, DONOR, id="A0", vc=1, vt=1, cargo_mp=2)
        convert = conversion("vi", 1)
        leave_cargo = Order("transferer-vc", "A", Action.TRANSFER_VC, "A0", RECIPIENT, 1)
        for orders in ((leave_cargo,), (leave_cargo, convert), (convert, leave_cargo)):
            with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
                run(*orders, state=aliased)
            check = preview(next(reports(aliased)).knowledge, PROFILE, orders)
            self.assertFalse(check.review.accepted)
            self.assertEqual({d.code for d in check.review.diagnostics}, {"cargaison_transfert_hors_tranche"})
        allowed = run(convert, leave_cargo, state=fleet(aliased, "A0", cargo_mp=1))
        self.assertEqual(record(allowed.final.worlds, "A0").vi, 2)
        self.assertEqual(record(allowed.final.fleets, "A0").cargo_mp, 1)
        self.assertEqual(record(allowed.final.fleets, RECIPIENT).vt, 2)

    def test_privacy_roles_profiles_and_sqlite_replay(self):
        vi, vp = conversion("vi"), conversion("vp")
        views = tuple(reports(STATE))
        initial, witness, c = views
        self.assertTrue(preview(initial.knowledge, PROFILE, (vi, vp)).review.accepted)
        for old in (MERCHANT_FLEET_CONVERSION_PROFILE, TRADE_PILOT_PROFILE, PROBE_CAPTURE_PILOT_PROFILE):
            self.assertFalse({vi.action, vp.action} & {item.action for item in choices(initial.knowledge, "A0", old)})
            with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                run(vi, state=replace(STATE, profile=old))
        for order in (replace(vi, target="B-visite"), replace(vi, target="cachée"), replace(vi, target=None),
                      replace(vi, amount=0), replace(vi, amount=True), replace(vi, subject="H")):
            self.assertFalse(preview(initial.knowledge, PROFILE, (order,)).review.accepted)
            with self.assertRaises(InvalidTurn):
                run(order, state=STATE)
        with self.assertRaisesRegex(InvalidTurn, "transfert_vaisseaux_ou_orbite_invalide"):
            run(vi, state=fleet(STATE, RECIPIENT, world="N"))
        self.assertFalse(preview(c.knowledge, PROFILE, (replace(vi, player="C"),)).review.accepted)
        with self.assertRaisesRegex(InvalidTurn, "transformation_vt_non_autorisee"):
            run(replace(vi, player="B", target="B-visite"), state=STATE)
        changed = fleet(STATE, "B-visite", vc=7)
        self.assertEqual(preview(next(reports(changed)).knowledge, PROFILE, (vi, vp)),
                         preview(initial.knowledge, PROFILE, (vi, vp)))

        now = H - TICK
        clock = lambda: now
        result = run(vi, vp, state=STATE)
        a, b = (project_report(result, report.knowledge) for report in (initial, witness))
        self.assertEqual(record(a.knowledge.own_fleets, RECIPIENT).vt, 5)
        self.assertEqual(record(b.foreign_fleets, RECIPIENT).total, 6)
        self.assertFalse(b.orders)
        self.assertFalse(hasattr(record(b.foreign_fleets, RECIPIENT), "cargo_mp"))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tour.sqlite3"
            with DurableGame.create(path, {p.lower(): p for p in "ABC"}, views, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as db:
                self.assertEqual(db.submit("a", 4, (vi, vp)).receipt.order_count, 2)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("a", 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("a", 3), initial)
                self.assertEqual(db.report("a", 4), PublishedReport._from_candidate(a))
                self.assertEqual(db.report("b", 4), PublishedReport._from_candidate(b))
                persisted = db._read()[0]._publication._resolved[4].result
                dossier = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(dossier), persisted)
