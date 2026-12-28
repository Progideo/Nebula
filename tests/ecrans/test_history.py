"""Historique des parties terminées et statistiques (NBL-D420)."""

from contextlib import closing
from datetime import timedelta
from io import BytesIO
import sqlite3

from nebula.ecrans.history import by_player, by_role
from nebula.partie.publication import Standing
from nebula.site.game_folder import _ACCESS
from nebula.site.lobby_records import NewGame
from tests.site.test_lobby import ADMIN, ROLES, SiteCase


class HistoryTests(SiteCase):
    def finish(self, number, totals, *, forced=False):
        """Termine la partie `number` : `totals` donne les points de chaque inscrit, dans l'ordre des comptes j0, j1…"""
        with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:
            db.execute("UPDATE game SET state = 'terminee', turn = 10, deadline = ? WHERE id = ?", (self.now.timestamp(), number))
            if forced:
                db.execute("INSERT INTO forced(game) VALUES (?)", (number,))
        names = {f"Joueur {i}": self.account(f"j{i}") for i in range(len(totals))}
        scores = dict(zip(names, totals), **{"Absent 1": 5})
        standings = tuple(Standing(name, ROLES[i % 7], total, 1 + sum(o > total for o in scores.values()),
                                   list(scores.values()).count(total) > 1, tuple(total * turn // 10 for turn in range(1, 11)))
                          for i, (name, total) in enumerate(sorted(scores.items(), key=lambda item: -item[1])))
        self.assertTrue(self.lobby.record_results(number, standings, names))
        self.now += timedelta(days=1)

    def page(self, account, query=""):
        session, seen = self.site.access.open_session(account), {}
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/historique", "QUERY_STRING": query, "SCRIPT_NAME": "",
                   "wsgi.input": BytesIO(b""), "HTTP_COOKIE": f"__Host-nebula={session}"}
        body = b"".join(self.site.app()(environ, lambda state, headers, *_: seen.update(status=state[:3]))).decode()
        return seen["status"], body

    def test_historique_et_statistiques(self):
        outsider = self.account("dehors")
        self.assertIn("Aucune partie n’est encore terminée", self.page(outsider)[1])
        self.enroll(3)
        self.finish(1, [300, 100, 300])  # Partie publique n° 1 : deux premiers ex æquo.
        with self.site.access._transaction() as db:
            second = self.lobby._ensure_open(db)  # La partie publique suivante s'ouvre.
        self.enroll(2, game=second)
        self.finish(second, [50, 400], forced=True)  # Essai lancé de force : hors statistiques.
        private = self.lobby.open_game(NewGame("Entre amis", 1, 7, 9))
        self.lobby.invite(private, ("j0@exemple.test", "j1@exemple.test"))
        self.enroll(2, game=private)
        self.finish(private, [900, 10])

        results = self.lobby.public_results()
        self.assertEqual({(r.game, r.player) for r in results}, {(1, f"Joueur {i}") for i in range(3)})  # Ni absent, ni essai, ni privée.
        players = by_player(results)
        first = players[self.account("j0")]
        self.assertEqual((first.name, first.games, first.wins, first.best_place, first.best, first.rate), ("Joueur 0", 1, 1, 1, 300, 100))
        self.assertEqual(players[self.account("j1")].wins, 0)
        self.assertEqual(sum(line.games for line in by_role(results)), 3)

        status, body = self.page(outsider)
        self.assertEqual(status, "200")
        self.assertIn("Partie n° 1</a>", body)
        self.assertIn("Partie n° 2</a> · essai", body)
        self.assertNotIn("Entre amis", body)  # Une partie privée ne se montre qu'à ses joueurs et aux administrateurs.
        self.assertNotIn("Mes statistiques", body)
        self.assertNotIn("900", body)
        self.assertNotIn("exemple.test", body)
        self.assertIn("Joueur 0 et Joueur 2", body)  # Vainqueurs ex æquo.
        for account in (self.account("j0"), self.site.access.invite(ADMIN)):
            self.assertIn("Entre amis</a> · privée", self.page(account)[1])
        self.assertIn("Mes statistiques", self.page(self.account("j0"))[1])

        status, detail = self.page(outsider, "partie=1")
        self.assertEqual(status, "200")
        self.assertIn("Vainqueurs ex æquo : Joueur 0", detail)
        self.assertIn("Absent 1", detail)
        self.assertNotIn("Revoir ma partie", detail)
        self.assertIn("10 tours / 3 joueurs", detail)
        self.assertIn('<th scope="col" class="nombre">Points</th>', detail)  # Le titre s'aligne comme ses chiffres.
        self.assertIn('<th scope="col" class="nombre">T10</th>', detail)
        self.assertIn('<th scope="col">Classe</th><th scope="col" class="nombre">Parties</th>', body)
        self.assertEqual(self.page(outsider, f"partie={private}")[0], "404")
        self.assertEqual(self.page(outsider, "partie=99")[0], "404")
        self.assertEqual(self.page(outsider, "partie=1&x=1")[0], "404")
        self.assertEqual(self.page(self.account("j1"), f"partie={private}")[0], "200")

        self.lobby.delete_account(self.account("j2"))  # Son résultat reste pour sa classe, plus pour un joueur.
        after = self.lobby.public_results()
        self.assertEqual(len(after), 3)
        self.assertEqual(len(by_player(after)), 2)
        self.assertIn("Joueur 2", self.page(outsider, "partie=1")[1])

    def test_partie_a_un_seul_inscrit(self):
        self.enroll(1)
        self.finish(1, [300], forced=True)
        self.assertIn("10 tours / 1 joueur", self.page(self.account("j0"), "partie=1")[1])
