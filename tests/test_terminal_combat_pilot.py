"""Pilote v5 fictif : gel, accord, dernier tour, archives et rejeu sans base."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    AMBUSH_SUPPRESSION_PROFILE, COMBAT_PILOT_PROFILE, MINING_PILOT_PROFILE, Action, Fleet, Order, UnsupportedScenario,
)
from nebula.knowledge import TotalFleet, WorldDetails
from nebula.publication import PublishedReport
from test_ambush_suppression_turn import STATE as SUPPRESSION, SUPPRESS
from test_ambush_turn import A_REPORT, B_REPORT, ROUTE, STATE as AMBUSH, report, run
from test_research_turn import record


STATE = replace(AMBUSH, profile=COMBAT_PILOT_PROFILE, final_turn=4,
                fleets=(*AMBUSH.fleets, Fleet("chasseur", "A", "B0", 6, 0, 0),
                        Fleet("transport", "B", "B0", 0, 1, 1)))
FIRE = Order("tir-distinct", "A", Action.FIRE, "chasseur", "transport")
REFEREE = "compte-arbitre-fictif"


def previous_reports():
    a, b = (report(prior, STATE) for prior in (A_REPORT, B_REPORT))
    home = record(STATE.worlds, "B0")
    details = WorldDetails(home.owner, home.population, home.cap, home.industries, home.mp, home.mining_capacity,
                           home.vp, home.vi)
    a = replace(a, worlds=tuple(replace(w, seen_turn=3, details=details, links=home.links) if w.id == "B0" else w
                                for w in a.worlds))
    return (PublishedReport(a, (TotalFleet("transport", "B", "B0", 1),)),
            PublishedReport(b, (TotalFleet("chasseur", "A", "B0", 6),)))


class TerminalCombatPilotTests(unittest.TestCase):

    def test_v5_retains_the_temporary_world_declaration_without_retroactive_changes(self):
        state = replace(SUPPRESSION, profile=COMBAT_PILOT_PROFILE, final_turn=4)
        safe = run(ROUTE, SUPPRESS, state=state)
        exposed = run(ROUTE, state=state)
        self.assertEqual(record(safe.final.fleets, "FA"), Fleet("FA", "A", "S", 12, 0, 10))
        self.assertEqual(record(exposed.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))
        self.assertEqual(record(safe.final.fleets, "FB"), record(exposed.final.fleets, "FB"))
        self.assertEqual(next(o.phase for o in safe.outcomes if o.id == SUPPRESS.id), "1")
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            run(ROUTE, SUPPRESS, state=replace(state, profile=AMBUSH_SUPPRESSION_PROFILE))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(ROUTE, SUPPRESS, state=replace(state, profile=MINING_PILOT_PROFILE))
