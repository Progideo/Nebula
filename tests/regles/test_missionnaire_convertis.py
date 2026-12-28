"""Les convertis d'un monde : croissance, émigration, points et capture (NBL-D45 à NBL-D47).

R02 § III.1.5 pp. 7–8 (population N / C, croissance), § IV.2 pp. 14–15 (« E x N »), § VI.4 p. 29 (points), § VI.4.2
p. 30 (une seule Foi, capture d'un monde entièrement converti avec ses protections), § VIII.1 p. 47 (étape « Capture
») ; NBL-D45, NBL-D46 et NBL-D47.
"""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.creation.first_turn import provision_pilot
from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import ConvertedWorldDetails, WorldDetails, WorldIntel
from nebula.partie.next_turn import next_snapshot
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode, TurnFlowError
from nebula.partie.turns import GameTurns
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event, following_snapshot
from nebula.regles.state import Converts, Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import etat, rapport, resoudre
from tests.partie.test_turns import H, REFEREE, TICK
from tests.regles.test_missionnaire_possession import DurableGame_reopen, dossier


def world(ident, links, owner=None, population=None, vp=0, vi=0):
    population = (10 if owner else 0) if population is None else population
    return World(ident, links, (1, 2), owner, population, 20, 10, 20, 0, vp, vi)


# M et J sont Missionnaires, E est Empereur. N est neutre.
WORLDS = (
    world("E0", ("M0", "M1", "N"), "E", vp=2, vi=1),
    world("J0", ("M1",), "J"),
    world("M0", ("E0", "M1", "N"), "M"),
    world("M1", ("E0", "J0", "M0"), "M"),
    world("N", ("E0", "M0")),
)
PLAYERS = (ObservationResearchPlayer("M", "missionnaire", 0, 1, 3, 1, 40), ObservationResearchPlayer("J", "missionnaire", 0, 1, 3, 1),
           ObservationResearchPlayer("E", "empereur", 0, 1, 3, 1, 7))
FLEETS = (Fleet("FE", "E", "E0", 2, 0, 0), Fleet("FJ", "J", "J0", 1, 0, 0), Fleet("FM", "M", "M0", 2, 0, 0))
# M0 est entièrement converti à la Foi de M ; E0 compte 7 convertis de M sur
# 10 ; M1, monde de M, abrite 8 convertis de J.
CONVERTS = (Converts("E0", "M", 7), Converts("M0", "M", 10), Converts("M1", "J", 8))
STATE = etat("convertis", 4, "c4", COMPLETE_PROFILE, 12, PLAYERS, WORLDS, FLEETS,
                 converts=CONVERTS)

E_ALL_N = Order("e-tous-n", "E", Action.EMIGRATE, "E0", "N", 3)
E_TO_M1 = Order("e-chez-m", "E", Action.EMIGRATE, "E0", "M1", 2)


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), fixed_draw)


def final(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def converts(result):
    return {c.world: (c.faith, c.count) for c in result.converts}


def motives(result, player):
    return dict(result.score(player).motives)


def with_converts(*entries, state=STATE):
    return replace(state, converts=tuple(sorted(entries, key=lambda c: c.world)))


def following(state, result, revision):
    return following_snapshot(state, result, revision)


def prior_view(player, state=STATE):
    """Rapport publié du tour précédent, cohérent avec l'instantané."""
    index = {c.world: c for c in state.converts or ()}
    fleets = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == player)
    seen = {w.id for w in state.worlds if w.owner == player} | {f.world for f in state.fleets if f.owner == player}
    intel = []
    for w in state.worlds:
        if w.id not in seen:
            continue
        details = (w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi)
        entry = index.get(w.id)
        observed = (ConvertedWorldDetails(*details, entry.count, entry.faith) if entry
                    else WorldDetails(*details))
        intel.append(WorldIntel(w.id, state.turn - 1, w.links,
                                w.coordinates if w.owner == player else None, observed))
    return Knowledge(state.game, player, state.turn - 1, 3, tuple(intel), fleets)


