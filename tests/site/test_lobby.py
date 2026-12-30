"""Comptes ouverts, inscriptions anonymes, départ, parties privées, administration (NBL-D404 à NBL-D408). Aucun
courriel réel."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from io import BytesIO
from itertools import combinations
from pathlib import Path
from random import Random
import re
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from nebula.comptes.access import CONFIRM, INVITE, PER_SITE
from nebula.comptes.courier import deliver_mail
from nebula.creation.launch import treasure_catalogue
from nebula.partie.durable import DurableGame
from nebula.partie.notices import early_reminder
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import TurnFlowError
from nebula.regles.research import CLASSES
from nebula.service import main
from nebula.site import lobby_texts
from nebula.site.backups import daily_copy
from nebula.site.game_folder import _ACCESS, _GAME, advance, status
from nebula.site.lobby_records import LobbyError, NewGame, Rules, State
from nebula.site.role_draw import assign_roles, participants
from nebula.site.site import Site, is_site, open_site
from tests.aides.connexion import PASSWORD, chosen, request


ROLES = sorted(CLASSES)
URL = "https://nebula.exemple.test"
ADMIN = "admin@exemple.test"
STANDARD = {"acces": "privee", "mode": "standard", "debut": ""}  # Création d'une partie, par son formulaire.


def access_lists(lobby):
    """Administrateurs, compte et adresse, puis adresses bloquées."""
    users = lobby.users()
    return [(u.account, u.address) for u in users if u.administrator], [u.address for u in users if u.blocked]


class ParticipantsTests(unittest.TestCase):
    def test_plus_grande_partie_acceptee(self):
        cases = (([7] * 6, ()), ([7] * 7, tuple(range(7))), ([7] * 7 + [9], tuple(range(7))),
                 ([7] * 7 + [9, 9], tuple(range(9))), ([12] * 11, ()), ([8] * 7, ()),
                 ([24] * 24, tuple(range(24))), ([10] * 9 + [7] * 7, tuple(range(16))))
        for minimums, expected in cases:
            with self.subTest(minimums=minimums):
                self.assertEqual(participants(minimums, 7, 24), expected)

    def test_comme_la_recherche_exhaustive(self):
        rng = Random(4)
        for _ in range(300):
            minimums, high = [rng.randint(2, 8) for _ in range(rng.randint(0, 8))], rng.randint(3, 8)
            best = max((size for size in range(2, high + 1) for group in combinations(minimums, size)
                        if all(min(m, high) <= size for m in group)), default=0)
            found = participants(minimums, 2, high)
            self.assertEqual(len(found), best)
            self.assertTrue(all(min(minimums[i], high) <= best for i in found))

    def test_maximum_abaisse_apres_les_inscriptions(self):
        self.assertEqual(participants([20] * 12, 7, 10), tuple(range(10)))  # Les premiers inscrits d'abord.


class RolesTests(unittest.TestCase):
    def test_sept_classes_reparties_a_une_pres(self):
        for count in range(7, 25):
            for seed in range(5):
                rng = Random(seed)
                given = assign_roles([tuple(rng.sample(ROLES, 3)) for _ in range(count)], rng)
                sizes = [given.count(role) for role in ROLES]
                self.assertEqual(sum(sizes), count)
                self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_preferences_suivies(self):
        wishes = [(role, *[r for r in ROLES if r != role][:2]) for role in ROLES * 2]
        self.assertEqual(assign_roles(wishes, Random(1)), tuple(ROLES * 2))
        same = assign_roles([("pirate", "empereur", "marchand")] * 7, Random(1))
        self.assertEqual(sorted(same), ROLES)


class SiteCase(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.now = datetime(2027, 1, 1, 9, tzinfo=timezone.utc)
        self.site = Site.create(self.root / "site", URL, ADMIN, clock=lambda: self.now)
        self.lobby = self.site.lobby

    def account(self, name):
        return self.site.access.invite(f"{name}@exemple.test")

    def enroll(self, count, start=0, game=1, minimum=7, **options):
        for i in range(start, start + count):
            self.lobby.enroll(self.account(f"j{i}"), game, options.get("name", f"Joueur {i}"),
                              tuple(ROLES[(i + k) % 7] for k in range(3)), 10, minimum)

    def mails(self):
        found = []
        deliver_mail(self.site.access, found.append)
        return found

    def refused(self, code):
        return self.assertRaisesRegex(LobbyError, f"^{code}$")


class LobbyTests(SiteCase):
    def test_inscription_modification_et_retrait(self):
        self.enroll(1)
        self.assertEqual([m.address for m in self.mails()], ["j0@exemple.test"])
        self.enroll(1, name="Autre")
        self.lobby.withdraw(self.account("j0"), 1)
        self.enroll(1)
        self.assertEqual(self.mails(), [])  # Une seule confirmation par partie.
        game, entry, removed = self.lobby.for_player(self.account("j0"))[0]
        self.assertEqual((game.count, entry.pseudonym, removed), (1, "Joueur 0", False))

    def test_saisies_refusees(self):
        self.enroll(1)
        account, roles = self.account("x"), tuple(ROLES[:3])
        for code, values in (("pseudonyme", ("", roles, 10, 7)), ("pseudonyme", ("a@b.c", roles, 10, 7)),
                             ("pseudonyme", ("a\u202eb", roles, 10, 7)), ("pseudonyme", ("x" * 41, roles, 10, 7)),
                             ("pseudonyme_pris", ("JOUEUR  0", roles, 10, 7)), ("classes", ("X", (ROLES[0],) * 3, 10, 7)),
                             ("classes", ("X", ("chose", *roles[:2]), 10, 7)), ("tour_final", ("X", roles, 9, 7)),
                             ("minimum", ("X", roles, 10, 6)), ("minimum", ("X", roles, 10, 25))):
            with self.subTest(code=code, values=values), self.refused(code):
                self.lobby.enroll(account, 1, *values)
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.enroll(account, 99, "X", roles, 10, 7)

    def test_une_partie_pleine_commence_et_la_suivante_ouvre(self):
        self.lobby.configure(Rules(turn_days=2, delay_days=5, minimum=7, maximum=8))
        self.enroll(7)
        self.assertIsNone(self.lobby.freeze_due())
        self.enroll(1, start=7, minimum=8)
        with self.refused("complete"):
            self.enroll(1, start=8)
        self.mails()
        self.assertEqual(self.site.launch(), [1])
        self.assertEqual(self.site.launch(), [])
        first, second = sorted((g for g in self.lobby.games() if not g.cruel), key=lambda g: g.id)
        self.assertEqual((first.state, first.count, first.turn, first.deadline),
                         (State.RUNNING, 8, 1, self.now + timedelta(days=2)))
        self.assertEqual((second.state, second.count, second.label), (State.OPEN, 0, "Partie 3"))
        mails = self.mails()
        self.assertEqual(sorted(m.address for m in mails), sorted([ADMIN, *(f"j{i}@exemple.test" for i in range(8))]))
        self.assertTrue(all("Joueur" not in m.body for m in mails))
        self.assertIn(f"{URL}/partie/1/", mails[0].body)

    def test_delai_et_minimum_des_joueurs(self):
        self.enroll(7)
        self.enroll(2, start=7, minimum=12)
        self.mails()
        self.now += timedelta(days=14) - timedelta(seconds=1)
        self.assertEqual(self.site.launch(), [])
        self.now += timedelta(seconds=1)
        self.assertEqual(self.site.launch(), [1])
        game, entries, _, _ = self.lobby.roster(3)
        self.assertEqual([(e.pseudonym, e.minimum) for e, _ in entries], [("Joueur 7", 12), ("Joueur 8", 12)])
        self.assertEqual(game.opened, self.now)
        moved = [m for m in self.mails() if "reportée" in m.subject]
        self.assertEqual([m.address for m in moved], ["j7@exemple.test", "j8@exemple.test"])
        self.assertIn("avec 7 joueurs, moins que votre minimum de 12", moved[0].body)
        self.assertFalse(self.lobby.plays(self.account("j7"), 1))
        self.assertTrue(self.lobby.plays(self.account("j6"), 1))

    def test_delai_passe_sans_assez_de_joueurs(self):
        self.enroll(6)
        self.enroll(1, start=6, minimum=8)
        self.mails()
        self.now += timedelta(days=15)
        self.assertEqual((self.site.launch(), self.site.launch()), ([], []))
        self.assertEqual(len(self.mails()), 7)  # Un seul avis chacun.
        self.enroll(1, start=7)
        self.assertEqual(self.site.launch(), [1])
        self.assertEqual(self.lobby.roster(1)[0].count, 8)

    def test_depart_repris_apres_un_arret(self):
        self.enroll(7)
        self.now += timedelta(days=14)
        with patch("nebula.site.site.write_game", side_effect=RuntimeError("panne")), self.assertLogs("nebula", "ERROR"):
            self.assertEqual(self.site.launch(), [])
        self.assertEqual(self.lobby.roster(1)[0].state, State.LAUNCHING)
        with self.refused("trop_tard"):
            self.lobby.withdraw(self.account("j0"), 1)
        self.assertEqual(self.site.launch(), [])  # Pas d'insistance.
        self.now += timedelta(minutes=5)
        with patch.object(self.lobby, "started", side_effect=RuntimeError("arrêt")), self.assertLogs("nebula", "ERROR"):
            self.site.launch()
        self.assertEqual(len([m for m in self.mails() if "ne démarre pas" in m.subject]), 1)
        self.now += timedelta(days=9)  # Bien plus qu'un tour : le premier reste entier.
        again = Site(self.site.folder, clock=lambda: self.now)
        self.assertEqual(again.launch(), [1])
        self.assertEqual(self.lobby.roster(1)[0].deadline, self.now + timedelta(days=3))
        self.assertIn(f"{self.now + timedelta(days=3):%d/%m/%Y}", self.mails()[0].body)

    def test_partie_privee(self):
        number = self.lobby.open_game(NewGame("Entre amis", 1, 7, 9, 16))
        self.assertEqual(self.lobby.invite(number, tuple(f"j{i}@exemple.test" for i in range(9)) + ("J0@exemple.test",)), 9)
        self.assertEqual(self.lobby.invite(number, ("j0@exemple.test",)), 0)
        self.assertEqual(len(self.mails()), 9)
        with self.assertRaises(PlayerAccessDenied):
            self.enroll(1, start=20, game=number)
        self.assertEqual([g.id for g, _, _ in self.lobby.for_player(self.account("j20"))], [1, 2])
        self.assertEqual([g.id for g, _, _ in self.lobby.for_player(self.account("j0"))], [1, 2, number])
        self.enroll(6, game=number)
        with self.refused("pas_assez"):
            self.lobby.launch(number)
        self.enroll(2, start=6, game=number)
        self.lobby.remove(number, self.account("j7"))
        with self.assertRaises(PlayerAccessDenied):
            self.enroll(1, start=7, game=number)
        self.now += timedelta(days=100)
        self.assertEqual(self.site.launch(), [])  # Jamais de départ automatique.
        self.mails()
        self.lobby.launch(number)
        self.assertEqual([m.address for m in self.mails()], ["j8@exemple.test"])  # Invité resté sans réponse.
        self.assertEqual(self.site.launch(), [number])
        self.assertEqual(self.lobby.roster(number)[0].deadline, self.now + timedelta(days=1))
        with self.refused("trop_tard"):
            self.lobby.remove(number, self.account("j0"))
        with closing(sqlite3.connect(self.site.folder / "comptes.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM game WHERE private = 0").fetchone(), (1,))

    # NBL-D467
    def test_la_chose_se_retire_avant_le_depart(self):
        self.assertTrue(self.lobby.roster(1)[0].thing)
        number = self.lobby.open_game(NewGame("Sans elle", 1, 7, 7, 16, thing=False))
        self.assertFalse(self.lobby.roster(number)[0].thing)
        self.lobby.choose_thing(1, False)
        self.lobby.choose_thing(1, False)
        self.lobby.choose_thing(number, True)
        self.assertEqual([self.lobby.roster(n)[0].thing for n in (1, number)], [False, True])
        self.lobby.choose_thing(number, False)
        self.lobby.invite(number, tuple(f"j{i}@exemple.test" for i in range(7)))
        self.enroll(7, game=number)
        self.lobby.launch(number)
        with self.refused("trop_tard"):
            self.lobby.choose_thing(number, True)
        with patch("nebula.creation.launch.treasure_catalogue", wraps=treasure_catalogue) as catalogue:
            self.assertEqual(self.site.launch(), [number])
        self.assertEqual(catalogue.call_args.kwargs, {"thing": False})

    def test_invitations_plafonnees(self):
        number = self.lobby.open_game(NewGame("Essai", 1, 7, 9))
        with patch.dict(PER_SITE, {INVITE: 3}):
            self.lobby.invite(number, ("j0@exemple.test", "j1@exemple.test"))
            with self.refused("trop_d_invitations"):
                self.lobby.invite(number, ("j2@exemple.test", "j3@exemple.test"))
            self.assertEqual(len(self.lobby.roster(number)[2]), 2)  # Toutes ou aucune.
            self.assertEqual(len(self.mails()), 2)
            self.lobby.invite(number, ("j2@exemple.test",))

    def test_annulation_et_adresse_invalide(self):
        number = self.lobby.open_game(NewGame("Essai", 1, 7, 9))
        with self.refused("adresses"):
            self.lobby.invite(number, ("j0@exemple.test", "pas une adresse"))
        self.assertEqual(self.mails(), [])
        self.lobby.invite(number, ("j0@exemple.test",))
        self.lobby.cancel(number)
        self.assertEqual(["annulée" in m.subject for m in self.mails()], [False, True])
        self.assertEqual([g.id for g, _, _ in self.lobby.for_player(self.account("j0"))], [1, 2])
        for call in (self.lobby.cancel, self.lobby.launch):
            with self.refused("trop_tard"):
                call(number)
            with self.assertRaises(PlayerAccessDenied):
                call(1)  # La partie publique ne se lance ni ne s'annule à la main.

    def test_depart_force_de_la_partie_publique(self):
        with self.refused("aucun_inscrit"):
            self.lobby.launch(1, force=True)
        self.enroll(8, minimum=20)
        self.enroll(1, start=8)
        with self.refused("effectif_change"):
            self.lobby.launch(1, force=True, expected=8)
        self.lobby.launch(1, force=True, expected=9)
        self.mails()
        self.assertEqual(self.site.launch(), [1])
        game, following = self.lobby.roster(1)[0], self.lobby.public_game()
        self.assertEqual((game.state, game.count, game.virtual), (State.RUNNING, 9, 0))
        self.assertEqual((following.id, following.count, following.label), (3, 0, "Partie 3"))
        mails = self.mails()
        self.assertEqual(len(mails), 10)  # Neuf inscrits et l'administrateur.
        self.assertEqual(sum("moins de joueurs que votre minimum de 20" in m.body for m in mails), 8)
        with self.refused("trop_tard"):
            self.lobby.launch(1, force=True)

    def test_depart_force_avec_un_seul_inscrit(self):
        number = self.lobby.open_game(NewGame("Essai", 1, 7, 9))
        self.lobby.invite(number, ("j3@exemple.test",))
        self.enroll(1, start=3, game=number, name="ia 2")
        with self.refused("pas_assez"):
            self.lobby.launch(number)
        self.lobby.launch(number, force=True)
        seats = self.lobby.seats(number)
        self.assertEqual({seat.role for seat in seats}, CLASSES)
        self.assertEqual({seat.pseudonym for seat in seats}, {"ia 2", *(f"IA {i}" for i in (1, 3, 4, 5, 6, 7))})
        self.assertEqual({seat.final_turn for seat in seats}, {10})
        self.assertEqual(next(seat.role for seat in seats if seat.pseudonym == "ia 2"), ROLES[3])  # Son premier choix.
        self.mails()
        self.assertEqual(self.site.launch(), [number])
        start = self.mails()[0].body
        self.assertIn("avec 1 joueur et 6 IA", start)
        self.assertIn("peut clore un tour plus tôt", start)
        for turn in range(2, 12):
            self.now += timedelta(days=1, minutes=1)
            self.site.advance()
            self.assertEqual({m.address for m in self.mails()}, {"j3@exemple.test"})
        game = self.lobby.roster(number)[0]
        self.assertEqual((game.state, game.count, game.virtual), (State.ENDED, 1, 6))

    def test_supprimer_son_compte(self):
        number = self.lobby.open_game(NewGame("Essai", 1, 7, 9))
        self.lobby.invite(number, ("j3@exemple.test", "j4@exemple.test"))
        self.enroll(1, start=3, game=number)
        self.enroll(1, start=3)
        player, other = self.account("j3"), self.account("j4")
        with self.refused("supprimer_administrateur"):
            self.lobby.delete_account(self.site.access.invite(ADMIN))
        self.lobby.delete_account(other)  # Seulement invité : il ne reste rien de lui.
        self.assertIsNone(self.site.access.address(other))
        self.assertEqual(self.lobby.roster(number)[2], [])
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.delete_account(other)
        self.lobby.launch(number, force=True)
        with self.refused("supprimer_en_partie"):  # Départ demandé : la place est prise.
            self.lobby.delete_account(player)
        self.site.launch()
        with self.refused("supprimer_en_partie"):
            self.lobby.delete_account(player)
        for _ in range(10):
            self.now += timedelta(days=1, minutes=1)
            self.site.advance()
        self.assertEqual(self.lobby.roster(number)[0].state, State.ENDED)
        session = self.site.access.open_session(player)
        self.mails()
        self.lobby.delete_account(player)
        self.assertIsNone(self.site.access.account(session))
        self.assertEqual(self.lobby.public_game().count, 0)  # Son inscription à la partie ouverte est retirée.
        (entry, address), = self.lobby.roster(number)[1]
        self.assertEqual((entry.account, address), (player, f"compte supprimé {player}"))  # La partie finie garde sa place.
        self.assertFalse(self.site.access.queue_mail(player, "Sujet", "Texte"))
        self.assertEqual(self.mails(), [])
        with self.assertRaises(PlayerAccessDenied):  # Une demande arrivée pendant la suppression n'inscrit personne.
            self.lobby.enroll(player, 2, "Fantôme", tuple(ROLES[:3]), 10, 7)
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.enroll(other, 2, "Fantôme", tuple(ROLES[:3]), 10, 7)
        self.assertNotEqual(self.account("j3"), player)  # La même adresse reçoit un compte neuf.
        with self.assertRaises(PlayerAccessDenied):
            self.lobby.delete_account(player)

    def test_clore_un_tour_maintenant(self):
        with closing(sqlite3.connect(self.root / "site" / _ACCESS)) as db, db:
            db.execute("DROP TABLE forced")  # Base antérieure.
        self.site = Site(self.root / "site", clock=lambda: self.now)
        self.lobby = self.site.lobby
        self.enroll(1)
        self.lobby.launch(1, force=True)
        self.site.launch()
        self.site.advance()
        self.now += timedelta(hours=1)
        path = self.site.game_folder(1) / _GAME
        with DurableGame.reopen(path, clock=lambda: self.now) as game:
            self.assertIsNotNone(game.submit(self.account("j0"), 1, ()).receipt)
        self.now += timedelta(minutes=1)
        self.mails()
        self.lobby.close_turn(self.account("admin"), 1, 1)
        self.site.advance()
        game = self.lobby.roster(1)[0]
        self.assertEqual((game.turn, game.deadline), (2, self.now + timedelta(days=3)))
        self.assertEqual([m.address for m in self.mails()], ["j0@exemple.test"])
        with DurableGame.reopen(path, clock=lambda: self.now) as opened:
            self.assertIsNotNone(opened.receipt(self.account("j0"), 1))
            self.assertEqual(len(opened.close(1).onr), 0)  # Les six IA ont joué.
        with self.refused("tour_deja_clos"):  # Un double clic ne clôt pas le tour suivant.
            self.lobby.close_turn(self.account("admin"), 1, 1)
        self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].turn, 2)
        for turn in range(2, 11):
            self.now += timedelta(minutes=1)
            self.lobby.close_turn(self.account("admin"), 1, turn)
            Site(self.root / "site", clock=lambda: self.now).advance()  # Même après un redémarrage.
        self.assertEqual(self.lobby.roster(1)[0].state, State.ENDED)

    def test_cloture_reprise_apres_un_arret(self):
        self.enroll(1)
        self.lobby.launch(1, force=True)
        self.site.launch()
        for turn, step in enumerate(("close", "resolve", "publish", "open_future"), 1):
            self.now += timedelta(minutes=1)
            self.lobby.close_turn(self.account("admin"), 1, turn)
            with patch.object(DurableGame, step, side_effect=RuntimeError("arrêt")), self.assertLogs("nebula", "ERROR"):
                self.site.advance()
            if step == "close":  # L'échéance est passée : plus aucun dépôt.
                with DurableGame.reopen(self.site.game_folder(1) / _GAME, clock=lambda: self.now) as game:
                    with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                        game.submit(self.account("j0"), 1, ())
            for _ in range(2):
                self.now += timedelta(minutes=5)
                Site(self.root / "site", clock=lambda: self.now).advance()
            self.assertEqual(self.lobby.roster(1)[0].turn, turn + 1, step)

    def test_retrait_par_l_administrateur_puis_retour(self):
        self.enroll(1)
        self.mails()
        self.lobby.remove(1, self.account("j0"))
        self.assertIn("retrait", self.mails()[0].subject)
        self.assertEqual(self.lobby.for_player(self.account("j0"))[0][1:], (None, True))
        self.lobby.readmit(1, self.account("j0"))
        self.enroll(1)

    def test_reglages(self):
        for code, rules in (("duree_du_tour", Rules(turn_days=0)), ("delai", Rules(delay_days=0)),
                            ("joueurs", Rules(minimum=6)), ("joueurs", Rules(minimum=9, maximum=8)), ("joueurs", Rules(maximum=25))):
            with self.subTest(code=code), self.refused(code):
                self.lobby.configure(rules)
        self.lobby.configure(Rules(1, 2, 8, 12))
        game = self.lobby.public_game()
        self.assertEqual((game.turn_days, game.minimum, game.maximum, game.due), (1, 8, 12, self.now + timedelta(days=2)))


class AdministratorTests(SiteCase):
    def test_ajouter_et_retirer_un_administrateur(self):
        first = self.site.access.invite(ADMIN)
        for _ in range(2):
            self.lobby.add_administrator(" Second@exemple.test ")
        self.assertEqual([m.address for m in self.mails()], ["second@exemple.test"])  # Prévenu une seule fois.
        second = self.account("second")
        self.assertTrue(self.lobby.is_administrator(second))
        with self.refused("soi_meme"):
            self.lobby.remove_administrator(first, first)
        self.lobby.remove_administrator(second, first)
        with self.assertRaises(PlayerAccessDenied):  # Le retiré ne retire plus personne.
            self.lobby.remove_administrator(first, second)
        self.assertEqual(access_lists(self.lobby), ([(second, "second@exemple.test")], []))
        with self.refused("adresse"):
            self.lobby.add_administrator("rien")

    def test_bloquer_une_adresse(self):
        private = self.lobby.open_game(NewGame("Privée", 1, 7, 7))
        self.lobby.invite(private, ("j0@exemple.test", "j1@exemple.test"))
        self.enroll(2)
        self.enroll(1, game=private)
        access, account = self.site.access, self.account("j0")
        session = access.open_session(account)
        waiting = access.operator_link(account)
        self.lobby.block(" J0@exemple.test")
        self.lobby.block("j0@exemple.test")
        self.assertIsNone(access.account(session))
        self.assertIsNone(access.enter(waiting, PASSWORD))
        self.assertFalse(access.request_link("j0@exemple.test", URL, signup=True))
        with self.assertRaisesRegex(ValueError, "^adresse_bloquee$"):
            access.operator_link(account)
        access.queue_mail(account, "Avis", "Texte")
        self.assertEqual({m.address for m in self.mails()}, {"j1@exemple.test"})
        self.assertEqual([game.count for game in self.lobby.games() if not game.cruel], [0, 1])
        with self.refused("invite_bloque"):
            self.lobby.invite(private, ("j0@exemple.test", "j5@exemple.test"))
        with self.assertRaises(PlayerAccessDenied):  # Même si sa demande était déjà en route.
            self.enroll(1)
        with self.refused("adresse_bloquee"):
            self.lobby.add_administrator("j0@exemple.test")
        with self.refused("bloquer_administrateur"):
            self.lobby.block(ADMIN)
        access.queue_mail(account, "Avis", "Texte")  # Reste en file si l'envoi est coupé.
        self.lobby.unblock("j0@exemple.test")
        self.assertEqual(self.mails(), [])
        self.now += timedelta(minutes=2)
        self.assertTrue(access.request_link("j0@exemple.test", URL, signup=True))
        self.assertEqual([game.id for game, _, _ in self.lobby.for_player(account)], [1, 2])  # Ni l'inscription ni l'invitation ne reviennent.

    def test_un_courriel_en_cours_d_envoi_n_est_pas_repris(self):
        self.enroll(1)
        mail = self.site.access.reserve_mail()
        self.lobby.block("j0@exemple.test")
        self.site.access.settle_mail(mail, sent=False)
        self.now += timedelta(hours=1)
        self.assertEqual(self.mails(), [])

    def test_une_partie_en_lancement_garde_son_joueur(self):
        self.enroll(24)
        self.assertEqual(self.lobby.freeze_due(), 1)
        self.lobby.block("j3@exemple.test")
        with closing(sqlite3.connect(self.root / "site" / _ACCESS)) as db:  # Effacés tout de suite, pas au prochain envoi.
            self.assertEqual(db.execute("SELECT count(*) FROM mail WHERE address LIKE 'j3@%'").fetchone(), (0,))
        self.site.launch()
        self.assertEqual((self.lobby.games()[-1].count, self.lobby.games()[-1].state), (24, State.RUNNING))

    def test_une_partie_commencee_garde_son_joueur(self):
        self.enroll(24)
        self.site.launch()
        self.mails()
        self.lobby.block("j3@exemple.test")
        self.assertTrue(self.lobby.plays(self.account("j3"), 1))
        self.now += timedelta(days=3, minutes=1)
        self.site.advance()
        self.assertEqual(self.lobby.games()[-1].turn, 2)
        self.assertNotIn("j3@exemple.test", {m.address for m in self.mails()})

    def test_adresse_inconnue_et_base_anterieure(self):
        path = self.root / "site" / _ACCESS
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DROP TABLE blocked")
        lobby = Site(self.root / "site", clock=lambda: self.now).lobby
        lobby.block("jamais@exemple.test")
        self.assertEqual(access_lists(lobby)[1], ["jamais@exemple.test"])
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM member WHERE address LIKE 'jamais%'").fetchone(), (0,))


class GamesTests(SiteCase):
    def test_deux_parties_avancent_et_une_panne_ne_bloque_pas_l_autre(self):
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))
        self.enroll(7)
        self.site.launch()
        self.enroll(7, start=3, game=3)  # Quatre joueurs sont dans les deux parties.
        self.assertEqual(self.site.launch(), [3])
        self.mails()
        self.now += timedelta(days=1)
        real = advance

        def broken(folder, **options):
            if folder.name == "1":
                raise RuntimeError("panne")
            return real(folder, **options)
        with patch("nebula.site.site.advance", broken), self.assertLogs("nebula", "ERROR"):
            self.site.advance()
        self.assertEqual([(g.id, g.turn) for g in self.lobby.games()], [(4, None), (3, 2), (2, None), (1, 1)])
        mails = self.mails()
        # L'administrateur apprend la panne par courriel, sans attendre de lire le journal (NBL-D417).
        alert = [m for m in mails if m.address == ADMIN]
        self.assertEqual([m.subject for m in alert], ["Nebula, administration : le tour 1 de « Partie 1 » ne passe pas"])
        self.assertIn(f"{URL}/admin", alert[0].body)
        mails = [m for m in mails if m.address != ADMIN]
        self.assertEqual(len(mails), 7)
        self.assertTrue(all(m.subject.startswith("Nebula, Partie 3 : le rapport du tour 1") for m in mails))
        self.assertIn(f"{URL}/partie/3/", mails[0].body)
        with patch("nebula.site.site.advance", broken), self.assertLogs("nebula", "ERROR"):
            self.site.advance()
        self.assertEqual(self.mails(), [])  # Une seule alerte par tour, même si la panne dure.
        self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].turn, 2)

    def test_copie_du_jour(self):
        self.lobby.configure(Rules(maximum=7))
        self.enroll(7)
        self.site.launch()
        self.mails()
        shelf = self.root / "sauvegardes"
        first = self.site.daily_copy(2)
        self.assertEqual(first, shelf / "site-2027-01-01")
        self.assertEqual(Site(first, clock=lambda: self.now).status(), self.site.status())
        self.assertIsNone(self.site.daily_copy(2))  # Une par jour.
        (shelf / "site-ancienne").mkdir()  # Une copie faite à la main, sous un autre nom, n'est jamais retirée.
        for _ in range(2):
            self.now += timedelta(days=1)
            self.site.daily_copy(2)
        self.assertEqual(sorted(p.name for p in shelf.iterdir()), ["site-2027-01-02", "site-2027-01-03", "site-ancienne"])
        self.assertEqual(shelf.stat().st_mode & 0o777, 0o700)
        # Horloge en recul : la copie faite reste, la plus ancienne des autres part. Un reste de copie interrompue est retiré.
        (shelf / ".nebula-copie-reste").mkdir()
        self.now -= timedelta(days=10)
        back = self.site.daily_copy(2)
        self.assertTrue(back.is_dir())
        self.assertEqual(sorted(p.name for p in shelf.iterdir()), ["site-2026-12-24", "site-2027-01-03", "site-ancienne"])
        self.now += timedelta(days=10)
        self.now += timedelta(days=1)

        def broken(destination):
            raise OSError("disque plein")
        with patch.object(self.site, "back_up", broken):
            for _ in range(2):
                with self.assertRaises(OSError):
                    self.site.daily_copy(2)
        self.assertEqual([(m.address, m.subject) for m in self.mails()],
                         [(ADMIN, "Nebula, administration : la sauvegarde du jour a échoué")])
        with self.assertRaisesRegex(ValueError, "nombre_de_copies_invalide"):
            self.site.daily_copy(0)
        # La boucle des copies ne tourne que si l'on garde des copies.
        self.assertEqual([len(open_site(self.site.folder, None, Event(), keep)[1]) for keep in (0, 7)], [2, 3])
        # Une partie seule se copie de la même façon, à côté de son dossier.
        alone = daily_copy(self.site.game_folder(1), 1, clock=lambda: self.now)
        self.assertEqual(alone, self.site.game_folder(1).parent / "sauvegardes" / "1-2027-01-04")
        self.assertEqual(status(alone, clock=lambda: self.now), status(self.site.game_folder(1), clock=lambda: self.now))

    def test_copie_externe_en_retard(self):
        subject = "Nebula, administration : aucune copie n'est partie du serveur depuis deux jours"
        witness = self.root / "copie-externe"
        self.assertFalse(self.site.external_copy())  # Pas de témoin : ce serveur n'envoie rien ailleurs.
        witness.write_text(f"{self.now:%Y-%m-%dT%H:%M:%SZ}\n", "ascii")
        self.now += timedelta(days=2)
        self.assertFalse(self.site.external_copy())
        self.assertEqual(self.mails(), [])
        sent = self.now - timedelta(days=2)
        self.now += timedelta(minutes=1)
        for _ in range(2):  # Un seul courriel par jour.
            self.assertTrue(self.site.external_copy())
        mails = self.mails()
        self.assertEqual([(m.address, m.subject) for m in mails], [(ADMIN, subject)])
        self.assertIn(f"du {sent:%d/%m/%Y} à {sent:%H:%M} (UTC)", mails[0].body)
        self.now += timedelta(days=1)
        with patch.object(self.site, "back_up", side_effect=OSError("disque plein")), self.assertRaises(OSError):
            self.site.watch_copies(2)  # Les deux pannes sont dites, l'une ne cache pas l'autre.
        self.assertEqual(sorted(m.subject for m in self.mails()), [subject, "Nebula, administration : la sauvegarde du jour a échoué"])
        witness.write_text(f"{self.now:%Y-%m-%dT%H:%M:%SZ}\n", "ascii")
        self.assertFalse(self.site.external_copy())
        for content in (b"", b"\xff", b"2099-01-01T00:00:00Z"):  # Ni envoi prouvé ni retard prouvé.
            witness.write_bytes(content)
            self.now += timedelta(days=1)
            with self.assertLogs("nebula", "WARNING"):
                self.assertTrue(self.site.external_copy())
            self.assertEqual([m.subject for m in self.mails()], ["Nebula, administration : l'état des copies externes est illisible"])

    def test_la_boucle_des_copies_surveille_les_envois(self):
        with patch.object(self.site, "external_copy", side_effect=OSError("base occupée")), self.assertRaises(OSError):
            self.site.watch_copies(2)
        self.assertTrue((self.root / "sauvegardes" / "site-2027-01-01").is_dir())  # La copie du jour est faite quand même.
        (self.root / "copie-externe").write_text("2020-01-01T00:00:00Z\n", "ascii")
        with patch("nebula.site.site.run_clock", lambda *args, step, **_: step()), self.assertLogs("nebula", "WARNING"):
            open_site(self.site.folder, None, Event(), 2)[1][-1]()
        self.assertIn("Nebula, administration : aucune copie n'est partie du serveur depuis deux jours", [m.subject for m in self.mails()])

    def test_une_partie_en_attente_n_est_pas_relue(self):
        self.lobby.configure(Rules(maximum=7))
        self.enroll(7)
        self.site.launch()
        self.site.advance()
        with patch("nebula.site.site.advance", wraps=advance) as advances:
            for hours, calls in ((23, 0), (1, 1), (41, 1), (1, 2), (6, 3), (1, 3)):  # H-48, H-6, clôture, puis rien.
                self.now += timedelta(hours=hours)
                self.site.advance()
                self.assertEqual(advances.call_count, calls, hours)
        self.assertEqual(self.lobby.roster(1)[0].turn, 2)

    def test_avis_de_retard_apres_un_delai_prolonge(self):
        self.now += timedelta(days=14)
        self.site.launch()
        self.enroll(1)
        self.assertIn("dès qu'assez de joueurs", self.mails()[0].body)
        self.site.launch()
        self.assertEqual(len(self.mails()), 1)
        self.lobby.configure(Rules(delay_days=20))
        self.site.launch()
        self.now += timedelta(days=6)
        self.site.launch()
        self.assertEqual(len(self.mails()), 1)

    def test_fin_de_partie(self):
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))
        self.enroll(7)
        self.site.launch()
        for _ in range(10):
            self.mails()
            self.now += timedelta(days=1)
            self.site.advance()
        self.assertEqual(self.lobby.roster(1)[0].state, State.ENDED)
        final = self.mails()
        self.assertEqual({m.subject for m in final}, {"Nebula, Partie 1 : la partie est terminée"})
        self.assertEqual(sorted(m.address for m in final), [f"j{i}@exemple.test" for i in range(7)])  # Tous les joueurs.
        self.assertTrue(self.lobby.plays(self.account("j0"), 1))
        ended = self.lobby.roster(1)[0].deadline
        with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:  # Comme une partie finie avant cette version.
            db.execute("DELETE FROM result")
        gone = self.account("j6")
        self.lobby.delete_account(gone)
        self.now += timedelta(days=30)
        self.site.advance()
        late = self.lobby.results(1)
        self.assertEqual({r.ended for r in late}, {ended})  # La date de fin, pas celle de l'écriture.
        self.assertEqual(sum(r.account is None for r in late), 1)
        self.assertTrue(all(r.played for r in late))  # Joué, même sans compte aujourd'hui.  # Le compte supprimé entre-temps ne se rattache pas.
        self.assertNotIn(gone, {r.account for r in late})
        results = self.lobby.results(1)  # Le classement complet est gardé, montré et envoyé (NBL-D419).
        self.assertEqual(len(results), 7)
        self.assertEqual([r.position for r in results], sorted(r.position for r in results))
        self.assertEqual({r.account for r in results}, {self.account(f"j{i}") for i in range(6)} | {None})
        self.assertTrue(all(len(r.history) == 10 and r.history[-1] == r.total for r in results))
        self.assertEqual({r.role for r in results}, CLASSES)
        first = results[0]
        for mail in final:
            self.assertIn("Classement final :", mail.body)
            self.assertIn(f" 1. {first.player} ({first.role.capitalize()}) : {first.total} points", mail.body)
            self.assertIn("Vous terminez ", mail.body)
        self.assertEqual(self.lobby.unrecorded(), [])
        self.site.advance()
        self.assertEqual(self.lobby.results(1), results)  # Gardé une seule fois.
        app = self.site.app()

        def get(path, account):
            session = self.site.access.open_session(account)
            seen = {}
            environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "SCRIPT_NAME": "", "wsgi.input": BytesIO(b""),
                       "HTTP_COOKIE": f"__Host-nebula={session}"}
            seen["body"] = b"".join(app(environ, lambda state, headers, *_: seen.update(status=state[:3], headers=dict(headers)))).decode()
            return seen

        player = [r for r in results if r.account is not None][-1]
        self.assertEqual(get("/partie/1/", player.account)["headers"]["Location"], "/partie/1/classement")
        page = get("/partie/1/classement", player.account)
        self.assertEqual(page["status"], "200")
        for r in results:
            self.assertIn(f">{r.player}{' (vous)' if r is player else ''}</th><td>{r.role.capitalize()}</td>", page["body"])
        self.assertIn(f"{first.player} remporte la partie", page["body"])
        self.assertIn("Points tour après tour", page["body"])
        # L'univers entier, tour par tour, après la fin seulement (NBL-D421).
        last = get("/partie/1/revoir", player.account)
        self.assertEqual(last["status"], "200")
        self.assertIn("Fin du tour 10", last["body"])
        self.assertIn('aria-label="Carte de l’univers à la fin du tour 10"', last["body"])
        self.assertIn("<h2>Événements et combats</h2>", last["body"])  # NBL-D426.
        self.assertEqual(last["body"].count("Aucun envoi"), 7)
        self.assertNotIn("Tour suivant", last["body"])
        for r in results:
            self.assertRegex(last["body"], f'<th scope="row"><a href="[^"]*joueur=[^"]*">{r.player}</a></th><td>{r.role.capitalize()}</td>')
        self.assertEqual(get("/partie/1/revoir", self.site.access.invite(ADMIN))["status"], "404")
        with DurableGame.reopen(self.site.game_folder(1) / _GAME, clock=lambda: self.now) as game:
            turns, _, _ = game._read()
        first_frame, final_frame = turns.replay(player.account, 0), turns.replay(player.account, 10)
        self.assertEqual((first_frame.turn, first_frame.last, set(dict(first_frame.totals).values())), (0, 10, {0}))
        self.assertEqual(dict(final_frame.totals), {r.player: r.total for r in results})
        self.assertEqual(len(final_frame.worlds), len(first_frame.worlds))
        for wrong in (-1, 11, "3"):
            with self.assertRaises(PlayerAccessDenied):
                turns.replay(player.account, wrong)
        with self.assertRaises(PlayerAccessDenied):
            turns.replay("compte-inconnu", 3)
        admin = get("/admin/partie", self.site.access.invite(ADMIN))  # Sans `id` : introuvable.
        self.assertEqual(admin["status"], "404")
        self.assertEqual(get("/partie/1/classement", self.site.access.invite(ADMIN))["status"], "404")  # Pas joueur de la partie.
        self.lobby.delete_account(player.account)
        self.assertIsNone(next(r for r in self.lobby.results(1) if r.player == player.player).account)

    def test_rien_de_l_univers_entier_pendant_la_partie(self):
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))
        self.enroll(7)
        self.site.launch()
        self.now += timedelta(days=1)
        self.site.advance()
        account = self.account("j0")
        with DurableGame.reopen(self.site.game_folder(1) / _GAME, clock=lambda: self.now) as game:
            app, _, _ = game._read()
        self.assertIsNone(app.replay(account, 1))
        self.assertIsNone(app.final_standings(account))
        session = self.site.access.open_session(account)
        for path in ("/partie/1/revoir", "/partie/1/classement"):
            seen = {}
            environ = {"REQUEST_METHOD": "GET", "PATH_INFO": path, "QUERY_STRING": "", "SCRIPT_NAME": "", "wsgi.input": BytesIO(b""),
                       "HTTP_COOKIE": f"__Host-nebula={session}"}
            b"".join(self.site.app()(environ, lambda state, headers, *_: seen.update(status=state[:3], headers=dict(headers))))
            self.assertEqual((seen["status"], seen["headers"]["Location"]), ("303", "/partie/1/carte"))

    def test_rappel_a_mi_tour_quand_il_est_court(self):
        self.assertEqual([early_reminder(h).total_seconds() / 3600 for h in (24, 48, 72, 168)], [12, 24, 48, 48])
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))
        self.enroll(7)
        self.site.launch()
        self.mails()
        self.site.advance()
        self.assertEqual(self.mails(), [])
        self.now += timedelta(hours=12)
        self.site.advance()
        self.assertEqual(len([m for m in self.mails() if "attendus" in m.subject]), 7)

    def test_copie_utilisable(self):
        self.lobby.configure(Rules(maximum=7))
        self.enroll(7)
        self.site.launch()
        self.site.back_up(self.root / "copie")
        self.assertTrue(is_site(self.root / "copie"))
        copy = Site(self.root / "copie", clock=lambda: self.now)
        self.assertEqual(copy.status(), self.site.status())
        self.now += timedelta(days=3)
        copy.advance()
        self.assertIn("tour=2", copy.status())

    def test_ligne_de_commande(self):
        target = str(self.root / "autre")
        with patch("sys.stdout") as out, patch("sys.stderr"):
            self.assertEqual(main(["ouvrir", target, "--adresse", URL, "--administrateur", ADMIN]), 0)
            self.assertEqual(main(["ouvrir", target, "--adresse", URL, "--administrateur", ADMIN]), 1)
            self.assertEqual(main(["ouvrir", target + "2", "--adresse", "http://x/?a", "--administrateur", ADMIN]), 1)
            self.assertEqual(main(["etat", target]), 0)
            self.assertEqual(main(["lien", target, ADMIN]), 0)
            self.assertEqual(main(["sauver", target, target + "-copie"]), 0)
            lobby = Site(Path(target)).lobby
            lobby.block("chef@exemple.test")
            self.assertEqual(main(["lien", target, "chef@exemple.test"]), 1)
            self.assertEqual(access_lists(lobby)[0][0][1], ADMIN)
            self.assertEqual(main(["administrateur", target, "chef@exemple.test"]), 0)
            self.assertEqual([address for _, address in access_lists(lobby)[0]], [ADMIN, "chef@exemple.test"])
            self.assertEqual(main(["administrateur", str(self.root), ADMIN]), 1)
        written = "".join(str(c.args[0]) for c in out.write.call_args_list)
        self.assertIn("partie=1 publique inscription joueurs=0", written)
        self.assertIn(f"{URL}/entrer?jeton=", written)


class ShelfTests(SiteCase):
    """Une partie terminée se range sans rien perdre, ou s'efface après confirmation (NBL-D428)."""

    def setUp(self):
        super().setUp()
        self.lobby.configure(Rules(turn_days=1, delay_days=1, minimum=7, maximum=7))
        self.enroll(7)
        self.site.launch()
        self.lobby.progressed(1, 10, self.now, True)
        self.players = {f"Joueur {i}": self.account(f"j{i}") for i in range(7)}
        self.standings = [SimpleNamespace(player=name, role=ROLES[i], total=70 - i, position=i + 1, tied=False, history=(70 - i,))
                          for i, name in enumerate(self.players)]

    def record(self):
        self.lobby.record_results(1, self.standings, self.players)

    def ids(self, account):
        return [game.id for game, _, _ in self.lobby.for_player(account) if not game.cruel]

    def test_archiver_puis_remettre(self):
        j0 = self.account("j0")
        with self.refused("classement_absent"):  # L'historique ne la montrerait pas encore.
            self.lobby.archive(1)
        self.record()
        with self.refused("trop_tard"):
            self.lobby.archive(2)  # Une partie ouverte ne s'archive pas.
        self.lobby.archive(1)
        self.lobby.archive(1)
        self.assertEqual(self.ids(j0), [3])
        self.assertTrue(self.lobby.plays(j0, 1))  # Toujours lisible, depuis l'historique.
        self.assertEqual([game.id for game, _ in self.lobby.history(j0)], [1])
        self.site.launch()
        self.assertTrue(self.site.game_folder(1).exists())
        self.lobby.unarchive(1)
        self.assertEqual(self.ids(j0), [1, 3])

    def test_supprimer_en_gardant_le_classement(self):
        self.record()
        j0, gone = self.account("j0"), self.account("j6")
        self.lobby.delete_account(gone)
        with self.refused("nom_different"):
            self.lobby.erase(1, "Partie 3", keep=True)
        self.assertTrue(self.lobby.plays(j0, 1))
        self.lobby.erase(1, "  partIE  1 ", keep=True)
        self.assertFalse(self.lobby.plays(j0, 1))
        self.assertEqual(self.ids(j0), [3])
        self.assertEqual([(game.id, len(final)) for game, final in self.lobby.history(j0)], [(1, 7)])
        self.assertEqual(len(self.lobby.public_results()), 7)
        self.assertEqual(self.site.access.address(gone), None)  # Sa place gardée n'a plus de raison d'être.
        self.assertEqual(self.lobby.unrecorded(), [])
        for again in (lambda: self.lobby.erase(1, "Partie 1", keep=True), lambda: self.lobby.archive(1), lambda: self.lobby.unarchive(1)):
            with self.refused("trop_tard"):
                again()
        copy = self.root / "copie"
        with self.site._files:  # Une copie en cours : l'effacement attend.
            self.site.launch()
            self.assertTrue(self.site.game_folder(1).exists())
        with patch("nebula.site.site.rmtree", side_effect=OSError("occupé")):
            self.site.launch()
        self.site.back_up(copy)  # Supprimée, elle n'est plus copiée, même avant l'effacement de ses fichiers.
        self.assertEqual(list((copy / "parties").iterdir()), [])
        self.site.launch()
        self.assertFalse(self.site.game_folder(1).exists())
        self.site.advance()
        self.assertEqual(self.lobby.open_game(NewGame("Autre", 1, 7, 7)), 4)

    def test_supprimer_avec_le_classement(self):
        self.record()
        self.lobby.erase(1, "Partie 1", keep=False)
        self.assertEqual((self.lobby.history(self.account("j0")), self.lobby.public_results()), ([], []))

    def test_une_partie_en_cours_reste(self):
        self.enroll(1, game=2)
        for start in (lambda: None, lambda: self.lobby.launch(2, force=True), self.site.launch):
            start()
            with self.refused("trop_tard"):
                self.lobby.erase(2, "Partie 2", keep=False)
        self.assertTrue(self.lobby.plays(self.account("j0"), 2))

    def test_par_les_ecrans(self):
        self.record()
        app, sessions = self.site.app(), {}

        def call(account, path, form=None):
            sessions.setdefault(account, self.site.access.open_session(account))
            route, _, query = path.partition("?")
            body, seen = urlencode(form or {}).encode(), {}
            environ = {"REQUEST_METHOD": "GET" if form is None else "POST", "PATH_INFO": route, "QUERY_STRING": query, "SCRIPT_NAME": "",
                       "CONTENT_LENGTH": str(len(body)), "CONTENT_TYPE": "application/x-www-form-urlencoded", "wsgi.input": BytesIO(body),
                       "HTTP_COOKIE": f"__Host-nebula={sessions[account]}"}
            seen["body"] = b"".join(app(environ, lambda state, headers, *_: seen.update(status=int(state[:3]), to=dict(headers).get("Location")))).decode()
            return seen
        admin, j0 = self.site.access.invite(ADMIN), self.account("j0")
        token = lambda account: re.search(r'name="jeton" value="([^"]+)"', call(account, "/compte")["body"])[1]
        page = call(admin, "/admin/partie?id=1")["body"]
        self.assertIn("Supprimer définitivement", page)
        self.assertEqual(call(j0, "/admin/archiver", {"jeton": token(j0), "partie": "1"})["status"], 404)
        self.assertEqual(call(admin, "/admin/archiver", {"jeton": token(admin), "partie": "1"})["to"], "/admin/partie?id=1&avis=archivee")
        self.assertIn("Terminée, archivée", call(admin, "/admin/partie?id=1")["body"])
        self.assertIn("Parties archivées", call(admin, "/admin")["body"])
        self.assertNotIn("Mes parties terminées", call(j0, "/")["body"])
        self.assertIn("Revoir ma partie", call(j0, "/historique?partie=1")["body"])
        call(admin, "/admin/archiver", {"jeton": token(admin), "partie": "1", "retour": "oui"})
        self.assertIn("Mes parties terminées", call(j0, "/")["body"])
        order = {"jeton": token(admin), "partie": "1", "classement": "effacer", "nom": "Partie"}
        refused = call(admin, "/admin/supprimer", order)
        self.assertEqual(refused["status"], 400)
        self.assertIn("Rien n’a été supprimé", refused["body"])
        self.assertIn('value="effacer" checked', refused["body"])
        self.assertEqual(call(admin, "/admin/supprimer", order | {"nom": "Partie 1", "classement": "garder"})["to"], "/admin?avis=supprimee")
        self.assertNotIn("Partie 1<", call(admin, "/admin")["body"])
        self.assertEqual(call(j0, "/partie/1/carte")["status"], 404)
        told = call(j0, "/historique?partie=1")["body"]
        self.assertIn("seul son classement est gardé", told)
        self.assertNotIn("Revoir ma partie", told)


