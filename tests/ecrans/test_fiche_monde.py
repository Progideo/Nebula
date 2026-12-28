"""La fiche d'un monde en icônes garde tous les ordres du dépôt et s'ouvre sans script (NBL-D414)."""

from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.ecrans.board_icons import _BY_ACTION
from nebula.ecrans.board_web import Board
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.draft_list import order_row
from nebula.ecrans.suggestions import owned_worlds
from nebula.ecrans.world_panel import _SHORT, world_panel
from nebula.partie.annexes import Annexes
from nebula.partie.durable_drafts import DurableDraftStore
from nebula.regles.orders import Action, Order
from tests.aides import partie_complete_mesure as mesure, parties_entieres_mesure as whole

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
        cls.panels, advance = [], mesure.Game.advance  # (poste, monde, page)

        def look(game, seed):
            root = Path(folder.name) / str(len(cls.panels))
            root.mkdir()
            now = game.now[0]
            board = Board(game.app, DurableDraftStore.create(root / "ordres"), Annexes.open(root / "carnet", clock=lambda: now), None, lambda: now)
            for player in game.state.players:
                desk = board._desks.desk("", "c-" + player.id)
                cls.panels += [(desk, w, world_panel(desk, w)) for w in desk.view.worlds]
            return advance(game, seed)

        with patch.object(mesure.Game, "advance", look):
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
            self.assertEqual(re.findall(r'<input type="radio" name="piece"[^>]* id="([^"]+)"[^>]* checked>', page), ["p-aucune"])
            self.assertNotRegex(page, r"<[^>]+ (style|on\w+)=")

    def test_monde_qui_n_est_pas_au_joueur(self):
        """Ses ordres disent qu'ils ne valent que s'il est pris, même sur un monde inconnu ; sa production n'est pas montrée."""
        shown = Counter()
        for desk, world, page in self.panels:
            if world.id in {w.id for w in owned_worlds(desk.view)}:
                self.assertNotIn("Ces ordres ne valent que si", page)
                continue
            self.assertNotIn('id="jauge"', page)
            others = page.partition('<div class="detail d-autres">')[2].partition("</h3>")[2]
            if (Action.NAME_WORLD.value, world.id) in forms(others):
                self.assertRegex(others, r'(?s)^.{0,400}?<p class="condition">Ces ordres ne valent que si le monde devient le vôtre')
                shown[world.details is None] += 1
        self.assertEqual(set(shown), {False, True})

    def prepared(self, desk, *orders):
        return replace(desk, draft=replace(desk.draft, orders=orders))

    def offer(self, action, amount=1, keep=lambda desk, world, choice: True):
        """Une fiche où cet ordre est proposé, avec un premier ordre de ce genre."""
        for desk, world, _ in self.panels:
            for choice in desk.offers(world.id):
                if choice.action is action and keep(desk, world, choice):
                    target = choice.targets[0] if choice.targets else None
                    return desk, world, Order("a", desk.view.player, action, choice.subject, target, amount)
        self.fail(action)

    def most(self, page, ident):
        found = re.search(rf'id="{ident}">.*?<div class="saisie-ordre"(?: data-max="(\d+)")?>', page, re.S)
        return int(found[1] or 0)

    def test_max_retire_ce_qui_est_deja_engage(self):
        desk, world, order = self.offer(Action.TRANSFER_VC_TO_VP, keep=lambda d, w, c: any(f.id == c.subject and f.vc > 2 for f in d.view.own_fleets))
        stock = next(f.vc for f in desk.view.own_fleets if f.id == order.subject)
        ident = f"o-f{order.subject}-{Action.TRANSFER_VC_TO_VI.value}"
        self.assertEqual(self.most(world_panel(desk, world), ident), stock)
        self.assertEqual(self.most(world_panel(self.prepared(desk, replace(order, amount=2)), world), ident), stock - 2)

    def test_max_de_recherche_s_arrete_au_dernier_niveau(self):
        desk, world, order = self.offer(Action.RESEARCH_RAD, keep=lambda d, w, c: w.id in {x.id for x in owned_worlds(d.view)})
        category, terms, credit = desk.research[Action.RESEARCH_RAD]
        near = {Action.RESEARCH_RAD: (category, terms, replace(credit, level=terms.maximum - 1, retained_up=1))}
        room, ident = terms.cost - 1, f"o-monde-{Action.RESEARCH_RAD.value}"
        with patch.object(type(desk), "research", property(lambda _: near)):
            self.assertEqual(self.most(world_panel(desk, world), ident), room)
            for ready in (1, room):  # Préparées sur un autre monde : le niveau est au joueur.
                elsewhere = self.prepared(desk, replace(order, subject="ailleurs", amount=ready))
                self.assertEqual(self.most(world_panel(elsewhere, world), ident), room - ready)

    def test_ordres_prepares_lisibles_apres_la_cloture(self):
        desk, world, order = self.offer(Action.PLUNDER_WORLD, amount=None)
        ready = self.prepared(desk, order)
        self.assertRegex(world_panel(ready, world), r'for="p-autres"[^>]*>.*?<span class="badge">1<')
        self.assertIn('id="p-aucune" aria-label="Aucun détail"', world_panel(ready, world))
        self.assertIn("<span>Enlever</span>", order_row(ready, order))  # Le mot reste, même à côté d'une icône.
        closed = world_panel(replace(ready, open=False), world)
        self.assertIn('data-ordre="a"', closed)
        self.assertNotIn("Enlever", closed)

    def test_un_groupe_d_ordres_par_detail(self):
        """Sans script, Tab ne s'arrête que sur le bouton coché d'un groupe : deux détails n'en partagent aucun."""
        for _, _, page in self.panels:
            groups = [set(re.findall(r'type="radio" name="(ordre-[^"]+)"', part)) for part in page.split('<div class="detail')[1:]]
            self.assertTrue(all(len(g) <= 1 for g in groups))
            names = [n for g in groups for n in g]
            self.assertEqual(len(names), len(set(names)))

    def test_flotte_choisie_ouverte(self):
        desk, world, fleet = next((d, w, f) for d, w, _ in self.panels for f in d.view.own_fleets if f.world == w.id)
        page = world_panel(desk, world, fleet=fleet.id)
        self.assertIn(f'id="p-f{fleet.id}" checked', page)
        self.assertNotIn('id="p-aucune" checked', page)

    def test_heure_sans_microsecondes(self):
        self.assertIn(">2026-12-25 10:30:05 UTC<", _time(datetime(2026, 12, 25, 10, 30, 5, 123456, tzinfo=timezone.utc)))


if __name__ == "__main__":
    unittest.main()
