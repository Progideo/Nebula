"""Les rappels montrés avant l'envoi des ordres, calculés sur le seul rapport publié."""

from types import SimpleNamespace
import unittest

from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.send_checks import reminders_of
from nebula.regles.orders import Action, Order
from tests.aides.parties import avec
from tests.regles.test_tour_de_colonisation import VIEW_A


class SendChecksTests(unittest.TestCase):

    def test_ordres_reconnus_par_les_rappels(self):
        """Robots, mise en valeur et trésors sont aussi des ordres (NBL-D415)."""
        world = WorldIntel("FA", VIEW_A.turn, details=WorldDetails(VIEW_A.player, 10, 10, 3, 5, 0, 0, 0))
        view = avec(VIEW_A, worlds=(world,), own_fleets=(OwnFleet("F1", "FA", 2, 0, 0), OwnFleet("F2", "FA", 0, 0, 0)))
        kept = lambda action, subject, target=None, amount=None, pieces=(): [
            (r.kind, r.subject, r.empty) for r in reminders_of(view, (Order("o", VIEW_A.player, action, subject, target, amount),), pieces)]
        first, empty, production = ("flotte", "F1", False), ("flotte", "F2", True), ("monde", "FA", False)
        self.assertEqual(kept(Action.BUILD_ROBOTS, "FA", amount=3), [first, empty])
        self.assertEqual(kept(Action.MEVA, "F1", amount=2), [empty, production])
        self.assertEqual(kept(Action.LOAD_TREASURE, "t1", "F1"), [empty, production])
        self.assertEqual(kept(Action.UNLOAD_TREASURE, "t1", pieces=(SimpleNamespace(id="t1", holder="F1"),)), [empty, production])
