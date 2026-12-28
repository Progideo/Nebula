"""Un monde non protégé reste à son propriétaire quand seuls ses alliés déclarés sont en guerre au-dessus (NBL-D218).
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet
from tests.regles import test_alliances as alliances


def owner_war(state, *extra):
    # N, monde de B sans protections : B y a 1 VC en guerre, A 5 VC en guerre.
    return alliances.fleets(state, Fleet("FB", "B", "N", 1, 0, 0, peaceful=False),
                     Fleet("FA", "A", "N", 5, 0, 0, peaceful=False), *extra)


class AlliedCaptureTests(unittest.TestCase):
    """Un monde sans protection, surveillé par des flottes en guerre d'alliés déclarés (NBL-D218)."""

    def test_owner_at_war_with_an_ally_keeps_the_world(self):
        state = owner_war(alliances.STATE)
        # Sans alliance : deux camps ennemis en guerre, N devient neutre (§ VII.4 p. 44).
        self.assertIsNone(alliances.record(alliances.run(state).phase("capture").worlds, "N").owner)
        # A a déclaré B allié : A n'est pas un ennemi de B, N reste à B (NBL-D175 le neutralisait).
        allied = alliances.run(state, alliances.ALLY_AB)
        self.assertEqual(alliances.record(allied.phase("capture").worlds, "N").owner, "B")
        self.assertNotIn("neutralisation_monde_dispute", {e.kind for e in allied.events})
        # Seule l'alliance du déclarant envers le propriétaire compte.
        reverse = alliances.run(state, Order("allie-B-A", "B", Action.DECLARE_ALLY, "B", "A"))
        self.assertIsNone(alliances.record(reverse.phase("capture").worlds, "N").owner)

    def test_two_allies_of_the_absent_owner_leave_the_world_to_him(self):
        state = alliances.fleets(replace(alliances.STATE, alliance_grants=(("A", "B"), ("C", "B"))),
                          Fleet("FA", "A", "N", 5, 0, 0, peaceful=False),
                          Fleet("FC", "C", "N", 5, 0, 0, peaceful=False))
        self.assertEqual(alliances.record(alliances.run(state).phase("capture").worlds, "N").owner, "B")

    def test_an_enemy_among_the_camps_still_neutralizes(self):
        # A allié de B, C ennemi de B : deux camps en guerre, dont un ennemi ; les alliés comptent (NBL-D175).
        state = owner_war(replace(alliances.STATE, alliance_grants=(("A", "B"),)),
                          Fleet("FC", "C", "N", 5, 0, 0, peaceful=False))
        self.assertIsNone(alliances.record(alliances.run(state).phase("capture").worlds, "N").owner)


EMIGRATE = Order("e", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 3)


def tearDownModule():
    # Les cycles réels laissent des connexions SQLite au ramasse-miettes : les recueillir ici évite que leur
    # avertissement tombe dans la sortie d'erreur capturée d'un test ultérieur (`test_recette_plan_tresors`).
    import gc
    gc.collect()


if __name__ == "__main__":
    unittest.main()
