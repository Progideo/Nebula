"""R02 V.3 et VII.3.2 : C/N et chargement des matières premières au poids 13."""

from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    ARMED_NEUTRALS_PROFILE, MP_LOADING_RIGHTS_PROFILE,
    Action, Event, Fleet, InvalidTurn, Order, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import preview
from nebula.local_pilot import next_snapshot, open_next
from nebula.publication import PlayerAccessDenied
from nebula.turns import GameTurns, Mode, TurnFlowError
from test_plunder_declarations_turn import MEMBERS, published, resolve
from test_armed_neutrals_turn import orbit
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


A = Fleet("chargeuse-A", "A", "N", 1, 1, 0)
CARGO = Order("charge-A", "A", Action.LOAD_MP, A.id, amount=2)
GRANT = Order("autorise-B", "B", Action.GRANT_LOAD_MP, "B", "A")
REVOKE = replace(GRANT, id="revoque-B", action=Action.REVOKE_LOAD_MP)
PI = replace(GRANT, id="pilleur-B", action=Action.DECLARE_PLUNDERER)
STATE = replace(change(orbit(A, owner="B"), "N", mp=6),
                profile=MP_LOADING_RIGHTS_PROFILE, mp_loading_grants=())


class MpLoadingRightsTests(unittest.TestCase):
    def test_same_turn_permission_has_effect_at_13_and_is_independent_of_pi(self):
        orders = (CARGO, GRANT, PI)
        result = resolve(*orders, initial=STATE)
        self.assertEqual(resolve(*orders[::-1], initial=STATE), result)
        self.assertEqual(result.plunder_grants, (("B", "A"),))
        self.assertEqual(result.mp_loading_grants, (("B", "A"),))
        self.assertEqual(record(result.phase("11").fleets, A.id).cargo_mp, 0)
        self.assertEqual(record(result.phase("13").fleets, A.id).cargo_mp, 2)
        self.assertEqual(record(result.phase("13").worlds, "N").mp, 4)
        self.assertIn(Event("1", "declarer_chargeur_mp", "A", "B"), result.events)
        self.assertIn(Event("13", "chargement_mp", A.id, "A", "N", 2), result.events)
        self.assertTrue(record(result.outcomes, CARGO.id).applied)
        all_available = resolve(replace(CARGO, amount=None), GRANT, initial=STATE)
        car = record(STATE.players, "A").car
        self.assertEqual(record(all_available.phase("13").fleets, A.id).cargo_mp, 1 + car)

    def test_no_grant_inverse_grant_pi_and_same_turn_revocation_do_not_authorize(self):
        for orders, state in (
            ((), STATE),
            ((PI,), STATE),
            ((replace(GRANT, id="inverse", player="A", subject="A", target="B"),), STATE),
            ((REVOKE,), replace(STATE, mp_loading_grants=(("B", "A"),))),
        ):
            with self.subTest(orders=orders):
                result = resolve(CARGO, *orders, initial=state)
                outcome = record(result.outcomes, CARGO.id)
                self.assertEqual((outcome.applied, outcome.reason), (False, "autorisation_chargement_mp_requise"))
                self.assertEqual(record(result.phase("13").worlds, "N").mp, 6)
                self.assertEqual(record(result.phase("13").fleets, A.id).cargo_mp, 0)
                self.assertFalse(any(e.kind == "chargement_mp" for e in result.events))
                if orders == (REVOKE,):
                    self.assertEqual(result.mp_loading_grants, ())
                    self.assertIn(Event("1", "retirer_chargeur_mp", "A", "B"), result.events)

    def test_world_owner_at_weight_13_matters_and_neutral_world_never_grants(self):
        captured = change(STATE, "N", owner=None, vi=1, population=3)
        captured = change(captured, "H", owner="B", industries=2, population=5, mp=4)
        emigrate = Order("colonise-B", "B", Action.EMIGRATE, "H", "N", 1)
        no_owner = resolve(CARGO, GRANT, initial=captured)
        self.assertFalse(record(no_owner.outcomes, CARGO.id).applied)
        result = resolve(CARGO, GRANT, emigrate, initial=captured)
        self.assertEqual(record(result.phase("5").worlds, "N").owner, "B")
        self.assertTrue(record(result.outcomes, CARGO.id).applied)
        own = change(STATE, "N", owner="A")
        self.assertTrue(record(resolve(CARGO, initial=own).outcomes, CARGO.id).applied)

    def test_deposit_uses_frozen_names_and_never_reads_the_private_permission(self):
        now = H - TICK
        reports = published(STATE)
        previews = []
        for state in (STATE, replace(STATE, mp_loading_grants=(("B", "A"),))):
            app = GameTurns(MEMBERS, reports, clock=lambda: now, mode=Mode.AUTOMATED)
            app.open(state, H)
            load = app.submit("compte-A", 4, (CARGO,))
            self.assertTrue(load.review.accepted)
            previews.append(load.review)
            with_clash = app.submit("compte-B", 4, (GRANT, REVOKE))
            self.assertIsNone(with_clash.receipt)
            self.assertIn("declarations_contradictoires", {d.code for d in with_clash.review.diagnostics})
            for bad in ("B", "C", "inconnu"):
                invalid = app.submit("compte-B", 4, (replace(GRANT, target=bad),))
                self.assertIsNone(invalid.receipt)
                self.assertEqual({d.code for d in invalid.review.diagnostics}, {"destinataire_non_autorise"})
            self.assertTrue(app.submit("compte-B", 4, (GRANT, PI)).review.accepted)
        self.assertEqual(*previews)
        self.assertIn("autorisation_chargement_mp_a_verifier", {d.code for d in previews[0].diagnostics})
        effect = preview(reports[0].knowledge, STATE.profile, (CARGO,)).conditional[0]
        self.assertEqual(effect.conditions,
                         ("possession_ou_autorisation_au_poids_13", "stock_et_place_au_poids_13"))
        self.assertFalse(preview(reports[0].knowledge, ARMED_NEUTRALS_PROFILE, (CARGO,)).review.accepted)

    def test_unpublished_declarations_and_older_profile_cannot_enable_loading(self):
        sources = tuple(replace(r.known_names, names=()) for r in published(STATE))
        denied = resolve(CARGO, GRANT, initial=STATE, sources=sources)
        self.assertFalse(record(denied.outcomes, CARGO.id).applied)
        self.assertFalse(record(denied.outcomes, GRANT.id).applied)
        older = replace(STATE, profile=ARMED_NEUTRALS_PROFILE, mp_loading_grants=None)
        legacy = resolve(CARGO, initial=older)
        self.assertEqual(record(legacy.outcomes, CARGO.id).reason, "possession_requise")
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            resolve(GRANT, initial=older)
        with self.assertRaisesRegex(InvalidTurn, "declarations_chargeurs_mp_invalides"):
            resolve(initial=replace(STATE, mp_loading_grants=(("B", "A"), ("B", "A"))))
        self.assertNotIn("mp_loading_grants", _checkpoint._encode_extra(older))
        self.assertNotIn("mp_loading_grants", _checkpoint._encode_extra(legacy))

    def test_private_state_persists_across_turns_and_replays_after_reopen(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "arbitrage.sqlite3"
            with DurableGame.create(path, MEMBERS, published(STATE), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertTrue(db.submit("compte-B", 4, (GRANT,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-B", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                self.assertEqual(record(db.report("compte-B", 4).orders, GRANT.id).applied, True)
                for viewer in ("A", "C"):
                    report = db.report(f"compte-{viewer}", 4)
                    self.assertEqual(report.orders, ())
                    self.assertNotIn("mp_loading_grants", _checkpoint._encode_extra(report))
                following = next_snapshot(db, 4, "tour-5")
                deadline = H + timedelta(hours=1)
                self.assertEqual(following.mp_loading_grants, (("B", "A"),))
                with self.assertRaisesRegex(TurnFlowError, "declarations_chargeurs_mp_differentes_du_resultat"):
                    db.open(replace(following, mp_loading_grants=()), deadline)
                open_next(db, 4, deadline, "tour-5")
                self.assertTrue(db.submit("compte-A", 5, (CARGO,)).review.accepted)
                now = deadline
                db.close(5)
                db.prepare_draws(5, {})
                db.resolve(5)
                db.publish(5)
                self.assertTrue(record(db.report("compte-A", 5).orders, CARGO.id).applied)
                self.assertEqual(db.report("compte-B", 5).orders, ())
                dossier = capture_replay(db, 5)
                result = db._read()[0]._publication._resolved[5].result
            path.unlink()
            self.assertEqual(replay(dossier), result)
            self.assertEqual(json.loads(dossier)["dossier"]["instantane"]["mp_loading_grants"], [["B", "A"]])
