"""R02 III.1.5–6 et VII.4 : une mine neutre n'a pas de compteur ni d'extraction."""

from dataclasses import fields, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CONTESTED_PLUNDER_PROFILE, Event, Fleet, FrozenOrdersWithNames, MiningWorld, NEUTRAL_MINES_PROFILE, Order,
    PlunderedMiningWorld, PlunderedWorld, UnsupportedScenario, World, WORLD_GIFT_PROFILE, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import MiningWorldDetails, PlunderedWorldIntel, project_report
from nebula.local_pilot import open_next
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.turns import Mode
from test_piracy_turn import PLAYERS, report_seed, situation
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK
from parite_fuzz import before_p3


PLAYERS = tuple(replace(p, role="empereur") if p.id in ("A", "B") else p for p in PLAYERS)
BASE = situation(0, owner="A", players=PLAYERS)
MINE = MiningWorld(**{f.name: getattr(record(BASE.worlds, "N"), f.name) for f in fields(World)},
                   possession_turns=6)
MINE = replace(MINE, population=30, cap=40, mp=7, mining_capacity=4)
STATE = replace(BASE, profile=NEUTRAL_MINES_PROFILE, plunder_grants=(),
                worlds=tuple(MINE if w.id == "N" else w for w in BASE.worlds),
                fleets=(Fleet("FA", "A", "N", 0, 1, 0),
                        Fleet("FB", "B", "N", 0, 1, 0, peaceful=False),
                        Fleet("FC", "C", "N", 0, 1, 0, peaceful=False)))
PEACE = Order("paix", "C", Action.SET_PEACE, "FC")
MEMBERS = {f"compte-{player}": player for player in "ABC"}


def next_state(state, result):
    return replace(state, turn=state.turn + 1, worlds=result.final.worlds, fleets=result.final.fleets,
                   plunder_grants=result.plunder_grants)


def initial_reports(state=STATE):
    return tuple(replace(report_seed(state, p), known_names=PublishedNames(state.game, state.turn - 1, p, ()))
                 for p in "ABC")


def finish(state, orders, *, names_for_a=()):
    reports = tuple(replace(r.known_names, names=names_for_a) if r.knowledge.player == "A" else r.known_names
                    for r in initial_reports(state))
    binding = NamesFreeze.bind("0" * 64, reports, tuple(MEMBERS.values()), game=state.game, turn=state.turn)
    return resolve_turn(state, FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding), no_draw)


