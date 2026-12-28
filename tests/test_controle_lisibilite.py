"""Le contrôle de lisibilité voit ce qui empire et refuse d'allonger la liste des écarts tolérés."""
import ast
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))

import controle_lisibilite as controle  # noqa: E402


class DifferencesTests(unittest.TestCase):
    TOLERATED = {"fichier trop long": {"a.py": 900}, "ruff C901": {"a.py": 2}}

    def test_un_fichier_qui_grossit_ou_un_nouvel_ecart_sont_signales(self):
        found = {"fichier trop long": {"a.py": 901}, "ruff C901": {"a.py": 2, "b.py": 1}}
        worse, better = controle.differences(found, self.TOLERATED)
        self.assertEqual((len(worse), better), (2, []))

    def test_un_progres_doit_etre_enregistre(self):
        worse, better = controle.differences({"fichier trop long": {"a.py": 700}}, self.TOLERATED)
        self.assertEqual((worse, len(better)), ([], 2))

    def test_deplacer_du_code_ne_change_pas_le_total(self):
        moved = {"fichier trop long": {"c.py": 900}, "ruff C901": {"c.py": 2}}
        self.assertEqual(controle.growing_rules(moved, self.TOLERATED), [])
        moved["ruff C901"]["a.py"] = 1
        self.assertEqual(controle.growing_rules(moved, self.TOLERATED), ["ruff C901"])

    def test_couper_un_geant_est_un_progres(self):
        self.assertEqual(controle.growing_rules({"fichier trop long": {"a.py": 501, "b.py": 520}}, self.TOLERATED), [])


class MeasureTests(unittest.TestCase):
    def test_longueur_des_fonctions_et_des_methodes(self):
        tree = ast.parse("if True:\n    def h(): pass\ndef f():\n    pass\n\n\nclass C:\n    def g(self):\n        a = 1\n        return a\n")
        self.assertEqual(list(controle.function_lengths(tree)), [("h", 1), ("f", 2), ("C.g", 3)])

    def test_imports_circulaires_meme_dans_une_fonction(self):
        source = Path("/src")
        trees = {source / "jeu" / "a.py": ast.parse("from .b import x"),
                 source / "jeu" / "b.py": ast.parse("def f():\n    from . import a"),
                 source / "jeu" / "c.py": ast.parse("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from . import d"),
                 source / "jeu" / "d.py": ast.parse("import jeu.a, jeu.c")}
        self.assertEqual(controle.circular_modules(controle.imports(trees, source)), ["jeu.a", "jeu.b"])


class SensDesImportsTests(unittest.TestCase):
    def test_les_regles_n_importent_pas_les_ecrans(self):
        graph = {"nebula.regles.duel": {"nebula.ecrans.web"}, "nebula.ecrans.web": {"nebula.regles.duel"}}
        self.assertEqual(controle.upward_imports(graph), ["nebula.regles.duel vers nebula.ecrans.web"])

    def test_chaque_dossier_a_sa_place_dans_l_ordre(self):
        folders = {path.name for path in (controle.ROOT / "src/nebula").iterdir() if any(path.glob("*.py"))}
        self.assertEqual(folders, set(controle.FOLDERS))

    def test_la_commande_peut_tout_importer_mais_personne_ne_l_importe(self):
        graph = {"nebula.service": {"nebula.site.site"}, "nebula.site.site": {"nebula.service"}}
        self.assertEqual(controle.upward_imports(graph), ["nebula.site.site vers nebula.service"])


if __name__ == "__main__":
    unittest.main()
