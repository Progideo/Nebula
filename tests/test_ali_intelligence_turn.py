"""Oracles R02 § IV.3.6 p. 18 : ALI, rapports connus et contre-espionnage."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    ALI_INTELLIGENCE_PROFILE, MP_LOADING_RIGHTS_PROFILE, Action, Fleet, FrozenOrdersWithNames,
    InvalidTurn, ObservationResearchPlayer, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, KnownMilitaryTechnology, TotalFleet, WorldIntel, preview, project_report
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.turns import Mode
from nebula.web import create_app
from test_piracy_turn import report_seed
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK
from test_web import request


MEMBERS = {f"compte-{player}": player for player in "ABC"}
STATE = Snapshot(
    "ali-r02", 4, "renseignements", ALI_INTELLIGENCE_PROFILE, 20,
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
    return replace(state, players=tuple(replace(p, ali=level) for p, level in zip(state.players, (a, b, c))))


def seeds(state=STATE, known=None):
    known = {} if known is None else known
    return tuple(replace(report_seed(state, p.id),
                         known_names=PublishedNames(state.game, state.turn - 1, p.id, known.get(p.id, ())))
                 for p in state.players)


def resolve(state=STATE, orders=(), reports=None):
    reports = seeds(state) if reports is None else reports
    names = NamesFreeze.bind("a" * 64, tuple(r.known_names for r in reports),
                             MEMBERS.values(), game=state.game, turn=state.turn)
    return resolve_turn(state, FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, names), no_draw)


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
        state = replace(state, fleets=(replace(state.fleets[0], world="P"), *state.fleets[1:]))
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
        variant = replace(state, players=(state.players[0], b, state.players[2]),
                          fleets=(state.fleets[0], replace(state.fleets[1], cargo_mp=0), state.fleets[2]))
        first, second = (PublishedReport._from_candidate(views(resolve(s), seeds(s))[0]) for s in (state, variant))
        self.assertEqual(first, second)
        self.assertEqual(preview(first.knowledge, state.profile, (A_ALI,)),
                         preview(second.knowledge, state.profile, (A_ALI,)))

    def test_weight_three_research_carries_credits_and_checks_counter_intelligence_in_same_report(self):
        state = with_levels(1, 3)
        state = replace(state, players=(replace(state.players[0], ali_credit=4), *state.players[1:]))
        reports = seeds(state)
        a_research = replace(A_ALI, amount=21)
        result = resolve(state, (a_research, B_ALI), reports)
        self.assertEqual(result, resolve(state, (B_ALI, a_research), reports))
        a, b = result.players[:2]
        self.assertEqual((a.ali, a.ali_credit, b.ali, b.ali_credit), (6, 0, 4, 0))
        self.assertEqual((record(result.phase("3").worlds, "P").mp, record(result.phase("3").worlds, "N").mp), (14, 16))
        self.assertEqual(tuple((o.id, o.phase, o.applied) for o in result.outcomes),
                         ((A_ALI.id, "3", True), (B_ALI.id, "3", True)))
        a_view, b_view, _ = views(result, reports)
        self.assertEqual(a_view.known_military, (KnownMilitaryTechnology("B", 9, 7),))
        self.assertEqual(b_view.known_military, ())
        self.assertIn("credit_ali_en_resolution", preview(reports[0].knowledge, state.profile,
                      (a_research,)).conditional[0].conditions)
        previous = replace(STATE, profile=MP_LOADING_RIGHTS_PROFILE)
        old_report = views(resolve(previous), seeds(previous))[0]
        self.assertNotIn("known_military", _checkpoint._encode_extra(
            replace(seeds(previous)[0], known_names=old_report.known_names)))
        self.assertIn("credit_ali_et_portee_a_verifier", preview(seeds(previous)[0].knowledge, previous.profile,
                      (A_ALI,)).conditional[0].conditions)
        with self.assertRaisesRegex(UnsupportedScenario, "niveau_ali_hors_tranche"):
            resolve(previous, (A_ALI,))
        with self.assertRaisesRegex(InvalidTurn, "technologie_invalide"):
            resolve(with_levels(-1, 0))

    def test_private_publication_html_restore_and_replay(self):
        state = with_levels(0, 2)
        reports = seeds(state, {"C": ("A",)})
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ali.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as db:
                self.assertTrue(db.submit("compte-A", 4, (A_ALI,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertEqual(db.report("compte-A"), reports[0])
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                with self.assertRaises(PlayerAccessDenied):
                    db.authorize_exchange("compte-A", ("B",))
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                own = db.report("compte-A")
                self.assertEqual(own.known_military, (KnownMilitaryTechnology("B", 9, 7),))
                self.assertEqual(db.report("compte-B").known_military, (KnownMilitaryTechnology("A", 3),))
                self.assertEqual(db.report("compte-C").known_military, ())
                db.authorize_exchange("compte-A", ("B",))
                dossier = capture_replay(db, 4)
                official = db._read()[0]._publication._resolved[4].result
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 4), own)
                self.assertEqual(db.report("compte-A", 3), reports[0])
                app = create_app(db)
                a = request(app, "monde=N", account="compte-A")["body"]
                b = request(app, "monde=N", account="compte-B")["body"]
                c = request(app, account="compte-C")["body"]
                self.assertIn("B · Défense (DEF) 9 · Attaque (ATT) 7", a)
                self.assertIn("A · Défense (DEF) 3", b)
                self.assertNotIn("Attaque (ATT)", b)
                self.assertNotIn("Niveaux militaires connus", c)
                self.assertNotIn("13 MP en cargaison", a)
                self.assertNotIn("compte-B", a)
                self.assertNotIn("Niveaux militaires connus", request(app, "tour=3", account="compte-A")["body"])
                unknown = request(app, "tour=4", account="intrus")
                self.assertEqual(unknown["status"], "404 Not Found")
                self.assertNotIn("Attaque (ATT)", unknown["body"])
            path.unlink()
            self.assertEqual(replay(dossier), official)
            self.assertNotIn("known_military", dossier)
            self.assertNotIn("compte-A", dossier)

    def test_report_refuses_a_technology_record_for_an_unlisted_pseudonym(self):
        original = seeds(known={"A": ("B",)})[0]
        with self.assertRaisesRegex(ValueError, "renseignements_militaires_non_rattaches"):
            replace(original, known_military=(KnownMilitaryTechnology("C", 10, 11),))
