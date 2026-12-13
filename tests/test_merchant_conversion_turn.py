"""M15b, R02 VI.7.1, V.4 et VIII.1. Conversion locale au poids 11."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CATALOGUE, Fleet, InvalidTurn, MERCHANT_CONVERSION_PROFILE as PROFILE, Order, TRADE_PILOT_PROFILE,
    UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import preview, project_report
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from test_merchant_trade_turn import STATE as BASE, reports
from test_observation_research_turn import run
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


STATE = replace(BASE, profile=PROFILE, fleets=(Fleet("A-port", "A", "A0", 3, 1, 5),
                                              Fleet("A-transport", "A", "A0", 1, 1, 0),
                                              Fleet("B-visite", "B", "A0", 2, 0, 0)))


def conversion(*, ident="convertir", player="A", fleet="A-port", amount=2):
    return Order(ident, player, Action.CONVERT_VC_TO_VT, fleet, amount=amount)


LOAD = Order("charger", "A", Action.LOAD_MP, "A-port")
MOVE = Order("partir", "A", Action.MOVE, "A-port", "N")
OUT = Order("sortir", "A", Action.TRANSFER_VC, "A-port", "A-transport", 1)
IN = Order("entrer", "B", Action.TRANSFER_VC, "B-visite", "A-port", 1)
GIVE_VT = Order("vt", "A", Action.TRANSFER_VT, "A-port", "A-transport", 1)


def fleet(state, ident="A-port", **kwargs):
    return replace(state, fleets=tuple(replace(f, **kwargs) if f.id == ident else f for f in state.fleets))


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

    def test_simultaneous_departures_share_stock_but_do_not_reuse_arrivals(self):
        state = fleet(STATE, vc=3, vt=0, cargo_mp=2)
        order = conversion()
        result = run(IN, OUT, order, state=state)
        self.assertEqual(result, run(order, OUT, IN, state=state))
        source = record(result.phase("11").fleets, "A-port")
        self.assertEqual((source.vc, source.vt, source.cargo_mp), (1, 2, 2))
        self.assertEqual(record(result.phase("11").fleets, "A-transport").vc, 2)

        with self.assertRaisesRegex(UnsupportedScenario, "conflit_de_ressource_transfert_flotte"):
            run(IN, replace(OUT, amount=2), order, state=state)
        # L'apport VC extérieur n'est pas disponible pour la transformation.
        short = fleet(state, vc=1, cargo_mp=0)
        unavailable = run(IN, order, state=short)
        self.assertEqual(next(o.reason for o in unavailable.outcomes if o.id == order.id), "vc_insuffisants")
        self.assertEqual((record(unavailable.final.fleets, "A-port").vc,
                          record(unavailable.final.fleets, "A-port").vt), (2, 0))
        # Les VT produits ne sont pas disponibles pour un transfert à l'autre flotte.
        no_retransfer = run(GIVE_VT, order, state=state)
        self.assertEqual(next(o.reason for o in no_retransfer.outcomes if o.id == GIVE_VT.id), "vt_insuffisants")
        self.assertEqual(record(no_retransfer.final.fleets, "A-port").vt, 2)
        self.assertEqual(record(no_retransfer.final.fleets, "A-transport").vt, 1)

    def test_car_capacity_does_not_rely_on_external_deliveries(self):
        # Avec CAR2, après retrait du VT d'origine, le VT produit est le seul
        # restant et ne peut pas porter les trois MP, même si un VC arrive.
        state = fleet(STATE, vc=1, vt=1, cargo_mp=3)
        larger = replace(state, players=tuple(replace(p, car=3) if p.id == "A" else p for p in state.players))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_transfert_hors_tranche"):
            run(conversion(amount=1), GIVE_VT, IN, state=state)
        enough = run(conversion(amount=1), GIVE_VT, state=larger)
        self.assertEqual(record(enough.final.fleets, "A-port").cargo_mp, 3)
        one, two = (preview(next(reports(real)).knowledge, PROFILE, (conversion(amount=1), GIVE_VT))
                    for real in (state, larger))
        self.assertEqual(one, two)
        self.assertTrue(one.review.accepted)
        self.assertIn("cargaison_conversion_vt_a_verifier", {d.code for d in one.review.diagnostics})

    def test_published_class_own_fleet_shape_and_old_profile_guards(self):
        order = conversion()
        a, b, c = tuple(reports(STATE))
        self.assertTrue(preview(a.knowledge, PROFILE, (order,)).review.accepted)
        self.assertFalse(preview(b.knowledge, PROFILE, (conversion(player="B", fleet="B-visite"),)).review.accepted)
        self.assertFalse(preview(c.knowledge, PROFILE, (conversion(player="C"),)).review.accepted)
        unknown = replace(a.knowledge, worlds=tuple(replace(w, details=None) for w in a.knowledge.worlds))
        self.assertFalse(preview(unknown, PROFILE, (order,)).review.accepted)
        for bad in (replace(order, target="A-transport"), replace(order, amount=0),
                    replace(order, amount=True), replace(order, subject="A0")):
            self.assertFalse(preview(a.knowledge, PROFILE, (bad,)).review.accepted)
            with self.assertRaises(InvalidTurn):
                run(bad, state=STATE)
        with self.assertRaisesRegex(InvalidTurn, "transformation_vt_non_autorisee"):
            run(conversion(player="B", fleet="B-visite"), state=STATE)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(order, state=replace(STATE, profile=BASE.profile))
        self.assertFalse(preview(a.knowledge, BASE.profile, (order,)).review.accepted)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(order, state=replace(STATE, profile=TRADE_PILOT_PROFILE, final_turn=STATE.turn))
        self.assertFalse(preview(a.knowledge, TRADE_PILOT_PROFILE, (order,)).review.accepted)
        no_tech = replace(STATE, players=tuple(replace(p, car=p.car + 1) if p.id == "A" else p for p in STATE.players))
        again = next(reports(no_tech))
        self.assertEqual(again, a)
        self.assertEqual(preview(again.knowledge, PROFILE, (order, LOAD)),
                         preview(a.knowledge, PROFILE, (order, LOAD)))

    def test_turn_one_merchant_is_known_from_the_deposit(self):
        """NBL-D104 : au tour 1, le rapport ne publie pas la classe ; le dépôt la tient de la fiche."""
        from dataclasses import asdict, fields
        from nebula.knowledge import WorldDetails, validate
        names = {f.name for f in fields(WorldDetails)}
        view = next(reports(STATE)).knowledge
        classless = replace(view, worlds=tuple(
            replace(w, details=WorldDetails(**{k: v for k, v in asdict(w.details).items() if k in names}))
            if w.details is not None else w for w in view.worlds))
        order = conversion()
        for role, accepted in ((None, False), ("marchand", True), ("empereur", False)):
            with self.subTest(role=role):
                self.assertEqual(validate(classless, PROFILE, (order,), own_role=role).accepted, accepted)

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
