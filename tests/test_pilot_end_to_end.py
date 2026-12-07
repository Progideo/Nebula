"""Recette fictive 14d. Bases temporaires, aucun démarrage ni transport réel."""

from datetime import datetime, timedelta, timezone
from html import unescape
from io import BytesIO
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit
from wsgiref.util import setup_testing_defaults

from nebula.arbitration_replay import ReplayError, capture_replay, replay
from nebula.coloniser import Action, COMPLETION_PROFILE, EXTENDED_PILOT_PROFILE
from nebula.durable import DurableGame
from nebula.enrollment import DurableEnrollment, EnrollmentConfig
from nebula.knowledge import project_report
from nebula.local_pilot import open_next, provision_pilot
from nebula.notices import NoticeKey, NoticeLedger, NoticeState, seed_publication_notices
from nebula.preparation import DurablePreparation
from nebula.publication import OwnArchive
from nebula.runner import Progress, run_due
from nebula.start_setup import EntryChoice, Resources, StartSettings
from nebula.turns import Mode, Role, TurnFlowError
from nebula.web import create_app


A, B = "identite-privee-recette-a", "identite-privee-recette-b"
ADMIN, REFEREE = "identite-privee-recette-admin", "identite-privee-recette-arbitre"
ALIASES = "Aube-de-recette", "Braise-de-recette"
PREFERENCES = {
    A: (EntryChoice("empereur", "Dune-non-retenue", 3), EntryChoice("empereur", ALIASES[0], 1),
        EntryChoice("antiquaire", "Givre-non-retenu", 3)),
    B: (EntryChoice("antiquaire", ALIASES[1], 2), EntryChoice("empereur", "Orage-non-retenu", 3),
        EntryChoice("antiquaire", "Source-non-retenue", 3)),
}
DEADLINE = datetime(2035, 1, 3, 19, tzinfo=timezone.utc)


def request(app, route, account, fields=None, method=None):
    location = urlsplit(route)
    env = {}
    setup_testing_defaults(env)
    env.update(REQUEST_METHOD=method or ("GET" if fields is None else "POST"),
               PATH_INFO=location.path, QUERY_STRING=location.query)
    if account is not None:
        env["REMOTE_USER"] = account
    if fields is not None:
        data = urlencode(fields).encode("ascii")
        env.update(CONTENT_TYPE="application/x-www-form-urlencoded", CONTENT_LENGTH=str(len(data)))
        env["wsgi.input"] = BytesIO(data)
    response = []
    stream = app(env, lambda status, headers: response.extend((status, dict(headers))))
    try:
        page = b"".join(stream).decode("utf-8")
    finally:
        if hasattr(stream, "close"):
            stream.close()
    return response[0], response[1], page


def get_form(page, *, operation=None, action=None, field=None):
    legacy = None
    for html in re.findall(r"<form\b.*?</form>", page, re.DOTALL):
        fields = {key: unescape(value) for key, value in re.findall(
            r'<input type="hidden" name="([^"]+)" value="([^"]*)">', html
        )}
        if {"rapport", "revision", "jeton"} <= fields.keys():
            legacy = {key: fields[key] for key in ("rapport", "revision", "jeton")}
        if ((operation is None or fields.get("operation") == operation)
                and (action is None or fields.get("action") == action)
                and (field is None or field in fields)):
            return fields, html
    # Les tests de l'ancien calcul passent encore par le protocole HTTP,
    # sans réintroduire son bouton dans la vue des ordres.
    if operation == "apercu" and legacy is not None:
        return dict(legacy, operation=operation), ""
    raise AssertionError("Formulaire attendu indisponible")


def deposit_form(app, account):
    fields, _ = get_form(request(app, "/ordres", account)[2], field="verifier")
    status, _, dialog = request(app, "/depot", account, fields)
    if status != "200 OK":
        raise AssertionError(f"Vérification de l’envoi : {status}")
    return get_form(dialog, field="confirmation_envoi")


