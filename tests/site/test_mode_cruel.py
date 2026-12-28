"""Le mode CRUEL (NBL-D468 à NBL-D472). Huit Empereurs, vingt tours connus, aucune diplomatie, des départs égaux, et
toujours une partie proposée."""

from contextlib import closing
from collections import Counter
from datetime import timedelta
from random import Random
import re
import sqlite3
import unittest
from unittest.mock import patch

from nebula.creation.launch import CRUEL_PLAYERS, Seat, prepare_start
from nebula.creation.start_cruel import _rings, draw_world
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import (
    COMPLETE_PROFILE, CRUEL_PROFILE, CRUEL_TURNS, DIPLOMATIC_ACTIONS, Action, Order, action_supported,
    diplomacy_supported,
)
from nebula.site.game_folder import _ACCESS, _GAME
from nebula.site.game_source import GameSource
from nebula.site.lobby_records import State
from nebula.site.site import Site
from tests.site import test_lobby

CRUEL = 2  # Deuxième partie d'un site neuf.
SEATS = tuple(Seat(f"compte-{i}", f"Joueur {i}", "empereur") for i in range(CRUEL_PLAYERS))


class RulesTests(unittest.TestCase):
    def test_les_regles_completes_sans_la_diplomatie(self):
        self.assertEqual([diplomacy_supported(p) for p in (COMPLETE_PROFILE, CRUEL_PROFILE)], [True, False])
        closed = {a for a in Action if action_supported(COMPLETE_PROFILE, a) and not action_supported(CRUEL_PROFILE, a)}
        self.assertEqual(closed, DIPLOMATIC_ACTIONS)
        self.assertEqual({a.value for a in closed}, {
            "declarer_allie", "declarer_ennemi", "declarer_pilleur", "retirer_pilleur", "offrir_flotte", "offrir_monde",
            Action.SET_PEACE.value, Action.SET_WAR.value, Action.SUPPRESS_AMBUSH.value, Action.SUPPRESS_AMBUSHES.value,
            *(a.value for a in Action if a.name.startswith(("GRANT_", "REVOKE_")))})


class StartTests(unittest.TestCase):
    def test_huit_empereurs_et_vingt_tours_seulement(self):
        for seats in (SEATS[:7], (*SEATS[1:], Seat("compte-0", "Joueur 0", "pirate")), (*SEATS[1:], Seat("compte-0", "Joueur 0", "empereur", 21))):
            with self.assertRaisesRegex(ValueError, "^huit_empereurs_et_vingt_tours_requis$"):
                prepare_start("cruel", seats, cruel=True)
        with self.assertRaises(ValueError):  # Une partie standard garde ses sept classes.
            prepare_start("standard", SEATS)

    def test_departs_egaux(self):
        for seed in (1, 2, 3):
            start, _ = prepare_start("cruel", SEATS, seed=seed, cruel=True)
            self.assertEqual((start.final_turn, len(start.players), {p.role for p in start.players}), (CRUEL_TURNS, 8, {"empereur"}))
            worlds, rings = {w.id: w for w in start.worlds}, _rings(start.galaxy)
            fleets = Counter(f.world for f in start.fleets if f.owner is None)

            def totals(name):
                return [sum(getattr(worlds[w], name) for ring in found for w in ring) for found in rings.values()]
            self.assertEqual([len(set(totals(name))) for name in ("industries", "mining_capacity")], [1, 1])
            people = totals("population")
            self.assertLessEqual(max(people) - min(people), 40)  # Vingt au plus de chaque côté de la cible.
            held = [{sum(fleets[w] for w in found[rank]) for found in rings.values()} for rank in range(3)]
            self.assertEqual([len(counts) for counts in held], [1, 1, 1])
            self.assertEqual(held[0], {3})
            self.assertGreaterEqual(min(held[2]), 3)
            self.assertEqual(len(start.fleets), len(start.worlds))
            for world in start.worlds:
                if world.owner is None and world.kind == "ordinaire":
                    self.assertTrue(3 <= world.population <= world.cap and world.industries <= 4 and world.mining_capacity <= 9)
                    self.assertEqual(bool(world.vi + world.vp), bool(world.industries))
                    self.assertTrue(world.mining_capacity or not world.industries)

    def test_tirage_d_un_monde(self):
        start, _ = prepare_start("cruel", SEATS, seed=1, cruel=True)
        blank, rng = next(w for w in start.worlds if w.owner is None and w.kind == "ordinaire"), Random(1)
        drawn = [draw_world(blank, rng) for _ in range(4000)]
        self.assertEqual((min(w.cap for w in drawn), max(w.cap for w in drawn)), (20, 299))
        self.assertAlmostEqual(sum(w.industries > 0 for w in drawn) / 4000, 2 / 7, delta=.03)
        self.assertEqual({w.vi + w.vp > 0 for w in drawn if w.industries}, {True})
        self.assertEqual({w.vi + w.vp for w in drawn if not w.industries}, {0})


