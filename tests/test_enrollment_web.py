from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from urllib.parse import urlencode

from nebula.enrollment import DurableEnrollment, EnrollmentConfig, EnrollmentConflict, InvalidEnrollment
from nebula.publication import PlayerAccessDenied
from nebula.start_setup import EntryChoice
from nebula.turns import Mode
from nebula.web import create_app


A, B, C = ("compte-secret-A", "compte-secret-B", "compte-secret-C")
CONFIG = EnrollmentConfig("partie-privee-sans-annuaire", "classique-2002/1.0", Mode.REFEREED, 7, 10, 30)
CHOICES = (EntryChoice("empereur", "Aster", 12), EntryChoice("explorateur", "Altaïr", 14),
           EntryChoice("antiquaire", "Ambre", 11))


def call(app, method="GET", *, account=A, path="/inscription", query="", fields=None, mount="", other=None):
    payload = b"" if fields is None else urlencode(fields, doseq=True).encode()
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query, "SCRIPT_NAME": mount,
           "CONTENT_TYPE": "application/x-www-form-urlencoded", "CONTENT_LENGTH": str(len(payload)),
           "wsgi.input": BytesIO(payload)}
    if account is not None:
        env["REMOTE_USER"] = account
    if other:
        env.update(other)
    response = []
    body = b"".join(app(env, lambda status, headers: response.extend((status, dict(headers))))).decode()
    return response[0], response[1], body


