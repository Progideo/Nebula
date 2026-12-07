from dataclasses import replace
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from nebula.enrollment import DurableEnrollment, EnrollmentStorageError
from nebula.galaxy import GalaxySpec
from nebula.preparation import DurablePreparation, InvalidPreparation, PreparationConflict, StartingSelection
from nebula.publication import PlayerAccessDenied
from nebula.start_setup import Resources, StartSettings
from nebula.turns import Mode
from nebula.web import create_app
from test_enrollment_web import A, B, CHOICES, CONFIG, call


ADMIN, REFEREE = "compte-prive-administrateur", "compte-prive-arbitre"
SPEC = GalaxySpec(10, 1, 10, 2, density=0)
SETTINGS = StartSettings(CONFIG.game, Resources(8, 12, 3, 5, 1), Resources(0, 12, 0, 0, 0),
                         rules=CONFIG.rules, duration_min=10, duration_max=30)


def request(app, method="GET", *, account=ADMIN, fields=None, path="/preparation", **kwargs):
    return call(app, method, path=path, account=account, fields=fields, **kwargs)


def form(page, operation):
    active = next(fragment for fragment in re.findall(r"<form .*?</form>", page, flags=re.DOTALL)
                  if f'name="operation" value="{operation}"' in fragment)
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', active))


class PreparationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "partie.sqlite3"
        self.enrollment = DurableEnrollment.create(self.path, CONFIG, (A, B))
        self.b_choices = tuple(replace(choice, pseudonym="B" + choice.pseudonym, final_turn=13) for choice in CHOICES)
        self.enrollment.save(A, CHOICES, expected_revision=0)
        self.enrollment.save(B, self.b_choices, expected_revision=0)
        self.setup = DurablePreparation.create(self.enrollment, SETTINGS, administrators=(ADMIN,), referee=REFEREE)
        self.app = create_app(enrollment=self.enrollment, preparation=self.setup)

    def prepare_map(self):
        self.setup.generate(ADMIN, SPEC, 1229, expected_revision=0)
        view = self.setup.read(ADMIN)
        self.setup.verify(ADMIN, expected_revision=view.revision)
        return self.setup.read(REFEREE)

    def validate(self):
        view = self.prepare_map()
        choices = tuple(StartingSelection(1, world) for world in view.draft.starts)
        self.setup.validate(REFEREE, choices, expected_revision=view.revision, enrollment_ref=view.enrollment_ref)
        return self.setup.read(REFEREE)

    def test_visibility_and_admin_generates_and_checks_only(self):
        page = request(self.app)[2]
        self.assertIn("Nebula", page)
        self.assertIn("Préparer la partie", page)
        self.assertNotIn("Geler la configuration", page)
        self.assertNotIn("Aster", page)
        self.assertNotIn(ADMIN, page)
        self.assertNotIn("Dernier tour calculé", page)
        unauth = request(self.app, account=A)
        self.assertEqual(request(self.app, account=None), unauth)
        self.assertTrue(unauth[0].startswith("404"))
        initial = form(page, "generer")
        params = {**initial, "largeur": "10", "hauteur": "1", "mondes": "10", "departs": "2",
                  "trous": "0", "densite": "0", "graine": "1229"}
        status, headers, _ = request(self.app, "POST", fields=params, mount="/pilote prive")
        self.assertTrue(status.startswith("303"))
        self.assertEqual(headers["Location"], "/pilote%20prive/preparation")
        admin_page = request(self.app)[2]
        self.assertIn("Vérifier la carte", admin_page)
        self.assertIn("Voir les ressources de départ", admin_page)
        self.assertNotIn("Comparer les couronnes", admin_page)
        self.assertNotIn("Valider les affectations", admin_page)
        checks = form(admin_page, "verifier")
        self.assertTrue(request(self.app, "POST", fields=checks)[0].startswith("303"))
        ref_page = request(self.app, account=REFEREE)[2]
        self.assertIn("Valider les affectations", ref_page)
        self.assertNotIn("Geler la configuration", ref_page)
        self.assertNotIn("Recréer la carte", ref_page)
        self.assertIn("Aster", ref_page)
        self.assertIn("Comparer les couronnes C1 à C4", ref_page)
        self.assertIn("Comparer les couronnes C1 à C4", request(self.app)[2])
        for account in (A, B, ADMIN, REFEREE):
            self.assertNotIn(account, ref_page)

    def test_invalid_retouche_resets_checks_and_blocks_validation(self):
        view = self.prepare_map()
        first, second = view.draft.starts
        self.setup.retouch(ADMIN, first, second, add=True, expected_revision=view.revision)
        current = self.setup.read(REFEREE)
        self.assertFalse(current.checked)
        self.assertEqual(current.crowns, ())
        self.setup.verify(ADMIN, expected_revision=current.revision)
        after = self.setup.read(REFEREE)
        self.assertEqual(after.problem, "departs_trop_proches")
        with self.assertRaises(PreparationConflict):
            self.setup.validate(REFEREE, (StartingSelection(1, first), StartingSelection(1, second)),
                                expected_revision=after.revision, enrollment_ref=after.enrollment_ref)
        self.assertFalse(self.enrollment.read(A).sealed)

    def test_only_arbitre_validates_seals_correct_revision_and_dossier_stays_private(self):
        ready = self.prepare_map()
        choices = tuple(StartingSelection(1, world) for world in ready.draft.starts)
        with self.assertRaises(PlayerAccessDenied):
            self.setup.validate(ADMIN, choices, expected_revision=ready.revision, enrollment_ref=ready.enrollment_ref)
        with self.assertRaises(PlayerAccessDenied):
            self.setup.generate(REFEREE, SPEC, 1229, expected_revision=ready.revision)

        page = request(self.app, account=REFEREE)[2]
        pick = form(page, "valider")
        pick.update({f"choix{i}": "1" for i in range(1, 3)})
        pick.update({f"depart{i}": world for i, world in enumerate(ready.draft.starts, 1)})
        self.assertTrue(request(self.app, "POST", account=REFEREE, fields=pick)[0].startswith("303"))
        reviewed = request(self.app, account=REFEREE)[2]
        self.assertIn("Affectations validées", reviewed)
        self.assertIn(f"Aster · préférence 1 · départ {ready.draft.starts[0]}", reviewed)
        freezed = form(reviewed, "geler")
        self.assertTrue(request(self.app, "HEAD", account=REFEREE)[0].startswith("200"))
        self.assertFalse(self.enrollment.read(A).sealed)
        self.assertTrue(request(self.app, "POST", account=ADMIN, fields=freezed)[0].startswith("404"))
        self.assertTrue(request(self.app, "POST", account=REFEREE, fields=freezed)[0].startswith("303"))

        same_enrollment = DurableEnrollment.reopen(self.path)
        reopened = DurablePreparation.reopen(same_enrollment)
        self.assertTrue(same_enrollment.read(A).sealed)
        self.assertTrue(reopened.read(ADMIN).sealed)
        self.assertIsNone(reopened.read(ADMIN).final_turn)
        self.assertEqual(reopened.frozen_dossier(REFEREE).final_turn, 13)
        self.assertEqual(reopened.read(REFEREE).final_turn, 13)
        self.assertEqual(ready.crowns, reopened.frozen_dossier(REFEREE).crowns())
        self.assertEqual(ready.crowns, reopened.read(ADMIN).crowns)
        self.assertTrue(all([c.jumps for c in values] == [1, 2, 3, 4]
                            for _, values in ready.crowns))
        self.assertTrue(all(c.worlds == 1 and c.industries == c.mining_capacity == 0
                            for _, values in ready.crowns for c in values))
        self.assertNotIn("aucun tour ouvert", request(self.app, account=REFEREE)[2])
        for outsider in (A, ADMIN):
            with self.assertRaises(PlayerAccessDenied):
                reopened.frozen_dossier(outsider)
        self.assertTrue(request(self.app, account=A, path="/rapport")[0].startswith("404"))
        self.assertNotIn("Dernier tour calculé", request(self.app, account=A, path="/inscription")[2])

    def test_collision_between_selected_names_or_with_private_identity_does_not_lock(self):
        view = self.prepare_map()
        first, second = view.draft.starts
        selections = (StartingSelection(1, first), StartingSelection(1, second))
        for revision, pseudonym in ((1, CHOICES[0].pseudonym), (2, ADMIN.swapcase())):
            amended = (replace(self.b_choices[0], pseudonym=pseudonym), *self.b_choices[1:])
            self.enrollment.save(B, amended, expected_revision=revision)
            view = self.setup.read(REFEREE)
            with self.assertRaisesRegex(InvalidPreparation, "affectations_incoherentes"):
                self.setup.validate(REFEREE, selections, expected_revision=view.revision,
                                    enrollment_ref=view.enrollment_ref)
            self.assertFalse(self.enrollment.read(A).sealed)
            self.assertFalse(self.setup.read(REFEREE).validated)

    def test_revisions_and_enrollment_snapshot_cannot_be_replayed_after_edits(self):
        validated = self.validate()
        self.enrollment.save(B, self.b_choices[::-1], expected_revision=1)
        self.assertFalse(self.setup.read(REFEREE).validated)
        with self.assertRaises(PreparationConflict):
            self.setup.freeze(REFEREE, expected_revision=validated.revision,
                              enrollment_ref=validated.enrollment_ref)
        self.assertFalse(self.enrollment.read(A).sealed)
        old = self.setup.read(ADMIN)
        self.setup.generate(ADMIN, SPEC, 1229, expected_revision=old.revision)
        with self.assertRaises(PreparationConflict):
            self.setup.verify(ADMIN, expected_revision=old.revision)

    def test_no_partial_lock_when_persistence_of_frozen_dossier_fails(self):
        validated = self.validate()
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER simulated_failure BEFORE UPDATE ON preparation
                        WHEN NEW.final_turn IS NOT NULL BEGIN SELECT RAISE(ABORT, 'faux incident'); END""")
        with self.assertRaises(EnrollmentStorageError):
            self.setup.freeze(REFEREE, expected_revision=validated.revision,
                              enrollment_ref=validated.enrollment_ref)
        self.assertFalse(self.enrollment.read(A).sealed)
        self.assertFalse(self.setup.read(REFEREE).sealed)
        self.assertTrue(self.setup.read(REFEREE).validated)

    def test_automated_modes_allow_one_private_setup_without_referee(self):
        for mode in (Mode.AUTOMATED, Mode.AUTOMATED_ONR):
            with self.subTest(mode=mode):
                config = replace(CONFIG, game="test-autre", mode=mode)
                store = DurableEnrollment.create(self.path.with_name(mode.value + ".sqlite3"), config, (A, B))
                store.save(A, CHOICES, expected_revision=0)
                store.save(B, self.b_choices, expected_revision=0)
                settings = replace(SETTINGS, game=config.game, mode=config.mode)
                setup = DurablePreparation.create(store, settings, administrators=(ADMIN,))
                app = create_app(preparation=setup, enrollment=store)
                initial = request(app)[2]
                self.assertEqual("Validation administrateur si ONR" in initial, mode is Mode.AUTOMATED_ONR)
                self.assertNotIn("Geler la configuration", initial)
                with self.assertRaises(PreparationConflict):
                    setup.freeze(ADMIN, expected_revision=0, enrollment_ref="imite")
                self.assertTrue(request(app, account=REFEREE)[0].startswith("404"))
                setup.generate(ADMIN, SPEC, 1229, expected_revision=0)
                setup.verify(ADMIN, expected_revision=1)
                page = request(app)[2]
                self.assertIn("Vérifier la carte", page)
                self.assertIn("Valider les affectations", page)
                picks = form(page, "valider")
                starts = setup.read(ADMIN).draft.starts
                picks.update({f"choix{i}": "1" for i in range(1, 3)})
                picks.update({f"depart{i}": world for i, world in enumerate(starts, 1)})
                self.assertTrue(request(app, "POST", account=A, fields=picks)[0].startswith("404"))
                self.assertTrue(request(app, "POST", fields=picks)[0].startswith("303"))
                self.assertTrue(request(app, "POST", fields=form(request(app)[2], "geler"))[0].startswith("303"))
                self.assertTrue(store.read(A).sealed)
                self.assertEqual(setup.frozen_dossier(ADMIN).settings.mode, mode)
                self.assertEqual(setup.read(ADMIN).final_turn, 13)
                self.assertTrue(request(app, account=A, path="/rapport")[0].startswith("404"))
                self.assertNotIn("Dernier tour calculé", request(app, account=A, path="/inscription")[2])


if __name__ == "__main__":
    unittest.main()
