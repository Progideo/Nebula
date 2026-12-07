"""Recette des droits, de l'accord exact et du suivi arbitre."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from re import search
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from nebula.durable import DurableGame
from nebula.publication import PublishedReport
from nebula.turns import AuthorizationDenied, GameTurns, Mode, TurnFlowError
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, C_HOME, MEMBERS, STATE, VIEW_C
from test_turns import ADMIN, A_MOVE, DRAW_N, H, REFEREE, TICK, TURN
from test_web import request


def token(page):
    return search(r'name="jeton" value="([0-9a-f]+)"', page).group(1)


class RefereeWeb(unittest.TestCase):
    def setUp(self):
        self.now = H - TICK
        self.clock = lambda: self.now
        self.reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        self.service(Mode.REFEREED)

    def service(self, mode):
        self.game = GameTurns(MEMBERS, self.reports, clock=self.clock, mode=mode,
                              administrators=(ADMIN, "autre-admin"), referee=REFEREE)
        self.game.open(STATE, H)
        self.app = self.adapt(self.game)

    def adapt(self, source):
        return create_app(source, enable_refereeing=True, clock=self.clock)

    def get(self, actor=REFEREE, query="", **extra):
        return request(self.app, query, account=actor, path="/arbitrage", **extra)

    def post(self, batch, jeton, actor=REFEREE, **override):
        ref = batch.reference
        values = {
            "partie": ref.game, "tour": ref.turn, "instantane": ref.snapshot_revision,
            "empreinte": ref.digest, "motif": "Lot contrôlé.", "jeton": jeton, **override,
        }
        data = urlencode(values).encode("ascii")
        return self.get(actor, method="POST", CONTENT_TYPE="application/x-www-form-urlencoded",
                        CONTENT_LENGTH=str(len(data)), **{"wsgi.input": BytesIO(data)})

    def freeze(self, all_players=False):
        self.game.submit(ACCOUNT_A, TURN, (A_MOVE,))
        self.game.submit(ACCOUNT_B, TURN, ())
        if all_players:
            self.game.submit(ACCOUNT_C, TURN, ())
        self.now = H
        return self.game.close(TURN)

    def test_vue_avant_et_apres_gel_sans_contacter_horloge_metier(self):
        opening = self.get()["body"]
        for label in ("Dépôts", "Gel", "Résolution", "Publication"):
            self.assertIn(f">{label}<", opening)
        self.assertNotIn("Autoriser la résolution", opening)
        self.assertNotIn(">ONR<", opening)
        self.now = H
        with patch.object(self.game, "close", wraps=self.game.close) as close, \
                patch.object(self.game, "authorize", wraps=self.game.authorize) as approve:
            self.assertEqual(self.get(method="HEAD")["body"], "")
            self.assertIn("Gel en attente", self.get()["body"])
            close.assert_not_called()
            approve.assert_not_called()
        self.assertFalse(self.game.player_turn(ACCOUNT_A).sealed)
        self.now = H - TICK
        batch = self.freeze()
        waiting = self.get()["body"]
        self.assertIn("En attente de l’accord de l’arbitre", waiting)
        self.assertIn("Vide explicite", waiting)
        self.assertIn(">ONR<", waiting)
        self.assertIn(batch.reference.digest, waiting)
        self.assertIn("Autoriser la résolution", waiting)
        self.assertNotIn("a-mouvement", waiting)
        for unreadable in (*MEMBERS, REFEREE, ADMIN, C_HOME, "engine_batch", "tirages"):
            self.assertNotIn(unreadable, waiting)

    def test_accord_exact_idempotent_ne_calcule_ni_ne_publie(self):
        batch = self.freeze()
        displayed = self.get()["body"]
        key = token(displayed)
        with patch.object(self.game, "resolve", wraps=self.game.resolve) as solve, \
                patch.object(self.game, "publish", wraps=self.game.publish) as publish:
            self.now = H + TICK
            accepted = self.post(batch, key)
            self.assertEqual(accepted["status"], "303 See Other")
            self.assertEqual(accepted["headers"]["Location"], "/arbitrage?tour=4#resolution")
            self.now = H + 2 * TICK
            self.assertEqual(self.post(batch, key, motif="Motif à ne pas remplacer.")["status"],
                             "303 See Other")
            solve.assert_not_called()
            publish.assert_not_called()
        agreed = self.get()["body"]
        self.assertIn("Accord enregistré · résultat en attente", agreed)
        self.assertIn("Lot contrôlé.", agreed)
        self.assertIn("2026-12-07T20:00:00.000001", agreed)
        self.assertNotIn("Motif à ne pas remplacer.", agreed)
        self.assertNotIn("Autoriser la résolution", agreed)
        self.assertEqual(self.game.report(ACCOUNT_A).knowledge.turn, TURN - 1)
        self.game.resolve(TURN, lambda key, bound: {**DRAWS, DRAW_N: 9}[key])
        private_result = self.get()["body"]
        self.assertIn("Résolu, non publié", private_result)
        self.assertIn("Rapport 03 visible", private_result)
        self.assertNotIn("Autoriser la résolution", private_result)
        self.game.publish(TURN)
        self.assertIn("Rapport 04 publié", self.get()["body"])

    def test_mauvais_role_et_mauvaise_identite_ont_meme_refus_neutre(self):
        batch = self.freeze()
        key = token(self.get()["body"])
        denied = self.get(ACCOUNT_A)
        self.assertEqual(denied["status"], "404 Not Found")
        self.assertEqual(denied, self.get(ADMIN, "tour=4"))
        self.assertEqual(denied, self.get(REFEREE, "tour=99"))
        self.assertEqual(denied, self.get(None, HTTP_REMOTE_USER=REFEREE))
        self.assertEqual(denied, self.get(REFEREE, "acteur=arbitre-designe"))
        self.assertEqual(denied, self.post(batch, key, actor=ACCOUNT_A))
        for wrong in ({"partie": "autre"}, {"tour": TURN+1}, {"instantane": "ancienne"},
                      {"empreinte": "0" * 64}, {"acteur": REFEREE}, {"jeton": "autre"}):
            values = {"jeton": key, **wrong}
            self.assertEqual(denied, self.post(batch, **values))
        self.assertIsNone(self.game.referee_turn(REFEREE, TURN).approval)
        self.assertEqual(request(create_app(self.game), path="/arbitrage", account=REFEREE)["status"],
                         "404 Not Found")

    def test_matrice_role_selon_mode_et_onr(self):
        cases = {
            Mode.REFEREED: (REFEREE, REFEREE),
            Mode.AUTOMATED_ONR: (None, ADMIN),
            Mode.AUTOMATED: (None, None),
        }
        for mode, expected in cases.items():
            for missing, who in enumerate(expected):
                self.now = H - TICK
                self.service(mode)
                batch = self.freeze(all_players=not missing)
                for actor in (ADMIN, REFEREE, ACCOUNT_A):
                    with self.subTest(mode=mode, missing=bool(missing), actor=actor):
                        if actor == who:
                            page = self.get(actor)
                            self.assertEqual(page["status"], "200 OK")
                            self.assertEqual(self.post(batch, token(page["body"]), actor=actor)["status"],
                                             "303 See Other")
                        else:
                            self.assertEqual(self.get(actor)["status"], "404 Not Found")
                            self.assertEqual(self.post(batch, "arbitrary", actor=actor)["status"],
                                             "404 Not Found")

    def test_compte_joueur_ne_peut_pas_porter_le_role_de_validation_actif(self):
        for mode, actors in (
            (Mode.REFEREED, {"referee": ACCOUNT_A, "administrators": (ADMIN,)}),
            (Mode.AUTOMATED_ONR, {"referee": REFEREE, "administrators": (ACCOUNT_A,)}),
        ):
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(TurnFlowError, "compte_joueur_et_role_d_arbitrage_incompatibles"):
                    GameTurns(MEMBERS, self.reports, clock=self.clock, mode=mode, **actors)

        # Un paramètre de rôle non utilisé dans le mode ne donne aucun accès.
        game = GameTurns(MEMBERS, self.reports, clock=self.clock, mode=Mode.REFEREED,
                         referee=REFEREE, administrators=(ACCOUNT_A,))
        game.open(STATE, H)
        with self.assertRaises(AuthorizationDenied):
            game.referee_turn(ACCOUNT_A)

    def test_la_meme_identite_peut_arbitrer_une_autre_partie(self):
        members = {ACCOUNT_B: "B", ACCOUNT_C: "C"}
        reports = tuple(PublishedReport(replace(view, game="partie-distincte"))
                        for view in (VIEW_B, VIEW_C))
        state = replace(
            STATE, game="partie-distincte", players=tuple(p for p in STATE.players if p.id != "A"),
            worlds=tuple(replace(world, owner=None) if world.owner == "A" else world
                         for world in STATE.worlds),
            fleets=tuple(fleet for fleet in STATE.fleets if fleet.owner != "A"),
        )
        self.assertEqual(self.get(ACCOUNT_A)["status"], "404 Not Found")
        self.assertEqual(self.game.report(ACCOUNT_A).knowledge.player, "A")
        self.game = GameTurns(members, reports, clock=self.clock, mode=Mode.REFEREED,
                              referee=ACCOUNT_A)
        self.game.open(state, H)
        self.app = self.adapt(self.game)
        self.now = H
        batch = self.game.close(TURN)
        page = self.get(ACCOUNT_A)
        self.assertEqual(page["status"], "200 OK")
        self.assertEqual(self.post(batch, token(page["body"]), actor=ACCOUNT_A)["status"],
                         "303 See Other")

    def test_jeton_lie_au_compte_et_transports(self):
        self.service(Mode.AUTOMATED_ONR)
        self.assertEqual(self.get(ADMIN)["status"], "404 Not Found")  # Pas d'ONR avant gel.
        batch = self.freeze()
        first = self.get(ADMIN, SCRIPT_NAME="/nebula")
        self.assertIn('action="/nebula/arbitrage"', first["body"])
        self.assertIn("form-action 'self'", first["headers"]["Content-Security-Policy"])
        self.assertNotIn("Set-Cookie", first["headers"])
        self.assertEqual(self.post(batch, token(first["body"]), actor="autre-admin")["status"],
                         "404 Not Found")
        self.assertIsNone(self.game.referee_turn(ADMIN).approval)

    def test_sqlite_accord_et_projection_apres_reouverture(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "game.sqlite"
            with DurableGame.create(path, MEMBERS, self.reports, clock=self.clock, mode=Mode.REFEREED,
                                    referee=REFEREE) as self.game:
                self.game.open(STATE, H)
                batch = self.freeze()
                self.app = self.adapt(self.game)
                self.assertEqual(self.post(batch, token(self.get()["body"]))["status"], "303 See Other")
            with DurableGame.reopen(path, clock=self.clock) as self.game:
                self.app = self.adapt(self.game)
                before = path.read_bytes()
                page = self.get()
                self.assertIn("Accord enregistré · résultat en attente", page["body"])
                self.assertIn(batch.reference.digest, page["body"])
                self.assertEqual(self.game.report(ACCOUNT_B).knowledge.turn, TURN - 1)
                with self.assertRaises(AuthorizationDenied):
                    self.game.referee_turn(ACCOUNT_A)
                self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
