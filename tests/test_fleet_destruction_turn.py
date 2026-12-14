"""R02 III.4 / VII.1.6 / VII.4 : les vaisseaux, pas l'enveloppe, disparaissent."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CONCENTRATED_FIRE_PROFILE, FLEET_DESTRUCTION_PROFILE, FLEE_PROFILE, MINING_CONVENTIONS_PROFILE,
    MINING_PILOT_PROFILE, Fleet, Order, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, OwnFleet, TotalFleet, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport, PublicationError
from nebula.turns import Mode
from test_combat_tour import FIRE_A, FIRE_B, resolve
from test_concentrated_fire_turn import A_TO_B, C_TO_B, STATE as VOLLEY, run as volley
from test_flee_turn import A_VIEW, B_VIEW, MOVE, STATE as BASE
from test_mining_conventions_turn import mine_at
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_p3, before_p8


STATE = replace(BASE, profile=FLEET_DESTRUCTION_PROFILE,
                fleets=(BASE.fleets[0], replace(BASE.fleets[1], vc=1, vt=1, cargo_mp=3)))
SMALL_B = replace(B_VIEW, own_fleets=(OwnFleet("FB", "N", 1, 1, 3),))


def run(*orders, state=STATE):
    return resolve(orders, state)


def world_n(state, **details):
    return replace(state, worlds=tuple(replace(w, **details) if w.id == "N" else w for w in state.worlds))


class FleetDestructionTurn(unittest.TestCase):
    def test_last_vessels_and_cargo_are_lost_but_orbital_envelope_remains(self):
        result = run(FIRE_A)
        at_shot = record(result.phase("14").fleets, "FB")
        final = record(result.final.fleets, "FB")
        self.assertEqual(at_shot, Fleet("FB", "B", "N", 0, 0, 0, True))
        self.assertEqual(final, Fleet("FB", None, "N", 0, 0, 0, False))
        self.assertEqual(len(result.final.fleets), len(STATE.fleets))
        self.assertEqual(result.final.worlds, run().final.worlds)
        self.assertEqual(result.scores, run().scores)
        self.assertEqual([(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events], [
            ("tir_flotte", "FA", "A", "FB", None), ("perte_vc_combat", "FB", "B", "FA", 1),
            ("perte_vt_combat", "FB", "B", "FA", 1), ("perte_mp_combat", "FB", "B", "FA", 3),
            ("neutralisation_flotte_vide", "FB", "B", "N", None),
        ])

    def test_destroyed_fugitive_does_not_arrive_even_though_its_jump_is_valid(self):
        self.assertEqual(record(run(MOVE).final.fleets, "FB").world, "B0")
        result = run(FIRE_A, MOVE)
        self.assertEqual(result, run(MOVE, FIRE_A))
        self.assertEqual(record(result.phase("14").fleets, "FB"), Fleet("FB", "B", "N", 0, 0, 0, True))
        self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", None, "N", 0, 0, 0, False))
        outcomes = {item.id: item for item in result.outcomes}
        self.assertEqual((outcomes[MOVE.id].applied, outcomes[MOVE.id].reason), (False, "flotte_vide"))
        self.assertTrue(outcomes[FIRE_A.id].applied)
        self.assertFalse(any(e.kind in ("deplacement", "saut_trajet") for e in result.events))
        seen = (DetailedFleet("FB", "B", "N", 1, 1),)
        before = preview(A_VIEW, FLEET_DESTRUCTION_PROFILE, (FIRE_A,), foreign_fleets=seen)
        self.assertEqual(before.certain, ())
        self.assertNotIn(MOVE.id, repr(before))
        a, b = (project_report(result, view) for view in (A_VIEW, SMALL_B))
        self.assertIn(DetailedFleet("FB", None, "N", 0, 0), a.foreign_fleets)
        self.assertNotIn("cargo_mp", repr(a.foreign_fleets))
        self.assertEqual(b.knowledge.own_fleets, ())
        self.assertEqual(tuple((o.id, o.applied) for o in b.orders), ((MOVE.id, False),))
        self.assertEqual(a.knowledge.encounters, ())

    def test_two_fleets_empty_each_other_using_the_same_start_of_weight(self):
        state = replace(STATE, fleets=tuple(replace(f, vc=1, vt=0, cargo_mp=1) for f in STATE.fleets))
        counter = replace(FIRE_B, action=Action.CONDITIONAL_FIRE)
        result = run(FIRE_A, counter, state=state)
        self.assertEqual(result, run(counter, FIRE_A, state=state))
        self.assertEqual(result.final.fleets, (Fleet("FA", None, "N", 0, 0, 0, False),
                                               Fleet("FB", None, "N", 0, 0, 0, False)))
        self.assertEqual({o.id for o in result.outcomes if o.applied}, {FIRE_A.id, counter.id})
        self.assertEqual({(e.subject, e.target, e.amount) for e in result.events if e.kind == "perte_mp_combat"},
                         {("FA", "FB", 1), ("FB", "FA", 1)})

    def test_inherited_envelope_guards_and_unambiguous_existing_ownership(self):
        hostile = replace(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), STATE.fleets[1]))
        populated = world_n(hostile, owner="B", population=10, cap=10)
        # Des protections au sol comptent même si les flottes survivent en paix.
        changed = world_n(STATE, owner="A", population=10, cap=10, vi=1)
        cases = ((hostile, "enveloppe_monde_sans_population_hors_tranche", None, "A"),
                 (populated, "posture_enveloppe_capturee_hors_tranche", "A", "A"),
                 (changed, "enveloppe_tierce_sur_monde_protege_hors_tranche", "A", "A"))
        for state, code, world_owner, envelope_owner in cases:
            with self.subTest(code=code):
                with before_p3(state.profile), self.assertRaisesRegex(UnsupportedScenario, code):
                    run(FIRE_A, state=state)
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

    def test_initially_empty_target_and_mining_blockade_are_still_outside_slice(self):
        empty = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], vc=0, vt=0, cargo_mp=0)))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "combat_flotte_vide_hors_tranche"):
            run(FIRE_A, state=empty)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, state=empty)
        hostile = replace(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), STATE.fleets[1]))
        mining = mine_at(hostile, "N", possession=6, owner="B", population=10, cap=10, industries=1, mining_capacity=2)
        # NBL-D55 relève désormais la mine ; le tir qui vide la flotte de B change l'orbite relevée,
        # que NBL-D103 reprend : le tour va jusqu'à la capture, où l'enveloppe en paix de B était hors
        # tranche dans ce profil avant le lot P3 (NBL-D105).
        with before_p3(mining.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                               "posture_enveloppe_capturee_hors_tranche"):
            run(FIRE_A, state=mining)
        # Depuis NBL-D105 : A prend la mine (compteur 1, D09) et l'enveloppe de B, en guerre.
        taken = run(FIRE_A, state=mining)
        self.assertEqual((record(taken.final.worlds, "N").owner, record(taken.final.worlds, "N").possession_turns),
                         ("A", 1))
        self.assertEqual(record(taken.final.fleets, "FB"), Fleet("FB", "A", "N", 0, 0, 0, False))

    def test_stationary_group_empties_once_but_grouped_flight_is_still_excluded(self):
        state = replace(VOLLEY, profile=FLEET_DESTRUCTION_PROFILE,
                        fleets=tuple(replace(f, vc=1, cargo_mp=1) if f.id == "FB" else f for f in VOLLEY.fleets))
        result = volley(A_TO_B, C_TO_B, state=state)
        self.assertEqual(result, volley(C_TO_B, A_TO_B, state=state))
        self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", None, "N", 0, 0, 0, False))
        self.assertEqual([(e.kind, e.target, e.amount) for e in result.events if e.subject == "FB"],
                         [("tir_concentre", None, 2), ("perte_vc_combat", None, 1),
                          ("perte_mp_combat", None, 1), ("neutralisation_flotte_vide", "N", None)])
        leave = Order("fuite", "B", Action.MOVE, "FB", "S")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_non_isole_hors_tranche"):
            volley(A_TO_B, C_TO_B, leave, state=state)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        volley(A_TO_B, C_TO_B, leave, state=state)

    def test_previous_profiles_keep_their_guards_and_surviving_fleets_are_unchanged(self):
        for profile in (CONCENTRATED_FIRE_PROFILE, MINING_CONVENTIONS_PROFILE, MINING_PILOT_PROFILE, FLEE_PROFILE):
            state = replace(STATE, profile=profile)
            with self.subTest(profile=profile.slice):
                with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "combat_flotte_detruite_hors_tranche"):
                    run(FIRE_A, state=state)
                # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
                run(FIRE_A, state=state)
                with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_flotte_detruite_hors_tranche"):
                    run(FIRE_A, MOVE, state=state)
                # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
                run(FIRE_A, MOVE, state=state)
                before = run(FIRE_A, MOVE, state=replace(BASE, profile=profile))
                after = run(FIRE_A, MOVE, state=replace(BASE, profile=FLEET_DESTRUCTION_PROFILE))
                self.assertEqual(replace(before, profile=after.profile), after)

    def test_sqlite_publication_preserves_private_order_and_replays_neutral_envelope(self):
        now = H - TICK
        clock = lambda: now
        reports = (PublishedReport(A_VIEW, (DetailedFleet("FB", "B", "N", 1, 1),)),
                   PublishedReport(SMALL_B, (TotalFleet("FA", "A", "N", 18),)))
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
        state = replace(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), STATE.fleets[1]))
        now = H - TICK
        clock = lambda: now
        reports = (PublishedReport(A_VIEW, (DetailedFleet("FB", "B", "N", 1, 1),)),
                   PublishedReport(SMALL_B, (TotalFleet("FA", "A", "N", 18),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "enveloppe.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE_A,)).receipt)
                now = H
                frozen = db.close(4)
                db.prepare_draws(4, {})
                # Avant le lot P3 (NBL-D105), la base refusait l'enveloppe d'un monde inhabité.
                with before_p3(state.profile), self.assertRaisesRegex(
                        UnsupportedScenario, "enveloppe_monde_sans_population_hors_tranche"):
                    db.resolve(4)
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
