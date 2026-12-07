"""Recette du dépôt web sur les vrais services, sans exécution de partie."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from nebula.coloniser import Action
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_pilot_end_to_end import get_form
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, C_HOME, MEMBERS, STATE, VIEW_C
from test_turns import DRAW_N, H, TICK, TURN
from test_web import request


class DepositWeb(unittest.TestCase):
    def setUp(self):
        self.now = H - TICK
        self.clock = lambda: self.now
        self.reports = tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C))
        self.game = GameTurns(MEMBERS, self.reports, clock=self.clock, mode=Mode.AUTOMATED)
        self.game.open(STATE, H)
        self.drafts = DraftStore()
        self.app = self.adapt(self.game)

    def adapt(self, source):
        return create_app(source, drafts=self.drafts, enable_submissions=True, clock=self.clock)

    def get(self, account=ACCOUNT_A, query="", **kwargs):
        return request(self.app, query, path="/depot", account=account, **kwargs)

    def send(self, path, account, fields):
        content = urlencode(fields).encode("ascii")
        return request(self.app, path=path, account=account, method="POST",
                       CONTENT_TYPE="application/x-www-form-urlencoded", CONTENT_LENGTH=str(len(content)),
                       **{"wsgi.input": BytesIO(content)})

    def post(self, path, account=ACCOUNT_A, **overrides):
        view = self.game.report(account).knowledge if account in MEMBERS else VIEW_A
        draft = self.drafts.read(account, view)
        fields = {"rapport": view.turn, "revision": draft.revision, "jeton": draft.token}
        if path != "/depot":
            return self.send(path, account, {**fields, **overrides})
        fields["tour"] = view.turn + 1
        check = self.send(path, account, {**fields, **{k: v for k, v in overrides.items() if k != "confirmer_vide"},
                                          "verifier": "oui"})
        if check["status"] != "200 OK":
            return check
        confirm, _ = get_form(check["body"], field="confirmation_envoi")
        return self.send(path, account, {**confirm, **overrides})

    def prepare(self, account=ACCOUNT_A):
        page = request(self.app, path="/ordres", account=account)
        fields, _ = get_form(page["body"], field="verifier")
        dialog = self.send("/depot", account, fields)
        self.assertEqual(dialog["status"], "200 OK", dialog["body"])
        return dialog

    def add_move(self, target):
        result = self.post("/ordres", operation="ajouter", action=Action.MOVE.value, sujet="FA", cible=target)
        self.assertEqual(result["status"], "303 See Other")

    def test_depot_valide_et_recu_preserve_apres_revision_refusee(self):
        self.assertIn('href="/depot?rapport=3&amp;tour=4"', request(self.app, path="/ordres")["body"])
        self.add_move("N")
        outcome = self.post("/depot")
        self.assertEqual(outcome["status"], "303 See Other")
        url = urlsplit(outcome["headers"]["Location"])
        self.assertEqual(url.path, "/depot")
        initial = self.get(query=url.query)
        self.assertIn("Dernier dépôt accepté", initial["body"])
        self.assertIn("2026-12-07T19:59:59.999999", initial["body"])
        self.assertIn("<dt>Révision</dt><dd>1</dd>", initial["body"])
        self.assertIn("<dt>Nombre d’ordres</dt><dd>1</dd>", initial["body"])
        original = self.game.receipt(ACCOUNT_A, TURN)
        self.add_move("X")
        refused = self.post("/depot")
        self.assertEqual(refused["status"], "422 Unprocessable Entity")
        self.assertIn("Dépôt refusé", refused["body"])
        self.assertIn("Ordres exclusifs pour une même flotte", refused["body"])
        self.assertIn("<dt>Révision</dt><dd>1</dd>", refused["body"])
        self.assertIs(self.game.receipt(ACCOUNT_A, TURN), original)
        self.assertIn("Ce reçu confirme un dépôt, pas la réussite des ordres.", refused["body"])

    def test_zero_explicitement_confirme_et_absence_sont_distincts(self):
        empty = self.prepare(ACCOUNT_B)["body"]
        self.assertIn('name="confirmer_vide"', empty)
        self.assertIn("Aucun nouvel envoi pour l’instant.", empty)
        unconfirmed = self.post("/depot", account=ACCOUNT_B)
        self.assertEqual(unconfirmed["status"], "422 Unprocessable Entity")
        self.assertIsNone(self.game.receipt(ACCOUNT_B, TURN))
        self.assertEqual(self.post("/depot", account=ACCOUNT_B, confirmer_vide="oui")["status"],
                         "303 See Other")
        self.assertIn("<dt>Nombre d’ordres</dt><dd>0</dd>", self.get(account=ACCOUNT_B)["body"])
        self.assertIn("Aucun reçu pour ce tour", self.get(account=ACCOUNT_C)["body"])
        self.now = H
        frozen = self.game.close(TURN)
        self.assertEqual(frozen.onr, ("A", "C"))
        self.assertEqual(frozen.accepted[0].receipt.order_count, 0)
        self.assertNotIn("ONR", self.get(account=ACCOUNT_B)["body"])

    def test_heure_exacte_et_gel_conservent_le_recu_sans_permettre_ajout(self):
        self.add_move("N")
        self.assertEqual(self.post("/depot")["status"], "303 See Other")
        receipt = self.game.receipt(ACCOUNT_A, TURN)
        checked, _ = get_form(self.prepare()["body"], field="confirmation_envoi")
        self.now = H
        self.assertIn("Dépôts clos", self.get()["body"])
        self.assertNotIn("Déposer cette révision", self.get()["body"])
        too_late = self.send("/depot", ACCOUNT_A, checked)
        self.assertEqual(too_late["status"], "409 Conflict")
        self.assertIn("Dépôts clos", too_late["body"])
        self.assertIs(self.game.receipt(ACCOUNT_A, TURN), receipt)
        self.now = H - TICK
        self.assertIn("Dépôts clos", self.get()["body"])  # H a déjà été observée.
        self.now = H + 7 * TICK
        frozen = self.game.close(TURN)
        self.assertEqual(self.post("/depot", account=ACCOUNT_B, confirmer_vide="oui")["status"],
                         "409 Conflict")
        self.assertEqual(frozen.accepted[0].receipt, receipt)
        self.assertIn("Dernier dépôt accepté", self.get()["body"])
        self.assertEqual(self.game.report(ACCOUNT_A).knowledge.turn, 3)

    def test_partie_tour_et_edition_concurrents_ne_deplacent_pas_le_depot(self):
        self.add_move("N")
        draft = self.drafts.read(ACCOUNT_A, VIEW_A)
        self.assertEqual(self.post("/depot", tour=TURN + 1)["status"], "404 Not Found")
        self.assertEqual(self.post("/depot", rapport=2)["status"], "404 Not Found")
        self.assertEqual(self.post("/depot", revision=0)["status"], "409 Conflict")
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN))

        real_submit = self.game.submit
        def concurrently_publish_then_submit(account, number, orders):
            self.now = H
            self.game.close(TURN)
            self.game.resolve(TURN, lambda key, bound: {**DRAWS, DRAW_N: 9}[key])
            self.game.publish(TURN)
            self.game.open(replace(STATE, turn=TURN + 1, revision="nouveau"), H.replace(hour=21))
            return real_submit(account, number, orders)

        with patch.object(self.game, "submit", side_effect=concurrently_publish_then_submit) as submit:
            attempt = self.post("/depot")
            self.assertEqual(attempt["status"], "409 Conflict")
            submit.assert_called_once_with(ACCOUNT_A, TURN, draft.orders)
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN + 1))

    def test_recu_historique_apres_publication_entre_post_et_get(self):
        self.add_move("N")
        result = self.post("/depot")
        self.assertEqual(result["status"], "303 See Other")
        location = urlsplit(result["headers"]["Location"])
        self.now = H
        self.game.close(TURN)
        self.game.resolve(TURN, lambda key, bound: {**DRAWS, DRAW_N: 9}[key])
        self.game.publish(TURN)
        self.game.open(replace(STATE, turn=TURN + 1, revision="nouveau"), H.replace(hour=21))
        historical = request(self.app, location.query, path=location.path)
        self.assertEqual(historical["status"], "200 OK")
        self.assertIn("Reçu du tour 04", historical["body"])
        self.assertIn("<dt>Nombre d’ordres</dt><dd>1</dd>", historical["body"])
        self.assertNotIn("<form", historical["body"])
        self.assertNotIn("brouillon révision", historical["body"])
        self.assertIn("Aucun reçu pour ce tour", self.get(account=ACCOUNT_B, query=location.query)["body"])
        self.assertEqual(self.get(account="tiers", query=location.query)["status"], "404 Not Found")
        self.assertEqual(self.get(query="rapport=2&tour=4")["status"], "404 Not Found")
        self.assertEqual(self.get(query="rapport=5&tour=6")["status"], "404 Not Found")
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN + 1))

    def test_refus_concurrent_apres_publication_relit_la_derniere_revision_acceptee(self):
        self.add_move("N")
        self.assertEqual(self.post("/depot")["status"], "303 See Other")
        real_submit = self.game.submit

        def another_deposit_then_publish(account, number, orders):
            self.assertEqual(real_submit(account, number, orders).receipt.revision, 2)
            self.now = H
            self.game.close(TURN)
            self.game.resolve(TURN, lambda key, bound: {**DRAWS, DRAW_N: 9}[key])
            self.game.publish(TURN)
            return real_submit(account, number, orders)

        with patch.object(self.game, "submit", side_effect=another_deposit_then_publish):
            result = self.post("/depot")
        self.assertEqual(result["status"], "409 Conflict")
        self.assertIn("<dt>Révision</dt><dd>2</dd>", result["body"])
        self.assertNotIn("<dt>Révision</dt><dd>1</dd>", result["body"])

    def test_le_service_recoit_la_copie_immuable_de_la_revision_confirmee(self):
        self.add_move("N")
        draft = self.drafts.read(ACCOUNT_A, VIEW_A)
        real_submit = self.game.submit
        def concurrently_edit_then_submit(account, number, orders):
            self.drafts.change(ACCOUNT_A, VIEW_A, revision=draft.revision, token=draft.token,
                               operation="enlever", row=draft.orders[0].id)
            return real_submit(account, number, orders)

        with patch.object(self.game, "submit", side_effect=concurrently_edit_then_submit) as submit:
            self.assertEqual(self.post("/depot")["status"], "303 See Other")
            submit.assert_called_once_with(ACCOUNT_A, TURN, draft.orders)
        self.assertEqual(self.game.receipt(ACCOUNT_A, TURN).order_count, 1)
        self.assertEqual(self.drafts.read(ACCOUNT_A, VIEW_A).orders, ())

    def test_acces_et_reponses_prives_sans_etat_adverse(self):
        a = self.get()["body"]
        token = self.drafts.read(ACCOUNT_A, VIEW_A).token
        self.assertEqual(self.get(account=None, HTTP_REMOTE_USER=ACCOUNT_A)["status"], "404 Not Found")
        self.assertEqual(self.get(account="tiers"), self.get(query=urlencode({"compte": ACCOUNT_B})))
        self.assertEqual(self.post("/depot", account=ACCOUNT_B, jeton=token, confirmer_vide="oui")["status"],
                         "404 Not Found")
        self.assertEqual(self.post("/depot", account=ACCOUNT_B, confirmer_vide="oui")["status"], "303 See Other")
        self.assertEqual(a, self.get()["body"])
        for secret in (*MEMBERS, C_HOME, "ONR", "empreinte", "tirages"):
            self.assertNotIn(secret, a)
        self.assertEqual(self.get(method="HEAD")["body"], "")
        self.assertEqual(request(create_app(self.game), path="/depot")["status"], "404 Not Found")

    def test_popup_prive_et_sans_ecriture_avant_confirmation(self):
        self.add_move("N")
        ordinary = request(self.app, path="/ordres")["body"]
        self.assertNotIn("Calculer l’aperçu", ordinary)
        self.assertLess(ordinary.index('data-ordre="o001"'), ordinary.index("Envoyer mes ordres"))
        self.assertNotIn("<dialog", ordinary)
        initial = self.drafts.read(ACCOUNT_A, VIEW_A)
        bare, _ = get_form(ordinary, field="verifier")
        del bare["verifier"]
        self.assertEqual(self.send("/depot", ACCOUNT_A, bare)["status"], "404 Not Found")
        warnings = self.prepare(ACCOUNT_A)["body"]
        dialog = warnings.split("<dialog", 1)[1]
        self.assertIn('aria-modal="true"', dialog)
        self.assertIn("Annuler", dialog)
        self.assertIn("Confirmer l’envoi", dialog)
        self.assertIn("industries sans ordre de production", dialog)
        self.assertNotIn("Flotte FA sans ordre", dialog)
        self.assertNotIn("Flotte FB", dialog)
        self.assertNotIn(C_HOME, dialog)
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN))
        back = request(self.app, path="/ordres")
        self.assertNotIn("<dialog", back["body"])
        self.assertEqual(self.drafts.read(ACCOUNT_A, VIEW_A), initial)
        checked, _ = get_form(warnings, field="confirmation_envoi")
        counterfeit = dict(checked, confirmation_envoi="incorrect")
        self.assertEqual(self.send("/depot", ACCOUNT_A, counterfeit)["status"], "404 Not Found")
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN))
        self.add_move("X")
        self.assertEqual(self.send("/depot", ACCOUNT_A, checked)["status"], "409 Conflict")
        self.assertIsNone(self.game.receipt(ACCOUNT_A, TURN))

    def test_depot_sur_sqlite_reouvert_et_recu_commite(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "game.sqlite"
            with DurableGame.create(path, MEMBERS, self.reports, clock=self.clock, mode=Mode.AUTOMATED) as self.game:
                self.game.open(STATE, H)
                self.app = self.adapt(self.game)
                self.assertEqual(self.post("/depot", confirmer_vide="oui")["status"], "303 See Other")
            with DurableGame.reopen(path, clock=self.clock) as self.game:
                self.app = self.adapt(self.game)
                self.assertIn("<dt>Nombre d’ordres</dt><dd>0</dd>", self.get()["body"])


if __name__ == "__main__":
    unittest.main()
