"""Messages non lus, monde suivant, historique détaillé, arbitre et ses messages (NBL-D496 à NBL-D500)."""

from contextlib import closing
from datetime import timedelta
import re
import sqlite3
import unittest
from unittest.mock import patch
from urllib.parse import quote

from nebula.comptes.access import AccessStorageError
from nebula.partie.annexes import MAX_REPLIES, Annexes
from nebula.partie.diplomacy import ConversationStorageError
from nebula.partie.durable import DurabilityError
from nebula.partie.durable_conversations import DurableConversations
from nebula.partie.send_checks import Reminder
from nebula.site.game_folder import _ACCESS
from nebula.site.game_source import GameSource
from nebula.site.lobby import Lobby
from nebula.site.lobby_records import LobbyError, NewGame, Rules, State
from nebula.site.site import Site
from tests.ecrans import test_board_web
from tests.site import test_lobby
from tests.site.test_lobby import ADMIN


SECOND = "second@exemple.test"


def _bare(cls):
    """La classe d'un autre module sans ses tests : seulement sa mise en place et ses outils."""
    return type("Outils", (cls,), {name: None for name in dir(cls) if name.startswith("test_")})


class RefereeCase(_bare(test_lobby.WebTests)):
    def setUp(self):
        super().setUp()
        self.admin = self.account("admin")
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))

    def second(self):
        self.lobby.add_administrator(SECOND)
        return self.account("second")

    def start(self, turns=1):
        self.enroll(7)
        self.site.launch()
        for _ in range(turns):
            self.now += timedelta(days=1)
            self.site.advance()
        return self.login(ADMIN)

    def get(self, cookie, path, query=""):
        return self.call(path, cookie=cookie, query=query)


