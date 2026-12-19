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

from nebula import _checkpoint
from nebula.coloniser import Action, Event, Fleet, Order, ROBOTRON_EMIGRATION_PROFILE
import test_alliances as al
import test_missionnaire_jihad as mj
import test_robotron_cargaison as r8
import test_robotron_emigration as r6
from test_tours_combines import restore_forged

REFUSED = "point_de_reprise_incoherent"


class JihadThirdPartyTests(unittest.TestCase):
    """Q1 (NBL-D217) : NBL-D63 confirmée."""

    def test_att_ten_against_a_third_party_on_a_world_of_the_target(self):
        # FM (ATT 10, Jihad contre E) tire sur FP (P) en orbite d'E0, monde d'E : 4 × 118 = 4,72 → 5, sans +4 (7) ;
        # les points du Jihad valent (monde corrompu), pas l'ATT.
        state = mj.scene(mj.war("FM", "M", "E0", 4), mj.war("FP", "P", "E0", 20), players={"M": {"att": 10}},
                         jihads=(mj.Jihad("M", "E", 2),))
        result = mj.finish(Order("m", "M", mj.FIRE, "FM", "FP"), state=state)
        self.assertEqual(mj.lost(result, "FP"), {"perte_vc_combat": 5})
        self.assertEqual((mj.gain(result, "M"), mj.penalty(result, "M")), (10, 0))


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

    def test_checkpoint(self):
        state = owner_war(replace(al.STATE, alliance_grants=(("A", "B"),)))
        result = al.run(state)
        self.assertTrue(_checkpoint._valid_allied_captures(result))

        def neutralized(r):
            frames = tuple(replace(f, worlds=tuple(replace(w, owner=None) if w.id == "N" else w for w in f.worlds))
                           if f.phase == "capture" else f for f in r.phases)
            return replace(r, phases=frames,
                           events=r.events + (Event("capture", "neutralisation_monde_dispute", "N", "B"),))
        self.assertFalse(_checkpoint._valid_allied_captures(neutralized(result)))
        self.assertFalse(_checkpoint._valid_allied_captures(replace(result, events=result.events + (
            Event("capture", "neutralisation_monde_dispute", "N", "B"),))))


def emperor_emigration_state():
    # FW, flotte de M en paix sur N, pour que N soit observé au dépôt.
    state = r8.setup(Fleet("FW", "M", "N", 1, 0, 0), N={"population": 8})
    return replace(state, players=tuple(replace(p, role="empereur") if p.id == "M" else p for p in state.players))


EMIGRATE = Order("e", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 3)


class EmigratedRobotKillsTests(unittest.TestCase):
    """Q3 (NBL-D219)."""

    def test_emperor_loses_a_point_per_human_killed_by_emigrated_robots(self):
        state = emperor_emigration_state()
        result = r8.finish(EMIGRATE, state=state)
        self.assertEqual(r8.kinds(result, "populations_tuees"), [("N", "M", None, 8)])
        self.assertEqual(r8.motive(result, "M"), -8)
        antiquary = replace(state, players=tuple(replace(p, role="antiquaire") if p.id == "M" else p
                                                 for p in state.players))
        self.assertEqual(r8.motive(r8.finish(EMIGRATE, state=antiquary), "M"), -8)

    def test_robotron_is_unchanged(self):
        result = r8.finish(EMIGRATE, state=r8.setup(N={"population": 8}))
        self.assertEqual(r8.motive(result, "M"), 16)

    def test_r6_profile(self):
        # `robotron-emigration/1` : le motif est publié dès qu'il n'est pas nul, comme dans les profils suivants.
        state = r6.setup(r6.war("FP", "P", "E0", 1, peaceful=True), robots=("M0", "P0"),
                         E0={"owner": None, "population": 4})
        self.assertEqual(state.profile, ROBOTRON_EMIGRATION_PROFILE)
        result = r6.finish(r6.emigrate("e", "P", "P0", "E0", 2), state=state)
        self.assertEqual(r6.points(result, "P")[r6.MOTIVE], -4)
        self.assertEqual(result.score("P").total,
                         next(p.score for p in state.players if p.id == "P") + result.score("P").delta)

    def test_checkpoint(self):
        state = emperor_emigration_state()
        lots = (("M", (EMIGRATE,)),)
        self.assertIsNone(restore_forged(state, lots, lambda r: r))

        def motive(value):
            def forge(r):
                return replace(r, scores=tuple(
                    replace(s, motives=tuple((k, value) if k == "populations_detruites" else (k, v) for k, v in s.motives)
                            if value is not None else tuple((k, v) for k, v in s.motives if k != "populations_detruites"))
                    if s.player == "M" else s for s in r.scores))
            return forge
        self.assertEqual(restore_forged(state, lots, motive(None)), REFUSED)  # ancienne règle (NBL-D94)
        self.assertEqual(restore_forged(state, lots, motive(-4)), REFUSED)


