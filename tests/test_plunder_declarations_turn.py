"""R02 VII.3, VI.2.1 et A6 : PI/NPI et pillage du Pirate évincé."""

from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Event, FLEET_GIFT_PROFILE, FrozenOrdersWithNames, InvalidTurn, Order, PLUNDER_DECLARATIONS_PROFILE,
    PlunderedWorld, UnsupportedScenario, WorldNameOrder, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import preview, project_report
from nebula.local_pilot import next_snapshot, open_next
from nebula.publication import PlayerAccessDenied
from nebula.published_names import NamesFreeze
from nebula.turns import GameTurns, Mode, TurnFlowError
from test_piracy_turn import report_seed
from test_pirate_plunder_turn import PLUNDER, situation_pillage
from test_published_names_turn import MEMBERS, known
from test_research_turn import record
from test_turns import H, TICK


STATE = replace(situation_pillage(), profile=PLUNDER_DECLARATIONS_PROFILE, plunder_grants=())
CAPTURE = Order("prise-B", "B", Action.MOVE, "FB", "P")
PI = Order("pi-B", "B", Action.DECLARE_PLUNDERER, "B", "A")
NPI = Order("npi-B", "B", Action.REVOKE_PLUNDERER, "B", "A")
INVERSE = Order("pi-A", "A", Action.DECLARE_PLUNDERER, "A", "B")
THIRD = Order("pi-C", "C", Action.DECLARE_PLUNDERER, "C", "A")
NAME = WorldNameOrder("nom-A", "A", Action.NAME_WORLD, "P", name="nom refusé")


def published(state=STATE):
    observed = {"A": ("B",), "B": ("A",), "C": ("A",)}
    return tuple(replace(report_seed(state, player), known_names=known(player, observed[player], turn=state.turn - 1))
                 for player in sorted(observed))


def resolve(*orders, initial=STATE, sources=None):
    sources = tuple(report.known_names for report in published(initial)) if sources is None else sources
    binding = NamesFreeze.bind("a" * 64, sources, tuple(MEMBERS.values()), game=initial.game, turn=initial.turn)
    batch = FrozenOrdersWithNames(initial.game, initial.turn, initial.revision, orders, binding)
    return resolve_turn(initial, batch, lambda _key, bound: bound - 1)


