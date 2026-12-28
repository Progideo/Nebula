"""Un administrateur crée une partie privée ou publique, la date, la lance et en clôt les tours (NBL-D513)."""

from contextlib import closing
from datetime import timedelta
import sqlite3

from nebula.creation.launch import CRUEL_PLAYERS
from nebula.partie.publication import PlayerAccessDenied
from nebula.site.game_folder import _ACCESS
from nebula.site.lobby_records import NewGame, Rules, State
from nebula.site.site import Site
from tests.site.test_arbitre_et_historique import SECOND, RefereeCase
from tests.site.test_lobby import ADMIN, STANDARD


CREATED = 3  # Un site neuf ouvre deux parties d'office.
FORM = {"nom": "Du samedi", "jours": "2", "minimum": "7", "maximum": "9", "mondes": "16", "chose": "oui",
        "diplomatie": "oui", **STANDARD}


class CreatedCase(RefereeCase):
    def open(self, **choices):
        values = {"label": "Du samedi", "turn_days": 1, "minimum": 7, "maximum": 9, "worlds": 16, **choices}
        return self.lobby.open_game(NewGame(**values), self.admin)

    def later(self, days):
        return self.now + timedelta(days=days)

    def state(self, number=CREATED):
        return self.lobby.roster(number)[0].state

    def told(self, text):
        """Adresses des courriels en attente dont le sujet contient ce texte ; vide la file."""
        return sorted(m.address for m in self.mails() if text in m.subject)


