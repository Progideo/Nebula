"""T09z-d : indicateur public E et formulaire de mise en valeur.

R02 § VI.6.2 pp. 33–35 (indicateur « visible par tous », ordre
`F_f E x VC P`), NBL-D31, D35, D39 et la maquette MEVA validée.
"""

from dataclasses import astuple
import unittest

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import BlackHoleIntel, MevaWorldDetails, WorldDetails, WorldIntel
from nebula.partie.order_choices import meva_places
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from tests.regles.test_explorer_meva_turn import STATE


WARNING = "Au-delà de {} places, tous les VC engagés seront perdus (D35)."


def plain(details):
    return WorldDetails(*astuple(details)[:8])


def prior(player, turn=3, worlds=()):
    fleets = {"A": ("FA",), "B": ("FB",), "C": ("FC",)}[player]
    return Knowledge(STATE.game, player, turn, 3, worlds, tuple(OwnFleet(f, "W1", 2, 0, 0) for f in fleets))


def report_of(result, player, worlds=()):
    return PublishedReport._from_candidate(project_report(result, prior(player, worlds=worlds)))


def view(count=3, *, seen=3, vc=3, extra=()):
    w1 = WorldIntel("W1", seen, ("A0", "H"), None, MevaWorldDetails(None, 10, 10, 0, 0, 0, 0, 0, count))
    return Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0"), BlackHoleIntel("H", 3), w1),
                     (OwnFleet("FA", "W1", vc, 1, 0), OwnFleet("FV", "W1", 0, 2, 0), *extra))


class MevaChoiceTests(unittest.TestCase):

    def test_places_come_only_from_the_fresh_indicator(self):
        self.assertEqual(meva_places(view(3), "W1"), 5)
        self.assertEqual(meva_places(view(10), "W1"), 0)
        self.assertIsNone(meva_places(view(3, seen=2), "W1"))
        self.assertIsNone(meva_places(view(), "A0"))

    def test_warning_wording_without_place(self):
        from nebula.ecrans.draft_html import meva_warning
        self.assertEqual(meva_warning(0), "Aucune place ne reste : tous les VC engagés seront perdus (D35).")
        self.assertEqual(meva_warning(1), "Au-delà de 1 place, tous les VC engagés seront perdus (D35).")


A, B = "compte-A", "compte-B"


if __name__ == "__main__":
    unittest.main()