class ChoiceTests(RefereeCase):
    def test_un_arbitre_des_l_ouverture(self):
        for number in (1, 2):  # La partie standard et la partie CRUEL.
            self.assertEqual(self.lobby.referee(number), (self.admin, ADMIN))

    def test_choisi_avant_le_depart_seulement(self):
        second = self.second()
        self.assertEqual(self.lobby.referee(1)[0], self.admin)
        self.mails()
        self.lobby.choose_referee(self.admin, 1, second)
        self.lobby.choose_referee(self.admin, 1, second)  # Une seconde fois : rien de plus.
        self.assertEqual(self.lobby.referee(1), (second, SECOND))
        self.assertEqual([m.address for m in self.mails()], [SECOND])  # Celui qui agit n'est pas prévenu de son propre geste.
        for wrong in (self.account("j0"), "inconnu"):
            with self.refused("arbitre_inscrit"):
                self.lobby.choose_referee(self.admin, 1, wrong)
        self.enroll(7)
        self.site.launch()
        with self.assertRaises(LobbyError):
            self.lobby.choose_referee(self.admin, 1, self.admin)
        self.assertEqual(self.lobby.referee(1)[0], second)

    def test_un_arbitre_qui_s_inscrit_cede_sa_place(self):
        second = self.second()
        self.lobby.enroll(self.admin, 1, "Chef", ("pirate", "empereur", "marchand"), 10, 7)
        self.assertEqual(self.lobby.referee(1)[0], second)
        with self.refused("arbitre_inscrit"):
            self.lobby.choose_referee(second, 1, self.admin)
        self.lobby.withdraw(self.admin, 1)
        self.assertEqual(self.lobby.referee(1)[0], second)  # Le désigné le reste.

    def test_tous_les_administrateurs_inscrits(self):
        self.lobby.enroll(self.admin, 1, "Chef", ("pirate", "empereur", "marchand"), 10, 7)
        self.assertIsNone(self.lobby.referee(1))
        self.enroll(6)
        self.site.launch()
        self.assertEqual(self.lobby.roster(1)[0].state, State.RUNNING)  # La partie part quand même.
        cookie = self.login(ADMIN)
        self.assertIn("Aucun arbitre", self.get(cookie, "/admin/partie", "id=1")["body"])
        self.assertEqual(self.get(cookie, "/arbitre/1/revoir")["status"], 404)
        second = self.second()  # Un administrateur de plus : désigné aussitôt, même en cours de partie.
        self.assertEqual(self.lobby.referee(1)[0], second)

    def test_destitue_ou_bloque_il_ne_voit_plus_rien(self):
        second = self.second()
        self.lobby.choose_referee(self.admin, 1, second)
        self.start()
        self.assertTrue(self.lobby.arbitrates(second, 1))
        self.assertFalse(self.lobby.arbitrates(self.admin, 1))
        self.lobby.remove_administrator(self.admin, second)
        self.assertFalse(self.lobby.arbitrates(second, 1))
        self.assertTrue(self.lobby.arbitrates(self.admin, 1))

    def test_personne_ne_se_fait_arbitre_en_silence(self):
        second = self.second()
        self.start()
        self.mails()
        self.lobby.add_administrator("tiers@exemple.test")
        self.lobby.remove_administrator(second, self.admin)
        self.assertEqual(self.lobby.referee(1)[1], "tiers@exemple.test")  # Pas celui qui vient d'écarter l'arbitre.
        told = [m.address for m in self.mails() if "l'arbitre de « Partie n° 1 »" in m.subject]
        self.assertEqual(sorted(told), sorted([ADMIN, SECOND, "tiers@exemple.test"]))

    def test_partie_privee_et_base_anterieure(self):
        second = self.second()
        number = self.lobby.open_game(NewGame("Entre amis", 1, 7, 9, 16), second)
        self.assertEqual(self.lobby.referee(number)[0], second)
        self.enroll(7)
        self.site.launch()
        with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:  # Comme avant cette version, partie en cours.
            db.execute("DROP TABLE referee")
        again = Site(self.site.folder, clock=lambda: self.now)
        again.launch()
        again.advance()
        self.assertIsNotNone(again.lobby.referee(1))

    def test_l_administration_le_montre_et_le_change(self):
        second = self.second()
        cookie = self.login(ADMIN)
        place = dict(page="/admin/partie", query="id=1", partie="1")
        self.assertEqual(self.post(cookie, "/admin/arbitre", compte=second, **place)["headers"]["Location"], "/admin/partie?id=1&avis=arbitre_choisi")
        page = self.get(cookie, "/admin/partie", "id=1&avis=arbitre_choisi")["body"]
        self.assertIn("L’arbitre est désigné.", page)
        self.assertIn(f">{SECOND}</strong>", page)
        refused = self.post(cookie, "/admin/arbitre", compte=self.account("j0"), **place)
        self.assertEqual(refused["status"], 400)
        self.assertIn("Cette personne ne peut pas arbitrer", refused["body"])
        player = self.login("j0@exemple.test")
        self.assertEqual(self.post(player, "/admin/arbitre", partie="1", compte=self.account("j0"))["status"], 404)
        self.start()
        self.assertNotIn('action="/admin/arbitre"', self.get(cookie, "/admin/partie", "id=1")["body"])


