"""R02 V.2, VI.2.1 et VIII.1 : pillage au poids 16, décisions NBL-D16 et NBL-D17."""

from dataclasses import replace
import unittest

from nebula.partie.known_worlds import PlunderedNamedWorldIntel
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event
from nebula.regles.state import PlunderedNamedWorld, PlunderedWorld
from tests.aides.parties import avec
from tests.regles.test_mining_conventions_turn import mine_at
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import finish
from tests.regles.test_world_naming_turn import LAST as NAME, STATE as BASE, prior_reports


STATE = replace(BASE, profile=COMPLETE_PROFILE, final_turn=20)
MINE = mine_at(STATE, "A0", possession=2, population=31, cap=32, industries=2, mp=7, mining_capacity=3)
MINE = avec(MINE, players=(replace(MINE.players[0], role="marchand"), MINE.players[1]))
PLUNDER = Order("pillage-local", "A", Action.PLUNDER_WORLD, "A0")


def run(*orders, state=STATE, draw=lambda _key, bound: bound - 1):
    return finish(state, orders, draw)


def world(result, ident="A0"):
    return record(result.final.worlds, ident)


def next_state(state, result):
    return avec(state, turn=state.turn + 1, revision=f"suite-{state.turn}",
                   worlds=result.final.worlds, fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


class WorldPlunderTurnTests(unittest.TestCase):
    def test_d16_discriminates_rounding_and_keeps_a_last_inhabitant(self):
        for before, expected in ((1, 1), (2, 1), (30, 20), (31, 21), (32, 21)):
            with self.subTest(before=before):
                state = change(STATE, "A0", population=before, cap=35, industries=0, mp=41)
                result = run(PLUNDER, state=state)
                landed = record(result.phase("16").worlds, "A0")
                self.assertIs(type(landed), PlunderedWorld)
                self.assertEqual((landed.population, landed.owner, landed.mp), (expected, "A", 41))
                self.assertEqual((landed.plunder_count, landed.plunder_countdown), (1, 4))
                self.assertEqual(world(result), replace(landed, active=0))
                self.assertEqual(result.events, (Event("16", "pillage_monde", "A0", "A", amount=before - expected),))
                self.assertEqual(result.draws, ())
                self.assertEqual(result.score("A").motives[-1], ("pillages", -40))
                self.assertEqual(result.score("A").delta, expected // 10 - 40)
                self.assertEqual(result.score("B").motives, ())

    def test_owner_is_decided_after_capture_and_naming_does_not_change_the_pillage(self):
        state = change(STATE, "B0", industries=0, population=32, cap=32)
        old = replace(PLUNDER, id="ancien", player="B", subject="B0")
        new = replace(PLUNDER, id="nouveau", subject="B0")
        orders = (old, new, replace(NAME, subject="B0"), Order("guerre", "A", Action.SET_WAR, "FA"),
                  Order("avance", "A", Action.MOVE, "FA", "B0"))
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        captured = record(result.phase("capture").worlds, "B0")
        self.assertEqual((captured.owner, captured.population), ("A", 32))
        site = world(result, "B0")
        self.assertIs(type(site), PlunderedNamedWorld)
        self.assertEqual((site.owner, site.population, site.name, site.plunder_count), ("A", 21, NAME.name, 1))
        self.assertEqual(record(result.outcomes, old.id).reason, "pillage_monde_non_possede")
        self.assertTrue(record(result.outcomes, new.id).applied)
        self.assertNotIn(("pillages", -40), result.score("B").motives)

    def test_plunder_counters_only_follow_current_or_remembered_observations(self):
        a, b = (r.knowledge for r in prior_reports())
        result = run(PLUNDER, NAME)
        own, hidden = (project_report(result, prior) for prior in (a, b))
        published = record(own.knowledge.worlds, "A0")
        self.assertIs(type(published), PlunderedNamedWorldIntel)
        self.assertEqual((published.plunder_count, published.plunder_countdown), (1, 4))
        self.assertEqual(hidden, project_report(run(), b))

        with_presence = avec(STATE, fleets=tuple(replace(f, world="A0") if f.id == "FB" else f for f in STATE.fleets))
        seen = project_report(run(PLUNDER, NAME, state=with_presence), b)
        self.assertNotIn(PLUNDER.id, repr(seen.orders))
        self.assertNotIn(("pillages", -40), seen.score.motives)
        sighting = record(seen.knowledge.worlds, "A0")
        self.assertIs(type(sighting), PlunderedNamedWorldIntel)
        self.assertEqual((sighting.name, sighting.plunder_count, sighting.plunder_countdown), (NAME.name, 1, 4))
        self.assertFalse(hasattr(sighting.details, "own_role"))
        remembered = avec(b, turn=STATE.turn, worlds=tuple(w for w in b.worlds if w.id != "A0") + (sighting,))
        later = run(state=next_state(STATE, result))
        self.assertEqual(world(later).plunder_countdown, 3)
        self.assertEqual(record(project_report(later, remembered).knowledge.worlds, "A0"), sighting)


if __name__ == "__main__":
    unittest.main()