def form(page, choices=CHOICES):
    fields = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', page))
    for rank, choice in enumerate(choices, 1):
        fields[f"classe{rank}"] = choice.role
        fields[f"pseudonyme{rank}"] = choice.pseudonym
        fields[f"duree{rank}"] = str(choice.final_turn)
    return fields


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "enrollment.sqlite3"
        self.store = DurableEnrollment.create(self.file, CONFIG, (A, B))
        self.app = create_app(enrollment=self.store)

    def test_form_exposes_config_and_exactly_three_ordered_preferences(self):
        status, headers, page = call(self.app, mount="/jeu test")
        self.assertTrue(status.startswith("200"))
        self.assertIn("Nebula", page)
        self.assertIn("Mode arbitré", page)
        self.assertIn("7 jours par tour", page)
        self.assertIn("10–30 tours", page)
        self.assertIn("classique-2002/1.0", page)
        self.assertIn("ONR", page)
        self.assertEqual(len(re.findall(r"<fieldset>", page)), 3)
        self.assertLess(page.index("Préférence 1"), page.index("Préférence 2"))
        self.assertLess(page.index("Préférence 2"), page.index("Préférence 3"))
        self.assertIn('action="/jeu%20test/inscription"', page)
        self.assertIn("form-action 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["Cache-Control"], "private, no-store")
        for hidden in (A, B, C, CONFIG.game, "pseudonyme de votre compte"):
            self.assertNotIn(hidden, page)
        status, _, body = call(self.app, "HEAD")
        self.assertTrue(status.startswith("200"))
        self.assertEqual(body, "")
        self.assertIsNone(self.store.read(A).latest)

    def test_form_and_storage_agree_on_maximum_duration(self):
        limit = (1 << 63) - 1
        config = replace(CONFIG, duration_max=limit)
        store = DurableEnrollment.create(self.file.with_name("bound.sqlite"), config, (A, B))
        app = create_app(enrollment=store)
        page = call(app)[2]
        self.assertIn(f'max="{limit}"', page)
        choices = (replace(CHOICES[0], final_turn=limit), *CHOICES[1:])
        self.assertTrue(call(app, "POST", fields=form(page, choices))[0].startswith("303"))
        self.assertEqual(store.read(A).latest.choices, choices)
        page = call(app)[2]
        self.assertTrue(call(app, "POST", fields=form(page, (replace(choices[0], final_turn=limit + 1),
                                                            *CHOICES[1:])))[0].startswith("400"))
        self.assertEqual(store.read(A).latest.choices, choices)

    def test_save_reopens_and_retains_order_without_reflecting_other_choices(self):
        opening = call(self.app)[2]
        b_page = call(self.app, account=B)[2]
        custom = (replace(CHOICES[0], pseudonym='Étoile "X" <br>'), *CHOICES[1:])
        status, headers, _ = call(self.app, "POST", fields=form(opening, custom), mount="/jeu test")
        self.assertTrue(status.startswith("303"))
        self.assertEqual(headers["Location"], "/jeu%20test/inscription")
        reopened = DurableEnrollment.reopen(self.file)
        self.assertEqual(reopened.read(A).latest.choices, custom)
        self.assertEqual(reopened.read(A).latest.revision, 1)
        replacement_app = create_app(enrollment=reopened)
        page = call(replacement_app)[2]
        self.assertIn("Dernier enregistrement", page)
        self.assertIn("Étoile &quot;X&quot; &lt;br&gt;", page)
        self.assertNotIn('Étoile "X" <br>', page)
        self.assertIn("Altaïr", page)
        self.assertEqual(call(self.app, account=B)[2], b_page)
        # A second authenticated account can propose the same name without learning it was used.
        self.assertTrue(call(self.app, "POST", account=B, fields=form(b_page, custom))[0].startswith("303"))
        self.assertEqual(call(replacement_app)[2], page)

    def test_unlisted_no_session_and_identity_fields_never_select_an_account(self):
        denied = call(self.app, account=C)
        self.assertTrue(denied[0].startswith("404"))
        self.assertEqual(call(self.app, account=None, other={"HTTP_REMOTE_USER": A}), denied)
        self.assertEqual(call(self.app, query=f"compte={B}"), denied)
        self.assertEqual(call(self.app, path=f"/inscription/{B}"), denied)
        first = form(call(self.app)[2])
        self.assertEqual(call(self.app, "POST", account=B, fields=first), denied)
        self.assertEqual(call(self.app, "POST", fields={**first, "compte": B}), denied)
        self.assertIsNone(self.store.read(A).latest)
        self.assertIsNone(self.store.read(B).latest)
        with self.assertRaises(PlayerAccessDenied):
            self.store.read(C)

    def test_invalid_edits_and_stale_forms_preserve_last_accepted_revision(self):
        f1 = form(call(self.app)[2])
        self.assertTrue(call(self.app, "POST", fields=f1)[0].startswith("303"))
        self.assertTrue(call(self.app, "POST", fields=f1)[0].startswith("409"))
        f2 = form(call(self.app)[2])
        invalid = {**f2, "duree1": "31", "pseudonyme1": "proposition_non_enregistree"}
        status, _, body = call(self.app, "POST", fields=invalid)
        self.assertTrue(status.startswith("400"))
        self.assertNotIn("proposition_non_enregistree", body)
        self.assertIn("Aster", body)
        del f2["duree3"]
        self.assertTrue(call(self.app, "POST", fields=f2)[0].startswith("404"))
        with self.assertRaises(InvalidEnrollment):
            self.store.save(A, CHOICES[:2], expected_revision=1)
        self.assertEqual(self.store.read(A).latest.choices, CHOICES)
        self.assertEqual(self.store.read(A).latest.revision, 1)

    def test_only_exact_private_snapshot_can_lock_across_connections(self):
        before = self.store.private_snapshot()
        f1 = form(call(self.app)[2])
        other = DurableEnrollment.reopen(self.file)
        other.save(A, CHOICES, expected_revision=0)
        with self.assertRaises(EnrollmentConflict):
            self.store.seal(before)
        current = self.store.private_snapshot()
        self.assertEqual(current.config, CONFIG)
        self.assertEqual(current.entries, ((A, other.read(A).latest),))
        other.seal(current)
        self.store.seal(current)  # Reprise idempotente sur ce même enregistrement.
        page = call(self.app)[2]
        self.assertIn("Inscriptions verrouillées", page)
        self.assertIn("Aster", page)
        self.assertNotIn("<form", page)
        self.assertTrue(call(self.app, "POST", fields=f1)[0].startswith("409"))
        self.assertIsNone(other.read(B).latest)
        self.assertEqual(self.store.private_snapshot(), current)

    def test_competing_writes_to_same_revision_cannot_overwrite_the_winner(self):
        barrier = Barrier(2)

        def submit(name):
            store = DurableEnrollment.reopen(self.file)
            choices = (replace(CHOICES[0], pseudonym=name), *CHOICES[1:])
            barrier.wait(timeout=3)
            try:
                return store.save(A, choices, expected_revision=0)
            except EnrollmentConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(submit, ("Aurore", "Nova")))
        winners = tuple(result for result in results if result is not None)
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.store.read(A).latest, winners[0])
        self.assertEqual(winners[0].revision, 1)
        self.assertIsNone(self.store.read(B).latest)

    def test_post_never_affects_other_routes_or_repeated_parameters(self):
        body = call(self.app)[2]
        fields = form(body)
        self.assertTrue(call(self.app, "POST", fields={**fields, "duree1": [12, 19]})[0].startswith("404"))
        self.assertTrue(call(self.app, "POST", fields=fields, other={"CONTENT_TYPE": "text/plain"})[0].startswith("404"))
        self.assertTrue(call(self.app, "DELETE")[0].startswith("405"))
        self.assertTrue(call(self.app, path="/rapport")[0].startswith("404"))
        self.assertTrue(call(self.app, "POST", path="/", fields=fields)[0].startswith("405"))
        self.assertIsNone(self.store.read(A).latest)


if __name__ == "__main__":
    unittest.main()
