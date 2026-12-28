"""Lot G — gardes du dépôt relâchées (NBL-D191 à NBL-D197).

Invariant NBL-D70 inchangé : un lot accepté au dépôt, résolu seul puis 3 tours sans ordre, ne lève jamais (hors
information cachée). Chaque famille relâchée a un cas ciblé et un fuzz court (`gardes_mesure.py`), qui contourne
aussi les gardes restantes pour mesurer leurs refus excessifs.
"""

import unittest

from nebula.partie.order_review.review import validate
from nebula.regles.orders import COMPLETE_PROFILE, HIDDEN_BUDGET_REFUSAL, Action, Order
from tests.regles.test_robotron_combat import PFIRE, as_emperors, as_mine, chain, deposit, finish, setup, view, war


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
        base = as_emperors(state, COMPLETE_PROFILE)
        review = validate(view("M", base).knowledge, COMPLETE_PROFILE, shots)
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


class MineWorkforceTests(unittest.TestCase):
    """NBL-D196 : une mine humaine n'est plus gardée ; une mine robotisée garde l'invariant NBL-D76."""

    def test_human_mine_short_of_workers_is_accepted(self):
        state = as_mine(setup(M0={"industries": 8, "mp": 20}), "M0")
        build = Order("m", "M", Action.BUILD_VI, "M0", amount=2)
        self.assertEqual(deposit(state, "M", build), set())
        self.assertIsNone(chain(state, (build,), 0, 3))


if __name__ == "__main__":
    unittest.main()
