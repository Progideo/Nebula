"""Écran de jeu unique, carnet privé, trajets, suggestions, fichiers importés et messages anonymes (NBL-D370 à
NBL-D375)."""

from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from html import unescape
from io import BytesIO
from pathlib import Path
from random import Random
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from nebula.creation.galaxy import GalaxySpec
from nebula.creation.treasure_setup import place_treasures
from nebula.ecrans import board_map
from nebula.ecrans.board_header import sending
from nebula.ecrans.board_paths import Danger, best_path, dangers, distances
from nebula.ecrans.board_place import between
from nebula.ecrans.draft_list import unsent_notice
from nebula.ecrans.faith_odds import needed, outcomes
from nebula.ecrans.fleet_panels import fleet_notice
from nebula.ecrans.map_page import can_place
from nebula.ecrans.map_places import arranged, noted
from nebula.ecrans.page_shell import BOARD_STYLE, POLICY, SCRIPT, _digest
from nebula.ecrans.player_map import connections
from nebula.ecrans.sheets import Sheet, merged, on_map, received_list, sheet_of
from nebula.ecrans.suggestions import suggest
from nebula.partie.annexes import AnnexError, Annexes, PlayerNote, SheetRow, WorldNote
from nebula.partie.durable_drafts import DurableDraftStore
from nebula.partie.forecast import ForecastUnavailable
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnPosturedFleet
from nebula.partie.known_worlds import BlackHoleIntel, BombedWorldIntel, WorldDetails, WorldIntel
from nebula.partie.nbt import NbtError, clean, decode, parse
from nebula.partie.order_review.review import validate
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.send_checks import Reminder
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.research import CLASSES
from nebula.site.backups import back_up
from nebula.site.game_folder import Settings, advance, build_site, create_game, entry_link
from nebula.site.game_source import GameSource
from tests.aides.connexion import chosen
from tests.aides.galaxie_simple import generate_galaxy

NOW = datetime(2027, 1, 5, 20, tzinfo=timezone.utc)
FIRST = NOW + timedelta(days=5)
NAMES = ["Ariane", "Bellatrix", "Cassiopée", "Deneb", "Éridan", "Fomalhaut", "Gemma"]
PLAYERS = tuple({"courriel": f"j{i}@exemple.test", "pseudonyme": name, "classe": role}
                for i, (name, role) in enumerate(zip(NAMES, sorted(CLASSES))))
SAMPLE = Path(__file__).parents[1] / "donnees" / "essai.nbt"


def world(ident, seen=None, links=(), details=None, coordinates=None):
    return WorldIntel(ident, seen, tuple(links), coordinates, details)


def held(owner, population=10, industries=5, mp=5, vp=0, vi=0):
    return WorldDetails(owner, population, 50, industries, mp, 0, vp, vi)


class PathTests(unittest.TestCase):
    """Deux chemins de A à D : A-B-D, court, par un monde défendu ; A-C-E-D, long, sans rien."""

    def setUp(self):
        self.graph = {"A": ("B", "C"), "B": ("A", "D"), "C": ("A", "E"), "E": ("C", "D"), "D": ("B", "E"), "F": ()}
        self.risks = {name: Danger(0) for name in self.graph} | {"B": Danger(2)}

    def test_le_plus_court_et_le_plus_sur(self):
        path = lambda limit, safest: best_path(self.graph, "A", "D", limit, self.risks, safest=safest)
        self.assertEqual(path(3, False), ("B", "D"))
        self.assertEqual(path(3, True), ("C", "E", "D"))
        self.assertEqual(path(2, True), ("B", "D"))  # Le détour ne tient plus dans le DEP.
        self.assertIsNone(path(1, True))
        self.assertIsNone(best_path(self.graph, "A", "F", 9, self.risks, safest=False))

    def test_distances_bornees(self):
        self.assertEqual(distances(self.graph, "A", 1), {"B": 1, "C": 1})
        self.assertEqual(distances(self.graph, "A", 5), {"B": 1, "C": 1, "D": 2, "E": 2})

    def test_dangers_selon_rapport_et_confiance(self):
        view = Knowledge("p", "moi", 4, 3, (
            world("1", 4, (), held("moi", vp=9)), world("2", 4, (), held("lui", vp=3)), world("3", 4, (), held(None)),
            world("4", 2, (), held(None)), world("5"), BlackHoleIntel("6", 3)), (), ())
        fleets = (DetailedFleet("9", None, "3", 1, 0), DetailedFleet("8", "lui", "1", 0, 0))
        levels = lambda notes: {w: d.level for w, d in dangers(view, fleets, notes).items()}
        self.assertEqual(levels({}), {"1": 0, "2": 2, "3": 2, "4": 1, "5": 1, "6": 4})
        self.assertEqual(levels({"lui": PlayerNote(trust="allie")})["2"], 0)
        self.assertEqual(levels({"lui": PlayerNote(trust="hostile")})["2"], 3)


