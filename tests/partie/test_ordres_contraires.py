"""Dans un texte, deux ordres contraires se départagent comme dans le programme d'origine (NBL-D505)."""

import unittest

from nebula.partie.draft_route import decode_path
from nebula.partie.order_conflicts import settled
from nebula.partie.order_text import read_line
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder


def order(text):
    fields = read_line(text).order
    amount = fields.get("quantite")
    values = ("o", "Ariane", Action(fields["action"]), fields.get("sujet", "Ariane"))
    if "chemin" in fields:
        return RouteOrder(*values, path=decode_path(fields["chemin"]))
    return Order(*values, fields.get("cible"), None if amount is None else int(amount))


def kept(*lines):
    return settled(COMPLETE_PROFILE, {number: order(text) for number, text in enumerate(lines, 1)})[:2]


class ConflictTests(unittest.TestCase):
    def test_le_premier_ordre_compte(self):
        for lines in (("VI M_1 * F_2", "VI M_1 * F_3"), ("VP M_1 * F_2", "VP M_1 * F_3"), ("F_1 * F_2", "F_1 MM 4"),
                      ("F_1 MM 4", "F_1 M 4 M 5"), ("F_1 C : Bob", "F_1 * F_2"), ("M_1 C : Bob", "M_1 C : Zoé"),
                      ("J:Bob", "J:Zoé"), ("F_1 C 2 P", "F_1 C 2 N")):
            with self.subTest(ordres=lines):
                orders, refused = kept(*lines)
                self.assertEqual((list(orders), list(refused)), ([1], [2]))
                self.assertIn("la première ligne compte", refused[2])

    def test_la_derniere_posture_ou_declaration_compte(self):
        for lines in (("F_1 P", "F_1 G"), ("A : Bob", "E : Bob"), ("C : Bob", "N : Bob")):
            with self.subTest(ordres=lines):
                orders, refused = kept(*lines)
                self.assertEqual((list(orders), list(refused)), ([2], [1]))
                self.assertIn("la dernière ligne compte", refused[1])
        self.assertEqual(kept("F_1 P", "F_1 G", "F_1 P")[1][1], "Cet ordre est déjà écrit à la ligne 3.")

    def test_les_cargaisons_s_additionnent(self):
        orders, refused = kept("F_1 C 2 MP", "F_2 C 9 MP", "F_1 C 3 MP", "F_1 D 4 MP", "F_1 D MP", "F_1 C 1 N", "F_1 C 1 C")
        self.assertEqual({number: found.amount for number, found in orders.items()}, {1: 5, 2: 9, 4: None, 6: 1, 7: 1})
        self.assertEqual(refused, {})

    def test_seule_la_ligne_de_trop_est_ecartee(self):
        orders, refused = kept("F_1 C 1 N", "F_1 C 1 C", "F_1 C 1 P")
        self.assertEqual((list(orders), list(refused)), ([1, 2], [3]))

    def test_de_quelle_ligne_depend_une_ligne_ecartee(self):
        lines = ("F_1 C : Bob", "F_1 * F_2", "F_1 MM 4", "F_2 C 2 MP", "F_2 C 3 MP")
        written = {number: order(text) for number, text in enumerate(lines, 1)}
        self.assertEqual(settled(COMPLETE_PROFILE, written).behind, {2: 1, 3: 1, 5: 4})

    def test_des_ordres_qui_vont_ensemble(self):
        lines = ("VI M_1 * F_2", "VP M_1 * F_2", "M_1 C 2 VI", "M_1 C 2 VI", "A : Bob", "C : Bob", "E : Zoé")
        self.assertEqual((len(kept(*lines)[0]), kept(*lines)[1]), (7, {}))
        self.assertEqual(kept("Z", "Z")[1], {2: "Cet ordre est déjà écrit à la ligne 1."})


if __name__ == "__main__":
    unittest.main()
