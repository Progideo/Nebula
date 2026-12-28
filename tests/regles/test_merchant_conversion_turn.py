"""Le Marchand change des VC en VT au transfert (R02 § VI.7.1, V.4 et VIII.1)."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import Mode
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.partie.test_turns import H, TICK
from tests.regles.test_merchant_trade_turn import STATE as BASE, reports
from tests.regles.test_observation_research_turn import run
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


STATE = avec(BASE, profile=COMPLETE_PROFILE, fleets=(Fleet("A-port", "A", "A0", 3, 1, 5),
                                              Fleet("A-transport", "A", "A0", 1, 1, 0),
                                              Fleet("B-visite", "B", "A0", 2, 0, 0)))


def conversion(*, ident="convertir", player="A", fleet="A-port", amount=2):
    return Order(ident, player, Action.CONVERT_VC_TO_VT, fleet, amount=amount)


LOAD = Order("charger", "A", Action.LOAD_MP, "A-port")
MOVE = Order("partir", "A", Action.MOVE, "A-port", "N")


def fleet(state, ident="A-port", **kwargs):
    return avec(state, fleets=tuple(replace(f, **kwargs) if f.id == ident else f for f in state.fleets))


class MerchantConversionTests(unittest.TestCase):
    def test_conversion_preserves_mp_then_new_vt_load_and_move_this_turn(self):
        order = conversion()
        rule = CATALOGUE[order.action]
        self.assertEqual((rule.phase, rule.historical, rule.exclusive), ("11", "F_f T x VC VT", False))
        result = run(LOAD, MOVE, order, state=STATE)
        for phase, value in (("8", ("A0", 3, 1, 5)), ("11", ("A0", 1, 3, 5)),
                             ("13", ("A0", 1, 3, 7)), ("14", ("N", 1, 3, 7))):
            material = record(result.phase(phase).fleets, "A-port")
            self.assertEqual((material.world, material.vc, material.vt, material.cargo_mp), value)
        self.assertEqual(record(result.phase("13").worlds, "A0").mp, 28)
        self.assertEqual(result.draws, ())
        self.assertEqual(result.score("A").delta, 0)
        self.assertEqual(result, run(order, LOAD, MOVE, state=STATE))
        neutral_orbit = run(order, state=change(STATE, "A0", owner=None))
        self.assertEqual(record(neutral_orbit.phase("11").fleets, "A-port").vt, 3)

    def test_turn_one_merchant_is_known_from_the_deposit(self):
        """Au tour 1, le rapport ne publie pas la classe ; le dépôt la tient de la fiche (NBL-D104)."""
        from dataclasses import asdict, fields
        from nebula.partie.known_worlds import WorldDetails
        names = {f.name for f in fields(WorldDetails)}
        view = next(reports(STATE)).knowledge
        classless = avec(view, worlds=tuple(
            replace(w, details=WorldDetails(**{k: v for k, v in asdict(w.details).items() if k in names}))
            if w.details is not None else w for w in view.worlds))
        order = conversion()
        for role, accepted in ((None, False), ("marchand", True), ("empereur", False)):
            with self.subTest(role=role):
                self.assertEqual(validate(classless, COMPLETE_PROFILE, (order,), own_role=role).accepted, accepted)

    def test_sqlite_private_report_and_replay(self):
        order = conversion()
        now = H - TICK
        clock = lambda: now
        initial = tuple(reports(STATE))
        expected = run(order, state=STATE)
        owner, neighbour, _ = (project_report(expected, item.knowledge) for item in initial)
        self.assertEqual(record(owner.knowledge.own_fleets, "A-port").vt, 3)
        self.assertEqual(tuple(o.id for o in owner.orders), (order.id,))
        self.assertEqual(record(neighbour.foreign_fleets, "A-port").total, 4)
        self.assertFalse(hasattr(record(neighbour.foreign_fleets, "A-port"), "cargo_mp"))
        self.assertFalse(neighbour.orders)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tour.sqlite3"
            with DurableGame.create(path, {p.lower(): p for p in "ABC"}, initial, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("a", 4, (order,)).receipt.order_count, 1)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("a", 4)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.report("a", 3), initial[0])
                self.assertEqual(game.report("a").orders, owner.orders)
                self.assertEqual(game.report("b").foreign_fleets, neighbour.foreign_fleets)
                actual = game._read()[0]._publication._resolved[4].result
                dossier = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(dossier), actual)
