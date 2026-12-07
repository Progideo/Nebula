"""Oracles de la tranche Rapport et carte, sur les projections V06/V09."""

import unittest
from dataclasses import replace
from html import escape
from pathlib import Path
from re import search
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator
from xml.etree import ElementTree

from nebula.durable import DurableGame
from nebula.knowledge import Knowledge, WorldIntel
from nebula.publication import GamePublication, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, C_FLEET, C_HOME, MEMBERS, STATE, VIEW_C, BATCH
from test_turns import A_ORDERS, B_ORDERS, H, TICK, TURN


NS = {"s": "http://www.w3.org/2000/svg"}


def request(app, query="", *, path="/rapport", account=ACCOUNT_A, method="GET", **headers):
    environ = {}
    setup_testing_defaults(environ)
    environ.update(PATH_INFO=path, QUERY_STRING=query, REQUEST_METHOD=method, **headers)
    if account is not None:
        environ["REMOTE_USER"] = account
    result = {}

    def start_response(status, values, exc_info=None):
        result.update(status=status, headers=dict(values))

    response = validator(app)(environ, start_response)
    try:
        result["body"] = b"".join(response).decode("utf-8")
    finally:
        response.close()
    return result


def map_xml(body):
    return ElementTree.fromstring(search(r"<svg\b.*?</svg>", body).group())