class DepartureTests(CreatedCase):
    def test_publique_a_cote_des_parties_du_site(self):
        self.open(private=False)
        self.assertEqual([g.id for g in self.lobby.proposed()], [1, 2, CREATED])
        self.assertEqual([g.id for g, _, _ in self.lobby.for_player(self.account("j0"))], [1, 2, CREATED])
        self.enroll(1, game=CREATED)  # Sans invitation.
        with self.refused("minimum"):
            self.enroll(1, start=1, game=CREATED, minimum=6)
        self.assertEqual(self.lobby.referee(CREATED), (self.admin, ADMIN))

    def test_a_la_date_prevue_et_pas_avant(self):
        """Pleine ou non, privée ou publique, la partie attend sa date ; le premier tour dure ensuite un tour entier."""
        for number, private in ((CREATED, False), (CREATED + 1, True)):
            self.open(private=private, maximum=8, start=self.later(10))
        self.lobby.invite(CREATED + 1, tuple(f"j{i}@exemple.test" for i in range(9)))
        self.enroll(8, game=CREATED)
        self.enroll(7, game=CREATED + 1)
        self.now += timedelta(days=10, seconds=-1)
        self.assertEqual(self.lobby.freeze_created(), [])
        self.now += timedelta(seconds=1)
        self.mails()
        self.assertEqual(self.lobby.freeze_created(), [CREATED, CREATED + 1])
        self.assertEqual(self.told("commence sans vous"), ["j7@exemple.test", "j8@exemple.test"])  # Invités, pas inscrits.
        self.assertCountEqual(self.site.launch(), [CREATED, CREATED + 1])
        self.assertEqual([self.lobby.roster(n)[0].deadline for n in (CREATED, CREATED + 1)], [self.later(1)] * 2)

    def test_date_passee_sans_assez_de_joueurs(self):
        self.open(private=False, start=self.later(1))
        self.enroll(6, game=CREATED)
        self.now += timedelta(days=2)
        self.mails()
        for expected in ([ADMIN, *(f"j{i}@exemple.test" for i in range(6))], []):  # Une seule fois.
            self.assertEqual(self.lobby.freeze_created(), [])
            self.assertEqual(self.told("attend des joueurs"), expected)
        self.enroll(1, start=6, game=CREATED)
        self.assertEqual(self.lobby.freeze_created(), [CREATED])

    def test_qui_voulait_plus_de_joueurs_est_prevenu(self):
        self.open(private=False, start=self.later(1))
        self.enroll(7, game=CREATED)
        self.enroll(1, start=7, game=CREATED, minimum=9)
        self.now += timedelta(days=1)
        self.mails()
        self.assertEqual(self.lobby.freeze_created(), [CREATED])
        self.assertEqual(self.told("commence sans vous"), ["j7@exemple.test"])
        self.assertFalse(any(entry for _, entry, _ in self.lobby.for_player(self.account("j7"))))

    def test_sans_date(self):
        self.open(private=False, maximum=7)
        self.open(private=True, maximum=7)
        self.lobby.invite(CREATED + 1, tuple(f"j{i}@exemple.test" for i in range(7)))
        for number in (CREATED, CREATED + 1):
            self.enroll(7, game=number)
        self.now += timedelta(days=300)
        self.assertEqual(self.lobby.freeze_created(), [CREATED])  # La partie privée attend l'administrateur.

    def test_changer_la_date(self):
        number = self.open(private=False, start=self.later(5))
        self.enroll(7, game=number)
        self.mails()
        self.lobby.choose_start(number, self.later(5))  # La même : personne n'est dérangé.
        self.assertEqual(self.told("date de départ"), [])
        self.lobby.choose_start(number, self.later(2))
        self.assertEqual(len(self.told("date de départ")), 7)
        for wrong in (self.now, self.later(-1), self.later(366)):
            with self.refused("debut"):
                self.lobby.choose_start(number, wrong)
        self.now += timedelta(days=2)
        self.assertEqual(self.lobby.freeze_created(), [number])
        with self.refused("trop_tard"):
            self.lobby.choose_start(number, self.later(1))
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.choose_start(1, self.later(1))  # Celle du site suit les réglages généraux.

    def test_les_invites_connaissent_la_date(self):
        number = self.open(start=self.later(5))
        self.lobby.invite(number, ("j0@exemple.test",))
        self.assertIn(f"{self.later(5):%d/%m/%Y}", self.mails()[0].body)
        self.lobby.choose_start(number, self.later(1))
        self.assertEqual(self.told("date de départ"), ["j0@exemple.test"])
        self.now += timedelta(days=2)
        self.lobby.invite(number, ("j1@exemple.test",))
        self.assertNotIn("commence le", self.mails()[0].body)  # Une date passée ne s'annonce plus.

    def test_depart_automatique_sans_decision_de_l_administrateur(self):
        """Le maximum baisse sous le minimum d'un joueur : la partie part seule, son courriel n'accuse personne."""
        self.lobby.configure(Rules(1, 1, 7, 12))
        self.enroll(8, minimum=12)
        self.lobby.configure(Rules(1, 1, 7, 8))
        self.site.launch()
        self.assertFalse(any("a décidé de la lancer" in m.body for m in self.mails()))

    def test_lancer_ou_forcer_avant_la_date(self):
        for number, count, force in ((CREATED, 8, False), (CREATED + 1, 2, True)):
            self.open(private=False, start=self.later(5))
            self.enroll(count, game=number, minimum=9)
            if force:
                with self.refused("pas_assez"):
                    self.lobby.launch(number)
            self.lobby.launch(number, force=force)
            self.mails()
            self.assertEqual(self.site.launch(), [number])
            self.assertEqual(sum("moins de joueurs que votre minimum de 9" in m.body for m in self.mails()), count)

    def test_cruel(self):
        """Huit joueurs quoi que dise la demande ; la diplomatie se choisit."""
        self.open(cruel=True, private=False, diplomacy=False, start=self.later(1))
        self.open(cruel=True, diplomacy=True)
        games = [self.lobby.roster(n)[0] for n in (CREATED, CREATED + 1)]
        self.assertEqual([(g.cruel, g.private, g.diplomacy, g.minimum, g.maximum) for g in games],
                         [(True, False, False, 8, 8), (True, True, True, 8, 8)])
        for i in range(CRUEL_PLAYERS):
            self.lobby.enroll(self.account(f"j{i}"), CREATED, f"Joueur {i}")
        self.now += timedelta(days=1)
        self.assertEqual(self.site.launch(), [CREATED])
        self.assertEqual({entry.role for entry, _ in self.lobby.roster(CREATED)[1]}, {"empereur"})
        self.assertEqual([g.id for g in self.lobby.proposed()], [1, 2])  # Aucune autre n'ouvre à sa place.

    def test_annuler(self):
        self.open(private=False)
        self.enroll(2, game=CREATED)
        self.mails()
        self.lobby.cancel(CREATED)
        self.assertEqual(self.told("annulée"), ["j0@exemple.test", "j1@exemple.test"])
        self.assertEqual(self.state(), State.CANCELLED)

    def test_partie_creee_avec_une_base_anterieure(self):
        """Sans la table des parties créées, une partie est privée, standard, sans date."""
        number = self.open()
        with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:
            db.execute("DROP TABLE created")
        lobby = Site(self.site.folder, clock=lambda: self.now).lobby
        game = lobby.roster(number)[0]
        self.assertEqual((game.private, game.cruel, game.start, game.automatic), (True, False, None, False))
        lobby.choose_start(number, self.later(3))
        self.assertEqual(lobby.roster(number)[0].start, self.later(3))


class TurnTests(CreatedCase):
    def test_l_arbitre_clot_un_tour_d_une_partie_ordinaire(self):
        """Lui seul ; sans lui, le tour se clôt à son échéance."""
        second = self.second()
        self.enroll(7)
        self.site.launch()
        for other in (second, self.account("j0")):
            self.assertFalse(self.lobby.closes_turns(other, 1))
            with self.assertRaises(PlayerAccessDenied):
                self.lobby.close_turn(other, 1, 1)
        self.now += timedelta(hours=1)
        self.lobby.close_turn(self.admin, 1, 1)
        self.site.advance()
        self.assertEqual((self.lobby.roster(1)[0].turn, self.lobby.roster(1)[0].deadline), (2, self.later(1)))
        self.now += timedelta(days=1)
        self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].turn, 3)

    def test_sans_arbitre_seulement_un_essai(self):
        """Tous les administrateurs jouent : ils ne closent que les tours d'une partie lancée de force."""
        self.enroll(6)
        self.lobby.enroll(self.admin, 1, "Joueur admin", ("pirate", "empereur", "marchand"), 10, 7)
        self.site.launch()
        self.assertIsNone(self.lobby.referee(1))
        self.assertFalse(self.lobby.closes_turns(self.admin, 1))
        number = self.lobby.public_game().id
        self.lobby.enroll(self.admin, number, "Joueur admin", ("pirate", "empereur", "marchand"), 10, 7)
        self.lobby.launch(number, force=True)
        self.site.launch()
        self.assertTrue(self.lobby.closes_turns(self.admin, number))


