"""NBL-D414 : la fiche d'un monde en icônes garde tous les ordres du dépôt et s'ouvre sans script."""

from collections import Counter
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import partie_complete_mesure as pm
import parties_entieres_mesure as whole
from nebula._board_icons import _BY_ACTION
from nebula._board_web import Board
from nebula._deposit_html import _time
from nebula._world_panel import _SHORT, world_panel
from nebula.annexes import Annexes
from nebula.coloniser import Action
from nebula.durable_drafts import DurableDraftStore

MOVES = {Action.MOVE, Action.ROUTE}


def forms(page):
    """(action, sujet) de chaque formulaire d'ordre."""
    found = set()
    for form in re.findall(r"<form.*?</form>", page, re.S):
        fields = dict(re.findall(r'name="(action|sujet)" value="([^"]*)"', form))
        if "action" in fields:
            found.add((fields["action"], unescape(fields.get("sujet", ""))))
    return found


class PanelTests(unittest.TestCase):
    """Des fiches tirées d'une vraie partie à sept classes, sur plusieurs tours."""

    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.panels, advance = [], pm.Game.advance  # (poste, monde, page)

        def look(game, seed):
            root = Path(folder.name) / str(len(cls.panels))
            root.mkdir()
            now = game.now[0]
            board = Board(game.app, DurableDraftStore.create(root / "ordres"), Annexes.open(root / "carnet", clock=lambda: now), None, lambda: now)
            for player in game.state.players:
                desk = board.desk("", "c-" + player.id)
                cls.panels += [(desk, w, world_panel(desk, w)) for w in desk.view.worlds]
            return advance(game, seed)

        with patch.object(pm.Game, "advance", look):
            whole.play(41, 1, turns=4)

    def test_tous_les_ordres_restent_accessibles(self):
        seen = Counter()
        for desk, world, page in self.panels:
            self.assertTrue(desk.open)
            for choice in desk.offers(world.id):
                seen[choice.action] += 1
                if choice.action in MOVES:
                    self.assertIn(f"trajet={choice.subject}", page)
                elif (choice.action.value, choice.subject) not in forms(page):
                    # Une flotte vide du groupe : ses ordres viennent en la choisissant.
                    self.assertIn(f"flotte={choice.subject}", page)
                    self.assertIn((choice.action.value, choice.subject), forms(world_panel(desk, world, fleet=choice.subject)))
        self.assertGreater(len(seen), 50)

    def test_chaque_ordre_a_son_mot_et_son_icone(self):
        for desk, world, _ in self.panels:
            for action in {c.action for c in desk.offers(world.id)} - MOVES:
                self.assertIn(action, _SHORT)
                self.assertIn(action, _BY_ACTION)

    def test_ouverture_sans_script(self):
        for _, _, page in self.panels:
            ids = re.findall(r' id="([^"]+)"', page)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertLessEqual({t for t in re.findall(r'<label[^>]* for="([^"]+)"', page)}, set(ids))
            self.assertEqual(re.findall(r'<input type="radio" name="piece"[^>]* id="([^"]+)" checked>', page), ["p-aucune"])
            self.assertNotRegex(page, r"<[^>]+ (style|on\w+)=")

    def test_monde_qui_n_est_pas_au_joueur(self):
        """Les ordres d'un monde qui n'est pas au joueur le disent, et sa production n'est pas montrée."""
        shown = 0
        for desk, world, page in self.panels:
            if world.details is not None and world.details.owner != desk.view.player:
                self.assertNotIn('id="jauge"', page)
                if (Action.VP_TO_VI.value, world.id) in forms(page):
                    self.assertIn("Ces ordres ne valent que si le monde devient le vôtre", page)
                    shown += 1
        self.assertGreater(shown, 0)

    def test_flotte_choisie_ouverte(self):
        desk, world, fleet = next((d, w, f) for d, w, _ in self.panels for f in d.view.own_fleets if f.world == w.id)
        page = world_panel(desk, world, fleet=fleet.id)
        self.assertIn(f'id="p-f{fleet.id}" checked', page)
        self.assertNotIn('id="p-aucune" checked', page)

    def test_heure_sans_microsecondes(self):
        self.assertIn(">2026-12-25 10:30:05 UTC<", _time(datetime(2026, 12, 25, 10, 30, 5, 123456, tzinfo=timezone.utc)))


if __name__ == "__main__":
    unittest.main()