def options(form, field):
    selector = re.search(rf'<select name="{field}"[^>]*>(.*?)</select>', form, re.DOTALL)
    if selector is None:
        raise AssertionError(f"Sélection {field} indisponible")
    return [unescape(item) for item in re.findall(r'<option value="([^"]+)"', selector[1])]


class PilotEndToEnd(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.creation_file = Path(temp.name) / "creation-fictive.sqlite"
        self.pilot_file = Path(temp.name) / "pilote-fictif.sqlite"
        self.notice_file = Path(temp.name) / "avis-fictifs.sqlite"
        self.now = DEADLINE - timedelta(seconds=1)
        self.clock = lambda: self.now

    def post(self, app, route, account, fields):
        status, headers, body = request(app, route, account, fields)
        self.assertEqual(status, "303 See Other", body)
        return headers["Location"]

    def enroll_and_prepare(self, starting=Resources(7, 10, 3, 9, 0)):
        config = EnrollmentConfig("recette-creation", "classique-2002/1.0", Mode.REFEREED, 7, 1, 3)
        enrollment = DurableEnrollment.create(self.creation_file, config, (A, B))
        settings = StartSettings(config.game, starting, Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1, duration_min=1, duration_max=3, mode=config.mode)
        preparation = DurablePreparation.create(enrollment, settings, administrators=(ADMIN,), referee=REFEREE)
        app = create_app(enrollment=enrollment, preparation=preparation)
        for account, picks in PREFERENCES.items():
            opening = request(app, "/inscription", account)[2]
            fields, _ = get_form(opening)
            for rank, pick in enumerate(picks, 1):
                fields.update({f"classe{rank}": pick.role, f"pseudonyme{rank}": pick.pseudonym,
                               f"duree{rank}": str(pick.final_turn)})
            self.post(app, "/inscription", account, fields)
            self.assertNotIn(account, request(app, "/inscription", account)[2])
        self.assertEqual(enrollment.read(A).latest.choices, PREFERENCES[A])
        self.assertNotIn(ALIASES[1], request(app, "/inscription", A)[2])
        self.assertEqual(request(app, "/preparation", A)[0], "404 Not Found")
        self.assertEqual(request(app, "/rapport", A)[0], "404 Not Found")

        def prep_form(actor, operation):
            return get_form(request(app, "/preparation", actor)[2], operation=operation)

        generated, _ = prep_form(ADMIN, "generer")
        self.post(app, "/preparation", ADMIN, dict(generated, largeur=10, hauteur=1, mondes=10,
                                                   departs=2, trous=0, densite=0, graine=1229))
        # Créer une liaison trop courte, constater le contrôle négatif et la retirer.
        first, second = preparation.read(ADMIN).draft.starts
        for operation, diagnosis in (("ajouter", "moins de six sauts"), ("retirer", "Carte vérifiée")):
            retouch, _ = prep_form(ADMIN, "retoucher")
            self.post(app, "/preparation", ADMIN, dict(retouch, premier=first, second=second, liaison=operation))
            self.post(app, "/preparation", ADMIN, prep_form(ADMIN, "verifier")[0])
            self.assertIn(diagnosis, request(app, "/preparation", ADMIN)[2])

        fields, form = prep_form(REFEREE, "valider")
        starts = options(form, "depart1")
        self.post(app, "/preparation", REFEREE, dict(fields, choix1=2, choix2=1, depart1=starts[0], depart2=starts[1]))
        reviewed = request(app, "/preparation", REFEREE)[2]
        self.assertIn(f"{ALIASES[0]} · préférence 2", reviewed)
        self.assertNotIn(A, reviewed)
        freeze, _ = get_form(reviewed, operation="geler")
        self.assertEqual(request(app, "/preparation", ADMIN, freeze)[0], "404 Not Found")
        with sqlite3.connect(self.creation_file) as db:
            db.execute("""CREATE TRIGGER fictive_panne BEFORE UPDATE ON preparation
                         WHEN NEW.final_turn IS NOT NULL BEGIN SELECT RAISE(ABORT, 'recette'); END""")
        self.assertEqual(request(app, "/preparation", REFEREE, freeze)[0], "503 Service Unavailable")
        self.assertFalse(enrollment.read(A).sealed)
        with sqlite3.connect(self.creation_file) as db:
            db.execute("DROP TRIGGER fictive_panne")
        self.post(app, "/preparation", REFEREE, freeze)

        enrollment = DurableEnrollment.reopen(self.creation_file)
        preparation = DurablePreparation.reopen(enrollment)
        self.assertTrue(enrollment.read(A).sealed and enrollment.read(B).sealed)
        self.assertTrue(preparation.read(REFEREE).sealed)
        self.assertIsNone(preparation.read(ADMIN).final_turn)
        self.assertIn("Dernier tour calculé · 2", request(app, "/preparation", REFEREE)[2])
        self.assertNotIn("<form", request(app, "/inscription", A)[2])
        self.assertEqual(request(app, "/rapport", A)[0], "404 Not Found")
        self.assertFalse(self.pilot_file.exists())
        dossier = preparation.frozen_dossier(REFEREE)
        self.assertEqual(dossier.bindings, tuple(zip((A, B), ALIASES)))
        self.assertEqual(tuple(entry.selected for entry in dossier.entries), (1, 0))
        self.assertEqual(dossier.final_turn, 2)  # 1 et 2 → 1,5 → 2 selon NBL-D06.
        return dossier

    def add_move(self, app):
        fields, form = get_form(request(app, "/ordres", A)[2], operation="ajouter", action=Action.MOVE.value)
        target = options(form, "cible")[0]
        self.post(app, "/ordres", A, dict(fields, cible=target))
        return target

    def approve(self, app, game, turn, accepted_orders):
        self.assertEqual(run_due(game, turn), Progress.WAIT_APPROVAL)
        batch = game.close(turn)
        self.assertEqual(batch.required_role, Role.REFEREE)
        self.assertEqual(batch.onr, (ALIASES[1],))
        self.assertEqual(tuple((one.player, one.receipt.order_count) for one in batch.accepted),
                         ((ALIASES[0], accepted_orders),))
        view = request(app, f"/arbitrage?tour={turn}", REFEREE)[2]
        self.assertIn(">ONR<", view)
        if accepted_orders == 0:
            self.assertIn("Vide explicite", view)
        fields, _ = get_form(view)
        self.assertEqual(fields["empreinte"], batch.reference.digest)
        fields["motif"] = f"Contrôle fictif du tour {turn}"
        self.assertEqual(request(app, "/arbitrage", A, fields)[0], "404 Not Found")
        self.assertEqual(run_due(game, turn), Progress.WAIT_APPROVAL)
        self.post(app, "/arbitrage", REFEREE, fields)
        self.assertIn("Accord enregistré", request(app, f"/arbitrage?tour={turn}", REFEREE)[2])
        self.assertEqual(game.report(A).knowledge.turn, turn - 1)
        return batch.reference

    def check_notice_recovery(self, game, first, second):
        with NoticeLedger(self.notice_file) as ledger:
            self.assertEqual(seed_publication_notices(game, ledger, 2), 2)
            first_attempt = ledger.reserve(first)
            self.assertIsNotNone(first_attempt)
            self.assertTrue(ledger.record(first, first_attempt, NoticeState.DELIVERED))
            uncertain = ledger.reserve(second)
            self.assertIsNotNone(uncertain)
        # Panne simulée après la tentative d'avis B, aucune confirmation persistée.
        with NoticeLedger(self.notice_file) as ledger:
            self.assertEqual(seed_publication_notices(game, ledger, 2), 0)
            self.assertEqual(ledger.state(first), NoticeState.DELIVERED)
            self.assertEqual(ledger.state(second), NoticeState.UNCONFIRMED)
            for key in (first, second):
                self.assertIsNone(ledger.reserve(key))
            self.assertEqual(ledger.unconfirmed_attempt(second), uncertain)
            self.assertFalse(ledger.record(second, first_attempt, NoticeState.DELIVERED))
            # Une confirmation ultérieure du résultat n'est pas un renvoi.
            self.assertTrue(ledger.record(second, uncertain, NoticeState.DELIVERED))
            self.assertIsNone(ledger.reserve(second))

    def test_from_enrollment_to_own_archive_and_offline_replay(self):
        start = self.enroll_and_prepare()
        first_notice, second_notice = (NoticeKey(start.settings.game, 2, alias, "rapport_publie")
                                       for alias in ALIASES)

        def web(game):
            return create_app(game, clock=self.clock, enable_submissions=True, enable_refereeing=True,
                              enable_archive=True)

        with provision_pilot(self.pilot_file, start, COMPLETION_PROFILE, DEADLINE, "recette-1", clock=self.clock,
                             administrators=(ADMIN,), referee=REFEREE) as game:
            app = web(game)
            self.assertEqual(game.report(A).knowledge.turn, 0)
            self.assertIn(ALIASES[0], request(app, "/rapport", A)[2])
            self.assertEqual(request(app, "/rapport", ALIASES[0])[0], "404 Not Found")
            self.assertEqual(request(app, "/archive", A)[0], "404 Not Found")
            self.add_move(app)
            remove, _ = get_form(request(app, "/ordres", A)[2], operation="enlever")
            self.post(app, "/ordres", A, remove)
            deposit = request(app, "/depot", A)[2]
            self.assertIn("brouillon révision 2 · 0 ordre", deposit)
            empty, _ = deposit_form(app, A)
            self.assertEqual(request(app, "/depot", A, empty)[0], "422 Unprocessable Entity")
            self.assertIsNone(game.receipt(A, 1))
            receipt_link = self.post(app, "/depot", A, dict(empty, confirmer_vide="oui"))
            self.assertIn("<dt>Nombre d’ordres</dt><dd>0</dd>", request(app, receipt_link, A)[2])
            self.assertIsNone(game.receipt(B, 1))
            self.now = DEADLINE
            self.approve(app, game, 1, 0)
            self.assertEqual(run_due(game, 1, seed="14" * 32), Progress.PUBLISHED)
            last_published = {account: game.report(account) for account in (A, B)}
            self.assertEqual(request(app, "/archive", A)[0], "404 Not Found")

            next_deadline = DEADLINE + timedelta(days=7)
            open_next(game, 1, next_deadline, "recette-2")
            destination = self.add_move(app)
            nonempty, _ = deposit_form(app, A)
            self.post(app, "/depot", A, nonempty)
            self.now = next_deadline
            reference = self.approve(app, game, 2, 1)

            seen = []

            def fail_second(result, prior):
                seen.append(prior.player)
                if len(seen) == 2:
                    raise RuntimeError("panne fictive lors du second rapport")
                return project_report(result, prior)

            with patch("nebula.publication.project_report", side_effect=fail_second):
                with self.assertRaisesRegex(RuntimeError, "second rapport"):
                    run_due(game, 2, seed="24" * 32)
            self.assertEqual(tuple(seen), ALIASES)
            with NoticeLedger(self.notice_file) as ledger:
                self.assertEqual(seed_publication_notices(game, ledger, 2), 0)
                self.assertIsNone(ledger.state(first_notice))
                self.assertIsNone(ledger.state(second_notice))
            self.assertIn("Résolu, non publié", request(app, "/arbitrage?tour=2", REFEREE)[2])
            for account in (A, B):
                self.assertEqual(game.report(account), last_published[account])
                self.assertEqual(request(app, "/rapport?tour=2", account)[0], "404 Not Found")
                self.assertEqual(request(app, "/archive", account)[0], "404 Not Found")
            with self.assertRaisesRegex(ReplayError, "tour_non_publie"):
                capture_replay(game, 2)

        with DurableGame.reopen(self.pilot_file, clock=self.clock) as game:
            app = web(game)
            self.assertEqual(game.close(2).reference, reference)
            self.assertEqual(request(app, "/archive", A)[0], "404 Not Found")
            with patch("nebula.publication.resolve_turn") as solve, \
                    patch("nebula.publication.project_report", wraps=project_report) as project:
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                solve.assert_not_called()
                self.assertEqual(project.call_count, 2)
            self.check_notice_recovery(game, first_notice, second_notice)
            expectations = ((A, OwnArchive(2, ALIASES[0], 1, 12, False, (2, 1, 0))),
                            (B, OwnArchive(2, ALIASES[1], 2, 0, False, (2, 1, 0))))
            for (account, expected), other in zip(expectations, reversed(ALIASES)):
                self.assertEqual(game.own_archive(account), expected)
                status, headers, page = request(app, "/archive", account)
                self.assertEqual(status, "200 OK")
                self.assertEqual(headers["Cache-Control"], "private, no-store")
                self.assertIn(expected.player, page)
                self.assertIn("Rapport final publié · tour 02", page)
                self.assertIn('href="/rapport?tour=0"', page)
                self.assertIn("Aucun nouveau dépôt", page)
                for secret in (other, A, B, ADMIN, REFEREE, "non-retenu", "<form", "tirage"):
                    self.assertNotIn(secret, page)
                for route in ("/depot", "/ordres", "/rejeu"):
                    self.assertEqual(request(app, route, account)[0], "404 Not Found")
                self.assertEqual(game.report(account, 0), start.report(account))
                self.assertEqual(game.report(account, 1), last_published[account])
            self.assertEqual(request(app, "/archive", None)[0], "404 Not Found")
            self.assertEqual(request(app, "/archive", ALIASES[0])[0], "404 Not Found")
            self.assertEqual(request(app, "/archive", A, method="POST")[0], "405 Method Not Allowed")
            with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                open_next(game, 2, next_deadline + timedelta(days=7), "recette-3")
            payload = capture_replay(game, 2)
            official = game._read()[0]._publication._resolved[2].result

        # Le calcul du dossier interne reste possible sans la base du service.
        self.pilot_file.unlink()
        for never_in_replay in (A, B, ADMIN, REFEREE, "non-retenu"):
            self.assertNotIn(never_in_replay, payload)
        replayed = replay(payload)
        self.assertEqual(replayed, official)
        self.assertGreater(len(replayed.draws), 0)
        self.assertIn(destination, tuple(e.target for e in replayed.events if e.kind == "deplacement"))


    def test_v3_qualifies_phase_one_and_production_until_terminal_publication(self):
        start = self.enroll_and_prepare(Resources(20, 20, 13, 20, 0))
        own_start = next(w.id for w in start.worlds if w.owner == ALIASES[0])

        def web(game):
            return create_app(game, clock=self.clock, enable_submissions=True, enable_refereeing=True,
                              enable_archive=True)

        def add(app, world, action, **values):
            form, html = get_form(request(app, f"/ordres?monde={world}", A)[2],
                                  operation="ajouter", action=action.value)
            if values.get("cible") == "premier_choix":
                values["cible"] = options(html, "cible")[0]
            self.post(app, "/ordres", A, dict(form, **values))
            return values.get("cible")

        def submit(app):
            fields, _ = deposit_form(app, A)
            self.post(app, "/depot", A, fields)

        with provision_pilot(self.pilot_file, start, EXTENDED_PILOT_PROFILE, DEADLINE, "v3-1", clock=self.clock,
                             administrators=(ADMIN,), referee=REFEREE) as game:
            app = web(game)
            self.assertEqual(game.report(A), start.report(A))
            add(app, own_start, Action.RESEARCH_CAR, quantite="2")
            add(app, own_start, Action.SET_WAR)
            destination = add(app, own_start, Action.MOVE, cible="premier_choix")
            self.assertIsNone(game.receipt(A, 1))
            submit(app)
            self.now = DEADLINE
            self.approve(app, game, 1, 3)
            self.assertEqual(run_due(game, 1, seed="31" * 32), Progress.PUBLISHED)
            published_first = game.report(A)
            fleet = published_first.knowledge.own_fleets[0]
            self.assertEqual((fleet.world, fleet.peaceful), (destination, False))
            self.assertIn(" · En guerre", request(app, f"/rapport?monde={destination}", A)[2])
            self.assertEqual(request(app, "/archive", A)[0], "404 Not Found")
            follow = DEADLINE + timedelta(days=1)
            opened = open_next(game, 1, follow, "v3-2")
            player = next(p for p in opened.players if p.id == ALIASES[0])
            self.assertEqual((player.car, player.car_credit, player.score), (1, 2, 28))

            # Le brouillon regroupe la posture et le saut sous l’orbite actuelle,
            # distincte du monde d’origine des dépenses de production.
            add(app, destination, Action.SET_PEACE)
            add(app, destination, Action.MOVE, cible=own_start)
            add(app, own_start, Action.RESEARCH_CAR, quantite="8")
            add(app, own_start, Action.RAISE_POPULATION_CAP, quantite="1")
            add(app, own_start, Action.BUILD_INDUSTRY, quantite="1")
            page = request(app, f"/ordres?monde={own_start}", A)[2]
            self.assertIn(f'data-monde="{destination}"', page)
            self.assertIn(f'data-monde="{own_start}"', page)
            self.assertIsNone(game.receipt(A, 2))
            submit(app)
            self.now = follow
            reference = self.approve(app, game, 2, 5)

            def interrupted(*args):
                raise RuntimeError("publication terminale interrompue")

            with patch("nebula.publication.project_report", side_effect=interrupted):
                with self.assertRaisesRegex(RuntimeError, "publication terminale interrompue"):
                    run_due(game, 2, seed="32" * 32)
            self.assertEqual(game.report(A), published_first)
            self.assertEqual(request(app, "/archive", A)[0], "404 Not Found")

        with DurableGame.reopen(self.pilot_file, clock=self.clock) as game:
            self.assertEqual(game.close(2).reference, reference)
            with patch("nebula.publication.resolve_turn") as solve:
                self.assertEqual(run_due(game, 2), Progress.PUBLISHED)
                solve.assert_not_called()
            archive = game.own_archive(A)
            self.assertEqual(archive, OwnArchive(2, ALIASES[0], 1, 49, False, (2, 1, 0)))
            self.assertEqual(game.own_archive(B).total, 0)
            self.assertEqual(game.report(A, 1), published_first)
            f = game.report(A).knowledge.own_fleets[0]
            self.assertEqual((f.world, f.peaceful), (own_start, True))
            scored = game._read()[0]._publication._resolved[2].result
            body = request(web(game), "/archive", A)[2]
            self.assertNotIn(ALIASES[1], body)
            self.assertEqual(request(web(game), "/ordres", A)[0], "404 Not Found")
            replay_data = capture_replay(game, 2)
        self.pilot_file.unlink()
        r = replay(replay_data)
        self.assertEqual(r, scored)
        self.assertEqual(r.profile, EXTENDED_PILOT_PROFILE)
        home = next(w for w in r.final.worlds if w.id == own_start)
        self.assertEqual((home.population, home.cap, home.industries, home.mp), (21, 21, 14, 5))
        player = next(p for p in r.players if p.id == ALIASES[0])
        self.assertEqual((player.car, player.car_credit), (2, 0))


if __name__ == "__main__":
    unittest.main()