class PlayerWeb(unittest.TestCase):
    def setUp(self):
        self.initial_reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        self.game = GamePublication(MEMBERS, self.initial_reports)
        self.app = create_app(self.game)

    def publish(self, state=STATE, game=None):
        game = self.game if game is None else game
        game._resolve(state, BATCH, lambda key, bound: DRAWS[key])
        game.publish(state.turn)

    def test_capture_et_case_selectionnent_la_fiche_du_meme_rapport(self):
        self.publish()
        result = request(self.app, "tour=4&monde=N")
        self.assertEqual(result["status"], "200 OK")
        body = result["body"]
        self.assertIn("<h1>Rapport du tour 04</h1>", body)
        self.assertIn("<h2>Monde N</h2>", body)
        self.assertIn('aria-current="true"', body)
        self.assertEqual(body.count('href="/rapport?tour=4&amp;monde=N#fiche"'), 2)
        self.assertIn("Capture observée", body)
        self.assertIn("Nebula", body)
        self.assertNotIn("Nebutil", body)

    def test_carte_cases_et_arêtes_sans_etiquette_hors_monde(self):
        self.publish()
        svg = map_xml(request(self.app, "tour=4&monde=N")["body"])
        self.assertEqual(svg.findall("s:text", NS), [])
        nodes = svg.findall("s:a", NS)
        rects = {}
        for node in nodes:
            rect, ident = node.find("s:rect", NS), node.find("s:text", NS)
            x, y = (float(rect.attrib[k]) for k in ("x", "y"))
            w, h = (float(rect.attrib[k]) for k in ("width", "height"))
            rects[ident.text] = (x, y, w, h)
            self.assertEqual(w, h)
            self.assertTrue(x < float(ident.get("x")) < x + w)
            self.assertTrue(y < float(ident.get("y")) < y + h)
        self.assertEqual(set(rects), {"A0", "B0", "N", "X"})

        def touched(px, py):
            for ident, (x, y, w, h) in rects.items():
                if (px in (x, x + w) and y <= py <= y + h
                        or py in (y, y + h) and x <= px <= x + w):
                    return ident

        lines = svg.findall("s:line", NS)
        actual = {
            frozenset(touched(float(line.get("x" + end)), float(line.get("y" + end)))
                      for end in ("1", "2"))
            for line in lines
        }
        self.assertEqual(len(lines), 3)
        self.assertEqual(actual, {frozenset(edge) for edge in (
            ("A0", "N"), ("A0", "X"), ("B0", "N"),
        )})

    def test_vues_distinctes_pour_coordonnees_flotte_score_et_identite(self):
        self.publish()
        a = request(self.app, "tour=4&monde=N")["body"]
        b = request(self.app, "tour=4&monde=N", account=ACCOUNT_B)["body"]
        self.assertIn("<dt>Coordonnées</dt><dd>(1, 0)</dd>", a)
        self.assertIn("<dt>Coordonnées</dt><dd>Inconnues</dd>", b)
        self.assertIn("1 VC + 2 VT", a)
        self.assertIn("FA", b)
        self.assertIn("3 vaisseaux au total", b)
        self.assertNotIn("2 VC + 1 VT", b)
        self.assertIn("1 MP en cargaison", a)
        self.assertNotIn("2 MP en cargaison", a)
        self.assertIn("2 MP en cargaison", b)
        self.assertNotIn("1 MP en cargaison", b)
        self.assertIn("+15", a)
        self.assertNotIn("+15", b)
        self.assertIn("a-transfert", a)
        self.assertNotIn("a-transfert", b)
        for marker in (*MEMBERS, C_FLEET, C_HOME, "ONR", "tirages", "b-emig"):
            self.assertNotIn(marker, a)
        for marker in (*MEMBERS, C_FLEET, C_HOME, "ONR", "tirages", 'monde=X'):
            self.assertNotIn(marker, b)

    def test_archive_et_resultat_non_publie(self):
        old = request(self.app, "tour=3&monde=N")
        self.assertIn("Signalé", old["body"])
        self.assertIn("<dt>Coordonnées</dt><dd>Inconnues</dd>", old["body"])
        self.game._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        self.assertEqual(request(self.app, "tour=4&monde=N")["status"], "404 Not Found")
        self.assertIn("Rapport du tour 03", request(self.app, path="/")["body"])
        self.game.publish(STATE.turn)
        self.assertIn("Rapport du tour 04", request(self.app, path="/")["body"])
        self.assertEqual(request(self.app, "tour=3&monde=N"), old)
        self.assertIn('href="/rapport?tour=3"', request(self.app, path="/")["body"])

    def test_ancien_et_signalé_ne_sont_pas_des_valeurs_courantes(self):
        old = replace(VIEW_A.worlds[0], seen_turn=1)
        view = replace(VIEW_A, worlds=(old, WorldIntel("X")))
        app = create_app(GamePublication({ACCOUNT_A: "A"}, (PublishedReport(view),)))
        a0 = request(app, "monde=A0")["body"]
        x = request(app, "monde=X")["body"]
        self.assertIn("Dernière observation au tour 01", a0)
        self.assertIn("<dt>Population</dt><dd>23</dd>", a0)
        self.assertIn("Signalé", x)
        self.assertNotIn("<dt>Population</dt>", x)
        self.assertIn("A0", x)  # Liaison révélée par A0, sans inventer les autres voisins de X.

    def test_meme_refus_pour_non_autorise_inconnu_ou_non_publie(self):
        self.publish()
        missing = request(self.app, "tour=4&monde=ailleurs")
        self.assertEqual(missing["status"], "404 Not Found")
        probes = (
            request(self.app, urlencode({"tour": 4, "monde": C_HOME})),
            request(self.app, "tour=4&monde=X", account=ACCOUNT_B),
            request(self.app, "tour=6"),
            request(self.app, "tour=4", account="inconnu"),
            request(self.app, "tour=4", account=None, HTTP_REMOTE_USER=ACCOUNT_A),
            request(self.app, urlencode({"compte": ACCOUNT_B})),
            request(self.app, "tour=4&tour=3"),
        )
        self.assertTrue(all(v == missing for v in probes))

    def test_invariance_quand_seul_un_stock_cache_du_monde_b0_change(self):
        self.publish()
        alternative = GamePublication(MEMBERS, self.initial_reports)
        changed = replace(STATE, worlds=tuple(
            replace(w, mp=w.mp + 11) if w.id == "B0" else w for w in STATE.worlds
        ))
        self.publish(changed, alternative)
        self.assertEqual(request(self.app, "tour=4&monde=B0"),
                         request(create_app(alternative), "tour=4&monde=B0"))

    def test_http_lecture_seule_et_liens_sous_prefixe_wsgi(self):
        mounted = request(self.app, "monde=A0", SCRIPT_NAME="/nebula")
        self.assertIn('href="/nebula/rapport?tour=3&amp;monde=A0#fiche"', mounted["body"])
        get = request(self.app)
        head = request(self.app, method="HEAD")
        self.assertEqual(get["status"], "200 OK")
        self.assertEqual(head, dict(get, body=""))
        self.assertIn("no-store", get["headers"]["Cache-Control"])
        post = request(self.app, method="POST")
        self.assertEqual(post["status"], "405 Method Not Allowed")
        self.assertEqual(post["headers"]["Allow"], "GET, HEAD")
        self.assertEqual(request(self.app, path="/message")["status"], "404 Not Found")

    def test_adaptateur_sur_stockage_reouvert_et_resultat_prive(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "game.sqlite3"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, MEMBERS, self.initial_reports,
                                    clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                game.submit(ACCOUNT_A, TURN, A_ORDERS)
                game.submit(ACCOUNT_B, TURN, B_ORDERS)
                now = H
                game.close(TURN)
                game.prepare_draws(TURN, {key: (10, value) for key, value in DRAWS.items()})
                game.resolve(TURN)
            with DurableGame.reopen(path, clock=clock) as reopened:
                app = create_app(reopened)
                self.assertIn("Rapport du tour 03", request(app)["body"])
                self.assertEqual(request(app, "tour=4&monde=N")["status"], "404 Not Found")
                earlier = request(app, "tour=3&monde=N")
                reopened.publish(TURN)
            with DurableGame.reopen(path, clock=clock) as reopened:
                app = create_app(reopened)
                self.assertIn("Rapport du tour 04", request(app)["body"])
                self.assertEqual(request(app, "tour=3&monde=N"), earlier)
                self.assertEqual(request(app, "tour=4&monde=N", account="inconnu")["status"],
                                 "404 Not Found")

    def test_identifiant_et_libelles_sont_encodes_dans_html_et_url(self):
        label = 'A & <B> "c"'
        view = Knowledge("p", "Nom & ami", 3, 1, (WorldIntel(label),), ())
        app = create_app(GamePublication({ACCOUNT_A: view.player}, (PublishedReport(view),)))
        page = request(app, urlencode({"monde": label}))["body"]
        self.assertIn(escape(label), page)
        self.assertIn(escape(view.player), page)
        self.assertNotIn(label, page)
        self.assertIn(urlencode({"monde": label}), page)
        self.assertEqual(map_xml(page).find("s:a/s:text", NS).text, label)


if __name__ == "__main__":
    unittest.main()
