"""Rappels d'interface sur connaissance publiée, indépendants de l'arbitrage."""

from dataclasses import replace
from types import SimpleNamespace
import unittest

from nebula._send_checks import reminders_of, send_reminders
from nebula.coloniser import Action, Order
from nebula.knowledge import ActiveIndustryMineDetails, OwnFleet, WorldDetails, WorldIntel
from test_coloniser_n import VIEW_A


class SendChecksTests(unittest.TestCase):
    def test_reminders_ignore_old_foreign_and_known_inactive_industries(self):
        local = WorldDetails(VIEW_A.player, 10, 10, 3, 5, 0, 0, 0)
        inactive = ActiveIndustryMineDetails(VIEW_A.player, 10, 10, 3, 5, 2, 0, 0, 2, "empereur", 0)
        view = replace(VIEW_A, worlds=(
            WorldIntel("FA", VIEW_A.turn, details=local),
            WorldIntel("Mine", VIEW_A.turn, details=inactive),
            WorldIntel("Sans MP", VIEW_A.turn, details=replace(local, mp=0)),
            WorldIntel("Ancien", VIEW_A.turn - 1, details=local),
            WorldIntel("Adverse", VIEW_A.turn, details=replace(local, owner="B")),
        ), own_fleets=(OwnFleet("FA", "FA", 1, 0, 0), OwnFleet("FB", "FA", 1, 0, 0)))
        research = Order("recherche", VIEW_A.player, Action.RESEARCH_DEP, "FA", amount=1)
        transfer = Order("transfert", VIEW_A.player, Action.TRANSFER_VC, "FA", "FB", 1)
        self.assertEqual(send_reminders(view, ()), (
            "Flotte FA sans ordre.", "Flotte FB sans ordre.", "Monde FA : industries sans ordre de production.",
        ))
        self.assertEqual(send_reminders(view, (research,)), ("Flotte FA sans ordre.", "Flotte FB sans ordre."))
        self.assertEqual(send_reminders(view, (transfer,)), ("Monde FA : industries sans ordre de production.",))
        self.assertEqual(send_reminders(view, (research, transfer)), ())
        protection = Order("conversion", VIEW_A.player, Action.CONVERT_VI_TO_INDUSTRY, "FA", amount=1)
        self.assertIn("Monde FA : industries sans ordre de production.", send_reminders(view, (protection,)))

    def test_ordres_reconnus_par_les_rappels(self):
        """Robots, mise en valeur et trésors sont aussi des ordres (NBL-D415)."""
        world = WorldIntel("FA", VIEW_A.turn, details=WorldDetails(VIEW_A.player, 10, 10, 3, 5, 0, 0, 0))
        view = replace(VIEW_A, worlds=(world,), own_fleets=(OwnFleet("F1", "FA", 2, 0, 0), OwnFleet("F2", "FA", 0, 0, 0)))
        kept = lambda action, subject, target=None, amount=None, pieces=(): [
            (r.kind, r.subject, r.empty) for r in reminders_of(view, (Order("o", VIEW_A.player, action, subject, target, amount),), pieces)]
        first, empty, production = ("flotte", "F1", False), ("flotte", "F2", True), ("monde", "FA", False)
        self.assertEqual(kept(Action.BUILD_ROBOTS, "FA", amount=3), [first, empty])
        self.assertEqual(kept(Action.MEVA, "F1", amount=2), [empty, production])
        self.assertEqual(kept(Action.LOAD_TREASURE, "t1", "F1"), [empty, production])
        self.assertEqual(kept(Action.UNLOAD_TREASURE, "t1", pieces=(SimpleNamespace(id="t1", holder="F1"),)), [empty, production])