class RobotronSharedLossTests(unittest.TestCase):
    """Q4 (NBL-D220) : voir aussi `test_robotron_destructions` (profil chaîné et fuzz à plusieurs tours)."""

    def test_share_of_a_grouped_loss_scores(self):
        import test_robotron_destructions as r1
        state = r1.fleets(Fleet("FR", "R", "R0", 6, 0, 0), Fleet("FS", "S", "R0", 6, 0, 0),
                          Fleet("FE", "E", "R0", 20, 0, 0))
        result = r1.finish(Order("r", "R", r1.FIRE, "FR", "FE"), Order("s", "S", r1.FIRE, "FS", "FE"), state=state)
        # FR et FS (ATT 1, 300 chacune) sur FE : 6 VC perdus en commun (D11), parts 3 et 3 (NBL-D68) : 6 points
        # chacun (avant le lot Q : 0, la perte commune n'avait pas de tireur).
        self.assertEqual(r1.lost(result, "FE"), {"perte_vc_combat": 6})
        self.assertEqual((r1.motives(result, "R"), r1.motives(result, "S")), ({r1.MOTIVE: 6}, {r1.MOTIVE: 6}))
        self.assertEqual(sorted((e.subject, e.amount) for e in result.events if e.kind == r1.TRACE),
                         [("FR", 3), ("FS", 3)])


TI = Action.ROBOTS_TO_INDUSTRY


class TransformOnTakenWorldTests(unittest.TestCase):
    """Q5 (NBL-D221)."""

    def lots(self):
        state, landing = r8.attacked_m0(33, 20)
        return state, (("J", (landing,)), ("M", (Order("b", "M", TI, "M0", None, 12),)))

    def test_refused_with_possession_requise(self):
        state, lots = self.lots()
        result = r8.finish(*(o for _, orders in lots for o in orders), state=state)
        issued = next(o for o in result.outcomes if o.id == "b")
        self.assertEqual((issued.applied, issued.reason), (False, "possession_requise"))
        self.assertEqual(r8.owner_pop(result, "M0"), ("J", 13, True))
        self.assertNotIn(TI.value, {e.kind for e in result.events})

    def test_checkpoint(self):
        state, lots = self.lots()
        self.assertIsNone(restore_forged(state, lots, lambda r: r))

        def applied(r):
            return replace(r, outcomes=tuple(replace(o, applied=True, reason=None) if o.id.endswith("Mb") else o
                                             for o in r.outcomes))

        def with_event(r):
            return replace(applied(r), events=r.events + (Event("6", TI.value, "M0", "M", amount=12),))

        def other_reason(r):
            return replace(r, outcomes=tuple(replace(o, reason="robots_insuffisants_au_poids_6")
                                             if o.id.endswith("Mb") else o for o in r.outcomes))
        for forge in (applied, with_event, other_reason):
            with self.subTest(forge.__name__):
                self.assertEqual(restore_forged(state, lots, forge), REFUSED)
        # Sur un monde resté à M, une transformation appliquée publiée refusée est aussi refusée.
        kept, landing = r8.attacked_m0(1, 20)
        kept_lots = (("J", (landing,)), ("M", (Order("b", "M", TI, "M0", None, 12),)))
        self.assertIsNone(restore_forged(kept, kept_lots, lambda r: r))

        def refused(r):
            return replace(r, outcomes=tuple(replace(o, applied=False, reason="possession_requise")
                                             if o.id.endswith("Mb") else o for o in r.outcomes))
        self.assertEqual(restore_forged(kept, kept_lots, refused), REFUSED)


def tearDownModule():
    # Les cycles réels laissent des connexions SQLite au ramasse-miettes : les recueillir ici évite que leur
    # avertissement tombe dans la sortie d'erreur capturée d'un test ultérieur (`test_recette_plan_tresors`).
    import gc
    gc.collect()


if __name__ == "__main__":
    unittest.main()
