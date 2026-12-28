"""NBL-D343, NBL-D424 : comptes, mots de passe, liens à usage unique, plafonds de courriels, sessions et barrière web."""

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

from nebula.comptes.access import (
    CONFIRM, LIFETIMES, MEMORY, PER_SITE, RECOVER, RETRY_DELAY, SESSION_LIFETIME, AccessStorageError, AccessStore,
    canonical_address,
)
from nebula.comptes.access_guards import (
    QUESTION_LIFETIME, REQUESTS_PER_VISITOR, TRIES_PER_ADDRESS, TRIES_PER_VISITOR, Limiter, visitor,
)
from nebula.comptes.access_web import with_access
from nebula.comptes.passwords import DUMMY, hashed, matches, weakness
from tests.aides.connexion import PASSWORD, answer, chosen, request

URL = "https://nebula.example"


class AccessCase(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)
        self.path = Path(folder.name) / "acces.sqlite3"
        self.store = AccessStore.create(self.path, clock=lambda: self.now)
        self.account = self.store.invite("alix@exemple.test")

    def mails(self):
        found = []
        while (mail := self.store.reserve_mail()) is not None:
            self.store.settle_mail(mail, sent=True)
            found.append(mail)
        return found

    def token(self, address="alix@exemple.test", signup=False):
        self.assertTrue(self.store.request_link(address, URL, signup=signup))
        (mail,) = self.mails()
        self.assertEqual(mail.address, address)
        return re.search(r"https://nebula\.example/entrer\?jeton=([A-Za-z0-9_-]{43})\s", mail.body).group(1)


