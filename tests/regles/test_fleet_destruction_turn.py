"""R02 III.4 / VII.1.6 / VII.4 : les vaisseaux, pas l'enveloppe, disparaissent."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import DetailedFleet, OwnFleet, TotalFleet
from nebula.partie.next_turn import open_next
from nebula.partie.publication import PlayerAccessDenied, PublicationError
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_combat_tour import FIRE_A, FIRE_B, resolve
from tests.regles.test_concentrated_fire_turn import A_TO_B, C_TO_B, STATE as VOLLEY, run as volley
from tests.regles.test_flee_turn import A_VIEW, B_VIEW, MOVE, STATE as BASE
from tests.regles.test_research_turn import MEMBERS, record


STATE = avec(BASE, profile=COMPLETE_PROFILE,
                fleets=(BASE.fleets[0], replace(BASE.fleets[1], vc=1, vt=1, cargo_mp=3)))
SMALL_B = replace(B_VIEW, own_fleets=(OwnFleet("FB", "N", 1, 1, 3),))


def run(*orders, state=STATE):
    return resolve(orders, state)


def world_n(state, **details):
    return avec(state, worlds=tuple(replace(w, **details) if w.id == "N" else w for w in state.worlds))


class FleetDestructionTurn(unittest.TestCase):


    def test_two_fleets_empty_each_other_using_the_same_start_of_weight(self):
        state = avec(STATE, fleets=tuple(replace(f, vc=1, vt=0, cargo_mp=1) for f in STATE.fleets))
        counter = replace(FIRE_B, action=Action.CONDITIONAL_FIRE)
        result = run(FIRE_A, counter, state=state)
        self.assertEqual(result, run(counter, FIRE_A, state=state))
        self.assertEqual(result.final.fleets, (Fleet("FA", None, "N", 0, 0, 0, False),
                                               Fleet("FB", None, "N", 0, 0, 0, False)))
        self.assertEqual({o.id for o in result.outcomes if o.applied}, {FIRE_A.id, counter.id})
        self.assertEqual({(e.subject, e.target, e.amount) for e in result.events if e.kind == "perte_mp_combat"},
                         {("FA", "FB", 1), ("FB", "FA", 1)})

    def test_inherited_envelope_guards_and_unambiguous_existing_ownership(self):
        hostile = avec(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), STATE.fleets[1]))
        populated = world_n(hostile, owner="B", population=10, cap=10)
        # Des protections au sol comptent même si les flottes survivent en paix.
        changed = world_n(STATE, owner="A", population=10, cap=10, vi=1)
        cases = ((hostile, "enveloppe_monde_sans_population_hors_tranche", None, "A"),
                 (populated, "posture_enveloppe_capturee_hors_tranche", "A", "A"),
                 (changed, "enveloppe_tierce_sur_monde_protege_hors_tranche", "A", "A"))
        for state, code, world_owner, envelope_owner in cases:
            with self.subTest(code=code):
                # NBL-D105 (lot P3) : D15 là où la base refusait. A, seul camp en guerre (sa flotte, ou
                # le VI de son monde), prend l'enveloppe de B, qui passe en guerre ; N inhabité reste neutre.
                result = run(FIRE_A, state=state)
                self.assertEqual(record(result.final.worlds, "N").owner, world_owner)
                self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", envelope_owner, "N", 0, 0, 0, False))
                self.assertIn(("capture_flotte_vide", "FB", envelope_owner),
                              [(e.kind, e.subject, e.player) for e in result.events])
        protected = world_n(STATE, owner="B", population=10, cap=10, vi=1)
        settled = run(FIRE_A, state=protected)
        self.assertEqual(record(settled.final.fleets, "FB"), Fleet("FB", "B", "N", 0, 0, 0, True))
        self.assertFalse(any(e.kind == "neutralisation_flotte_vide" for e in settled.events))


    def test_stationary_group_empties_once_but_grouped_flight_is_still_excluded(self):
        state = avec(VOLLEY, profile=COMPLETE_PROFILE,
                        fleets=tuple(replace(f, vc=1, cargo_mp=1) if f.id == "FB" else f for f in VOLLEY.fleets))
        result = volley(A_TO_B, C_TO_B, state=state)
        self.assertEqual(result, volley(C_TO_B, A_TO_B, state=state))
        self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", None, "N", 0, 0, 0, False))
        self.assertEqual([(e.kind, e.target, e.amount) for e in result.events if e.subject == "FB"],
                         [("tir_concentre", None, 2), ("perte_vc_combat", None, 1),
                          ("perte_mp_combat", None, 1), ("neutralisation_flotte_vide", "N", None)])
        leave = Order("fuite", "B", Action.MOVE, "FB", "S")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        volley(A_TO_B, C_TO_B, leave, state=state)

    def test_previous_profiles_keep_their_guards_and_surviving_fleets_are_unchanged(self):
        for profile in (COMPLETE_PROFILE, COMPLETE_PROFILE, COMPLETE_PROFILE, COMPLETE_PROFILE):
            state = replace(STATE, profile=profile)
            with self.subTest(profile=profile.slice):
                # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
                run(FIRE_A, state=state)
                # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
                run(FIRE_A, MOVE, state=state)
                before = run(FIRE_A, MOVE, state=replace(BASE, profile=profile))
                after = run(FIRE_A, MOVE, state=replace(BASE, profile=COMPLETE_PROFILE))
                self.assertEqual(replace(before, profile=after.profile), after)

    def test_sqlite_publication_preserves_private_order_and_replays_neutral_envelope(self):
        now = H - TICK
        clock = lambda: now
        reports = (rapport(A_VIEW, (DetailedFleet("FB", "B", "N", 1, 1),)),
                   rapport(SMALL_B, (TotalFleet("FA", "A", "N", 18),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "combat.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE_A,)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 4, (MOVE,)).receipt)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertEqual(db.report("compte-B"), reports[1])
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-B", 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-B", 3), reports[1])
                self.assertEqual(db.report("compte-B", 4).knowledge.own_fleets, ())
                self.assertTrue(db.report("compte-A", 4).orders[0].applied)
                self.assertFalse(db.report("compte-B", 4).orders[0].applied)
                self.assertEqual(db.report("compte-B", 4).orders[0].phase, "14")
                later = open_next(db, 4, H + timedelta(days=1), "suite")
                self.assertEqual(record(later.fleets, "FB"), Fleet("FB", None, "N", 0, 0, 0, False))
                payload = capture_replay(db, 4)
                result = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), result)

    def test_ambiguous_envelope_refuses_the_entire_official_result(self):
        state = avec(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), STATE.fleets[1]))
        now = H - TICK
        clock = lambda: now
        reports = (rapport(A_VIEW, (DetailedFleet("FB", "B", "N", 1, 1),)),
                   rapport(SMALL_B, (TotalFleet("FA", "A", "N", 18),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "enveloppe.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE_A,)).receipt)
                now = H
                frozen = db.close(4)
                db.prepare_draws(4, {})
                # Avant le lot P3 (NBL-D105), la base refusait l'enveloppe d'un monde inhabité.
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                self.assertEqual(db.report("compte-A"), reports[0])
                self.assertEqual(db.report("compte-B"), reports[1])
                with self.assertRaises(PublicationError):
                    db.publish(4)
            # Reprise par le moteur corrigé : le même tour gelé se résout (D15 : A prend l'enveloppe FB)
            # puis se publie, sans doublon.
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                db.resolve(4)
                db.publish(4)
                own = db.report("compte-A", 4).knowledge.own_fleets
                self.assertIn(("FB", "N", 0, 0), [(f.id, f.world, f.vc, f.vt) for f in own])
