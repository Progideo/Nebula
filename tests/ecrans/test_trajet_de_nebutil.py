"""« F_12 -> 34 » choisit son trajet avec les critères de Nebutil, dans leur ordre (NBL-D505)."""

from types import SimpleNamespace
import unittest

from nebula.ecrans.legacy_paths import Routes
from nebula.partie.annexes import PlayerNote
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import TotalFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel


def details(owner, vp=0):
    return WorldDetails(owner, 10, 20, 0, 0, 0, vp, 0)


class PathTests(unittest.TestCase):
    """Du monde 1 au monde 9 : tout droit par 2, ou en deux mondes par 3 et 4."""

    def path(self, two, detour, *, dep=3, fleets=(), notes=None):
        def world(ident, links, turn, about):
            return WorldIntel(ident, turn, links, None, about)

        worlds = (world("1", ("2", "3"), 5, details("Ariane")), world("2", ("1", "9"), *two), world("3", ("1", "4"), *detour),
                  world("4", ("3", "9"), 5, details("Ariane")), world("9", ("2", "4"), 5, details("Boris", 50)))
        view = Knowledge("essai", "Ariane", 5, dep, worlds, (), ("Boris",))
        desk = SimpleNamespace(view=view, player_notes=notes or {}, report=SimpleNamespace(foreign_fleets=fleets))
        return Routes(desk).path("1", "9")

    def test_a_criteres_egaux_le_plus_court(self):
        self.assertEqual(self.path((5, details("Ariane")), (5, details("Ariane"))), ("2", "9"))

    def test_plutot_un_detour_qu_un_monde_absent_du_rapport(self):
        self.assertEqual(self.path((4, details("Ariane")), (5, details("Boris", 9))), ("3", "4", "9"))
        self.assertEqual(self.path((4, details("Ariane")), (5, details("Boris", 9)), dep=2), ("2", "9"))

    def test_moins_de_vaisseaux_puis_moins_de_mondes_d_autrui(self):
        both = (5, details("Boris", 3)), (5, details("Boris", 2))
        self.assertEqual(self.path(*both), ("3", "4", "9"))
        self.assertEqual(self.path(*both, fleets=(TotalFleet("7", None, "4", 1),)), ("2", "9"))  # Trois partout.
        self.assertEqual(self.path((5, details("Boris")), (5, details("Ariane"))), ("3", "4", "9"))

    def test_les_vaisseaux_d_un_ami_ne_comptent_pas(self):
        both = (5, details("Boris", 9)), (5, details("Ariane", 9))
        self.assertEqual(self.path(*both, notes={"Boris": PlayerNote(trust="allie")}), ("3", "4", "9"))
        both = (5, details("Boris", 9)), (5, details("Zoé"))
        self.assertEqual(self.path(*both, notes={"Boris": PlayerNote(trust="allie")}), ("2", "9"))

    def test_sans_trajet_connu(self):
        self.assertIsNone(self.path((5, details("Ariane")), (5, details("Ariane")), dep=1))


if __name__ == "__main__":
    unittest.main()
