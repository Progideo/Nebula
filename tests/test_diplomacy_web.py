"""Recette du transport privé de diplomatie sur les rencontres publiées."""

from dataclasses import replace
from io import BytesIO
from re import search
import unittest
from urllib.parse import urlencode, urlsplit

from nebula.publication import GamePublication, PublishedReport
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, BATCH, C_HOME, MEMBERS, STATE, VIEW_C
from test_turns import H
from test_web import request


def _token(page, operation):
    return search(r'name="operation" value="' + operation + r'"><input type="hidden" name="jeton" '
                  r'value="([a-f0-9]+)"', page).group(1)


class DiplomacyWeb(unittest.TestCase):
    def setUp(self):
        self.connect()

    def connect(self, encounters=None):
        views = (VIEW_A, VIEW_B, VIEW_C)
        if encounters is not None:
            views = tuple(replace(view, encounters=names) for view, names in zip(views, encounters))
        self.source = GamePublication(MEMBERS, tuple(PublishedReport(view) for view in views))
        self.app = create_app(self.source, enable_diplomacy=True, clock=lambda: H)

    def get(self, account=ACCOUNT_A, query="", **extra):
        return request(self.app, query, account=account, path="/diplomatie", **extra)

    def post(self, account=ACCOUNT_A, **fields):
        encoded = urlencode(fields, doseq=True).encode("ascii")
        return self.get(account, method="POST", CONTENT_TYPE="application/x-www-form-urlencoded",
                        CONTENT_LENGTH=str(len(encoded)), **{"wsgi.input": BytesIO(encoded)})

    def start(self, recipients, body):
        ticket = _token(self.get()["body"], "ouvrir")
        sent = self.post(operation="ouvrir", destinataire=recipients, message=body, jeton=ticket)
        self.assertEqual(sent["status"], "303 See Other")
        return urlsplit(sent["headers"]["Location"]).query

    def test_rencontre_prete_entre_apercu_publication_et_diplomatie(self):
        before = self.get()["body"]
        self.assertIn("Aucun correspondant rencontré", before)
        self.assertNotIn('value="B"', before)
        self.source._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        self.assertEqual(self.get()["body"], before)
        self.source.publish(STATE.turn)
        after = self.get()["body"]
        self.assertIn('value="B"', after)
        self.assertNotIn('value="C"', after)
        self.assertNotIn(C_HOME, after)
        self.assertIn("Correspondants rencontrés", after)
        self.assertIn('href="/diplomatie"', request(self.app)["body"])
        self.assertNotIn('href="/diplomatie"', request(self.app, "tour=3")["body"])

    def test_echange_direct_prive_echappe_et_reponses_au_meme_fil(self):
        self.connect((("B",), ("A",), ()))
        thread = self.start(("B",), 'Accord & étude <B> "exemple"')
        a, b = self.get(query=thread)["body"], self.get(ACCOUNT_B, thread)["body"]
        self.assertIn("Accord &amp; étude &lt;B&gt; &quot;exemple&quot;", b)
        self.assertNotIn("<B>", b)
        ident = thread.partition("=")[2]
        ticket = _token(b, "repondre")
        reply = self.post(ACCOUNT_B, operation="repondre", fil=ident,
                          message="Bien reçu.", jeton=ticket)
        self.assertEqual(reply["headers"]["Location"], f"/diplomatie?{thread}")
        self.assertIn("Bien reçu.", self.get(query=thread)["body"])
        self.assertNotIn("Bien reçu.", a)
        for body in (a, b):
            for secret in (*MEMBERS, C_HOME):
                self.assertNotIn(secret, body)
        c = self.get(ACCOUNT_C, thread)
        self.assertEqual(c["status"], "404 Not Found")
        self.assertEqual(c, self.get(ACCOUNT_C, "fil=" + "0" * 32))
        self.assertEqual(c, self.post(ACCOUNT_C, operation="repondre", fil=ident, message="bonjour",
                                      jeton=ticket))
        self.assertNotIn("Accord", self.get(ACCOUNT_C)["body"])

    def test_groupe_refuse_indistinctement_sans_rencontre_pour_chaque_paire(self):
        self.connect((("B", "C"), ("A",), ("A",)))
        a = self.get()["body"]
        self.assertIn('value="B"', a)
        self.assertIn('value="C"', a)
        csrf = _token(a, "ouvrir")
        invalid = self.post(operation="ouvrir", destinataire=("B", "C"),
                            message="Groupe non autorisé", jeton=csrf)
        self.assertEqual(invalid["status"], "404 Not Found")
        self.assertEqual(invalid, self.post(operation="ouvrir", destinataire=("B", "absent"),
                                            message="Destinataire inconnu", jeton=csrf))
        self.assertNotIn("Groupe non autorisé", self.get()["body"])
        self.assertIn("Aucune conversation", self.get(ACCOUNT_B)["body"])
        self.assertEqual(self.get()["body"], a)

    def test_nouveau_groupe_ne_revele_jamais_l_historique_du_fil_a_deux(self):
        self.connect((("B", "C"), ("A", "C"), ("A", "B")))
        direct = self.start(("B",), "Conversation privée à deux.")
        group = self.start(("C", "B"), "Bonjour à tous.")
        self.assertNotEqual(direct, group)
        ident = direct.partition("=")[2]
        a = self.get(query=direct)["body"]
        forbidden = self.post(operation="repondre", fil=ident, destinataire="C",
                              message="Ajout interdit.", jeton=_token(a, "repondre"))
        self.assertEqual(forbidden["status"], "404 Not Found")
        seen = self.get(ACCOUNT_C, group)["body"]
        self.assertIn("Bonjour à tous.", seen)
        self.assertNotIn("Conversation privée à deux.", seen)
        self.assertEqual(self.get(ACCOUNT_C, direct)["status"], "404 Not Found")

    def test_contact_unilateral_non_affiche_et_jeton_compte_et_fil(self):
        self.connect((("B", "C"), (), ("A",)))
        a = self.get()["body"]
        self.assertNotIn('value="B"', a)
        self.assertIn('value="C"', a)
        ticket = _token(a, "ouvrir")
        denied = self.post(operation="ouvrir", destinataire="B", message="Non", jeton=ticket)
        self.assertEqual(denied["status"], "404 Not Found")
        self.assertEqual(denied, self.get(None, HTTP_REMOTE_USER=ACCOUNT_A))
        self.assertEqual(denied, self.post(ACCOUNT_C, operation="ouvrir", destinataire="A",
                                           message="Non", jeton=ticket))
        one = self.start(("C",), "Premier fil")
        two = self.start(("C",), "Deuxième fil")
        self.assertEqual(denied, self.post(operation="repondre", fil=two.partition("=")[2],
                                           message="Jeton autre fil",
                                           jeton=_token(self.get(query=one)["body"], "repondre")))
        self.assertNotIn("Jeton autre fil", self.get(query=two)["body"])

    def test_montage_ws_gi_lecture_seule_head_et_hors_option(self):
        self.connect((("B",), ("A",), ()))
        web_page = self.get(SCRIPT_NAME="/nebula")
        self.assertIn('action="/nebula/diplomatie"', web_page["body"])
        self.assertIn("no-store", web_page["headers"]["Cache-Control"])
        self.assertIn("form-action 'self'", web_page["headers"]["Content-Security-Policy"])
        self.assertEqual(self.get(method="HEAD")["body"], "")
        self.assertIn("Aucune conversation", self.get()["body"])
        self.assertEqual(self.get("tiers")["status"], "404 Not Found")
        self.assertEqual(request(create_app(self.source), path="/diplomatie")["status"],
                         "404 Not Found")


if __name__ == "__main__":
    unittest.main()