class ConvertsTurnTests(unittest.TestCase):

    def test_a_missionary_emptying_his_own_world_loses_it_to_the_other_faith(self):
        # M1, monde de M, abrite 8 convertis de J : ses 2 non-convertis partent.
        result = finish(Order("m-vide-m1", "M", Action.EMIGRATE, "M1", "M0", 2))
        self.assertEqual((final(result, "M1").owner, converts(result)["M1"]), ("J", ("J", 8)))
        self.assertIn(Event("capture", "capture_conversion", "M1", "J", "M"), result.events)
        self.assertEqual(motives(result, "J"), {"mondes_possedes": 10, "mondes_convertis": 20, "convertis": 0})

    def test_capture_report_lists_the_conversion_for_an_observer(self):
        result = finish(E_ALL_N)
        for player in ("E", "M"):
            with self.subTest(player=player):
                self.assertIn("E0", project_report(result, prior_view(player)).captures)
        self.assertNotIn("E0", project_report(result, prior_view("J")).captures)

    def test_replay_and_input_order_give_the_same_result(self):
        move = Order("m-va", "M", Action.MOVE, "FM", "N")
        self.assertEqual(finish(E_TO_M1, move), finish(move, E_TO_M1))
        self.assertEqual(finish(E_ALL_N), finish(E_ALL_N))


class ConvertsPublicationTests(unittest.TestCase):

    def test_hidden_converts_do_not_change_another_players_report(self):
        base = project_report(finish(), prior_view("J"))
        hidden = with_converts(Converts("E0", "M", 3), Converts("M0", "M", 10), Converts("M1", "J", 8))
        self.assertEqual(project_report(finish(state=hidden), prior_view("J", hidden)), base)


class ConvertsDepositTests(unittest.TestCase):
    def game(self, state=STATE, now=None):
        reports = tuple(rapport(prior_view(p, state)) for p in ("E", "J", "M"))
        members = {"compte-e": "E", "compte-j": "J", "compte-m": "M"}
        clock_now = [H - TICK if now is None else now]
        app = GameTurns(members, reports, clock=lambda: clock_now[0], mode=Mode.AUTOMATED)
        app.open(state, H)
        return app, clock_now

    def test_checkpoint_round_trip_and_next_turn_consistency(self):
        app, now = self.game()
        self.assertIsNotNone(app.submit("compte-e", 4, (E_ALL_N,)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, fixed_draw)
        result = app._publication._resolved[4].result
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result.converts, result.converts)
        details = {w.id: w.details for w in restored.report("compte-e", 4).knowledge.worlds}
        self.assertEqual((details["E0"].owner, details["E0"].converts, details["E0"].faith), ("M", 7, "M"))
        nxt = following(STATE, result, "c5")
        with self.assertRaisesRegex(TurnFlowError, "convertis_differents_du_resultat"):
            restored.open(replace(nxt, converts=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))

    def test_opening_requires_converts_consistent_with_reports(self):
        reports = tuple(rapport(prior_view(p, replace(STATE, converts=()))) for p in ("E", "J", "M"))
        app = GameTurns({"compte-e": "E", "compte-j": "J", "compte-m": "M"}, reports,
                        clock=lambda: H - TICK, mode=Mode.AUTOMATED)
        with self.assertRaisesRegex(TurnFlowError, "convertis_publies_differents_de_l_instantane"):
            app.open(STATE, H)


class ConvertsPilotTests(unittest.TestCase):
    def test_pilot_seeds_empty_converts_and_carries_them_to_turn_two(self):
        start = dossier()
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "convertis.sqlite3"
            with provision_pilot(path, start, COMPLETE_PROFILE, H, "p1",
                                 clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                self.assertEqual(dict(game.report("compte-a").score.motives),
                                 {"mondes_possedes": 5, "mondes_convertis": 0, "convertis": 0})
                self.assertNotIn("mondes_convertis", repr(asdict(game.report("compte-b"))))
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual(nxt.converts, ())
                self.assertEqual(nxt.profile, COMPLETE_PROFILE)
                game.open(nxt, H + timedelta(days=7))
            with DurableGame_reopen(path, clock) as game:
                self.assertEqual(game.player_turn("compte-a").number, 2)


if __name__ == "__main__":
    unittest.main()
