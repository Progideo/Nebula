"""Recette WSGI de la saisie structurée et de l'aperçu non officiel."""

from dataclasses import replace
from io import BytesIO
from re import sub
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from nebula.coloniser import Action, Profile
from nebula.drafts import DraftStore
from nebula.publication import GamePublication, PublishedReport
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, C_HOME, MEMBERS, STATE, VIEW_C, BATCH
from test_web import request


def without_draft_tokens(body):
    return sub(r'(name="jeton" value=")[^"]+', r'\1jeton', body)


class DraftWeb(unittest.TestCase):
    def setUp(self):
        self.reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        self.game = GamePublication(MEMBERS, self.reports)
        self.drafts = DraftStore()
        self.app = create_app(self.game, profile=Profile(), drafts=self.drafts)

    def open(self, query="", account=ACCOUNT_A, **kwargs):
        return request(self.app, query, path="/ordres", account=account, **kwargs)

    def command(self, operation, account=ACCOUNT_A, **fields):
        view = self.game.report(account).knowledge if account in MEMBERS else VIEW_A
        draft = self.drafts.read(account, view)
        data = urlencode({
            "operation": operation, "rapport": view.turn, "revision": draft.revision,
            "jeton": draft.token, **fields,
        }).encode("ascii")
        return self.open(account=account, method="POST", CONTENT_LENGTH=str(len(data)),
                         CONTENT_TYPE="application/x-www-form-urlencoded",
                         **{"wsgi.input": BytesIO(data)})

    def order(self, action, subject, **fields):
        result = self.command("ajouter", action=action.value, sujet=subject, **fields)
        self.assertEqual(result["status"], "303 See Other")

    def test_contexte_carte_et_groupes_stables_sans_doublon(self):
        fiche = request(self.app, "tour=3&monde=A0")["body"]
        self.assertIn('href="/ordres?rapport=3&amp;monde=A0"', fiche)
        form = self.open("rapport=3&monde=A0")["body"]
        self.assertIn("Monde A0", form)
        self.assertIn('value="N"', form)
        self.assertIn('value="X"', form)
        self.assertNotIn(C_HOME, form)
        self.order(Action.VP_TO_VI, "N", quantite=1)
        self.order(Action.EMIGRATE, "A0", cible="N", quantite=5)
        self.order(Action.MOVE, "FA", cible="N")
        body = self.open()["body"]
        self.assertIn("Ordres du tour 04", body)
        self.assertIn("Non déposé", body)
        self.assertLess(body.index('data-monde="A0"'), body.index('data-monde="N"'))
        self.assertEqual(body.count("Émigrer des non-convertis de A0 vers N"), 1)
        self.assertEqual(body.count("Déplacer FA de A0 vers N"), 1)
        self.assertEqual(body.count("Convertir des VP en VI sur N"), 1)
        self.assertIn("Possession et protections à vérifier", body)

    def test_apercu_et_revisions_et_absence_de_depot(self):
        self.order(Action.EMIGRATE, "A0", cible="N", quantite=5)
        self.order(Action.VP_TO_VI, "N", quantite=1)
        self.assertEqual(self.command("apercu")["status"], "303 See Other")
        body = self.open("rapport=3&monde=N")["body"]
        self.assertIn("Aperçu non officiel", body)
        self.assertIn("révision 2", body)
        self.assertIn("Aucune capture garantie", body)
        self.assertIn("Confirmer la conversion uniquement", body)
        self.assertNotIn("Aperçu périmé", body)
        row = self.drafts.read(ACCOUNT_A, VIEW_A).orders[1].id
        form = self.open(urlencode({"modifier": row}))["body"]
        self.assertIn("Modifier l’ordre", form)
        self.assertEqual(self.command("modifier", ordre=row, action=Action.VP_TO_VI.value,
                                      sujet="N", quantite=2)["status"], "303 See Other")
        changed = self.open()["body"]
        self.assertIn("Aperçu périmé", changed)
        self.assertNotIn("Aucune capture garantie", changed)
        self.assertEqual(self.command("enlever", ordre=row)["status"], "303 See Other")
        self.assertEqual(self.drafts.read(ACCOUNT_A, VIEW_A).revision, 4)
        self.assertEqual(self.game.report(ACCOUNT_A), self.reports[0])
        self.assertEqual(request(self.app, path="/depot")["status"], "404 Not Found")

    def test_v04_conflit_lie_aux_deux_lignes_sans_effet(self):
        self.order(Action.MOVE, "FA", cible="N")
        self.order(Action.MOVE, "FA", cible="X")
        self.assertEqual(self.command("apercu")["status"], "303 See Other")
        body = self.open()["body"]
        self.assertEqual(body.count("Ordres exclusifs pour une même flotte"), 2)
        self.assertIn("Aperçu bloqué", body)
        self.assertNotIn("Flotte en mesure de se déplacer à la phase 14", body)

    def test_selection_masquee_authentification_et_refus_neutre(self):
        self.assertEqual(self.open(account=None)["status"], "404 Not Found")
        self.assertEqual(self.open(account=None, HTTP_REMOTE_USER=ACCOUNT_A)["status"],
                         "404 Not Found")
        self.assertEqual(self.open("monde=absent"), self.open(urlencode({"monde": C_HOME})))
        self.assertEqual(self.open(urlencode({"compte": ACCOUNT_B}))["status"], "404 Not Found")
        hidden = self.command("ajouter", action=Action.MOVE.value, sujet="FA", cible=C_HOME)
        unknown = self.command("ajouter", action=Action.MOVE.value, sujet="FA", cible="absent")
        self.assertEqual(hidden, unknown)
        self.assertEqual(hidden["status"], "404 Not Found")
        self.assertEqual(self.drafts.read(ACCOUNT_A, VIEW_A).orders, ())
        with patch("nebula.drafts.token_urlsafe", return_value="jeton-test-contient-FA"):
            body = self.open(account=ACCOUNT_B)["body"]
        self.assertIn('name="jeton" value="jeton-test-contient-FA"', body)
        self.assertNotIn("FA", without_draft_tokens(body))
        with_foreign_id = self.command("ajouter", action=Action.MOVE.value, sujet="FB", cible="N")
        self.assertEqual(with_foreign_id["status"], "404 Not Found")

    def test_jeton_revision_et_isolation_deux_joueurs(self):
        a = self.drafts.read(ACCOUNT_A, VIEW_A)
        self.assertEqual(self.command("apercu", jeton="autre")["status"], "404 Not Found")
        self.assertEqual(self.command("apercu", account=ACCOUNT_B, jeton=a.token)["status"],
                         "404 Not Found")
        self.order(Action.EMIGRATE, "A0", cible="N", quantite=5)
        self.assertEqual(self.command("apercu", revision=0)["status"], "409 Conflict")
        self.assertEqual(self.drafts.read(ACCOUNT_B, VIEW_B).orders, ())
        self.assertNotIn("Émigrer des non-convertis de A0 vers N", self.open(account=ACCOUNT_B)["body"])
        headers = self.open()["headers"]
        self.assertIn("form-action 'self'", headers["Content-Security-Policy"])
        self.assertIn("no-store", headers["Cache-Control"])
        self.assertEqual(self.open(method="HEAD")["body"], "")

    def test_publication_suivante_obsolete_le_brouillon_precedent(self):
        self.order(Action.EMIGRATE, "A0", cible="N", quantite=5)
        self.command("apercu")
        previous = self.drafts.read(ACCOUNT_A, VIEW_A)
        self.game._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        self.assertEqual(self.open("rapport=3&monde=A0")["status"], "200 OK")
        self.game.publish(STATE.turn)
        self.assertEqual(self.open("rapport=3&monde=A0")["status"], "404 Not Found")
        self.assertNotIn('href="/ordres?rapport=3', request(self.app, "tour=3&monde=A0")["body"])
        current = self.open()
        self.assertIn("Ordres du tour 05", current["body"])
        self.assertNotIn("Aucune capture garantie", current["body"])
        self.assertNotIn("Émigrer des non-convertis de A0 vers N", current["body"])
        stale = self.command("apercu", rapport=3, revision=previous.revision, jeton=previous.token)
        self.assertEqual(stale["status"], "404 Not Found")

    def test_v07_invariance_au_stock_cache_et_absence_de_suggestion(self):
        def player_page(state):
            game = GamePublication(MEMBERS, self.reports)
            game._resolve(state, BATCH, lambda key, bound: DRAWS[key])
            game.publish(state.turn)
            store = DraftStore()
            app = create_app(game, profile=Profile(), drafts=store)
            old_game, old_app, old_store = self.game, self.app, self.drafts
            try:
                self.game, self.app, self.drafts = game, app, store
                self.order(Action.MOVE, "FA", cible="A0")
                self.command("apercu")
                res = self.open("rapport=4&monde=N")["body"]
                comparable = without_draft_tokens(res)
                self.assertNotIn(C_HOME, comparable)
                self.assertNotIn("FB", comparable)
                return comparable
            finally:
                self.game, self.app, self.drafts = old_game, old_app, old_store

        changed = replace(STATE, worlds=tuple(
            replace(w, mp=w.mp + 11) if w.id == "B0" else w for w in STATE.worlds
        ))
        self.assertEqual(player_page(STATE), player_page(changed))

    def test_pas_de_saisie_sans_profil_et_pas_de_mecanique_nouvelle(self):
        closed = create_app(self.game)
        self.assertEqual(request(closed, path="/ordres")["status"], "404 Not Found")
        self.assertNotIn("/ordres", request(closed, "tour=3&monde=A0")["body"])
        self.assertEqual(self.command("ajouter", action=Action.FIRE.value, sujet="FA",
                                      cible="N")["status"], "404 Not Found")
        self.app = create_app(self.game, profile=replace(Profile(), chose=True), drafts=self.drafts)
        self.order(Action.MOVE, "FA", cible="N")
        self.command("apercu")
        self.assertIn("Profil hors de la tranche disponible", self.open()["body"])
        self.assertIn("Aperçu bloqué", self.open()["body"])


if __name__ == "__main__":
    unittest.main()