class ScreenTests(CreatedCase):
    def create(self, cookie, **changes):
        return self.post(cookie, "/admin/creer", page="/admin/nouvelle", **{**FORM, **changes})

    def test_formulaire(self):
        admin = self.login(ADMIN)
        page = self.get(admin, "/admin/nouvelle")["body"]
        self.assertIn("Création d’une partie", page)
        wrong = self.create(admin, acces="publique", mode="cruel", debut="2020-01-01T10:00")
        self.assertEqual(wrong["status"], 400)
        for kept in ('value="publique" selected', 'value="cruel" selected', 'value="2020-01-01T10:00"', "date de départ à venir"):
            self.assertIn(kept, wrong["body"])
        for field, value in (("acces", "x"), ("mode", "x")):
            self.assertEqual(self.create(admin, **{field: value})["status"], 404)
        self.assertEqual(self.create(admin, debut="demain")["status"], 400)
        start = self.later(4).replace(second=0, microsecond=0)
        made = self.create(admin, acces="publique", debut=start.strftime("%Y-%m-%dT%H:%M"))
        self.assertEqual(made["headers"]["Location"], f"/admin/partie?id={CREATED}&avis=creee_publique")
        game = self.lobby.roster(CREATED)[0]
        self.assertEqual((game.private, game.cruel, game.start, game.turn_days), (False, False, start, 2))

    def test_cruel_sans_nombre_de_joueurs(self):
        """Le script de la page n'envoie pas les nombres de joueurs, fixes en CRUEL."""
        admin = self.login(ADMIN)
        fields = {name: value for name, value in FORM.items() if name not in ("minimum", "maximum", "diplomatie")}
        made = self.post(admin, "/admin/creer", page="/admin/nouvelle", **{**fields, "mode": "cruel"})
        self.assertEqual(made["status"], 303)
        self.assertEqual(self.lobby.roster(CREATED)[0].maximum, CRUEL_PLAYERS)

    def test_date_et_lancement_par_la_fiche(self):
        admin, player = self.login(ADMIN), self.login("j0@exemple.test")
        self.open(private=False, start=self.later(3))
        place = dict(page="/admin/partie", query=f"id={CREATED}", partie=str(CREATED))
        page = self.get(admin, "/admin/partie", f"id={CREATED}")["body"]
        self.assertIn(f'value="{self.later(3):%Y-%m-%dT%H:%M}"', page)
        self.assertNotIn("/admin/inviter", page)
        self.assertEqual(self.post(player, "/admin/debut", partie=str(CREATED), debut="")["status"], 404)
        self.assertEqual(self.post(admin, "/admin/debut", debut="2020-01-01T10:00", **place)["status"], 400)
        self.assertIn("Son départ est prévu le", self.get(player, "/inscription", f"partie={CREATED}")["body"])
        self.assertIn("Départ le <time", self.get(player, "/")["body"])
        self.assertEqual(self.post(admin, "/admin/debut", debut="", **place)["status"], 303)
        self.assertIsNone(self.lobby.roster(CREATED)[0].start)
        self.assertNotIn("Départ le", self.get(player, "/")["body"])
        self.enroll(7, game=CREATED)
        self.assertIn("Lancer la partie maintenant", self.get(admin, "/admin/partie", f"id={CREATED}")["body"])
        self.assertEqual(self.post(admin, "/admin/lancer", confirmer="oui", inscrits="7", **place)["status"], 303)
        self.assertEqual(self.state(), State.LAUNCHING)

    def test_cloture_montree_au_seul_arbitre(self):
        self.second()
        self.enroll(7)
        self.site.launch()
        self.assertIn("Clore le tour maintenant", self.get(self.login(ADMIN), "/admin/partie", "id=1")["body"])
        other = self.get(self.login(SECOND), "/admin/partie", "id=1")["body"]
        self.assertNotIn("/admin/clore", other)
        self.assertNotIn("Ordres non rendus", other)

    def test_historique_et_statistiques(self):
        """Une partie créée publique compte comme celles du site ; une partie privée reste à ses joueurs."""
        for private, cruel in ((False, False), (True, False), (False, True)):
            number = self.open(private=private, cruel=cruel)
            with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:
                db.execute("UPDATE game SET state = 'terminee', turn = 10, deadline = 0 WHERE id = ?", (number,))
                db.execute("INSERT INTO result VALUES (?, 'A', 'pirate', 5, 1, 0, '[5]', NULL, 0, 1)", (number,))
        self.assertEqual([game.id for game, _ in self.lobby.history(self.account("j0"))], [CREATED + 2, CREATED])
        self.assertEqual({result.game for result in self.lobby.public_results()}, {CREATED})