class FollowTests(RefereeCase):
    def test_lui_seul_suit_la_partie(self):
        second = self.second()
        referee = self.start()
        self.assertEqual(self.lobby.referee(1)[0], self.admin)
        self.assertIn('href="/arbitre/1/"', self.get(referee, "/")["body"])
        self.assertEqual(self.get(referee, "/arbitre/1/")["headers"]["Location"], "/arbitre/1/revoir")
        page = self.get(referee, "/arbitre/1/revoir")
        self.assertEqual(page["status"], 200)
        self.assertIn("Fin du tour 01", page["body"])
        self.assertIn("secret pour les joueurs", page["body"])
        self.assertEqual(self.get(referee, "/partie/1/carte")["status"], 404)  # Il n'y joue pas.
        for cookie in (self.login(SECOND), self.login("j0@exemple.test"), ""):
            for path in ("", "revoir", "messages"):
                self.assertIn(self.get(cookie, f"/arbitre/1/{path}")["status"], (404,) if cookie else (303, 404), path)
        self.assertNotIn('href="/arbitre/1/"', self.get(self.login(SECOND), "/")["body"])
        self.assertTrue(self.lobby.arbitrates(self.admin, 1) and not self.lobby.arbitrates(second, 1))
        self.assertEqual(self.get(referee, "/arbitre/2/revoir")["status"], 404)  # Pas encore commencée.

    def test_rien_du_tour_ouvert(self):
        referee = self.start()
        self.assertEqual(self.get(referee, "/arbitre/1/revoir", "tour=1")["status"], 200)
        for query in ("tour=2", "tour=-1", "tour=x", "tour=1&tour=1", "autre=1", "joueur=Personne", "monde=1&joueur=Joueur+0"):
            self.assertEqual(self.get(referee, "/arbitre/1/revoir", query)["status"], 404, query)
        self.assertNotIn('id="fiche"', self.get(referee, "/arbitre/1/revoir", "monde=9999")["body"])

    def test_partie_a_peine_lancee(self):
        referee = self.start(turns=0)
        page = self.get(referee, "/arbitre/1/revoir")
        self.assertEqual(page["status"], 200)
        self.assertEqual(self.get(referee, "/arbitre/1/revoir", "joueur=Joueur+0")["status"], 200)

    def test_monde_par_monde_et_joueur_par_joueur(self):
        referee = self.start(turns=2)
        for turn in (0, 1, 2):
            page = self.get(referee, "/arbitre/1/revoir", f"tour={turn}")["body"]
            worlds = sorted(set(re.findall(r"monde=(\d+)#ici", page)), key=int)
            self.assertGreater(len(worlds), 100)
            for world in worlds[::30]:
                seen = self.get(referee, "/arbitre/1/revoir", f"tour={turn}&monde={world}")
                self.assertEqual(seen["status"], 200)
                self.assertRegex(seen["body"], rf'id="fiche"[^>]*>(?s:.*?)Monde {world}\b')
            for n in range(7):
                seen = self.get(referee, "/arbitre/1/revoir", f"tour={turn}&joueur=Joueur+{n}")
                self.assertEqual(seen["status"], 200)
                self.assertIn(f"Compte rendu de Joueur {n}", seen["body"])
                self.assertIn(f"« Vous » désigne Joueur {n}.", seen["body"])
                self.assertNotIn("/partie/1/", seen["body"])  # Les liens restent chez l'arbitre.

    def test_les_joueurs_seulement_apres_la_fin(self):
        self.start()
        player = self.login("j0@exemple.test")
        for query in ("", "tour=1", "tour=1&monde=1", "tour=1&joueur=Joueur+1"):
            seen = self.get(player, "/partie/1/revoir", query)
            self.assertEqual((seen["status"], seen["headers"]["Location"]), (303, "/partie/1/carte"), query)
        for _ in range(9):
            self.now += timedelta(days=1)
            self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].state, State.ENDED)
        self.assertIn("Compte rendu de Joueur 1", self.get(player, "/partie/1/revoir", "tour=1&joueur=Joueur+1")["body"])
        self.assertIn('id="fiche"', self.get(player, "/partie/1/revoir", "tour=1&monde=1")["body"])
        referee = self.login(ADMIN)
        self.assertNotIn("secret pour les joueurs", self.get(referee, "/arbitre/1/revoir")["body"])


