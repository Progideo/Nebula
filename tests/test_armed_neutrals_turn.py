"""R02 VII.2 et VII.4 : le neutre armé compte à la capture."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    ARMED_NEUTRALS_PROFILE, NEUTRAL_PROTECTED_ENVELOPES_PROFILE,
    Action, Event, Fleet, Order, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet, preview
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from test_neutral_protected_envelopes_turn import EMPTY, NEUTRAL, situation
from test_plunder_declarations_turn import MEMBERS, published, resolve
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


DONOR = Fleet("donneuse", "B", "N", 2, 1, 0)
GIVE = Order("transfert-B", "B", Action.TRANSFER_VC, DONOR.id, NEUTRAL.id, 1)


def orbit(*fleets, owner="B", population=5, vi=0, vp=0):
    state = situation(population=population, vi=vi, vp=vp)
    return replace(change(state, "N", owner=owner, industries=0, active=0),
                   profile=ARMED_NEUTRALS_PROFILE, fleets=fleets)


class ArmedNeutralsTests(unittest.TestCase):
    def test_transfer_at_weight_11_can_make_the_neutral_camp_take_the_world(self):
        for action, ship in ((Action.TRANSFER_VC, "vc"), (Action.TRANSFER_VT, "vt")):
            with self.subTest(ship=ship):
                initial = orbit(DONOR, EMPTY, NEUTRAL)
                order = replace(GIVE, action=action)
                result = resolve(order, initial=initial)
                self.assertEqual(record(result.phase("8").fleets, NEUTRAL.id), NEUTRAL)
                armed = replace(NEUTRAL, **{ship: 1})
                self.assertEqual(record(result.phase("11").fleets, NEUTRAL.id), armed)
                self.assertEqual(record(result.final.fleets, NEUTRAL.id), armed)
                self.assertEqual(record(result.final.fleets, EMPTY.id), replace(EMPTY, owner=None, peaceful=False))
                self.assertEqual(record(result.final.fleets, DONOR.id),
                                 replace(DONOR, **{ship: getattr(DONOR, ship) - 1}))
                self.assertEqual(record(result.final.worlds, "N"), replace(record(initial.worlds, "N"), owner=None))
                self.assertIn(Event("capture", "capture_ordinaire", "N", None, "B"), result.events)
                self.assertTrue(record(result.outcomes, order.id).applied)
                self.assertEqual(result.draws, ())

    def test_disputed_and_protected_orbits_leave_neutral_armed_fleets_intact(self):
        neutral = replace(NEUTRAL, vt=1)
        war = replace(DONOR, peaceful=False)
        for vc, vt, own_protections, owner, pop, expected in (
            (2, 0, 0, "B", 5, None), (0, 1, 1, "B", 5, "B"),
            (0, 1, 0, None, 0, None), (0, 1, 0, None, 5, None),
        ):
            with self.subTest(vc=vc, vt=vt, protection=own_protections, owner=owner, pop=pop):
                initial = orbit(replace(war, vc=vc, vt=vt), neutral, EMPTY,
                                owner=owner, population=pop, vi=own_protections)
                result = resolve(initial=initial)
                self.assertEqual(record(result.phase("capture").worlds, "N").owner, expected)
                self.assertEqual(record(result.final.fleets, NEUTRAL.id), neutral)
                self.assertIsNone(record(result.final.fleets, EMPTY.id).owner)
                self.assertEqual(resolve(initial=replace(initial, fleets=initial.fleets[::-1])), result)

    def test_piracy_counts_neutral_fleet_and_does_not_reopen_world_capture(self):
        neutral = replace(NEUTRAL, vc=1, vt=1)
        for vc, expected in ((5, None), (6, "A")):
            initial = orbit(Fleet("pirate", "A", "N", vc, 0, 0, peaceful=False), neutral, owner=None)
            result = resolve(initial=initial)
            self.assertEqual(record(result.phase("capture").fleets, NEUTRAL.id), neutral)
            self.assertEqual(record(result.phase("piratage").fleets, NEUTRAL.id), replace(neutral, owner=expected))
            self.assertIsNone(record(result.final.worlds, "N").owner)

    def test_guard_legacy_and_invalid_neutral_fleets(self):
        initial = orbit(DONOR, NEUTRAL)
        previous = replace(initial, profile=NEUTRAL_PROTECTED_ENVELOPES_PROFILE)
        with self.assertRaisesRegex(ValueError, "transfert_vaisseaux_ou_orbite_invalide"):
            resolve(GIVE, initial=previous)
        for bad in (replace(NEUTRAL, peaceful=True), replace(NEUTRAL, vt=True),
                    replace(NEUTRAL, vc=1, cargo_mp=1), replace(NEUTRAL, vc=-1)):
            with self.subTest(bad=bad), self.assertRaisesRegex(UnsupportedScenario, "flotte_neutre_non_vide"):
                resolve(initial=replace(initial, fleets=(DONOR, bad)))
        with self.assertRaisesRegex(UnsupportedScenario, "flotte_neutre_non_vide"):
            resolve(initial=replace(previous, fleets=(DONOR, replace(NEUTRAL, vc=1))))

    def test_deposit_requires_own_donor_and_published_neutral_in_same_orbit(self):
        initial = orbit(DONOR, NEUTRAL)
        own = published(initial)[1].knowledge
        seen = TotalFleet(NEUTRAL.id, None, "N", 0)
        self.assertTrue(preview(own, initial.profile, (GIVE,), foreign_fleets=(seen,)).review.accepted)
        for foreign in ((), (replace(seen, world="H"),)):
            self.assertFalse(preview(own, initial.profile, (GIVE,), foreign_fleets=foreign).review.accepted)
        self.assertFalse(preview(own, NEUTRAL_PROTECTED_ENVELOPES_PROFILE, (GIVE,),
                                 foreign_fleets=(seen,)).review.accepted)
        forged = replace(GIVE, subject=NEUTRAL.id, target=DONOR.id)
        self.assertFalse(preview(own, initial.profile, (forged,), foreign_fleets=(seen,)).review.accepted)

    def test_publication_after_reopen_and_replay_do_not_make_neutral_a_player(self):
        initial = orbit(DONOR, NEUTRAL)
        reports = list(published(initial))
        reports[1] = replace(reports[1], foreign_fleets=(TotalFleet(NEUTRAL.id, None, "N", 0),))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "arbitrage.sqlite3"
            with DurableGame.create(path, MEMBERS, tuple(reports), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(initial, H)) as db:
                self.assertTrue(db.submit("compte-B", 4, (GIVE,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-B", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                own, other = (db.report(f"compte-{name}", 4) for name in ("B", "C"))
                self.assertTrue(record(own.orders, GIVE.id).applied)
                self.assertEqual(own.knowledge.encounters, ())
                self.assertNotIn(NEUTRAL.id, own.known_names.names)
                self.assertIsNone(record(own.foreign_fleets, NEUTRAL.id).owner)
                self.assertFalse(any(f.id == NEUTRAL.id for f in own.knowledge.own_fleets))
                self.assertFalse(any(f.id == NEUTRAL.id for f in other.foreign_fleets))
                self.assertEqual(other.orders, ())
                result = db._read()[0]._publication._resolved[4].result
                dossier = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(dossier), result)
