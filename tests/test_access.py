"""NBL-D343 : comptes invités, liens à usage unique, sessions, file des courriels et barrière web."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from connexion import answer, request
from nebula._access_web import QUESTION_LIFETIME, REQUESTS_PER_VISITOR, Gate, visitor, with_access
from nebula.access import REPEAT_DELAY, RETRY_DELAY, LINK_LIFETIME, LINKS_PER_HOUR, SESSION_LIFETIME, AccessStorageError, AccessStore, \
    canonical_address

URL = "https://nebula.example"


class AccessCase(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)
        self.path = Path(folder.name) / "acces.sqlite3"
        self.store = AccessStore.create(self.path, clock=lambda: self.now)
        self.account = self.store.invite("alix@exemple.test")

    def token(self, address="alix@exemple.test"):
        self.assertTrue(self.store.request_link(address, URL + "/entrer"))
        mail = self.store.reserve_mail()
        self.store.settle_mail(mail, sent=True)
        self.assertEqual(mail.address, address)
        return re.search(r"https://nebula\.example/entrer\?jeton=([A-Za-z0-9_-]{43})\s", mail.body).group(1)


class AccessStoreTests(AccessCase):
    def test_adresses(self):
        self.assertEqual(canonical_address(" Alix@Exemple.Test "), "alix@exemple.test")
        for wrong in (None, "", "alix", "alix@", "@exemple.test", "a@b", "a@b.test\nBcc: c@d.test", "a@b.test,c@d.test",
                      "a b@c.test", "a@b@c.test", "Alix <a@b.test>", "a@.test", "é@b.test", "a" * 250 + "@b.test"):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                canonical_address(wrong)

    def test_un_compte_par_adresse_sans_la_reveler(self):
        self.assertEqual(self.store.invite("ALIX@exemple.test"), self.account)
        self.assertNotEqual(self.store.invite("bo@exemple.test"), self.account)
        self.assertNotIn("alix", self.account)
        self.assertEqual(self.store.address(self.account), "alix@exemple.test")
        self.assertIsNone(self.store.address("compte-inconnu"))

    def test_lien_a_usage_unique_puis_session(self):
        token = self.token()
        session = self.store.enter(token)
        self.assertEqual(self.store.account(session), self.account)
        self.assertIsNone(self.store.enter(token))
        self.assertIsNone(self.store.account(token))
        self.store.leave(session)
        self.assertIsNone(self.store.account(session))

    def test_echeances(self):
        token = self.token()
        self.now += LINK_LIFETIME
        self.assertIsNone(self.store.enter(token))
        session = self.store.enter(self.token())
        self.now += SESSION_LIFETIME - timedelta(seconds=1)
        self.assertEqual(self.store.account(session), self.account)
        self.now += timedelta(seconds=1)
        self.assertIsNone(self.store.account(session))

    def test_adresse_inconnue_et_demandes_repetees(self):
        self.assertFalse(self.store.request_link("inconnu@exemple.test", URL))
        self.assertFalse(self.store.request_link("pas une adresse", URL))
        self.assertIsNone(self.store.reserve_mail())
        for _ in range(LINKS_PER_HOUR):
            self.token()
            self.now += REPEAT_DELAY
        self.assertFalse(self.store.request_link("alix@exemple.test", URL))
        self.now += timedelta(hours=1)
        self.token()

    def test_un_double_clic_n_envoie_qu_un_courriel(self):
        first = self.token()
        self.assertFalse(self.store.request_link("alix@exemple.test", URL))
        self.assertIsNone(self.store.reserve_mail())
        self.assertIsNotNone(self.store.enter(first))  # Le premier lien reste bon.
        self.assertFalse(self.store.request_link("alix@exemple.test", URL))  # Page rechargée après être entré.
        self.now += REPEAT_DELAY
        self.assertNotEqual(self.token(), first)

    def test_revocation(self):
        waiting = self.token()
        self.now += REPEAT_DELAY
        session = self.store.enter(self.token())
        self.store.revoke(self.account)
        self.assertIsNone(self.store.account(session))
        self.assertIsNone(self.store.enter(waiting))
        self.now += REPEAT_DELAY
        self.assertIsNotNone(self.store.enter(self.token()))

    def test_aucun_secret_dans_la_base_apres_envoi(self):
        token = self.token()
        session = self.store.enter(token)
        raw = self.path.read_bytes()
        self.assertNotIn(token.encode(), raw)
        self.assertNotIn(session.encode(), raw)
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_file_des_courriels(self):
        self.store.request_link("alix@exemple.test", URL)
        first = self.store.reserve_mail()
        self.assertIsNone(self.store.reserve_mail())  # Déjà réservé : aucun double envoi.
        self.store.settle_mail(first, sent=False)
        self.assertIsNone(self.store.reserve_mail())
        self.now += RETRY_DELAY
        self.assertEqual(self.store.reserve_mail(), first)
        self.store.settle_mail(first, sent=False)
        self.now += LINK_LIFETIME
        self.assertIsNone(self.store.reserve_mail())  # Un lien périmé ne part plus.

    def test_reouverture(self):
        session = self.store.enter(self.token())
        self.assertEqual(AccessStore.reopen(self.path, clock=lambda: self.now).account(session), self.account)
        with self.assertRaises(AccessStorageError):
            AccessStore.create(self.path, clock=lambda: self.now)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE meta SET version = 99")
        with self.assertRaises(AccessStorageError):
            AccessStore.reopen(self.path, clock=lambda: self.now)


class AccessWebTests(AccessCase):
    def setUp(self):
        super().setUp()
        self.seen = []

        def inner(environ, start_response):
            self.seen.append(environ.get("REMOTE_USER"))
            start_response("200 OK", [("Content-Type", "text/plain")])
            return [b"jeu"]

        self.inner = inner
        self.app = with_access(inner, self.store, URL)

    def call(self, path, fields=None, *, cookie=None, query="", method=None, app=None, **more):
        payload = b"" if fields is None else urlencode(fields).encode()
        environ = {"REQUEST_METHOD": method or ("GET" if fields is None else "POST"), "PATH_INFO": path,
                   "QUERY_STRING": query, "CONTENT_TYPE": "application/x-www-form-urlencoded",
                   "CONTENT_LENGTH": str(len(payload)), "wsgi.input": BytesIO(payload), **more}
        if cookie is not None:
            environ["HTTP_COOKIE"] = cookie
        answer = []
        body = b"".join((app or self.app)(environ, lambda status, headers: answer.extend((status[:3], dict(headers)))))
        return answer[0], answer[1], body.decode()

    def ask(self, address, app=None, **more):
        """Demande un lien comme une personne : la page, puis le formulaire avec la réponse à sa question."""
        return self.call("/connexion", request(self.call("/connexion", app=app)[2], address), app=app, **more)

    def login(self):
        status, headers, _ = self.call("/entrer", {"jeton": self.token()})
        self.assertEqual((status, headers["Location"]), ("303", "/"))
        return headers["Set-Cookie"]

    def test_parcours_complet(self):
        self.assertEqual(self.call("/rapport")[1]["Location"], "/connexion")
        self.assertIn('name="adresse"', self.call("/connexion")[2])
        self.assertEqual(self.ask("Alix@exemple.test")[0], "200")
        token = re.search(r"jeton=(\S+)", self.store.reserve_mail().body).group(1)
        # Une messagerie qui visite le lien ne le consomme pas.
        for _ in range(2):
            status, headers, page = self.call("/entrer", query=f"jeton={token}")
            self.assertEqual((status, "Set-Cookie" in headers), ("200", False))
            self.assertIn(f'value="{token}"', page)
        setting = self.call("/entrer", {"jeton": token})[1]["Set-Cookie"]
        for flag in ("__Host-nebula=", "Path=/;", "HttpOnly", "SameSite=Lax", "Secure"):
            self.assertIn(flag, setting)
        cookie = setting.partition(";")[0]
        self.assertEqual(self.call("/rapport", cookie=cookie)[2], "jeu")
        self.assertEqual(set(self.seen), {self.account})
        self.assertEqual(self.call("/entrer", {"jeton": token})[0], "403")
        self.assertIn("Max-Age=0", self.call("/deconnexion", {}, cookie=cookie, method="POST")[1]["Set-Cookie"])
        self.assertEqual(self.call("/rapport", cookie=cookie)[0], "303")

    def test_reponse_identique_pour_une_adresse_inconnue(self):
        known = self.ask("alix@exemple.test")
        for other in ("inconnu@exemple.test", "pas une adresse"):
            self.assertEqual(self.ask(other), known)

    def test_identite_forgee_refusee(self):
        self.assertEqual(self.call("/rapport", REMOTE_USER=self.account)[0], "303")
        for cookie in ("__Host-nebula=" + "A" * 43, "__Host-nebula=x", "nebula=" + "A" * 43, "=;=", "a\x00b"):
            self.assertEqual(self.call("/rapport", cookie=cookie)[0], "303")
        cookie = self.login().partition(";")[0]
        for neighbour in ("c=a b", "sans-egal", 'j={"a": 1}'):  # Un site voisin peut poser un cookie mal formé.
            for header in (f"{neighbour}; {cookie}", f"{cookie}; {neighbour}"):
                self.assertEqual(self.call("/rapport", cookie=header)[2], "jeu")
        self.call("/rapport", cookie=cookie, REMOTE_USER="un-autre")
        self.assertEqual(set(self.seen), {self.account})

    def test_question_posee_avant_tout_courriel(self):
        page = self.call("/connexion")[2]
        form = request(page, "alix@exemple.test")
        wrong = self.call("/connexion", {**form, "reponse": str(answer(page) + 1)})
        self.assertEqual(wrong[0], "422")
        self.assertIn("réponse", wrong[2])
        self.assertNotEqual(request(wrong[2], "")["jeton"], form["jeton"])  # Une nouvelle question est posée.
        changes = [{"reponse": reply} for reply in ("", "sept", "123", "-1")]
        changes += [{"jeton": token} for token in ("", "x", form["jeton"][:-1], form["jeton"] + "0", "9" + form["jeton"])]
        for i, change in enumerate(changes):  # Un visiteur par essai : la limite par visiteur a son propre test.
            self.assertEqual(self.call("/connexion", {**form, **change}, REMOTE_ADDR=f"192.0.2.{i}")[0], "422", change)
        self.assertIsNone(self.store.reserve_mail())
        self.assertEqual(self.call("/connexion", form)[0], "422")  # Une mauvaise réponse a usé le formulaire.
        self.assertIn('value="alix@exemple.test"', wrong[2])  # L'adresse saisie revient avec la nouvelle question.
        form = request(wrong[2], "alix@exemple.test")
        self.assertEqual(self.call("/connexion", {**form, "reponse": f" 0{form['reponse']} "})[0], "200")
        self.assertIsNotNone(self.store.reserve_mail())
        self.now += REPEAT_DELAY + timedelta(seconds=1)
        self.assertEqual(self.call("/connexion", form)[0], "422")  # Un formulaire ne sert qu'une fois.
        late = request(self.call("/connexion")[2], "alix@exemple.test")
        self.now += timedelta(seconds=QUESTION_LIFETIME + 1)
        self.assertEqual(self.call("/connexion", late)[0], "422")
        self.assertIsNone(self.store.reserve_mail())

    def test_champ_piege(self):
        honest = self.ask("alix@exemple.test")
        self.assertIsNotNone(self.store.reserve_mail())
        self.now += REPEAT_DELAY + timedelta(seconds=1)
        form = request(self.call("/connexion")[2], "alix@exemple.test", site="https://publicite.example")
        self.assertEqual(self.call("/connexion", form), honest)  # Le robot ne voit aucune différence.
        self.assertIsNone(self.store.reserve_mail())

    def test_demandes_limitees_par_visiteur(self):
        (span, limit), _ = REQUESTS_PER_VISITOR
        near = {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "203.0.113.9, 198.51.100.7"}
        for i in range(limit):
            self.assertEqual(self.ask(f"n{i}@exemple.test", **near)[0], "200")
        refused = self.ask("alix@exemple.test", **near)
        self.assertEqual(refused[0], "429")
        self.assertIn("Trop de demandes", refused[2])
        self.assertIsNone(self.store.reserve_mail())
        self.assertEqual(self.ask("alix@exemple.test", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="198.51.100.8")[0], "200")
        self.assertEqual(self.call("/connexion", **near)[0], "200")  # La page reste lisible.
        self.now += timedelta(seconds=span + 1)
        self.assertEqual(self.ask("alix@exemple.test", **near)[0], "200")

    def test_visiteurs_suivis_en_nombre_borne(self):
        gate = Gate(lambda: 1000.0)
        with patch("nebula._access_web.VISITORS", 3):
            for who in ("a", "b", "c", "a"):
                self.assertTrue(gate.allowed(who))
            self.assertTrue(gate.allowed("d"))  # Un nouveau venu n'est jamais refusé : le plus ancien, b, est oublié.
            self.assertEqual(list(gate._requests), ["c", "a", "d"])
            self.assertEqual(len(gate._requests["a"]), 2)

    def test_visiteur(self):
        for environ, expected in (
                ({"REMOTE_ADDR": "192.0.2.4"}, "192.0.2.4"),
                ({"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "10.0.0.1, 192.0.2.5"}, "192.0.2.5"),
                ({"REMOTE_ADDR": "2001:db8:1:2:aaaa::1"}, "2001:db8:1:2::"),
                ({"REMOTE_ADDR": "2001:db8:1:2:bbbb::2"}, "2001:db8:1:2::"),
                ({"REMOTE_ADDR": "::ffff:192.0.2.6"}, "192.0.2.6"),
                ({"HTTP_X_FORWARDED_FOR": "n'importe quoi"}, "inconnu"), ({}, "inconnu")):
            self.assertEqual(visitor(environ), expected)

    def test_demandes_invalides(self):
        form = request(self.call("/connexion")[2], "a")
        self.assertEqual(self.call("/connexion", {**form, "autre": "b"})[0], "400")
        self.assertEqual(self.call("/connexion", {"adresse": "a"})[0], "400")
        self.assertEqual(self.call("/entrer", {"adresse": "a"})[0], "400")
        self.assertEqual(self.call("/entrer", {"jeton": "x"})[0], "403")
        self.assertEqual(self.call("/deconnexion")[0], "405")
        self.assertEqual(self.call("/connexion", method="PUT")[0], "405")
        page = self.call("/entrer", query=urlencode({"jeton": '"><script>'}))[2]
        self.assertNotIn("<script>", page)

    def test_adresse_publique_et_prefixe(self):
        for wrong in ("nebula.example", "ftp://nebula.example", "http://nebula.example", "https://nebula.example/?a=1"):
            with self.assertRaises(ValueError):
                with_access(self.inner, self.store, wrong)
        app = with_access(self.inner, self.store, "http://127.0.0.1:8765/jeu/", secure=False)
        self.assertEqual(self.call("/rapport", app=app)[1]["Location"], "/jeu/connexion")
        self.ask("alix@exemple.test", app=app)
        self.assertIn("http://127.0.0.1:8765/jeu/entrer?jeton=", self.store.reserve_mail().body)

    def test_base_indisponible(self):
        cookie = self.login().partition(";")[0]
        self.path.unlink()
        self.assertEqual(self.call("/rapport", cookie=cookie)[0], "503")


if __name__ == "__main__":
    unittest.main()