class PasswordTests(unittest.TestCase):
    def test_empreinte(self):
        first, second = hashed(PASSWORD), hashed(PASSWORD)
        self.assertNotEqual(first, second)
        self.assertNotIn(PASSWORD, first)
        self.assertTrue(matches(PASSWORD, first))
        for wrong in ("", PASSWORD + " ", PASSWORD.upper(), "x" * 100000):
            self.assertFalse(matches(wrong, first))
            self.assertFalse(matches(wrong, DUMMY))
        self.assertTrue(matches("e\u0301" * 12, hashed("é" * 12)))  # Même lettre, tapée autrement d'un appareil à l'autre.

    def test_choix(self):
        for good in (PASSWORD, "Zx9!kQ2#vB7m", "été 2027 à Ouessant", "🚀 vers Orion bientôt"):
            self.assertIsNone(weakness(good, "alix@exemple.test"), good)
        for bad in ("court", "a" * 129, "aaaaaaaaaaaa", "abababababab", "qwerty123456", "QWERTY123456", "123456789012", "azertyuiopqs",
                    "alix@exemple.test", "nebulanebula1"):
            self.assertIsNotNone(weakness(bad, "alix@exemple.test"), bad)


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

    def test_lien_a_usage_unique_puis_mot_de_passe(self):
        token = self.token()
        self.assertIsNone(self.store.login("alix@exemple.test", PASSWORD))
        self.assertEqual(self.store.ticket_address(token), "alix@exemple.test")
        session = self.store.enter(token, PASSWORD)
        self.assertEqual(self.store.account(session), self.account)
        self.assertIsNone(self.store.enter(token, PASSWORD))
        self.assertIsNone(self.store.account(token))
        self.store.leave(session)
        self.assertIsNone(self.store.account(session))
        self.assertEqual(self.store.account(self.store.login(" Alix@exemple.test ", PASSWORD)), self.account)
        for address, password in (("alix@exemple.test", "autre"), ("inconnu@exemple.test", PASSWORD), ("rien", PASSWORD)):
            self.assertIsNone(self.store.login(address, password))
        self.assertEqual(self.mails(), [])  # Se connecter n'envoie rien.

    def test_une_adresse_saisie_ne_cree_aucun_compte(self):
        token = self.token("nouveau@exemple.test", signup=True)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM member").fetchone(), (1,))
        self.assertIsNotNone(self.store.enter(token, PASSWORD))
        self.assertTrue(self.store.has_password(self.store.invite("nouveau@exemple.test")))

    def test_oubli(self):
        self.store.enter(self.token(), PASSWORD)
        old = self.store.login("alix@exemple.test", PASSWORD)
        new = self.store.enter(self.token(), "un tout autre secret")
        self.assertIsNone(self.store.account(old))  # Les autres sessions sont fermées.
        self.assertEqual(self.store.account(new), self.account)
        self.assertIsNone(self.store.login("alix@exemple.test", PASSWORD))

    def test_changer(self):
        session, other = self.store.open_session(self.account), self.store.open_session(self.account)
        self.assertTrue(self.store.change_password(self.account, session, "", PASSWORD))  # Compte d'avant les mots de passe.
        self.assertIsNone(self.store.account(other))
        self.assertFalse(self.store.change_password(self.account, session, "faux", "un tout autre secret"))
        waiting = self.token()
        self.assertTrue(self.store.change_password(self.account, session, PASSWORD, "un tout autre secret"))
        self.assertIsNone(self.store.ticket_address(waiting))
        self.assertEqual(self.store.account(session), self.account)
        self.assertIsNotNone(self.store.login("alix@exemple.test", "un tout autre secret"))
        self.assertFalse(self.store.change_password(self.account, "x", "un tout autre secret", PASSWORD))

    def test_echeances(self):
        token = self.token()
        self.now += LIFETIMES[CONFIRM]
        self.assertIsNone(self.store.enter(token, PASSWORD))
        session = self.store.enter(self.token(), PASSWORD)
        self.now += SESSION_LIFETIME - timedelta(seconds=1)
        self.assertEqual(self.store.account(session), self.account)
        self.now += timedelta(seconds=1)
        self.assertIsNone(self.store.account(session))
        token = self.token()
        self.now += LIFETIMES[RECOVER]
        self.assertIsNone(self.store.enter(token, PASSWORD))

    def sent_in_a_day(self, address="alix@exemple.test"):
        """Courriels partis si quelqu'un demande toutes les vingt minutes."""
        count = 0
        for _ in range(72):
            self.store.request_link(address, URL, signup=True)
            count += len(self.mails())
            self.now += timedelta(minutes=20)
        return count

    def test_plafonds_par_adresse(self):
        self.assertFalse(self.store.request_link("inconnu@exemple.test", URL))
        self.assertFalse(self.store.request_link("pas une adresse", URL, signup=True))
        for address in ("inconnu@exemple.test", "alix@exemple.test"):  # Inconnue, ou compte jamais confirmé : même plafond.
            self.assertEqual([self.sent_in_a_day(address) for _ in range(5)], [1, 1, 0, 0, 0])
        self.now += timedelta(days=30)
        self.store.enter(self.token(), PASSWORD)
        self.assertEqual([self.sent_in_a_day() for _ in range(3)], [3, 3, 3])

    def test_plafonds_du_site(self):
        for i in range(PER_SITE[CONFIRM] + 5):
            self.assertEqual(self.store.full(CONFIRM), i >= PER_SITE[CONFIRM])
            self.store.request_link(f"n{i}@exemple.test", URL, signup=True)
        self.assertEqual(len(self.mails()), PER_SITE[CONFIRM])
        self.assertFalse(self.store.full(RECOVER))
        self.store.enter(self.store.operator_link(self.account), PASSWORD)
        self.token()  # Un joueur inscrit remplace toujours son mot de passe.
        self.now += timedelta(days=1)
        self.assertFalse(self.store.full(CONFIRM))

    def test_adresses_en_boucle(self):
        """Le cas qui a motivé NBL-D424 : soixante adresses en boucle donnaient 7 200 courriels par jour."""
        count = 0
        for _ in range(24):
            for i in range(60):
                self.store.request_link(f"n{i}@exemple.test", URL, signup=True)
            count += len(self.mails())
            self.now += timedelta(hours=1)
        self.assertEqual(count, 60)

    def test_ne_plus_m_ecrire(self):
        self.store.request_link("nouveau@exemple.test", URL, signup=True)
        (mail,) = self.mails()
        stop = re.search(r"/ne-plus-ecrire\?jeton=(\S+)", mail.body).group(1)
        entry = re.search(r"/entrer\?jeton=(\S+)", mail.body).group(1)
        self.assertTrue(self.store.stop(stop))
        self.assertFalse(self.store.stop(stop))
        self.assertTrue(self.store.is_blocked("nouveau@exemple.test"))
        self.assertIsNone(self.store.enter(entry, PASSWORD))
        self.now += timedelta(days=40)
        self.assertFalse(self.store.request_link("nouveau@exemple.test", URL, signup=True))

    def test_ne_plus_m_ecrire_n_ecarte_pas_un_joueur(self):
        self.store.request_link("alix@exemple.test", URL)
        self.assertNotIn("ne-plus-ecrire", self.mails()[0].body)  # Compte déjà connu.
        self.store.request_link("nouveau@exemple.test", URL, signup=True)
        body = self.mails()[0].body
        entry, stop = (re.search(rf"/{path}\?jeton=(\S+)", body).group(1) for path in ("entrer", "ne-plus-ecrire"))
        self.store.enter(entry, PASSWORD)
        self.assertFalse(self.store.stop(stop))
        self.assertIsNotNone(self.store.login("nouveau@exemple.test", PASSWORD))
        self.store.request_link("tard@exemple.test", URL, signup=True)
        stop = re.search(r"/ne-plus-ecrire\?jeton=(\S+)", self.mails()[0].body).group(1)
        self.now += timedelta(seconds=MEMORY)
        self.assertFalse(self.store.stop(stop))

    def test_revocation(self):
        session = self.store.enter(self.token(), PASSWORD)
        waiting = self.token()
        self.store.revoke(self.account)
        self.assertIsNone(self.store.account(session))
        self.assertIsNone(self.store.enter(waiting, PASSWORD))
        self.assertIsNotNone(self.store.login("alix@exemple.test", PASSWORD))

    def test_aucun_secret_dans_la_base_apres_envoi(self):
        token = self.token()
        session = self.store.enter(token, PASSWORD)
        raw = self.path.read_bytes()
        for secret in (token, session, PASSWORD):
            self.assertNotIn(secret.encode(), raw)
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_base_d_avant_les_mots_de_passe(self):
        session = self.store.open_session(self.account)
        with closing(sqlite3.connect(self.path)) as db, db:
            for table in ("password", "ticket", "stop", "sent"):
                db.execute(f"DROP TABLE {table}")
        self.store = AccessStore.reopen(self.path, clock=lambda: self.now)
        self.assertEqual(self.store.account(session), self.account)
        self.assertFalse(self.store.has_password(self.account))
        self.assertEqual(self.store.account(self.store.enter(self.token(), PASSWORD)), self.account)

    def test_file_des_courriels(self):
        self.store.request_link("alix@exemple.test", URL)
        first = self.store.reserve_mail()
        self.assertIsNone(self.store.reserve_mail())  # Déjà réservé : aucun double envoi.
        self.store.settle_mail(first, sent=False)
        self.assertIsNone(self.store.reserve_mail())
        self.now += RETRY_DELAY
        self.assertEqual(self.store.reserve_mail(), first)
        self.store.settle_mail(first, sent=False)
        self.now += LIFETIMES[CONFIRM]
        self.assertIsNone(self.store.reserve_mail())  # Un lien périmé ne part plus.

    def test_reouverture(self):
        session = self.store.enter(self.token(), PASSWORD)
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

    def ask(self, address, app=None, path="/mot-de-passe-oublie", **more):
        """Demande un lien comme une personne : la page, puis le formulaire avec la réponse à sa question."""
        return self.call(path, request(self.call(path, app=app)[2], address), app=app, **more)

    def sign_in(self, password=PASSWORD, address="alix@exemple.test", **more):
        return self.call("/connexion", {"adresse": address, "motdepasse": password}, **more)

    def login(self):
        status, headers, _ = self.call("/entrer", chosen(self.token()))
        self.assertEqual((status, headers["Location"]), ("303", "/"))
        return headers["Set-Cookie"]

    def test_parcours_complet(self):
        self.assertEqual(self.call("/rapport")[1]["Location"], "/connexion")
        self.assertIn('name="motdepasse"', self.call("/connexion")[2])
        self.assertEqual(self.ask("Alix@exemple.test")[0], "200")
        token = re.search(r"jeton=(\S+)", self.store.reserve_mail().body).group(1)
        # Une messagerie qui visite le lien ne le consomme pas.
        for _ in range(2):
            status, headers, page = self.call("/entrer", query=f"jeton={token}")
            self.assertEqual((status, "Set-Cookie" in headers), ("200", False))
            self.assertIn(f'value="{token}"', page)
            self.assertIn('value="alix@exemple.test" readonly', page)
        for fields in ({**chosen(token), "encore": "autre"}, chosen(token, "court")):  # Le lien reste bon.
            status, headers, page = self.call("/entrer", fields)
            self.assertEqual((status, "Set-Cookie" in headers), ("422", False))
            self.assertIn(f'value="{token}"', page)
            self.assertNotIn(PASSWORD, page)
        setting = self.call("/entrer", chosen(token))[1]["Set-Cookie"]
        for flag in ("__Host-nebula=", "Path=/;", "HttpOnly", "SameSite=Lax", "Secure"):
            self.assertIn(flag, setting)
        cookie = setting.partition(";")[0]
        self.assertEqual(self.call("/rapport", cookie=cookie)[2], "jeu")
        self.assertEqual(set(self.seen), {self.account})
        self.assertEqual(self.call("/entrer", chosen(token))[0], "403")
        self.assertEqual(self.call("/entrer", query=f"jeton={token}")[0], "403")
        self.assertIn("Max-Age=0", self.call("/deconnexion", {}, cookie=cookie, method="POST")[1]["Set-Cookie"])
        self.assertEqual(self.call("/rapport", cookie=cookie)[0], "303")
        status, headers, _ = self.sign_in()
        self.assertEqual((status, headers["Location"]), ("303", "/"))
        self.assertEqual(self.call("/rapport", cookie=headers["Set-Cookie"].partition(";")[0])[2], "jeu")
        self.assertIsNone(self.store.reserve_mail())

    def test_connexion_refusee_sans_rien_reveler(self):
        self.login()
        wrong = self.sign_in("faux")
        self.assertEqual((wrong[0], "Set-Cookie" in wrong[1]), ("403", False))
        other = self.sign_in(address="nul@exemple.test")
        self.assertEqual(other[2].replace("nul@exemple.test", "alix@exemple.test"), wrong[2])

    def test_essais_limites_par_adresse(self):
        self.login()
        limit = TRIES_PER_ADDRESS[0][1]
        for i in range(limit):
            self.assertEqual(self.sign_in("faux", REMOTE_ADDR=f"192.0.2.{i}")[0], "403")
        self.assertEqual(self.sign_in(REMOTE_ADDR="192.0.2.99")[0], "429")  # Même le bon : sinon l'attaquant le saurait.
        self.assertEqual(self.call("/entrer", chosen(self.token()))[0], "303")  # L'oubli reste possible et rend l'accès.
        for _ in range(limit + 1):
            self.assertEqual(self.sign_in(REMOTE_ADDR="192.0.2.99")[0], "303")  # Un essai juste ne compte pas.

    def test_essais_limites_par_visiteur(self):
        with patch("nebula.comptes.access.matches", return_value=False):
            for i in range(TRIES_PER_VISITOR[0][1]):
                self.assertEqual(self.sign_in("faux", f"n{i}@exemple.test")[0], "403")
            self.assertEqual(self.sign_in("faux", "encore@exemple.test")[0], "429")
            self.assertEqual(self.sign_in("faux", "encore@exemple.test", REMOTE_ADDR="192.0.2.8")[0], "403")

    def test_changer_de_mot_de_passe(self):
        self.assertEqual(self.call("/mot-de-passe")[0], "303")
        cookie = "__Host-nebula=" + self.store.open_session(self.account)
        page = self.call("/mot-de-passe", cookie=cookie)[2]  # Compte d'avant NBL-D424, encore connecté.
        self.assertIn("Choisir un mot de passe", page)
        fields = {"actuel": "", "motdepasse": PASSWORD, "encore": PASSWORD}
        self.assertEqual(self.call("/mot-de-passe", {**fields, "encore": "autre"}, cookie=cookie)[0], "422")
        self.assertEqual(self.call("/mot-de-passe", fields, cookie=cookie)[0], "200")
        self.assertIn("Mot de passe actuel", self.call("/mot-de-passe", cookie=cookie)[2])
        self.assertEqual(self.call("/mot-de-passe", fields, cookie=cookie)[0], "403")
        self.assertEqual(self.call("/mot-de-passe", {**fields, "actuel": PASSWORD}, cookie=cookie)[0], "200")
        self.assertEqual(self.sign_in()[0], "303")

    def test_un_autre_site_ne_connecte_personne(self):
        self.login()
        for origin, status in (("cross-site", "400"), ("same-site", "400"), ("same-origin", "303")):
            self.assertEqual(self.sign_in(HTTP_SEC_FETCH_SITE=origin)[0], status)

    def test_creation_ouverte_ou_non(self):
        self.assertEqual(self.call("/creer-un-compte")[0], "303")
        self.assertNotIn("creer-un-compte", self.call("/connexion")[2])
        app = with_access(self.inner, self.store, URL, signup=True)
        self.assertIn("/creer-un-compte", self.call("/connexion", app=app)[2])
        self.ask("nouveau@exemple.test", app=app)
        self.assertIsNone(self.store.reserve_mail())  # « Oublié » n'écrit pas à une adresse inconnue.
        self.ask("nouveau@exemple.test", app=app, path="/creer-un-compte")
        body = self.store.reserve_mail().body
        status, headers, _ = self.call("/entrer", chosen(re.search(r"entrer\?jeton=(\S+)", body).group(1)), app=app)
        self.assertEqual(status, "303")

    def test_ne_plus_m_ecrire(self):
        self.store.request_link("nouveau@exemple.test", URL, signup=True)
        token = re.search(r"ne-plus-ecrire\?jeton=(\S+)", self.store.reserve_mail().body).group(1)
        self.assertIn("Confirmez", self.call("/ne-plus-ecrire", query=f"jeton={token}")[2])
        self.assertFalse(self.store.is_blocked("nouveau@exemple.test"))  # Ouvrir le lien ne fait rien.
        self.assertEqual(self.call("/ne-plus-ecrire", {"jeton": token})[0], "200")
        self.assertTrue(self.store.is_blocked("nouveau@exemple.test"))
        self.assertEqual(self.call("/ne-plus-ecrire", {"jeton": token})[0], "403")

    def test_plafond_du_site_signale(self):
        told = []
        app = with_access(self.inner, self.store, URL, signup=True, full=told.append)
        with patch.dict(PER_SITE, {CONFIRM: 1}):
            with self.assertLogs("nebula", "WARNING"):
                first = self.ask("a@exemple.test", app=app, path="/creer-un-compte")[2]
                second = self.ask("b@exemple.test", app=app, path="/creer-un-compte")[2]
        self.assertNotIn("réessayez demain", first)
        self.assertIn("réessayez demain", second)
        self.assertEqual(told, [CONFIRM, CONFIRM])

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
        page = self.call("/mot-de-passe-oublie")[2]
        form = request(page, "alix@exemple.test")
        wrong = self.call("/mot-de-passe-oublie", {**form, "reponse": str(answer(page) + 1)})
        self.assertEqual(wrong[0], "422")
        self.assertIn("réponse", wrong[2])
        self.assertNotEqual(request(wrong[2], "")["jeton"], form["jeton"])  # Une nouvelle question est posée.
        changes = [{"reponse": reply} for reply in ("", "sept", "123", "-1")]
        changes += [{"jeton": token} for token in ("", "x", form["jeton"][:-1], form["jeton"] + "0", "9" + form["jeton"])]
        for i, change in enumerate(changes):  # Un visiteur par essai : la limite par visiteur a son propre test.
            self.assertEqual(self.call("/mot-de-passe-oublie", {**form, **change}, REMOTE_ADDR=f"192.0.2.{i}")[0], "422", change)
        self.assertIsNone(self.store.reserve_mail())
        self.assertEqual(self.call("/mot-de-passe-oublie", form)[0], "422")  # Une mauvaise réponse a usé le formulaire.
        self.assertIn('value="alix@exemple.test"', wrong[2])  # L'adresse saisie revient avec la nouvelle question.
        form = request(wrong[2], "alix@exemple.test")
        self.assertEqual(self.call("/mot-de-passe-oublie", {**form, "reponse": f" 0{form['reponse']} "})[0], "200")
        self.assertIsNotNone(self.store.reserve_mail())
        self.now += timedelta(seconds=61)
        self.assertEqual(self.call("/mot-de-passe-oublie", form)[0], "422")  # Un formulaire ne sert qu'une fois.
        late = request(self.call("/mot-de-passe-oublie")[2], "alix@exemple.test")
        self.now += timedelta(seconds=QUESTION_LIFETIME + 1)
        self.assertEqual(self.call("/mot-de-passe-oublie", late)[0], "422")
        self.assertIsNone(self.store.reserve_mail())

    def test_champ_piege(self):
        honest = self.ask("alix@exemple.test")
        self.assertIsNotNone(self.store.reserve_mail())
        self.now += timedelta(days=1)
        form = request(self.call("/mot-de-passe-oublie")[2], "alix@exemple.test", site="https://publicite.example")
        self.assertEqual(self.call("/mot-de-passe-oublie", form), honest)  # Le robot ne voit aucune différence.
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
        self.assertEqual(self.call("/mot-de-passe-oublie", **near)[0], "200")  # La page reste lisible.
        self.now += timedelta(seconds=span + 1)
        self.assertEqual(self.ask("alix@exemple.test", **near)[0], "200")

    def test_visiteurs_suivis_en_nombre_borne(self):
        gate = Limiter(lambda: 1000.0, REQUESTS_PER_VISITOR)
        with patch("nebula.comptes.access_guards.VISITORS", 3):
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
        form = request(self.call("/mot-de-passe-oublie")[2], "a")
        self.assertEqual(self.call("/mot-de-passe-oublie", {**form, "autre": "b"})[0], "400")
        self.assertEqual(self.call("/mot-de-passe-oublie", {"adresse": "a"})[0], "400")
        self.assertEqual(self.call("/entrer", {"adresse": "a"})[0], "400")
        self.assertEqual(self.call("/entrer", chosen("x"))[0], "403")
        self.assertEqual(self.call("/deconnexion")[0], "405")
        self.assertEqual(self.call("/mot-de-passe-oublie", method="PUT")[0], "405")
        self.assertEqual(self.call("/entrer", {"jeton": "x"})[0], "400")
        page = self.call("/ne-plus-ecrire", query=urlencode({"jeton": '"><script>'}))[2]
        self.assertNotIn("<script>", page)

    def test_adresse_publique_et_prefixe(self):
        for wrong in ("nebula.example", "ftp://nebula.example", "http://nebula.example", "https://nebula.example/?a=1"):
            with self.assertRaises(ValueError):
                with_access(self.inner, self.store, wrong)
        app = with_access(self.inner, self.store, "http://127.0.0.1:8765/jeu/", secure=False)
        self.assertEqual(self.call("/rapport", app=app)[1]["Location"], "/jeu/connexion")
        self.assertIn('class="marque" href="/jeu/"', self.call("/connexion", app=app)[2])
        self.ask("alix@exemple.test", app=app)
        self.assertIn("http://127.0.0.1:8765/jeu/entrer?jeton=", self.store.reserve_mail().body)

    def test_base_indisponible(self):
        cookie = self.login().partition(";")[0]
        self.path.unlink()
        self.assertEqual(self.call("/rapport", cookie=cookie)[0], "503")


if __name__ == "__main__":
    unittest.main()
