"""La diplomatie s'ouvre ou se ferme à la création, puis jusqu'au départ (NBL-D510)."""

from datetime import timedelta
import re
import unittest

from nebula.creation.launch import CRUEL_PLAYERS
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import (
    COMPLETE_PROFILE, CRUEL_PROFILE, CRUEL_TURNS, DIPLOMATIC_ACTIONS, Action, Order, Profile, action_supported,
    diplomacy_supported, game_profile, is_cruel, profile_supported,
)
from nebula.site.game_folder import _GAME
from nebula.site.game_source import GameSource
from nebula.site.lobby_records import NewGame, State
from tests.site.test_arbitre_et_historique import RefereeCase
from tests.site.test_lobby import STANDARD

CRUEL = 2  # Deuxième partie d'un site neuf.


class ProfileTests(unittest.TestCase):
    def test_chaque_jeu_de_regles_a_son_usage_et_son_ecart(self):
        self.assertEqual([game_profile(cruel=c) for c in (False, True)], [COMPLETE_PROFILE, CRUEL_PROFILE])
        self.assertEqual(game_profile(cruel=False, diplomacy=True), COMPLETE_PROFILE)
        self.assertEqual(game_profile(cruel=True, diplomacy=False), CRUEL_PROFILE)
        for cruel in (False, True):
            for diplomacy in (False, True):
                profile = game_profile(cruel=cruel, diplomacy=diplomacy)
                self.assertTrue(profile_supported(profile))
                self.assertEqual((is_cruel(profile), diplomacy_supported(profile)), (cruel, diplomacy))
                self.assertEqual({a for a in Action if not action_supported(profile, a)},
                                 set() if diplomacy else DIPLOMATIC_ACTIONS)
        self.assertFalse(profile_supported(Profile(slice="complet/1", variants=("avec-diplomatie",))))


