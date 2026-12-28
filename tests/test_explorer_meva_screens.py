"""T09z-d : indicateur public E et formulaire de mise en valeur.

R02 § VI.6.2 pp. 33–35 (indicateur « visible par tous », ordre
`F_f E x VC P`), NBL-D31, D35, D39 et la maquette MEVA validée.
"""

from dataclasses import astuple, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, EXPLORER_MEVA_PROFILE, Action,
)
from nebula.drafts import choices, meva_places, world_of
from nebula.exploration import ExplorationLedger
from nebula.knowledge import (
    BlackHoleIntel, Knowledge, MevaWorldDetails, OwnFleet, WorldDetails, WorldIntel, project_report,
)
from nebula.publication import PublishedReport
from test_explorer_meva_turn import GROWTH_W1, LEDGER, STATE, finish, meva
from test_turns import H, TICK


WARNING = "Au-delà de {} places, tous les VC engagés seront perdus (D35)."


def details_of(report, ident):
    return next(w for w in report.knowledge.worlds if w.id == ident).details


def plain(details):
    return WorldDetails(*astuple(details)[:8])


def prior(player, turn=3, worlds=()):
    fleets = {"A": ("FA",), "B": ("FB",), "C": ("FC",)}[player]
    return Knowledge(STATE.game, player, turn, 3, worlds, tuple(OwnFleet(f, "W1", 2, 0, 0) for f in fleets))


def report_of(result, player, worlds=()):
    return PublishedReport._from_candidate(project_report(result, prior(player, worlds=worlds)))


class MevaIndicatorProjectionTests(unittest.TestCase):
    def test_every_class_sees_the_raw_count_after_meva_and_observations(self):
        result = finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 19})
        # D31 : 2 MEVA puis la première observation de C, soit E = 3.
        self.assertEqual(dict(result.exploration.counts)["W1"], 3)
        for player in ("A", "B", "C"):
            with self.subTest(player=player):
                details = details_of(report_of(result, player), "W1")
                self.assertIs(type(details), MevaWorldDetails)
                self.assertEqual(details.meva_count, 3)
        # Les mondes de départ vus en détail portent aussi leur compteur.
        self.assertEqual(details_of(report_of(result, "B"), "B0").meva_count, 0)

    def test_other_profiles_keep_their_reports_and_nothing_else_leaks(self):
        old_state = replace(STATE, profile=EXPLORER_DISCOVERY_PROFILE,
                            exploration=ExplorationLedger(LEDGER.explorers, LEDGER.counts, LEDGER.starts))
        old = report_of(finish(state=old_state), "B")
        self.assertTrue(all(type(w.details) is WorldDetails for w in old.knowledge.worlds if w.details))
        self.assertNotIn("meva_count", json.dumps(old, default=_checkpoint._encode_extra))
        # À ordres égaux, seule la forme des détails change pour un joueur non Explorateur.
        new = report_of(finish(), "B")
        stripped = replace(new.knowledge, worlds=tuple(
            replace(w, details=plain(w.details)) if w.details else w for w in new.knowledge.worlds))
        self.assertEqual(stripped, old.knowledge)
        self.assertEqual(new.score, old.score)
        # Le registre privé ne sort que par le compteur des mondes décrits.
        payload = json.dumps(report_of(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 0}), "C"),
                             default=_checkpoint._encode_extra)
        for private in ("growth", "localized", "observed", "starts", "initial_owner", "pe"):
            self.assertNotIn(f'"{private}"', payload)

    def test_checkpoint_round_trip_and_old_payloads(self):
        report = report_of(finish(meva("m", "A", "FA", 2), draws={GROWTH_W1: 0}), "A")
        payload = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        decoded = _checkpoint._decode(PublishedReport, payload)
        self.assertEqual(decoded, report)
        self.assertIs(type(details_of(decoded, "W1")), MevaWorldDetails)
        old = WorldIntel("W1", 3, ("A0",), None, WorldDetails(None, 10, 10, 0, 0, 0, 0, 0))
        again = _checkpoint._decode(WorldIntel, json.loads(json.dumps(old, default=_checkpoint._encode_extra)))
        self.assertIs(type(again.details), WorldDetails)
        bad = json.loads(json.dumps(report, default=_checkpoint._encode_extra))
        next(w for w in bad["knowledge"]["worlds"] if w["id"] == "W1")["details"]["meva_count"] = -1
        with self.assertRaises(ValueError):
            _checkpoint._decode(PublishedReport, bad)
        for value in (-1, True, "3"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "indicateur_meva_invalide"):
                MevaWorldDetails(None, 1, 1, 0, 0, 0, 0, 0, value)


