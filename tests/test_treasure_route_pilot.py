"""Dépôt, publication et rejeu d'une route portant un trésor privé."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Event
from nebula.durable import DurableGame
from nebula.knowledge import WorldIntel
from nebula.local_pilot import next_snapshot
from nebula.publication import PublishedTreasureReport
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_pilot_end_to_end import deposit_form, get_form, request
from test_research_turn import record
from test_route_forms_web import href
from test_treasure_route_turn import CARRIER, GROUND, ON_BOARD, ROUTE, STATE
from test_turns import H, TICK


B, C = "compte-B", "compte-C"
INITIAL = replace(STATE, final_turn=5)
AT_DESTINATION = replace(GROUND, holder="R")


def known_route_reports():
    a, b, c = seeds(INITIAL)
    # Le rapport précédent de B attestait la sortie de P vers R sans
    # attester la situation actuelle à R ni afficher la flotte de C.
    worlds = tuple(WorldIntel("P", seen_turn=3, links=("N", "R")) if w.id == "P" else w for w in b.knowledge.worlds)
    return a, replace(b, knowledge=replace(b.knowledge, worlds=(*worlds, WorldIntel("R")))), c


class TreasureRoutePilot(unittest.TestCase):
    def page(self, app, route, account, expected="200 OK"):
        status, _, html = request(app, route, account)
        self.assertEqual(status, expected, route)
        self.assertTrue(all(identity not in html for identity in MEMBERS))
        return html

    def test_confirmed_web_route_survives_restart_and_next_turn_unloads_at_arrival(self):
        now = H - TICK

        def clock():
            return now

        def web(game):
            return create_app(game, enable_submissions=True, enable_archive=True, clock=clock)

        with TemporaryDirectory() as folder:
            path = Path(folder) / "itineraire.sqlite"
            with DurableGame.create(path, MEMBERS, known_route_reports(), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(INITIAL, H)) as game:
                app = web(game)
                departure = self.page(app, "/rapport?tour=3&monde=N", B)
                self.assertIn("Petit diamant", departure)
                orders = self.page(app, href(departure, "Préparer un ordre ici"), B)
                route = self.page(app, href(orders, "Préparer un itinéraire pour FB"), B)
                route = self.page(app, href(route, "Ajouter l’étape P"), B)
                route = self.page(app, href(route, "Ajouter l’étape R"), B)
                fields, _ = get_form(route, operation="ajouter", action=Action.ROUTE.value)
                self.assertEqual(json.loads(fields["chemin"]), ["P", "R"])
                self.assertNotIn("Envoyer mes ordres", route)
                self.assertEqual(request(app, "/ordres", B, fields)[0], "303 See Other")
                full_draft = self.page(app, "/ordres", B)
                self.assertIn("Itinéraire FB · N → P → R", full_draft)
                confirm, _ = deposit_form(app, B)
                self.assertIsNone(game.receipt(B, 4))
                self.assertEqual(request(app, "/depot", B, confirm)[0], "303 See Other")
                self.assertEqual(game.receipt(B, 4).order_count, 1)
                now = H
                batch = game.close(4)
                self.assertEqual(tuple((o.player, o.action, o.subject, o.path) for o in batch.engine_batch.orders),
                                 (("B", Action.ROUTE, "FB", ROUTE.path),))
                game.prepare_draws(4, {})
                game.resolve(4)
                route_result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(record(route_result.final.fleets, "FB"), replace(CARRIER, world="R"))
                self.assertEqual(route_result.treasures, (ON_BOARD,))
                self.page(app, "/rapport?tour=4&monde=R", B, "404 Not Found")

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), batch)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                app = web(game)
                b_r4, c_r4 = (game.report(account, 4) for account in (B, C))
                self.assertIs(type(b_r4), PublishedTreasureReport)
                self.assertEqual(tuple((t.id, t.world, t.holder) for t in b_r4.own_treasures),
                                 ((ON_BOARD.id, "R", "FB"),))
                self.assertFalse(c_r4.own_treasures)
                self.assertTrue(any(f.id == "FB" and f.world == "R" for f in c_r4.foreign_fleets))
                c_html = self.page(app, "/rapport?tour=4&monde=R", C)
                self.assertNotIn("Petit diamant", c_html)
                self.assertNotIn(ON_BOARD.id, c_html)
                self.assertNotIn("Itinéraire FB", c_html)

                future = next_snapshot(game, 4, "itineraire-tresor-r5")
                self.assertEqual(future.treasures, (ON_BOARD,))
                self.assertEqual(record(future.fleets, "FB").world, "R")
                game.open(future, H + TICK)
                arrival = self.page(app, "/rapport?tour=4&monde=R", B)
                self.assertIn("Petit diamant", arrival)
                unload = self.page(app, href(arrival, "Décharger sur le monde"), B)
                fields, _ = get_form(unload, operation="ajouter", action=Action.UNLOAD_TREASURE.value)
                self.assertEqual(fields["sujet"], ON_BOARD.id)
                self.assertEqual(request(app, "/ordres", B, fields)[0], "303 See Other")
                confirm, _ = deposit_form(app, B)
                self.assertEqual(request(app, "/depot", B, confirm)[0], "303 See Other")
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                drop_result = game._read()[0]._publication._resolved[5].result
                self.assertIn(Event("10", "dechargement_tresor", ON_BOARD.id, "B", "R"), drop_result.events)
                self.assertEqual(drop_result.treasures, (AT_DESTINATION,))
                game.publish(5)
                self.assertEqual(game.report(B, 4), b_r4)
                self.assertEqual(game.report(C, 4), c_r4)
                self.assertFalse(game.report(B, 5).own_treasures)
                self.assertNotIn("Petit diamant", self.page(app, "/rapport?tour=5&monde=R", B))
                self.assertIn("Petit diamant", self.page(app, "/rapport?tour=5&monde=R", C))
                self.assertEqual(game.report(C, 5).score.total, 14)
                self.assertEqual(game.report(B, 5).score.total, 30)
                proofs = tuple(capture_replay(game, number) for number in (4, 5))

            path.unlink()
            self.assertEqual(tuple(map(replay, proofs)), (route_result, drop_result))
