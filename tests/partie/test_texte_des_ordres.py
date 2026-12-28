"""Un ordre s'écrit et se relit sous sa forme d'origine, dans un seul texte rangé par monde (NBL-D505)."""

import unittest

from nebula.partie.draft_route import decode_path
from nebula.partie.order_families import (
    DRAFT_ACTIONS, GENERAL_ORDERS, OPTIONAL_QUANTITY, REQUIRED_QUANTITY, TARGETED_ORDERS,
)
from nebula.partie.order_prefill import PrefillFacts, prefill
from nebula.partie.order_sections import revised
from nebula.partie.order_text import Shortcut, State, read_line, write_order
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnConvertFleet, OwnPosturedFleet, TotalFleet
from nebula.partie.known_worlds import NamedWorldIntel, WorldDetails, WorldIntel
from nebula.partie.player_report import OwnTreasure
from nebula.partie.publication import PublishedTreasureReport
from nebula.regles.orders import CATALOGUE, Action, Order, RouteOrder, WorldNameOrder
from nebula.regles.treasure_inventory import TreasureLocation


def example(action, amount=7):
    if action is Action.ROUTE:
        return RouteOrder("o", "Ariane", action, "12", path=("34", "56", "78"))
    if action is Action.NAME_WORLD:
        return WorldNameOrder("o", "Ariane", action, "12", name="L’été ; #2")
    target = None
    if action in TARGETED_ORDERS:
        player = action in GENERAL_ORDERS or action in (Action.GIFT_FLEET, Action.GIFT_WORLD)
        target = {Action.MEVA: "CM", Action.SPY: "4"}.get(action, 'Zoé "la; rouge"' if player else "34")
    return Order("o", "Ariane", action, "Ariane" if action in GENERAL_ORDERS else "12", target,
                 amount if action in REQUIRED_QUANTITY | OPTIONAL_QUANTITY else None)


def expected(order):
    """Les champs qu'un formulaire enverrait pour le même ordre."""
    fields = {"action": order.action.value, "sujet": order.subject, "cible": order.target,
              "quantite": None if order.amount is None else str(order.amount), "nom": getattr(order, "name", None)}
    if order.action in GENERAL_ORDERS:
        del fields["sujet"]
    return {name: value for name, value in fields.items() if value is not None}


class LineTests(unittest.TestCase):
    def test_chaque_ordre_se_relit_tel_qu_il_s_ecrit(self):
        for action in sorted(DRAFT_ACTIONS):
            for amount in (7, None) if action in OPTIONAL_QUANTITY else (7,):
                order = example(action, amount)
                read = read_line(f"  {write_order(order)} ; un commentaire")
                with self.subTest(ordre=write_order(order)):
                    self.assertIs(read.state, State.ORDER)
                    path = read.order.pop("chemin", None)
                    self.assertEqual(read.order, expected(order))
                    self.assertEqual(None if path is None else decode_path(path), getattr(order, "path", None))

    def test_deux_ordres_ne_s_ecrivent_jamais_pareil(self):
        self.assertEqual(len({write_order(example(action)) for action in DRAFT_ACTIONS}), len(DRAFT_ACTIONS))
        self.assertLessEqual(DRAFT_ACTIONS, CATALOGUE.keys())

    def test_les_facons_d_ecrire_de_nebutil(self):
        built = {"action": Action.BUILD_VC.value, "sujet": "12", "quantite": "3", "cible": "45"}
        for text in ("M_12 C 3 VC F_45", "M 12 C 3 VC F 45", "m12c3vcf45", "\tM_012 c 3 VC F_45 # vite"):
            self.assertEqual(read_line(text).order, built, text)
        one_step = {"action": Action.MOVE.value, "sujet": "117", "cible": "318"}
        for text in ("F 117 MM 318   ; F 117 -> 318 [dist = 1]", "F 117 M 318"):
            self.assertEqual(read_line(text).order, one_step, text)
        self.assertEqual(decode_path(read_line("F 1 M 2 M 3").order["chemin"]), ("2", "3"))
        self.assertEqual(read_line("M 12 C 2 E ia").order, read_line("M_12 C 2 E 9").order)
        self.assertEqual(read_line("a:bob").order, {"action": Action.DECLARE_ALLY.value, "cible": "bob"})

    def test_ce_qui_n_est_pas_encore_un_ordre(self):
        for text in ("", "   ", "; M_12 P", "# note", "@Begin Player 12", "@End"):
            self.assertIs(read_line(text).state, State.EMPTY, text)
        for text in ("?F_12 D MP", "M_12 C 30 ", "F_12 -> ", "F_ T x VC F_12", "F_3 T x VC F_12"):
            self.assertIs(read_line(text).state, State.TO_COMPLETE, text)
        for text in ("bonjour", "M_12 C 3 VC", "F_12 D", "M_12 = Nom", "F_12 MM", "A Boris", "12", '"'):
            self.assertIs(read_line(text).state, State.UNKNOWN, text)

    def test_raccourcis(self):
        self.assertEqual(read_line("F_12 -> 34 ; vite").shortcut, Shortcut(fleet="12", target="34"))
        self.assertEqual(read_line("f 12 ->md").shortcut, Shortcut(fleet="12"))
        self.assertEqual(read_line("@C : Boris").shortcut, Shortcut(player="Boris"))


