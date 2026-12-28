"""Aucun changement de rangement ne modifie le résultat d'un tour (voir `parties_temoins.py`)."""

import json
import unittest

from tests.aides.parties_temoins import FICHIER, PARTIES, jouer, nom


class PartiesTemoinsTests(unittest.TestCase):
    def test_les_parties_temoins_donnent_le_meme_resultat(self):
        attendu = json.loads(FICHIER.read_text(encoding="utf-8"))
        self.assertEqual(sorted(attendu), sorted(map(nom, PARTIES)))
        for partie in PARTIES:
            with self.subTest(partie=nom(partie)):
                obtenu = jouer(*partie)
                ecarts = [tour for tour, (a, b) in enumerate(zip(attendu[nom(partie)], obtenu), 1) if a != b]
                self.assertEqual((len(obtenu), ecarts), (len(attendu[nom(partie)]), []), "premiers tours qui diffèrent")


if __name__ == "__main__":
    unittest.main()