class ChoiceTests(RefereeCase):
    def source(self, number):
        return GameSource(self.site.game_folder(number) / _GAME, lambda: self.now)

    def allied(self, source, account, player, other):
        order = Order("1", player, Action.DECLARE_ALLY, player, other)
        return {d.code for d in source.submit(account, 1, (order,)).review.diagnostics}

    def test_a_la_creation_puis_jusqu_au_depart(self):
        open_game = self.lobby.open_game(NewGame("Avec", 1, 7, 7))
        closed = self.lobby.open_game(NewGame("Sans", 1, 7, 7, diplomacy=False))
        shown = lambda *numbers: [self.lobby.roster(n)[0].diplomacy for n in numbers]
        self.assertEqual(shown(1, CRUEL, open_game, closed), [True, False, True, False])
        for number in (1, CRUEL, open_game, closed):
            for wanted in (True, True, False, False, True):
                self.lobby.choose_diplomacy(number, wanted)
                self.assertEqual(shown(number), [wanted])
        self.enroll(7)
        self.site.launch()
        with self.refused("trop_tard"):
            self.lobby.choose_diplomacy(1, False)

    def test_par_les_ecrans_de_l_administration(self):
        admin = self.login("admin@exemple.test")
        self.assertIn('name="diplomatie" value="oui" checked', self.get(admin, "/admin/nouvelle")["body"])
        self.post(admin, "/admin/creer", page="/admin/nouvelle", nom="Sans", jours="1", minimum="7", maximum="7", mondes="16", **STANDARD)
        for number, first, second in ((3, "Activer", "Désactiver"), (CRUEL, "Activer", "Désactiver"), (1, "Désactiver", "Activer")):
            query = f"id={number}"
            self.assertIn(f"{first} la diplomatie</button>", self.get(admin, "/admin/partie", query)["body"])
            sent = self.post(admin, "/admin/diplomatie", page="/admin/partie", query=query, partie=str(number),
                             diplomatie="oui" if first == "Activer" else "non")
            self.assertEqual(sent["headers"]["Location"], f"/admin/partie?id={number}&avis=diplomatie")
            self.assertIn(f"{second} la diplomatie</button>", self.get(admin, "/admin/partie", query)["body"])
        player = self.login("j0@exemple.test")
        self.assertEqual(self.post(player, "/admin/diplomatie", partie="1", diplomatie="oui")["status"], 404)
        self.assertIn("Partie sans diplomatie", self.get(player, "/inscription", "partie=1")["body"])
        cruel = self.get(player, "/inscription", f"partie={CRUEL}")["body"]
        self.assertIn("la diplomatie est permise", cruel)
        self.assertNotIn("sans diplomatie", cruel)

    def test_une_partie_standard_sans_diplomatie(self):
        """Ni accord, ni carte, ni message entre joueurs ; l'arbitre reste joignable, et le dernier tour secret."""
        self.lobby.choose_diplomacy(1, False)
        referee, player = self.start(turns=0), self.login("j0@exemple.test")
        board = self.get(player, "/partie/1/carte")["body"]
        self.assertIn('href="/partie/1/messages"', board)
        self.assertNotIn("mettre_flotte_en_", board)
        self.assertRegex(board, r"Ordres T01\b(?! /)")
        self.assertEqual(self.get(player, "/partie/1/equipe")["headers"]["Location"], "/partie/1/carte")
        people = self.get(player, "/partie/1/joueurs")["body"]
        self.assertIn("Partie sans diplomatie", people)
        self.assertNotIn("CRUEL", people)
        source, account = self.source(1), self.account("j0")
        with self.assertRaises(PlayerAccessDenied):
            source.authorize_exchange(account, ("Joueur 1",))
        self.assertIn("ordre_hors_tranche", self.allied(source, account, "Joueur 0", "Joueur 1"))
        self.assertTrue(all(not f.peaceful for f in source.report(account).knowledge.own_fleets))
        page = self.get(player, "/partie/1/messages")["body"]
        self.assertIn("Écrire à l’arbitre", page)
        form = page.partition('action="/partie/1/messages/arbitre"')[2]
        token = re.search(r'name="jeton" value="([^"]+)"', form)[1]
        self.call("/partie/1/messages/arbitre", {"jeton": token, "message": "Une question"}, player)
        self.assertIn('Arbitre <span class="non-lus">1', self.get(referee, "/")["body"])
        self.assertIn("Une question", self.get(referee, "/arbitre/1/messages", "joueur=Joueur+0")["body"])
        self.now += timedelta(days=1)
        self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].turn, 2)

    def test_sans_arbitre_personne_n_est_invite_a_lui_ecrire(self):
        self.lobby.choose_diplomacy(1, False)
        self.lobby.enroll(self.admin, 1, "Chef", ("pirate", "empereur", "marchand"), 10, 7)  # Seul administrateur.
        self.enroll(6)
        self.site.launch()
        player = self.login("j0@exemple.test")
        self.assertNotIn('href="/partie/1/messages"', self.get(player, "/partie/1/carte")["body"])
        self.assertEqual(self.get(player, "/partie/1/messages")["headers"]["Location"], "/partie/1/carte")
        self.assertNotIn("écrire à l’arbitre", self.get(player, "/partie/1/joueurs")["body"])

    def test_le_texte_des_ordres_nomme_la_vraie_raison(self):
        self.lobby.choose_diplomacy(1, False)
        self.start(turns=0)
        player = self.login("j0@exemple.test")
        page = self.get(player, "/partie/1/carte")["body"]
        fields = lambda name, body: dict(re.findall(r'name="([^"]+)" value="([^"]*)"', body.partition(f'action="/partie/1{name}"')[2].partition("</form>")[0]))
        self.call("/partie/1/carte/mode", fields("/carte/mode", page) | {"mode": "legacy"}, player)
        page = self.get(player, "/partie/1/carte")["body"]
        ship = self.source(1).report(self.account("j0")).knowledge.own_fleets[0].id
        saved = self.call("/partie/1/carte/texte", fields("/carte/texte", page) | {"texte": f"F_{ship} P", "suite": ""}, player)
        self.assertIn("n’existe pas dans une partie sans diplomatie", saved["body"] or self.get(player, "/partie/1/carte")["body"])

    def test_une_partie_cruel_avec_diplomatie(self):
        self.lobby.choose_diplomacy(CRUEL, True)
        for i in range(CRUEL_PLAYERS):
            self.lobby.enroll(self.account(f"j{i}"), CRUEL, f"Joueur {i}")
        self.site.launch()
        game = self.lobby.roster(CRUEL)[0]
        self.assertEqual((game.state, game.diplomacy), (State.RUNNING, True))
        self.assertEqual([g.diplomacy for g in self.lobby.proposed() if g.cruel], [False])  # La suivante reprend l'usage.
        player, base = self.login("j0@exemple.test"), f"/partie/{CRUEL}"
        board = self.get(player, f"{base}/carte")["body"]
        self.assertIn(f"Ordres T01 / {CRUEL_TURNS}", board)
        self.assertEqual(self.get(player, f"{base}/messages")["status"], 200)
        self.assertIn("est ouverte dans celle-ci", self.get(player, f"{base}/aide")["body"])
        source, account = self.source(CRUEL), self.account("j0")
        self.assertEqual((source.is_cruel(account), source.has_diplomacy(account)), (True, True))
        self.assertNotIn("ordre_hors_tranche", self.allied(source, account, "Joueur 0", "Joueur 1"))


if __name__ == "__main__":
    unittest.main()