class LobbyTests(test_lobby.SiteCase):
    def join(self, count, start=0):
        for i in range(start, start + count):
            self.lobby.enroll(self.account(f"j{i}"), CRUEL, f"Joueur {i}")

    def test_toujours_une_partie_proposee(self):
        self.assertEqual([(g.label, g.cruel, g.private) for g in self.lobby.proposed()],
                         [("Partie 1", False, False), ("Partie 2", True, False)])
        self.join(7)
        self.now += timedelta(days=300)  # Aucun délai : elle attend ses huit joueurs.
        self.assertEqual(self.site.launch(), [])
        self.assertIsNone(self.lobby.roster(CRUEL)[0].due)
        self.join(1, start=7)
        with self.refused("complete"):
            self.join(1, start=8)
        self.assertEqual(self.site.launch(), [CRUEL])
        game, entries, _, _ = self.lobby.roster(CRUEL)
        self.assertEqual((game.state, game.count, game.minimum, game.maximum, game.absent), (State.RUNNING, 8, 8, 8, 0))
        self.assertEqual({(e.role, e.final_turn) for e, _ in entries}, {("empereur", CRUEL_TURNS)})
        self.assertEqual([g.label for g in self.lobby.proposed()], ["Partie 1", "Partie 3"])
        mails = self.mails()
        self.assertIn("dès qu'elle réunit 8 joueurs", next(m.body for m in mails if "inscription à" in m.subject))
        self.assertTrue(all("en mode CRUEL" in m.body for m in mails))  # Son nom ne le dit pas.

    def test_une_base_d_avant_ce_mode_en_propose_une(self):
        with closing(sqlite3.connect(self.site.folder / _ACCESS)) as db, db:
            db.execute("DROP INDEX one_cruel")
            db.execute("DELETE FROM game WHERE private = 2")
        again = Site(self.site.folder, clock=lambda: self.now)
        self.assertEqual([g.cruel for g in again.lobby.proposed()], [False, True])
        self.assertEqual(len(Site(self.site.folder, clock=lambda: self.now).lobby.proposed()), 2)

    def test_depart_force(self):
        self.join(1)
        self.assertIn("cruel inscription joueurs=1", self.site.status())
        self.lobby.launch(CRUEL, force=True)
        seats = self.lobby.seats(CRUEL)
        self.assertEqual((len(seats), {s.role for s in seats}, {s.final_turn for s in seats}), (8, {"empereur"}, {CRUEL_TURNS}))
        self.assertEqual(self.site.launch(), [CRUEL])
        self.assertEqual(self.lobby.roster(CRUEL)[0].absent, 7)
        self.assertEqual([g.label for g in self.lobby.proposed()], ["Partie 1", "Partie 3"])

    def test_les_reglages_generaux_n_en_changent_que_la_duree_des_tours(self):
        self.lobby.configure(test_lobby.Rules(turn_days=2, delay_days=5, minimum=9, maximum=12))
        game = self.lobby.roster(CRUEL)[0]
        self.assertEqual((game.turn_days, game.minimum, game.maximum), (2, 8, 8))


