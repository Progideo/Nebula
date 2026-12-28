"""Sonder depuis un monde sacrifie un VI ou un VP (R02 § V.1 et VIII.1, poids 2)."""

from dataclasses import replace
import unittest

from nebula.partie.known_worlds import BlackHoleIntel
from nebula.partie.projection import project_report
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec
from tests.aides.situation_trou_noir_emigration import B, change
from tests.aides.situation_trou_noir_traversee import A as PRIOR_A, STATE as BASE, run
from tests.regles.test_research_turn import record


STATE = change(replace(BASE, profile=COMPLETE_PROFILE), "A0", vi=2, vp=1)


def probe(ship, *, ident=None, player="A", source="A0", target="N"):
    action = {"vi": Action.PROBE_VI, "vp": Action.PROBE_VP}[ship]
    return Order(ident or f"sonde-{ship}", player, action, source, target)


def view_initial(state, prior=PRIOR_A):
    return avec(prior, worlds=tuple(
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
