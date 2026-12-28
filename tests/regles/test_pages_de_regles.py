"""Les chiffres écrits dans `docs/regles/` sont ceux que joue le moteur."""

import re
import unittest
from pathlib import Path

from nebula.regles.combat_turn import _ATTACK, _DEFENCE
from nebula.regles.orders import CATALOGUE
from nebula.regles.research import Technology, standard_terms
from nebula.regles.treasure_scores import FAVOURITES, family_points
from nebula.regles.world_phase import pirate_plunder_points

PAGES = Path(__file__).resolve().parents[2] / "docs" / "regles"


def rows(page):
    """Lignes de tableau d'une page : {première case: autres cases}."""
    lines = (line for line in (PAGES / page).read_text(encoding="utf-8").splitlines() if line.startswith("|"))
    cells = ([cell.strip().strip("*") for cell in line.strip("|").split("|")] for line in lines)
    return {first: others for first, *others in cells}


def numbers(cells):
    return [int(re.sub(r"\D", "", cell)) for cell in cells]


class RulePagesTests(unittest.TestCase):
    def test_combat_levels(self):
        table = rows("combat.md")
        self.assertEqual(numbers(table["ATT"]), list(_ATTACK[1:13]))
        self.assertEqual(numbers(table["DEF"]), list(_DEFENCE[1:13]))

    def test_research(self):
        table = rows("mondes.md")
        for technology in Technology:
            _, start, top, cost = table[technology.value]
            terms = standard_terms("robotron", technology)  # Classe sans tarif particulier.
            with self.subTest(technology=technology.value):
                self.assertEqual(int(start), terms.initial)
                self.assertEqual(top.split(" ")[0], "aucun" if terms.maximum is None else str(terms.maximum))
                self.assertEqual(cost.split(" ")[0], str(terms.cost))
                for role in FAVOURITES:
                    priced = standard_terms(role, technology)
                    if priced.cost != terms.cost:
                        self.assertRegex(cost, rf"{role.capitalize()}( et \w+)? {priced.cost}")
                    if priced.maximum != terms.maximum:
                        self.assertRegex(top, rf"{role.capitalize()}( et \w+)? {priced.maximum}")

    def test_points(self):
        table, gains = rows("classes-et-points.md"), [pirate_plunder_points(rank) for rank in range(1, 6)]
        text = (PAGES / "classes-et-points.md").read_text(encoding="utf-8")
        self.assertIn("| Pirate | " + " | ".join(f"+{points}" for points in gains) + " |", text)
        self.assertEqual(numbers(table["Autre classe"]), [points // 2 for points in gains])
        self.assertEqual(numbers(table["Points à la fin"]),
                         [family_points(count, same_adjective=True).end_bonus for count in range(5, 15)])

    def test_wanted_treasures(self):
        text = (PAGES / "classes-et-points.md").read_text(encoding="utf-8")
        for role, (noun, adjective) in FAVOURITES.items():
            self.assertIn(f"| {role.capitalize()} | {noun} | {adjective} |", text)

    def test_every_phase_is_listed(self):
        listed = {phase for first in rows("deroulement.md") for phase in re.findall(r"\d+", first)}
        self.assertLessEqual({rule.phase for rule in CATALOGUE.values()}, listed)


if __name__ == "__main__":
    unittest.main()
