"""Fin de partie fictive, avec vraie reprise SQLite de part et d'autre de la publication."""

from dataclasses import asdict, replace
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from nebula.coloniser import COMPLETION_PROFILE, ROUTE_PROFILE, CombatPlayer, FrozenOrders, UnsupportedScenario, resolve_turn
from nebula.durable import DurableGame
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.local_pilot import next_snapshot, open_next, provision_pilot
from nebula.publication import OwnArchive, PlayerAccessDenied, PublishedReport
from nebula.runner import Progress, run_due
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode, TurnFlowError
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_diplomacy_web import _token
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_turns import A_ORDERS, B_ORDERS, H, TICK
from test_web import request


class FinalArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "final.sqlite"
        self.now = H - TICK
        self.clock = lambda: self.now
        galaxy = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
        self.accounts = ("compte-prive-a", "compte-prive-b", "compte-prive-c")
        names = ("Aster", "Boreal", "Cedre")
        entries = tuple(ChosenEntry(account, (EntryChoice(
            "antiquaire" if name == "Boreal" else "empereur", name, 2),), 0)
                        for name, account in zip(names, self.accounts))
        settings = StartSettings("final-recette", Resources(20, 20, 3, 9, 0),
                                 Resources(0, 0, 0, 0, 0), initial_rad=1, fleet_vc=1,
                                 duration_min=2, duration_max=2, mode=Mode.AUTOMATED)
        self.start = freeze_start(galaxy, settings, entries, tuple(zip(names, galaxy.starts)))

    def test_fin_privee_jusqua_publication_et_lecture_seule_apres_reprise(self):
        first, second, third = self.accounts
        with provision_pilot(self.db, self.start, COMPLETION_PROFILE, H, "r1", clock=self.clock) as game:
            self.assertIsNone(game.own_archive(first))
            self.now = H
            self.assertEqual(run_due(game, 1, seed="15" * 32), Progress.PUBLISHED)
            self.assertIsNone(game.own_archive(first))
            deadline = H + timedelta(days=7)
            state = open_next(game, 1, deadline, "r2")
            self.assertEqual(state.turn, 2)
            self.assertNotIn("final_turn", asdict(game.player_turn(first)))
            self.now = deadline
            game.close(2)
            game.prepare_seed(2, "25" * 32)
            game.resolve(2)
            # Un moteur qui a fini n'a encore rien révélé à la frontière joueur.
            self.assertIsNone(game.own_archive(first))
            with self.assertRaises(PlayerAccessDenied):
                game.report(first, 2)
            with self.assertRaises(PlayerAccessDenied):
                game.own_archive("Aster")
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertIsNone(game.own_archive(first))
            with patch("nebula.publication.resolve_turn") as engine:
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                engine.assert_not_called()
            self.assertEqual(game.own_archive(first), OwnArchive(2, "Aster", 1, 16, True, (2, 1, 0)))
            self.assertEqual(game.own_archive(second), OwnArchive(2, "Boreal", 3, 0, False, (2, 1, 0)))
            self.assertEqual(game.own_archive(third), OwnArchive(2, "Cedre", 1, 16, True, (2, 1, 0)))
            self.assertEqual(game.report(first, 0), self.start.report(first))
            self.assertIsNone(game.player_turn(first))
            self.assertNotIn("Boreal", repr(asdict(game.own_archive(first))))
            with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                next_snapshot(game, 2, "r3")
            with self.assertRaisesRegex(TurnFlowError, "partie_terminee"):
                game.open(replace(state, turn=3, revision="r3"), H + timedelta(days=14))
            with self.assertRaisesRegex(TurnFlowError, "tour_non_ouvert"):
                game.submit(first, 3, ())
        with DurableGame.reopen(self.db, clock=self.clock) as game:
            self.assertEqual(game.own_archive(first).total, 16)

    def test_ancien_profil_et_bonus_non_representes_toujours_hors_tranche(self):
        with provision_pilot(self.db, self.start, ROUTE_PROFILE, H, "r1", clock=self.clock) as game:
            self.now = H
            self.assertEqual(run_due(game, 1, seed="31" * 32), Progress.PUBLISHED)
            self.assertIsNone(game.own_archive(self.accounts[0]))
            first = game._read()[0]._turn(1).initial
        final = replace(first, turn=2, revision="r2")
        batch = FrozenOrders(final.game, final.turn, final.revision, ())
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve_turn(final, batch, None)
        with self.assertRaisesRegex(UnsupportedScenario, "mecanismes_hors_tranche:tresors"):
            resolve_turn(replace(final, profile=COMPLETION_PROFILE, other_mechanics=("tresors",)), batch, None)

    def test_vue_web_sur_resultat_propre_et_anciens_rapports_sans_depot(self):
        first, second, third = self.accounts
        with provision_pilot(self.db, self.start, COMPLETION_PROFILE, H, "r1", clock=self.clock) as game:
            app = create_app(game, profile=COMPLETION_PROFILE, clock=self.clock,
                             enable_submissions=True, enable_archive=True)

            def view(account=first, **kwargs):
                return request(app, path="/archive", account=account, **kwargs)

            hidden = view(account=None)
            self.assertEqual(hidden["status"], "404 Not Found")
            self.assertEqual(view(), hidden)
            self.now = H
            self.assertEqual(run_due(game, 1, {}), Progress.PUBLISHED)
            self.now = H + timedelta(days=7)
            open_next(game, 1, self.now, "r2")
            game.close(2)
            game.prepare_draws(2, {})
            game.resolve(2)
            self.assertEqual(view(), hidden)
            game.publish(2)
            self.assertEqual(view(account=None, HTTP_REMOTE_USER=first), hidden)
            self.assertEqual(view(account="Aster"), hidden)
            self.assertEqual(request(app, "compte=" + second, account=first, path="/archive"), hidden)
            page = view(SCRIPT_NAME="/nebula")
            self.assertEqual(page["status"], "200 OK")
            for allowed in ("Nebula", "Partie terminée", "Aster", "1 ex æquo", "Aucun nouveau dépôt",
                            'href="/nebula/rapport?tour=2"', 'href="/nebula/rapport?tour=0"'):
                self.assertIn(allowed, page["body"])
            for secret in ("Boreal", "Cedre", first, second, third, "<form", "/depot", "tirage"):
                self.assertNotIn(secret, page["body"])
            self.assertIn("Boreal", view(second)["body"])
            self.assertIn("Place 3", view(second)["body"])
            self.assertIn("no-store", page["headers"]["Cache-Control"])
            self.assertEqual(view(method="HEAD")["body"], "")
            self.assertEqual(view(method="POST")["headers"]["Allow"], "GET, HEAD")
            report = request(app, "tour=0", account=first)["body"]
            self.assertIn('href="/archive"', report)
            self.assertNotIn('href="/ordres', report)
            for path in ("/ordres", "/depot"):
                self.assertEqual(request(app, path=path, account=first)["status"], "404 Not Found")

    def test_publication_finale_ferme_aussi_les_ecritures_diplomatiques(self):
        views = (replace(VIEW_A, encounters=("B",)), replace(VIEW_B, encounters=("A",)), VIEW_C)
        game = GameTurns(MEMBERS, tuple(PublishedReport(v) for v in views), clock=self.clock, mode=Mode.AUTOMATED)
        players = tuple(CombatPlayer(p.id, p.role, p.ali, p.rad, p.dep, p.car, p.score) for p in STATE.players)
        state = replace(STATE, players=players, final_turn=STATE.turn, profile=COMPLETION_PROFILE)
        game.open(state, H)
        app = create_app(game, enable_archive=True, enable_diplomacy=True, clock=self.clock)

        def send():
            data = urlencode({"operation": "ouvrir", "destinataire": "B",
                              "message": "Échange avant publication", "jeton": token}).encode("ascii")
            return request(app, path="/diplomatie", account=ACCOUNT_A, method="POST",
                           CONTENT_TYPE="application/x-www-form-urlencoded", CONTENT_LENGTH=str(len(data)),
                           **{"wsgi.input": BytesIO(data)})

        token = _token(request(app, path="/diplomatie", account=ACCOUNT_A)["body"], "ouvrir")
        before = send()
        self.assertEqual(before["status"], "303 See Other")
        query = urlsplit(before["headers"]["Location"]).query
        self.assertIn("Échange avant publication", request(app, query, path="/diplomatie", account=ACCOUNT_B)["body"])
        game.submit(ACCOUNT_A, state.turn, A_ORDERS)
        game.submit(ACCOUNT_B, state.turn, B_ORDERS)
        self.now = H
        game.close(state.turn)
        game.resolve(state.turn, lambda key, bound: DRAWS[key])
        self.assertEqual(request(app, query, path="/diplomatie", account=ACCOUNT_B)["status"], "200 OK")
        game.publish(state.turn)
        self.assertNotIn('href="/diplomatie"', request(app, account=ACCOUNT_A)["body"])
        self.assertEqual(request(app, query, path="/diplomatie", account=ACCOUNT_B), send())
        self.assertEqual(send()["status"], "404 Not Found")
        with self.assertRaises(PlayerAccessDenied):
            game.authorize_exchange(ACCOUNT_A, ("B",))
