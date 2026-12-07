"""D19 : dépassement du CAR lors du cadeau et du piratage de flotte."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CARGO_OWNERSHIP_PROFILE, Event, FrozenOrdersWithNames, Order, PLUNDER_DECLARATIONS_PROFILE,
    UnsupportedScenario, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import project_report
from nebula.publication import PlayerAccessDenied
from nebula.published_names import NamesFreeze, PublishedNames
from nebula.turns import Mode
from test_piracy_turn import report_seed, situation
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK


PLAYERS = tuple("ABC")
MEMBERS = {f"compte-{who}": who for who in PLAYERS}
GIFT = Order("cadeau", "A", Action.GIFT_FLEET, "FA", "B")
REVERSE_GIFT = Order("cadeau-B", "B", Action.GIFT_FLEET, "FB", "C")
LOSS = "perte_mp_changement_proprietaire"


def situation_overflow(*, gift, cargo, recipient_car=1, attacker_vc=3, profile=CARGO_OWNERSHIP_PROFILE):
    state = situation(attacker_vc, ready=not gift)
    donor, recipient, fleet, site = ("A", "B", "FA", "P") if gift else ("B", "A", "FB", "N")
    players = tuple(replace(p, car=recipient_car if p.id == recipient else 2)
                    if p.id in (donor, recipient) else p for p in state.players)
    fleets = tuple(replace(f, vc=0, vt=1, cargo_mp=cargo, peaceful=False) if f.id == fleet else f
                   for f in state.fleets)
    fleets = tuple(f if f.id == fleet else replace(f, cargo_mp=0) for f in fleets)
    worlds = tuple(replace(w, mp=7) if w.id == site else w for w in state.worlds)
    return replace(state, profile=profile, plunder_grants=(), players=players, fleets=fleets, worlds=worlds)


def published(initial):
    names = {"A": ("B",), "B": ("C",), "C": ()}
    return tuple(replace(report_seed(initial, who), known_names=PublishedNames(
        initial.game, initial.turn - 1, who, names[who])) for who in PLAYERS)


def run(initial, orders=()):
    binding = NamesFreeze.bind("a" * 64, tuple(report.known_names for report in published(initial)), PLAYERS,
                               game=initial.game, turn=initial.turn)
    batch = FrozenOrdersWithNames(initial.game, initial.turn, initial.revision, orders, binding)
    return resolve_turn(initial, batch, no_draw)


class OwnershipCargoTurnTests(unittest.TestCase):
    def test_two_mp_in_one_car2_transport_keep_only_one_after_change_to_car1(self):
        for gift in (True, False):
            with self.subTest(gift=gift):
                state = situation_overflow(gift=gift, cargo=2)
                result = run(state, (GIFT,) if gift else ())
                ident, old_owner, new_owner, site = ("FA", "A", "B", "P") if gift else ("FB", "B", "A", "N")
                before, phase = ("piratage", "17") if gift else ("16", "piratage")
                prior = record(result.phase(before).fleets, ident)
                self.assertEqual((prior.owner, prior.vc, prior.vt, prior.cargo_mp), (old_owner, 0, 1, 2))
                expected = replace(prior, owner=new_owner, peaceful=gift, cargo_mp=1)
                self.assertEqual(record(result.phase(phase).fleets, ident), expected)
                self.assertEqual(record(result.final.fleets, ident), expected)
                self.assertEqual(record(result.phase(phase).worlds, site).mp, 7)
                self.assertEqual(record(result.final.worlds, site).mp, 7)
                self.assertEqual([event for event in result.events if event.kind == LOSS],
                                 [Event(phase, LOSS, ident, new_owner, amount=1)])
                self.assertEqual(result.draws, ())

    def test_exact_capacity_less_cargo_or_higher_car_are_unchanged_and_legacy_still_refuses(self):
        for gift in (True, False):
            orders = (GIFT,) if gift else ()
            ident = "FA" if gift else "FB"
            for cargo, capacity in ((1, 1), (0, 1), (2, 3)):
                with self.subTest(gift=gift, cargo=cargo, capacity=capacity):
                    state = situation_overflow(gift=gift, cargo=cargo, recipient_car=capacity)
                    result = run(state, orders)
                    self.assertEqual(record(result.final.fleets, ident).cargo_mp, cargo)
                    self.assertNotIn(LOSS, {event.kind for event in result.events})
            legacy = situation_overflow(gift=gift, cargo=2, profile=PLUNDER_DECLARATIONS_PROFILE)
            reason = "cargaison_cadeau_hors_tranche" if gift else "cargaison_piratage_hors_tranche"
            with self.assertRaisesRegex(UnsupportedScenario, reason):
                run(legacy, orders)

    def test_no_overflow_without_a_transfer_or_failed_gift_after_piracy(self):
        declined = situation_overflow(gift=True, cargo=2)
        result = run(declined, (replace(GIFT, target="C"),))
        self.assertEqual(record(result.outcomes, GIFT.id).reason, "destinataire_non_autorise")
        self.assertEqual(record(result.final.fleets, "FA").cargo_mp, 2)
        self.assertNotIn(LOSS, {event.kind for event in result.events})
        not_pirated = situation_overflow(gift=False, cargo=2, attacker_vc=2)
        result = run(not_pirated)
        self.assertEqual(record(result.final.fleets, "FB").cargo_mp, 2)
        self.assertNotIn(LOSS, {event.kind for event in result.events})

        pirate = situation_overflow(gift=False, cargo=2)
        result = run(pirate, (REVERSE_GIFT,))
        self.assertEqual(record(result.outcomes, REVERSE_GIFT.id).reason, "flotte_non_possedee")
        self.assertEqual(record(result.final.fleets, "FB").owner, "A")
        self.assertEqual([event for event in result.events if event.kind == LOSS],
                         [Event("piratage", LOSS, "FB", "A", amount=1)])

    def test_raw_loss_is_not_in_player_reports_and_recipient_only_sees_final_cargo(self):
        for gift in (True, False):
            with self.subTest(gift=gift):
                states = tuple(situation_overflow(gift=gift, cargo=cargo) for cargo in (1, 2))
                orders = (GIFT,) if gift else ()
                def projections(state):
                    result = run(state, orders)
                    return tuple(project_report(result, report.knowledge, prior_names=report.known_names)
                                 for report in published(state))
                at_capacity, with_loss = map(projections, states)
                self.assertEqual(at_capacity, with_loss)
                recipient, ident = (with_loss[1], "FA") if gift else (with_loss[0], "FB")
                self.assertEqual(record(recipient.knowledge.own_fleets, ident).cargo_mp, 1)

    def test_both_transitions_publish_after_sqlite_reopen_and_replay_without_the_database(self):
        for gift in (True, False):
            with self.subTest(gift=gift), TemporaryDirectory() as folder:
                state = situation_overflow(gift=gift, cargo=2)
                path = Path(folder) / "cargaison.sqlite3"
                now = H - TICK
                clock = lambda: now
                with DurableGame.create(path, MEMBERS, published(state), clock=clock, mode=Mode.AUTOMATED,
                                        first_turn=(state, H)) as db:
                    if gift:
                        self.assertTrue(db.submit("compte-A", state.turn, (GIFT,)).review.accepted)
                    now = H
                    db.close(state.turn)
                    db.prepare_draws(state.turn, {})
                    db.resolve(state.turn)
                    with self.assertRaises(PlayerAccessDenied):
                        db.report("compte-A", state.turn)
                with DurableGame.reopen(path, clock=clock) as db:
                    db.publish(state.turn)
                    account, ident = ("compte-B", "FA") if gift else ("compte-A", "FB")
                    report = db.report(account, state.turn)
                    self.assertEqual(record(report.knowledge.own_fleets, ident).cargo_mp, 1)
                    result = db._read()[0]._publication._resolved[state.turn].result
                    payload = capture_replay(db, state.turn)
                path.unlink()
                self.assertEqual(replay(payload), result)
