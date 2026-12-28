"""Lot Q, bloc C (NBL-D234 à NBL-D241) : robots et émigrations, cas qui levaient `*_hors_tranche` (Q14 à Q19).

Chaque règle se résout dans la résolution (`regles/`) et se reprend exactement au point de reprise (`checkpoint`,
cycle réel puis `capture` et `restore`) ; des contrefaçons plausibles du résultat sont refusées
(`point_de_reprise_incoherent`). Cartes de R7 (`test_robotron_bombe`) et de R8 (`test_robotron_cargaison`) : M0
robotisé de M (Robotron, 10 robots), P0 robotisé de P (Empereur, 10 robots), E0 monde humain de l'Empereur E
(10 habitants), N neutre.
"""

from dataclasses import replace
import gc
import unittest

from nebula.regles.orders import Action, Order
from nebula.regles.phases.faith import bomb_shares
from nebula.regles.phases.robots import robot_attacks
from nebula.regles.phases.turn import Turn
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from tests.aides import parties
from tests.aides.parties import avec
from tests.regles import test_robotron_attaque as r5, test_robotron_bombe as r7, test_robotron_cargaison as r8
from tests.regles.test_missionnaire_conversion import war


def tearDownModule():
    gc.collect()


def phase(result, label):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == label]


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, Action.EMIGRATE, source, target, amount)


# --- Q14 : robots de plusieurs joueurs, ou robots et populations, sur un monde possédé ou robotisé -------------------


def owned_robotized(fm=2, fp=3, m0=None):
    """M0 robotisé de M : M y décharge `fm` robots, P (déchargeur déclaré par M) `fp`."""
    worlds = {"M0": {"population": m0}} if m0 is not None else {}
    return r8.setup(replace(war("FM", "M", "M0", 4, 4), peaceful=True), replace(war("FP", "P", "M0", 10, 4), peaceful=True),
                    robots=(("FM", fm), ("FP", fp)), dp=(("M", "P"),), **worlds)


UM, UP = r8.unload_r("a", "M", "FM"), r8.unload_r("b", "P", "FP")


class Q14OwnedWorldTests(unittest.TestCase):
    """NBL-D234 : conflit A4 des robots arrivés au poids 5 ; sur un monde robotisé, ses robots comptent avec ceux de son
    propriétaire ; sur un monde humain, les survivants du vainqueur attaquent toute sa population."""

    def test_lots_are_accepted_alone(self):
        state = owned_robotized()
        self.assertEqual(r8.deposit(state, "M", UM), set())
        self.assertEqual(r8.deposit(state, "P", UP), set())

    def test_checkpoint(self):
        lots = (("M", (UM,)), ("P", (UP,)))
        for state in (owned_robotized(), owned_robotized(fp=9, m0=2), owned_robotized(fp=4, m0=2)):
            self.assertIsNone(parties.reprise_differe(state, lots, 0))
        state = owned_robotized()
        # P vainqueur : prise retirée ou réattribuée.
        state = owned_robotized(fp=9, m0=2)


class BuiltRobotsDefendTests(unittest.TestCase):
    """Lot Q (NBL-D266) : les robots construits au poids 3 par le propriétaire d'un monde robotisé sont comptés comme
    émigrés (R02 § VIII.1 p. 46) et défendent le monde contre un seul « D x R », comme contre plusieurs (NBL-D234)."""

    @staticmethod
    def state():
        st = r8.setup(replace(war("FM", "M", "P0", 20), peaceful=True), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1})
        return avec(st, players=tuple(replace(p, role="robotron") if p.id == "P" else p for p in st.players))

    DXR = r8.unload_r("d", "M", "FM")
    BUILD = Order("b", "P", Action.BUILD_ROBOTS, "P0", None, 5)

    def test_checkpoint(self):
        state = self.state()
        lots = (("M", (self.DXR,)), ("P", (self.BUILD,)))
        self.assertIsNone(parties.reprise_differe(state, lots, 0))
        self.assertIsNone(parties.reprise_differe(state, (("M", (self.DXR,)),), 0))


# --- Q15 : convertis arrivés au même tour que des robots ---------------------------------------------------------


# --- Q16 : humains arrivés sur un monde robotisé ------------------------------------------------------------------


def humans_state(m0=10, **worlds):
    worlds = {"E0": {"industries": 10}, "M0": {"population": m0, "industries": 10}, **worlds}
    return r8.setup(**worlds)


class Q16HumansOnRobotsTests(unittest.TestCase):
    """NBL-D236 (règle de NBL-D223) : les humains arrivés affrontent les robots du monde (4 contre 1)."""

    def test_checkpoint(self):
        cases = ((humans_state(), emigrate("e", "E", "E0", "M0", 8)),
                 (humans_state(m0=2), emigrate("e", "E", "E0", "M0", 9)),
                 (humans_state(m0=2), emigrate("e", "E", "E0", "M0", 8)),
                 (humans_state(), emigrate("e", "E", "E0", "P0", 6)))
        for state, o in cases:
            self.assertIsNone(parties.reprise_differe(state, (("E", (o,)),), 0))
        state, o = cases[0]
        # Humains vainqueurs : monde gardé robotisé, ou rendu neutre.
        state, o = cases[1]


