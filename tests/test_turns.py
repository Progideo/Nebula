"""T12/T14 : oracle de la clôture et de l'autorisation, hors moteur."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from threading import Event
import unittest
from unittest.mock import Mock, patch

from nebula.coloniser import resolve_turn
from nebula.knowledge import preview, validate
from nebula.publication import PlayerAccessDenied, PublicationError, PublishedReport
from nebula.turns import AuthorizationDenied, GameTurns, Mode, Role, TurnFlowError
from test_coloniser_n import DRAWS, ORDERS, PROFILE, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, MEMBERS, STATE, VIEW_C


H = datetime(2026, 12, 7, 20, 0, tzinfo=timezone.utc)
TICK = timedelta(microseconds=1)
TURN = STATE.turn
ADMIN, REFEREE = "admin-habilite", "arbitre-designe"
A_ORDERS = tuple(order for order in ORDERS if order.player == "A")
B_ORDERS = tuple(order for order in ORDERS if order.player == "B")
A_MOVE = next(order for order in A_ORDERS if order.id == "a-mouvement")
DRAW_N = (STATE.game, TURN, "mise_au_point", "croissance", "N", 0)


class ClotureONR(unittest.TestCase):
    def setUp(self):
        self.now = H - 2 * TICK
        self.draw = Mock(side_effect=lambda key, bound: {**DRAWS, DRAW_N: 9}[key])
        self.initial_reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))

    def service(self, mode=Mode.AUTOMATED, initial=STATE):
        app = GameTurns(MEMBERS, self.initial_reports, clock=lambda: self.now, mode=mode,
                        administrators=(ADMIN,), referee=REFEREE)
        app.open(initial, H)
        return app

    def test_T12_derniere_revision_acceptee_refus_vide_et_brouillon(self):
        app = self.service()
        first = app.submit(ACCOUNT_A, TURN, (A_MOVE,)).receipt
        self.assertEqual((first.turn, first.revision, first.registered_at, first.order_count),
                         (TURN, 1, H - 2 * TICK, 1))
        self.assertIsNone(app.receipt(ACCOUNT_B, TURN))
        self.now = H - TICK
        valid = app.submit(ACCOUNT_A, TURN, A_ORDERS)
        self.assertTrue(valid.review.accepted)  # Transfert accepté sous condition, pas promis.
        self.assertEqual(valid.receipt.revision, 2)
        self.assertEqual(valid.receipt.registered_at, H - TICK)
        second_move = replace(A_MOVE, id="a-exclusif", target="X")
        refused = app.submit(ACCOUNT_A, TURN, (A_MOVE, second_move))
        self.assertFalse(refused.review.accepted)
        self.assertIsNone(refused.receipt)
        diagnostics = tuple((d.code, d.orders) for d in refused.review.diagnostics)
        self.assertIn(("ordres_exclusifs", ("a-exclusif", "a-mouvement")), diagnostics)
        self.assertIs(app.receipt(ACCOUNT_A, TURN), valid.receipt)
        self.assertFalse(app.submit(ACCOUNT_A, TURN, B_ORDERS).review.accepted)
        empty = app.submit(ACCOUNT_B, TURN, ()).receipt
        self.assertEqual(empty.order_count, 0)
        self.assertEqual(empty.revision, 1)
        self.assertTrue(preview(app.report(ACCOUNT_C).knowledge, PROFILE, ()).review.accepted)
        self.assertIsNone(app.receipt(ACCOUNT_C, TURN))  # Simulation ≠ dépôt.
        with self.assertRaisesRegex(TurnFlowError, "avant_echeance"):
            app.close(TURN)
        self.now = H
        with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
            app.submit(ACCOUNT_C, TURN, ())
        self.now = H + TICK
        with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
            app.submit(ACCOUNT_A, TURN, ())
        self.now = H + 10 * TICK  # La tâche de clôture se réveille après l'échéance.
        frozen = app.close(TURN)
        self.assertIs(app.close(TURN), frozen)
        self.assertEqual(frozen.onr, ("C",))
        self.assertEqual(tuple((s.player, s.receipt.revision, s.orders) for s in frozen.accepted),
                         (("A", 2, A_ORDERS), ("B", 1, ())))
        self.assertEqual(tuple(order.player for order in frozen.engine_batch.orders), ("A",) * 3)
        self.assertEqual(app.receipt(ACCOUNT_B, TURN), empty)
        with self.assertRaises(PlayerAccessDenied):
            app.receipt("A", TURN)  # Un pseudonyme ne permet pas de lire le reçu privé.
        self.assertEqual(set(asdict(valid.receipt)), {"turn", "revision", "registered_at", "order_count"})
        self.now = H - TICK  # Même un retour de l'horloge ne rouvre pas un gel.
        with self.assertRaisesRegex(TurnFlowError, "tour_gele"):
            app.submit(ACCOUNT_A, TURN, ())
        self.assertIs(app.close(TURN), frozen)

    def test_T12_course_validation_et_cloture_enregistre_a_l_observation_finale(self):
        app = self.service()
        first = app.submit(ACCOUNT_A, TURN, A_ORDERS).receipt
        validation_started, validatable, close_attempted = Event(), Event(), Event()
        self.now = H - TICK

        def slow_validation(*args, **kwargs):
            validation_started.set()
            if not validatable.wait(2):
                raise RuntimeError("attente de la validation")
            return validate(*args, **kwargs)

        def close():
            close_attempted.set()
            return app.close(TURN)

        with patch("nebula.turns.validate", side_effect=slow_validation):
            with ThreadPoolExecutor(max_workers=3) as pool:
                submitting = pool.submit(app.submit, ACCOUNT_A, TURN, ())
                try:
                    self.assertTrue(validation_started.wait(2))
                    self.now = H
                    closing = pool.submit(close)
                    self.assertTrue(close_attempted.wait(2))
                    repeated = pool.submit(app.close, TURN)
                finally:
                    validatable.set()
                with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                    submitting.result(timeout=2)
                frozen = closing.result(timeout=2)
                self.assertIs(repeated.result(timeout=2), frozen)
        self.assertEqual(frozen.onr, ("B", "C"))
        self.assertIs(frozen.accepted[0].receipt, first)
        self.assertEqual(frozen.accepted[0].orders, A_ORDERS)

    def test_T12_franchissement_observe_survit_au_recul_horloge_avant_gel(self):
        for at_validation in (False, True):
            with self.subTest(at_validation=at_validation):
                self.now = H - 2 * TICK
                app = self.service()
                first = app.submit(ACCOUNT_A, TURN, A_ORDERS).receipt
                observed = H + TICK if at_validation else H

                def validate_while_clock_ticks(*args, **kwargs):
                    review = validate(*args, **kwargs)
                    self.now = observed
                    return review

                with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                    if at_validation:
                        with patch("nebula.turns.validate", side_effect=validate_while_clock_ticks):
                            app.submit(ACCOUNT_A, TURN, ())
                    else:
                        self.now = observed
                        app.submit(ACCOUNT_A, TURN, ())
                self.now = H - TICK
                for account in (ACCOUNT_A, ACCOUNT_B):
                    with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                        app.submit(account, TURN, ())
                self.assertIs(app.receipt(ACCOUNT_A, TURN), first)
                self.assertIsNone(app.receipt(ACCOUNT_B, TURN))
                frozen = app.close(TURN)
                self.assertEqual(frozen.closed_at, observed)
                self.assertEqual(frozen.onr, ("B", "C"))
                self.assertIs(frozen.accepted[0].receipt, first)
                self.assertEqual(frozen.accepted[0].orders, A_ORDERS)
                self.now = H + 10 * TICK
                self.assertIs(app.close(TURN), frozen)

    def test_T14_six_cases_jusqu_aux_rapports_publics(self):
        matrix = (
            (Mode.AUTOMATED, False, None),
            (Mode.AUTOMATED, True, None),
            (Mode.AUTOMATED_ONR, False, None),
            (Mode.AUTOMATED_ONR, True, Role.ADMINISTRATOR),
            (Mode.REFEREED, False, Role.REFEREE),
            (Mode.REFEREED, True, Role.REFEREE),
        )
        for mode, has_onr, expected_role in matrix:
            with self.subTest(mode=mode, has_onr=has_onr):
                self.now = H - TICK
                app = self.service(mode)
                app.submit(ACCOUNT_A, TURN, A_ORDERS)
                app.submit(ACCOUNT_B, TURN, B_ORDERS)
                if not has_onr:
                    app.submit(ACCOUNT_C, TURN, ())
                self.now = H
                with patch("nebula.publication.resolve_turn", wraps=resolve_turn) as engine:
                    with self.assertRaisesRegex(TurnFlowError, "tour_non_gele"):
                        app.resolve(TURN, self.draw)
                    frozen = app.close(TURN)
                    self.assertEqual(frozen.required_role, expected_role)
                    self.assertEqual(frozen.onr, ("C",) if has_onr else ())
                    with self.assertRaisesRegex(PublicationError, "tour_non_resolu"):
                        app.publish(TURN)
                    self.assertIs(app.report(ACCOUNT_A), self.initial_reports[0])
                    if expected_role:
                        with self.assertRaisesRegex(TurnFlowError, "autorisation_requise"):
                            app.resolve(TURN, self.draw)
                        engine.assert_not_called()
                        allowed = ADMIN if expected_role is Role.ADMINISTRATOR else REFEREE
                        other_role = REFEREE if allowed == ADMIN else ADMIN
                        for actor in (other_role, ACCOUNT_A, "autre-arbitre", "autre-admin"):
                            with self.assertRaises(AuthorizationDenied):
                                app.authorize(actor, frozen.reference, "Vérification")
                        recorded = app.authorize(allowed, frozen.reference, "Vérification")
                        self.assertEqual((recorded.actor, recorded.role, recorded.reference,
                                          recorded.recorded_at, recorded.reason),
                                         (allowed, expected_role, frozen.reference, H, "Vérification"))
                        self.assertIs(app.authorize(allowed, frozen.reference, "Nouvelle demande"),
                                      recorded)
                    else:
                        for actor in (ADMIN, REFEREE):
                            with self.assertRaises(AuthorizationDenied):
                                app.authorize(actor, frozen.reference, "Inutile")
                    engine.assert_not_called()  # L'autorisation ne déclenche pas le moteur.
                    app.resolve(TURN, self.draw)
                    with self.assertRaises(PlayerAccessDenied):
                        app.report(ACCOUNT_A, TURN)
                    with self.assertRaises(PlayerAccessDenied):
                        app.authorize_exchange(ACCOUNT_A, ("B",))
                    app.resolve(TURN, self.draw)
                    app.publish(TURN)
                    reports = tuple(app.report(account) for account in MEMBERS)
                    if expected_role:
                        self.assertIs(app.authorize(allowed, frozen.reference, "Après publication"),
                                      recorded)
                    app.publish(TURN)
                    app.resolve(TURN, self.draw)
                    engine.assert_called_once_with(STATE, frozen.engine_batch, self.draw)
                self.assertEqual(tuple(app.report(account) is report
                                       for account, report in zip(MEMBERS, reports)), (True,) * 3)
                a, b, c = reports
                self.assertEqual((a.score.delta, b.score.delta, c.orders), (15, 0, ()))
                self.assertEqual((a.knowledge.encounters, b.knowledge.encounters), (("B",), ("A",)))
                self.assertIsNone(app.authorize_exchange(ACCOUNT_A, ("B",)))
                for report in reports:
                    self.assertNotIn("onr", asdict(report))
                    self.assertNotIn(frozen.reference.digest, repr(asdict(report)))

    def test_T14_autorisation_exacte_y_compris_revision_et_presence_vide(self):
        self.now = H - TICK
        app = self.service(Mode.REFEREED)
        app.submit(ACCOUNT_A, TURN, A_ORDERS)
        other = self.service(Mode.REFEREED)
        other.submit(ACCOUNT_A, TURN, A_ORDERS)
        other.submit(ACCOUNT_A, TURN, A_ORDERS)
        empty = self.service(Mode.REFEREED)
        empty.submit(ACCOUNT_A, TURN, A_ORDERS)
        empty.submit(ACCOUNT_B, TURN, ())
        stale = self.service(Mode.REFEREED)
        stale.submit(ACCOUNT_A, TURN, A_ORDERS)
        same_revision_other_state = self.service(
            Mode.REFEREED, initial=replace(STATE, final_turn=STATE.final_turn + 1)
        )
        same_revision_other_state.submit(ACCOUNT_A, TURN, A_ORDERS)
        self.now = H
        other_batch, empty_batch, stale_batch = (item.close(TURN) for item in (other, empty, stale))
        with self.assertRaises(AuthorizationDenied):
            app.authorize(REFEREE, stale_batch.reference, "Avant le gel")
        frozen = app.close(TURN)
        self.assertEqual(stale_batch.reference, frozen.reference)
        for incorrect in (other_batch.reference, empty_batch.reference,
                          same_revision_other_state.close(TURN).reference,
                          replace(frozen.reference, game="autre-partie"),
                          replace(frozen.reference, turn=TURN + 1),
                          replace(frozen.reference, snapshot_revision="autre-instantane"),
                          replace(frozen.reference, digest="autre-lot")):
            with self.assertRaises(AuthorizationDenied):
                app.authorize(REFEREE, incorrect, "Autre lot")
        self.assertEqual(frozen.engine_batch, other_batch.engine_batch)
        self.assertEqual(frozen.engine_batch, empty_batch.engine_batch)
        with self.assertRaisesRegex(TurnFlowError, "autorisation_requise"):
            app.resolve(TURN, self.draw)
        self.draw.assert_not_called()
        self.assertIs(app.close(TURN), frozen)

    def test_identifiants_locaux_identiques_ne_melangent_pas_les_ordres_prives(self):
        app = self.service()
        a_move = replace(A_MOVE, id="même identifiant")
        b_move = replace(next(o for o in B_ORDERS if o.id == "b-mouvement"), id=a_move.id)
        for account, order in ((ACCOUNT_A, a_move), (ACCOUNT_B, b_move)):
            self.assertTrue(app.submit(account, TURN, (order,)).review.accepted)
        self.now = H
        frozen = app.close(TURN)
        self.assertEqual(len({o.id for o in frozen.engine_batch.orders}), 2)
        app.resolve(TURN, self.draw)
        app.publish(TURN)
        self.assertEqual(tuple(app.report(account).orders[0].id for account in (ACCOUNT_A, ACCOUNT_B)),
                         (a_move.id, b_move.id))

    def test_automatismes_continuent_pour_un_joueur_onr_sans_ordre(self):
        initial = replace(STATE, worlds=tuple(
            replace(world, population=20) if world.id == "B0" else world for world in STATE.worlds
        ))
        app = self.service(initial=initial)
        self.now = H
        frozen = app.close(TURN)
        self.assertEqual(frozen.onr, ("A", "B", "C"))
        self.assertEqual(frozen.engine_batch.orders, ())
        app.resolve(TURN, self.draw)
        app.publish(TURN)
        b = app.report(ACCOUNT_B)
        self.assertEqual(b.orders, ())
        self.assertEqual(next(w.details.population for w in b.knowledge.worlds if w.id == "B0"), 22)

    def test_diagnostics_inchanges_par_un_secret_ou_depot_adverse(self):
        first = self.service()
        secret = replace(STATE, worlds=tuple(
            replace(world, vp=0) if world.id == "N" else world for world in STATE.worlds
        ))
        other = self.service(initial=secret)
        other.submit(ACCOUNT_B, TURN, B_ORDERS)
        self.assertEqual(first.submit(ACCOUNT_A, TURN, A_ORDERS),
                         other.submit(ACCOUNT_A, TURN, A_ORDERS))
        refused = (A_MOVE, replace(A_MOVE, id="dup"))
        self.assertEqual(first.submit(ACCOUNT_A, TURN, refused),
                         other.submit(ACCOUNT_A, TURN, refused))

    def test_ouverture_suivante_et_recus_historiques_separes(self):
        app = self.service()
        receipt = app.submit(ACCOUNT_A, TURN, ()).receipt
        following = replace(STATE, turn=TURN + 1, revision="r5")
        with self.assertRaisesRegex(TurnFlowError, "tour_non_suivant"):
            app.open(following, H + TICK)
        with self.assertRaisesRegex(TurnFlowError, "tour_deja_ouvert"):
            app.open(STATE, H + TICK)
        self.now = H
        app.close(TURN)
        app.resolve(TURN, self.draw)
        app.publish(TURN)
        app.open(following, H + 10 * TICK)
        self.assertIs(app.receipt(ACCOUNT_A, TURN), receipt)
        self.assertIsNone(app.receipt(ACCOUNT_A, TURN + 1))
        self.assertEqual(app.submit(ACCOUNT_A, TURN + 1, ()).receipt.revision, 1)


if __name__ == "__main__":
    unittest.main()
