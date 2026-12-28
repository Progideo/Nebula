"""Lance une part de la suite, pour répartir les tests entre plusieurs jobs.

Usage, depuis la racine du dépôt : PYTHONPATH=src python3 tests/part_de_suite.py PART PARTS

Chaque fichier `test_*.py` appartient à une seule part, de `1` à `PARTS`. Les plus longs sont placés d'abord, chacun dans la
part la moins chargée ; `SLOW` donne la durée des plus lents, les autres comptent pour une petite durée égale.
"""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
SLOW = {
    # Secondes, mesurées le 23 décembre 2026. Une valeur périmée déséquilibre les parts, sans perdre de test.
    "test_robotron_combat": 72, "test_parite_depot_resolution": 57, "test_partie_complete_garde": 34,
    "test_missionnaire_emigration": 20, "test_service": 35, "test_gardes_relachees": 18, "test_robotron_robots": 17,
    "test_missionnaire_conversion": 16, "test_robotron_construction": 13, "test_partie_complete_rejeu": 10,
    "test_partie_complete_revue": 10, "test_tours_combines": 10, "test_robotron_attaque": 9,
    "test_partie_complete_bombes": 8, "test_robotron_emigration": 8, "test_cargaison_capture": 7,
    "test_missionnaire_martyrs": 7, "test_partie_complete_finale": 7, "test_robotron_bombe": 7,
    "test_robotron_cargaison": 7, "test_cargaison_declarations": 6, "test_missionnaire_deconversion": 6,
    "test_robotron_tirs": 6, "test_cargaison_populations": 5, "test_missionnaire_cargaison": 5,
    "test_missionnaire_jihad": 5, "test_partie_complete": 5, "test_partie_complete_noms": 5, "test_alliances": 4,
    "test_missionnaire_tirs": 4, "test_partie_complete_foi_robots": 4, "test_robotron_destructions": 4,
}


def module(path: Path) -> str:
    return ".".join(path.relative_to(HERE.parent).with_suffix("").parts)


def split(parts: int) -> list[list[str]]:
    """Modules de test de chaque part."""
    weight = {module(path): SLOW.get(path.stem, 0.4) for path in HERE.rglob("test_*.py")}
    out, load = [[] for _ in range(parts)], [0.0] * parts
    for name in sorted(weight, key=lambda name: (-weight[name], name)):
        lightest = load.index(min(load))
        out[lightest].append(name)
        load[lightest] += weight[name]
    return [sorted(names) for names in out]


def main(argv) -> int:
    part, parts = (int(value) for value in argv)
    if not 1 <= part <= parts:
        raise SystemExit("part_hors_bornes")
    sys.path.insert(0, str(HERE.parent))
    names = split(parts)[part - 1]
    print(f"Part {part} sur {parts} : {len(names)} fichiers", flush=True)
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    return not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