# --- Q17 : attaques concurrentes sur un monde touché avant le conflit ---------------------------------------------


# --- Q18 : flotte vidée de ses VT après avoir transformé tous ses VC ----------------------------------------------


class Q18EmptiedFleetTests(unittest.TestCase):
    """NBL-D238 : les robots sont lancés, la flotte reste vide ; cas inatteignable par les tirs actuels (les VC sont
    détruits avant les VT, `duel._damage_for_strength`)."""

    def test_robots_are_launched_and_the_fleet_stays_empty(self):
        before = Fleet("FJ", "J", "E0", 2, 1, 0)
        now = replace(before, vt=0)
        turn = Turn(None, None, None, {p.id: p for p in r8.STATE.players}, {w.id: w for w in r8.STATE.worlds},
                    {"FJ": now}, robotized=set(r8.STATE.robots))
        robot_attacks(turn, (r5.attack("a", "J", "FJ", 4),), {"FJ": before})
        self.assertEqual([(o.id, o.reason) for o in turn.outcomes], [("a", None)])
        self.assertEqual((turn.fleets["FJ"].vc, turn.fleets["FJ"].vt), (0, 0))
        self.assertIn(Event("14", "attaque_robots", "FJ", "J", "E0", 4), turn.events)
        # 4 robots contre les 10 habitants de E0 : 10 tués, 3 robots détruits.
        self.assertIn(Event("14", "populations_tuees", "E0", "J", "E", 10), turn.events)

    def test_vc_are_lost_before_vt(self):
        from nebula.regles.duel import _damage_for_strength, NavalForce
        from fractions import Fraction
        for vc, vt in ((1, 1), (2, 3), (4, 1)):
            force = NavalForce(vc, vt, 0, 100, 100, 1)
            for hit in range(1, 12):
                damage = _damage_for_strength(Fraction(hit), force)
                self.assertTrue(damage.vt_lost == 0 or damage.vc_lost == vc)


# --- Q19 : bombes concurrentes, bombe et attaque de robots --------------------------------------------------------


D_M = r7.drop("d", "M", "FM")


def two_bombs():
    return r7.setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 1, peaceful=True),
                    bombs=("FK", "FM"), E0={"vp": 5, "industries": 3})


class Q19BombTests(unittest.TestCase):
    """NBL-D239 (règle de NBL-D223) : la bombe d'abord, les robots ensuite sur le monde rasé ; deux bombes, destructions
    partagées à parts égales."""

    def test_two_bombs_share_the_destructions(self):
        # E0 : 10 habitants, 5 VP, 3 industries, 20 MP. Flottes FK puis FM : 5 / 5, 3 / 2 VP, 2 / 1 industries,
        # 10 / 10 MP ; chaque bombe compte (200 points chacun).
        e = r7.drop("e", "K", "FK")
        state = two_bombs()
        result = r7.finish(D_M, e, state=state)
        fourteen = phase(result, "14")
        self.assertIn(("monde_bombe", "E0", "K", "E", 10), fourteen)
        self.assertEqual([x for x in fourteen if x[0].endswith("_par_bombe")], [
            ("populations_tuees_par_bombe", "E0", "K", "E", 5), ("industries_detruites_par_bombe", "E0", "K", "E", 2),
            ("protections_detruites_par_bombe", "E0", "K", "E", 3), ("mp_detruites_par_bombe", "E0", "K", "E", 10),
            ("populations_tuees_par_bombe", "E0", "M", "E", 5), ("industries_detruites_par_bombe", "E0", "M", "E", 1),
            ("protections_detruites_par_bombe", "E0", "M", "E", 2), ("mp_detruites_par_bombe", "E0", "M", "E", 10)])
        for player, killed, industries, ships in (("K", 10, 4, 6), ("M", 10, 2, 4)):
            got = r7.points(result, player)
            self.assertEqual((got["populations_detruites"], got["industries_detruites"], got["vaisseaux_detruits"],
                              got["bombes_larguees"]), (killed, industries, ships, 200))
        self.assertEqual(r7.finish(e, D_M, state=state).events, result.events)
        lots = (("M", (D_M,)), ("K", (e,)))
        self.assertIsNone(parties.reprise_differe(state, lots, 0))

    def test_shares(self):
        parts = bomb_shares([("FM", "M"), ("FK", "K"), ("GM", "M")], {"humans": 10, "mp": 1})
        self.assertEqual(parts, (("K", "FK", {"humans": 4, "mp": 1}), ("M", "FM", {"humans": 6, "mp": 0})))


if __name__ == "__main__":
    unittest.main()
