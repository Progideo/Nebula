"""Le joueur reste dans sa partie, guidé sur les vrais écrans du hall jusqu’au classement."""

from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from html import escape, unescape
from io import BytesIO
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from nebula.ecrans.board_web import _SCREENS
from nebula.partie.annexes import Annexes
from nebula.partie.draft_route import encode_path
from nebula.partie.durable import DurabilityError
from nebula.regles.orders import RouteOrder
from nebula.site.lobby_records import Rules
from nebula.site.site import Site
from nebula.tutoriel.scenario import ACCOUNT
from nebula.tutoriel.scenarios import general
from tests.aides.connexion import chosen


BASE = "/tutoriel/general"


def form(html, action, contains=""):
    matches = re.findall(f'<form [^>]*action="{BASE}/{action}"[^>]*>(.*?)</form>', html, re.S)
    content = next(entry for entry in matches if contains in entry)
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', content))


def guide(html):
    return html.split('<header id="entete">', 1)[1].split("</header>", 1)[0].split('id="tutoriel"', 1)[1]


class ScreenTests(unittest.TestCase):
    def setUp(self):
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name) / "site"
        self.site = Site.create(self.root, "https://exemple.test", "gestion@exemple.test")
        self.app = self.site.app(mail=False)
        self.cookie = self.login("pilote")
        self.files = self.root / "tutoriels"

    def call(self, path, fields=None, cookie=None, method=None):
        request = urlsplit(path)
        data = b"" if fields is None else urlencode(fields).encode()
        received = []
        env = {"REQUEST_METHOD": method or ("GET" if fields is None else "POST"),
               "PATH_INFO": request.path, "QUERY_STRING": request.query, "SCRIPT_NAME": "",
               "REMOTE_USER": "usurpateur", "HTTP_COOKIE": self.cookie if cookie is None else cookie,
               "CONTENT_TYPE": "application/x-www-form-urlencoded", "CONTENT_LENGTH": str(len(data)),
               "wsgi.input": BytesIO(data)}
        result = b"".join(self.app(env, lambda status, hdr: received.append((int(status[:3]), dict(hdr)))))
        (status, headers), = received
        if method != "HEAD":
            self.assertEqual(len(result), int(headers["Content-Length"]))
        return status, headers, result.decode()

    def login(self, name):
        link = self.site.entry_link(f"{name}@exemple.test")
        token = parse_qs(urlsplit(link).query)["jeton"][0]
        status, headers, _ = self.call("/entrer", chosen(token), cookie="")
        self.assertEqual(status, 303)
        return headers["Set-Cookie"].split(";")[0]

    def screen(self, path="/carte", cookie=None):
        status, headers, text = self.call(BASE + path, cookie=cookie)
        self.assertEqual(status, 200, path)
        self.assertEqual(text.count('id="tutoriel"'), 1)
        self.assertIn("Tutoriel", guide(text))
        policy = headers["Content-Security-Policy"]
        self.assertNotIn("unsafe-inline", policy)
        self.assertNotIn(" style=", guide(text))
        for style in re.findall("<style>(.*?)</style>", text, re.S):
            self.assertIn("sha256-" + b64encode(sha256(style.encode()).digest()).decode(), policy)
        return text

    def post(self, action, fields, cookie=None):
        status, headers, _ = self.call(BASE + "/" + action, fields, cookie)
        self.assertEqual(status, 303, action)
        return headers["Location"].removeprefix(BASE)

    def start(self, cookie=None):
        conditions = self.screen("/conditions", cookie)
        self.assertEqual(self.post("demarrer", form(conditions, "demarrer"), cookie), "/carte")
        return self.screen(cookie=cookie)

    def play(self, text):
        return self.screen(self.post("jouer", form(text, "jouer")))

    def prepare(self, order):
        fields = form(self.screen("/envoi"), "envoi")
        fields.pop("tour")
        fields.update(operation="ajouter", action=order.action.value, sujet=order.subject)
        if isinstance(order, RouteOrder):
            fields["chemin"] = encode_path(order.path)
        if order.target:
            fields["cible"] = order.target
        if order.amount:
            fields["quantite"] = order.amount
        target = self.post("carte", fields)
        self.assertIn("avis=ajoute", target)
        return self.screen(target)

    def send(self):
        sent = self.post("envoi", form(self.screen("/envoi"), "envoi"))
        self.assertIn("avis=envoye", sent)
        return self.screen(sent)

    def follow(self, page, target):
        link, = re.findall(r'<a class="principal suivante" href="([^"]+)">Étape suivante<svg', guide(page))
        self.assertEqual(unescape(link), BASE + target)
        return self.screen(target)

    def test_decouvrir_le_jeu_et_les_commandes_avant_de_choisir_de_jouer(self):
        for path in ("/tutoriel", BASE, BASE + "/carte", BASE + "/envoi"):
            status, headers, _ = self.call(path)
            self.assertEqual(status, 303)
            self.assertEqual(headers["Location"], BASE + "/introduction")
        welcome = self.screen("/introduction")
        self.assertIn("Bienvenue dans Nebula", welcome)
        self.assertIn(escape(general.STORY), welcome)
        self.assertIn(f'href="{BASE}/reperes"', welcome)
        controls = self.screen("/reperes")
        for label in ("Carte", "Mes ordres", "Compte rendu", "Prêt à jouer", "Pas maintenant"):
            self.assertIn(label, controls)
        self.assertIn(f'href="{BASE}/conditions"', controls)
        for page in (welcome, controls):
            self.assertNotIn(f'action="{BASE}/demarrer"', page)
        conditions = self.screen("/conditions")
        self.assertIn("Votre partie", conditions)
        self.assertIn("Empereur", conditions)
        self.assertIn(f"{general.TURNS} tours", conditions)
        self.assertIn(escape(general.FIRST_TURN), conditions)
        self.assertRegex(conditions, f'<form [^>]*method="post"[^>]*action="{BASE}/demarrer"')
        self.assertEqual(form(conditions, "demarrer")["tour"], "0")
        self.assertFalse(list(self.files.rglob("partie.sqlite3")))
        self.assertIn("Tour 1/6", guide(self.start()))

    def test_le_demarrage_refuse_un_jeton_etranger_perime_ou_rejoue(self):
        url = BASE + "/demarrer"
        self.assertEqual(self.call(BASE + "/conditions", cookie="")[1]["Location"], "/connexion")
        self.assertEqual(self.call(url)[0], 405)
        fields = form(self.screen("/conditions"), "demarrer")
        other = self.login("second")
        self.assertEqual(self.call(url, fields, other)[0], 403)
        for bad in ({"tour": 0}, dict(fields, tour=1), dict(fields, jeton="invalide"), dict(fields, compte="autre")):
            self.assertEqual(self.call(url, bad)[0], 403)
        self.app = Site(self.root).app(mail=False)
        self.assertEqual(self.call(url, fields)[0], 403)
        self.assertFalse(list(self.files.rglob("partie.sqlite3")))
        current = form(self.screen("/conditions"), "demarrer")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = pool.map(lambda _: self.call(url, current)[0], range(2))
        self.assertEqual(sorted(results), [303, 403])
        self.assertEqual(len(list(self.files.rglob("partie.sqlite3"))), 1)
        self.assertIn("Tour 1/6", guide(self.screen()))

    def test_revoir_la_presentation_preserve_le_brouillon_et_le_tour(self):
        self.play(self.start())
        self.prepare(replace(general.advice(2)[2], subject="1"))
        for path in ("/introduction", "/reperes", "/conditions"):
            self.assertNotIn(f'action="{BASE}/demarrer"', self.screen(path))
        self.assertEqual(self.call("/tutoriel")[1]["Location"], BASE + "/carte")
        resumed = self.screen()
        self.assertIn("Tour 2/6", guide(resumed))
        self.assertIn("Mes ordres · 1", resumed)

    def test_parcours_par_les_formulaires_et_les_lectures(self):
        text = self.start()
        self.assertIn("monde 1", guide(text))
        for number in range(1, general.TURNS + 1):
            if number == 1:
                text = self.follow(text, "/carte?monde=1")
            if number == 2:
                self.assertIn("92 points", guide(text))
                text = self.follow(text, "/carte?monde=2")
                self.assertIn("Comparez les mines", guide(text))
                text = self.follow(text, "/carte?monde=2&flotte=101")
            if number == 6:
                text = self.follow(text, "/carte?monde=2")
            for order in general.advice(number):
                self.assertNotIn("Étape suivante", guide(text))
                before = guide(text).split("</summary>")[0]
                text = self.prepare(order)
                self.assertNotEqual(guide(text).split("</summary>")[0], before)
            self.assertIn("Relisez et envoyez", guide(text))
            sent = self.send()
            self.assertIn("Envoi reçu", guide(sent))
            text = self.play(sent)
        self.assertIn("637 points", guide(text))
        self.assertIn("101 et 112 ont tiré", guide(text))
        self.assertIn("monde 4", guide(text))
        self.assertNotIn("Jouer le tour", guide(text))
        self.assertIn("Voir les parties ouvertes", guide(self.screen("/revoir")))
        self.assertEqual(self.call("/tutoriel")[1]["Location"], BASE + "/classement")

    def test_les_lectures_attendent_la_suite_meme_apres_actualisation_et_reprise(self):
        opening = self.start()
        self.assertIn("Rien à construire", guide(opening))
        self.call(BASE + "/carte?monde=1", method="HEAD")
        first = self.follow(self.screen(), "/carte?monde=1")
        self.assertIn("Envoyez un habitant sur le monde 2", guide(first))
        self.assertIn("Mes ordres · 0", first)
        for order in general.advice(1):
            self.prepare(order)
        self.play(self.send())
        self.screen("/bilan?tour=0")
        self.screen("/carte?monde=2&tour=0")
        self.app = Site(self.root).app(mail=False)
        report = self.screen("/bilan")
        self.assertIn("92 points", guide(report))
        self.follow(report, "/carte?monde=2")
        self.assertIn("Comparez les mines", guide(self.screen("/carte?monde=2")))
        self.app = Site(self.root).app(mail=False)
        fleet = self.follow(self.screen(), "/carte?monde=2&flotte=101")
        self.assertIn("Chargez 6 MP", guide(fleet))
        self.assertNotIn("Étape suivante", guide(fleet))

    def test_un_ordre_prepare_depuis_la_fiche_initiale_fait_avancer_sans_clic_en_plus(self):
        self.start()
        first, second, *_ = general.advice(1)
        self.assertIn("Envoyez un autre habitant", guide(self.prepare(first)))
        self.assertIn("habitant sur le monde 8", guide(self.prepare(second)))
        self.assertIn("Construisez 8 VC", guide(self.prepare(general.advice(1)[2])))
        self.app = Site(self.root).app(mail=False)
        self.assertIn("Construisez 8 VC", guide(self.screen()))
        fields = form(self.screen("/envoi"), "envoi")
        fields.pop("tour")
        back = self.post("carte", dict(fields, operation="enlever", ordre="o001"))
        self.assertIn("Envoyez un habitant sur le monde 2", guide(self.screen(back)))
        self.assertIn("Construisez 8 VC", guide(self.prepare(first)))

    def test_un_autre_ordre_ne_valide_pas_la_consigne_et_reste_au_brouillon(self):
        self.start()
        first, second, *_ = general.advice(1)
        for order in (second, replace(first, amount=2)):
            text = self.prepare(order)
            self.assertIn("Envoyez un habitant sur le monde 2", guide(text))
            self.assertNotIn("Étape suivante", guide(text))
        self.assertIn("Mes ordres · 2", text)
        correct = self.prepare(first)
        self.assertIn("Mes ordres · 3", correct)
        self.assertIn("habitant sur le monde 8", guide(correct))

    def test_sans_conquete_la_fleche_quitte_le_rapport_sans_jouer_le_tour(self):
        report = self.play(self.start())
        self.assertIn("aucun monde", guide(report))
        self.assertIn("Adaptez votre plan", guide(report))
        card = self.follow(report, "/carte")
        self.assertIn("Tour 2/6", guide(card))
        self.assertIn("Votre brouillon est vide", guide(card))
        self.assertNotIn("Étape suivante", guide(card))
        self.assertIn("Refaire le tour précédent", guide(card))

    def test_quantite_vide_signifie_toutes_les_matieres_disponibles(self):
        self.start()
        for order in general.advice(1):
            self.prepare(order)
        self.play(self.send())
        load, move, protection = general.advice(2)
        self.assertIn("Ramenez la cargaison", guide(self.prepare(replace(load, amount=None))))
        self.prepare(move)
        self.prepare(protection)
        self.assertIn("Déchargez 6 MP", guide(self.play(self.send())))
        unload = general.advice(3)[0]
        self.assertIn("Ajoutez une industrie", guide(self.prepare(replace(unload, amount=None))))

    def test_chaque_ecran_presente_le_guide_dans_le_meme_entete(self):
        self.assertIn('href="/tutoriel"', self.call("/")[2])
        self.start()
        self.assertEqual(self.call("/tutoriel")[1]["Location"], BASE + "/carte")
        paths = {"/carte", "/bilan", "/envoi", "/joueurs", "/messages", "/aide", "/regles", "/histoire",
                 "/simulation", "/equipe", "/simulateur", "/fichiers"}
        self.assertEqual(_SCREENS, paths | {"/classement", "/revoir", "/fichiers/voir"})
        for path in paths:
            self.screen(path)
        notes = Annexes.open(next(self.files.rglob("carnets.sqlite3")), clock=self.site._clock)
        stored = notes.add_file(ACCOUNT, "exercice.txt", "txt", "Entraînement")
        self.screen("/fichiers/voir?id=" + stored.id)
        for _ in range(general.TURNS):
            self.play(self.screen())
        for path in ("/classement", "/revoir", "/bilan?tour=4", "/carte?tour=2"):
            self.screen(path)

    def test_acces_par_la_session_seule_et_jetons_separes(self):
        self.assertEqual(self.call("/tutoriel", cookie="")[1]["Location"], "/connexion")
        for path in ("/tutoriel/inconnu/carte", "/tutoriel/../carte", BASE + "/autre/carte"):
            self.assertEqual(self.call(path)[0], 404)
        self.assertEqual(self.call(BASE + "/jouer", {"tour": 1})[0], 403)
        self.assertFalse(self.files.exists())
        other = self.login("second")
        original = self.start()
        self.start(other)
        fields = form(original, "jouer")
        self.assertEqual(self.call(BASE + "/jouer")[0], 405)
        self.assertEqual(self.call(BASE + "/jouer", fields, other)[0], 403)
        for changed in ({}, {"tour": 1}, dict(fields, utilisateur="pilote"), dict(fields, tour=2)):
            self.assertEqual(self.call(BASE + "/jouer", changed)[0], 403)
        self.assertEqual(self.call(BASE + "/recommencer", fields)[0], 403)
        self.prepare(general.advice(1)[0])
        self.assertIn("Mes ordres · 0", self.screen(cookie=other))
        self.assertIn("Mes ordres · 1", self.screen())
        self.send()
        self.play(self.screen())
        self.assertIn("Tour 1/6", guide(self.screen(cookie=other)))
        self.assertIn("Tour 2/6", guide(self.screen()))
        self.assertNotIn("Éclipse", self.screen("/joueurs"))
        for file in self.files.rglob("*"):
            if file.is_file():
                self.assertNotIn(b"@exemple.test", file.read_bytes())

    def test_double_clic_et_ancien_formulaire_apres_reprise(self):
        fields = form(self.start(), "jouer")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = pool.map(lambda _: self.call(BASE + "/jouer", fields)[0], range(2))
        self.assertEqual(sorted(results), [303, 403])
        text = self.screen()
        self.assertIn("Tour 2/6", guide(text))
        self.post("refaire", form(text, "refaire"))
        self.assertEqual(self.call(BASE + "/jouer", fields)[0], 403)
        self.assertIn("Tour 1/6", guide(self.screen()))
        reset = form(self.screen(), "recommencer")
        self.post("recommencer", reset)
        self.assertEqual(self.call(BASE + "/recommencer", reset)[0], 403)

    def test_brouillon_modifie_avertit_aussi_apres_un_premier_envoi(self):
        self.start()
        first, second, _, build, _ = general.advice(1)
        text = self.prepare(first)
        status, _, warning = self.call(BASE + "/jouer", form(text, "jouer"))
        self.assertEqual(status, 200)
        self.assertIn("aucun ordre ne sera joué", guide(warning))
        self.assertIn("Mes ordres · 1", self.screen())
        self.send()
        text = self.prepare(second)
        warning = self.call(BASE + "/jouer", form(text, "jouer"))[2]
        self.assertIn("Seul le dernier envoi compte", guide(warning))
        stale = form(warning, "continuer")
        text = self.prepare(build)
        self.assertEqual(self.call(BASE + "/continuer", stale)[0], 403)
        warning = self.call(BASE + "/jouer", form(text, "jouer"))[2]
        result = self.screen(self.post("continuer", form(warning, "continuer")))
        self.assertIn("Tour 2/6", guide(result))
        self.assertIn("monde 2", guide(result))
        self.assertNotIn("mondes 2 et 3", guide(result))

    def test_ordre_libre_arret_puis_recommencement_sur_un_fichier_illisible(self):
        self.start()
        self.screen("/carte?monde=1")
        self.prepare(replace(general.advice(2)[2], subject="1"))
        self.app = Site(self.root).app(mail=False)
        text = self.screen()
        self.assertIn("Mes ordres · 1", text)
        self.assertNotIn("Repérez le monde 1", guide(text))
        sent = self.send()
        self.assertIn("Envoi reçu", guide(sent))
        self.play(sent)
        for _ in range(general.TURNS - 1):
            self.play(self.screen())
        self.screen("/classement")
        self.app = Site(self.root).app(mail=False)
        for file in self.files.rglob("partie.sqlite3"):
            file.write_bytes(b"illisible")
        with self.assertLogs("nebula", "ERROR") as journal:
            status, _, failed = self.call(BASE + "/carte")
        self.assertEqual(status, 503)
        self.assertIn("DurabilityError", journal.output[0])  # La cause, pour l'exploitant.
        self.assertNotIn("pilote@", journal.output[0])
        self.assertEqual(self.call("/")[0], 200)
        self.post("recommencer", form(failed, "recommencer"))
        self.assertIn("Tour 1/6", guide(self.screen()))

    def test_une_panne_du_support_ou_d_un_ecran_laisse_une_trace_au_journal(self):
        self.start()
        with patch("nebula.tutoriel.web.Games.session", side_effect=OSError("disque")):
            with self.assertLogs("nebula", "ERROR") as journal:
                self.assertEqual(self.call(BASE + "/carte")[0], 503)
        self.assertIn("disque", journal.output[0])
        with patch("nebula.ecrans.web.Board.handle", side_effect=DurabilityError("panne")):
            with self.assertLogs("nebula", "ERROR") as journal:
                self.assertEqual(self.call(BASE + "/carte")[0], 503)
        self.assertIn("/carte indisponible", journal.output[0])
        self.screen()

    def test_partie_sans_envoi_ne_touche_ni_aux_comptes_ni_aux_parties_du_hall(self):
        self.site.lobby.configure(Rules(minimum=7, maximum=7))
        for number in range(7):
            player = self.site.access.invite(f"joueur{number}@exemple.test")
            self.site.lobby.enroll(player, 1, f"Joueur {number}", ("empereur", "pirate", "marchand"), 10, 7)
        self.assertEqual(self.site.launch(), [1])

        def contents():
            with sqlite3.connect(self.root / "comptes.sqlite3") as db:
                self.assertGreater(db.execute("SELECT count(*) FROM mail").fetchone()[0], 0)
                database = tuple(db.iterdump())
            games = {file: sha256(file.read_bytes()).hexdigest()
                     for file in (self.site.folder / "parties").rglob("*") if file.is_file()}
            self.assertIn(self.site.game_folder(1) / "partie.sqlite3", games)
            return database, games, self.site.lobby.games()

        before = contents()
        self.assertEqual(self.call("/tutoriel")[0], 303)
        report = guide(self.play(self.start()))
        self.assertIn("aucun monde", report)
        self.assertIn("Vous marquez", report)
        self.assertIn("Adaptez votre plan", report)
        for _ in range(general.TURNS - 1):
            self.play(self.screen())
        self.assertIn("Classement final", self.screen("/classement"))
        self.assertEqual(contents(), before)
