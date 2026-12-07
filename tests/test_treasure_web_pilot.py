"""Recette à deux joueurs, sans lancement de partie ni transport externe."""

from html import unescape
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action
from nebula.web import create_app
from test_own_treasure_publication import create_game, DIAMOND, FOREIGN, GROUND, NEUTRAL, STATE
from test_pilot_end_to_end import get_form, request
from test_turns import H, TICK


A, B = "compte-A", "compte-B"


def order_form(page, action, subject):
    for form in re.findall(r"<form\b.*?</form>", page, re.DOTALL):
        fields = {key: unescape(value) for key, value in re.findall(
            r'<input type="hidden" name="([^"]+)" value="([^"]*)">', form)}
        if (fields.get("operation") == "ajouter" and fields.get("action") == action.value
                and (fields.get("sujet") == subject or (f'value="{subject}"' in form and "sujet" not in fields))):
            return dict(fields, sujet=subject)
    raise AssertionError(f"Formulaire introuvable pour {action} et {subject}")


class TreasureWebPilot(unittest.TestCase):
    def test_only_complete_order_view_can_send_then_inventory_tracks_publication(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder, create_game(Path(folder) / "partie.sqlite", clock) as game:
            app = create_app(game, profile=STATE.profile, enable_submissions=True, enable_archive=True, clock=clock)
            report_path = "/rapport?tour=3&monde=N"
            status, _, report = request(app, report_path, B)
            self.assertEqual(status, "200 OK")
            own = game.report(B).own_treasures
            self.assertTrue(all(t.label in report for t in own if t.world == "N"))
            self.assertNotIn("Voir les autres", report)
            self.assertNotIn("Envoyer mes ordres", report)
            self.assertNotIn("Baguette brillant", report)
            self.assertNotIn(FOREIGN.id, report)
            self.assertNotIn(NEUTRAL.id, report)

            entry = f"/ordres?rapport=3&monde=N&tresor={GROUND[0].id}"
            for unknown in (FOREIGN.id, NEUTRAL.id, "introuvable"):
                self.assertEqual(request(app, f"/ordres?rapport=3&monde=N&tresor={unknown}", B)[0],
                                 "404 Not Found")
            partial = request(app, entry, B)[2]
            self.assertNotIn("Envoyer mes ordres", partial)
            load = order_form(partial, Action.LOAD_TREASURE, GROUND[0].id)
            rejects = [request(app, "/ordres", B, dict(load, sujet=unknown, cible="FA"))
                       for unknown in (FOREIGN.id, NEUTRAL.id, "introuvable")]
            self.assertEqual(rejects[0], rejects[1])
            self.assertEqual(rejects[0], rejects[2])
            self.assertEqual(rejects[0][0], "404 Not Found")
            self.assertEqual(request(app, "/ordres", B, dict(load, cible="FA"))[0], "303 See Other")

            other_world = request(app, "/ordres?rapport=3&monde=H", B)[2]
            move = order_form(other_world, Action.MOVE, "FD")
            self.assertEqual(request(app, "/ordres", B, dict(move, cible="N"))[0], "303 See Other")
            complete = request(app, f"/ordres?rapport=3&tresor={GROUND[0].id}", B)[2]
            self.assertEqual(complete.count("Envoyer mes ordres"), 1)
            create = complete.index(f'value="{Action.LOAD_TREASURE.value}"')
            listing = complete.index("Mes ordres du tour")
            send = complete.index("Envoyer mes ordres")
            self.assertLess(create, listing)
            self.assertLess(listing, send)
            self.assertIn('data-monde="H"', complete[listing:send])
            self.assertIn('data-monde="N"', complete[listing:send])

            fields, _ = get_form(complete, field="verifier")
            denied = request(app, "/depot", B, {k: v for k, v in fields.items() if k != "vue_integrale"})
            self.assertNotEqual(denied[0], "200 OK")
            self.assertIsNone(game.receipt(B, 4))
            status, _, verify = request(app, "/depot", B, fields)
            self.assertEqual(status, "200 OK")
            confirmation, _ = get_form(verify, field="confirmation_envoi")
            self.assertIsNone(game.receipt(B, 4))
            self.assertEqual(request(app, "/depot", B, confirmation)[0], "303 See Other")
            self.assertEqual(game.receipt(B, 4).order_count, 2)

            now = H
            game.close(4)
            game.prepare_draws(4, {})
            game.resolve(4)
            self.assertEqual(request(app, "/rapport?tour=4&monde=N", A)[0], "404 Not Found")
            game.publish(4)
            current_a = request(app, "/rapport?tour=4&monde=N", A)[2]
            current_b = request(app, "/rapport?tour=4&monde=N", B)[2]
            self.assertIn("Statue ancienne", current_a)
            self.assertNotIn("Statue ancienne", current_b)
            archived_b = request(app, report_path, B)[2]
            self.assertIn("Statue ancienne", archived_b)
            self.assertNotIn("Envoyer mes ordres", archived_b)
            self.assertNotIn("Envoyer mes ordres", request(app, "/ordres?rapport=3", B)[2])
            self.assertNotIn(DIAMOND.id, current_a)