class PlayedTests(test_lobby.SiteCase):
    call, ask, login, post = (getattr(test_lobby.WebTests, name) for name in ("call", "ask", "login", "post"))

    def setUp(self):
        super().setUp()
        self.app = self.site.app()

    def test_une_partie_entiere_par_les_ecrans(self):
        self.assertIn("Partie 2", self.call("/connexion")["body"])
        admin, player = self.login(test_lobby.ADMIN), self.login("j0@exemple.test")
        home = self.call("/", cookie=player)["body"]
        self.assertLess(home.index("Partie 1"), home.index("Partie 2"))
        self.assertIn(f'href="/inscription?partie={CRUEL}"', home)
        form = self.call("/inscription", cookie=player, query=f"partie={CRUEL}")["body"]
        self.assertIn("tous Empereurs", form)
        self.assertNotIn("classe1", form)
        self.assertNotIn("tour_final", form)
        self.assertEqual(self.post(player, "/inscription", partie="1", pseudonyme="Joueur 0")["status"], 400)  # Il manque les classes.
        self.assertEqual(self.post(player, "/inscription", partie=str(CRUEL), pseudonyme="Joueur 0")["headers"]["Location"], "/?avis=inscrit")
        listing = self.call("/admin", cookie=admin)["body"]
        self.assertRegex(listing, r"Partie 2</th><td>CRUEL</td>")
        page = self.call("/admin/partie", cookie=admin, query=f"id={CRUEL}")["body"]
        self.assertIn("dès qu’elle réunit 8 joueurs", page)
        self.assertIn("Forcer le départ avec 1 joueur et 7 absents", page)
        for i in range(1, 8):
            self.lobby.enroll(self.account(f"j{i}"), CRUEL, f"Joueur {i}")
        self.assertEqual(self.site.launch(), [CRUEL])
        base = f"/partie/{CRUEL}"
        board = self.call(f"{base}/carte", cookie=player)["body"]
        self.assertIn(f"Ordres T01 / {CRUEL_TURNS}", board)
        for closed in ("mettre_flotte_en_", "annuler_embuscade", "offrir_"):
            self.assertNotIn(closed, board)
        self.assertEqual(self.call(f"{base}/equipe", cookie=player)["headers"]["Location"], f"{base}/carte")
        messages = self.call(f"{base}/messages", cookie=player)["body"]  # L'arbitre seul est joignable (NBL-D510).
        self.assertIn("Écrire à l’arbitre", messages)
        self.assertNotIn("Conversations", messages)
        people = self.call(f"{base}/joueurs", cookie=player)["body"]
        self.assertIn("Partie sans diplomatie", people)
        self.assertNotIn("Déclaration", people)
        self.assertIn("C’est votre partie", self.call(f"{base}/aide", cookie=player)["body"])
        # Ni échange ni ordre de diplomatie, même envoyés sans passer par les écrans.
        source, account = GameSource(self.site.game_folder(CRUEL) / _GAME, lambda: self.now), self.account("j0")
        with self.assertRaises(PlayerAccessDenied):
            source.authorize_exchange(account, ("Joueur 1",))
        app = source._current()  # Refusé même à deux joueurs qui se seraient rencontrés.
        with patch.object(app._publication, "authorize_exchange") as met, self.assertRaises(PlayerAccessDenied):
            app.authorize_exchange(account, ("Joueur 1",))
        met.assert_not_called()
        simulation = self.call(f"{base}/simulation", cookie=player)["body"]
        self.assertIn("Simulation du tour 01", simulation)
        self.assertNotIn("Le dernier tour est secret", simulation)
        refused = source.submit(account, 1, (Order("1", "Joueur 0", Action.DECLARE_ALLY, "Joueur 0", "Joueur 1"),))
        self.assertIsNone(refused.receipt)
        self.assertIn("ordre_hors_tranche", {d.code for d in refused.review.diagnostics})
        found = {}
        for turn in range(1, CRUEL_TURNS + 1):
            self.assertEqual(self.lobby.roster(CRUEL)[0].turn, turn)
            self.now += timedelta(days=3)
            self.site.advance()
            again = self.call("/connexion", {"adresse": "j0@exemple.test", "motdepasse": test_lobby.PASSWORD})  # Une session finit avant la partie.
            player = again["headers"]["Set-Cookie"].split(";")[0]
            page = self.call(f"{base}/bilan", cookie=player, query=f"tour={turn}")["body"]
            found[turn] = re.search(r"Score du premier : <strong>(\d+) points</strong>. Votre place : <strong>(\d)(?:re|e)</strong>", page)
        self.assertEqual({turn for turn, shown in found.items() if shown}, {10, 15})
        self.site.advance()
        self.assertIs(self.lobby.roster(CRUEL)[0].state, State.ENDED)
        final = self.lobby.results(CRUEL)
        for turn in (10, 15):
            totals, mine = [r.history[turn - 1] for r in final], next(r.history[turn - 1] for r in final if r.player == "Joueur 0")
            self.assertEqual(tuple(map(int, found[turn].groups())), (max(totals), 1 + sum(t > mine for t in totals)))
        # Dans l'historique de tous, hors des statistiques par classe.
        self.assertEqual([game.id for game, _ in self.lobby.history(self.account("j20"))], [CRUEL])
        self.assertEqual(self.lobby.public_results(), [])
        past = self.call("/historique", cookie=player)["body"]
        self.assertIn("Partie 2</a> · tous Empereurs", past)
        self.assertIn("que les parties standard publiques", past)


if __name__ == "__main__":
    unittest.main()
