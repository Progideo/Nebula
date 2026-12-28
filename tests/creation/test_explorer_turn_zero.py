"""Au tour zéro, l'Explorateur n'a encore ni point ni compteur d'exploration (NBL-D33)."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.creation.first_turn import provision_pilot
from nebula.creation.galaxy import GalaxySpec
from nebula.creation.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_worlds import BlackHoleIntel, WorldIntel
from nebula.regles.exploration import ExplorerLedgerEntry, StartPotential, seed_exploration_ledger
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import ObservationResearchPlayer, World
from tests.aides.galaxie_simple import generate_galaxy
from tests.aides.parties import rapport
from tests.partie.test_turns import H, REFEREE, TICK


NAMES = ("A", "B", "C")
ROLES = {"A": "explorateur", "B": "empereur", "C": "explorateur"}


def dossier(fleet_vc=1):
    draft = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
    entries = tuple(ChosenEntry("compte-" + name.lower(), (EntryChoice(ROLES[name], name, value),), 0)
                    for name, value in zip(NAMES, (11, 12, 13)))
    settings = StartSettings("explorateurs", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                             initial_rad=1, fleet_vc=fleet_vc)
    return draft, freeze_start(draft, settings, entries, tuple(zip(NAMES, draft.starts)))


def no_draw(key, bound):
    raise AssertionError((key, bound))


class ExplorerTurnZeroTests(unittest.TestCase):
    def setUp(self):
        self.draft, self.start = dossier()
        self.homes = dict(zip(NAMES, self.draft.starts))
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = H - TICK
        self.game = provision_pilot(Path(folder.name) / "zero.sqlite3", self.start, COMPLETE_PROFILE,
                                    H, "e1", clock=lambda: self.now, referee=REFEREE)
        self.addCleanup(self.game.__exit__, None, None, None)
        self.initial = self.game._read()[0]._turn(1).initial

    def report_ids(self, player):
        report = next(r for r in self.start.reports if r.knowledge.player == player)
        return tuple(sorted(item.id for item in report.knowledge.worlds))

    def test_seed_memorises_the_turn_zero_report_without_points_or_counters(self):
        ledger = self.initial.exploration
        self.assertEqual(ledger.explorers, tuple(
            ExplorerLedgerEntry(player, self.report_ids(player), (self.homes[player],)) for player in ("A", "C")))
        self.assertTrue(all(count == 0 for _, count in ledger.counts))
        self.assertEqual(len(ledger.counts), sum(w.kind == "ordinaire" for w in self.start.worlds))
        self.assertEqual(ledger.starts, tuple(sorted(
            (StartPotential(home, player, 0) for player, home in self.homes.items()), key=lambda s: s.world)))
        self.assertTrue(all(score == 0 for score in (p.score for p in self.initial.players)))


    def test_start_without_fleet_is_still_observed(self):
        # Le départ ne rapporte jamais d'observation, même si les flottes de départ sont vides (NBL-D33).
        _, start = dossier(fleet_vc=0)
        self.assertTrue(all(not (f.vc or f.vt) for f in start.fleets))
        ledger = seed_exploration_ledger(start.players, start.worlds, start.fleets, start.reports)
        self.assertEqual({e.player: e.observed for e in ledger.explorers},
                         {player: (self.homes[player],) for player in ("A", "C")})

    def test_neighbour_black_hole_on_the_turn_zero_report_is_localised(self):
        # Fixture minimale : le départ D de A a pour voisins un trou noir H et un monde N.
        worlds = (World("D", ("H", "N"), (0, 0), "A", 20, 20, 3, 9, 0, 0),
                  World("H", ("D",), (1, 0), None, 0, 0, 0, 0, 0, 0, kind="trou_noir"),
                  World("N", ("D",), (0, 1), None, 0, 0, 0, 0, 0, 0))
        players = (ObservationResearchPlayer("A", "explorateur", 0, 1, 3, 1),)
        report = rapport(Knowledge("synthese", "A", 0, 3, (
            WorldIntel("D", 0, ("H", "N")), BlackHoleIntel("H", 0), WorldIntel("N")), ()))
        ledger = seed_exploration_ledger(players, worlds, (), (report,))
        self.assertEqual(ledger.explorers, (ExplorerLedgerEntry("A", ("D", "H", "N"), ("D",)),))
        self.assertEqual(ledger.counts, (("D", 0), ("N", 0)))
        self.assertEqual(ledger.starts, (StartPotential("D", "A", 0),))


if __name__ == "__main__":
    unittest.main()
