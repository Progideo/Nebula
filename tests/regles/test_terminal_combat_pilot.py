"""Pilote v5 fictif : gel, accord, dernier tour, archives et rejeu sans base."""

from dataclasses import replace

from nebula.partie.known_fleets import TotalFleet
from nebula.partie.known_worlds import WorldDetails
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.regles.test_ambush_turn import STATE as AMBUSH, report
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT
from tests.regles.test_research_turn import record


STATE = avec(AMBUSH, profile=COMPLETE_PROFILE, final_turn=4,
                fleets=(*AMBUSH.fleets, Fleet("chasseur", "A", "B0", 6, 0, 0),
                        Fleet("transport", "B", "B0", 0, 1, 1)))
FIRE = Order("tir-distinct", "A", Action.FIRE, "chasseur", "transport")
REFEREE = "compte-arbitre-fictif"


def previous_reports():
    a, b = (report(prior, STATE) for prior in (A_REPORT, B_REPORT))
    home = record(STATE.worlds, "B0")
    details = WorldDetails(home.owner, home.population, home.cap, home.industries, home.mp, home.mining_capacity,
                           home.vp, home.vi)
    a = avec(a, worlds=tuple(replace(w, seen_turn=3, details=details, links=home.links) if w.id == "B0" else w
                                for w in a.worlds))
    return (rapport(a, (TotalFleet("transport", "B", "B0", 1),)),
            rapport(b, (TotalFleet("chasseur", "A", "B0", 6),)))
