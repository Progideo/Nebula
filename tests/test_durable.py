"""Reprise de T12/T14 et V09 dans des connexions réellement refermées."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, nullcontext
from dataclasses import replace
from datetime import timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import sleep
import unittest
from unittest.mock import patch

from nebula.coloniser import resolve_turn
from nebula.durable import DurableGame, DurabilityError
from nebula.knowledge import project_report
from nebula.publication import PlayerAccessDenied, PublicationError, PublishedReport
from nebula.turns import AuthorizationDenied, Mode, Role, TurnFlowError
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, MEMBERS, STATE, VIEW_C
from test_turns import ADMIN, A_MOVE, A_ORDERS, B_ORDERS, H, REFEREE, TICK, TURN


PLAN = {key: (10, value) for key, value in DRAWS.items()}
ROOT = Path(__file__).resolve().parents[1]


class RepriseDurable(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "game.sqlite3"
        self.now = H - TICK
        self.reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))

    def create(self, mode=Mode.REFEREED):
        game = DurableGame.create(self.path, MEMBERS, self.reports, clock=lambda: self.now,
                                  mode=mode, administrators=(ADMIN,), referee=REFEREE)
        game.open(STATE, H)
        return game

    def reopen(self):
        return DurableGame.reopen(self.path, clock=lambda: self.now)

    def test_panne_sqlite_initiale_ne_reserve_pas_le_nom_final(self):
        connect = sqlite3.connect

        def refuse_point(*args, **kwargs):
            connection = connect(*args, **kwargs)
            connection.set_authorizer(lambda event, table, *_: sqlite3.SQLITE_DENY
                                      if event == sqlite3.SQLITE_INSERT and table == "nebula_checkpoint"
                                      else sqlite3.SQLITE_OK)
            return connection

        with patch("nebula.durable.sqlite3.connect", side_effect=refuse_point):
            with self.assertRaisesRegex(DurabilityError, "ecriture_impossible"):
                self.create()
        self.assertFalse(self.path.exists())
        self.assertEqual(tuple(self.path.parent.iterdir()), ())
        with self.create() as game:
            self.assertEqual(game.report(ACCOUNT_A), self.reports[0])

    def test_premier_point_deja_commite_avant_apparition_et_jamais_ecrase(self):
        materializations = []

        def inspect_then_install(staged, destination):
            self.assertTrue(staged.is_file())
            self.assertFalse(destination.exists())
            with closing(sqlite3.connect(staged.as_uri() + "?mode=ro", uri=True)) as db:
                version, payload, digest = db.execute("SELECT version,payload,digest FROM nebula_checkpoint").fetchone()
            self.assertEqual(version, 1)
            self.assertEqual(sha256(payload.encode("utf-8")).hexdigest(), digest)
            materializations.append(destination)
            os.link(staged, destination)

        with patch("nebula.durable.link", side_effect=inspect_then_install):
            with self.create() as game:
                first = game.submit(ACCOUNT_A, TURN, ())
        self.assertEqual(materializations, [self.path])
        with self.assertRaisesRegex(DurabilityError, "stockage_existant"):
            self.create()
        self.assertEqual(tuple(self.path.parent.iterdir()), (self.path,))
        with self.reopen() as game:
            self.assertEqual(game.receipt(ACCOUNT_A, TURN), first.receipt)

    def test_sauvegarde_avant_publication_restauree_sans_recalcul_ni_divulgation(self):
        frozen = self.prepare()
        backup = self.path.with_name("sauvegarde.sqlite3")
        restored = self.path.with_name("restauree.sqlite3")
        with self.reopen() as game:
            game.resolve(TURN)
            a_receipt = game.receipt(ACCOUNT_A, TURN)
            game.backup_to(backup)
            game.publish(TURN)
            published = tuple(game.report(account, TURN) for account in MEMBERS)
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.path.unlink()
        with patch.object(DurableGame, "reopen", side_effect=AssertionError("ouverture séparée")):
            DurableGame.restore_copy(backup, restored, clock=lambda: self.now)
        with patch("nebula.publication.resolve_turn", side_effect=AssertionError("aucun recalcul")):
            with DurableGame.reopen(restored, clock=lambda: self.now) as game:
                self.assert_previous_reports(game)
                self.assertEqual(game.close(TURN), frozen)
                self.assertEqual(game.receipt(ACCOUNT_A, TURN), a_receipt)
                self.assertIsNone(game.receipt(ACCOUNT_C, TURN))
                game.resolve(TURN)
                game.publish(TURN)
                self.assertEqual(tuple(game.report(account, TURN) for account in MEMBERS), published)
                with patch("nebula.publication.project_report", side_effect=AssertionError("aucune reprojection")):
                    game.publish(TURN)
        with DurableGame.reopen(backup, clock=lambda: self.now) as saved:
            self.assert_previous_reports(saved)

    def test_une_seule_relecture_entiere_a_la_fois(self):
        """NBL-D434 : envois et relectures passent l'un après l'autre dans le processus, et n'en gardent que l'empreinte."""
        self.create().close_connection()
        original, inside, most = DurableGame._fetch, [], []

        def fetch(instance):
            inside.append(1)
            most.append(len(inside))
            sleep(.02)
            try:
                return original(instance)
            finally:
                inside.pop()

        def work(rank):
            with DurableGame._connect(self.path, lambda: self.now) as game:
                if rank % 2:
                    return game.submit(ACCOUNT_A, TURN, ()).receipt.revision
                return game._state()[2] is not None

        with patch.object(DurableGame, "_fetch", fetch), ThreadPoolExecutor(8) as pool:
            found = list(pool.map(work, range(8)))
        self.assertTrue(all(found))
        self.assertEqual(max(most), 1)

    def test_sauvegarde_du_commit_avant_validation_d_une_ecriture_concurrente(self):
        backup = self.path.with_name("pendant-depot.sqlite3")
        original = DurableGame._write_row
        with self.create() as game, self.reopen() as writer:
            def snapshot_after_uncommitted_write(instance, payload):
                original(instance, payload)
                game.backup_to(backup)

            with patch.object(DurableGame, "_write_row", snapshot_after_uncommitted_write):
                accepted = writer.submit(ACCOUNT_A, TURN, ()).receipt
            self.assertEqual(game.receipt(ACCOUNT_A, TURN), accepted)
        with DurableGame.reopen(backup, clock=lambda: self.now) as saved:
            self.assertIsNone(saved.receipt(ACCOUNT_A, TURN))

    def test_copie_corrompue_et_panne_d_installation_ne_creent_pas_de_fichier(self):
        backup = self.path.with_name("copie.sqlite3")
        restored = self.path.with_name("restauree.sqlite3")
        with self.create() as game:
            with patch("nebula.durable.link", side_effect=OSError("panne")):
                with self.assertRaisesRegex(DurabilityError, "stockage_indisponible"):
                    game.backup_to(backup)
            self.assertEqual(tuple(self.path.parent.iterdir()), (self.path,))
            game.backup_to(backup)
            before = backup.read_bytes()
            with self.assertRaisesRegex(DurabilityError, "stockage_existant"):
                game.backup_to(backup)
            self.assertEqual(backup.read_bytes(), before)
        with closing(sqlite3.connect(backup)) as corrupted, corrupted:
            corrupted.execute("UPDATE nebula_checkpoint SET digest = 'corrompu'")
        with self.assertRaisesRegex(DurabilityError, "etat_corrompu"):
            DurableGame.restore_copy(backup, restored, clock=lambda: self.now)
        self.assertFalse(restored.exists())
        self.assertCountEqual(self.path.parent.iterdir(), (self.path, backup))

    def prepare(self, mode=Mode.REFEREED):
        with self.create(mode) as game:
            game.submit(ACCOUNT_A, TURN, A_ORDERS)
            game.submit(ACCOUNT_B, TURN, B_ORDERS)
            self.now = H
            freeze = game.close(TURN)
            if mode is Mode.REFEREED:
                game.authorize(REFEREE, freeze.reference, "Décision de recette")
            game.prepare_draws(TURN, PLAN)
            return freeze

    def assert_previous_reports(self, game):
        for account, expected in zip(MEMBERS, self.reports):
            self.assertEqual(game.report(account), expected)
            with self.assertRaises(PlayerAccessDenied):
                game.report(account, TURN)
        for pair in ((ACCOUNT_A, ("B",)), (ACCOUNT_B, ("A",))):
            with self.assertRaises(PlayerAccessDenied):
                game.authorize_exchange(*pair)

    def test_depot_retrouve_par_un_autre_processus(self):
        with self.create() as game:
            first = game.submit(ACCOUNT_A, TURN, (A_MOVE,)).receipt
            game.submit(ACCOUNT_B, TURN, ())
        self.assertEqual((first.revision, first.registered_at, first.order_count), (1, H - TICK, 1))
        code = """
