"""Chaque joueur a un numéro qui ne change jamais et ne suit pas l’ordre alphabétique (NBL-D506)."""

import unittest

from nebula.partie.order_text import read_line, write_order
from nebula.partie.player_numbers import player_numbers
from nebula.regles.orders import Action, Order

PLAYERS = ("Ariane", "Boris", "Cléo", "Zoé")


class NumberTests(unittest.TestCase):
    def test_de_un_au_nombre_de_joueurs_quel_que_soit_leur_ordre(self):
        numbers = player_numbers("essai", PLAYERS)
        self.assertEqual(sorted(numbers.values()), [1, 2, 3, 4])
        self.assertEqual(numbers, player_numbers("essai", reversed(PLAYERS)))
        self.assertEqual(numbers, {"Ariane": 2, "Boris": 1, "Cléo": 4, "Zoé": 3})  # Figés : un tour joué les cite.

    def test_l_ordre_change_d_une_partie_a_l_autre(self):
        self.assertGreater(len({player_numbers(f"partie {n}", PLAYERS)["Zoé"] for n in range(20)}), 2)

    def test_un_ordre_ecrit_le_numero_et_garde_le_nom_en_commentaire(self):
        for action, text in ((Action.DECLARE_ALLY, "A : 3 ; Zoé"), (Action.GIFT_FLEET, "F_12 C : 3 ; Zoé")):
            written = write_order(Order("o", "Ariane", action, "12", "Zoé"), {"Zoé": 3})
            self.assertEqual(written, text)
            self.assertEqual(read_line(written).order["cible"], "3")


if __name__ == "__main__":
    unittest.main()
