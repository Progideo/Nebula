"""Un exercice garde le dernier envoi, reprend sa clôture une seule fois et expire après trente jours."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.partie.durable import DurabilityError, DurableGame
from nebula.site.game_source import GameSource
from nebula.tutoriel.games import Games, received_at
from nebula.tutoriel.scenario import ACCOUNT, OPPONENT
from nebula.tutoriel.scenarios import general
from nebula.tutoriel.storage import backup


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "tutoriels"
        self.now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.games = self._server()

    def _server(self):
        return Games(self.root, GameSource, lambda: self.now, "")

    def test_brouillon_envoi_et_lecture_restent_prives_apres_arret(self):
        account = "compte-reel-fictif"
        with self.games.session(account, general) as session:
            game = session.open()
            folder = game.folder
            self.assertEqual(folder.parent.name, sha256(account.encode()).hexdigest())
            view = game.source.report(ACCOUNT).knowledge
            empty = game.drafts.read(ACCOUNT, view)
            draft = game.drafts.change(ACCOUNT, view, revision=0, token=empty.token,
                                       operation="remplacer", orders=general.advice(1))
            game.annexes.mark(ACCOUNT, view.game, "tutoriel", "1/0", "lu")
            receipt = game.source.submit(ACCOUNT, 1, draft.orders).receipt
            self.assertEqual(receipt.registered_at, received_at(1))
        with self._server().session(account, general) as session:
            game = session.open()
            self.assertEqual(game.folder, folder)
            self.assertEqual(game.drafts.read(ACCOUNT, view), draft)
            self.assertEqual(game.source.receipt(ACCOUNT, 1), receipt)
            self.assertEqual(game.annexes.marks(ACCOUNT, view.game, "tutoriel"), {"1/0": "lu"})
            game.play(1)
        for path in self.root.rglob("*"):
            self.assertNotIn(account, str(path))
            if path.is_file():
                self.assertNotIn(account.encode(), path.read_bytes())

    def test_arret_a_chaque_etape_de_la_cloture(self):
        with self.games.session("temoin", general) as session:
            game = session.open()
            game.play(1)
            expected = game.source.report(ACCOUNT)
            with DurableGame.reopen(game.folder / "partie.sqlite3", clock=lambda: self.now) as saved:
                mark = saved.mark()
            rival = game.source.receipt(OPPONENT, 1)
        for operation in ("submit", "cut", "close", "prepare_seed", "resolve", "publish", "open_future"):
            with self.subTest(operation=operation):
                original = getattr(DurableGame, operation)

                def stop_after_commit(game, *args, **kwargs):
                    original(game, *args, **kwargs)
                    raise OSError("arrêt")

                with self.games.session(operation, general) as session:
                    game = session.open()
                    with patch.object(DurableGame, operation, stop_after_commit), self.assertRaises(OSError):
                        game.play(1)
                with self._server().session(operation, general) as session:
                    # Le moteur relit le même lot et contrôle la graine, sans réécriture ni nouveau calcul.
                    repeated = patch.object(DurableGame, operation, side_effect=AssertionError("étape rejouée"))
                    with nullcontext() if operation in ("close", "prepare_seed") else repeated:
                        game = session.open()
                    with DurableGame.reopen(game.folder / "partie.sqlite3", clock=lambda: self.now) as saved:
                        self.assertEqual(saved.mark(), mark)
                    self.assertEqual(game.source.published(), 1)
                    self.assertEqual(game.source.report(ACCOUNT), expected)
                    self.assertEqual(game.source.receipt(OPPONENT, 1), rival)
                    self.assertEqual(game.source.player_turn(ACCOUNT).number, 2)

    def test_refaire_restaure_le_brouillon_et_les_marques_du_tour_precedent(self):
        with self.games.session("pilote", general) as session:
            game = session.open()
            game.play(1)
            view = game.source.report(ACCOUNT).knowledge
            draft = game.drafts.read(ACCOUNT, view)
            game.play(2)
            game.annexes.mark(ACCOUNT, view.game, "tutoriel", "3/0", "lu")
            first = session.generation
        with self._server().session("pilote", general) as session:
            self.assertTrue(session.can_retry)
            game = session.retry()
            self.assertFalse(session.can_retry)
            self.assertNotEqual(first, session.generation)
            self.assertEqual(game.source.player_turn(ACCOUNT).number, 2)
            self.assertEqual(game.drafts.read(ACCOUNT, view), draft)
            self.assertEqual(game.annexes.marks(ACCOUNT, view.game, "tutoriel"), {})
            game.play(2)
            self.assertEqual(game.source.published(), 2)
            self.assertEqual(len(list(game.folder.parent.glob("*/partie.sqlite3"))), 2)
            self.assertEqual(session.restart().source.published(), 0)
            self.assertFalse(session.can_retry)

    def test_nouvelle_edition_repart_sans_lire_la_partie_obsolete(self):
        with self.games.session("pilote", general) as session:
            game = session.open()
            game.play(1)
            old = game.folder
            (old / "partie.sqlite3").write_bytes(b"illisible")
        revision = self.root.parent / "nouvelle_edition.py"
        revision.write_text("# Autre texte", encoding="utf-8")
        with patch.object(general, "__file__", str(revision)), self._server().session("pilote", general) as session:
            self.assertEqual(session.open().source.published(), 0)
            self.assertFalse(old.exists())
            self.assertFalse(session.can_retry)

    def test_une_panne_conserve_la_partie_jusqu_au_recommencement(self):
        with self.games.session("pilote", general) as session:
            old = session.open().folder
            (old / "partie.sqlite3").write_bytes(b"illisible")
        with self._server().session("pilote", general) as session:
            with self.assertRaises(DurabilityError):
                session.open()
            self.assertTrue(old.exists())
            self.assertEqual(session.restart().source.published(), 0)
            self.assertFalse(old.exists())

    def test_dossier_sans_marqueur_attend_un_recommencement_explicite(self):
        with self.games.session("pilote", general) as session:
            folder = session.open().folder
            marker = folder.parent / "reprise.json"
            marker.unlink()
        with self._server().session("pilote", general) as session:
            with self.assertRaisesRegex(ValueError, "reprise_absente"):
                session.open()
            self.assertEqual(session.generation, "")
            self.assertTrue((folder / "partie.sqlite3").is_file())
            self.assertFalse(marker.exists())
            self.assertNotEqual(session.restart().folder, folder)
            self.assertFalse(folder.exists())

    def test_un_lien_ne_donne_pas_acces_aux_ecrans_ni_a_la_copie_d_un_autre_compte(self):
        with self.games.session("tiers", general) as session:
            other = session.open().folder
            before = (other / "partie.sqlite3").read_bytes()
        for name in ("", "partie.sqlite3", "carnets.sqlite3"):
            with self.subTest(name=name), self.games.session("pilote", general) as session:
                folder = session.open().folder
                path = folder / name
                path.rename(path.with_suffix(".absent"))
                path.symlink_to(other / name, target_is_directory=not name)
                with self.assertRaisesRegex(ValueError, "dossier_invalide"):
                    session.open()
                with self.assertRaisesRegex(ValueError, "dossier_invalide"):
                    backup(folder)
                game = session.restart()
                game.play(1)
                self.assertEqual((other / "partie.sqlite3").read_bytes(), before)

    def test_premiere_visite_apres_trente_jours(self):
        with self.games.session("abandon", general) as session:
            stale = session.open().folder.parent
        with self.games.session("visite", general) as session:
            active = session.open().folder
        self.now += timedelta(days=29)
        with self.games.session("visite", general) as session:
            self.assertEqual(session.open().folder, active)
            self.assertTrue(stale.exists())
        self.now += timedelta(days=1)
        with self._server().session("tiers", general) as session:
            session.open()
            self.assertFalse(stale.exists())
            self.assertTrue(active.exists())
        self.now += timedelta(days=29)
        with self.games.session("visite", general) as session:
            self.assertNotEqual(session.open().folder, active)
            self.assertFalse(active.exists())

    def test_le_cache_est_borne_sans_perte_apres_eviction(self):
        for index in range(12):
            with self.games.session(str(index), general) as session:
                game = session.open()
                if not index:
                    game.play(1)
        self.assertLessEqual(len(self.games._cache), 8)
        with self.games.session("0", general) as session:
            self.assertEqual(session.open().source.published(), 1)

    def test_deux_demandes_simultanees_jouent_un_seul_tour(self):
        def play():
            with self.games.session("pilote", general) as session:
                game = session.open()
                try:
                    game.play(1)
                except ValueError as error:
                    self.assertEqual(str(error), "tour_perime")
                    return False
                return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(play) for _ in range(2)]
            self.assertEqual(sum(request.result() for request in requests), 1)
        with self.games.session("pilote", general) as session:
            self.assertEqual(session.open().source.published(), 1)