import sys
from nebula.durable import DurableGame
from nebula.turns import TurnFlowError
from test_publication import ACCOUNT_A, ACCOUNT_B
from test_turns import A_ORDERS, H, TICK, TURN

now = H - TICK
with DurableGame.reopen(sys.argv[1], clock=lambda: now) as game:
    first = game.receipt(ACCOUNT_A, TURN)
    assert (first.revision, first.registered_at, first.order_count) == (1, H - TICK, 1)
    assert game.receipt(ACCOUNT_B, TURN).order_count == 0
    second = game.submit(ACCOUNT_A, TURN, A_ORDERS).receipt
    assert (second.revision, second.registered_at, second.order_count) == (2, H - TICK, 3)
    now = H
    try:
        game.submit(ACCOUNT_A, TURN, ())
    except TurnFlowError as error:
        assert error.args == ("depot_tardif",)
    else:
        raise AssertionError("un dépôt à l'échéance doit être refusé")
"""
        self.run_other_process(code)
        with self.reopen() as game:
            self.assertEqual(game.receipt(ACCOUNT_A, TURN).revision, 2)

    def run_other_process(self, code, *args, expected_code=0):
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (ROOT / "src", ROOT / "tests")))}
        process = subprocess.run((sys.executable, "-c", code, str(self.path), *args), env=env,
                                 capture_output=True, text=True, timeout=15)
        self.assertEqual(process.returncode, expected_code, process.stderr)

    def test_recul_apres_refus_tardif_et_restart_ne_rouvre_pas_les_depots(self):
        with self.create() as game:
            receipt = game.submit(ACCOUNT_A, TURN, A_ORDERS).receipt
            self.now = H
            with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                game.submit(ACCOUNT_B, TURN, ())
        self.now = H - TICK
        with self.reopen() as game:
            with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                game.submit(ACCOUNT_A, TURN, ())
            freeze = game.close(TURN)
            self.assertEqual((freeze.closed_at, freeze.onr), (H, ("B", "C")))
            self.assertEqual(freeze.accepted[0].receipt, receipt)
        with self.reopen() as game:
            self.assertEqual(game.close(TURN), freeze)

    def test_gel_autorisation_et_plan_exacts_apres_fermeture(self):
        with self.create() as game:
            game.submit(ACCOUNT_A, TURN, A_ORDERS)
            game.submit(ACCOUNT_B, TURN, B_ORDERS)
            self.now = H
            freeze = game.close(TURN)
            game.prepare_draws(TURN, PLAN)
        with self.reopen() as game:
            self.assertEqual(game.close(TURN), freeze)
            for actor, reference in (
                (ADMIN, freeze.reference), ("autre arbitre", freeze.reference),
                (REFEREE, replace(freeze.reference, digest="autre lot")),
            ):
                with self.assertRaises(AuthorizationDenied):
                    game.authorize(actor, reference, "Autre autorisation")
            with self.assertRaisesRegex(TurnFlowError, "autorisation_requise"):
                game.resolve(TURN)
            with self.assertRaisesRegex(DurabilityError, "plan_de_tirages_deja_fixe"):
                game.prepare_draws(TURN, {key: (bound, value + 1) for key, (bound, value) in PLAN.items()})
            grant = game.authorize(REFEREE, freeze.reference, "Décision de recette")
            self.assertEqual((grant.role, grant.reference), (Role.REFEREE, freeze.reference))
        with self.reopen() as game:
            self.assertEqual(game.authorize(REFEREE, freeze.reference, "Répétition"), grant)
            game.prepare_draws(TURN, PLAN)
            game.resolve(TURN)

    def test_panne_avant_commit_du_depot_ne_renvoie_pas_de_recu(self):
        save = DurableGame._write_row

        def fail_after_sql(game, payload):
            save(game, payload)
            raise RuntimeError("avant commit")

        with self.create() as game:
            previous = game.submit(ACCOUNT_A, TURN, (A_MOVE,)).receipt
            with patch.object(DurableGame, "_write_row", fail_after_sql):
                with self.assertRaisesRegex(RuntimeError, "avant commit"):
                    game.submit(ACCOUNT_A, TURN, A_ORDERS)
        with self.reopen() as game:
            self.assertEqual(game.receipt(ACCOUNT_A, TURN), previous)
            self.assertEqual(game.submit(ACCOUNT_A, TURN, A_ORDERS).receipt.revision, 2)

    def test_plan_durable_rejoue_puis_resultat_prive_repris_sans_moteur(self):
        freeze = self.prepare()
        save = DurableGame._write_row
        outcomes, draws = [], []

        def trace_resolution(initial, batch, draw):
            self.assertEqual(batch, freeze.engine_batch)

            def trace_draw(key, bound):
                value = draw(key, bound)
                draws.append((key, bound, value))
                return value

            result = resolve_turn(initial, batch, trace_draw)
            outcomes.append(result)
            return result

        def fail_after_sql(game, payload):
            save(game, payload)
            raise RuntimeError("résultat avant commit")

        with patch("nebula.publication.resolve_turn", side_effect=trace_resolution):
            with self.reopen() as game:
                with patch.object(DurableGame, "_write_row", fail_after_sql):
                    with self.assertRaisesRegex(RuntimeError, "résultat avant commit"):
                        game.resolve(TURN)
            with self.reopen() as game:
                self.assert_previous_reports(game)
                with self.assertRaisesRegex(PublicationError, "tour_non_resolu"):
                    game.publish(TURN)
                game.resolve(TURN)
            self.assertEqual(len(outcomes), 2)
            self.assertEqual(outcomes[0], outcomes[1])
            self.assertEqual(draws, [(key, bound, value)
                                     for _ in range(2) for key, (bound, value) in PLAN.items()])
        with patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul interdit")):
            with self.reopen() as game:
                self.assert_previous_reports(game)
                game.resolve(TURN)
                self.assert_previous_reports(game)

    def test_projection_incomplete_et_ecriture_annulee_ne_montrent_rien(self):
        self.prepare()
        with self.reopen() as game:
            game.resolve(TURN)
        calls = []

        def fail_on_c(result, prior):
            calls.append(prior.player)
            if prior.player == "C":
                raise RuntimeError("projection interrompue")
            return project_report(result, prior)

        with self.reopen() as game:
            with patch("nebula.publication.project_report", side_effect=fail_on_c):
                with self.assertRaisesRegex(RuntimeError, "projection interrompue"):
                    game.publish(TURN)
        self.assertEqual(calls, ["A", "B", "C"])
        save = DurableGame._write_row

        def fail_after_sql(game, payload):
            save(game, payload)
            with self.reopen() as reader:
                self.assert_previous_reports(reader)
            raise RuntimeError("publication avant commit")

        with self.reopen() as game:
            self.assert_previous_reports(game)
            with patch.object(DurableGame, "_write_row", fail_after_sql):
                with self.assertRaisesRegex(RuntimeError, "publication avant commit"):
                    game.publish(TURN)
        with self.reopen() as game:
            self.assert_previous_reports(game)
            game.publish(TURN)
            reports = tuple(game.report(account, TURN) for account in MEMBERS)
        with patch("nebula.publication.project_report", side_effect=AssertionError("reprojection")):
            with self.reopen() as game:
                game.publish(TURN)
                self.assertEqual(tuple(game.report(account, TURN) for account in MEMBERS), reports)
                self.assertEqual(tuple(game.report(account, TURN - 1) for account in MEMBERS), self.reports)
                self.assertEqual((reports[0].score.delta, reports[1].score.delta), (15, 0))
                self.assertEqual((reports[0].knowledge.encounters, reports[1].knowledge.encounters),
                                 (("B",), ("A",)))
                self.assertIsNone(game.authorize_exchange(ACCOUNT_A, ("B",)))
                self.assertIsNone(game.authorize_exchange(ACCOUNT_B, ("A",)))
                with self.assertRaises(PlayerAccessDenied):
                    game.authorize_exchange(ACCOUNT_A, ("B", "C"))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("A", TURN)
                with self.assertRaises(PlayerAccessDenied):
                    game.receipt("A", TURN)

    def test_arret_abrupt_autour_des_commits_resultat_et_publication(self):
        self.prepare()
        code = """
