"""Une flotte en paix, alliée ou occupée ailleurs laisse passer un trajet (R02 § VII.1.5 pp. 39–40 ; NBL-D211 à
NBL-D213, NBL-D242)."""

from dataclasses import replace
import unittest

from nebula.regles import ambush_turn
from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles.test_ambush_turn import ROUTE, STATE, run
from tests.regles.test_research_turn import record


LEAVE = Order("partir", "B", Action.MOVE, "FB", "B0")


class PassiveFleetTests(unittest.TestCase):
    """Flotte immobile en paix ou alliée sur un monde d'un trajet croisé (NBL-D211)."""

    def test_peaceful_fleet_staying_resolves_as_alone(self):
        state = avec(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0),))
        crossed = run(ROUTE, LEAVE, state=state)
        alone = run(ROUTE, state=avec(STATE, fleets=STATE.fleets[:1]))
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        self.assertEqual(record(crossed.final.fleets, "FP"), Fleet("FP", "B", "N", 1, 0, 0))
        self.assertNotIn("embuscade", {e.kind for e in crossed.events})

    def test_allied_fleet_does_not_raise_but_committed_war_fleet_does(self):
        victim, departing = STATE.fleets[0], STATE.fleets[1]
        standing = Fleet("FP", "B", "N", 1, 0, 0, False)
        fleets = {f.id: f for f in (victim, departing, standing)}
        worlds = {w.id: w for w in STATE.worlds}
        players = {p.id: p for p in STATE.players}
        moves = ((ROUTE, ROUTE.path), (LEAVE, (LEAVE.target,)))

        def plan(exclusive=frozenset(), alliances=frozenset()):
            return ambush_turn.plan_fleet_ambushes(moves, fleets, worlds, players, {"FA", "FB"} | exclusive,
                                                    alliances=alliances)
        self.assertEqual(plan(alliances=frozenset({("B", "A")})), {})
        # En guerre avec un ordre exclusif, elle n'interagit pas (NBL-D242).
        self.assertEqual(plan(exclusive={"FP"}), {})
        # En guerre sans ordre : embuscade ordinaire (NBL-D213), la victime survit.
        attacks = plan()
        self.assertEqual((attacks["FA"].world, attacks["FA"].defender), ("N", "FP"))


class CrossedAmbushTests(unittest.TestCase):
    """Embuscade ordinaire sur un trajet croisé (NBL-D213)."""

    def test_ambush_with_crossing_arrival_equals_ambush_alone(self):
        far = Fleet("FV", "B", "B0", 1, 0, 0)
        state = avec(STATE, fleets=STATE.fleets + (far,))
        arrive = Order("arriver", "B", Action.MOVE, "FV", "N")
        crossed = run(ROUTE, arrive, state=state)
        alone = run(ROUTE, state=STATE)
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        self.assertEqual([e for e in crossed.events if e.subject == "FA"],
                         [e for e in alone.events if e.subject == "FA"])
        self.assertEqual(record(crossed.final.fleets, "FV").world, "N")

    def test_second_war_fleet_still_raises(self):
        # Une seconde flotte en guerre (de E) sur N : embuscade multiple, le tour lève toujours.
        cases = {
            "seconde_flotte_en_guerre": avec(STATE, fleets=STATE.fleets + (
                Fleet("FV", "B", "B0", 1, 0, 0), Fleet("FS", "E", "N", 1, 0, 0, False))),
        }
        arrive = Order("arriver", "B", Action.MOVE, "FV", "N")
        for name, state in cases.items():
            with self.subTest(name), self.assertRaises(UnsupportedScenario):
                run(ROUTE, arrive, state=state)

    def test_fleet_with_an_exclusive_order_left_in_batch_does_not_ambush(self):
        # Un ordre exclusif resté au lot (issue `condition_non_remplie` d'un tir conditionnel non déclenché) exclut sa
        # flotte des tireurs, et le tour se résout (NBL-D242). Le résultat de l'embuscade de FP sans cet ordre, complété de
        # son issue, est une contrefaçon que le point de reprise refuse.
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        guarded = avec(STATE, fleets=STATE.fleets + (Fleet("FP", "B", "N", 1, 0, 0, False),))
        state = avec(guarded, fleets=guarded.fleets + (Fleet("poste", "A", "N", 1, 0, 0),))
        aim = Order("c", "B", Action.CONDITIONAL_FIRE, "FP", "poste")
        # FP, en guerre avec un ordre exclusif resté au lot, n'embusque pas et n'interagit plus ; le trajet se résout
        # comme seul (NBL-D242).
        committed = run(ROUTE, leave, aim, state=state)
        self.assertNotIn("embuscade", {e.kind for e in committed.events})
        peaceful = avec(state, fleets=tuple(replace(f, peaceful=True) if f.id == "FP" else f
                                               for f in state.fleets))
        idle = next(o for o in run(ROUTE, leave, aim, state=peaceful).outcomes if o.id == "c")
        self.assertEqual((idle.applied, idle.reason), (False, "condition_non_remplie"))


if __name__ == "__main__":
    unittest.main()
