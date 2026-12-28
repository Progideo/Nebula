"""Lot Q, bloc A : arbitrages de règle avant le profil de partie complète (NBL-D217 à NBL-D224).

- Q1 (NBL-D217) : le +4 en ATT du Jihad ne vaut que contre la cible, pas contre un tiers d'un monde corrompu (NBL-D63
  confirmée, sans code) ;
- Q2 (NBL-D218) : un monde non protégé dont tous les camps en guerre sont son propriétaire ou ses alliés déclarés reste
  à son propriétaire (révise NBL-D175) ;
- Q3 (NBL-D219) : −1 point à l'Empereur et à l'Antiquaire par humain tué par leurs robots émigrés, comme déchargés ;
- Q4 (NBL-D220) : dans `robotron-destructions/1`, la part du Robotron d'une perte commune rapporte ses points ;
- Q5 (NBL-D221) : « T x R I » de l'ancien propriétaire d'un monde pris au poids 5 : `possession_requise` ;
- Q6 (NBL-D222) : attaque de robots dont tous les VC à transformer sont détruits, flotte non vide :
  `vc_d_attaque_insuffisants`.

Chaque tour nouvellement résolu ou modifié passe par un cycle réel et le point de reprise ; les contrefaçons
plausibles sont refusées (`point_de_reprise_incoherent`).
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet
from tests.regles import test_alliances as al


def owner_war(state, *extra):
    # N, monde de B sans protections : B y a 1 VC en guerre, A 5 VC en guerre.
    return al.fleets(state, Fleet("FB", "B", "N", 1, 0, 0, peaceful=False),
                     Fleet("FA", "A", "N", 5, 0, 0, peaceful=False), *extra)


class AlliedCaptureTests(unittest.TestCase):
    """Q2 (NBL-D218)."""

    def test_owner_at_war_with_an_ally_keeps_the_world(self):
        state = owner_war(al.STATE)
        # Sans alliance : deux camps ennemis en guerre, N devient neutre (§ VII.4 p. 44).
        self.assertIsNone(al.record(al.run(state).phase("capture").worlds, "N").owner)
        # A a déclaré B allié : A n'est pas un ennemi de B, N reste à B (NBL-D175 le neutralisait).
        allied = al.run(state, al.ALLY_AB)
        self.assertEqual(al.record(allied.phase("capture").worlds, "N").owner, "B")
        self.assertNotIn("neutralisation_monde_dispute", {e.kind for e in allied.events})
        # Seule l'alliance du déclarant envers le propriétaire compte.
        reverse = al.run(state, Order("allie-B-A", "B", Action.DECLARE_ALLY, "B", "A"))
        self.assertIsNone(al.record(reverse.phase("capture").worlds, "N").owner)

    def test_two_allies_of_the_absent_owner_leave_the_world_to_him(self):
        state = al.fleets(replace(al.STATE, alliance_grants=(("A", "B"), ("C", "B"))),
                          Fleet("FA", "A", "N", 5, 0, 0, peaceful=False),
                          Fleet("FC", "C", "N", 5, 0, 0, peaceful=False))
        self.assertEqual(al.record(al.run(state).phase("capture").worlds, "N").owner, "B")

    def test_an_enemy_among_the_camps_still_neutralizes(self):
        # A allié de B, C ennemi de B : deux camps en guerre, dont un ennemi ; les alliés comptent (NBL-D175).
        state = owner_war(replace(al.STATE, alliance_grants=(("A", "B"),)),
                          Fleet("FC", "C", "N", 5, 0, 0, peaceful=False))
        self.assertIsNone(al.record(al.run(state).phase("capture").worlds, "N").owner)


EMIGRATE = Order("e", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 3)


def tearDownModule():
    # Les cycles réels laissent des connexions SQLite au ramasse-miettes : les recueillir ici évite que leur
    # avertissement tombe dans la sortie d'erreur capturée d'un test ultérieur (`test_recette_plan_tresors`).
    import gc
    gc.collect()


if __name__ == "__main__":
    unittest.main()
