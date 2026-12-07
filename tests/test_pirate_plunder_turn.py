"""R02 V.2, VI.2 et VIII.1 : pillage d'un monde contrôlé par le Pirate."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Event, Order, PIRATE_PLUNDER_PROFILE, PlunderedWorld
from nebula.durable import DurableGame
from nebula.knowledge import PlunderedWorldIntel, preview
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from test_piracy_turn import MOVE, WAR, report_seed, situation
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK
from test_world_plunder_turn import next_state, run, world


PLUNDER = Order("pillage-pirate", "A", Action.PLUNDER_WORLD, "P")


def situation_pillage():
    state = situation(ready=False)
    # La population et le stock de l'exemple R02 p. 28. Aucune flotte du Pirate n'est nécessaire.
    state = change(state, "P", population=30, cap=30, mp=6)
    return replace(state, profile=PIRATE_PLUNDER_PROFILE, fleets=tuple(f for f in state.fleets if f.owner != "A"))


class PiratePlunderTurnTests(unittest.TestCase):
    def test_r02_example_and_pillages_are_scored_at_the_worlds_rank(self):
        state = situation_pillage()
        for rank, award in enumerate((80, 50, 40, 30, 20, 20), 1):
            with self.subTest(rank=rank):
                site = record(state.worlds, "P")
                initial = (state if rank == 1 else replace(state, worlds=tuple(
                    PlunderedWorld(**vars(site), plunder_count=rank - 1, plunder_countdown=1)
                    if w.id == "P" else w for w in state.worlds
                )))
                result = run(PLUNDER, state=initial)
                phase = record(result.phase("16").worlds, "P")
                self.assertEqual((phase.population, phase.mp, phase.plunder_count, phase.plunder_countdown),
                                 (20, 6, rank, 4))
                self.assertEqual(world(result, "P").population, 20)
                self.assertIn(Event("16", "pillage_monde", "P", "A", amount=10), result.events)
                self.assertEqual(result.draws, ())
                self.assertEqual(result.score("A").delta, award)
                self.assertEqual(result.score("A").motives, (("flottes_possedees", 0), ("pillages", award)))

    def test_non_pirate_pillage_and_transfer_do_not_reset_world_rank_or_recovery(self):
        state = replace(situation(ready=False), profile=PIRATE_PLUNDER_PROFILE)
        ordinary = replace(PLUNDER, id="pillage-antiquaire", player="B", subject="N")
        taking = (MOVE, WAR, Order("paix-B", "B", Action.SET_PEACE, "FB"))
        repillage = replace(PLUNDER, subject="N")
        first = run(ordinary, state=state)
        self.assertEqual(first.score("B").delta, -40)
        self.assertEqual((world(first, "N").plunder_count, world(first, "N").plunder_countdown), (1, 4))
        state = next_state(state, first)
        result = run(*taking, repillage, state=state)
        self.assertEqual(result, run(*reversed((*taking, repillage)), state=state))
        self.assertEqual(record(result.outcomes, repillage.id).reason, "pillage_monde_en_recuperation")
        self.assertEqual((world(result, "N").owner, world(result, "N").plunder_count,
                          world(result, "N").plunder_countdown), ("A", 1, 3))
        for delay in (2, 1):
            state = next_state(state, result)
            result = run(repillage, state=state)
            self.assertEqual(world(result, "N").plunder_countdown, delay)
            self.assertNotIn("pillages", dict(result.score("A").motives))
        result = run(repillage, state=next_state(state, result))
        self.assertTrue(record(result.outcomes, repillage.id).applied)
        self.assertEqual((world(result, "N").plunder_count, world(result, "N").plunder_countdown), (2, 4))
        self.assertEqual(dict(result.score("A").motives)["pillages"], 50)

    def test_only_the_owner_after_capture_can_pillage_without_declarations(self):
        state = situation_pillage()
        trespass = replace(PLUNDER, subject="N")
        result = run(trespass, state=state)
        self.assertEqual(record(result.outcomes, trespass.id).reason, "pillage_monde_non_possede")
        self.assertNotIn("pillages", dict(result.score("A").motives))
        move_b = Order("arrivee-B", "B", Action.MOVE, "FB", "P")
        result = run(move_b, PLUNDER, state=state)
        self.assertEqual(world(result, "P").owner, "B")
        self.assertFalse(isinstance(world(result, "P"), PlunderedWorld))
        self.assertEqual(record(result.outcomes, PLUNDER.id).reason, "pillage_monde_non_possede")
        self.assertNotIn("pillages", dict(result.score("A").motives))

        state = replace(situation(ready=False), profile=PIRATE_PLUNDER_PROFILE)
        orders = (MOVE, WAR, Order("paix-B", "B", Action.SET_PEACE, "FB"), trespass)
        result = run(*orders, state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").plunder_count), ("A", 1))
        self.assertTrue(record(result.outcomes, trespass.id).applied)
        self.assertEqual(result.score("A").delta, 90)  # 80 premier pillage et deux flottes après piratage.

    def test_replay_resume_and_private_projection_use_the_same_score(self):
        state = situation_pillage()
        members = {f"compte-{who}": who for who in "ABC"}
        reports = tuple(report_seed(state, who) for who in "ABC")
        draft = preview(reports[0].knowledge, state.profile, (PLUNDER,))
        self.assertTrue(draft.review.accepted)
        self.assertEqual(draft.certain, ())
        self.assertEqual(draft.conditional[0].conditions,
                         ("possession_au_poids_16", "recuperation_apres_pillage_a_verifier"))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pillage-pirate.sqlite3"
            with DurableGame.create(path, members, reports, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as db:
                self.assertEqual(db.submit("compte-A", state.turn, (PLUNDER,)).receipt.order_count, 1)
                now = H
                db.close(state.turn)
                db.prepare_draws(state.turn, {})
                db.resolve(state.turn)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", state.turn)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(state.turn)
                owner = db.report("compte-A", state.turn)
                other = db.report("compte-B", state.turn)
                self.assertEqual(owner.score.delta, 80)
                self.assertEqual(record(owner.knowledge.worlds, "P").plunder_count, 1)
                self.assertNotIn("pillages", dict(other.score.motives))
                self.assertEqual(other.orders, ())
                self.assertNotIsInstance(record(other.knowledge.worlds, "P"), PlunderedWorldIntel)
                expected = db._read()[0]._publication._resolved[state.turn].result
                parent = capture_replay(db, state.turn)
            path.unlink()
        self.assertEqual(replay(parent), expected)
