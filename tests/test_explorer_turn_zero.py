"""D33 : amorce du tour zéro de l'Explorateur par le lanceur, sans point ni compteur."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, ROUTE_PROFILE, Action, FrozenOrders, Order, Player, UnsupportedScenario, World,
    resolve_turn,
)
from nebula.exploration import ExplorerLedgerEntry, StartPotential, seed_exploration_ledger
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.knowledge import BlackHoleIntel, Knowledge, WorldIntel
from nebula.publication import PublishedReport
from nebula.local_pilot import provision_pilot
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from test_turns import H, REFEREE, TICK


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
        self.game = provision_pilot(Path(folder.name) / "zero.sqlite3", self.start, EXPLORER_DISCOVERY_PROFILE,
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

    def test_staying_home_on_turn_one_scores_nothing_and_credits_every_start(self):
        result = resolve_turn(self.initial, FrozenOrders(self.initial.game, 1, self.initial.revision, ()), no_draw)
        for player in ("A", "C"):
            self.assertEqual(dict(result.score(player).motives),
                             {"localisations": 0, "observations": 0, "potentiel_exploration": 0})
        # D33 : premier crédit de 100 au tour 1, sans visite admissible.
        self.assertEqual({s.pe for s in result.exploration.starts}, {100})
        self.assertTrue(all(count == 0 for _, count in result.exploration.counts))

    def test_first_move_scores_the_new_world_and_its_unseen_neighbours(self):
        home = self.homes["A"]
        worlds = {w.id: w for w in self.start.worlds}
        target = next(n for n in sorted(worlds[home].links) if worlds[n].kind == "ordinaire")
        fleet = next(f.id for f in self.initial.fleets if f.owner == "A")
        order = Order("a-premier-pas", "A", Action.MOVE, fleet, target)
        result = resolve_turn(self.initial, FrozenOrders(self.initial.game, 1, self.initial.revision, (order,)),
                              no_draw)
        known = set(self.report_ids("A"))
        unseen = set(worlds[target].links) - known
        self.assertEqual(dict(result.score("A").motives)["localisations"], 20 * len(unseen))
        self.assertEqual(dict(result.score("A").motives)["observations"], 40)
        self.assertEqual(dict(result.exploration.counts)[target], 1)

    def test_start_without_fleet_is_still_observed(self):
        # D33 : le départ ne rapporte jamais d'observation, même si les flottes de départ sont vides.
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
        players = (Player("A", "explorateur", 0, 1, 3, 1),)
        report = PublishedReport(Knowledge("synthese", "A", 0, 3, (
            WorldIntel("D", 0, ("H", "N")), BlackHoleIntel("H", 0), WorldIntel("N")), ()))
        ledger = seed_exploration_ledger(players, worlds, (), (report,))
        self.assertEqual(ledger.explorers, (ExplorerLedgerEntry("A", ("D", "H", "N"), ("D",)),))
        self.assertEqual(ledger.counts, (("D", 0), ("N", 0)))
        self.assertEqual(ledger.starts, (StartPotential("D", "A", 0),))

    def test_seed_is_only_built_for_the_explorer_profile(self):
        # Hors de ce profil, aucun registre n'est amorcé et la classe reste refusée.
        with TemporaryDirectory() as tmp, self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            provision_pilot(Path(tmp) / "route.sqlite3", self.start, ROUTE_PROFILE, H, "r1",
                            clock=lambda: self.now, referee=REFEREE)
        with self.assertRaisesRegex(ValueError, "rapports_du_tour_zero_invalides"):
            seed_exploration_ledger(self.start.players, self.start.worlds, self.start.fleets, self.start.reports[:1])


if __name__ == "__main__":
    unittest.main()
