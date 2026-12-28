"""Une flotte en guerre et immobile prend en embuscade celle qui traverse son monde (R02 § VII.1.5)."""

from dataclasses import replace
import unittest

from nebula.partie.known_fleets import OwnFleet
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles.test_observation_research_turn import STATE as BASE, prior_view, run
from tests.regles.test_research_turn import record


STATE = avec(BASE, profile=COMPLETE_PROFILE,
                fleets=(Fleet("FA", "A", "A0", 12, 0, 10), Fleet("FB", "B", "N", 3, 1, 0, False)))
ROUTE = RouteOrder("traverser", "A", Action.ROUTE, "FA", path=("N", "S"))
STOP = Order("arriver", "A", Action.MOVE, "FA", "N")


def report(prior, state=STATE):
    visible = prior_view(prior, state, "empereur" if prior.player == "A" else "antiquaire")
    return replace(visible, own_fleets=tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp)
                                           for f in state.fleets if f.owner == prior.player))


class FleetAmbushTests(unittest.TestCase):

    def test_no_ambush_at_arrival_or_from_peaceful_or_committed_fleet(self):
        at_end = run(STOP, state=STATE)
        self.assertEqual(record(at_end.final.fleets, "FA"), Fleet("FA", "A", "N", 12, 0, 10))
        peaceful = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], peaceful=True)))
        r = run(ROUTE, state=peaceful)
        self.assertEqual(record(r.final.fleets, "FA").vc, 12)
        committed = avec(STATE, fleets=(*STATE.fleets, Fleet("poste", "A", "N", 1, 0, 0)))
        inactive = Order("condition", "B", Action.CONDITIONAL_FIRE, "FB", "poste")
        r = run(ROUTE, inactive, state=committed)
        self.assertEqual(r, run(inactive, ROUTE, state=committed))
        self.assertEqual(record(r.final.fleets, "FA").vc, 12)
        self.assertFalse(next(o for o in r.outcomes if o.id == inactive.id).applied)
        for result in (at_end, r):
            self.assertNotIn("embuscade", {e.kind for e in result.events})


    def test_isolated_ambush_and_direct_depletion_on_another_world_can_coexist(self):
        state = avec(STATE, fleets=(*STATE.fleets, Fleet("chasseur", "A", "B0", 6, 0, 0),
                                       Fleet("transport", "B", "B0", 0, 1, 0)))
        strike = Order("tir-distinct", "A", Action.FIRE, "chasseur", "transport")
        result = run(ROUTE, strike, state=state)
        self.assertEqual(result, run(strike, ROUTE, state=state))
        self.assertEqual(record(result.final.fleets, "transport"), Fleet("transport", None, "B0", 0, 0, 0, False))
        self.assertEqual(record(result.final.fleets, "FA").vc, 4)
        self.assertEqual(record(result.final.fleets, "FA").world, "S")
