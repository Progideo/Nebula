"""Recette du stockage des brouillons seuls, sans partie ni dépôt réel."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from urllib.parse import urlencode, urlsplit

from nebula.coloniser import Action, Order
from nebula.drafts import DraftRevisionConflict, DraftStorageError, DraftUnavailable
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_coloniser_n import VIEW_A, VIEW_B
from test_pilot_end_to_end import deposit_form, get_form
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_turns import H, TICK, TURN
from test_web import request


MOVE = Order("en-attente", VIEW_A.player, Action.MOVE, "FA", "N")


def change(store, draft, operation, account=ACCOUNT_A, view=VIEW_A, **values):
    return store.change(account, view, revision=draft.revision, token=draft.token, operation=operation, **values)


def post(app, path, fields, *, account=ACCOUNT_A):
    payload = urlencode(fields).encode("ascii")
    return request(app, path=path, account=account, method="POST", CONTENT_LENGTH=str(len(payload)),
                   CONTENT_TYPE="application/x-www-form-urlencoded", **{"wsgi.input": BytesIO(payload)})


class DurableDraftTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "brouillons.sqlite3"
        self.store = DurableDraftStore.create(self.path)

    def test_reopen_revision_order_ids_and_preview_invalidation(self):
        start = self.store.read(ACCOUNT_A, VIEW_A)
        self.assertEqual((start.revision, start.preview_revision, start.orders), (0, None, ()))
        one = change(self.store, start, "ajouter", order=MOVE)
        overview = change(self.store, one, "apercu")
        self.assertEqual((overview.revision, overview.preview_revision, overview.token), (1, 1, start.token))
        reopened = DurableDraftStore.reopen(self.path)
        self.assertEqual(reopened.read(ACCOUNT_A, VIEW_A), overview)
        order = replace(MOVE, target="X")
        edited = change(reopened, overview, "modifier", row="o001", order=order)
        self.assertEqual((edited.revision, edited.preview_revision, edited.orders),
                         (2, 1, (replace(order, id="o001"),)))
        removed = change(reopened, edited, "enlever", row="o001")
        self.assertEqual((removed.revision, removed.preview_revision, removed.orders), (3, 1, ()))
        new = change(reopened, removed, "ajouter", order=MOVE)
        self.assertEqual((new.revision, new.orders[0].id, new.token), (4, "o002", start.token))
        self.assertEqual(self.store.read(ACCOUNT_A, VIEW_A), new)
        with sqlite3.connect(self.path) as db:
            encoded = db.execute("SELECT orders FROM nebula_drafts").fetchone()[0]
        self.assertEqual(json.loads(encoded), [["o002", Action.MOVE.value, "FA", "N", None]])

    def test_keys_isolate_account_game_and_report_and_never_transfer_tokens(self):
        view_a = self.store.read(ACCOUNT_A, VIEW_A)
        a = change(self.store, view_a, "ajouter", order=MOVE)
        contexts = ((ACCOUNT_B, VIEW_B), (ACCOUNT_A, replace(VIEW_A, game="fictive-autre")),
                    (ACCOUNT_A, replace(VIEW_A, turn=VIEW_A.turn + 1)))
        tokens = {a.token}
        for account, view in contexts:
            with self.subTest(account=account, game=view.game, report=view.turn):
                blank = self.store.read(account, view)
                self.assertEqual((blank.revision, blank.orders), (0, ()))
                self.assertNotIn(blank.token, tokens)
                tokens.add(blank.token)
                with self.assertRaises(DraftUnavailable):
                    self.store.checked(account, view, token=a.token, revision=a.revision)
                with self.assertRaises(DraftUnavailable):
                    change(self.store, a, "apercu", account, view)
                self.assertEqual(self.store.read(account, view), blank)
        self.assertEqual(DurableDraftStore.reopen(self.path).read(ACCOUNT_A, VIEW_A), a)

    def test_concurrent_creation_and_edit_use_one_token_and_at_most_one_revision(self):
        other = DurableDraftStore.reopen(self.path)
        ready = Barrier(2, timeout=5)
        def read(store):
            ready.wait()
            return store.read(ACCOUNT_A, VIEW_A)

        with ThreadPoolExecutor(max_workers=2) as pool:
            inputs = tuple(pool.submit(read, store) for store in (self.store, other))
            first, second = (result.result(10) for result in inputs)
        self.assertEqual(first, second)

        checked = self.store.checked(ACCOUNT_A, VIEW_A, revision=0, token=first.token)
        ready = Barrier(2, timeout=5)
        def write(store, target):
            # Chacun a reçu une copie de la même révision avant la contention.
            ready.wait()
            try:
                return change(store, first, "ajouter", order=replace(MOVE, target=target))
            except DraftRevisionConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            writes = (pool.submit(write, self.store, "N"), pool.submit(write, other, "X"))
            results = [future.result(10) for future in writes]
        accepted = [draft for draft in results if draft is not None]
        self.assertEqual(len(accepted), 1)
        self.assertEqual((accepted[0].revision, accepted[0].orders[0].id), (1, "o001"))
        self.assertEqual(DurableDraftStore.reopen(self.path).read(ACCOUNT_A, VIEW_A), accepted[0])
        self.assertEqual((checked.revision, checked.orders), (0, ()))
        with self.assertRaises(DraftRevisionConflict):
            other.checked(ACCOUNT_A, VIEW_A, revision=0, token=first.token)

    def test_invalid_format_and_corrupt_orders_do_not_reset_the_draft(self):
        start = self.store.read(ACCOUNT_A, VIEW_A)
        change(self.store, start, "ajouter", order=MOVE)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE nebula_drafts SET orders = ?", (json.dumps([["o001", "action-inconnue", "FA", None, 1]]),))
        with self.assertRaises(DraftStorageError):
            self.store.read(ACCOUNT_A, VIEW_A)
        with self.assertRaises(DraftStorageError):
            self.store.checked(ACCOUNT_A, VIEW_A, revision=1, token=start.token)
        self.assertEqual(self.store.read(ACCOUNT_B, VIEW_B).orders, ())
        with sqlite3.connect(self.path) as db:
            self.assertIn("action-inconnue", db.execute("SELECT orders FROM nebula_drafts WHERE account = ?",
                                                      (ACCOUNT_A,)).fetchone()[0])
            db.execute("UPDATE nebula_draft_format SET version = 1234")
        with self.assertRaises(DraftStorageError):
            DurableDraftStore.reopen(self.path)

    def test_failed_write_does_not_consume_revision_or_order_id(self):
        draft = self.store.read(ACCOUNT_A, VIEW_A)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TRIGGER refuse_draft_edit BEFORE UPDATE ON nebula_drafts "
                       "BEGIN SELECT RAISE(ABORT, 'recette'); END")
        with self.assertRaises(DraftStorageError):
            change(self.store, draft, "ajouter", order=MOVE)
        reopened = DurableDraftStore.reopen(self.path)
        self.assertEqual(reopened.read(ACCOUNT_A, VIEW_A), draft)
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TRIGGER refuse_draft_edit")
        retry = change(reopened, draft, "ajouter", order=MOVE)
        self.assertEqual((retry.revision, retry.orders[0].id, retry.token), (1, "o001", draft.token))

    def test_wsgi_existing_deposit_and_receipt_remain_separate_across_reopen(self):
        clock = lambda: H - TICK
        reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        game_path = self.path.with_name("partie.sqlite3")
        with DurableGame.create(game_path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                first_turn=(STATE, H)) as game:
            app = create_app(game, drafts=self.store, enable_submissions=True, clock=clock)
            page = request(app, "monde=A0", path="/ordres")
            fields, _ = get_form(page["body"], operation="ajouter", action=Action.MOVE.value)
            original = post(app, "/ordres", dict(fields, cible="N"))
            self.assertEqual(original["status"], "303 See Other")
            page = request(app, path="/ordres")
            preview, _ = get_form(page["body"], operation="apercu")
            self.assertEqual(post(app, "/ordres", preview)["status"], "303 See Other")
            deposit, _ = deposit_form(app, ACCOUNT_A)
            self.assertIsNone(game.receipt(ACCOUNT_A, TURN))
            self.assertIsNone(game.receipt(ACCOUNT_B, TURN))

        with DurableGame.reopen(game_path, clock=clock) as game:
            store = DurableDraftStore.reopen(self.path)
            app = create_app(game, drafts=store, enable_submissions=True, clock=clock)
            page = request(app, path="/ordres")
            self.assertIn("Déplacer FA de A0 vers N", page["body"])
            self.assertIn("Rapport 03 · révision 1", page["body"])
            self.assertNotIn("Déplacer FA de A0 vers N", request(app, path="/ordres", account=ACCOUNT_B)["body"])
            refused = post(app, "/depot", deposit, account=ACCOUNT_B)
            self.assertEqual(refused["status"], "404 Not Found")
            self.assertIsNone(game.receipt(ACCOUNT_B, TURN))
            deposit, _ = deposit_form(app, ACCOUNT_A)
            accepted = post(app, "/depot", deposit)
            self.assertEqual(accepted["status"], "303 See Other")
            anchor = urlsplit(accepted["headers"]["Location"])
            self.assertEqual((anchor.path, anchor.fragment), ("/depot", "recu"))
            self.assertIn("<dt>Nombre d’ordres</dt><dd>1</dd>", request(app, anchor.query, path=anchor.path)["body"])
            original_receipt = game.receipt(ACCOUNT_A, TURN)
            editor = DurableDraftStore.reopen(self.path)
            change(editor, editor.read(ACCOUNT_A, VIEW_A), "modifier", row="o001", order=replace(MOVE, target="X"))
            stale = post(app, "/depot", deposit)
            self.assertEqual(stale["status"], "409 Conflict")
            self.assertIn("Le brouillon a changé", stale["body"])
            self.assertIn("Aperçu périmé", request(app, path="/ordres")["body"])
            self.assertEqual(game.receipt(ACCOUNT_A, TURN), original_receipt)
            with sqlite3.connect(self.path) as db:
                db.execute("UPDATE nebula_drafts SET orders = 'corrompu' WHERE account = ?", (ACCOUNT_A,))
            self.assertEqual(post(app, "/depot", deposit)["status"], "503 Service Unavailable")
            self.assertEqual(request(app, path="/ordres")["status"], "503 Service Unavailable")
            self.assertEqual(request(app, path="/rapport")["status"], "200 OK")
            self.assertEqual(game.receipt(ACCOUNT_A, TURN), original_receipt)