class MineNeutralisationTests(unittest.TestCase):
    def test_neutralisation_preserves_stock_and_acquired_capacity_without_owner_counter(self):
        first = finish(STATE, ())
        neutral = record(first.phase("capture").worlds, "N")
        self.assertIs(type(neutral), World)
        self.assertEqual((neutral.owner, neutral.population, neutral.mp, neutral.mining_capacity),
                         (None, 30, 7, 4))
        self.assertIn(Event("capture", "neutralisation_monde_dispute", "N", "A"), first.events)
        self.assertEqual(record(first.final.worlds, "N"), replace(neutral, active=0))
        self.assertFalse(any(e.subject == "N" and e.kind in ("croissance", "extraction_mp",
                                                           "augmentation_capacite_miniere") for e in first.events))
        self.assertEqual(dict(first.score("A").motives)["capacite_miniere"], 0)
        for p in initial_reports():
            intel = record(project_report(first, p.knowledge, prior_names=p.known_names).knowledge.worlds, "N")
            self.assertEqual((intel.details.owner, intel.details.mining_capacity), (None, 4))
            self.assertNotIsInstance(intel.details, MiningWorldDetails)
        for profile in (CONTESTED_PLUNDER_PROFILE, WORLD_GIFT_PROFILE):
            old = replace(STATE, profile=profile)
            with self.subTest(profile=profile.slice):
                with before_p3(profile), self.assertRaisesRegex(UnsupportedScenario,
                                                                "neutralisation_miniere_hors_tranche"):
                    finish(old, ())
                # NBL-D105 (lot P3) : là où la base refusait, la mine est neutralisée comme ici
                # (30 habitants, 7 MP, capacité 4, sans compteur ni extraction).
                fallback = finish(old, ())
                self.assertEqual((fallback.final.worlds, fallback.final.fleets, fallback.events),
                                 (first.final.worlds, first.final.fleets, first.events))

    def test_recapture_starts_d09_without_inheriting_the_old_mine_palier(self):
        first = finish(STATE, ())
        second_state = next_state(STATE, first)
        second = finish(second_state, (PEACE,))
        acquired = record(second.final.worlds, "N")
        self.assertEqual((acquired.owner, acquired.population, acquired.mp,
                          acquired.possession_turns, acquired.mining_capacity), ("B", 30, 7, 1, 4))
        third = finish(next_state(second_state, second), ())
        settled = record(third.final.worlds, "N")
        self.assertEqual((settled.population, settled.mp, settled.possession_turns, settled.mining_capacity),
                         (33, 11, 2, 4))
        self.assertIn(Event("mise_au_point", "extraction_mp", "N", "B", amount=4), third.events)

    def test_protections_prevent_neutralisation_and_tenure_can_reach_its_palier(self):
        protected = replace(MINE, vi=1)
        state = replace(STATE, worlds=tuple(protected if w.id == "N" else w for w in STATE.worlds))
        mine = record(finish(state, ()).final.worlds, "N")
        self.assertEqual((mine.owner, mine.possession_turns, mine.mining_capacity, mine.mp), ("A", 7, 5, 12))

    def test_a_former_owner_without_current_presence_learns_no_new_stock(self):
        separated = replace(STATE, fleets=tuple(replace(f, world="P") if f.id == "FA" else f for f in STATE.fleets))
        prior = initial_reports(separated)[0]
        different = replace(separated, worlds=tuple(replace(w, mp=37, mining_capacity=8) if w.id == "N" else w
                                                    for w in separated.worlds))
        before, after = (project_report(finish(s, ()), prior.knowledge, prior_names=prior.known_names)
                         for s in (separated, different))
        self.assertEqual(before, after)
        self.assertEqual(record(before.knowledge.worlds, "N"), record(prior.knowledge.worlds, "N"))

    def test_a_neutral_mine_cannot_be_given_by_its_former_owner(self):
        gift = Order("don", "A", Action.GIFT_WORLD, "N", "B")
        result = finish(STATE, (gift,), names_for_a=("B",))
        decision = record(result.outcomes, "don")
        self.assertEqual((decision.phase, decision.applied, decision.reason), ("17", False, "monde_non_possede"))
        self.assertIsNone(record(result.phase("17").worlds, "N").owner)
        self.assertEqual(record(result.final.worlds, "N").mp, 7)
        self.assertFalse(any(e.kind == "cadeau_monde" for e in result.events))

    def test_plunder_history_survives_neutralisation_and_reopening(self):
        previous = PlunderedMiningWorld(**{f.name: getattr(MINE, f.name) for f in fields(MiningWorld)},
                                        plunder_count=2, plunder_countdown=4)
        state = replace(STATE, worlds=tuple(previous if w.id == "N" else w for w in STATE.worlds))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "mine-neutre.sqlite3"
            with DurableGame.create(path, MEMBERS, initial_reports(state), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
            with DurableGame.reopen(path, clock=clock) as game:
                game.publish(4)
                seen = record(game.report("compte-A", 4).knowledge.worlds, "N")
                self.assertIs(type(seen), PlunderedWorldIntel)
                self.assertEqual((seen.plunder_count, seen.plunder_countdown), (2, 3))
                deadline = H + timedelta(hours=1)
                opened = open_next(game, 4, deadline, "reprise")
                self.assertIs(type(record(opened.worlds, "N")), PlunderedWorld)
                self.assertIsNotNone(game.submit("compte-C", 5, (PEACE,)).receipt)
                now = deadline
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                game.publish(5)
                neutral, acquired = (capture_replay(game, n) for n in (4, 5))
            path.unlink()
            self.assertEqual(replay(neutral), finish(state, ()))
            final = record(replay(acquired).final.worlds, "N")
            self.assertIs(type(final), PlunderedMiningWorld)
            self.assertEqual((final.owner, final.mp, final.possession_turns, final.plunder_count, final.plunder_countdown),
                             ("B", 7, 1, 2, 2))