import os
import sys
from nebula.durable import DurableGame
from test_turns import H, TURN

game = DurableGame.reopen(sys.argv[1], clock=lambda: H)
if sys.argv[3] == "before":
    write_row = game._write_row
    def exit_before_commit(payload):
        write_row(payload)
        os._exit(36)
    game._write_row = exit_before_commit
if sys.argv[2] == "resolve":
    game.resolve(TURN)
else:
    game.publish(TURN)
os._exit(37)  # Arrêt de l'interpréteur sans fermeture explicite ni nettoyage Python.
"""
        self.run_other_process(code, "resolve", "before", expected_code=36)
        with self.reopen() as game:
            self.assert_previous_reports(game)
            with self.assertRaisesRegex(PublicationError, "tour_non_resolu"):
                game.publish(TURN)
        self.run_other_process(code, "resolve", "after", expected_code=37)
        with patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")):
            with self.reopen() as game:
                game.resolve(TURN)
                self.assert_previous_reports(game)
        self.run_other_process(code, "publish", "before", expected_code=36)
        with self.reopen() as game:
            self.assert_previous_reports(game)
        self.run_other_process(code, "publish", "after", expected_code=37)
        with patch("nebula.publication.project_report", side_effect=AssertionError("reprojection")):
            with self.reopen() as game:
                game.publish(TURN)
                self.assertEqual(game.report(ACCOUNT_A, TURN).score.delta, 15)
                self.assertEqual(game.report(ACCOUNT_B, TURN).score.delta, 0)
                self.assertIsNone(game.authorize_exchange(ACCOUNT_A, ("B",)))

    def test_depot_et_cloture_concurrents_sur_deux_connexions(self):
        with self.create():
            pass
        staged, closing, release = Event(), Event(), Event()
        save = DurableGame._write_row

        def staged_write(game, payload):
            save(game, payload)
            if not staged.is_set():
                staged.set()
                if not release.wait(5):
                    raise RuntimeError("écriture bloquée")

        def submit():
            with self.reopen() as game:
                return game.submit(ACCOUNT_A, TURN, A_ORDERS).receipt

        def close():
            with self.reopen() as game:
                game._connection.set_trace_callback(
                    lambda statement: closing.set() if statement == "BEGIN IMMEDIATE" else None
                )
                return game.close(TURN)

        # Sans la file du processus (NBL-D434), comme deux processus : c'est SQLite qui protège.
        with patch.object(DurableGame, "_write_row", staged_write), patch("nebula.durable._heavy", nullcontext()):
            with ThreadPoolExecutor(max_workers=2) as pool:
                submitted = pool.submit(submit)
                try:
                    self.assertTrue(staged.wait(5))
                    self.assertFalse(submitted.done(), "un reçu ne précède pas le commit")
                    self.now = H
                    closed = pool.submit(close)
                    self.assertTrue(closing.wait(5))
                    with self.reopen() as reader:
                        self.assertIsNone(reader.receipt(ACCOUNT_A, TURN))
                finally:
                    release.set()
                receipt, batch = submitted.result(5), closed.result(5)
        self.assertEqual(batch.accepted[0].receipt, receipt)
        self.assertEqual(batch.onr, ("B", "C"))
        self.assertEqual(receipt.registered_at, (H - TICK).astimezone(timezone.utc))
        with self.reopen() as game:
            self.assertEqual(game.close(TURN), batch)

    def test_version_et_integrite_incompatibles_refusees(self):
        with self.create():
            pass
        with closing(sqlite3.connect(self.path)) as db, db:
            version, payload, _ = db.execute(
                "SELECT version, payload, digest FROM nebula_checkpoint"
            ).fetchone()
            db.execute("UPDATE nebula_checkpoint SET version = 99")
        with self.assertRaisesRegex(DurabilityError, "version_etat_incompatible"):
            self.reopen()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE nebula_checkpoint SET version = ?, payload = ?", (version, payload + " "))
        with self.assertRaisesRegex(DurabilityError, "etat_corrompu"):
            self.reopen()
        with closing(sqlite3.connect(self.path)) as db, db:
            corrupt = json.loads(payload)
            corrupt["turns"][0]["cutoff_observed_at"] = (H - TICK).isoformat()
            payload = json.dumps(corrupt)
            db.execute("UPDATE nebula_checkpoint SET payload = ?, digest = ?",
                       (payload, sha256(payload.encode()).hexdigest()))
        with self.assertRaisesRegex(DurabilityError, "etat_corrompu"):
            self.reopen()

    def test_absence_de_fichier_ou_plan_manquant_est_explicite(self):
        with self.assertRaisesRegex(DurabilityError, "stockage_indisponible"):
            self.reopen()
        self.assertFalse(self.path.exists())
        with self.create(Mode.AUTOMATED) as game:
            self.now = H
            game.close(TURN)
            with self.assertRaisesRegex(DurabilityError, "plan_de_tirages_requis"):
                game.resolve(TURN)


if __name__ == "__main__":
    unittest.main()
