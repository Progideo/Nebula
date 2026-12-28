"""Le Marchand change des VC en VT vers une autre de ses flottes."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.projection import project_report
from nebula.partie.publication import PlayerAccessDenied, PublishedReport
from nebula.partie.turn_records import Mode
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from tests.partie.test_turns import H, TICK
from tests.regles.test_merchant_conversion_turn import STATE as BASE, fleet
from tests.regles.test_merchant_trade_turn import reports
from tests.regles.test_observation_research_turn import run
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


STATE = fleet(replace(BASE, profile=COMPLETE_PROFILE), cargo_mp=3)
DONOR, RECIPIENT = "A-port", "A-transport"
LOAD = Order("charger", "A", Action.LOAD_MP, RECIPIENT)
MOVE = Order("partir", "A", Action.MOVE, RECIPIENT, "N")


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
