"""Ce que la technologie ALI cache à un adversaire dans son rapport (R02 § IV.3.6 p. 18)."""

from dataclasses import asdict, replace
import unittest

from nebula.partie.known_fleets import DetailedFleet, TotalFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.player_report import KnownMilitaryTechnology
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.state import Fleet, FrozenOrdersWithNames, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre
from tests.regles.test_piracy_turn import report_seed
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import no_draw


MEMBERS = {f"compte-{player}": player for player in "ABC"}
STATE = etat(
    "ali-r02", 4, "renseignements", COMPLETE_PROFILE, 20,
    (ObservationResearchPlayer("A", "empereur", 0, 3, 3, 1, att=4, defence=3),
     ObservationResearchPlayer("B", "antiquaire", 0, 0, 3, 1, att=7, defence=9),
     ObservationResearchPlayer("C", "empereur", 0, 0, 3, 1, att=11, defence=10)),
    (World("P", ("N",), (1, 2), "A", 35, 35, 35, 35, 0, 0),
     World("N", ("P", "H"), (2, 3), "B", 20, 20, 20, 20, 0, 0),
     World("H", ("N",), (3, 4), "C", 10, 10, 0, 0, 0, 0)),
    (Fleet("FA", "A", "N", 2, 0, 0, peaceful=True),
     Fleet("FB", "B", "N", 6, 18, 13, peaceful=True), Fleet("FC", "C", "H", 3, 0, 0, peaceful=True)),
    plunder_grants=(), mp_loading_grants=(),
)
A_ALI = Order("a-ali", "A", Action.RESEARCH_ALI, "P", amount=15)
B_ALI = Order("b-ali", "B", Action.RESEARCH_ALI, "N", amount=4)


def with_levels(a, b, c=0, *, state=STATE):
    return avec(state, players=tuple(replace(p, ali=level) for p, level in zip(state.players, (a, b, c))))


def seeds(state=STATE, known=None):
    known = {} if known is None else known
    return tuple(replace(report_seed(state, p.id),
                         known_names=PublishedNames(state.game, state.turn - 1, p.id, known.get(p.id, ())))
                 for p in state.players)


def resolve(state=STATE, orders=(), reports=None):
    reports = seeds(state) if reports is None else reports
    names = NamesFreeze.bind("a" * 64, tuple(r.known_names for r in reports),
                             MEMBERS.values(), game=state.game, turn=state.turn)
    return resoudre(state, FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, names), no_draw)


def views(result, reports):
    return tuple(project_report(result, r.knowledge, prior_names=r.known_names) for r in reports)


class AliIntelligenceTests(unittest.TestCase):
    def test_four_visibility_thresholds_and_no_details_for_a_radar_neighbour(self):
        for level, fleet, expected in (
            (0, TotalFleet("FB", "B", "N", 24), ()),
            (1, DetailedFleet("FB", "B", "N", 6, 18), ()),
            (2, DetailedFleet("FB", "B", "N", 6, 18), (KnownMilitaryTechnology("B", 9),)),
            (3, DetailedFleet("FB", "B", "N", 6, 18), (KnownMilitaryTechnology("B", 9, 7),)),
        ):
            with self.subTest(ali=level):
                state = with_levels(level, 0)
                reports = seeds(state)
                a, b, c = views(resolve(state, reports=reports), reports)
                self.assertEqual(a.foreign_fleets, (fleet,))
                self.assertEqual(a.known_names.names, ("B",))
                self.assertEqual(a.known_military, expected)
                self.assertEqual(b.known_military, ())
                self.assertEqual(c.known_military, ())
                self.assertEqual(a.knowledge.encounters, ("B",))
                self.assertEqual(record(a.knowledge.worlds, "H"), WorldIntel("H", coordinates=(3, 4)))
                self.assertNotIn("cargo_mp", asdict(a.foreign_fleets[0]))

    def test_known_pseudonym_remains_eligible_away_from_orbit_but_web_encounter_is_not_the_source(self):
        state = with_levels(3, 1)
        state = avec(state, fleets=(replace(state.fleets[0], world="P"), *state.fleets[1:]))
        a, b, c = seeds(state, {"A": ("B",)})
        edited_a = replace(a, knowledge=replace(a.knowledge, encounters=("C",)))
        reports = edited_a, b, c
        observed, _, _ = views(resolve(state, reports=reports), reports)
        self.assertEqual(observed.known_military, (KnownMilitaryTechnology("B", 9, 7),))
        self.assertEqual(observed.foreign_fleets, ())
        self.assertEqual(observed.knowledge.encounters, ("C",))
        self.assertEqual(record(observed.knowledge.worlds, "N"), WorldIntel("N", coordinates=(2, 3)))

    def test_counter_intelligence_only_masks_an_inferior_observer_and_not_composition(self):
        for levels, expected in (
            ((2, 3), (KnownMilitaryTechnology("B", 9),)),
            ((2, 4), ()),
            ((3, 4), ()),
            ((4, 4), (KnownMilitaryTechnology("B", 9, 7),)),
            ((4, 5), ()),
            ((5, 4), (KnownMilitaryTechnology("B", 9, 7),)),
        ):
            state = with_levels(*levels)
            reports = seeds(state)
            with self.subTest(levels=levels):
                actual, _, _ = views(resolve(state, reports=reports), reports)
                self.assertEqual(actual.known_military, expected)
                self.assertEqual(actual.foreign_fleets, (DetailedFleet("FB", "B", "N", 6, 18),))
                self.assertEqual(actual.known_names.names, ("B",))
                self.assertEqual(set(asdict(actual.known_military[0])) if expected else set(),
                                 {"player", "defence", "attack"} if expected else set())

        # Une valeur de combat masquée et une cargaison cachée ne changent ni
        # le rapport ni le contrôle du brouillon de l'observateur inférieur.
        state = with_levels(3, 4)
        b = replace(state.players[1], att=1, defence=12, ali=5, ali_credit=3)
        variant = avec(state, players=(state.players[0], b, state.players[2]),
                          fleets=(state.fleets[0], replace(state.fleets[1], cargo_mp=0), state.fleets[2]))
        first, second = (PublishedReport._from_candidate(views(resolve(s), seeds(s))[0]) for s in (state, variant))
        self.assertEqual(first, second)
        self.assertEqual(validate(first.knowledge, state.profile, (A_ALI,)),
                         validate(second.knowledge, state.profile, (A_ALI,)))


    def test_report_refuses_a_technology_record_for_an_unlisted_pseudonym(self):
        original = seeds(known={"A": ("B",)})[0]
        with self.assertRaisesRegex(ValueError, "renseignements_militaires_non_rattaches"):
            replace(original, known_military=(KnownMilitaryTechnology("C", 10, 11),))
