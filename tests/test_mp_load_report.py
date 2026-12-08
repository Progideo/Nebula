"""T09r : le rapport privé donne le chargement réalisé au poids 13."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Event, Fleet, MP_CONTENTION_PROFILE, MP_LOAD_REPORT_PROFILE, MpLoadOutcome, Order, Outcome
from nebula.durable import DurableGame
from nebula.knowledge import OwnMpLoadOutcome, OwnOutcome, project_report
from nebula.local_pilot import open_next
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, resolve, seeds
from test_merchant_reload_turn import run as settle
from test_mp_contention_turn import FORBIDDEN, INVITED, OWNER, initial, key
from test_pilot_end_to_end import request
from test_radar_projection import change
from test_research_turn import record
from test_treasure_fleet_depletion_turn import ESCORT, SHOT, SMALL, armed_state
from test_treasure_piracy_turn import CARRIER_N, STATE as PIRACY_STATE
from test_turns import H, TICK


A, B, C = "compte-A", "compte-B", "compte-C"


def market(stock):
    return replace(initial(stock), profile=MP_LOAD_REPORT_PROFILE)


def observed(result, state, player):
    sources = seeds(state)
    source = next(s for s in sources if s.knowledge.player == player)
    return project_report(result, source.knowledge, prior_names=source.known_names)


class MpLoadReport(TestCase):
    def assert_outcome(self, outcome, amount, *, reason=None):
        self.assertIs(type(outcome), MpLoadOutcome)
        self.assertEqual((outcome.phase, outcome.amount, outcome.applied, outcome.reason),
                         ("13", amount, bool(amount), reason))

    def assert_own_load(self, report, order, amount):
        own = record(report.orders, order.id)
        self.assertIs(type(own), OwnMpLoadOutcome)
        self.assertEqual((own.phase, own.amount, own.applied), ("13", amount, bool(amount)))

    def test_d29_realized_amount_is_the_only_information_added_to_each_private_order(self):
        state = market(5)
        result = settle(state, OWNER, INVITED, FORBIDDEN)
        self.assertEqual(tuple(event for event in result.events if event.kind == "chargement_mp"), (
            Event("13", "chargement_mp", INVITED.subject, "A", "B0", 2),
            Event("13", "chargement_mp", OWNER.subject, "B", "B0", 3),
        ))
        for order, amount, reason in (
            (OWNER, 3, None), (INVITED, 2, None), (FORBIDDEN, 0, "autorisation_chargement_mp_requise"),
        ):
            with self.subTest(player=order.player):
                self.assert_outcome(record(result.outcomes, order.id), amount, reason=reason)
                report = observed(result, state, order.player)
                self.assert_own_load(report, order, amount)
                self.assertEqual(tuple(item.id for item in report.orders), (order.id,))

    def test_an_empty_stock_and_a_lost_tie_report_zero_not_the_requested_amount(self):
        empty = market(0)
        result = settle(empty, OWNER)
        self.assert_outcome(record(result.outcomes, OWNER.id), 0, reason="aucune_mp_chargeable")
        self.assert_own_load(observed(result, empty, "B"), OWNER, 0)
        self.assertFalse(any(e.kind == "chargement_mp" for e in result.events))

        tied = market(1)
        reason = key(tied, "chargements_mp_joueurs")
        bids = replace(INVITED, amount=4), replace(OWNER, amount=4)
        result = settle(tied, *bids, source=lambda address, bound: {reason: 0}[address])
        self.assert_outcome(record(result.outcomes, OWNER.id), 0, reason="aucune_mp_chargeable")
        self.assert_own_load(observed(result, tied, "B"), OWNER, 0)
        self.assert_own_load(observed(result, tied, "A"), INVITED, 1)

    def test_report_quantity_is_not_final_stock_after_a_fleet_gift(self):
        ship = Fleet("transport-donne", "A", "A0", 0, 2, 1)
        base = market(5)
        state = replace(base, fleets=(*base.fleets, ship))
        load = Order("chargement-avant-le-don", "A", Action.LOAD_MP, ship.id, amount=3)
        gift = Order("don-de-la-flotte-chargee", "A", Action.GIFT_FLEET, ship.id, "B")
        unloading = Order("dechargement-independant", "C", Action.UNLOAD_MP, "C-vente", amount=1)
        starts = seeds(state, known={"A": ("B",)})
        result = resolve(state, (gift, load, unloading), starts)
        self.assertEqual(record(result.phase("13").fleets, ship.id).cargo_mp, 4)
        self.assertEqual(record(result.final.fleets, ship.id), replace(ship, owner="B", cargo_mp=2, peaceful=True))
        self.assert_outcome(record(result.outcomes, load.id), 3)
        self.assertIs(type(record(result.outcomes, gift.id)), Outcome)
        self.assertIs(type(record(result.outcomes, unloading.id)), Outcome)
        self.assertTrue(record(result.outcomes, gift.id).applied)
        a_view, b_view, c_view = (project_report(result, prior.knowledge, prior_names=prior.known_names)
                                  for prior in starts)
        self.assert_own_load(a_view, load, 3)
        self.assertFalse(any(f.id == ship.id for f in a_view.knowledge.own_fleets))
        self.assertEqual(record(b_view.knowledge.own_fleets, ship.id).cargo_mp, 2)
        self.assertEqual(b_view.orders, ())
        self.assertIs(type(record(c_view.orders, unloading.id)), OwnOutcome)

    def test_after_piracy_and_after_destruction_the_author_keeps_his_weight_13_result(self):
        victim = replace(CARRIER_N, cargo_mp=5)
        pirate = change(replace(PIRACY_STATE, profile=MP_LOAD_REPORT_PROFILE,
                                fleets=tuple(victim if f.id == victim.id else f for f in PIRACY_STATE.fleets)),
                        "N", mp=7)
        load = Order("chargement-avant-piratage", "B", Action.LOAD_MP, victim.id, amount=7)
        result = resolve(pirate, (load,))
        self.assertEqual(record(result.phase("13").fleets, victim.id).cargo_mp, 12)
        self.assertEqual((record(result.final.fleets, victim.id).owner,
                          record(result.final.fleets, victim.id).cargo_mp), ("A", 10))
        self.assert_outcome(record(result.outcomes, load.id), 7)
        self.assert_own_load(observed(result, pirate, "B"), load, 7)
        self.assertEqual(observed(result, pirate, "A").orders, ())

        victim = replace(SMALL, cargo_mp=0)
        destruction = change(replace(armed_state(victim, ESCORT), profile=MP_LOAD_REPORT_PROFILE,
                                     mp_loading_grants=(("A", "B"),)), "P", mp=2)
        load = Order("chargement-avant-les-tirs", "B", Action.LOAD_MP, victim.id, amount=2)
        result = resolve(destruction, (load, SHOT))
        self.assertEqual(record(result.phase("13").fleets, victim.id).cargo_mp, 2)
        emptied = record(result.final.fleets, victim.id)
        self.assertEqual((emptied.owner, emptied.vc, emptied.vt, emptied.cargo_mp), ("C", 0, 0, 0))
        self.assert_outcome(record(result.outcomes, load.id), 2)
        self.assert_own_load(observed(result, destruction, "B"), load, 2)
        self.assertEqual(observed(result, destruction, "C").orders, ())

    def test_existing_profiles_keep_the_unenriched_results(self):
        state = replace(market(5), profile=MP_CONTENTION_PROFILE)
        result = settle(state, OWNER, INVITED, FORBIDDEN)
        self.assertEqual(tuple((event.player, event.amount) for event in result.events
                               if event.kind == "chargement_mp"), (("A", 2), ("B", 3)))
        for order in (OWNER, INVITED, FORBIDDEN):
            outcome = record(result.outcomes, order.id)
            self.assertIs(type(outcome), Outcome)
            self.assertNotIn("amount", _checkpoint._encode_extra(outcome))
            own = record(observed(result, state, order.player).orders, order.id)
            self.assertIs(type(own), OwnOutcome)
            self.assertNotIn("amount", _checkpoint._encode_extra(own))

    def test_publication_restart_archive_and_replay_keep_only_the_players_realized_amount(self):
        state = replace(market(5), final_turn=5)
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "rapport-chargements.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(state), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                before = game.report(A, 3)
                for account, order in ((A, INVITED), (B, OWNER), (C, FORBIDDEN)):
                    self.assertEqual(game.submit(account, 4, (order,)).receipt.order_count, 1)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                result4 = game._read()[0]._publication._resolved[4].result
                web = create_app(game, enable_archive=True, clock=clock)
                self.assertEqual(request(web, "/rapport?tour=4", A)[0], "404 Not Found")
                self.assertEqual(request(web, "/archive", A)[0], "404 Not Found")

            with DurableGame.reopen(path, clock=clock) as game:
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                web = create_app(game, enable_archive=True, clock=clock)
                reports4 = tuple(game.report(account, 4) for account in (A, B, C))
                self.assertEqual(game.report(A, 3), before)
                for account, order, amount in ((A, INVITED, 2), (B, OWNER, 3), (C, FORBIDDEN, 0)):
                    page = self.page(web, "/rapport?tour=4", account)
                    status = "appliqué" if amount else "sans effet"
                    self.assertIn(f"<li>{order.id} · phase 13 · {status} · {amount} MP chargées</li>", page)
                    for other, value in ((INVITED, 2), (OWNER, 3), (FORBIDDEN, 0)):
                        if other != order:
                            self.assertNotIn(other.id, page)
                            self.assertNotIn(f"{value} MP chargées", page)

                open_next(game, 4, H + TICK, "rapport-chargement-5")
                self.assertIsNotNone(game.submit(B, 5, (OWNER,)).receipt)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                result5 = game._read()[0]._publication._resolved[5].result
                game.publish(5)
                self.assertEqual(tuple(game.report(account, 4) for account in (A, B, C)), reports4)
                self.assert_own_load(game.report(B, 5), OWNER, 0)
                self.assertIn("0 MP chargées", self.page(web, "/rapport?tour=5", B))
                self.assertIn("3 MP chargées", self.page(web, "/rapport?tour=4", B))
                archive = self.page(web, "/archive", B)
                self.assertIn('href="/rapport?tour=4"', archive)
                self.assertIn('href="/rapport?tour=5"', archive)
                self.assertNotIn("MP chargées", archive)
                dossier = tuple(capture_replay(game, turn) for turn in (4, 5))
            path.unlink()
            self.assertEqual(tuple(replay(package) for package in dossier), (result4, result5))

    def page(self, web, url, account):
        status, _, html = request(web, url, account)
        self.assertEqual(status, "200 OK", url)
        for identity in MEMBERS:
            self.assertNotIn(identity, html)
        return html

    def test_checkpoint_rejects_changes_to_the_weight_13_or_the_published_amount(self):
        state = market(5)
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "preuve-chargements.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(state), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit(A, 4, (INVITED,)).receipt)
                self.assertIsNotNone(game.submit(B, 4, (OWNER,)).receipt)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                _, _, pending_payload = game._read()
                game.publish(4)
                _, _, payload = game._read()

            for event_too, cargo_too in ((False, False), (True, False), (True, True)):
                decoded = json.loads(pending_payload)
                resolved = decoded["turns"][0]["result"]
                target = next(o for o in resolved["outcomes"] if o["player"] == "A" and o["phase"] == "13")
                self.assertEqual(target["amount"], 2)
                target["amount"] = 1
                if event_too:
                    # Deux valeurs mensongères concordantes ne suffisent pas :
                    # la hausse effective de la soute entre les phases est 2.
                    event = next(e for e in resolved["events"] if e["kind"] == "chargement_mp" and e["player"] == "A")
                    self.assertEqual(event["amount"], 2)
                    event["amount"] = 1
                if cargo_too:
                    # Montant, événement et soute concordent désormais. Le
                    # stock reste débité de cinq unités, et non de quatre.
                    phase = next(frame for frame in resolved["phases"] if frame["phase"] == "13")
                    fleet = next(f for f in phase["fleets"] if f["id"] == INVITED.subject)
                    self.assertEqual(fleet["cargo_mp"], 2)
                    fleet["cargo_mp"] = 1
                    self.assertEqual(next(w for w in phase["worlds"] if w["id"] == "B0")["mp"], 0)
                with self.subTest(event_modified=event_too, cargo_modified=cargo_too), self.assertRaisesRegex(
                    ValueError, "point_de_reprise_incoherent",
                ):
                    _checkpoint.restore(json.dumps(decoded), clock)

            decoded = json.loads(payload)
            report = next(r for r in decoded["turns"][0]["reports"] if r["knowledge"]["player"] == "A")
            target = next(o for o in report["orders"] if o["id"] == INVITED.id)
            self.assertEqual(target["amount"], 2)
            target["amount"] = 1
            with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                _checkpoint.restore(json.dumps(decoded), clock)