class MapTests(unittest.TestCase):
    def test_le_tore_est_coupe_dans_le_vide(self):
        worlds = (world("1", 1, ("2", "3"), None, (0, 0)), world("2", 1, ("1",), None, (11, 0)), world("3", 1, ("1",), None, (1, 1)))
        edges = (("1", "2"), ("1", "3"))
        moved, cut = board_map.unrolled(worlds, edges)
        self.assertEqual({w.id: w.coordinates for w in moved}, {"2": (0, 0), "1": (1, 0), "3": (2, 1)})
        # Une case choisie avant suit le même décalage.
        self.assertEqual(board_map.aligned(moved, {"4": WorldNote(x=10, y=0)}, cut)["4"].x, 11)
        self.assertEqual(board_map.unrolled(worlds[::2], edges[1:])[0], worlds[::2])

    def test_coordonnees_puis_note_puis_voisin(self):
        worlds = (world("1", 1, ("2", "3"), None, (2, 2)), world("2"), world("3"))
        cells = board_map.cells(worlds, (("1", "2"), ("1", "3")), {"3": WorldNote(x=7, y=7), "1": WorldNote(x=0, y=0)})
        self.assertEqual((cells["1"], cells["3"]), ((2, 2), (7, 7)))
        self.assertLessEqual(max(abs(a - b) for a, b in zip(cells["2"], cells["1"])), 1)
        self.assertEqual(len(set(cells.values())), 3)

    def test_la_place_choisie_suit_les_coordonnees_publiees(self):
        """Un plan dessiné par le joueur se recale d'un bloc quand un rapport publie enfin des coordonnées."""
        plain = (world("1", 1, ("2", "3")), world("2"), world("3"))
        notes = {"1": WorldNote(x=0, y=0), "2": WorldNote(x=1, y=0), "3": WorldNote(x=0, y=1)}
        self.assertEqual(board_map.layout(plain, notes).grid, {"1": (0, 0), "2": (1, 0), "3": (0, 1)})
        known = (world("1", 1, ("2", "3"), None, (5, 7)), *plain[1:])
        self.assertEqual(board_map.layout(known, notes).grid, {"1": (5, 7), "2": (6, 7), "3": (5, 8)})

    def test_poser_un_monde_ne_deplace_rien_d_autre(self):
        """Tore coupé, mondes placés automatiquement au bord : après la pose, chaque autre case reste où elle était."""
        for seed in range(40):
            dice = Random(seed)
            spots = dice.sample([(x, y) for x in range(9) for y in range(7)], 12)
            ids = [str(n) for n in range(1, 17)]
            links = {i: set() for i in ids}
            for one, other in [("1", "2"), *(dice.sample(ids, 2) for _ in range(22))]:
                links[one].add(other), links[other].add(one)
            spots[:2] = (0, 9), (11, 9)  # Deux mondes reliés par le bord.
            worlds = tuple(world(i, 1, sorted(links[i]), None, spots[n] if n < 12 else None) for n, i in enumerate(ids))
            before = board_map.layout(worlds, {})
            for cell in before.free("16"):
                spot = before.noted(cell)
                notes = {i: WorldNote(x=x, y=y) for i, (x, y) in ((i, before.noted(c)) for i, c in before.grid.items())}
                after = board_map.layout(worlds, notes | {"16": WorldNote(x=spot[0], y=spot[1])})
                self.assertEqual(after.grid, before.grid | {"16": cell}, (seed, cell))

    def test_coordonnees_lues_sur_un_tore_coupe(self):
        """Le joueur lit et entre les coordonnées du rapport, où que la carte soit coupée."""
        spots = {"1": (0, 0), "2": (11, 0), "3": (9, 1), "4": (2, 1), "5": None}
        links = {"1": "25", "2": "13", "3": "2", "4": "", "5": "1"}
        plan = board_map.layout(tuple(world(i, 1, tuple(links[i]), None, spot) for i, spot in spots.items()), {})
        self.assertNotEqual(plan.cut[0], (0, 0))
        for ident, spot in spots.items():
            if spot is not None:
                self.assertEqual(plan.named(plan.grid[ident]), spot)
                self.assertIsNone(plan.find("5", spot))
        for column in (x for x in range(12) if x not in (0, 11)):
            self.assertEqual(plan.named(plan.find("5", (column, 0))), (column, 0))
        for cell in plan.free("5"):
            self.assertEqual(plan.find("5", plan.noted(cell)), cell)

    def test_coordonnees_toutes_distinctes_sur_un_tore(self):
        for seed in range(200):
            dice = Random(seed)
            size = dice.choice((4, 5, 7))
            spots = dice.sample([(x, y) for x in range(size) for y in range(size) if (x, y) not in ((0, 0), (size - 1, size - 1))], 4)
            spots = [(0, 0), (size - 1, size - 1), *spots, *[None] * dice.choice((3, 6, size * size - 6))]
            ids = [str(n) for n in range(1, len(spots) + 1)]
            links = {i: set() for i in ids}
            for one, other in [("1", "2"), *(dice.sample(ids[6:], 2) for _ in range(3)), *((i, dice.choice(ids[:6])) for i in ids[6::2])]:
                links[one].add(other), links[other].add(one)
            plan = board_map.layout(tuple(world(i, 1, sorted(links[i]), None, spots[n]) for n, i in enumerate(ids)), {})
            named = {i: plan.named(cell) for i, cell in plan.grid.items()}
            self.assertEqual(len(set(named.values())), len(ids), seed)
            for ident in ids[6:]:
                self.assertEqual(plan.named(plan.find(ident, named[ident])), named[ident])

    def test_placement_automatique_sur_des_cartes_tirees_au_sort(self):
        """Aucun monde publié ne bouge et la proposition se garde telle quelle. Sans défaut dès que la taille de la carte est connue."""
        sized = 0
        for seed in range(5):
            dice, galaxy = Random(seed), generate_galaxy(GalaxySpec(12, 12, 45, 3, 1), seed)
            worlds = tuple(world(w.id, 1, w.links, None, w.position if dice.random() < (.8 if seed % 2 else .4) else None) for w in galaxy.worlds)
            found = board_map.propose(worlds, {})
            if not seed:
                self.assertEqual(found, board_map.propose(worlds, {}))
            scene = board_map.Scene(Knowledge("p", "moi", 1, 3, worlds, (), ()))
            before, notes = board_map.layout(worlds, {}), arranged(scene, found.places)
            plan = board_map.layout(worlds, notes)
            for w in worlds:
                self.assertEqual(plan.grid[w.id], before.grid[w.id] if w.coordinates else plan.drawn(found.places[w.id]), (seed, w.id))
            self.assertEqual(len({plan.named(cell) for cell in plan.grid.values()}), len(worlds))
            crossed = []
            for one, other in connections(worlds):  # Contrôle indépendant du calcul, liaison par liaison.
                step = [(b - a + n // 2) % n - n // 2 if n else b - a
                        for a, b, (_, n) in zip(plan.grid[one], plan.grid[other], plan.cut)]
                known = {w.id for w in worlds if w.coordinates}
                if {one, other} <= known:
                    continue
                length = max(map(abs, step))
                sides = [plan.named([a + d * n / length for a, d in zip(plan.grid[one], step)]) for n in range(1, length)]
                if len({abs(d) for d in step} - {0}) > 1 or any(spot in map(plan.named, plan.grid.values()) for spot in sides):
                    crossed.append((one, other))
            self.assertEqual(sorted(crossed), sorted(found.faults), seed)
            self.assertLessEqual(len(crossed), 0 if found.sized else 4, seed)
            sized += found.sized
        self.assertGreater(sized, 0)

    def test_placement_automatique_jamais_moins_bon(self):
        """Une carte déjà parfaite ne change pas ; une demi-longueur de tore se lit pareil dans les deux sens."""
        galaxy = generate_galaxy(GalaxySpec(12, 12, 45, 3, 1), 1)
        worlds = tuple(world(w.id, 1, w.links, None, w.position if n % 5 else None) for n, w in enumerate(galaxy.worlds))
        notes = {w.id: WorldNote(x=w.position[0], y=w.position[1]) for w in galaxy.worlds}
        found = board_map.propose(worlds, notes)
        self.assertEqual((found.sized, found.moved, dict(found.faults)), (True, 0, {}))
        for a, b in (((0, 0), (0, 2)), ((1, 3), (1, 1)), ((3, 0), (1, 2))):
            self.assertEqual(sorted(between(a, b, (4, 4))), sorted(between(b, a, (4, 4))))

    def test_amorces_de_bord_dans_la_bonne_direction(self):
        """Largeur 12 connue, hauteur inconnue : l'amorce part à gauche et vers le bas, comme le chemin le plus court."""
        worlds = (world("1", 1, ("2",), None, (0, 0)), world("2", 1, ("1",), None, (11, 0)),
                  world("5", 1, (), None, (5, 0)), world("3", 1, ("4",), None, None), world("4", 1, ("3",), None, None))
        notes = {"3": WorldNote(x=0, y=1), "4": WorldNote(x=9, y=4)}
        scene = board_map.Scene(Knowledge("p", "moi", 1, 3, worlds, (), ()), notes=notes)
        self.assertEqual(board_map.layout(worlds, notes).cut[1], (0, 0))
        page = board_map.render_map(scene, lambda w: "#")
        stubs = [tuple(map(float, s)) for s in re.findall(r'<line class="bord" x1="(\d+)" y1="(\d+)" x2="(\d+)" y2="(\d+)"', page)]
        self.assertEqual([((x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)) for x1, y1, x2, y2 in stubs],
                         [(-1, 1), (1, -1)])

    def test_placement_automatique_impossible(self):
        """Deux mondes publiés trop mal placés pour leur voisin commun : la liaison imparfaite est dite."""
        ends = [world(str(n), 1, ("9",), None, spot) for n, spot in enumerate([(0, 0), (1, 5), (7, 2), (12, 9), (3, 16)], 1)]
        found = board_map.propose((*ends, world("9", 1, "12345", None, None)), {})
        self.assertTrue(found.faults)
        self.assertEqual((found.links, set(found.faults.values()) - {"oblique"} <= set("12345")), (5, True))

    def test_monde_publie_jamais_deplacable(self):
        view = Knowledge("p", "moi", 1, 3, (world("1", 1, (), None, (0, 0)), world("2", 1, (), None, None)), (), ())
        for current in (True, False):
            desk = SimpleNamespace(current=current, view=view)
            self.assertFalse(can_place(desk, "1"))
            self.assertIs(can_place(desk, "2"), current)

    def test_trajets_de_flotte_masques_en_deplacant_les_mondes(self):
        worlds = (world("1", 1, ("2",), None, (0, 0)), world("2", 1, ("1",), None, None))
        scene = board_map.Scene(Knowledge("p", "moi", 1, 3, worlds, (), ()), past=(("101", True, ("1", "2")),),
                                 planned=(("101", ("1", "2")),), route=("1", "2"))
        self.assertEqual(board_map.render_map(scene, lambda w: "#").count("<polyline"), 3)
        for mode in (dict(placing=""), dict(placing="2"), dict(placing="", proposed={})):
            page = board_map.render_map(replace(scene, **mode), lambda w: "#", lambda x, y: "#")
            self.assertEqual((page.count("<polyline"), page.count("<line")), (0, 1))

    def test_monde_pose_tres_loin(self):
        worlds = (world("1", 1, (), None, (0, 0)), world("2", 1, (), None, None))
        plan = board_map.layout(worlds, {"2": WorldNote(x=99, y=-99)})
        self.assertEqual(plan.grid["2"], (99, -99))
        self.assertLess(len(plan.free("2")), 60)
        self.assertEqual(plan.find("2", (50, 50)), (50, 50))

    def test_noms_de_joueur_echappes(self):
        view = Knowledge("p", "moi", 1, 3, (world("1", 1, (), held('<b>"x"')),), (), ())
        page = board_map.render_map(board_map.Scene(view), lambda w: "#")
        self.assertNotIn("<b>", page)


class SuggestionTests(unittest.TestCase):
    def view(self):
        return Knowledge("p", "moi", 4, 3, (world("1", 4, ("2",), held("moi", 10, 5, 5)), world("2")),
                         (OwnPosturedFleet("101", "1", 4, 0, 0, True), OwnPosturedFleet("102", "1", 0, 0, 0, True)), ())

    def test_propositions_valides_et_ecartables(self):
        view = self.view()
        found = suggest(view, COMPLETE_PROFILE, (), own_role="empereur", own_car=1)
        by_action = {item.order.action: item for item in found}
        self.assertEqual(by_action[Action.MOVE].order.target, "2")
        self.assertEqual(by_action[Action.BUILD_VC].order.amount, 5)
        self.assertEqual((by_action[Action.TRANSFER_VC].order.subject, by_action[Action.TRANSFER_VC].order.target), ("101", "102"))
        for item in found:
            self.assertTrue(validate(view, COMPLETE_PROFILE, (item.order,), own_role="empereur", own_car=1).accepted)
        rest = suggest(view, COMPLETE_PROFILE, (), own_role="empereur", own_car=1,
                       dismissed=frozenset({by_action[Action.MOVE].key}))
        self.assertNotIn(Action.MOVE, {item.order.action for item in rest})

    def test_budget_deja_engage(self):
        orders = (Order("a", "moi", Action.BUILD_VP, "1", None, 5),)
        found = suggest(self.view(), COMPLETE_PROFILE, orders, own_role="empereur", own_car=1)
        self.assertNotIn(Action.BUILD_VC, {item.order.action for item in found})


class AnnexTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "carnets.sqlite3"
        self.now = NOW
        self.store = Annexes.open(self.path, clock=lambda: self.now)

    def test_cloisonnement_par_compte_et_partie(self):
        self.store.save_note("a", "p", "joueur", "Véga", PlayerNote("pirate", "hostile", 4, None, "méfiance"))
        again = Annexes.open(self.path, clock=lambda: self.now)
        self.assertEqual(again.notes("a", "p", "joueur")["Véga"].attack, 4)
        self.assertEqual(again.notes("b", "p", "joueur"), {})
        self.assertEqual(again.notes("a", "q", "joueur"), {})
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.store.save_note("a", "p", "joueur", "Véga", PlayerNote())
        self.assertEqual(self.store.notes("a", "p", "joueur"), {})
        kept = self.store.add_file("a", "x", "txt", "contenu")
        self.assertIsNone(self.store.file("b", kept.id))
        self.store.remove_file("b", kept.id)
        self.assertEqual(self.store.file("a", kept.id).content, "contenu")

    def test_valeurs_refusees(self):
        for bad in (dict(role="roi"), dict(trust="?"), dict(attack=13), dict(text="x" * 2001)):
            with self.assertRaises(ValueError):
                PlayerNote(**bad)
        with self.assertRaises(ValueError):
            WorldNote(x=1)
        self.path.write_bytes(b"pas une base")
        with self.assertRaises(AnnexError):
            self.store.notes("a", "p", "joueur")

    def test_carnet_plein(self):
        with patch("nebula.partie.annexes.MAX_NOTES", 2):
            for key in "12":
                self.store.save_note("a", "p", "monde", key, WorldNote("vu"))
            with self.assertRaises(ValueError):
                self.store.save_note("a", "p", "monde", "3", WorldNote("vu"))
            self.store.save_note("a", "p", "monde", "1", WorldNote("corrigé"))
            self.assertEqual(self.store.notes("a", "p", "monde")["1"].text, "corrigé")
            self.store.mark("a", "p", "ecarte:4", "x", "1")
            self.store.mark("a", "p", "ecarte:5", "y", "1")
        self.assertEqual((self.store.marks("a", "p", "ecarte:4"), self.store.marks("a", "p", "ecarte:5")), ({}, {"y": "1"}))

    def test_dix_messages_anonymes_par_jour(self):
        for number in range(10):
            self.store.send_anonymous("a", "p", "Véga", f"m{number}")
        with self.assertRaisesRegex(ValueError, "trop_de_messages"):
            self.store.send_anonymous("a", "p", "Véga", "encore")
        self.now += timedelta(days=1)
        self.store.send_anonymous("a", "p", "Véga", "demain")
        received = self.store.anonymous_for("p", "Véga")
        self.assertEqual((len(received), received[0].text), (11, "demain"))
        self.assertEqual(set(vars(received[0])), {"at", "text"})  # Aucun auteur ne sort d'ici.


    def test_fiches_de_mondes(self):
        with patch("nebula.partie.annexes.MAX_SHEETS", 2):
            for turn in (1, 1, 2):
                self.store.send_sheet("a", "p", "Véga", "7", turn)
            with self.assertRaisesRegex(ValueError, "trop_de_fiches"):
                self.store.send_sheet("a", "p", "Véga", "7", 3)
        rows = self.store.sheets_for("p", "Véga")
        self.assertEqual([(r.sender, r.world, r.turn, r.kept) for r in rows], [("a", "7", 2, False), ("a", "7", 1, False)])
        self.assertFalse(self.store.keep_sheet("p", "Altaïr", rows[1].id, True))
        self.assertTrue(self.store.keep_sheet("p", "Véga", rows[1].id, True))
        with patch("nebula.partie.annexes.SHOWN_SHEETS", 1):  # Une fiche posée sur la carte ne se perd pas derrière les nouvelles.
            self.assertEqual([r.kept for r in self.store.sheets_for("p", "Véga")], [False, True])
        self.assertEqual(self.store.sheets_for("q", "Véga"), ())

    def test_un_carnet_deja_installe_recoit_la_table_des_fiches(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("DROP TABLE sheet")
            db.commit()
        self.assertEqual(Annexes.open(self.path, clock=lambda: self.now).sheets_for("p", "Véga"), ())


class OddsTests(unittest.TestCase):
    """Le calcul affiché suit la résolution (NBL-D475)."""

    def test_un_quart_par_unite(self):
        self.assertEqual(outcomes(20, ((10, 11), (0, 0))), {(0, 15): Fraction(3, 4), (0, 16): Fraction(1, 4)})
        self.assertEqual(outcomes(20, ((0, 0), (0, 0))), {(None, 0): 1})
        self.assertEqual(outcomes(12, ((10, 11), (0, 0))), {(0, 12): 1})

    def test_deux_foi(self):
        self.assertEqual(outcomes(20, ((0, 40), (0, 20))), {(0, 10): Fraction(5, 6), (1, 5): Fraction(1, 6)})
        self.assertEqual(outcomes(20, ((0, 40), (0, 12))), {(0, 10): 1})
        for sides in (((3, 6), (2, 9)), ((9, 3), (4, 1))):
            self.assertEqual(sum(outcomes(9, sides).values()), 1)

    def test_vaisseaux_necessaires(self):
        for population, converts in ((20, 10), (20, 0), (7, 5), (30, 24)):
            some, sure = needed(population, converts)
            whole = lambda ships: outcomes(population, ((converts, ships), (0, 0))).get((0, population), 0)
            self.assertEqual(whole(sure), 1)
            self.assertGreater(whole(some), 0)
            self.assertTrue(sure == 0 or whole(sure - 1) < 1)
            self.assertTrue(some == 0 or whole(some - 1) == 0)


class NbtTests(unittest.TestCase):
    def setUp(self):
        self.text = decode(SAMPLE.read_bytes())

    def test_lecture(self):
        turn = parse(self.text)
        view = turn.report.knowledge
        worlds = {w.id: w for w in view.worlds}
        self.assertEqual((view.player, view.turn, view.dep, turn.size, turn.whole), ("Altaïr", 6, 3, (6, 6), False))
        self.assertEqual((worlds["1"].name, worlds["1"].details.population, worlds["1"].details.vp), ("Port Royal", 60, 3))
        self.assertEqual(worlds["2"].details.owner, "Véga")
        self.assertIsInstance(worlds["4"], BlackHoleIntel)
        self.assertIsNone(worlds["5"].seen_turn)
        self.assertEqual((worlds["6"].details.converts, worlds["6"].details.faith), (12, "Altaïr"))
        self.assertEqual({f.id: f.world for f in view.own_fleets}, {"10": "1", "12": "6"})
        self.assertEqual({f.id: f.owner for f in turn.report.foreign_fleets}, {"11": "Véga", "13": None})
        self.assertEqual(turn.paths[0], ("10", "Altaïr", ("3", "1")))
        self.assertEqual([t.label for t in turn.report.own_treasures], ["Couronne d'essai"])
        self.assertEqual(turn.players[1].role, "robotron")
        self.assertEqual(turn.homes, frozenset({"1"}))

    def test_aucune_donnee_personnelle_gardee(self):
        kept = clean(self.text)
        for secret in ("Dominique", "Durand", "Claude Petit", "Camille", "exemple.test", "secret-partie", "@"):
            self.assertIn(secret, self.text)
            self.assertNotIn(secret, kept)
        self.assertEqual(parse(kept), parse(self.text))

    def test_fichiers_pieges(self):
        start = monotonic()
        self.assertEqual(clean("a" * 200000), "a" * 200000)
        self.assertEqual(clean("Écrire à " + "a" * 500 + "@exemple.org."), "Écrire à (adresse retirée)")
        head = "[GENERAL]\nTour=1\n[M_1]\nC="
        for bad in (head + ",".join(map(str, range(2, 1500))), "[GENERAL]\nTour=1\n" + "".join(f"[M_{n}]\n" for n in range(1, 1500)),
                    head + "2\n" + "".join(f"[J_{n}]\n" for n in range(1, 200))):
            with self.assertRaises(NbtError):
                parse(bad)
        star = parse(head + ",".join(map(str, range(2, 1000)))).report.knowledge
        self.assertEqual(len(set(board_map.cells(star.worlds, [("1", w.id) for w in star.worlds[1:]], {}).values())), 999)
        self.assertLess(monotonic() - start, 10)

    def test_beaucoup_de_tresors(self):
        """Un vrai fichier en portait plus de cinquante : l'inventaire se range par identifiant, pas par nombre."""
        mine = re.search(r"NoJoueur=(\d+)", self.text, re.I)[1]
        pieces = "".join(f"\n[T_{n}]\nNom=Pièce {n}\nT={mine},M,1" for n in (2, 10, 100)) + f"\n[T_11]\nNom=Ailleurs\nT={mine},M,2"
        turn = parse(re.sub(r"(?ms)^\[T_\d+\].*?(?=^\[|\Z)", "", self.text) + pieces)
        self.assertEqual([p.id for p in turn.report.own_treasures], ["10", "100", "2"])
        self.assertIn(("Ailleurs", "Altaïr", "Monde 2"), turn.treasures)

    def test_archive_et_fichiers_refuses(self):
        self.assertTrue(parse(self.text.replace("NoJoueur=1\n", "")).whole)
        for bad in ("", "bonjour", "[GENERAL]\nTour=1\n", self.text.replace("Tour=6", "Tour=x"),
                    self.text.replace("M=5,,4", "M=5,,a")):
            with self.assertRaises(NbtError):
                parse(bad)
        with self.assertRaises(NbtError):
            decode(b"\0" * 10)


class BoardTests(unittest.TestCase):
    """Une vraie partie de service, du lien d'entrée au tour suivant."""

    @classmethod
    def setUpClass(cls):
        cls.root = TemporaryDirectory()
        cls.addClassCleanup(cls.root.cleanup)
        cls.model = Path(cls.root.name) / "modele"

        def one_at_home(setup, start):
            """Le lanceur ne pose aucun trésor sur un départ (NBL-D402) : les écrans en ont besoin d'un chez l'Antiquaire."""
            home = next(w.id for w in start.worlds if w.owner == "Ariane")
            first, *others = place_treasures(setup, start)
            return (replace(first, holder=home), *others)

        with patch("nebula.creation.first_turn.place_treasures", one_at_home):
            create_game(cls.model, Settings("essai", "https://nebula.exemple.test", 72), PLAYERS, FIRST, clock=lambda: NOW, seed=3)

    def setUp(self):
        self.now = NOW
        folder = TemporaryDirectory(dir=self.root.name)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "partie"
        shutil.copytree(self.model, self.folder)
        self.app = build_site(self.folder, clock=self.clock)
        self.cookies = {}

    def clock(self):
        return self.now

    def raw(self, path, body=None, kind="application/x-www-form-urlencoded", cookie="", method=None):
        parts, seen = urlsplit(path), {}

        def start(state, headers, *_):
            seen.update(status=int(state[:3]), headers=dict(headers))
        environ = {"REQUEST_METHOD": method or ("GET" if body is None else "POST"),
                   "PATH_INFO": parts.path, "QUERY_STRING": parts.query,
                   "CONTENT_LENGTH": str(len(body or b"")), "CONTENT_TYPE": kind, "SCRIPT_NAME": "",
                   "wsgi.input": BytesIO(body or b""), "HTTP_COOKIE": cookie}
        seen["body"] = b"".join(self.app(environ, start)).decode()
        return seen

    def call(self, path, form=None, name="Ariane", follow=True, **options):
        if name not in self.cookies:
            token = entry_link(self.folder, name, clock=self.clock).partition("jeton=")[2]
            self.cookies[name] = self.raw("/entrer", urlencode(chosen(token)).encode())["headers"]["Set-Cookie"].split(";")[0]
        body = form if form is None or type(form) is bytes else urlencode(form).encode()
        answer = self.raw(path, body, cookie=self.cookies[name], **options)
        if follow and answer["status"] == 303:
            return self.call(answer["headers"]["Location"], name=name) | {"url": answer["headers"]["Location"]}
        return answer

    def forms(self, page):
        """(adresse, champs) de chaque formulaire, valeurs par défaut comprises."""
        found = []
        for attributes, inside in re.findall(r"<form ([^>]*)>(.*?)</form>", page, re.S):
            fields = {}
            for tag in re.findall(r"<input ([^>]*)>", inside):
                pairs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
                if "name" in pairs and pairs.get("type") != "checkbox":
                    fields[pairs["name"]] = unescape(pairs.get("value", ""))
            for select, options in re.findall(r'<select name="(\w+)"[^>]*>(.*?)</select>', inside, re.S):
                values = re.findall(r'<option value="([^"]*)"( selected)?', options)
                fields[select] = unescape(next((v for v, chosen in values if chosen), values[0][0]))
            found.append((re.search(r'action="([^"]*)"', attributes)[1], fields))
        return found

    def form(self, page, **wanted):
        return next(fields for _, fields in self.forms(page) if wanted.items() <= fields.items())

    def home(self, name="Ariane"):
        view = GameSource(self.folder / "partie.sqlite3", self.clock)
        for account in self.accounts().items():
            if account[1] == name:
                return view.report(account[0])

    def accounts(self):
        from nebula.partie.durable import DurableGame
        with DurableGame.reopen(self.folder / "partie.sqlite3", clock=self.clock) as game:
            return dict(game._read()[0]._members)

    def test_l_aide_ouvre_la_classe_du_joueur(self):
        page = self.call("/aide")
        self.assertEqual(page["status"], 200)
        self.assertEqual(len(re.findall(r'<details class="classe" open>', page["body"])), 1)
        self.assertIn('href="/aide"', self.call("/carte")["body"])

    def test_l_aide_mene_aux_regles_completes_et_a_l_histoire(self):
        page = self.call("/aide")["body"]
        for path in ("/regles", "/histoire"):
            self.assertIn(f'href="{path[1:]}"', page)
            self.assertEqual(self.call(path)["status"], 200)

    def test_une_flotte_en_paix_est_signalee_avant_de_partir(self):
        fleet, notice = self.home().knowledge.own_fleets[0], "En paix, cette flotte ne prendra aucun monde"
        self.assertIs(fleet.peaceful, False)  # Au départ, les flottes sont en guerre (NBL-D429).
        self.assertNotIn(notice, self.call(f"/carte?trajet={fleet.id}")["body"])
        self.assertIn(notice, fleet_notice(replace(fleet, peaceful=True)))

    def test_une_page_relit_la_partie_seulement_apres_une_ecriture(self):
        """L'empreinte n'est redemandée que si une autre connexion a écrit (NBL-D431)."""
        from nebula.partie.durable import DurableGame
        source = GameSource(self.folder / "partie.sqlite3", self.clock)
        account = next(iter(self.accounts()))
        source.report(account)
        with patch.object(DurableGame, "mark", side_effect=AssertionError):
            for _ in range(3):
                source.report(account)
        seen = source._current()
        self.assertEqual(source.submit(account, 1, ()).receipt.revision, 1)
        self.assertIsNot(source._current(), seen)
        self.assertIsNotNone(source.receipt(account, 1))
        copy = self.folder / "copie.sqlite3"  # Une copie remise à la place du fichier est vue aussi.
        copy.write_bytes((self.folder / "partie.sqlite3").read_bytes())
        before = source._version()
        copy.replace(self.folder / "partie.sqlite3")
        self.assertNotEqual(source._version(), before)

    def test_la_carte_et_les_ordres_sur_le_meme_ecran(self):
        page = self.call("/")
        self.assertEqual((page["status"], page["url"]), (200, "/carte"))
        for expected in ('<svg xmlns', "Flottes en orbite", "Ordres préparés ici", "Construire des VC", "Déplacer sur la carte", "Se déconnecter"):
            self.assertIn(expected, page["body"])
        policy = page["headers"]["Content-Security-Policy"]
        self.assertEqual(policy, POLICY)
        self.assertIn(f"<style>{BOARD_STYLE}</style>", page["body"])
        self.assertIn(f"script-src 'sha256-{_digest(SCRIPT)}'", policy)
        self.assertNotIn("unsafe", policy)
        self.assertNotRegex(page["body"], r"<[^>]+ (style|on\w+)=")
        for old in ("/rapport?tour=0", "/ordres?rapport=0", "/depot?rapport=0&tour=1", "/diplomatie", "/archive"):
            self.assertEqual(self.call(old)["status"], 200, old)
        for path in ("/envoi", "/joueurs", "/messages", "/simulateur", "/fichiers"):
            answer = self.call(path)
            self.assertEqual(answer["status"], 200, path)
            self.assertIn("Se déconnecter", answer["body"])
        self.assertEqual(self.call("/carte?tour=7", follow=False)["status"], 404)
        self.assertEqual(self.call("/carte?rien=1", follow=False)["status"], 404)

    def test_chaque_ordre_propose_mene_a_un_formulaire_recevable(self):
        """Tous les formulaires de la fiche sont acceptés par le brouillon, durable compris."""
        page = self.call("/carte")["body"]
        orders = [fields for route, fields in self.forms(page) if route == "/carte" and fields.get("operation") == "ajouter"]
        self.assertGreater(len(orders), 15)
        for fields in orders:
            now = self.form(self.call("/carte")["body"], action=fields["action"], sujet=fields["sujet"])
            if "quantite" in now:
                now["quantite"] = "12" if "robots" in now["action"] else "2"
            if "nom" in now:
                now["nom"] = "Essai"
            answer = self.call("/carte", now)
            self.assertIn("Ordre ajouté", answer["body"], now)

    def test_tracer_puis_enregistrer_un_deplacement(self):
        view = self.home().knowledge
        fleet = view.own_fleets[0]
        page = self.call(f"/carte?trajet={fleet.id}")["body"]
        near = next(w.links for w in view.worlds if w.id == fleet.world)[0]
        self.assertIn(f'href="/carte?trajet={fleet.id}&amp;vers={near}"', page)
        traced = self.call(f"/carte?trajet={fleet.id}&vers={near}&calcul=sur")["body"]
        self.assertIn('class="choisi"', traced)
        saved = self.call("/carte", self.form(traced, action=Action.MOVE.value, sujet=fleet.id))
        self.assertIn("Ordre ajouté", saved["body"])
        self.assertIn("Changer le déplacement", saved["body"])
        self.assertIn('class="prevu"', saved["body"])
        # Reprendre le trajet modifie l'ordre au lieu d'en ajouter un second.
        again = self.call(f"/carte?trajet={fleet.id}&vers={near}")["body"]
        self.assertIn("Ordre modifié", self.call("/carte", self.form(again, action=Action.MOVE.value))["body"])
        self.assertIn("Ordres (1)", self.call("/carte")["body"])
        for bad in ("chemin=%5B%22nulle%22%5D", "chemin=%7B", "vers=999"):
            self.assertIn(self.call(f"/carte?trajet={fleet.id}&{bad}", follow=False)["status"], (200, 404))

    def test_envoyer_puis_modifier(self):
        empty = self.call("/envoi")
        self.assertRegex(empty["body"], r'class="envoyer rouge".*?<small>Rien d’envoyé<')
        sending = self.form(empty["body"], tour="1")
        self.assertIn("cochez la confirmation", self.call("/envoi", sending)["body"])
        self.assertIn("Envoi accepté", self.call("/envoi", sending | {"confirmer_vide": "oui"})["body"])
        page = self.call("/carte")["body"]
        self.assertRegex(page, r'class="envoyer orange".*?<small>Zéro ordre envoyé<')
        self.call("/carte", self.form(page, action=Action.BUILD_VP.value) | {"quantite": "1"})
        self.assertIn("Modifiés depuis l’envoi", self.call("/carte")["body"])
        self.assertIn("Le brouillon a changé", self.call("/envoi", sending)["body"])
        # Un ordre impossible bloque l'envoi, sans perdre l'envoi précédent.
        self.call("/carte", self.form(self.call("/carte")["body"], action=Action.BUILD_VP.value) | {"quantite": "9999"})
        blocked = self.call("/envoi")
        self.assertIn(" disabled", blocked["body"])
        self.assertRegex(blocked["body"], r'class="envoyer orange".*?<small>2 ordres à corriger<')
        refused = self.call("/envoi", self.form(blocked["body"], tour="1"))
        self.assertEqual(refused["status"], 422)
        self.assertIn("Envoi refusé", refused["body"])
        self.now = FIRST
        closed = self.call("/envoi")
        self.assertIn("Tour 01 clos", closed["body"])
        late = self.form(blocked["body"], tour="1")
        self.assertIn("clos", self.call("/envoi", late)["body"])

    def test_bouton_d_envoi_vert_quand_tout_semble_bon(self):
        """Un monde qui produit, des flottes vides : vert. Une flotte garnie sans ordre : orange, sauf rappel écarté."""
        button = lambda body: re.search(r'class="envoyer (\w+)".*?<small>(.*?)</small>', body).groups()
        self.call("/carte", self.form(self.call("/carte")["body"], action=Action.BUILD_VP.value) | {"quantite": "1"})
        page = self.call("/envoi")["body"]
        self.assertEqual(button(page), ("rouge", "Rien d’envoyé"))
        self.call("/envoi", self.form(page, tour="1"))
        self.assertIn("sans ordre.", self.call("/envoi")["body"])
        self.assertEqual(button(self.call("/carte")["body"]), ("vert", "Envoi reçu, encore modifiable"))

        desk = SimpleNamespace(sent="a-jour", legacy=False, draft=SimpleNamespace(orders=(object(),)), review=SimpleNamespace(diagnostics=()),
                               view=None, exposures=(), reminders=(Reminder("flotte", "7", "1", ""),))
        with patch("nebula.ecrans.board_header.meva_overflows", lambda view, orders: {}):
            self.assertEqual(sending(desk), ("orange", "Envoyés, 1 rappel à voir"))
            desk.reminders = (Reminder("flotte", "7", "1", "", True),)
            self.assertEqual(sending(desk)[0], "vert")
            desk.reminders = (Reminder("monde", "7", "7", ""),)
            self.assertEqual(sending(desk)[0], "orange")
            desk.reminders, desk.exposures = (), (object(),)
            self.assertEqual(sending(desk), ("orange", "Envoyés, à vérifier"))
            desk.open, desk.base = True, ""
            self.assertNotIn("Tout est à jour", unsent_notice(desk))  # Le bas de la fiche dit la même chose que le bouton.
            desk.exposures = ()
            self.assertIn("Tout est à jour", unsent_notice(desk))

    def test_chaque_ordre_prepare_se_modifie_par_son_lien(self):
        """Le lien « Modifier » ouvre le formulaire de l'ordre, et ce formulaire remplace l'ordre au lieu d'en ajouter un."""
        for name in NAMES:
            offered = {f["action"]: f for r, f in self.forms(self.call("/carte", name=name)["body"])
                       if r == "/carte" and "sujet" in f and f.get("operation") == "ajouter"}
            self.assertGreater(len(offered), 3)
            for action in offered:
                with self.subTest(joueur=name, action=action):
                    sheet = self.form(self.call("/carte", name=name)["body"], action=action, operation="ajouter")
                    written = self.call("/carte", sheet | ({"quantite": "1"} if "quantite" in sheet else {"nom": "Tardif"} if "nom" in sheet else {}), name=name)["body"]
                    link = unescape(re.search(r'href="([^"]*modifier=[^"]*)"', written)[1])
                    opened = self.call(link, name=name)
                    self.assertEqual(opened["status"], 200)
                    self.assertIn("Modifier l’ordre", opened["body"])
                    changed = self.call("/carte", self.form(opened["body"], operation="modifier"), name=name)["body"]
                    self.assertEqual(changed.count('data-ordre="'), written.count('data-ordre="'))
                    self.call("/carte", self.form(changed, operation="enlever"), name=name)

    def test_compte_rendu_complet_d_un_tour(self):
        start = self.call("/bilan")["body"]
        self.assertIn("Position de départ", start)
        page = self.call("/carte")["body"]
        self.assertNotIn('class="non-envoye"', page)
        page = self.call("/carte", self.form(page, action=Action.BUILD_VP.value) | {"quantite": "1"})["body"]
        self.assertIn("1 ordre au brouillon, rien d’envoyé", page)
        page = self.call("/envoi", self.form(self.call("/envoi")["body"], tour="1"))["body"]
        self.assertNotIn('class="non-envoye"', page)
        here = self.home().knowledge.own_fleets[0].world
        page = self.call("/carte", self.form(self.call("/carte")["body"], action="nommer_monde", sujet=here) | {"nom": "Tardif"})["body"]
        self.assertIn("c’est l’ancien envoi qui comptera", page)
        self.now = FIRST
        advance(self.folder, clock=self.clock)
        done = self.call("/bilan")["body"]
        self.assertIn("Compte rendu du tour 01", done)
        self.assertRegex(done, r"Exécutés \(1\)</span></h3><ul[^>]*><li class=\"fait-ok\">.*?Construire 1 VP<br><small>Monde \d+")
        self.assertRegex(done, r"Préparés mais pas envoyés \(1\)</span></h3>.*« Tardif »")
        for title in ("Vos points", "Vos mondes", "Vos flottes", "Combats et événements"):
            self.assertIn(f"<h2>{title}</h2>", done)
        self.assertIn(f'href="/carte?monde={here}"', done)
        silent = self.call("/bilan", name="Bellatrix")["body"]
        self.assertIn("aucun ordre pour ce tour : rien n’a été exécuté", silent)
        self.assertNotIn("Tardif", silent)
        self.assertNotIn("Construire 1 VP", silent)
        self.assertIn("Position de départ", self.call("/bilan?tour=0")["body"])
        for path in ("/bilan?tour=2", "/bilan?tour=x", "/bilan?joueur=Ariane"):
            self.assertEqual(self.call(path)["status"], 404, path)
        self.now += timedelta(hours=72)
        advance(self.folder, clock=self.clock)
        self.assertIn("<h2>Évolution</h2>", self.call("/bilan")["body"])
        self.assertIn("Revenir au rapport T02", self.call("/bilan?tour=1")["body"])

    def test_simuler_le_tour_sans_rien_envoyer(self):
        page = self.call("/carte")["body"]
        self.assertIn('href="/simulation"', page)
        self.call("/carte", self.form(page, action=Action.BUILD_VP.value) | {"quantite": "1"})
        done = self.call("/simulation")["body"]
        self.assertIn("Projection du brouillon · Rien n’est envoyé", done)
        self.assertRegex(done, r"Seraient exécutés \(1\)</h3><ul[^>]*><li class=\"fait-ok\">.*?Construire 1 VP<br><small>Monde \d+")
        for title in ("Vos ordres", "Évolution des populations", "Vos mondes", "Vos flottes", "Vos points"):
            self.assertIn(f"<h2>{title}</h2>", done)
        self.assertIn('<th scope="col">Fin du tour 06</th>', done)
        self.assertNotIn("Les ordres du tour", done)
        self.assertNotIn("signalé à l’arbitre", done)
        self.assertNotRegex(done, r"/carte\?[^\"]*tour=1")  # Les liens mènent à la vraie carte, pas à un tour qui n'existe pas.
        self.assertIn("Vos trésors sont comptés.", done)
        self.assertIn("Rien d’envoyé", self.call("/envoi")["body"])
        self.assertIn("Aucun ordre au brouillon", self.call("/simulation", name="Bellatrix")["body"])
        with patch("nebula.ecrans.board_web.forecast", side_effect=ForecastUnavailable()):
            self.assertIn("ne peut pas être simulée", self.call("/simulation")["body"])
        self.call("/envoi", self.form(self.call("/envoi")["body"], tour="1"))
        self.now = FIRST
        advance(self.folder, clock=self.clock)
        real, home = self.call("/bilan")["body"], self.home().knowledge.own_fleets[0].world
        cells = lambda text: re.findall(r"<td>(.*?)</td>", re.search(rf'<h2>Vos mondes</h2>.*?monde={home}">(.*?)</tr>', text, re.S)[1])
        self.assertEqual(cells(real), cells(done))

    def test_montrer_sa_carte_puis_arreter(self):
        """Dans un seul sens, à un joueur rencontré, et sans rien montrer d'autre que la carte."""
        reading, both = GameSource.report, {"Ariane", "Bellatrix"}

        def report(source, account, turn=None):
            found = reading(source, account, turn)
            if found.knowledge.player not in both:
                return found
            return replace(found, knowledge=replace(found.knowledge, encounters=tuple(both - {found.knowledge.player})), known_names=None)

        def authorize(source, account, recipients):
            if {self.accounts()[account], *recipients} != both:
                raise PlayerAccessDenied()
        with patch.multiple(GameSource, report=report, authorize_exchange=authorize):
            hers = self.home("Ariane").knowledge.own_fleets[0].world
            self.assertNotIn('href="/equipe" ', self.call("/carte", name="Bellatrix")["body"])
            self.assertNotIn(f"monde={hers}\"", self.call("/equipe", name="Bellatrix")["body"])
            page = self.call("/joueurs")["body"]
            share = self.form(page, joueur="Bellatrix", operation="montrer")
            shown = self.call("/equipe/partager", share)
            self.assertIn("voit maintenant votre carte", shown["body"])
            self.assertTrue(shown["url"].startswith("/joueurs"))
            self.assertIn("n’est pas possible", self.call("/equipe/partager", share | {"joueur": "Cassiopée"})["body"])
            self.assertIn("périmée", self.call("/equipe/partager", share | {"jeton": "faux"})["body"])
            seen = self.call(f"/equipe?monde={hers}", name="Bellatrix")["body"]
            self.assertIn("Ariane</strong> vous montre sa carte, et ne voit pas la vôtre", seen)
            self.assertIn("<li><span>Ariane</span> <strong>Tour 00</strong></li>", seen)
            self.assertIn("d’après Ariane", seen)
            self.assertRegex(seen, rf'data-monde="{hers}"[^>]*><title>[^<]*monde de départ[^<]*</title><rect class="choix"[^>]*><rect class="cadre sur"')  # NBL-D493.
            self.assertIn("Votre propre rapport ne connaît pas ce monde", seen)
            self.assertIn(">Équipe</a>", self.call("/carte", name="Bellatrix")["body"])
            self.assertNotIn(next(p["classe"] for p in PLAYERS if p["pseudonyme"] == "Ariane").capitalize(), seen.partition("<main")[2])
            for account in self.accounts():
                self.assertNotIn(account, seen)
            self.assertNotIn("vous montre sa carte, et", self.call("/equipe")["body"].replace("ne vous montre pas", ""))
            # Le monde montré par un autre n'entre pas dans sa propre carte.
            self.assertNotIn(f"monde={hers}\"", self.call("/carte", name="Bellatrix")["body"])
            stop = self.form(self.call("/equipe")["body"], joueur="Bellatrix", operation="arreter")
            self.assertIn("ne voit plus votre carte", self.call("/equipe/partager", stop)["body"])
            after = self.call("/equipe", name="Bellatrix")["body"]
            self.assertNotIn(f"monde={hers}\"", after)
            self.assertEqual(len(re.findall(r'<a class="monde[^"]* depart', after)), 1)  # Le départ d'Ariane disparaît avec sa carte.

    def met(self, *names):
        """Ces joueurs se sont rencontrés ; les autres, personne."""
        reading, turning, both = GameSource.report, GameSource.player_turn, set(names)
        meet = lambda view: replace(view, encounters=tuple(sorted(both - {view.player})) if view.player in both else ())

        def report(source, account, turn=None):
            found = reading(source, account, turn)
            view = meet(found.knowledge)
            return replace(found, knowledge=view, known_names=found.known_names and replace(found.known_names, names=view.encounters))

        def player_turn(source, account):
            context = turning(source, account)
            return replace(context, knowledge=meet(context.knowledge))

        def authorize(source, account, recipients):
            if not {self.accounts()[account], *recipients} <= both:
                raise PlayerAccessDenied()
        return patch.multiple(GameSource, report=report, player_turn=player_turn, authorize_exchange=authorize)

    def test_envoyer_la_fiche_d_un_monde_et_l_ajouter_a_sa_carte(self):
        with self.met("Ariane", "Bellatrix"):
            mine = self.home("Ariane").knowledge
            hers, fleet = mine.own_fleets[0].world, mine.own_fleets[0].id
            page = self.call(f"/carte?monde={hers}")["body"]
            sheet = next(fields for route, fields in self.forms(page) if route == "/carte/envoyer")
            self.assertEqual(sheet["joueur"], "Bellatrix")
            self.assertIn("Fiche envoyée", self.call("/carte/envoyer", sheet)["body"])
            self.call("/carte/envoyer", sheet)  # Une seconde fois : rien de plus.
            self.assertIn("n’est pas possible", self.call("/carte/envoyer", sheet | {"joueur": "Cassiopée"})["body"])
            self.assertIn("périmée", self.call("/carte/envoyer", sheet | {"jeton": "faux"})["body"])
            hinted = next(w.id for w in mine.worlds if w.seen_turn is None)
            self.assertNotIn('action="/carte/envoyer"', self.call(f"/carte?monde={hinted}")["body"])
            self.assertIn("n’est pas possible", self.call("/carte/envoyer", sheet | {"monde": hinted})["body"])

            box = self.call("/messages", name="Bellatrix")["body"].partition('id="fiches"')[2]
            self.assertEqual(box.count("envoyé par <strong>Ariane</strong> au tour 00"), 1)
            self.assertNotIn(f"Flotte {fleet} ", box)  # Ses propres flottes ne partent pas, ni sa classe, ni son compte.
            self.assertNotIn(next(p["classe"] for p in PLAYERS if p["pseudonyme"] == "Ariane").capitalize(), box)
            for account in self.accounts():
                self.assertNotIn(account, box)
            self.assertNotIn(f'data-monde="{hers}"', self.call("/carte", name="Bellatrix")["body"])
            self.assertIn("Monde de départ de Ariane.", box)  # La fiche révèle le départ (NBL-D493), et l'expéditrice en est prévenue.
            self.assertIn("La fiche lui dira aussi que c’est votre monde de départ.", page)
            framed = lambda body: re.findall(r'data-monde="([^"]+)"[^>]*><title>[^<]*</title>(?:<rect class="choix"[^>]*>)?<rect class="cadre sur"', body)
            theirs = self.home("Bellatrix").knowledge.own_fleets[0].world
            self.assertEqual(framed(self.call("/carte", name="Bellatrix")["body"]), [theirs])
            add = next(fields for route, fields in self.forms(self.call("/messages", name="Bellatrix")["body"]) if route == "/messages/fiche")
            self.assertIn("ajoutée à votre carte", self.call("/messages/fiche", add, name="Bellatrix")["body"])
            board = self.call(f"/carte?monde={hers}", name="Bellatrix")["body"]
            self.assertIn(f'data-monde="{hers}"', board)
            self.assertEqual(sorted(framed(board)), sorted([hers, theirs]))
            self.assertIn("reçu de Ariane, tour 00", board)
            self.assertIn("vous ne pouvez pas encore le viser", board)
            self.assertNotIn('action="/carte/envoyer"', board.partition("fiche-recue")[2])  # Une fiche reçue ne se renvoie pas.
            # Ni les ordres ni le placement des mondes ne la connaissent.
            own = self.call("/carte", name="Bellatrix")["body"]
            self.assertIn("<option value=", own)
            self.assertNotIn(f'<option value="{hers}"', own)
            self.assertIn(f"monde={hers}", self.call(f"/carte?cherche={hers}", name="Bellatrix", follow=False)["headers"]["Location"])
            self.assertNotIn(f'data-monde="{hers}"', self.call("/carte?placer=oui", name="Bellatrix")["body"])
            self.assertIn("reçu de Ariane", self.call("/joueurs?joueur=Ariane", name="Bellatrix")["body"])
            self.assertIn("n’est pas possible", self.call("/messages/fiche", add | {"jeton": next(
                f for r, f in self.forms(self.call("/carte?monde=" + hers)["body"]) if r == "/carte/envoyer")["jeton"]})["body"])  # Pas la sienne.
            away = self.call("/messages/fiche", add | {"operation": "retirer"}, name="Bellatrix")["body"]
            self.assertIn("retirée de votre carte", away)
            self.assertNotIn(f'data-monde="{hers}"', self.call("/carte", name="Bellatrix")["body"])

    def test_la_plus_recente_observation_l_emporte(self):
        sheet = lambda ident, seen, turn, kept=True, number=1: Sheet(number, "lui", turn, NOW, world(ident, seen, ("9",), held("lui", 30 + turn)), (), kept)
        view = Knowledge("p", "moi", 6, 3, (world("1", 4, ("2",), held(None), (3, 3)), world("2"), BlackHoleIntel("3", 2)), (), ())
        found = on_map(view, (sheet("1", 4, 6), sheet("2", 3, 5), sheet("2", 3, 4), sheet("2", 6, 6, kept=False), sheet("3", 5, 5), sheet("7", 1, 1)))
        self.assertEqual({ident: s.turn for ident, s in found.items()}, {"2": 5, "7": 1})  # À date égale, la sienne reste.
        newer = merged(view, on_map(view, (sheet("1", 5, 5),)))
        self.assertEqual([(w.links, w.coordinates, w.details.owner) for w in newer.worlds if w.id == "1"], [(("2", "9"), (3, 3), "lui")])

    def test_la_fiche_ne_garde_ni_la_classe_ni_les_flottes(self):
        report = self.home("Ariane")
        site = report.knowledge.own_fleets[0].world
        self.assertTrue(next(w for w in report.knowledge.worlds if w.id == site).details.own_role)
        found = sheet_of(SheetRow(1, "compte", site, 0, NOW, False), report)
        self.assertEqual((found.world.details.own_role, found.fleets, found.sender), ("", (), "Ariane"))
        bombed = Sheet(1, "lui", 3, NOW, BombedWorldIntel("4", 3, (), None, held("lui")), (), True)
        desk = SimpleNamespace(base="", view=report.knowledge, sheets=(bombed,), link=lambda **_: "#", ticket=lambda _: "")
        self.assertIn("Monde bombé", received_list(desk))

    def test_une_fiche_ne_deplace_pas_ses_propres_mondes(self):
        view = Knowledge("p", "moi", 6, 3, (world("1", 6, ("2", "3", "4"), held("moi")), world("2"), world("3"), world("4")), (), ())
        given = Sheet(1, "lui", 6, NOW, world("0", 6, ("1", "2", "3", "4"), held("lui", vp=50)), (), True)
        plan = board_map.layout(view.worlds, {})
        notes = noted(board_map.Scene(view), plan, plan.grid)
        shown = board_map.layout(merged(view, {"0": given}).worlds, notes).grid
        self.assertEqual({w: shown[w] for w in plan.grid}, plan.grid)

    def test_fiche_d_un_adversaire(self):
        with self.met("Ariane", "Bellatrix"):
            self.assertIn('href="/joueurs?joueur=Bellatrix"', self.call("/joueurs")["body"])
            page = self.call("/joueurs?joueur=Bellatrix")["body"]
            self.assertIn("Rencontré au tour 00", page)
            note = self.form(page, joueur="Bellatrix", confiance="inconnu")
            saved = self.call("/joueurs/note", note | {"classe": "pirate", "att": "5", "accord_mp": "oui", "accord_pille": "oui"})
            self.assertTrue(saved["url"].startswith("/joueurs?joueur=Bellatrix"))
            self.assertIn("5 (votre estimation) · 73 % des VC touchent", saved["body"])
            self.assertIn("Pirate, d’après vos notes", saved["body"])
            self.assertEqual(re.findall(r'name="accord_(\w+)" value="oui" checked', saved["body"]), ["mp", "pille"])
            # Enregistrer de nouveau garde ce qui avait été coché.
            self.call("/joueurs/note", self.form(saved["body"], joueur="Bellatrix", confiance="inconnu") | {"accord_mp": "oui"})
            self.assertIn('name="accord_mp" value="oui" checked', self.call("/joueurs?joueur=Bellatrix")["body"])
            self.assertEqual(self.call("/joueurs?joueur=Cassiopée".replace("é", "%C3%A9"), follow=False)["headers"]["Location"], "/joueurs")

    def test_chances_de_conversion(self):
        page = self.call("/simulateur?calcul=conversion&population=20&convertis=10&vc=11&convertis_b=0&vc_b=0")["body"].partition('id="conversion"')[2]
        self.assertIn("15 à 16", page)
        self.assertIn("30 VC en guerre à coup sûr, une chance dès 27", page)
        rival = self.call("/simulateur?calcul=conversion&population=20&convertis=0&vc=40&convertis_b=0&vc_b=20")["body"]
        self.assertIn("83 %", rival)
        self.assertIn("plus de convertis que d’habitants", self.call("/simulateur?calcul=conversion&population=5&convertis=9&vc=0&convertis_b=0&vc_b=0")["body"])

    def test_un_carnet_en_panne_ne_nie_pas_un_envoi_recu(self):
        page = self.call("/envoi")["body"]
        with patch.object(Annexes, "mark", side_effect=AnnexError("carnet_indisponible")):
            sent = self.call("/envoi", {**self.form(page, tour="1"), "confirmer_vide": "oui"}, follow=False)
        self.assertEqual(sent["headers"]["Location"], "/envoi?avis=envoye")

    def test_le_tour_suivant_nomme_les_ordres_joues(self):
        page = self.call("/carte")["body"]
        self.call("/carte", self.form(page, action=Action.BUILD_VP.value) | {"quantite": "1"})
        self.call("/envoi", self.form(self.call("/envoi")["body"], tour="1"))
        self.now = FIRST
        advance(self.folder, clock=self.clock)
        page = self.call("/carte")["body"]
        self.assertIn("Rapport T01", page)
        self.assertRegex(page, r'<li class="fait-ok">.*?Construire 1 VP<br><small>Monde \d+')
        self.assertIn("Historique (2 observations)", page)
        old = self.call("/carte?tour=0")["body"]
        self.assertIn("Revenir au tour en cours", old)
        self.assertNotIn('value="ajouter"', old)

    def test_un_tour_passe_garde_l_echeance_et_l_envoi_du_tour_en_cours(self):
        """L'en-tête d'un ancien rapport parle du tour en cours, jamais du tour lu (NBL-D491)."""
        self.now = FIRST
        advance(self.folder, clock=self.clock)
        def header(path):
            body = self.call(path)["body"]
            send, state = re.search(r'<a class="envoyer.*?</a>', body, re.S), re.search(r'<p class="etat">.*?</p>', body, re.S)[0]
            return (send[0] if send else "") + re.sub(r"</?span[^>]*>", "", state)
        old = ("/carte?tour=0", "/bilan?tour=0")
        live = header("/carte")
        self.assertIn("Clôture ", live)
        self.assertIn('class="envoyer rouge"', live)
        self.assertEqual([header(path) for path in old], [live, live])

        self.call("/carte", self.form(self.call("/carte")["body"], action=Action.BUILD_VP.value) | {"quantite": "1"})
        self.call("/envoi", self.form(self.call("/envoi")["body"], tour="2"))
        live = header("/carte")
        self.assertIn("Mes ordres · 1", live)
        self.assertNotIn("rouge", live)
        self.assertEqual([header(path) for path in old], [live, live])
        self.assertNotIn('value="ajouter"', self.call("/carte?tour=0")["body"])  # Le rapport passé reste en lecture seule.

        self.now += timedelta(days=4)  # Échéance passée, tour pas encore calculé.
        live = header("/carte")
        self.assertIn("Tour clos, calcul en cours", live)
        self.assertNotIn("envoyer", live)
        self.assertEqual([header(path) for path in old], [live, live])

    def test_commandes_refusees_avec_un_message(self):
        good = self.form(self.call("/carte")["body"], action=Action.BUILD_VP.value) | {"quantite": "1"}
        for change, text in (({"revision": "9"}, "Le brouillon a changé"), ({"jeton": "x"}, "n’est pas possible"),
                             ({"sujet": "999"}, "n’est pas possible"), ({"quantite": ""}, "Saisie incomplète"),
                             ({"action": "rien"}, "Saisie incomplète"), ({"rapport": "8"}, "n’est pas possible")):
            with self.subTest(change):
                answer = self.call("/carte", good | change)
                self.assertEqual(answer["status"], 200)
                self.assertIn(text, answer["body"])
        self.assertIn("Ordres (0)", self.call("/carte")["body"])
        self.now = FIRST
        self.assertIn("Le tour est clos", self.call("/carte", good)["body"])

    def test_notes_rappels_et_recherche(self):
        view = self.home().knowledge
        here = view.own_fleets[0].world
        page = self.call(f"/carte?monde={here}")["body"]
        note = self.form(page, monde=here) | {"texte": "<i>réserve</i>", "depart": "oui"}
        saved = self.call("/carte/note", note)["body"]
        self.assertIn("&lt;i&gt;réserve", saved)
        self.assertIn('class="cadre sur"', saved)  # Son propre départ se marque tout seul (NBL-D493).
        self.assertNotIn('class="cadre suppose"', saved)
        near = next(w.id for w in view.worlds if w.id != here)
        guess = self.call("/carte/note", self.form(self.call(f"/carte?monde={near}")["body"], monde=near) | {"texte": "", "depart": "oui"})["body"]
        self.assertIn('class="cadre suppose"', guess)
        self.assertIn("Départ supposé, d’après ma note", guess)
        self.assertNotIn("réserve", self.call("/carte", name="Bellatrix")["body"])
        self.assertIn("périmée", self.call("/carte/note", note | {"jeton": "faux"})["body"])
        self.assertIn("n’est pas possible", self.call("/carte/note", note | {"monde": "999"})["body"])

        orders = self.call("/carte?voir=ordres")["body"]
        fleet = view.own_fleets[0].id
        self.assertIn(f"Flotte {fleet} sans ordre.", orders)
        dismissed = self.call("/carte/ecarter", self.form(orders, cle=f"flotte:{fleet}"))["body"]
        self.assertNotIn(f"Flotte {fleet} sans ordre.", dismissed)
        self.assertIn('<details class="pli" open><summary>À vérifier', dismissed)
        back = self.call("/carte/ecarter", self.form(dismissed, cle=""))["body"]
        self.assertIn(f"Flotte {fleet} sans ordre.", back)

        self.assertEqual(self.call(f"/carte?cherche=F{fleet}")["url"], f"/carte?monde={here}&flotte={fleet}")
        self.assertEqual(self.call(f"/carte?cherche=Monde+{here}")["url"], f"/carte?monde={here}")
        self.assertIn("Aucun monde", self.call("/carte?cherche=zzz")["body"])

    def test_suggestion_ajoutee_seulement_sur_demande(self):
        page = self.call("/carte?voir=ordres")["body"]
        self.assertIn("Suggestions", page)
        self.assertIn("Ordres (0)", page)
        chosen = next(f for route, f in self.forms(page) if route == "/carte" and f.get("retour") == "ordres")
        self.assertIn("Ordres (1)", self.call("/carte", chosen)["body"])

    def test_un_monde_inconnu_n_est_ni_montre_ni_confirme(self):
        known = {w.id for w in self.home().knowledge.worlds}
        real = next(str(n) for n in range(1, 61) if str(n) not in known)
        hidden, invented = self.call(f"/carte?monde={real}")["body"], self.call("/carte?monde=999")["body"]
        self.assertNotIn(f'data-monde="{real}"', hidden)
        scrub = lambda page: re.sub(r'value="[0-9a-f]{64}"', "", page)
        self.assertEqual(scrub(hidden), scrub(invented))

    def test_fichier_importe_prive_et_nettoye(self):
        token = self.form(self.call("/fichiers")["body"], fichier="")["jeton"]

        def upload(raw, name="essai.nbt", ticket=token):
            body = (f'--x\r\nContent-Disposition: form-data; name="jeton"\r\n\r\n{ticket}\r\n--x\r\nContent-Disposition: form-data; '
                    f'name="fichier"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode() + raw + b"\r\n--x--\r\n"
            return self.call("/fichiers", body, kind="multipart/form-data; boundary=x")
        before = self.call("/carte")["body"]
        shown = upload(SAMPLE.read_bytes())
        self.assertIn("Fichier importé", shown["body"])
        self.assertIn("Port Royal", self.call(shown["url"] + "&monde=1")["body"])
        self.assertNotIn('value="ajouter"', shown["body"])
        self.assertEqual(self.call(shown["url"], name="Bellatrix")["status"], 404)
        stored = (self.folder / "carnets.sqlite3").read_bytes()
        for secret in (b"Durand", b"exemple.test", b"secret-partie"):
            self.assertNotIn(secret, stored)
        self.assertEqual(before, self.call("/carte")["body"])  # Rien n'entre dans la partie en cours.
        text = upload("Compte rendu\nécrire à a.b@exemple.test".encode("cp1252"), "cr.txt")
        self.assertIn("(adresse retirée)", text["body"])
        self.assertIn("ni un NBT", upload(b"\0\1")["body"])
        self.assertIn("périmée", upload(SAMPLE.read_bytes(), ticket="faux")["body"])
        removal = self.form(self.call("/fichiers")["body"], id=shown["url"].partition("id=")[2])
        self.assertNotIn("essai.nbt", self.call("/fichiers/retirer", removal)["body"])

    def meeting(self):
        """Fait comme si Ariane et Bellatrix s'étaient rencontrées : le départ ne publie aucune rencontre."""
        reading, turning = GameSource.report, GameSource.player_turn

        def met(view):
            other = {"Ariane": "Bellatrix", "Bellatrix": "Ariane"}.get(view.player)
            return replace(view, encounters=(other,)) if other else view

        def report(source, account, turn=None):
            found = reading(source, account, turn)
            view = met(found.knowledge)
            names = found.known_names and replace(found.known_names, names=view.encounters)
            return replace(found, knowledge=view, known_names=names)

        def player_turn(source, account):
            context = turning(source, account)
            return replace(context, knowledge=met(context.knowledge))

        def authorize(source, account, recipients):
            if {self.accounts()[account], *recipients} != {"Ariane", "Bellatrix"}:
                raise PlayerAccessDenied()
        return patch.multiple(GameSource, report=report, player_turn=player_turn, authorize_exchange=authorize)

    def test_joueurs_declarations_et_message_anonyme(self):
        with self.meeting():
            page = self.call("/joueurs")["body"]
            self.assertIn("<h2>Bellatrix</h2>", page)
            self.assertNotIn("Cassiopée", page)
            note = self.form(page, joueur="Bellatrix", confiance="inconnu")
            saved = self.call("/joueurs/note", note | {"confiance": "hostile", "att": "4", "texte": "à surveiller"})["body"]
            self.assertIn('<option value="hostile" selected>', saved)
            self.assertIn("à surveiller", saved)
            self.assertIn("n’est pas possible", self.call("/joueurs/note", note | {"joueur": "Cassiopée"})["body"])
            route, declare = next((r, f) for r, f in self.forms(saved) if r == "/joueurs/declarer")
            done = self.call(route, declare)["body"]
            for text in ("chargement de matières premières", "chargement de populations", "déchargement de populations"):
                self.assertRegex(done, f"Autoriser le {text}<small>Bellatrix")
            self.assertIn("(3)", self.call(route, declare)["body"])  # Une seconde fois n'ajoute rien.

            write = self.form(self.call("/messages")["body"], destinataire="Bellatrix")
            sent = self.call("/messages/anonyme", write | {"message": "Méfiez-vous <de> Deneb"})
            self.assertIn("Message anonyme remis", sent["body"])
            self.assertNotIn("Méfiez-vous", sent["body"])
            got = self.call("/messages", name="Bellatrix")["body"]
            inbox = got.partition("<h2>Messages anonymes</h2>")[2].partition("<form")[0]
            self.assertIn("Méfiez-vous &lt;de&gt; Deneb", inbox)
            self.assertNotIn("Ariane", inbox)
            for name in ("Cassiopée", "Ariane"):
                refused = self.call("/messages/anonyme", write | {"destinataire": name, "message": "x"})
                self.assertIn("n’est pas possible", refused["body"])

    def test_adresse_inconnue_et_en_tetes(self):
        for path, form in (("/ailleurs", None), ("/carte/ailleurs", None), ("/ailleurs", {"operation": "ajouter"})):
            with self.subTest(path=path, form=form):
                unknown = self.call(path, form)
                self.assertEqual(unknown["status"], 404)
                self.assertIn("Page introuvable", unknown["body"])
        page, head = self.call("/carte"), self.call("/carte", method="HEAD")
        self.assertEqual((page["status"], head["status"], head["body"]), (200, 200, ""))
        self.assertEqual(head["headers"]["Content-Length"], str(len(page["body"].encode())))
        for answer in (page, head, unknown):
            self.assertEqual(answer["headers"]["Cache-Control"], "private, no-store")

    def test_conversation_ouverte_puis_poursuivie(self):
        with self.meeting():
            opening = self.form(self.call("/messages")["body"], operation="ouvrir")
            opened = self.call("/messages", opening | {"destinataire": "Bellatrix", "message": "Paix <ou> guerre ?"})
            self.assertIn("Paix &lt;ou&gt; guerre ?", opened["body"])
            thread = opened["url"]
            answer = self.form(self.call(thread, name="Bellatrix")["body"], operation="repondre")
            self.call("/messages", answer | {"message": "La paix."}, name="Bellatrix")
            read = self.call(thread)["body"]
            self.assertLess(read.index("Paix &lt;ou&gt; guerre ?"), read.index("La paix."))

            for path, form in (("/messages", opening | {"destinataire": "Cassiopée", "message": "x"}),  # Jamais rencontrée.
                               ("/messages", opening | {"destinataire": "Bellatrix", "message": "x", "jeton": "faux"}),
                               ("/messages", opening | {"message": "x"}),
                               ("/messages", answer | {"message": "x"})):  # Le jeton de Bellatrix ne sert qu'à Bellatrix.
                with self.subTest(form=form):
                    self.assertEqual(self.call(path, form)["status"], 404)
            self.assertEqual(self.call(thread, name="Cassiopée")["status"], 404)
            self.assertNotIn("guerre", self.call("/messages", name="Cassiopée")["body"])

    def test_recherche_industrie_et_tresor_sans_doute(self):
        """Remarques du 24 décembre : classe connue, crédit de recherche montré, ordre de trésor confirmé et jamais doublé."""
        view = self.home().knowledge
        here = view.own_fleets[0].world
        page = self.call(f"/carte?monde={here}")["body"]
        self.assertIn("Aujourd’hui : niveau 1, avec 0 UP sur", page)
        done = self.call("/carte", self.form(page, action="construire_industrie", sujet=here) | {"quantite": "2"})["body"]
        self.assertNotIn("Votre classe ne figure pas", done)
        done = self.call("/carte", self.form(done, action="rechercher_rad", sujet=here) | {"quantite": "7"})["body"]
        self.assertNotIn("crédit déjà acquis", done)
        self.assertRegex(done, r"7 UP ce tour en RAD : niveau 1, avec [23] UP sur [45] vers le niveau 2\.")
        done = self.call("/carte", self.form(done, action="rechercher_rad", sujet=here) | {"quantite": "20"})["body"]
        self.assertIn("RAD ne dépasse pas le niveau 3", done)
        self.assertRegex(self.call("/envoi")["body"], r"problème.? à corriger")
        self.assertEqual(done.count("ne dépasse pas le niveau 3"), 4)  # Deux ordres, dans la fiche et dans la liste.
        for name in ("Alpha", "Beta"):
            done = self.call("/carte", self.form(done, action="nommer_monde", sujet=here) | {"nom": name})["body"]
        self.assertIn("Beta", done)
        self.assertNotIn("déjà dans votre liste", done)

        load = self.form(done, action="charger_tresor")
        done = self.call("/carte", load)["body"]
        self.assertRegex(done, r'role="status">.*?Ordre ajouté au brouillon.*?Charger')
        self.assertIn("Ordre préparé : Charger", done)
        self.assertFalse([f for _, f in self.forms(done) if f.get("action") == "charger_tresor" and f["operation"] == "ajouter"])
        again = self.call("/carte", load)["body"]
        self.assertIn("déjà dans votre liste", again)
        self.assertIn("Ordres (6)", again)

    def test_recherche_ali_au_dela_du_premier_niveau(self):
        """La garde refusait encore l'ALI 2, que le profil complet sait résoudre."""
        here = self.home().knowledge.own_fleets[0].world
        for turn, amount, level in ((1, 20, 5), (2, 12, 8)):  # Antiquaire : 4 UP par niveau ; 30 MP, puis 10 et la mine.
            page = self.call("/carte", self.form(self.call(f"/carte?monde={here}")["body"], action="rechercher_ali", sujet=here)
                             | {"quantite": str(amount)})["body"]
            self.assertIn(f"{amount} UP ce tour en ALI : niveau {level}", page)
            self.assertIn("Ordres envoyés", self.call("/envoi", self.form(self.call("/envoi")["body"], tour=str(turn)))["body"])
            self.now = FIRST + timedelta(hours=72 * (turn - 1))
            advance(self.folder, clock=self.clock)
            self.assertEqual(self.home().knowledge.turn, turn)


    def test_placement_automatique(self):
        here = self.home().knowledge.own_fleets[0].world
        places = lambda body: re.findall(r'data-monde="(\d+)".*?<rect x="(\d+)" y="(\d+)"', body)
        spots = lambda body: dict(re.findall(r'data-monde="(\d+)".*?class="place"[^>]*>([^<]*)<', body))
        self.assertIn("Placement automatique</a>", self.call("/carte?placer=oui")["body"])
        self.call("/carte/placer", self.form(self.call(f"/carte?placer={here}")["body"], monde=here) | {"x": "9", "y": "4"})
        mine = places(self.call("/carte")["body"])
        page = self.call("/carte?placer=oui&proposer=oui")["body"]
        for said in ("aucune ne traverse un monde", "Rien n’est encore enregistré", "remplace aussi les places que vous avez choisies", "Annuler</a>"):
            self.assertIn(said, page)
        self.assertNotIn(" mobile", page.split('id="panneau"')[0].split("<svg")[1])  # La proposition se garde ou s'annule en entier.
        self.assertNotIn('class="case"', page)
        self.assertEqual(places(self.call("/carte")["body"]), mine)
        form = next(fields for _, fields in self.forms(page) if "places" in fields)
        first = form["places"].split()[0]
        for bad in ("", "999:1:1", first.rsplit(":", 1)[0], first + "0000", "a:b:c:d", form["places"].replace(first, first.split(":")[0] + ":" + form["places"].split()[1].split(":", 1)[1])):
            if bad:
                self.assertNotIn("Carte enregistrée", self.call("/carte/placer", form | {"places": bad})["body"], bad)
        self.assertEqual(places(self.call("/carte")["body"]), mine)
        kept = self.call("/carte/placer", form)["body"]
        self.assertIn("Carte enregistrée", kept)
        self.assertEqual(spots(kept), spots(page))

    def test_simulateur(self):
        page = self.call("/simulateur?a_vc=20&b_vc=15&cas=a")["body"]
        self.assertIn("<td>20 → <strong>20</strong></td>", page)
        self.assertRegex(page, r"<td>15 → <strong>\d</strong></td>")
        self.assertIn("dépasse la place", self.call("/simulateur?a_vc=1&a_cargo=9&cas=a")["body"])
        self.assertEqual(self.call("/simulateur?a_vc=x&cas=a")["status"], 404)

    def test_partie_installee_avant_le_carnet_et_copie(self):
        (self.folder / "carnets.sqlite3").unlink()
        back_up(self.folder, self.folder.parent / "copie1")
        self.assertFalse((self.folder.parent / "copie1" / "carnets.sqlite3").exists())
        self.app = build_site(self.folder, clock=self.clock)
        self.assertEqual(self.call("/carte")["status"], 200)
        back_up(self.folder, self.folder.parent / "copie2")
        self.assertTrue((self.folder.parent / "copie2" / "carnets.sqlite3").exists())

    def test_connexion_sans_envoi_et_deconnexion(self):
        self.app = build_site(self.folder, clock=self.clock, mail=False)
        page = self.raw("/connexion")["body"]
        self.assertIn("<title>Nebula · Se connecter</title>", page)
        self.assertIn('name="motdepasse"', page)  # Se connecter ne dépend pas des courriels.
        page = self.raw("/mot-de-passe-oublie")["body"]
        self.assertIn("coupé", page)
        self.assertNotIn("Recevoir un lien", page)
        self.assertIn("<title>Nebula · Lien périmé</title>", self.raw("/entrer?jeton=x")["body"])
        self.call("/carte")
        self.raw("/deconnexion", b"", cookie=self.cookies["Ariane"])
        self.assertEqual(self.raw("/carte", cookie=self.cookies["Ariane"])["status"], 303)

    def test_deplacer_les_mondes(self):
        view = self.home().knowledge
        here = view.own_fleets[0].world
        self.assertNotIn('class="case"', self.call("/carte")["body"])
        page = self.call("/carte?placer=oui")["body"]
        self.assertIn('class="case"', page)
        page = self.call(f"/carte?placer={here}")["body"]
        first = unescape(re.search(r'<a class="case"[^>]* href="([^"]*)"', page)[1])
        preview = self.call(first)["body"]
        self.assertNotIn("Carte enregistrée", preview)
        self.assertEqual(self.call(f"/carte?placer={here}")["body"].count('class="case"'), page.count('class="case"'))
        form = self.form(preview, monde=here, x=re.search(r"x=(-?\d+)", first)[1])
        self.assertIn("Carte enregistrée", self.call("/carte/placer", form)["body"])
        places = lambda body: re.findall(r'data-monde="(\d+)".*?<rect x="(\d+)" y="(\d+)"', body)
        kept = places(self.call("/carte")["body"])
        self.assertNotEqual(kept, places(self.call("/carte", name="Bellatrix")["body"]))
        note = self.form(self.call(f"/carte?monde={here}")["body"], monde=here) | {"texte": "base"}
        self.assertEqual(places(self.call("/carte/note", note)["body"]), kept)  # Une note ne déplace rien.
        self.assertEqual(self.call(f"/carte?placer={here}&x=50&y=a")["status"], 200)
        spot = lambda body, ident: re.search(rf'data-monde="{ident}".*?class="place"[^>]*>(-?\d+) ; (-?\d+)<', body).groups()
        page = self.call(f"/carte?placer={here}")["body"]
        other = next(w.id for w in view.worlds if w.id != here)
        taken = dict(zip("xy", spot(page, other)))
        for bad, said in ((taken, "déjà occupée"), ({"x": "100"}, "nombres entiers"), ({"x": "a"}, "nombres entiers"), ({"x": ""}, "nombres entiers"),
                          ({"monde": "999"}, "avis"), ({"jeton": "faux"}, "avis")):
            answer = self.call("/carte/placer", form | bad)["body"]
            self.assertNotIn("Carte enregistrée", answer)
            self.assertIn(said, answer)
            if "monde" not in bad and "jeton" not in bad:
                self.assertIn(f"Monde {here} choisi", answer)  # Le mode reste ouvert pour corriger.
        self.assertIn("déjà occupée", self.call(f"/carte?placer={here}&x={taken['x']}&y={taken['y']}")["body"])
        self.assertEqual(places(self.call("/carte")["body"]), kept)
        far = self.call("/carte/placer", form | {"x": "12", "y": "-7"})["body"]  # Coordonnées entrées, hors des cases montrées.
        self.assertIn("Carte enregistrée", far)
        self.assertEqual(spot(far, here), ("12", "-7"))
        self.assertEqual(spot(far, other), (taken["x"], taken["y"]))
        self.assertNotIn('class="place"', self.call("/carte")["body"])
        self.call("/carte/placer", self.form(preview, automatique="oui"))
        self.assertNotEqual(places(self.call("/carte")["body"]), kept)
        self.assertIn("base", self.call(f"/carte?monde={here}")["body"])


class DurableAmountTests(unittest.TestCase):
    def test_dechargement_de_pc_avec_quantite(self):
        """Le brouillon durable refusait la quantité que le formulaire « Décharger des PC » propose."""
        with TemporaryDirectory() as folder:
            store = DurableDraftStore.create(Path(folder) / "brouillons.sqlite3")
            view = Knowledge("p", "moi", 1, 1, (), (), ())
            draft = store.read("a", view)
            order = Order("en-attente", "moi", Action.UNLOAD_PC, "101", None, 3)
            store.change("a", view, revision=draft.revision, token=draft.token, operation="ajouter", order=order)
            self.assertEqual(store.read("a", view).orders[0].amount, 3)


if __name__ == "__main__":
    unittest.main()