class WebTests(SiteCase):
    def setUp(self):
        super().setUp()
        self.app = self.site.app()

    def call(self, path, form=None, cookie="", query="", **more):
        body = b"" if form is None else urlencode(form).encode()
        seen = {}

        def start(state, headers, *_):
            seen.update(status=int(state[:3]), headers=dict(headers))
        environ = {"REQUEST_METHOD": "GET" if form is None else "POST", "PATH_INFO": path, "QUERY_STRING": query,
                   "CONTENT_LENGTH": str(len(body)), "CONTENT_TYPE": "application/x-www-form-urlencoded",
                   "SCRIPT_NAME": "", "wsgi.input": BytesIO(body), "HTTP_COOKIE": cookie, "REMOTE_USER": "usurpateur", **more}
        seen["body"] = b"".join(self.app(environ, start)).decode()
        return seen

    def ask(self, address, **more):
        """Demande un lien comme une personne : la page, puis le formulaire avec la réponse à sa question."""
        self.visitors = getattr(self, "visitors", 0) + 1  # Un visiteur par demande : la limite par visiteur se vérifie dans test_access.
        more.setdefault("REMOTE_ADDR", f"198.51.100.{self.visitors % 250}")
        return self.call("/creer-un-compte", request(self.call("/creer-un-compte")["body"], address), **more)

    def login(self, address):
        """Crée le compte ou choisit son mot de passe par courriel, puis se connecte avec."""
        self.assertEqual(self.ask(address)["status"], 200)
        mail = self.mails()[-1]
        self.assertEqual(mail.address, address)
        self.assertEqual(self.call("/entrer", chosen(re.search(r"jeton=(\S+)", mail.body).group(1)))["status"], 303)
        entered = self.call("/connexion", {"adresse": address, "motdepasse": PASSWORD})
        return entered["headers"]["Set-Cookie"].split(";")[0]

    def post(self, cookie, path, page="/compte", query="", **fields):
        token = re.search(r'name="jeton" value="([^"]+)"', self.call(page, cookie=cookie, query=query)["body"]).group(1)
        return self.call(path, {"jeton": token, **fields}, cookie)

    def choices(self, **changes):
        return {"partie": "1", "pseudonyme": "Ariane", "classe1": "pirate", "classe2": "empereur", "classe3": "marchand",
                "tour_final": "12", "minimum": "9", **changes}

    def test_creer_un_compte_puis_s_inscrire(self):
        self.enroll(1)
        welcome = self.call("/connexion")["body"]
        self.assertIn("1 / 24 inscrits", welcome)
        cookie = self.login("nouveau@exemple.test")
        home = self.call("/", cookie=cookie)["body"]
        self.assertNotIn("Joueur 0", home)
        self.assertNotIn("Administration", home)
        self.assertEqual(self.post(cookie, "/inscription", **self.choices())["headers"]["Location"], "/?avis=inscrit")
        home = self.call("/", cookie=cookie)["body"]
        self.assertIn("2 / 24 inscrits", home)
        self.assertIn('value="Ariane"', self.call("/inscription", cookie=cookie, query="partie=1")["body"])
        self.assertEqual(self.call("/inscription", cookie=cookie, query="partie=9")["status"], 404)
        wrong = self.post(cookie, "/inscription", **self.choices(pseudonyme="<b>", classe2="pirate"))
        self.assertEqual(wrong["status"], 400)
        self.assertIn('value="&lt;b&gt;"', wrong["body"])
        self.assertEqual(self.post(cookie, "/inscription", **self.choices(pseudonyme="joueur 0"))["status"], 409)
        self.assertEqual(self.post(cookie, "/retrait", partie="1")["status"], 303)
        self.assertEqual(self.lobby.public_game().count, 1)

    def test_aide_pour_un_nouveau_joueur(self):
        self.enroll(1)
        public = self.call("/aide")  # Lisible avant même de créer un compte.
        self.assertEqual(public["status"], 200)
        self.assertIn('href="/aide"', self.call("/connexion")["body"])
        cookie = self.login("nouveau@exemple.test")
        inside = self.call("/aide", cookie=cookie)
        self.assertEqual(inside["status"], 200)
        home = self.call("/inscription", cookie=cookie, query="partie=1")["body"]
        self.assertIn("Quelle classe choisir", home)
        for text in (public["body"], inside["body"], home):
            for name in ("Empereur", "Marchand", "Pirate", "Robotron", "Missionnaire", "Explorateur", "Antiquaire"):
                self.assertIn(name, text)

    def test_regles_completes_et_histoire_lisibles_par_tous(self):
        cookie = self.login("nouveau@exemple.test")
        for path, name in (("/regles", "Damien Leveugle"), ("/histoire", "Olivier Gangloff")):
            for session in ("", cookie):  # Avant même de créer un compte, puis dans le hall.
                with self.subTest(path=path, connected=bool(session)):
                    self.assertIn(f'href="{path[1:]}"', self.call("/aide", cookie=session)["body"])
                    page = self.call(path, cookie=session)
                    self.assertEqual(page["status"], 200)
                    self.assertIn(name, page["body"])
                    self.assertIn('href="aide"', page["body"])

    def test_mon_compte_et_sa_suppression(self):
        cookie = self.login("nouveau@exemple.test")
        account = self.account("nouveau")
        self.post(cookie, "/inscription", **self.choices())
        page = self.call("/compte", cookie=cookie)["body"]
        self.assertIn(">nouveau@exemple.test<", page)
        self.assertIn("Supprimer mon compte", page)
        self.assertEqual(self.call("/compte")["status"], 303)  # Sans session : la connexion.
        unsure = self.post(cookie, "/compte/supprimer", page="/compte")
        self.assertEqual(unsure["status"], 400)
        self.assertIn("Cochez la case", unsure["body"])
        self.assertEqual(self.call("/compte/supprimer", {"confirmer": "oui"}, cookie)["status"], 404)  # Sans jeton.
        admin = self.login(ADMIN)
        refused = self.post(admin, "/compte/supprimer", page="/compte", confirmer="oui")
        self.assertEqual(refused["status"], 400)
        self.assertIn("Un administrateur ne supprime pas son compte", refused["body"])
        done = self.post(cookie, "/compte/supprimer", page="/compte", confirmer="oui")
        self.assertEqual((done["status"], done["headers"]["Location"]), (303, "/"))
        self.assertEqual(self.call("/", cookie=cookie)["headers"]["Location"], "/connexion")
        self.assertEqual(self.lobby.public_game().count, 0)
        self.assertIsNone(self.site.access.address(account))

    def test_jeton_exige(self):
        cookie = self.login("nouveau@exemple.test")
        for token in ({}, {"jeton": "faux"}, {"jeton": "é"}):
            self.assertEqual(self.call("/inscription", {**self.choices(), **token}, cookie)["status"], 404)
        self.assertEqual(self.lobby.public_game().count, 0)

    def test_creations_de_compte_limitees(self):
        cookie = self.login("ancien@exemple.test")
        for i in range(PER_SITE[CONFIRM] + 4):
            page = self.ask(f"n{i}@exemple.test")["body"]
        self.assertIn("réessayez demain", page)
        mails = self.mails()
        self.assertEqual(len([m for m in mails if m.address != ADMIN]), PER_SITE[CONFIRM] - 1)
        (alert,) = [m for m in mails if m.address == ADMIN]  # Un seul avis, malgré plusieurs demandes refusées.
        self.assertIn("plafond de courriels atteint, créations de compte", alert.subject)
        self.assertEqual(self.call("/", cookie=cookie)["status"], 200)
        self.assertEqual(self.call("/connexion", {"adresse": "ancien@exemple.test", "motdepasse": PASSWORD})["status"], 303)
        private = self.lobby.open_game(NewGame("Privée", 1, 7, 7))
        self.lobby.invite(private, ("ami@exemple.test",))
        self.assertEqual(len(self.mails()), 1)  # Les invitations ont leur propre plafond.
        self.now += timedelta(days=1)
        self.assertNotIn("réessayez demain", self.ask("tard@exemple.test")["body"])
        self.assertEqual(len(self.mails()), 1)

    def test_compte_d_avant_les_mots_de_passe(self):
        cookie = "__Host-nebula=" + self.site.access.open_session(self.account("ancien"))
        self.assertIn("Choisissez un mot de passe", self.call("/", cookie=cookie)["body"])
        self.assertIn("Choisir un mot de passe", self.call("/compte", cookie=cookie)["body"])
        chose = self.call("/mot-de-passe", {"actuel": "", "motdepasse": PASSWORD, "encore": PASSWORD}, cookie)
        self.assertEqual(chose["status"], 200)
        self.assertNotIn("Choisissez un mot de passe", self.call("/", cookie=cookie)["body"])
        self.assertIn("Changer mon mot de passe", self.call("/compte", cookie=cookie)["body"])

    def test_entrer_par_une_invitation(self):
        private = self.lobby.open_game(NewGame("Privée", 1, 7, 7))
        self.lobby.invite(private, ("ami@exemple.test",))
        body = self.mails()[0].body
        self.assertIn("/ne-plus-ecrire?jeton=", body)
        entered = self.call("/entrer", chosen(re.search(r"entrer\?jeton=(\S+)", body).group(1)))
        self.assertEqual(self.mails(), [])
        self.assertIn("Privée", self.call("/", cookie=entered["headers"]["Set-Cookie"].split(";")[0])["body"])
        self.lobby.remove(private, self.account("ami"))
        self.mails()
        self.lobby.invite(private, ("ami@exemple.test",))
        self.assertEqual(self.mails(), [])  # Un seul courriel par adresse et par partie.
        other = self.lobby.open_game(NewGame("Autre", 1, 7, 7))
        self.lobby.invite(other, ("ami@exemple.test",))
        body = self.mails()[0].body
        self.assertIn("Connectez-vous sur", body)
        self.assertNotIn("jeton=", body)

    def test_administration_reservee(self):
        player, admin = self.login("nouveau@exemple.test"), self.login(ADMIN)
        for path, query in (("/admin", ""), ("/admin/partie", "id=1"), ("/admin/utilisateurs", ""),
                            ("/admin/utilisateur", f"compte={self.account('nouveau')}")):
            self.assertEqual(self.call(path, cookie=player, query=query)["status"], 404)
            self.assertEqual(self.call(path, cookie=admin, query=query)["status"], 200)
        rules = {"jours": "5", "delai": "10", "minimum": "8", "maximum": "20"}
        self.assertEqual(self.post(player, "/admin/reglages", **rules)["status"], 404)
        self.assertEqual(self.lobby.rules(), Rules())
        self.assertEqual(self.post(admin, "/admin/reglages", page="/admin", **rules)["status"], 303)
        self.assertEqual(self.lobby.rules(), Rules(5, 10, 8, 20))
        wrong = self.post(admin, "/admin/reglages", page="/admin", **{**rules, "jours": "x"})
        self.assertEqual(wrong["status"], 400)
        self.assertIn("Un tour dure de 1 à 30 jours", wrong["body"])

    def test_administrateurs_et_blocage_par_les_ecrans(self):
        player, admin = self.login("nouveau@exemple.test"), self.login(ADMIN)
        actions = {"nommer": {"adresse": "nouveau@exemple.test"}, "destituer": {"compte": self.site.access.invite(ADMIN)},
                   "bloquer": {"adresse": "x@exemple.test"}, "debloquer": {"adresse": "x@exemple.test"}}
        for name, fields in actions.items():
            self.assertEqual(self.post(player, f"/admin/{name}", **fields)["status"], 404)
        self.assertEqual(access_lists(self.lobby), ([(self.site.access.invite(ADMIN), ADMIN)], []))
        wrong = self.post(admin, "/admin/bloquer", page="/admin", adresse='"<rien>')
        self.assertEqual(wrong["status"], 400)
        self.assertIn('value="&quot;&lt;rien&gt;"', wrong["body"])
        self.assertEqual(self.post(admin, "/admin/nommer", page="/admin", **actions["nommer"])["status"], 303)
        self.assertIn("nouveau@exemple.test", self.call("/admin/utilisateurs", cookie=player)["body"])
        self.assertEqual(self.post(admin, "/admin/bloquer", page="/admin", **actions["nommer"])["status"], 400)
        self.assertEqual(self.post(admin, "/admin/destituer", page="/admin", compte=self.account("nouveau"))["status"], 303)
        self.assertEqual(self.post(admin, "/admin/bloquer", page="/admin", **actions["nommer"])["status"], 303)
        refused = self.post(admin, "/admin/nommer", page="/admin", **actions["nommer"])
        self.assertIn("Débloquez-la d’abord", refused["body"])
        self.assertFalse(lobby_texts.NOTICES.keys() & lobby_texts.ERRORS.keys())
        self.assertEqual(self.call("/", cookie=player)["body"], self.call("/")["body"])  # La session est fermée.
        self.mails()
        self.now += timedelta(minutes=2)
        same = [self.ask(f"{name}@exemple.test")["body"] for name in ("nouveau", "autre")]
        self.assertEqual(*same)
        self.assertEqual([m.address for m in self.mails()], ["autre@exemple.test"])
        self.assertEqual(self.post(admin, "/admin/debloquer", page="/admin", **actions["nommer"])["status"], 303)
        self.assertEqual(access_lists(self.lobby)[1], [])

    def test_liste_et_fiche_des_utilisateurs(self):
        admin, player = self.login(ADMIN), self.login("j0@exemple.test")
        self.enroll(2)
        self.lobby.enroll(self.account("j0"), 2, "Cruel")
        self.lobby.block("inconnu@exemple.test")
        found = {user.address: user for user in self.lobby.users()}
        self.assertEqual(list(found), [ADMIN, "inconnu@exemple.test", "j0@exemple.test", "j1@exemple.test"])
        j0, j1, unknown = found["j0@exemple.test"], found["j1@exemple.test"], found["inconnu@exemple.test"]
        self.assertEqual((j0.password, j0.waiting, j0.running, j0.ended), (True, 2, 0, 0))
        self.assertEqual((j1.password, j1.waiting, unknown.account, unknown.blocked), (False, 1, None, True))
        page = self.call("/admin/utilisateurs", cookie=admin)["body"]
        self.assertIn("3 comptes · 1 administrateur · 1 bloqué", page)

        def search(text, shown="tous", cookie=admin):
            return self.post(cookie, "/admin/utilisateurs", page="/admin/utilisateurs" if cookie == admin else "/compte", cherche=text, montrer=shown)

        only = search(" J0@ ")
        self.assertEqual(only["status"], 200)
        self.assertIn("1 sur 4 dans la liste", only["body"])
        self.assertNotIn("j1@exemple.test", only["body"])
        for shown, count in (("administrateurs", 1), ("joueurs", 2), ("bloques", 1), ("sans_mot_de_passe", 1)):
            self.assertIn(f"{count} sur 4 dans la liste", search("", shown)["body"])
        self.assertIn('value="&quot;&lt;b&gt;"', search('"<b>')["body"])
        self.assertEqual(search("", "autre")["status"], 404)
        self.assertEqual(search("", cookie=player)["status"], 404)

        query = f"compte={j0.account}"
        card = self.call("/admin/utilisateur", cookie=admin, query=query)["body"]
        for text in ("Cruel", "Joueur 0", "Rendre administrateur", f"/admin/blocage?{query}"):
            self.assertIn(text, card)
        asked = self.call("/admin/blocage", cookie=admin, query=query)["body"]
        self.assertIn("Son inscription est retirée", asked)
        self.assertIn("Confirmer le blocage", asked)
        self.assertEqual(self.call("/admin/blocage", cookie=player, query=query)["status"], 404)
        self.assertFalse(self.lobby.user(j0.account)[0].blocked)  # Lire la question ne bloque personne.
        with self.assertLogs("nebula", "INFO") as logs:
            done = self.post(admin, "/admin/bloquer", page="/admin/blocage", query=query, adresse="j0@exemple.test")
        self.assertNotIn("@", "".join(logs.output))
        self.assertTrue(done["headers"]["Location"].endswith(f"/admin/utilisateur?{query}&avis=bloquee"))
        card = self.call("/admin/utilisateur", cookie=admin, query=query)["body"]
        self.assertIn("Aucune partie.", card)
        self.assertIn("Débloquer cette adresse</button>", card)
        self.assertNotIn("Rendre administrateur", card)
        own = self.call("/admin/utilisateur", cookie=admin, query=f"compte={self.site.access.invite(ADMIN)}")["body"]
        self.assertIn("C’est votre compte", own)
        self.assertNotIn("/admin/destituer", own)
        self.assertEqual(self.call("/admin/utilisateur", cookie=admin, query="compte=compte-rien")["status"], 404)
        gone = self.post(admin, "/admin/debloquer", page="/admin/utilisateurs", adresse="inconnu@exemple.test")
        self.assertTrue(gone["headers"]["Location"].endswith("/admin/utilisateurs?avis=debloquee"))
        self.lobby.delete_account(j1.account)  # Un compte supprimé n'est plus dans la liste.
        self.assertEqual([user.address for user in self.lobby.users()], [ADMIN, "j0@exemple.test"])

    def test_un_joueur_retire_le_lit_sans_formulaire(self):
        player = self.login("j0@exemple.test")
        self.enroll(1)
        self.lobby.remove(1, self.account("j0"))
        shown = self.call("/inscription", cookie=player, query="partie=1")["body"].partition("<main>")[2].partition("</main>")[0]
        self.assertIn("Retiré", self.call("/", cookie=player)["body"].partition("<strong>Partie 1</strong>")[2].partition("</div>")[0])
        self.assertIn("L’administrateur vous a retiré de cette partie.", shown)
        self.assertNotIn("<form", shown)

    def test_debloquer_et_changer_de_role_depuis_la_liste(self):
        admin, player = self.login(ADMIN), self.login("j0@exemple.test")
        who = self.account("j0")
        listed = lambda: self.call("/admin/utilisateurs", cookie=admin)["body"]
        line = lambda: next(row for row in re.findall("<tr role.*?</tr>", listed()) if ">j0@exemple.test</a>" in row)

        def act(route, cookie=admin, **values):
            return self.post(cookie, route, page="/admin/utilisateurs" if cookie == admin else "/compte", retour="liste", **values)

        self.assertIn(f'/admin/utilisateur?compte={who}"', line())  # Les conséquences se lisent d'abord sur la fiche.
        self.assertNotIn("/admin/bloquer", line())
        done = act("/admin/nommer", adresse="j0@exemple.test")
        self.assertTrue(done["headers"]["Location"].split("&")[0].split("?")[0].endswith("/admin/utilisateurs"))
        self.assertIn("<strong>Administrateur</strong></td>", line())
        self.assertIn("Repasser joueur</button>", line())
        done = act("/admin/destituer", compte=who)
        self.assertIn("/admin/utilisateurs?", done["headers"]["Location"])
        self.assertIn("Joueur</td>", line())

        self.lobby.block("j0@exemple.test")
        self.assertIn("Bloqué", line())
        self.assertNotIn("Rendre administrateur", line())
        done = act("/admin/debloquer", adresse="j0@exemple.test")
        self.assertIn("/admin/utilisateurs?", done["headers"]["Location"])
        self.assertNotIn("Débloquer</button>", line())

        away = self.post(admin, "/admin/nommer", page="/admin/utilisateurs", retour="//exemple.test", adresse="j0@exemple.test")
        self.assertIn(f"/admin/utilisateur?compte={who}&", away["headers"]["Location"])  # Seul « liste » est connu.
        act("/admin/destituer", compte=who)
        own = next(row for row in re.findall("<tr role.*?</tr>", listed()) if "(vous)" in row)
        self.assertNotIn("<form", own)  # Personne ne se retire ni ne se bloque soi-même.
        player = self.login("j0@exemple.test")
        self.assertEqual(act("/admin/nommer", cookie=player, adresse="j0@exemple.test")["status"], 404)
        self.assertEqual(act("/admin/debloquer", cookie=player, adresse="j1@exemple.test")["status"], 404)

    def test_un_administrateur_bloque_par_son_lien_se_debloque(self):
        admin = self.login(ADMIN)
        self.lobby.invite(self.lobby.open_game(NewGame("Privée", 1, 7, 7)), ("j0@exemple.test",))
        stop = re.search(r"ne-plus-ecrire\?jeton=(\S+)", self.mails()[-1].body).group(1)
        self.lobby.add_administrator("j0@exemple.test")
        self.assertTrue(self.site.access.stop(stop))
        query = f"compte={self.account('j0')}"
        self.assertIn("Débloquer cette adresse</button>", self.call("/admin/utilisateur", cookie=admin, query=query)["body"])
        self.post(admin, "/admin/debloquer", page="/admin/utilisateur", query=query, adresse="j0@exemple.test")
        self.assertIn("Retirer le rôle", self.call("/admin/utilisateur", cookie=admin, query=query)["body"])

    def test_parcours_d_une_partie_privee(self):
        admin = self.login(ADMIN)
        self.assertIn('action="/admin/creer"', self.call("/admin/nouvelle", cookie=admin)["body"])
        self.assertEqual(self.call("/admin/nouvelle", cookie=self.login("j8@exemple.test"))["status"], 404)
        made = self.post(admin, "/admin/creer", page="/admin/nouvelle", nom="Entre <amis>", jours="1", minimum="7", maximum="7", mondes="16", **STANDARD)
        self.assertEqual(made["headers"]["Location"], "/admin/partie?id=3&avis=creee")
        place = dict(page="/admin/partie", query="id=3", partie="3")
        self.assertIn("Remettre La Chose", self.call("/admin/partie", cookie=admin, query="id=3")["body"])  # Case non cochée.
        self.assertEqual(self.post(admin, "/admin/chose", chose="oui", **place)["headers"]["Location"], "/admin/partie?id=3&avis=chose")
        self.assertIn("Retirer La Chose", self.call("/admin/partie", cookie=admin, query="id=3")["body"])
        self.assertIn('name="chose" value="oui" checked', self.call("/admin/nouvelle", cookie=admin)["body"])
        invited = " ".join(f"j{i}@exemple.test" for i in range(7)) + ",\nj9@exemple.test"
        self.assertEqual(self.post(admin, "/admin/inviter", adresses=invited, **place)["status"], 303)
        wrong = self.post(admin, "/admin/inviter", adresses="rien", **place)
        self.assertEqual(wrong["status"], 400)
        self.assertIn(">rien</textarea>", wrong["body"])
        self.assertEqual(self.post(admin, "/admin/retirer", compte=self.account("j9"), **place)["status"], 303)
        self.enroll(7, game=3)
        page = self.call("/admin/partie", cookie=admin, query="id=3")["body"]
        self.assertIn("Entre &lt;amis&gt;", page)
        self.assertIn("j3@exemple.test", page)
        self.assertEqual(self.post(admin, "/admin/lancer", **place)["status"], 404)  # Sans la case cochée.
        self.assertEqual(self.post(admin, "/admin/lancer", confirmer="oui", inscrits="7", **place)["status"], 303)
        self.site.launch()
        player, stranger = self.login("j3@exemple.test"), self.login("j9@exemple.test")
        self.assertIn('href="/partie/3/"', self.call("/", cookie=player)["body"])
        self.assertEqual(self.call("/partie/3/", cookie=player)["headers"]["Location"], "/partie/3/carte")
        self.assertEqual(self.call("/inscription", cookie=stranger, query="partie=3")["status"], 404)  # Une partie privée ne se montre pas.
        board = self.call("/partie/3/carte", cookie=player)
        self.assertEqual(board["status"], 200)
        self.assertRegex(board["body"], '<a class="retour" href="/">.*?Mes parties</span></a>')
        self.assertIn('action="/deconnexion"', board["body"])
        self.assertIn("Joueur 3", board["body"])
        self.assertNotIn("Joueur 4", board["body"])
        for path in ("envoi", "joueurs", "messages", "simulateur", "fichiers"):
            self.assertEqual(self.call(f"/partie/3/{path}", cookie=player)["status"], 200, path)
        for who in (stranger, admin):  # L'administrateur ne voit pas le jeu des autres.
            self.assertEqual(self.call("/partie/3/carte", cookie=who)["status"], 404)
        for path in ("/partie/02/carte", "/partie/9/carte", "/partie/2", "/partie/x/", "/partie/²/"):
            self.assertEqual(self.call(path, cookie=player)["status"], 404, path)

    def test_depart_force_par_les_ecrans(self):
        admin, place = self.login(ADMIN), dict(page="/admin/partie", query="id=1", partie="1")
        self.assertNotIn("/admin/lancer", self.call("/admin/partie", cookie=admin, query="id=1")["body"])
        self.enroll(1)
        page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("Forcer le départ avec 1 joueur et 6 IA", page)
        self.assertNotIn("/admin/annuler", page)
        self.assertEqual(self.post(admin, "/admin/lancer", forcer="oui", **place)["status"], 404)  # Sans la case cochée.
        go = dict(confirmer="oui", inscrits="1", **place)
        self.assertEqual(self.post(admin, "/admin/lancer", **go)["status"], 404)  # Publique, sans forcer.
        changed = self.post(admin, "/admin/lancer", forcer="oui", **{**go, "inscrits": "2"})
        self.assertEqual(changed["status"], 409)
        self.assertIn("Le nombre d’inscrits vient de changer", changed["body"])
        player = self.login("j0@exemple.test")
        own = {k: v for k, v in go.items() if k not in ("page", "query")}
        self.assertEqual(self.post(player, "/admin/lancer", forcer="oui", **own)["status"], 404)
        self.assertEqual(self.post(admin, "/admin/lancer", forcer="oui", **go)["status"], 303)
        self.site.launch()
        self.assertIn("1 joueur et 6 IA", self.call("/", cookie=player)["body"])
        self.assertIn("1 sur 24 joueurs et 6 IA", self.call("/admin/partie", cookie=admin, query="id=1")["body"])
        page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("0 sur 1 joueur : ordres rendus", page)
        self.assertIn('<th scope="row">Joueur 0</th><td><strong class="blocking">Ordres non rendus</strong>', page)
        self.assertIn("même si un joueur n’a pas rendu d’ordres", page)
        self.assertIn("6 places tenues par une IA", page)
        self.assertNotIn("IA sans ordres", page)
        with patch("nebula.site.game_pages.is_virtual", return_value=False):
            page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("6 IA sans ordres pour ce tour", page)
        with DurableGame.reopen(self.site.game_folder(1) / _GAME, clock=lambda: self.now) as game:
            game.submit(self.account("j0"), 1, ())
        page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("1 sur 1 joueur : ordres rendus", page)
        self.assertIn('<th scope="row">Joueur 0</th><td>Ordres rendus : 0 ordre</td><td><time', page)
        self.assertNotIn("même si", page)
        with patch.object(self.site, "game_folder", return_value=self.root / "absent"), self.assertLogs("nebula", "ERROR"):
            page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("La partie est illisible pour l’instant", page)
        self.assertIn("Joueur 0", page)
        self.assertNotIn("/admin/clore", page)
        self.assertEqual(self.post(player, "/admin/clore", confirmer="oui", tour="1", partie="1")["status"], 404)
        self.assertEqual(self.post(admin, "/admin/clore", tour="1", **place)["status"], 404)
        self.assertEqual(self.post(admin, "/admin/clore", confirmer="oui", tour="1", **place)["status"], 303)
        page = self.call("/admin/partie", cookie=admin, query="id=1")["body"]
        self.assertIn("Clôture demandée", page)
        self.assertNotIn("/admin/clore", page)
        self.now += timedelta(minutes=1)
        self.site.advance()
        self.assertIn("Clore le tour 2", self.call("/admin/partie", cookie=admin, query="id=1")["body"])
        again = self.post(admin, "/admin/clore", confirmer="oui", tour="1", **place)
        self.assertEqual(again["status"], 409)
        self.assertIn("déjà clos", again["body"])

    def test_courriels_coupes(self):
        self.app = self.site.app(mail=False)
        for path in ("/creer-un-compte", "/mot-de-passe-oublie"):
            self.assertIn("courriels est coupé", self.call(path, {"adresse": "x@exemple.test"})["body"])
        self.assertEqual(self.mails(), [])


if __name__ == "__main__":
    unittest.main()
