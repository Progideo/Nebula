"""Lot G — gardes du dépôt relâchées (NBL-D191 à NBL-D197).

Invariant NBL-D70 inchangé : un lot accepté au dépôt, résolu seul puis 3 tours sans ordre, ne lève jamais (hors
information cachée). Chaque famille relâchée a un cas ciblé et un fuzz court (`gardes_mesure.py`), qui contourne
aussi les gardes restantes pour mesurer leurs refus excessifs.
"""

from collections import Counter
import unittest

from nebula.coloniser import (
    HIDDEN_BUDGET_REFUSAL, MINING_CONVENTIONS_PROFILE, ROBOTRON_COMBAT_PROFILE, Action, Order,
)
from nebula.knowledge import validate
import gardes_mesure
from test_robotron_combat import (
    PFIRE, as_emperors, as_mine, chain, deposit, finish, setup, view, war,
)

# Codes que la garde ne rend plus dans les profils mesurés (lot G).
RELAXED = frozenset((
    "tir_destruction_complete_hors_tranche", "tir_en_jihad_destruction_complete_hors_tranche",
    "combat_flotte_vide_hors_tranche", "repartition_protections_mixtes_hors_tranche",
    "tirs_concentres_protections_hors_tranche", "capture_en_orbite_hors_tranche",
    "deplacement_flotte_videe_hors_tranche",
))


def codes(table):
    return {code for (_, code), row in table.items() if row["lots_refuses"]}


class ConcentratedProtectionFireTests(unittest.TestCase):
    """NBL-D192 : deux tirs du même auteur sur les mêmes protections, additionnés par la base (NBL-D168)."""

    def test_two_shots_of_the_same_author_are_accepted_and_summed(self):
        state = setup(war("FM", "M", "J0", 3), war("GM", "M", "J0", 3), J0={"vp": 4, "population": 3})
        shots = (Order("a", "M", PFIRE, "FM"), Order("b", "M", PFIRE, "GM"))
        self.assertEqual(deposit(state, "M", *shots), set())
        self.assertIsNone(chain(state, shots, 0, 3))
        lost = [e for e in finish(*shots, state=state).events if e.kind == "perte_vp_combat" and e.subject == "J0"]
        self.assertTrue(lost)
        # Hors des profils de la garde : refus relâché par le lot Q, bloc E (Q29, NBL-D254), la base résout.
        base = as_emperors(state, MINING_CONVENTIONS_PROFILE)
        review = validate(view("M", base).knowledge, MINING_CONVENTIONS_PROFILE, shots)
        self.assertNotIn("tirs_concentres_protections_hors_tranche", {d.code for d in review.diagnostics})
        self.assertIsNone(chain(base, shots, 0, 3))


class BlockadeBudgetTests(unittest.TestCase):
    """NBL-D193 : dépense sous blocage acceptée, sauf si un ordre du lot dépend de ce qu'elle produit."""

    STATE = setup(war("FM", "M", "E0", 10), war("FF", "E", "N", 1, peaceful=True),
                  E0={"industries": 3, "vp": 2, "vi": 0, "mp": 9})

    def test_terminal_spending_is_accepted_and_refused_by_motive(self):
        build = Order("e", "E", Action.BUILD_VP, "E0", amount=2)
        self.assertEqual(deposit(self.STATE, "E", build), set())
        self.assertEqual([(o.applied, o.reason) for o in finish(build, state=self.STATE).outcomes],
                         [(False, HIDDEN_BUDGET_REFUSAL)])
        self.assertIsNone(chain(self.STATE, (build,), 0, 3))

    def test_spending_with_a_dependent_order_stays_refused(self):
        # Sans la garde, la conversion des VI construits lèverait (`vi_de_conversion_insuffisants`).
        # 2 VI publiés et 2 construits : la conversion d'une industrie en coûte 4.
        state = setup(war("FM", "M", "E0", 10), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "vi": 2, "mp": 9})
        build = Order("e", "E", Action.BUILD_VI, "E0", amount=2)
        convert = Order("f", "E", Action.CONVERT_VI_TO_INDUSTRY, "E0", amount=1)
        self.assertEqual(deposit(state, "E", build, convert), {"budget_sous_blocage_hors_tranche"})
        self.assertIsNotNone(chain(state, (build, convert), 0, 3))
        self.assertEqual(deposit(state, "E", build), set())
        # Émigration et recherche restent refusées (trajets, populations d'autres mondes).
        for order in (Order("e", "E", Action.EMIGRATE, "E0", "N", 2),
                      Order("e", "E", Action.RESEARCH_DEP, "E0", amount=2)):
            with self.subTest(order=order.action):
                self.assertEqual(deposit(self.STATE, "E", order), {"budget_sous_blocage_hors_tranche"})


class MineWorkforceTests(unittest.TestCase):
    """NBL-D196 : une mine humaine n'est plus gardée ; une mine robotisée garde l'invariant NBL-D76."""

    def test_human_mine_short_of_workers_is_accepted(self):
        state = as_mine(setup(M0={"industries": 8, "mp": 20}), "M0")
        build = Order("m", "M", Action.BUILD_VI, "M0", amount=2)
        self.assertEqual(deposit(state, "M", build), set())
        self.assertIsNone(chain(state, (build,), 0, 3))


class ShortFuzzTests(unittest.TestCase):
    """Fuzz court par famille : aucun lot accepté ne lève seul ; les codes relâchés ne sont plus rendus."""

    def check(self, table, stats):
        accepted = Counter()
        for (_, code), row in table.items():
            if code == "(lots acceptés)":
                accepted.update(row)
        self.assertEqual(accepted["levees_reelles"], 0, dict(table))
        self.assertGreater(accepted["lots_acceptes"], 50, stats)
        self.assertEqual(codes(table) & RELAXED, set(), dict(table))

    def test_robotron_combat_and_world_fire(self):
        for mode in ("", "robotron-tirs"):
            with self.subTest(mode=mode):
                self.check(*gardes_mesure.robotron(31, 10, mode))

    def test_jihad_and_c5_fire(self):
        for name in ("missionnaire-jihad/1", "missionnaire-cargaison/1", "missionnaire-tirs/1"):
            with self.subTest(profile=name):
                table, stats = gardes_mesure.missionary(31, 12, name)
                self.check(table, stats)
                # Des tirs acceptés vident leur cible : la base les résout (NBL-D163).
                self.assertGreater(stats["cibles_videes_par_un_tir_accepte"], 0, stats)

    def test_measure_tool_finds_excessive_refusals_of_kept_guards(self):
        # Les gardes gardées (cargaison d'une attaque de robots, MP) lèvent vraiment quand on les contourne.
        table, _ = gardes_mesure.robotron(11, 10, "robotron-tirs")
        raised = Counter()
        for (_, code), row in table.items():
            raised[code] += row["levees_reelles"]
        self.assertGreater(sum(raised.values()), 0, dict(table))


if __name__ == "__main__":
    unittest.main()
