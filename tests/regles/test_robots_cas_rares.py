"""Robots et émigrations, cas rares : monde perdu, robots tout juste construits, flotte vidée, deux bombes (NBL-D234 à
NBL-D241)."""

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
from tests.regles import test_robotron_attaque as robotron_attaque, test_robotron_bombe as robotron_bombe, test_robotron_cargaison as robotron_cargaison
from tests.regles.test_missionnaire_conversion import war


def tearDownModule():
    gc.collect()


def phase(result, label):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == label]


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, Action.EMIGRATE, source, target, amount)


# --- robots de plusieurs joueurs, ou robots et populations, sur un monde possédé ou robotisé


def owned_robotized(fm=2, fp=3, m0=None):
    """M0 robotisé de M : M y décharge `fm` robots, P (déchargeur déclaré par M) `fp`."""
    worlds = {"M0": {"population": m0}} if m0 is not None else {}
    return robotron_cargaison.setup(replace(war("FM", "M", "M0", 4, 4), peaceful=True), replace(war("FP", "P", "M0", 10, 4), peaceful=True),
                    robots=(("FM", fm), ("FP", fp)), dp=(("M", "P"),), **worlds)


UM, UP = robotron_cargaison.unload_r("a", "M", "FM"), robotron_cargaison.unload_r("b", "P", "FP")


class OwnedWorldTests(unittest.TestCase):
    """Conflit A4 des robots arrivés au poids 5 ; sur un monde robotisé, ses robots comptent avec ceux de son
    propriétaire ; sur un monde humain, les survivants du vainqueur attaquent toute sa population (NBL-D234)."""

    def test_lots_are_accepted_alone(self):
        state = owned_robotized()
        self.assertEqual(robotron_cargaison.deposit(state, "M", UM), set())
        self.assertEqual(robotron_cargaison.deposit(state, "P", UP), set())

    def test_checkpoint(self):
        lots = (("M", (UM,)), ("P", (UP,)))
        for state in (owned_robotized(), owned_robotized(fp=9, m0=2), owned_robotized(fp=4, m0=2)):
            self.assertIsNone(parties.reprise_differe(state, lots, 0))
        state = owned_robotized()
        # P vainqueur : prise retirée ou réattribuée.
        state = owned_robotized(fp=9, m0=2)


class BuiltRobotsDefendTests(unittest.TestCase):
    """Les robots construits au poids 3 par le propriétaire d'un monde robotisé sont comptés comme émigrés (R02 §
    VIII.1 p. 46) et défendent le monde contre un seul « D x R », comme contre plusieurs (NBL-D234, NBL-D266)."""

    @staticmethod
    def state():
        st = robotron_cargaison.setup(replace(war("FM", "M", "P0", 20), peaceful=True), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1})
        return avec(st, players=tuple(replace(p, role="robotron") if p.id == "P" else p for p in st.players))

    DXR = robotron_cargaison.unload_r("d", "M", "FM")
    BUILD = Order("b", "P", Action.BUILD_ROBOTS, "P0", None, 5)

    def test_checkpoint(self):
        state = self.state()
        lots = (("M", (self.DXR,)), ("P", (self.BUILD,)))
        self.assertIsNone(parties.reprise_differe(state, lots, 0))
        self.assertIsNone(parties.reprise_differe(state, (("M", (self.DXR,)),), 0))


# --- convertis arrivés au même tour que des robots


# --- humains arrivés sur un monde robotisé


def humans_state(m0=10, **worlds):
    worlds = {"E0": {"industries": 10}, "M0": {"population": m0, "industries": 10}, **worlds}
    return robotron_cargaison.setup(**worlds)


class HumansOnRobotsTests(unittest.TestCase):
    """Les humains arrivés affrontent les robots du monde (4 contre 1) (NBL-D236, règle de NBL-D223)."""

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


# --- attaques concurrentes sur un monde touché avant le conflit


# --- flotte vidée de ses VT après avoir transformé tous ses VC


class EmptiedFleetTests(unittest.TestCase):
    """Les robots sont lancés, la flotte reste vide ; cas inatteignable par les tirs actuels (les VC sont détruits
    avant les VT, `duel._damage_for_strength`) (NBL-D238)."""

    def test_robots_are_launched_and_the_fleet_stays_empty(self):
        before = Fleet("FJ", "J", "E0", 2, 1, 0)
        now = replace(before, vt=0)
        turn = Turn(None, None, None, {p.id: p for p in robotron_cargaison.STATE.players}, {w.id: w for w in robotron_cargaison.STATE.worlds},
                    {"FJ": now}, robotized=set(robotron_cargaison.STATE.robots))
        robot_attacks(turn, (robotron_attaque.attack("a", "J", "FJ", 4),), {"FJ": before})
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


# --- bombes concurrentes, bombe et attaque de robots


D_M = robotron_bombe.drop("d", "M", "FM")


def two_bombs():
    return robotron_bombe.setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 1, peaceful=True),
                    bombs=("FK", "FM"), E0={"vp": 5, "industries": 3})


class BombTests(unittest.TestCase):
    """La bombe d'abord, les robots ensuite sur le monde rasé ; deux bombes, destructions partagées à parts égales
    (NBL-D239, règle de NBL-D223)."""

    def test_two_bombs_share_the_destructions(self):
        # E0 : 10 habitants, 5 VP, 3 industries, 20 MP. Flottes FK puis FM : 5 / 5, 3 / 2 VP, 2 / 1 industries,
        # 10 / 10 MP ; chaque bombe compte (200 points chacun).
        e = robotron_bombe.drop("e", "K", "FK")
        state = two_bombs()
        result = robotron_bombe.finish(D_M, e, state=state)
        fourteen = phase(result, "14")
        self.assertIn(("monde_bombe", "E0", "K", "E", 10), fourteen)
        self.assertEqual([x for x in fourteen if x[0].endswith("_par_bombe")], [
            ("populations_tuees_par_bombe", "E0", "K", "E", 5), ("industries_detruites_par_bombe", "E0", "K", "E", 2),
            ("protections_detruites_par_bombe", "E0", "K", "E", 3), ("mp_detruites_par_bombe", "E0", "K", "E", 10),
            ("populations_tuees_par_bombe", "E0", "M", "E", 5), ("industries_detruites_par_bombe", "E0", "M", "E", 1),
            ("protections_detruites_par_bombe", "E0", "M", "E", 2), ("mp_detruites_par_bombe", "E0", "M", "E", 10)])
        for player, killed, industries, ships in (("K", 10, 4, 6), ("M", 10, 2, 4)):
            got = robotron_bombe.points(result, player)
            self.assertEqual((got["populations_detruites"], got["industries_detruites"], got["vaisseaux_detruits"],
                              got["bombes_larguees"]), (killed, industries, ships, 200))
        self.assertEqual(robotron_bombe.finish(e, D_M, state=state).events, result.events)
        lots = (("M", (D_M,)), ("K", (e,)))
        self.assertIsNone(parties.reprise_differe(state, lots, 0))

    def test_shares(self):
        parts = bomb_shares([("FM", "M"), ("FK", "K"), ("GM", "M")], {"humans": 10, "mp": 1})
        self.assertEqual(parts, (("K", "FK", {"humans": 4, "mp": 1}), ("M", "FM", {"humans": 6, "mp": 0})))


if __name__ == "__main__":
    unittest.main()
