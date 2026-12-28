"""Une mine disputée devient neutre, sans compteur ni extraction (R02 § III.1.5, III.1.6 et VII.4)."""

from dataclasses import fields, replace
import unittest

from nebula.partie.known_worlds import MiningWorldDetails
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.result import Event
from nebula.regles.state import Fleet, FrozenOrdersWithNames, MiningWorld, World
from tests.aides.parties import avec, resoudre
from tests.regles.test_piracy_turn import PLAYERS, report_seed, situation
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import no_draw


PLAYERS = tuple(replace(p, role="empereur") if p.id in ("A", "B") else p for p in PLAYERS)
BASE = situation(0, owner="A", players=PLAYERS)
MINE = MiningWorld(**{f.name: getattr(record(BASE.worlds, "N"), f.name) for f in fields(World)},
                   possession_turns=6)
MINE = replace(MINE, population=30, cap=40, mp=7, mining_capacity=4)
STATE = avec(BASE, profile=COMPLETE_PROFILE, plunder_grants=(),
                worlds=tuple(MINE if w.id == "N" else w for w in BASE.worlds),
                fleets=(Fleet("FA", "A", "N", 0, 1, 0),
                        Fleet("FB", "B", "N", 0, 1, 0, peaceful=False),
                        Fleet("FC", "C", "N", 0, 1, 0, peaceful=False)))
MEMBERS = {f"compte-{player}": player for player in "ABC"}


def next_state(state, result):
    return avec(state, turn=state.turn + 1, worlds=result.final.worlds, fleets=result.final.fleets,
                   plunder_grants=result.plunder_grants)


def initial_reports(state=STATE):
    return tuple(replace(report_seed(state, p), known_names=PublishedNames(state.game, state.turn - 1, p, ()))
                 for p in "ABC")


def finish(state, orders, *, names_for_a=()):
    reports = tuple(replace(r.known_names, names=names_for_a) if r.knowledge.player == "A" else r.known_names
                    for r in initial_reports(state))
    binding = NamesFreeze.bind("0" * 64, reports, tuple(MEMBERS.values()), game=state.game, turn=state.turn)
    return resoudre(state, FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding), no_draw)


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
        for profile in (COMPLETE_PROFILE, COMPLETE_PROFILE):
            old = replace(STATE, profile=profile)
            with self.subTest(profile=profile.slice):
                # Là où la base refusait, la mine est neutralisée comme ici (30 habitants, 7 MP, capacité 4, sans
                # compteur ni extraction) (NBL-D105).
                fallback = finish(old, ())
                self.assertEqual((fallback.final.worlds, fallback.final.fleets, fallback.events),
                                 (first.final.worlds, first.final.fleets, first.events))

    def test_protections_prevent_neutralisation_and_tenure_can_reach_its_palier(self):
        protected = replace(MINE, vi=1)
        state = avec(STATE, worlds=tuple(protected if w.id == "N" else w for w in STATE.worlds))
        mine = record(finish(state, ()).final.worlds, "N")
        self.assertEqual((mine.owner, mine.possession_turns, mine.mining_capacity, mine.mp), ("A", 7, 5, 12))

    def test_a_former_owner_without_current_presence_learns_no_new_stock(self):
        separated = avec(STATE, fleets=tuple(replace(f, world="P") if f.id == "FA" else f for f in STATE.fleets))
        prior = initial_reports(separated)[0]
        different = avec(separated, worlds=tuple(replace(w, mp=37, mining_capacity=8) if w.id == "N" else w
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