class LetterTests(RefereeCase):
    def write(self, cookie, player, text, **more):
        return self.post(cookie, "/arbitre/1/messages", page="/arbitre/1/messages", query=f"joueur={quote(player)}", joueur=player, message=text, **more)

    def reply(self, cookie, text):
        page = self.get(cookie, "/partie/1/messages")["body"]
        form = page.partition('action="/partie/1/messages/arbitre"')[2]
        token = re.search(r'name="jeton" value="([^"]+)"', form)
        return token and self.call("/partie/1/messages/arbitre", {"jeton": token[1], "message": text}, cookie)

    def test_aller_et_retour(self):
        referee = self.start()
        player, other = self.login("j0@exemple.test"), self.login("j1@exemple.test")
        self.assertIsNone(self.reply(player, "Bonjour"))  # Un joueur n'ouvre pas la conversation.
        self.assertNotIn('class="non-lus"', self.get(player, "/partie/1/carte")["body"])
        self.assertEqual(self.write(referee, "Joueur 0", "Votre pseudonyme <b>zut</b> problème")["headers"]["Location"],
                         "/arbitre/1/messages?joueur=Joueur+0&avis=remis")
        self.assertIn('class="non-lus"', self.get(player, "/partie/1/carte")["body"])
        self.assertNotIn('class="non-lus"', self.get(other, "/partie/1/carte")["body"])
        page = self.get(player, "/partie/1/messages")["body"]
        self.assertIn("Votre pseudonyme &lt;b&gt;zut&lt;/b&gt; problème", page)
        self.assertNotIn(ADMIN, page)
        self.assertNotIn('class="non-lus"', self.get(player, "/partie/1/carte")["body"])  # Lu.
        self.assertNotIn("zut", self.get(other, "/partie/1/messages")["body"])
        self.assertIn("avis=reponse", self.reply(player, "Je le change")["headers"]["Location"])
        self.assertIn('class="non-lus"', self.get(referee, "/arbitre/1/revoir")["body"])
        self.assertIn("Je le change", self.get(referee, "/arbitre/1/messages", "joueur=Joueur+0")["body"])
        self.assertNotIn('class="non-lus"', self.get(referee, "/arbitre/1/revoir")["body"])

    def test_refus(self):
        referee, player = self.start(), self.login("j0@exemple.test")
        for text in ("", "   ", "x" * 5000):
            self.assertIn("avis=saisie", self.write(referee, "Joueur 0", text)["headers"]["Location"])
        for form in ({"jeton": "faux", "joueur": "Joueur 0", "message": "x"}, {"joueur": "Joueur 0", "message": "x"}):
            self.assertEqual(self.call("/arbitre/1/messages", form, referee)["status"], 404)
        self.assertEqual(self.call("/arbitre/1/messages", {"jeton": "x", "joueur": "Joueur 0", "message": "x"}, player)["status"], 404)
        self.assertEqual(self.get(referee, "/arbitre/1/messages", "joueur=Personne")["status"], 404)
        self.assertEqual(self.call("/arbitre/1/revoir", {"jeton": "x"}, referee)["status"], 404)
        page = self.get(referee, "/arbitre/1/messages", "joueur=Joueur+0")["body"]
        self.assertIn("aucun message", page)

    def test_partie_terminee_le_message_se_lit_encore(self):
        referee, player = self.start(), self.login("j0@exemple.test")
        self.write(referee, "Joueur 0", "Bravo à tous")
        for _ in range(9):
            self.now += timedelta(days=1)
            self.site.advance()
        self.assertIn('class="non-lus"', self.get(player, "/partie/1/classement")["body"])
        self.assertIn("Bravo à tous", self.get(player, "/partie/1/messages")["body"])
        self.assertNotIn('class="non-lus"', self.get(player, "/partie/1/classement")["body"])
        self.assertEqual(self.get(self.login("j1@exemple.test"), "/partie/1/messages")["status"], 303)  # Rien à lui montrer.

    def test_courriel_a_chaque_message(self):
        referee = self.start()
        self.mails()
        self.write(referee, "Joueur 0", "Réunion <mardi>\r\nà 20 h")
        mail, = self.mails()
        self.assertEqual((mail.address, mail.subject), ("j0@exemple.test", "Nebula, Partie n° 1 : message de l'arbitre"))
        self.assertIn("\n\nRéunion <mardi>\nà 20 h\n\n", mail.body)
        self.assertIn(f"{test_lobby.URL}/partie/1/messages", mail.body)
        self.assertNotIn(ADMIN, mail.body)
        self.assertIn("avis=deja", self.write(referee, "Joueur 0", "Réunion <mardi>\r\nà 20 h")["headers"]["Location"])  # Un second clic.
        self.assertIn("avis=saisie", self.write(referee, "Joueur 0", " ")["headers"]["Location"])
        self.assertEqual(self.mails(), [])
        self.now += timedelta(minutes=11)
        self.write(referee, "Joueur 0", "Réunion <mardi>\r\nà 20 h")  # Voulu, plus tard.
        self.assertEqual(len(self.mails()), 1)

    def test_a_tous_les_joueurs(self):
        referee = self.start()
        self.mails()
        sent = self.post(referee, "/arbitre/1/messages", page="/arbitre/1/messages", query="tous=oui", tous="oui", message="Pause demain")
        self.assertEqual(sent["headers"]["Location"], "/arbitre/1/messages?tous=oui&avis=remis")
        mails = self.mails()
        self.assertEqual(sorted(m.address for m in mails), [f"j{n}@exemple.test" for n in range(7)])
        self.assertFalse(any("exemple.test" in m.body.replace(test_lobby.URL, "") for m in mails))
        page = self.get(referee, "/arbitre/1/messages", "tous=oui&avis=remis")["body"]
        self.assertEqual(page.count('<p class="diplomacy-message">Pause demain</p>'), 1)
        player, other = self.login("j0@exemple.test"), self.login("j1@exemple.test")
        self.assertIn("Pause demain", self.get(player, "/partie/1/messages")["body"])
        self.reply(player, "Entendu de ma part")
        self.assertNotIn("Entendu", self.get(other, "/partie/1/messages")["body"])
        self.assertNotIn("Entendu", self.get(referee, "/arbitre/1/messages", "tous=oui")["body"])
        self.assertIn("Entendu", self.get(referee, "/arbitre/1/messages", "joueur=Joueur+0")["body"])
        token = re.search(r'name="jeton" value="([^"]+)"', page)[1]
        for form in ({"tous": "non"}, {"tous": "oui", "joueur": "Joueur 0"}, {}, {"tous": "oui", "autre": "x"}):
            self.assertEqual(self.call("/arbitre/1/messages", {"jeton": token, "message": "x", **form}, referee)["status"], 404, form)
        self.assertEqual(self.get(referee, "/arbitre/1/messages", "tous=oui&joueur=Joueur+0")["status"], 404)

    def test_partie_illisible_rien_n_est_remis_a_moitie(self):
        referee = self.start()
        self.mails()
        token = re.search(r'name="jeton" value="([^"]+)"', self.get(referee, "/arbitre/1/messages", "joueur=Joueur+0")["body"])[1]
        real, calls = GameSource.member, []

        def member(source, name):
            calls.append(name)
            if len(calls) > 7:  # La liste des joueurs se lit, puis la partie tombe en panne.
                raise DurabilityError("panne")
            return real(source, name)
        with patch.object(GameSource, "member", member):
            self.assertEqual(self.call("/arbitre/1/messages", {"jeton": token, "joueur": "Joueur 0", "message": "Bonsoir"}, referee)["status"], 503)
        self.assertEqual(len(calls), 8)
        self.assertIn("avis=remis", self.write(referee, "Joueur 0", "Bonsoir")["headers"]["Location"])  # Le nouvel essai part vraiment.
        self.assertEqual(len(self.mails()), 1)

    def test_joueur_sans_adresse(self):
        referee = self.start(turns=10)
        self.lobby.delete_account(self.account("j0"))
        self.mails()
        self.assertIn("avis=sans_adresse", self.write(referee, "Joueur 0", "Bonsoir")["headers"]["Location"])
        self.assertEqual(self.mails(), [])

    def test_courriel_en_panne(self):
        referee, player = self.start(), self.login("j0@exemple.test")
        with patch.object(Lobby, "_mail", side_effect=AccessStorageError("panne")), self.assertLogs("nebula", "WARNING"):
            self.assertIn("avis=sans_courriel", self.write(referee, "Joueur 0", "Bonsoir")["headers"]["Location"])
        self.assertIn("Bonsoir", self.get(player, "/partie/1/messages")["body"])

    def test_retours_a_la_ligne_du_navigateur(self):
        referee = self.start()
        self.assertIn("avis=remis", self.write(referee, "Joueur 0", "\r\n".join(["12345"] * 333))["headers"]["Location"])

    def test_reponses_limitees(self):
        annexes = Annexes.open(self.site.folder / "essai.sqlite3", clock=lambda: self.now)
        with self.assertRaises(ValueError):
            annexes.answer_referee("p", "A", "seul")
        self.assertEqual(annexes.write_players("p", ["A"], "ouvre"), ("A",))
        for _ in range(MAX_REPLIES):
            annexes.answer_referee("p", "A", "réponse")
        with self.assertRaisesRegex(ValueError, "trop_de_reponses"):
            annexes.answer_referee("p", "A", "de trop")
        with self.assertRaises(ValueError):
            annexes.answer_referee("p", "B", "pas ouverte")
        self.assertEqual(annexes.write_players("p", ["A", "B"], "ouvre"), ("B",))  # Une réponse entre-temps n'y change rien.
        self.now += timedelta(days=1)
        annexes.answer_referee("p", "A", "le lendemain")


