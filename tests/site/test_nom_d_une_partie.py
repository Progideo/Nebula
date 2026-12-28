"""Chaque partie a un nom, « Partie X » si le site l'ouvre d'office, que tout administrateur change (NBL-D514)."""

from contextlib import closing
from datetime import timedelta
import sqlite3

from nebula.partie.annexes import Annexes
from nebula.partie.publication import PlayerAccessDenied
from nebula.site.game_folder import _ANNEXES
from nebula.site.lobby_records import ERASED, NewGame, State
from tests.site.test_arbitre_et_historique import RefereeCase
from tests.site.test_lobby import ADMIN


class NameTests(RefereeCase):
    def label(self, number):
        return self.lobby.roster(number)[0].label

    def rename(self, cookie, number, name):
        return self.post(cookie, "/admin/renommer", page="/admin/partie", query=f"id={number}", partie=str(number),
                         nouveau_nom=name)

    def test_le_numero_de_la_partie(self):
        """Une partie créée à la main prend un numéro : la suivante du site le saute."""
        self.assertEqual([self.label(n) for n in (1, 2)], ["Partie 1", "Partie 2"])
        created = self.lobby.open_game(NewGame("Du samedi", 1, 7, 9), self.admin)
        self.enroll(7)
        self.site.launch()
        following = self.lobby.public_game()
        self.assertEqual((created, following.id, following.label), (3, 4, "Partie 4"))

    def test_renommer_dans_chaque_etat(self):
        for state in State:
            with closing(sqlite3.connect(self.site.folder / "comptes.sqlite3")) as db, db:
                db.execute("UPDATE game SET state = ? WHERE id = 1", (state,))
            self.lobby.rename(1, f"  Essai   {state.value} ")
            self.assertEqual(self.label(1), f"Essai {state.value}")
        for wrong in ("", "   ", "x" * 61, "a\0b"):
            with self.refused("nom"):
                self.lobby.rename(1, wrong)
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.rename(99, "Inconnue")

    def test_partie_supprimee(self):
        """Son classement gardé paraît encore dans l'historique : son nom se change aussi."""
        self.start(turns=0)
        with closing(sqlite3.connect(self.site.folder / "comptes.sqlite3")) as db, db:
            db.execute("UPDATE game SET state = 'terminee', turn = 10 WHERE id = 1")
            db.execute("INSERT INTO result VALUES (1, 'A', 'pirate', 5, 1, 0, '[5]', NULL, 0, 1)")
        self.lobby.erase(1, "Partie 1", keep=True)
        self.assertEqual(self.lobby.roster(1)[0].shelved, ERASED)
        admin = self.login(ADMIN)
        self.assertEqual(self.rename(admin, 1, "La première")["status"], 303)
        self.assertIn("La première</a>", self.get(admin, "/historique")["body"])

    def test_par_la_fiche(self):
        admin, player = self.login(ADMIN), self.login("j0@exemple.test")
        self.assertEqual(self.rename(admin, 2, "Le <duel>")["status"], 303)
        self.assertIn("Le &lt;duel&gt;", self.get(player, "/")["body"])
        refused = self.rename(admin, 2, " ")
        self.assertEqual(refused["status"], 400)
        self.assertIn("Donnez à la partie un nom", refused["body"])
        self.assertEqual(self.post(player, "/admin/renommer", partie="2", nouveau_nom="Volée")["status"], 404)
        self.assertEqual(self.label(2), "Le <duel>")

    def test_une_partie_commencee(self):
        """Joueurs, arbitre et courriels voient le nouveau nom aussitôt ; les notes restent et le tour suivant passe."""
        admin, player = self.start(), self.login("j0@exemple.test")
        self.assertIn("Partie 1", self.get(player, "/partie/1/carte")["body"])
        self.assertIn("Partie 1", self.get(admin, "/arbitre/1/revoir")["body"])
        notes = Annexes.open(self.site.game_folder(1) / _ANNEXES, clock=lambda: self.now)
        notes.mark(self.account("j0"), "Partie 1", "saisie", "mode", "legacy")
        self.mails()
        self.rename(admin, 1, "La grande guerre")
        for cookie, path in ((player, "/partie/1/carte"), (admin, "/arbitre/1/revoir"), (player, "/")):
            body = self.get(cookie, path)["body"]
            self.assertIn("La grande guerre", body)
            self.assertNotIn("Partie 1", body)
        orders = self.get(player, "/partie/1/carte", "voir=ordres")["body"]
        self.assertIn("# La grande guerre", orders)  # Sa saisie en texte lui est restée.
        self.now += timedelta(days=1)
        self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].turn, 3)
        self.assertTrue(all("La grande guerre" in m.subject for m in self.mails()))

    def test_le_mode_cruel_reste_dit_avant_la_connexion(self):
        """Le nom d'une partie du site ne dit plus son mode : la page de connexion l'ajoute."""
        self.assertIn('Partie 2</strong><span class="muted">CRUEL, 0 / 8', self.call("/connexion")["body"])