class SectionTests(unittest.TestCase):
    TEXT = "; Monde 5 (@M_5@)\n; rapport\n\nM_5 C 3 VI\nF_8 -> \n\n# bilan\n\n; Autres ordres (@M_0@)"

    def test_un_ordre_ajoute_va_sous_son_monde(self):
        move = Order("o", "A", Action.MOVE, "8", "6")
        self.assertEqual(revised(self.TEXT, frozenset(), [("5", move)]), self.TEXT.replace("F_8 -> ", "F_8 MM 6"))
        build = Order("o", "A", Action.BUILD_VP, "5", None, 2)
        self.assertIn("F_8 -> \nM_5 C 2 VP\n\n# bilan", revised(self.TEXT, frozenset(), [("5", build)]))

    def test_une_rubrique_absente_est_creee_avant_les_autres_ordres(self):
        plunder, ban = Order("o", "A", Action.PLUNDER_WORLD, "9"), Order("o", "A", Action.SUPPRESS_AMBUSHES, "A")
        text = revised(self.TEXT, frozenset(), [("9", plunder), (None, ban)])
        self.assertLess(text.index("# bilan"), text.index("(@M_9@)"))
        self.assertLess(text.index("(@M_9@)\n\nM_9 P"), text.index("(@M_0@)"))
        self.assertTrue(text.endswith("(@M_0@)\n\nZ"))
        self.assertEqual(revised("", frozenset(), [(None, ban)]), "; Autres ordres (@M_0@)\n\nZ\n")

    def test_retirer_une_ligne_garde_les_autres(self):
        self.assertEqual(revised("un\ndeux\ntrois", frozenset({2}), []), "un\ntrois")


class PrefillTests(unittest.TestCase):
    """Une fin de partie écrite à la main : un monde à soi, un monde d'autrui, un monde ancien."""

    def setUp(self):
        own = NamedWorldIntel("28", 5, ("37", "241"), (7, 27), WorldDetails("Ariane", 39, 57, 4, 9, 6, 0, 2), name="Cythère")
        other = WorldIntel("37", 5, ("28",), None, WorldDetails("Boris", 10, 20, 0, 0, 0, 3, 0))
        old = WorldIntel("241", 2, ("28",), None, WorldDetails("Boris", 10, 20, 0, 0, 0, 3, 0))
        fleets = (OwnConvertFleet("45", "28", 1, 3, 2, False, 7, 1), OwnPosturedFleet("46", "28", 0, 0, 0, True))
        known = Knowledge("essai", "Ariane", 5, 2, (own, other, old), fleets, ("Boris",))
        foreign = (TotalFleet("9", None, "28", 6), DetailedFleet("10", "Boris", "37", 1, 2))
        piece = OwnTreasure("17", "La couronne d’or", TreasureLocation.WORLD, "28", "28")
        self.report = PublishedTreasureReport(known, foreign, own_treasures=(piece,))
        self.text = prefill(self.report, PrefillFacts(6, car=5, start="28", origins={"45": "37"}, names=("Boris",)))

    def test_le_rapport_en_commentaires(self):
        for line in ('; "Cythère"', '; Md_28  (37,241) "Ariane" [I=4]=2 P=39(57) MP=9(+6) [7,27]',
                     ";         T_17  <La couronne d’or>", ';        F_45   "Ariane" [2,7N,1C]=1+3T du M_37',
                     ';        F_46   ("Ariane")', ";        F_9     [?]=6?", '; M_37   (28) "Boris" [P=10(20)]=3',
                     ';        F_10   "Boris" [?]=1+2T', "; Joueurs que vous pouvez nommer : Boris",
                     "# Ariane                         : 3 VT + 3 VC (2 flottes)", "# neutre                         : 6 VC (1 flotte)"):
            self.assertIn(line, self.text.split("\n"))
        self.assertNotIn("Monde 241", self.text)  # Il n'est pas dans le rapport de ce tour.

    def test_les_propositions_n_ordonnent_rien(self):
        written = [line for line in self.text.split("\n") if read_line(line).state is not State.EMPTY]
        self.assertEqual(written, ["M_28 C 4 ", "?F_45 D MP", "?F_45 D N", "?F_45 D C", "?F_45 C MP", "F_45 -> ",
                                   "F_ T x VC F_46", "F_46 -> "])
        self.assertEqual({read_line(line).state for line in written}, {State.TO_COMPLETE})


if __name__ == "__main__":
    unittest.main()
