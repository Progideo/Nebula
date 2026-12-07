"""Les fiches et les dépôts de trésor ne lisent que la projection publiée."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import Action, Fleet, Order, TREASURE_WEB_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet
from nebula.publication import PlayerAccessDenied, PublishedTreasureReport, seed_treasure_reports
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from test_ali_intelligence_turn import MEMBERS, STATE as BASE, seeds
from test_turns import H, TICK


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
NOUNS = ("statue", "épée", "monnaie", "couronne", "arche", "croix", "machine", "potion",
         "graine", "serpe", "flûte", "coupe")
GROUND = tuple(OrdinaryTreasure(f"sol-{i:02}", WORLD, "N", noun, "ancien")
               for i, noun in enumerate(NOUNS))
DIAMOND = SpecialTreasurePiece("diamant-propre", FLEET, "FB", SpecialTreasure.SMALL_DIAMOND)
FOREIGN = OrdinaryTreasure("secret-adverse", FLEET, "FA", "baguette", "brillant")
NEUTRAL = OrdinaryTreasure("secret-neutre", FLEET, "FN", "flûte", "perdu")
STOCK = tuple(sorted((*GROUND, DIAMOND, FOREIGN, NEUTRAL), key=lambda t: t.id))
STATE = replace(BASE, profile=TREASURE_WEB_PROFILE, treasures=STOCK, fleets=(
    *BASE.fleets, Fleet("FD", "B", "H", 1, 0, 0, peaceful=True), Fleet("FN", None, "N", 0, 0, 0, peaceful=False),
))


def source_reports(state):
    reports = seeds(state)
    b = replace(reports[1], foreign_fleets=(
        DetailedFleet("FA", "A", "N", 2, 0), DetailedFleet("FN", None, "N", 0, 0),
    ))
    return reports[0], b, reports[2]


def create_game(path, clock, state=STATE):
    return DurableGame.create(path, MEMBERS, source_reports(state), clock=clock, mode=Mode.AUTOMATED,
                              first_turn=(state, H))


class OwnTreasurePublicationTests(unittest.TestCase):
    def test_inventory_is_complete_individual_and_independent_of_hidden_treasures(self):
        # Ne changer ni les supports ni le score propre du joueur qui observe.
        variant = replace(STATE, treasures=tuple(sorted((
            replace(t, id="autre-secret-adverse", noun="anneau") if t == FOREIGN
            else replace(t, id="autre-secret-neutre", adjective="brillant") if t == NEUTRAL
            else t for t in STOCK
        ), key=lambda t: t.id)))
        own, others = [], []
        with TemporaryDirectory() as folder:
            for i, state in enumerate((STATE, variant)):
                with create_game(Path(folder) / f"partie-{i}.sqlite", lambda: H - TICK, state) as game:
                    own.append(game.report("compte-B"))
                    others.append(game.report("compte-A"))
                    self.assertEqual(game.report("compte-C").own_treasures, ())
        self.assertEqual(own[0], own[1])
        self.assertNotEqual(others[0].own_treasures, others[1].own_treasures)
        self.assertIs(type(own[0]), PublishedTreasureReport)
        self.assertEqual({t.id for t in own[0].own_treasures}, {DIAMOND.id, *(t.id for t in GROUND)})
        self.assertEqual(own[0].museum_worlds, ("N",))
        self.assertTrue(any(t.label == "Statue ancienne" and t.world == "N" for t in own[0].own_treasures))

    def test_direct_deposits_do_not_turn_the_treasure_selection_into_a_probe(self):
        with TemporaryDirectory() as folder, create_game(Path(folder) / "partie.sqlite", lambda: H - TICK) as game:
            for secret in (FOREIGN.id, NEUTRAL.id, "id-inexistant"):
                for action, target in ((Action.LOAD_TREASURE, "FA"), (Action.UNLOAD_TREASURE, None)):
                    order = Order("identique", "B", action, secret, target)
                    answer = game.submit("compte-B", 4, (order,))
                    self.assertIsNone(answer.receipt)
                    self.assertEqual(tuple(d.code for d in answer.review.diagnostics), ("ordre_tresor_indisponible",))
            for target in ("FB", "FD", "FN", "flotte-inconnue"):
                order = Order("identique", "B", Action.LOAD_TREASURE, DIAMOND.id, target)
                answer = game.submit("compte-B", 4, (order,))
                self.assertIsNone(answer.receipt)
                self.assertEqual(tuple(d.code for d in answer.review.diagnostics), ("ordre_tresor_indisponible",))

    def test_transfer_changes_inventory_and_museum_only_on_publication(self):
        now = H - TICK
        clock = lambda: now
        load = Order("transfert", "B", Action.LOAD_TREASURE, GROUND[0].id, "FA")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "partie.sqlite"
            with create_game(path, clock) as game:
                previous = game.report("compte-B")
                self.assertIsNotNone(game.submit("compte-B", 4, (load,)).receipt)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(game.report("compte-B"), previous)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 4)
                game.publish(4)
                self.assertEqual(game.report("compte-B", 3), previous)
                self.assertEqual(game.report("compte-B", 4).museum_worlds, ())
                a_report = game.report("compte-A", 4)
                received = next(t for t in a_report.own_treasures if t.id == GROUND[0].id)
                self.assertEqual((received.holder, received.world, received.location), ("FA", "N", FLEET))
                self.assertNotIn(NEUTRAL.id, {t.id for t in a_report.own_treasures})
                self.assertNotIn(GROUND[0].id, {t.id for t in game.report("compte-B", 4).own_treasures})
                _, _, payload = game._read()

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.report("compte-A", 4), a_report)
                self.assertEqual(game.report("compte-B", 3), previous)
            for section in ("initial_reports", "turn_reports"):
                decoded = json.loads(payload)
                reports = (decoded[section] if section == "initial_reports"
                           else decoded["turns"][0]["reports"])
                # Une fausse pièce sur un support propre reste indétectable par
                # un simple contrôle du support. On lie le rapport au résultat.
                next(r for r in reports if r["knowledge"]["player"] == "B")["own_treasures"][0]["label"] = "Faux"
                with self.assertRaises(ValueError):
                    _checkpoint.restore(json.dumps(decoded), clock)

    def test_same_piece_can_be_unloaded_then_loaded_by_its_published_owner(self):
        now = H - TICK
        with TemporaryDirectory() as folder, create_game(Path(folder) / "partie.sqlite", lambda: now) as game:
            unload = Order("largage", "B", Action.UNLOAD_TREASURE, DIAMOND.id)
            load = Order("chargement", "B", Action.LOAD_TREASURE, DIAMOND.id, "FA")
            self.assertIsNotNone(game.submit("compte-B", 4, (unload, load)).receipt)
            now = H
            game.close(4)
            game.prepare_draws(4, {})
            game.resolve(4)
            game.publish(4)
            outcomes = {order.id: order.applied for order in game.report("compte-B", 4).orders}
            self.assertEqual(outcomes, {"largage": True, "chargement": True})
            self.assertTrue(any(t.id == DIAMOND.id and t.holder == "FA"
                                for t in game.report("compte-A", 4).own_treasures))

    def test_previously_supplied_bootstrap_must_match_snapshot(self):
        reports = seed_treasure_reports(STATE, source_reports(STATE))
        altered = replace(reports[1], own_treasures=tuple(t for t in reports[1].own_treasures if t.id != DIAMOND.id))
        with self.assertRaisesRegex(ValueError, "amorce_tresors_non_rattachee"):
            seed_treasure_reports(STATE, (reports[0], altered, reports[2]))