class PlunderDeclarationsTests(unittest.TestCase):
    def test_pi_is_effective_at_weight_one_and_allows_only_the_lost_worlds_plunder(self):
        orders = (CAPTURE, PLUNDER, PI, NAME)
        result = resolve(*orders)
        self.assertEqual(result, resolve(*reversed(orders)))
        self.assertEqual(result.plunder_grants, (("B", "A"),))
        self.assertIn(Event("1", "declarer_pilleur", "A", "B"), result.events)
        self.assertTrue(record(result.outcomes, PI.id).applied)
        self.assertEqual(record(result.outcomes, PI.id).phase, "1")
        self.assertEqual((record(result.phase("capture").worlds, "P").owner,
                          record(result.phase("capture").worlds, "P").population), ("B", 30))
        pillaged = record(result.final.worlds, "P")
        self.assertEqual((pillaged.owner, pillaged.population, pillaged.plunder_count), ("B", 20, 1))
        self.assertTrue(record(result.outcomes, PLUNDER.id).applied)
        self.assertEqual(record(result.outcomes, NAME.id).reason, "nommage_monde_non_possede")
        self.assertEqual(dict(result.score("A").motives)["pillages"], 80)
        self.assertNotIn("pillages", dict(result.score("B").motives))

    def test_without_permission_wrong_direction_third_party_non_pirate_or_no_opening_ownership_fail(self):
        for orders, initial, source in (
            ((), STATE, None),
            ((INVERSE,), STATE, None),
            ((THIRD,), STATE, None),
            ((NPI,), replace(STATE, plunder_grants=(("B", "A"),)), None),
            ((PI,), replace(STATE, players=(replace(STATE.players[0], role="antiquaire"), *STATE.players[1:])), None),
            ((PI,), replace(STATE, worlds=tuple(replace(w, owner="C") if w.id == "P" else w for w in STATE.worlds)), None),
            ((PI,), STATE, (known("A", ("B",)), known("B"), known("C", ("A",)))),
        ):
            with self.subTest(orders=orders, initial=initial, source=source):
                result = resolve(CAPTURE, PLUNDER, *orders, initial=initial, sources=source)
                self.assertEqual(record(result.outcomes, PLUNDER.id).reason, "pillage_monde_non_possede")
                self.assertNotIsInstance(record(result.final.worlds, "P"), PlunderedWorld)
                self.assertNotIn("pillages", dict(result.score("A").motives))
                if orders == (NPI,):
                    self.assertEqual(result.plunder_grants, ())
                    self.assertIn(Event("1", "retirer_pilleur", "A", "B"), result.events)
                if source is not None:
                    self.assertEqual(record(result.outcomes, PI.id).reason, "destinataire_non_autorise")

    def test_two_individually_eligible_orders_are_explicitly_outside_scope_without_a_priority(self):
        new_owner_early = replace(PLUNDER, id="0-nouveau", player="B")
        former_owner_early = replace(PLUNDER, id="0-evince")
        for orders in ((CAPTURE, PI, PLUNDER, new_owner_early),
                       (CAPTURE, PI, former_owner_early, replace(new_owner_early, id="z-nouveau"))):
            for case in (orders, orders[::-1]):
                with self.assertRaisesRegex(UnsupportedScenario, "pillages_concurrents_hors_tranche"):
                    resolve(*case)
        owner_only = resolve(CAPTURE, PLUNDER, new_owner_early)  # Pas de PI : il ne reste qu’un candidat.
        self.assertTrue(record(owner_only.outcomes, new_owner_early.id).applied)
        self.assertFalse(record(owner_only.outcomes, PLUNDER.id).applied)
        self.assertEqual(dict(owner_only.score("B").motives)["pillages"], -40)

    def test_disallowed_destination_contradictory_declaration_bad_shape_and_older_profile(self):
        now = H - TICK
        game = GameTurns(MEMBERS, published(), clock=lambda: now, mode=Mode.AUTOMATED)
        game.open(STATE, H)
        for order, reason in ((replace(PI, target="C"), "destinataire_non_autorise"),
                              (replace(PI, target="B"), "destinataire_non_autorise"),
                              (replace(PI, subject="A"), "ordre_mal_forme_ou_non_autorise")):
            rejected = game.submit("compte-B", 4, (order,))
            self.assertIsNone(rejected.receipt)
            self.assertIn(reason, {d.code for d in rejected.review.diagnostics})
        opposed = game.submit("compte-B", 4, (PI, NPI))
        self.assertIsNone(opposed.receipt)
        self.assertIn("declarations_contradictoires", {d.code for d in opposed.review.diagnostics})
        self.assertEqual(preview(published()[1].knowledge, STATE.profile, (PI,)).conditional[0].conditions,
                         ("nom_publie_requis",))
        with self.assertRaisesRegex(InvalidTurn, "declarations_contradictoires"):
            resolve(PI, NPI)
        older = replace(STATE, profile=FLEET_GIFT_PROFILE, plunder_grants=None)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            resolve(PI, initial=older)
        with self.assertRaisesRegex(InvalidTurn, "declarations_pilleurs_invalides"):
            resolve(initial=replace(STATE, plunder_grants=(("B", "A"), ("B", "A"))))
        self.assertNotIn("plunder_grants", _checkpoint._encode_extra(older))
        self.assertNotIn("plunder_grants", _checkpoint._encode_extra(resolve(initial=older)))

    def test_private_permission_survives_sqlite_and_replays_after_publication(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pi-et-reprise.sqlite3"
            with DurableGame.create(path, MEMBERS, published(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertTrue(db.submit("compte-B", 4, (PI,)).review.accepted)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                for player, source in (("A", published()[0]), ("C", published()[2])):
                    without = project_report(resolve(), source.knowledge, prior_names=source.known_names)
                    self.assertEqual(db.report(f"compte-{player}", 4).orders, ())
                    self.assertEqual(db.report(f"compte-{player}", 4).knowledge.worlds, without.knowledge.worlds)
                    self.assertNotIn("plunder_grants", _checkpoint._encode_extra(db.report(f"compte-{player}", 4)))
                self.assertEqual(record(db.report("compte-B", 4).orders, PI.id).applied, True)
                following = next_snapshot(db, 4, "tour-5")
                deadline = H + timedelta(hours=1)
                self.assertEqual(following.plunder_grants, (("B", "A"),))
                with self.assertRaisesRegex(TurnFlowError, "declarations_pilleurs_differentes_du_resultat"):
                    db.open(replace(following, plunder_grants=()), deadline)
                open_next(db, 4, deadline, "tour-5")
                self.assertTrue(db.submit("compte-A", 5, (PLUNDER,)).review.accepted)
                self.assertTrue(db.submit("compte-B", 5, (CAPTURE,)).review.accepted)
                now = deadline
                db.close(5)
                db.prepare_draws(5, {})
                db.resolve(5)
                db.publish(5)
                self.assertTrue(record(db.report("compte-A", 5).orders, PLUNDER.id).applied)
                self.assertEqual(db.report("compte-B", 5).orders[0].id, CAPTURE.id)
                payload = capture_replay(db, 5)
                frozen_result = db._read()[0]._publication._resolved[5].result
            path.unlink()
        self.assertEqual(json.loads(payload)["dossier"]["instantane"]["plunder_grants"], [["B", "A"]])
        self.assertEqual(replay(payload), frozen_result)
