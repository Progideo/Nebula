"""M15c. VC transformés sur une autre flotte du même marchand."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CATALOGUE, InvalidTurn, MERCHANT_FLEET_CONVERSION_PROFILE as PROFILE, Order, PROTECTION_PROBE_PROFILE,
    TRADE_PILOT_PROFILE, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_merchant_conversion_turn import STATE as BASE, fleet, conversion as local
from test_merchant_trade_turn import reports
from test_observation_research_turn import run
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


STATE = fleet(replace(BASE, profile=PROFILE), cargo_mp=3)
DONOR, RECIPIENT = "A-port", "A-transport"
LOAD = Order("charger", "A", Action.LOAD_MP, RECIPIENT)
MOVE = Order("partir", "A", Action.MOVE, RECIPIENT, "N")
RETRANSMIT = Order("retransferer", "A", Action.TRANSFER_VT, RECIPIENT, DONOR, 2)
INCOMING = Order("entrant", "B", Action.TRANSFER_VC, "B-visite", DONOR, 1)


def conversion(*, ident="convertir-et-transferer", player="A", source=DONOR, target=RECIPIENT, amount=2):
    return Order(ident, player, Action.CONVERT_VC_TO_VT_ON_FLEET, source, target, amount)


class MerchantFleetConversionTests(unittest.TestCase):
    def test_two_own_fleets_transfer_coques_only_then_receiver_loads_and_moves(self):
        order = conversion()
        rule = CATALOGUE[order.action]
        self.assertEqual((rule.phase, rule.historical, rule.exclusive), ("11", "F_f T x VC VT F_g", False))
        result = run(MOVE, order, LOAD, state=STATE)
        self.assertEqual(result, run(LOAD, order, MOVE, state=STATE))
        for phase, donor, recipient in (
            ("8", ("A0", 3, 1, 3), ("A0", 1, 1, 0)),
            ("11", ("A0", 1, 1, 3), ("A0", 1, 3, 0)),
            ("13", ("A0", 1, 1, 3), ("A0", 1, 3, 7)),
            ("14", ("A0", 1, 1, 3), ("N", 1, 3, 7)),
        ):
            for ident, expected in ((DONOR, donor), (RECIPIENT, recipient)):
                f = record(result.phase(phase).fleets, ident)
                self.assertEqual((f.world, f.vc, f.vt, f.cargo_mp), expected)
        self.assertEqual(record(result.phase("13").worlds, "A0").mp, 23)
        self.assertEqual(tuple((e.subject, e.target, e.amount) for e in result.events if e.kind == "transfert_vc_vt"),
                         ((DONOR, RECIPIENT, 2),))
        self.assertEqual((result.draws, result.score("A").delta), ((), 0))
        on_neutral = run(order, state=change(STATE, "A0", owner=None))
        self.assertEqual(record(on_neutral.phase("11").fleets, RECIPIENT).vt, 3)

    def test_no_same_weight_cascade_and_shared_opening_stock(self):
        order = conversion()
        result = run(INCOMING, order, RETRANSMIT, state=STATE)
        self.assertEqual(result, run(RETRANSMIT, order, INCOMING, state=STATE))
        self.assertEqual(next(o.reason for o in result.outcomes if o.id == RETRANSMIT.id), "vt_insuffisants")
        self.assertEqual(record(result.final.fleets, RECIPIENT).vt, 3)
        self.assertEqual(record(result.final.fleets, DONOR).vc, 2)

        low = fleet(STATE, vc=1, cargo_mp=1)
        missed = run(INCOMING, order, state=low)
        self.assertEqual(next(o.reason for o in missed.outcomes if o.id == order.id), "vc_insuffisants")
        self.assertEqual(record(missed.final.fleets, DONOR).vc, 2)
        self.assertEqual(record(missed.final.fleets, RECIPIENT).vt, 1)
        for competing in (local(ident="sur-place", amount=2),
                          Order("transferer", "A", Action.TRANSFER_VC, DONOR, RECIPIENT, 2)):
            with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert_flotte"):
                run(competing, order, INCOMING, state=STATE)

        empty = fleet(STATE, RECIPIENT, vc=0, vt=0)
        supplied = run(order, MOVE, state=empty)
        self.assertEqual(record(supplied.final.fleets, RECIPIENT).world, "N")

    def test_cargo_stays_on_each_fleet_and_does_not_depend_on_arrivals(self):
        order = conversion()
        smaller_car = replace(STATE, players=tuple(replace(p, car=1) if p.id == "A" else p for p in STATE.players))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            run(order, INCOMING, state=smaller_car)
        no_hulls = fleet(STATE, vc=2, vt=0, cargo_mp=2)
        refused = preview(next(reports(no_hulls)).knowledge, PROFILE, (order,))
        self.assertFalse(refused.review.accepted)
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            run(order, state=no_hulls)

        state = fleet(STATE, RECIPIENT, vc=1, vt=0, cargo_mp=1)
        send_back = Order("renvoyer", "A", Action.TRANSFER_VC, RECIPIENT, DONOR, 1)
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            run(order, send_back, state=state)

    def test_preview_is_private_and_validates_two_distinct_own_coorbiting_fleets(self):
        a, b, c = tuple(reports(STATE))
        normal = conversion()
        accepted = preview(a.knowledge, PROFILE, (normal, LOAD, MOVE))
        self.assertTrue(accepted.review.accepted)
        self.assertFalse(accepted.certain)
        self.assertIn("cargaison_conversion_vt_a_verifier", {d.code for d in accepted.review.diagnostics})
        self.assertNotIn(normal.action, {choice.action for choice in choices(a.knowledge, "A0", PROFILE)})

        for invalid in (replace(normal, target=DONOR), replace(normal, target="B-visite"),
                        replace(normal, target="inconnue"), replace(normal, target=None),
                        replace(normal, amount=True), replace(normal, amount=0)):
            self.assertFalse(preview(a.knowledge, PROFILE, (invalid,)).review.accepted)
            with self.assertRaises(InvalidTurn):
                run(invalid, state=STATE)
        foreign_role = conversion(player="B", source="B-visite", target=DONOR)
        self.assertFalse(preview(b.knowledge, PROFILE, (foreign_role,)).review.accepted)
        with self.assertRaisesRegex(InvalidTurn, "transformation_vt_non_autorisee"):
            run(foreign_role, state=STATE)
        self.assertFalse(preview(c.knowledge, PROFILE, (replace(normal, player="C"),)).review.accepted)
        other_world = fleet(STATE, RECIPIENT, world="N")
        self.assertFalse(preview(next(reports(other_world)).knowledge, PROFILE, (normal,)).review.accepted)
        with self.assertRaisesRegex(InvalidTurn, "transfert_vaisseaux_ou_orbite_invalide"):
            run(normal, MOVE, state=other_world)

        hidden = fleet(replace(STATE, players=tuple(replace(p, car=1) if p.id == "A" else p for p in STATE.players)),
                       "B-visite", vc=7)
        self.assertEqual(preview(next(reports(hidden)).knowledge, PROFILE, (normal, LOAD, MOVE)), accepted)
        for old in (PROTECTION_PROBE_PROFILE, TRADE_PILOT_PROFILE):
            self.assertFalse(preview(a.knowledge, old, (normal,)).review.accepted)
            with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                run(normal, state=replace(STATE, profile=old))

    def test_sqlite_reports_and_replay_preserve_private_outcome(self):
        order = conversion()
        published = tuple(reports(STATE))
        now = H - TICK
        clock = lambda: now
        result = run(order, state=STATE)
        actor, witness, _ = (project_report(result, entry.knowledge) for entry in published)
        self.assertEqual(tuple(o.id for o in actor.orders), (order.id,))
        self.assertEqual(record(actor.knowledge.own_fleets, RECIPIENT).vt, 3)
        self.assertFalse(witness.orders)
        self.assertEqual(record(witness.foreign_fleets, RECIPIENT).total, 4)
        self.assertFalse(hasattr(record(witness.foreign_fleets, DONOR), "cargo_mp"))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "rejeu.sqlite3"
            with DurableGame.create(path, {p.lower(): p for p in "ABC"}, published, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as db:
                self.assertEqual(db.submit("a", 4, (order,)).receipt.order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("a", 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("a", 3), published[0])
                for account, projected in (("a", actor), ("b", witness)):
                    self.assertEqual(db.report(account, 4), PublishedReport._from_candidate(projected))
                recorded = db._read()[0]._publication._resolved[4].result
                dossier = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(dossier), recorded)
