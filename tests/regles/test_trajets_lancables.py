"""Lot L — trajets des profils lançables (NBL-D208, NBL-D209).

Hors des profils de la garde NBL-D70 (lot K), un trajet accepté au dépôt faisait lever le tour combiné
(`interaction_en_trajet_hors_tranche`) dès qu'une flotte d'un autre joueur arrivait sur un monde traversé, le
traversait aussi ou, dans les profils à embuscade, en partait. Une flotte qui se déplace a reçu un ordre exclusif et ne
fait pas d'embuscade (R02 § VII.1.5 p. 40) : `crossed_routes_supported` étend la règle de K aux profils lançables.
"""

from dataclasses import replace
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet
from tests.aides import parties
from tests.aides.parties import avec
from tests.regles.test_ambush_turn import ROUTE, STATE, run
from tests.regles.test_research_turn import record


def resolve(state, lots, seed):
    return parties.issue(state, tuple(o for _, lot in lots for o in lot), seed)


def restore_forged(seed, state, lots, forge):
    """Cycle réel (ouverture de `parite_fuzz`), résultat contrefait par `forge`, puis point de reprise : None si la
    reprise est acceptée, sinon le code de refus."""
    from tests.regles.test_missionnaire_conversion import seeded_draws
    from tests.partie.test_turns import H, TICK

    now = [H - TICK]
    app = parties.partie(state, clock=lambda: now[0])
    for pid, orders in lots:
        assert app.submit("compte-" + pid.lower(), state.turn, orders).receipt is not None, pid
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(seed))
    stored = app._publication._resolved[state.turn]
    plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
        PlannedDraw(d.key, d.bound, d.value) for d in sorted(stored.result.draws, key=lambda d: d.key)))
    app._publication._resolved[state.turn] = replace(stored, result=forge(stored.result))
    app.publish(state.turn)
    payload = capture(app, {state.turn: plan})
    try:
        restore(payload, lambda: H)
    except ValueError as exc:
        return str(exc)
    return None


class AmbushProfileTests(unittest.TestCase):
    """NBL-D208, profils à embuscade : départ, arrivée, et sous-cas qui lèvent toujours (`embuscade-orbite/1`)."""

    def test_departure_and_arrival_resolve_as_alone(self):
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        alone = run(ROUTE, state=avec(STATE, fleets=STATE.fleets[:1]))
        crossed = run(ROUTE, leave, state=STATE)
        self.assertEqual(crossed, run(leave, ROUTE, state=STATE))
        self.assertEqual(record(crossed.final.fleets, "FA"), record(alone.final.fleets, "FA"))
        # Arrivée d'une flotte de B sur N, que FA traverse : sans flotte immobile d'un autre camp, aucune embuscade.
        far = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="B0")))
        arrive = Order("arriver", "B", Action.MOVE, "FB", "N")
        arrived = run(ROUTE, arrive, state=far)
        self.assertEqual((record(arrived.final.fleets, "FA"), record(arrived.final.fleets, "FB").world),
                         (record(alone.final.fleets, "FA"), "N"))

    def test_static_foreign_fleet_ambush_or_suppression_still_raise(self):
        leave = Order("partir", "B", Action.MOVE, "FB", "B0")
        # Lot M (NBL-D211, NBL-D213) : une flotte immobile en paix, et l'auteure d'une embuscade ordinaire, ne font plus
        # lever (`test_flottes_presentes`) ; une flotte en guerre avec un ordre exclusif, si (NBL-D212).
        committed = Fleet("FP", "B", "N", 1, 0, 0, False)
        cases = {
            "flotte_immobile_en_guerre_ordre_exclusif": (
                avec(STATE, fleets=STATE.fleets + (committed, Fleet("poste", "A", "N", 1, 0, 0))),
                (ROUTE, leave, Order("condition", "B", Action.CONDITIONAL_FIRE, "FP", "poste"))),
        }
        for name, (state, orders) in cases.items():
            with self.subTest(name):
                # Lot Q, bloc D (Q20, NBL-D242) : l'ordre exclusif resté au lot ne fait plus lever.
                self.assertNotIn("embuscade", {e.kind for e in run(*orders, state=state).events})


if __name__ == "__main__":
    unittest.main()
