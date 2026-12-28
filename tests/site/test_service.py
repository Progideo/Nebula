"""Départ à sept classes, dossier de partie, horloge, site et copie (NBL-D344, NBL-D345 et NBL-D402). Aucun courriel
réel."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event, Timer
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

from nebula.comptes.access import AccessStore
from nebula.comptes.courier import MailServerDown, deliver_mail
from nebula.creation.first_turn import pilot_reports, pilot_snapshot
from nebula.creation.galaxy import distances
from nebula.creation.launch import Seat, prepare_start, treasure_catalogue
from nebula.creation.treasure_setup import place_treasures
from nebula.partie.durable import DurabilityError
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.research import CLASSES
from nebula.regles.state_checks import _check_snapshot
from nebula.regles.treasure_inventory import TreasureLocation
from nebula.service import main, serve
from nebula.site.backups import back_up
from nebula.site.game_folder import (
    Settings, _next_deadline, advance, build_site, create_game, entry_link, run_clock, status,
)
from nebula.site.game_source import GameSource
from tests.aides.connexion import PASSWORD, chosen


ROLES = sorted(CLASSES)
URL = "https://nebula.exemple.test"
START = datetime(2027, 1, 10, 20, tzinfo=timezone.utc)
STEP = timedelta(hours=72)
PLAYERS = tuple({"courriel": f"joueur{i}@exemple.test", "pseudonyme": f"Joueur {i}", "classe": role, "tour_final": 10}
                for i, role in enumerate(ROLES))


class LaunchTests(unittest.TestCase):
    def seats(self, count):
        return tuple(Seat(f"c{i}", f"J{i}", ROLES[i % 7]) for i in range(count))

    def test_departs_valides_et_reproductibles(self):
        for count in (7, 9, 24):
            with self.subTest(joueurs=count):
                start, setup = prepare_start("essai", self.seats(count), seed=count)
                self.assertEqual((start, setup), prepare_start("essai", self.seats(count), seed=count))
                self.assertEqual(len(start.worlds), 21 * count)
                treasures = place_treasures(setup, start)
                self.assertEqual(len(treasures), len(treasure_catalogue(count)))
                neutral = {w.id for w in start.worlds if w.owner is None and w.kind == "ordinaire"}
                self.assertTrue(all(t.location is TreasureLocation.WORLD and t.holder in neutral for t in treasures))
                _check_snapshot(pilot_snapshot(start, COMPLETE_PROFILE, "v1", treasures))
                self.assertEqual(sum(w.black_hole for w in start.galaxy.worlds), round(0.85 * count))
                for home in start.galaxy.starts:
                    jumps = list(distances(start.galaxy, home).values())
                    self.assertEqual((jumps.count(1), jumps.count(2)), (3, 7))
                    self.assertGreaterEqual(jumps.count(3), 7)
                width, height = start.galaxy.spec.width, start.galaxy.spec.height
                cells = {w.id: w.position for w in start.galaxy.worlds}
                for world in start.galaxy.worlds:  # Toutes les liaisons suivent une ligne, une colonne ou une diagonale.
                    for other in world.links:
                        dx, dy = (abs(a - b) for a, b in zip(world.position, cells[other]))
                        dx, dy = min(dx, width - dx), min(dy, height - dy)
                        self.assertTrue(not dx or not dy or dx == dy)

    def test_departs_des_parties_d_origine(self):
        start, setup = prepare_start("essai", self.seats(8), seed=2)
        state = pilot_snapshot(start, COMPLETE_PROFILE, "v1", place_treasures(setup, start))
        role = {p.id: p.role for p in state.players}
        homes = {role[w.owner]: w for w in state.worlds if w.owner is not None}
        # `placement-tresors/2` : chaque trésor est sur un monde neutre qui n'est pas un trou noir, jamais sur une flotte.
        neutral = {w.id for w in state.worlds if w.owner is None and w.kind == "ordinaire"}
        self.assertEqual(len(state.treasures), len(setup.catalogue))
        self.assertTrue(all(t.location is TreasureLocation.WORLD and t.holder in neutral for t in state.treasures))
        self.assertEqual({r: w.population for r, w in homes.items()}, {r: 40 if r == "robotron" else 50 for r in ROLES})
        self.assertTrue(all((w.cap, w.industries, w.mp, w.mining_capacity, w.vi, w.vp) == (100, 30, 30, 2, 1, 1)
                            for w in homes.values()))
        self.assertEqual(state.robots, (homes["robotron"].id,))
        self.assertEqual([(c.world, c.count) for c in state.converts], [(homes["missionnaire"].id, 50)])
        self.assertTrue(all(f.vc == f.vt == 0 for f in state.fleets))
        # En guerre, comme dans les parties d'origine (NBL-D429).
        self.assertFalse(any(f.peaceful for f in state.fleets))
        neutral = [w for w in state.worlds if w.owner is None and w.kind == "ordinaire"]
        self.assertTrue(all(1 <= w.population <= w.cap <= 500 and w.mp <= 7 and w.mining_capacity <= 9
                            and w.industries <= 4 and (w.industries or not w.vi + w.vp) for w in neutral))
        views = {role[r.knowledge.player]: next(w.details for w in r.knowledge.worlds if w.details is not None)
                 for r in pilot_reports(start, state)}
        self.assertTrue(all(f.peaceful is False for r in pilot_reports(start, state) for f in r.knowledge.own_fleets))
        self.assertEqual((views["robotron"].robots, views["missionnaire"].converts), (40, 50))
        self.assertEqual((views["empereur"].possession_turns, views["empereur"].active), (0, 30))

    def test_nombre_de_mondes_borne(self):
        self.assertEqual(len(prepare_start("essai", self.seats(7), worlds=112, seed=1)[0].worlds), 112)
        for worlds in (60, 111, 211):
            with self.assertRaisesRegex(ValueError, "mondes_par_joueur"):
                prepare_start("essai", self.seats(7), worlds=worlds)

    def test_les_numeros_ne_trahissent_pas_la_carte(self):
        starts = [prepare_start("essai", self.seats(7), seed=seed)[0] for seed in range(6)]
        self.assertGreater(len({frozenset(w.id for w in s.galaxy.worlds if w.black_hole) for s in starts}), 4)
        first, last, homes, beside = {str(i) for i in range(1, 8)}, {str(i) for i in range(141, 148)}, 0, 0
        for start in starts:
            self.assertEqual({w.id for w in start.worlds}, {str(i) for i in range(1, 148)})
            homes += len(first & set(start.galaxy.starts))
            beside += sum(w.id in last and bool(set(w.links) & set(start.galaxy.starts)) for w in start.galaxy.worlds)
        self.assertLess(homes, 6 * 7 // 4)  # Dans l'ordre de création, les départs seraient les 42 premiers numéros.
        self.assertLess(beside, 6 * 7 * 3 // 4)

    def test_tresors_selon_le_nombre_de_joueurs(self):
        sizes = {players: len(treasure_catalogue(players)) for players in range(7, 25)}
        self.assertEqual((sizes[7], sizes[12], sizes[19], sizes[20], sizes[24]), (74, 109, 172, 200, 200))
        self.assertEqual([len(treasure_catalogue(n, thing=False)) for n in (7, 24)], [73, 199])
        self.assertTrue(all(0.39 <= size / (21 * players) <= 0.51 for players, size in sizes.items()), sizes)

    def test_une_flotte_ne_nomme_pas_le_depart_de_son_joueur(self):
        start, _ = prepare_start("essai", self.seats(7), seed=1)
        self.assertEqual({f.id for f in start.fleets}, {str(101 + i) for i in range(len(start.fleets))})
        for report in start.reports:
            view = report.knowledge
            self.assertEqual({f.id for f in view.own_fleets}, {f.id for f in start.fleets if f.owner == view.player})
            self.assertEqual(len(view.own_fleets), 5)
        homes = {f.owner: f.world for f in start.fleets if f.owner is not None}
        self.assertLess(sum(f.id == f.world for f in start.fleets), len(homes))  # Une coïncidence, jamais une règle.

    def test_tirage_secret_par_defaut(self):
        self.assertNotEqual(prepare_start("essai", self.seats(7))[0].galaxy, prepare_start("essai", self.seats(7))[0].galaxy)

    def test_classes_et_nombre_exiges(self):
        for seats in (self.seats(6), self.seats(25), (*self.seats(6), Seat("c6", "J6", ROLES[0]))):
            with self.assertRaisesRegex(ValueError, "sept_classes"):
                prepare_start("essai", seats)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.folder = self.root / "partie"
        self.now = START - timedelta(days=5)
        self.create()

    def clock(self):
        return self.now

    def create(self, folder=None, url=URL, **options):
        create_game(folder or self.folder, Settings("essai", url, 72), options.pop("players", PLAYERS), START,
                    clock=self.clock, seed=3, **options)

    def mails(self):
        found = []
        deliver_mail(AccessStore.reopen(self.folder / "comptes.sqlite3", clock=self.clock), found.append)
        return found

    def call(self, app, path, form=None, cookie="", query=""):
        body = b"" if form is None else urlencode(form).encode()
        seen = {}

        def start(state, headers, *_):
            seen.update(status=int(state[:3]), headers=headers)
        environ = {"REQUEST_METHOD": "GET" if form is None else "POST", "PATH_INFO": path, "QUERY_STRING": query,
                   "CONTENT_LENGTH": str(len(body)), "CONTENT_TYPE": "application/x-www-form-urlencoded",
                   "SCRIPT_NAME": "", "wsgi.input": BytesIO(body), "HTTP_COOKIE": cookie}
        seen["body"] = b"".join(app(environ, start)).decode()
        return seen

    def login(self, app, token):
        entered = self.call(app, "/entrer", chosen(token))
        self.assertEqual(entered["status"], 303)
        return dict(entered["headers"])["Set-Cookie"].split(";")[0]

    def test_du_courriel_au_rapport_puis_au_tour_suivant(self):
        welcome = self.mails()
        self.assertEqual(len(welcome), 7)
        self.assertIn(URL, welcome[0].body)
        app = build_site(self.folder, clock=self.clock)
        self.assertEqual(self.call(app, "/sante")["body"], "ok")
        self.assertEqual(self.call(app, "/rapport")["status"], 303)
        (mail,) = [m for m in welcome if m.address == "joueur2@exemple.test"]
        self.login(app, re.search(r"jeton=(\S+)", mail.body).group(1))  # Le courriel d'accueil suffit pour choisir son mot de passe.
        entered = self.call(app, "/connexion", {"adresse": "Joueur2@exemple.test", "motdepasse": PASSWORD})
        cookie = dict(entered["headers"])["Set-Cookie"].split(";")[0]
        self.assertEqual(self.mails(), [])
        self.assertEqual(dict(self.call(app, "/", cookie=cookie)["headers"])["Location"], "/carte")
        home = self.call(app, "/carte", cookie=cookie)
        self.assertEqual(home["status"], 200)
        self.assertIn("Joueur 2", home["body"])
        self.assertNotIn("Joueur 3", home["body"])
        for path in ("/envoi", "/joueurs", "/messages", "/simulateur", "/fichiers"):
            self.assertEqual(self.call(app, path, cookie=cookie)["status"], 200, path)
        self.assertEqual(status(self.folder, clock=self.clock), "tour=1 cloture=2027-01-10T20:00+00:00 depots=0/7")
        self.now = START
        self.assertEqual(advance(self.folder, clock=self.clock), 7)
        self.assertEqual(advance(self.folder, clock=self.clock), 0)
        self.assertIn("tour=2 cloture=2027-01-13T20:00", status(self.folder, clock=self.clock))
        self.assertTrue(all("rapport du tour 1" in m.subject for m in self.mails()))
        self.assertEqual(self.call(app, "/carte", cookie=cookie, query="tour=1")["status"], 200)

    def test_les_lectures_partagent_un_etat_a_jour(self):
        source = GameSource(self.folder / "partie.sqlite3", self.clock)
        account = AccessStore.reopen(self.folder / "comptes.sqlite3", clock=self.clock).invite("joueur1@exemple.test")
        self.assertIs(source._current(), source._current())
        self.assertIsNone(source.receipt(account, 1))
        source.submit(account, 1, ())
        self.assertIsNotNone(source.receipt(account, 1))
        self.now = START
        advance(self.folder, clock=self.clock)
        self.assertEqual((source.report(account).knowledge.turn, source.player_turn(account).number), (1, 2))

    def test_depot_quand_la_partie_est_occupee(self):
        source = GameSource(self.folder / "partie.sqlite3", self.clock)
        account = AccessStore.reopen(self.folder / "comptes.sqlite3", clock=self.clock).invite("joueur1@exemple.test")
        with closing(sqlite3.connect(self.folder / "partie.sqlite3", isolation_level=None, check_same_thread=False)) as db:
            db.execute("BEGIN IMMEDIATE")
            release = Timer(6, db.rollback)  # Plus que le délai habituel de SQLite.
            release.start()
            source.submit(account, 1, ())
            release.join()
        self.assertIsNotNone(source.receipt(account, 1))
        app = build_site(self.folder, clock=self.clock)
        cookie = self.login(app, entry_link(self.folder, "Joueur 1", clock=self.clock).partition("jeton=")[2])
        page = self.call(app, "/envoi", cookie=cookie)["body"]
        send = page[page.index('action="/envoi"'):].partition("</form>")[0]
        form = {**dict(re.findall(r'name="(rapport|tour|revision|jeton)" value="([^"]*)"', send)), "confirmer_vide": "oui"}
        with patch.object(GameSource, "submit", side_effect=DurabilityError("ecriture_impossible")):
            busy = self.call(app, "/envoi", form, cookie=cookie)
        self.assertEqual(busy["status"], 503)
        self.assertIn("brouillon est conservé", busy["body"])

    def test_partie_menee_a_son_terme_puis_arretee(self):
        for _ in range(12):
            self.now += STEP
            advance(self.folder, clock=self.clock)
        self.assertEqual(status(self.folder, clock=self.clock), "tour=10 termine")
        app = build_site(self.folder, clock=self.clock)
        cookie = self.login(app, entry_link(self.folder, "Joueur 0", clock=self.clock).partition("jeton=")[2])
        for path in ("/envoi", "/messages"):  # Plus rien à envoyer, et les échanges sont fermés.
            self.assertEqual(self.call(app, path, cookie=cookie)["status"], 303, path)
        for path in ("/carte", "/joueurs", "/simulateur", "/fichiers"):
            self.assertEqual(self.call(app, path, cookie=cookie)["status"], 200, path)

    def test_apres_une_panne_il_reste_un_demi_tour(self):
        for late, expected in ((timedelta(hours=1), STEP), (timedelta(hours=36), STEP),
                               (timedelta(hours=37), 2 * STEP), (timedelta(days=30), 11 * STEP)):
            with self.subTest(late=late):
                self.assertEqual(_next_deadline(START, 72, START + late), START + expected)

    def test_copie_en_marche_utilisable(self):
        copy = self.root / "copie"
        back_up(self.folder, copy)
        self.now = START
        advance(self.folder, clock=self.clock)
        self.assertIn("tour=1", status(copy, clock=self.clock))
        advance(copy, clock=self.clock)
        self.assertIn("tour=2", status(copy, clock=self.clock))
        with self.assertRaisesRegex(ValueError, "dossier_existant"):
            back_up(self.folder, copy)

    def test_creation_refusee_sans_rien_laisser(self):
        before = sorted(p.name for p in self.root.iterdir())
        cases = (({"players": PLAYERS[:6]}, "sept_classes"), ({"url": "http://exemple.test/?a"}, "adresse_publique"),
                 ({"players": ({**PLAYERS[0], "courriel": "x"}, *PLAYERS[1:])}, "adresse_invalide"))
        for change, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.create(self.root / "autre", **change)
        with self.assertRaisesRegex(ValueError, "dossier_existant"):
            self.create()
        self.now = START
        with self.assertRaisesRegex(ValueError, "calendrier_invalide"):
            self.create(self.root / "autre")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), before)

    def test_deux_joueurs_ne_partagent_pas_une_adresse(self):
        with self.assertRaises(ValueError):
            self.create(self.root / "autre", players=({**PLAYERS[0], "courriel": PLAYERS[1]["courriel"]}, *PLAYERS[1:]))

    def test_horloge_survit_a_une_erreur_et_envoie(self):
        stop, sent, calls = Event(), [], []

        def failing(folder, clock):
            calls.append(folder)
            if len(calls) == 2:
                stop.set()
            raise RuntimeError("panne")
        with patch("nebula.site.game_folder.advance", failing), self.assertLogs("nebula", "ERROR"):
            run_clock(self.folder, sent.append, stop, clock=self.clock, mail_every=0, turn_every=0)
        self.assertEqual((len(calls), len(sent)), (2, 7))
        with closing(sqlite3.connect(self.folder / "comptes.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM mail").fetchone(), (0,))

    def test_serveur_en_panne_pas_d_insistance(self):
        tries = []

        def send(mail):
            tries.append(mail)
            raise MailServerDown()

        class Waits(Event):
            count = 0

            def wait(self, timeout=None):
                self.count += 1
                if self.count == 5:
                    self.set()
        stop = Waits()
        with self.assertLogs("nebula", "ERROR"):
            run_clock(self.folder, send, stop, clock=self.clock)
        self.assertEqual(len(tries), 1)  # Un seul essai, malgré cinq tours de boucle.

    def test_le_serveur_transmet_l_adresse_du_visiteur(self):
        # Le vrai serveur n'est installé que dans le conteneur : ici, seul le réglage donné est vérifié.
        listen = Mock()
        with patch.dict("sys.modules", waitress=Mock(serve=listen)), patch("nebula.service.signal"), \
                patch("nebula.service.run_clock"), self.assertLogs("nebula", "WARNING"):
            serve(self.folder, "127.0.0.1", 8000, {})
        self.assertIs(listen.call_args.kwargs["clear_untrusted_proxy_headers"], False)

    def test_l_image_contient_tous_les_fichiers_du_service(self):
        """`.dockerignore` n'admet que des fichiers nommés : un fichier de données oublié ne manquerait qu'en ligne."""
        root = Path(__file__).resolve().parents[2]
        admitted = [line[1:] for line in (root / ".dockerignore").read_text("utf-8").splitlines() if line.startswith("!")]
        for path in (root / "src/nebula").rglob("*"):
            if path.is_file() and not path.name.startswith(".") and "__pycache__" not in path.parts:
                name = path.relative_to(root).as_posix()
                self.assertTrue(any(PurePosixPath(name).match(pattern) for pattern in admitted), name)

    def test_ligne_de_commande(self):
        players = self.root / "joueurs.json"
        players.write_text(json.dumps(PLAYERS), "utf-8")
        target = self.root / "autre"
        with patch("sys.stdout") as out, patch("sys.stderr"):
            self.assertEqual(main(["creer", str(target), "--joueurs", str(players), "--adresse", URL,
                                   "--premier-tour", "2099-01-01T20:00:00+00:00"]), 0)
            self.assertEqual(main(["lien", str(target), "Joueur 1"]), 0)
            self.assertEqual(main(["lien", str(target), "Personne"]), 1)
            with patch("nebula.site.game_folder.prepare_start", wraps=prepare_start) as prepared:  # NBL-D467
                for name, option in (("avec", ()), ("sans", ("--sans-la-chose",))):
                    self.assertEqual(main(["creer", str(self.root / name), "--joueurs", str(players), "--adresse", URL,
                                           "--premier-tour", "2099-01-01T20:00:00+00:00", *option]), 0)
            self.assertEqual([call.kwargs["thing"] for call in prepared.call_args_list], [True, False])
            players.write_text('[{"courriel": "a@b.c"}]', "utf-8")
            self.assertEqual(main(["creer", str(self.root / "x"), "--joueurs", str(players), "--adresse", URL,
                                   "--premier-tour", "2099-01-01T20:00:00+00:00"]), 1)
        self.assertIn(f"{URL}/entrer?jeton=", "".join(str(c.args[0]) for c in out.write.call_args_list))


if __name__ == "__main__":
    unittest.main()
