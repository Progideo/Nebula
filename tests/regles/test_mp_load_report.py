"""T09r : le rapport privé donne le chargement réalisé au poids 13."""

from dataclasses import replace
from unittest import TestCase

from nebula.partie.player_report import OwnMpLoadOutcome, OwnOutcome
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import MpLoadOutcome, Outcome
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles.test_ali_intelligence_turn import resolve, seeds
from tests.regles.test_mp_contention_turn import initial
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_fleet_depletion_turn import ESCORT, SHOT, SMALL, armed_state
from tests.regles.test_treasure_piracy_turn import CARRIER_N, STATE as PIRACY_STATE


A, B, C = "compte-A", "compte-B", "compte-C"


def market(stock):
    return replace(initial(stock), profile=COMPLETE_PROFILE)


def observed(result, state, player):
    sources = seeds(state)
    source = next(s for s in sources if s.knowledge.player == player)
    return project_report(result, source.knowledge, prior_names=source.known_names)


class MpLoadReport(TestCase):
    def assert_outcome(self, outcome, amount, *, reason=None):
        self.assertIs(type(outcome), MpLoadOutcome)
        self.assertEqual((outcome.phase, outcome.amount, outcome.applied, outcome.reason),
                         ("13", amount, bool(amount), reason))

    def assert_own_load(self, report, order, amount):
        own = record(report.orders, order.id)
        self.assertIs(type(own), OwnMpLoadOutcome)
        self.assertEqual((own.phase, own.amount, own.applied), ("13", amount, bool(amount)))


    def test_report_quantity_is_not_final_stock_after_a_fleet_gift(self):
        ship = Fleet("transport-donne", "A", "A0", 0, 2, 1)
        base = market(5)
        state = avec(base, fleets=(*base.fleets, ship))
        load = Order("chargement-avant-le-don", "A", Action.LOAD_MP, ship.id, amount=3)
        gift = Order("don-de-la-flotte-chargee", "A", Action.GIFT_FLEET, ship.id, "B")
        unloading = Order("dechargement-independant", "C", Action.UNLOAD_MP, "C-vente", amount=1)
        starts = seeds(state, known={"A": ("B",)})
        result = resolve(state, (gift, load, unloading), starts)
        self.assertEqual(record(result.phase("13").fleets, ship.id).cargo_mp, 4)
        self.assertEqual(record(result.final.fleets, ship.id), replace(ship, owner="B", cargo_mp=2, peaceful=True))
        self.assert_outcome(record(result.outcomes, load.id), 3)
        self.assertIs(type(record(result.outcomes, gift.id)), Outcome)
        self.assertIs(type(record(result.outcomes, unloading.id)), Outcome)
        self.assertTrue(record(result.outcomes, gift.id).applied)
        a_view, b_view, c_view = (project_report(result, prior.knowledge, prior_names=prior.known_names)
                                  for prior in starts)
        self.assert_own_load(a_view, load, 3)
        self.assertFalse(any(f.id == ship.id for f in a_view.knowledge.own_fleets))
        self.assertEqual(record(b_view.knowledge.own_fleets, ship.id).cargo_mp, 2)
        self.assertEqual(b_view.orders, ())
        self.assertIs(type(record(c_view.orders, unloading.id)), OwnOutcome)

    def test_after_piracy_and_after_destruction_the_author_keeps_his_weight_13_result(self):
        victim = replace(CARRIER_N, cargo_mp=5)
        pirate = change(avec(PIRACY_STATE, profile=COMPLETE_PROFILE,
                                fleets=tuple(victim if f.id == victim.id else f for f in PIRACY_STATE.fleets)),
                        "N", mp=7)
        load = Order("chargement-avant-piratage", "B", Action.LOAD_MP, victim.id, amount=7)
        result = resolve(pirate, (load,))
        self.assertEqual(record(result.phase("13").fleets, victim.id).cargo_mp, 12)
        self.assertEqual((record(result.final.fleets, victim.id).owner,
                          record(result.final.fleets, victim.id).cargo_mp), ("A", 10))
        self.assert_outcome(record(result.outcomes, load.id), 7)
        self.assert_own_load(observed(result, pirate, "B"), load, 7)
        self.assertEqual(observed(result, pirate, "A").orders, ())

        victim = replace(SMALL, cargo_mp=0)
        destruction = change(replace(armed_state(victim, ESCORT), profile=COMPLETE_PROFILE,
                                     mp_loading_grants=(("A", "B"),)), "P", mp=2)
        load = Order("chargement-avant-les-tirs", "B", Action.LOAD_MP, victim.id, amount=2)
        result = resolve(destruction, (load, SHOT))
        self.assertEqual(record(result.phase("13").fleets, victim.id).cargo_mp, 2)
        emptied = record(result.final.fleets, victim.id)
        self.assertEqual((emptied.owner, emptied.vc, emptied.vt, emptied.cargo_mp), ("C", 0, 0, 0))
        self.assert_outcome(record(result.outcomes, load.id), 2)
        self.assert_own_load(observed(result, destruction, "B"), load, 2)
        self.assertEqual(observed(result, destruction, "C").orders, ())