def view(count=3, *, seen=3, vc=3, extra=()):
    w1 = WorldIntel("W1", seen, ("A0", "H"), None, MevaWorldDetails(None, 10, 10, 0, 0, 0, 0, 0, count))
    return Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0"), BlackHoleIntel("H", 3), w1),
                     (OwnFleet("FA", "W1", vc, 1, 0), OwnFleet("FV", "W1", 0, 2, 0), *extra))


class MevaChoiceTests(unittest.TestCase):
    def test_offered_only_to_explorer_own_fleets_with_vc_in_the_meva_profile(self):
        offered = [c for c in choices(view(), "W1", EXPLORER_MEVA_PROFILE, own_role="explorateur")
                   if c.action is Action.MEVA]
        self.assertEqual([(c.subject, c.targets) for c in offered], [("FA", ("P",))])
        for profile, role in ((EXPLORER_MEVA_PROFILE, "empereur"), (EXPLORER_MEVA_PROFILE, None),
                              (EXPLORER_DISCOVERY_PROFILE, "explorateur")):
            with self.subTest(profile=profile, role=role):
                self.assertFalse([c for c in choices(view(), "W1", profile, own_role=role) if c.action is Action.MEVA])
        hole = view(extra=(OwnFleet("FH", "H", 2, 0, 0),))
        self.assertFalse([c for c in choices(hole, "H", EXPLORER_MEVA_PROFILE, own_role="explorateur")
                          if c.action is Action.MEVA])
        self.assertEqual(world_of(view(), meva("m", "A", "FA", 1)), "W1")

    def test_places_come_only_from_the_fresh_indicator(self):
        self.assertEqual(meva_places(view(3), "W1"), 5)
        self.assertEqual(meva_places(view(10), "W1"), 0)
        self.assertIsNone(meva_places(view(3, seen=2), "W1"))
        self.assertIsNone(meva_places(view(), "A0"))

    def test_warning_wording_without_place(self):
        from nebula._draft_html import meva_warning
        self.assertEqual(meva_warning(0), "Aucune place ne reste : tous les VC engagés seront perdus (D35).")
        self.assertEqual(meva_warning(1), "Au-delà de 1 place, tous les VC engagés seront perdus (D35).")


A, B = "compte-A", "compte-B"


class MevaTurnZeroTests(unittest.TestCase):
    def test_pilot_publishes_e_zero_on_detailed_worlds_only_in_the_meva_profile(self):
        from nebula.local_pilot import provision_pilot
        from test_explorer_turn_zero import dossier
        from test_turns import REFEREE

        _, start = dossier()
        with TemporaryDirectory() as folder:
            for profile, kind in ((EXPLORER_MEVA_PROFILE, MevaWorldDetails), (EXPLORER_DISCOVERY_PROFILE, WorldDetails)):
                game = provision_pilot(Path(folder) / f"{kind.__name__}.sqlite3", start, profile, H, "z1",
                                       clock=lambda: H - TICK, referee=REFEREE)
                with game, self.subTest(profile=profile):
                    report = game.report("compte-b")
                    detailed = [w.details for w in report.knowledge.worlds if w.details is not None]
                    self.assertTrue(detailed)
                    self.assertTrue(all(type(d) is kind for d in detailed))
                    if kind is MevaWorldDetails:
                        self.assertEqual({d.meva_count for d in detailed}, {0})


if __name__ == "__main__":
    unittest.main()