class BoardCase(_bare(test_board_web.BoardTests)):
    def test_monde_suivant(self):
        """Sans connaître la partie : des rappels posés sur quatre mondes, dont un qui ne porte qu'une flotte vide."""
        ids = sorted((w.id for w in self.home().knowledge.worlds), key=int)[:4]
        self.assertEqual(len(ids), 4)
        rows = tuple(Reminder("monde", w, w, "à faire") for w in (ids[2], ids[0], ids[1])) + (
            Reminder("flotte", "1", ids[1], "à faire"), Reminder("flotte", "2", ids[3], "vide", empty=True))
        go = lambda body: (re.search(r'href="/carte\?monde=(\d+)">Monde suivant à traiter \((\d+)\)', body) or [None] * 3)
        with patch("nebula.ecrans.desk.reminders_of", lambda *_: rows):
            shown = lambda world: self.call(f"/carte?monde={world}")["body"]
            for here, following, left in ((ids[0], ids[1], "2"), (ids[1], ids[2], "2"), (ids[2], ids[0], "2"), (ids[3], ids[0], "3")):
                self.assertEqual((go(shown(here))[1], go(shown(here))[2]), (following, left), here)
            self.assertNotIn("Rien à faire ici", shown(ids[3]))
            skip = next(f for r, f in self.forms(shown(ids[1])) if r == "/carte/ecarter" and "lieu" in f)
            self.assertIn("périmée", self.call("/carte/ecarter", skip | {"jeton": "faux"})["body"])
            late = self.call("/carte/ecarter", skip | {"tour": "7"})  # Une page restée ouverte n'agit pas sur un autre tour.
            self.assertIn("périmée", late["body"])
            self.assertEqual(go(shown(ids[1]))[2], "2")
            done = self.call("/carte/ecarter", skip)
            self.assertIn(f"monde={ids[2]}", done["url"])  # Les deux rappels du monde sont écartés, et on passe au suivant.
            self.assertEqual((go(done["body"])[1], go(done["body"])[2]), (ids[0], "1"))
            last = self.call("/carte/ecarter", skip | {"lieu": ids[2]})
            self.assertIn(f"monde={ids[0]}", last["url"])
            self.assertIn("Dernier monde à traiter.", last["body"])
            self.assertIn("Aucun monde n’attend d’ordre.", self.call("/carte/ecarter", skip | {"lieu": ids[0]})["body"])
            self.assertNotIn("Aucun monde n’attend d’ordre.", self.call("/carte", name="Bellatrix")["body"])  # Chacun les siens.

    def test_non_lus_par_onglet(self):
        with self.met("Ariane", "Bellatrix"):
            count = lambda name, path="/carte": [int(n) for n in re.findall(r'class="non-lus"[^>]*>(\d+)', self.call(path, name=name)["body"])]
            self.assertEqual(count("Bellatrix"), [])
            sheet = next(f for r, f in self.forms(self.call(f"/carte?monde={self.home('Ariane').knowledge.own_fleets[0].world}")["body"]) if r == "/carte/envoyer")
            self.call("/carte/envoyer", sheet)
            secret = self.form(self.call("/messages")["body"], destinataire="Bellatrix")
            for text in ("un", "deux"):
                self.call("/messages/anonyme", secret | {"message": text})
            self.assertEqual(count("Bellatrix")[0], 3)
            self.assertEqual(count("Ariane"), [])
            # Un message anonyme ne trahit pas son auteur et chaque onglet ne marque que ce qu'il montre.
            self.call("/messages?onglet=anonymes", name="Bellatrix")
            left = count("Bellatrix")
            self.assertLess(left[0] if left else 0, 3)

    def test_une_panne_des_messages_ne_coupe_pas_le_jeu(self):
        def broken(*_):
            raise ConversationStorageError("stockage")
        with patch.object(DurableConversations, "list", broken), self.assertLogs("nebula", "WARNING"):
            self.assertEqual(self.call("/carte")["status"], 200)


if __name__ == "__main__":
    unittest.main()
