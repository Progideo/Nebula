"""Lot Q, bloc C (NBL-D234 à NBL-D241) : robots et émigrations, cas qui levaient `*_hors_tranche` (Q14 à Q19).

Chaque règle se résout dans la résolution (`coloniser`) et se reprend exactement au point de reprise (`_checkpoint`,
cycle réel puis `capture` et `restore`) ; des contrefaçons plausibles du résultat sont refusées
(`point_de_reprise_incoherent`). Cartes de R7 (`test_robotron_bombe`) et de R8 (`test_robotron_cargaison`) : M0
robotisé de M (Robotron, 10 robots), P0 robotisé de P (Empereur, 10 robots), E0 monde humain de l'Empereur E
(10 habitants), N neutre.
"""

from collections import Counter
from dataclasses import replace
import gc
import unittest

from nebula import coloniser as engine
from nebula.coloniser import Action, Event, Fleet, Order, UnsupportedScenario
import test_robotron_bombe as r7
import test_robotron_cargaison as r8
import test_robotron_attaque as r5
from test_missionnaire_conversion import war
from test_tours_combines import restore_forged
from test_attaques_concurrentes import edit_events, set_world
from test_emigrations_concurrentes import set_world_5
import tours_combines_mesure as mesure

INCOHERENT = "point_de_reprise_incoherent"


def tearDownModule():
    gc.collect()


def phase(result, label):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == label]


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, Action.EMIGRATE, source, target, amount)


def drop_robots(result, ident):
    """Contrefaçon : le monde retiré de l'ensemble robotisé du résultat."""
    return replace(result, robots=tuple(i for i in result.robots if i != ident))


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

    def test_owner_wins_with_his_world_robots(self):
        # M0 : 10 robots + 2 déchargés par M contre 3 de P : M garde 12 − 3 = 9.
        result = r8.finish(UM, UP, state=owned_robotized())
        self.assertEqual(phase(result, "5")[2:], [("robots_detruits", "M0", "M", "P", 3),
                                                   ("robots_detruits", "M0", "P", "M", 3)])
        self.assertEqual(r8.owner_pop(result, "M0"), ("M", 9, True))
        self.assertEqual(r8.finish(UP, UM, state=owned_robotized()).events, result.events)

    def test_unloader_takes_the_world_or_tie(self):
        # M0 à 2 robots : 2 + 2 contre 9 → P garde 5 et prend M0 ; contre 4 → égalité, M0 neutre et vide.
        result = r8.finish(UM, UP, state=owned_robotized(fp=9, m0=2))
        self.assertIn(("capture_robots", "M0", "P", "M", None), phase(result, "5"))
        self.assertEqual(r8.owner_pop(result, "M0"), ("P", 5, True))
        result = r8.finish(UM, UP, state=owned_robotized(fp=4, m0=2))
        self.assertIn(("monde_vide_apres_dechargement_de_robots", "M0", "P", "M", None), phase(result, "5"))
        self.assertEqual(r8.owner_pop(result, "M0"), (None, 0, False))

    def test_checkpoint(self):
        lots = (("M", (UM,)), ("P", (UP,)))
        for state in (owned_robotized(), owned_robotized(fp=9, m0=2), owned_robotized(fp=4, m0=2)):
            self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        state = owned_robotized()
        for forge in (lambda r: set_world_5(r, "M0", population=12),  # sans les pertes du conflit
                      lambda r: set_world_5(r, "M0", population=7),  # lecture séquentielle (P d'abord contre M)
                      edit_events(lambda e: None if e.kind == "robots_detruits" and e.player == "P" else e),
                      edit_events(lambda e: replace(e, amount=2) if e.kind == "robots_detruits" else e),
                      lambda r: drop_robots(set_world_5(r, "M0", owner=None, population=0), "M0")):
            self.assertEqual(restore_forged(state, lots, forge), INCOHERENT)
        # P vainqueur : prise retirée ou réattribuée.
        state = owned_robotized(fp=9, m0=2)
        self.assertEqual(restore_forged(state, lots, edit_events(
            lambda e: None if e.kind == "capture_robots" else e)), INCOHERENT)
        self.assertEqual(restore_forged(state, lots, lambda r: set_world_5(r, "M0", owner="M")), INCOHERENT)

    def test_human_world_of_a_declarant(self):
        # E0 (E, 10 habitants) : J (6 robots) et K (2) déchargeurs déclarés. A4 : J garde 4, qui tuent les 10
        # habitants ; 2 robots meurent (10 // 4) ; J prend E0 avec 2 robots ; 20 points pour J.
        state = r8.setup(replace(war("FJ", "J", "E0", 4, 4), peaceful=True),
                         replace(war("FK", "K", "E0", 4, 4), peaceful=True),
                         robots=(("FJ", 6), ("FK", 2)), dp=(("E", "J"), ("E", "K")))
        c, d = r8.unload_r("c", "J", "FJ"), r8.unload_r("d", "K", "FK")
        result = r8.finish(c, d, state=state)
        self.assertEqual(phase(result, "5")[2:], [
            ("robots_detruits", "E0", "J", "K", 2), ("robots_detruits", "E0", "K", "J", 2),
            ("populations_tuees", "E0", "J", "E", 10), ("robots_detruits", "E0", "J", "E", 2),
            ("capture_robots", "E0", "J", "E", None)])
        self.assertEqual(r8.owner_pop(result, "E0"), ("J", 2, True))
        self.assertEqual(r8.motive(result, "J"), 20)
        lots = (("J", (c,)), ("K", (d,)))
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        for forge in (lambda r: set_world_5(r, "E0", owner="K"),
                      edit_events(lambda e: None if e.kind == "populations_tuees" else e)):
            self.assertEqual(restore_forged(state, lots, forge), INCOHERENT)

    def test_populations_then_robots_on_an_owned_world(self):
        # E décharge 4 habitants sur E0 (14), J (déchargeur déclaré) 3 robots : 12 tués, 3 robots détruits.
        state = r8.setup(replace(war("FJ", "J", "E0", 4, 4), peaceful=True),
                         replace(war("FE", "E", "E0", 4, 4), peaceful=True),
                         robots=(("FJ", 3),), cargo=(("FE", 4),), dp=(("E", "J"),))
        c, e = r8.unload_r("c", "J", "FJ"), r8.unload("e", "E", "FE")
        result = r8.finish(c, e, state=state)
        self.assertEqual(phase(result, "5")[2:], [("populations_tuees", "E0", "J", "E", 12),
                                                   ("robots_detruits", "E0", "J", "E", 3)])
        self.assertNotIn("E0", result.robots)
        lots = (("J", (c,)), ("E", (e,)))
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        self.assertEqual(restore_forged(state, lots, edit_events(
            lambda x: replace(x, amount=10) if x.kind == "populations_tuees" else x)), INCOHERENT)


class BuiltRobotsDefendTests(unittest.TestCase):
    """Lot Q (NBL-D266) : les robots construits au poids 3 par le propriétaire d'un monde robotisé sont comptés comme
    émigrés (R02 § VIII.1 p. 46) et défendent le monde contre un seul « D x R », comme contre plusieurs (NBL-D234)."""

    @staticmethod
    def state():
        st = r8.setup(replace(war("FM", "M", "P0", 20), peaceful=True), robots=(("FM", 11),), dp=(("P", "M"),),
                      P0={"vp": 1, "vi": 1})
        return replace(st, players=tuple(replace(p, role="robotron") if p.id == "P" else p for p in st.players))

    DXR = r8.unload_r("d", "M", "FM")
    BUILD = Order("b", "P", Action.BUILD_ROBOTS, "P0", None, 5)

    def test_owner_keeps_the_world_with_his_built_robots(self):
        state = self.state()
        self.assertEqual(r8.deposit(state, "M", self.DXR), set())
        self.assertEqual(r8.deposit(state, "P", self.BUILD), set())
        # 10 robots + 5 construits contre 11 : P garde 4 robots et P0 ; plus aucun robot remis au déchargeur.
        result = r8.finish(self.DXR, self.BUILD, state=state)
        self.assertEqual(phase(result, "5"), [
            ("dechargement_robots", "FM", "M", "P0", 11), ("arrivee_robots_construits", "P0", "P", None, 5),
            ("robots_detruits", "P0", "P", "M", 11), ("robots_detruits", "P0", "M", "P", 11)])
        self.assertEqual(r8.owner_pop(result, "P0"), ("P", 4, True))
        # Sans construction, la prise de M reste celle de R8 (NBL-D138).
        self.assertEqual(r8.owner_pop(r8.finish(self.DXR, state=state), "P0"), ("M", 1, True))

    def test_checkpoint(self):
        state = self.state()
        lots = (("M", (self.DXR,)), ("P", (self.BUILD,)))
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        self.assertIsNone(mesure.cycle_restore(state, (("M", (self.DXR,)),), 0))

        def built_after(r):
            # Contrefaçon de l'ancienne résolution : robots construits remis après le conflit.
            events = list(r.events)
            arrival = next(e for e in events if e.kind == "arrivee_robots_construits")
            events.remove(arrival)
            return replace(r, events=tuple(events) + (arrival,))

        for forge in (built_after,
                      lambda r: set_world_5(r, "P0", population=9),  # robots construits oubliés
                      lambda r: set_world_5(r, "P0", owner="M", population=6),
                      edit_events(lambda e: replace(e, amount=10) if e.kind == "robots_detruits" else e),
                      edit_events(lambda e: None if e.kind == "arrivee_robots_construits" else e)):
            self.assertEqual(restore_forged(state, lots, forge), INCOHERENT)


# --- Q15 : convertis arrivés au même tour que des robots ---------------------------------------------------------


class Q15ConvertsTests(unittest.TestCase):
    """NBL-D235 : règle tranchée pour le profil qui réunira convertis et robots ; aucun profil actuel ne les réunit, la
    levée reste en place (`_robot_meetings`)."""

    def test_no_profile_has_both_converts_and_robots(self):
        # `complet/1` (NBL-D268) les réunit : la rencontre y lève toujours (`emigration_robots_et_populations_hors_tranche`,
        # interaction S2, PC10 et PC11) ; NBL-D235 y sera codée au lot S2.
        profiles = [v for k, v in vars(engine).items() if k.endswith("_PROFILE") and isinstance(v, engine.Profile)
                    and v != engine.COMPLETE_PROFILE]
        both = [p.slice for p in profiles if engine.robotron_emigration_supported(p)
                and (engine.missionary_emigration_supported(p) or engine.convert_cargo_supported(p)
                     or engine.missionary_converts_supported(p))]
        # Le jour où un profil les réunit, NBL-D235 doit être codée (et ce test revu).
        self.assertEqual(both, [])

    def test_converts_with_robots_still_raise(self):
        with self.assertRaises(UnsupportedScenario) as raised:
            engine._robot_meetings(Counter({"N": 2}), {"N": Counter({"M": 2})}, {"N": Counter({"F": 3})},
                                   {"N": Counter({"F": 3})}, {}, frozenset())
        self.assertEqual(str(raised.exception), "emigration_robots_et_populations_hors_tranche")


# --- Q16 : humains arrivés sur un monde robotisé ------------------------------------------------------------------


def humans_state(m0=10, **worlds):
    worlds = {"E0": {"industries": 10}, "M0": {"population": m0, "industries": 10}, **worlds}
    return r8.setup(**worlds)


class Q16HumansOnRobotsTests(unittest.TestCase):
    """NBL-D236 (règle de NBL-D223) : les humains arrivés affrontent les robots du monde (4 contre 1)."""

    def test_robots_win(self):
        # 8 humains de E contre les 10 robots de M : 8 tués, 2 robots détruits ; M0 reste robotisé avec 8 robots.
        o = emigrate("e", "E", "E0", "M0", 8)
        state = humans_state()
        self.assertEqual(r8.deposit(state, "E", o), set())
        result = r8.finish(o, state=state)
        self.assertEqual(phase(result, "5"), [("emigration", "E0", "E", "M0", 8),
                                              ("populations_tuees", "M0", "M", None, 8),
                                              ("robots_detruits", "M0", "M", None, 2)])
        self.assertEqual(r8.owner_pop(result, "M0")[:3:2], ("M", True))
        self.assertEqual(r8.motive(result, "M"), 16)
        # Robots d'un Empereur : −1 par humain tué (NBL-D219).
        result = r8.finish(emigrate("e", "E", "E0", "P0", 6), state=humans_state())
        self.assertEqual(r8.motive(result, "P"), -6)

    def test_humans_win_and_the_world_leaves_the_robotized_set(self):
        # 9 humains contre 2 robots : 8 tués, 2 robots détruits ; M0 reste à M avec 1 humain, hors des robotisés.
        result = r8.finish(emigrate("e", "E", "E0", "M0", 9), state=humans_state(m0=2))
        w = r8.final(result, "M0")
        self.assertEqual((w.owner, "M0" in result.robots), ("M", False))
        # 8 contre 2 : tous meurent, M0 neutre et vide.
        result = r8.finish(emigrate("e", "E", "E0", "M0", 8), state=humans_state(m0=2))
        self.assertEqual(r8.owner_pop(result, "M0"), (None, 0, False))

    def test_transformation_into_industries_needs_robots(self):
        # « M0 T 2 R I » de M au poids 6 : M0 n'a plus de robots (humains vainqueurs) : non appliqué.
        # M0 (12 robots) : M y construit 12 robots (arrivés au poids 5) et en transforme 12 au poids 6 ; E y émigre
        # 110 humains, qui tuent les 24 robots (96 humains tués, 14 restent).
        c = Order("c", "M", Action.BUILD_ROBOTS, "M0", None, 12)
        t = Order("t", "M", Action.ROBOTS_TO_INDUSTRY, "M0", None, 12)
        state = humans_state(E0={"population": 120, "industries": 120, "cap": 130, "mp": 200},
                             M0={"population": 12, "industries": 20})
        alone = r8.finish(c, t, state=state)
        self.assertTrue(all(o.applied for o in alone.outcomes))
        result = r8.finish(emigrate("e", "E", "E0", "M0", 110), c, t, state=state)
        self.assertEqual({o.id: o.reason for o in result.outcomes}.get("t"), "robots_insuffisants_au_poids_6")
        self.assertNotIn("M0", result.robots)
        self.assertIsNone(mesure.cycle_restore(state, (("E", (emigrate("e", "E", "E0", "M0", 110),)),
                                                       ("M", (c, t))), 0))

    def test_before_r6_it_still_raises(self):
        state = replace(r5.setup(), robots=("M0", "P0"))
        with self.assertRaises(UnsupportedScenario) as raised:
            r5.finish(emigrate("e", "E", "E0", "M0", 4), state=replace(state, worlds=tuple(
                replace(w, industries=10) if w.id == "E0" else w for w in state.worlds)))
        self.assertEqual(str(raised.exception), "emigration_vers_monde_robotise_hors_tranche")

    def test_checkpoint(self):
        cases = ((humans_state(), emigrate("e", "E", "E0", "M0", 8)),
                 (humans_state(m0=2), emigrate("e", "E", "E0", "M0", 9)),
                 (humans_state(m0=2), emigrate("e", "E", "E0", "M0", 8)),
                 (humans_state(), emigrate("e", "E", "E0", "P0", 6)))
        for state, o in cases:
            self.assertIsNone(mesure.cycle_restore(state, (("E", (o,)),), 0))
        state, o = cases[0]
        lots = (("E", (o,)),)
        for forge in (edit_events(lambda e: None if e.kind == "populations_tuees" else e),
                      edit_events(lambda e: replace(e, amount=1) if e.kind == "robots_detruits" else e),
                      lambda r: set_world_5(r, "M0", population=10)):
            self.assertEqual(restore_forged(state, lots, forge), INCOHERENT)
        # Humains vainqueurs : monde gardé robotisé, ou rendu neutre.
        state, o = cases[1]
        lots = (("E", (o,)),)
        self.assertEqual(restore_forged(state, lots, lambda r: replace(r, robots=tuple(sorted({*r.robots, "M0"})))),
                         INCOHERENT)
        self.assertEqual(restore_forged(state, lots, lambda r: set_world_5(r, "M0", owner=None)), INCOHERENT)

    def test_humans_then_robots_of_the_owner(self):
        # Q14 et Q16 : E émigre 9 humains vers M0 (2 robots), M y décharge 3 robots. Les humains d'abord : 8 tués,
        # M0 humain à M (1 humain) ; puis les 3 robots de M le robotisent de nouveau (1 humain tué).
        state = r8.setup(replace(war("FM", "M", "M0", 4, 4), peaceful=True), robots=(("FM", 3),),
                         E0={"industries": 10}, M0={"population": 2, "industries": 10})
        o = emigrate("e", "E", "E0", "M0", 9)
        result = r8.finish(o, UM, state=state)
        self.assertEqual(phase(result, "5")[-3:], [("robots_detruits", "M0", "M", None, 2),
                                                    ("populations_tuees", "M0", "M", "M", 1),
                                                    ("robotisation_par_dechargement", "M0", "M", None, None)])
        self.assertEqual(r8.owner_pop(result, "M0")[::2], ("M", True))
        self.assertIsNone(mesure.cycle_restore(state, (("E", (o,)), ("M", (UM,))), 0))


# --- Q17 : attaques concurrentes sur un monde touché avant le conflit ---------------------------------------------


class Q17DisturbedWorldTests(unittest.TestCase):
    """NBL-D237 : la condition `robot_clash_disturbed` ne lève plus ; le conflit se lit sur le monde du moment."""

    def state(self):
        return r8.setup(war("FJ", "J", "M0", 12, peaceful=True), war("FK", "K", "M0", 6, peaceful=True))

    def test_robots_built_the_same_turn(self):
        # M construit 4 robots sur M0 (10 + 4 au poids 5), J en lance 20, K 4 : J garde 20 − 18 = 2 et prend M0.
        c = Order("c", "M", Action.BUILD_ROBOTS, "M0", None, 4)
        a, b = r5.attack("a", "J", "FJ", 20), r5.attack("b", "K", "FK", 4)
        state = self.state()
        result = r8.finish(c, a, b, state=state)
        self.assertIn(("arrivee_robots_construits", "M0", "M", None, 4), phase(result, "5"))
        self.assertEqual(phase(result, "14")[2:], [
            ("robots_detruits", "M0", "J", "M", 18), ("robots_detruits", "M0", "K", "J", 4),
            ("robots_detruits", "M0", "M", "J", 14), ("capture_robots", "M0", "J", "M", None)])
        self.assertEqual(r8.owner_pop(result, "M0"), ("J", 2, True))
        lots = (("M", (c,)), ("J", (a,)), ("K", (b,)))
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        # Contrefaçon plausible : conflit lu sur les 10 robots de l'ouverture (J garderait 6).
        self.assertEqual(restore_forged(state, lots, lambda r: set_world(r, "M0", population=6)), INCOHERENT)
        self.assertEqual(restore_forged(state, lots, edit_events(
            lambda e: replace(e, amount=10) if e.kind == "robots_detruits" and e.player == "M" else e)), INCOHERENT)


# --- Q18 : flotte vidée de ses VT après avoir transformé tous ses VC ----------------------------------------------


class Q18EmptiedFleetTests(unittest.TestCase):
    """NBL-D238 : les robots sont lancés, la flotte reste vide ; cas inatteignable par les tirs actuels (les VC sont
    détruits avant les VT, `duel._damage_for_strength`)."""

    def test_robots_are_launched_and_the_fleet_stays_empty(self):
        before = Fleet("FJ", "J", "E0", 2, 1, 0)
        now = replace(before, vt=0)
        worlds = {w.id: w for w in r8.STATE.worlds}
        fleets, events, outcomes = {"FJ": now}, [], []
        o = r5.attack("a", "J", "FJ", 4)
        robotized, kills = engine._resolve_robot_attacks(
            (o,), {"FJ": before}, worlds, fleets, frozenset(r8.STATE.robots), set(), events,
            lambda order, reason=None: outcomes.append((order.id, reason)))
        self.assertEqual(outcomes, [("a", None)])
        self.assertEqual((fleets["FJ"].vc, fleets["FJ"].vt), (0, 0))
        self.assertIn(Event("14", "attaque_robots", "FJ", "J", "E0", 4), events)
        # 4 robots contre les 10 habitants de E0 : 10 tués (2 points chacun), 2 robots détruits.
        self.assertEqual(kills["J"], 20)

    def test_vc_are_lost_before_vt(self):
        from nebula.duel import NavalForce, _damage_for_strength
        from fractions import Fraction
        for vc, vt in ((1, 1), (2, 3), (4, 1)):
            force = NavalForce(vc, vt, 0, 100, 100, 1)
            for hit in range(1, 12):
                damage = _damage_for_strength(Fraction(hit), force)
                self.assertTrue(damage.vt_lost == 0 or damage.vc_lost == vc)


# --- Q19 : bombes concurrentes, bombe et attaque de robots --------------------------------------------------------


D_M = r7.drop("d", "M", "FM")


def bomb_and_robots(**worlds):
    return r7.setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 6), bombs=("FM",),
                    E0={"vp": 5, "industries": 4, **worlds})


def two_bombs():
    return r7.setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 1, peaceful=True),
                    bombs=("FK", "FM"), E0={"vp": 5, "industries": 3})


class Q19BombTests(unittest.TestCase):
    """NBL-D239 (règle de NBL-D223) : la bombe d'abord, les robots ensuite sur le monde rasé ; deux bombes, destructions
    partagées à parts égales."""

    def test_bomb_then_robots(self):
        a = r5.attack("a", "K", "FK", 8)
        state = bomb_and_robots()
        self.assertEqual((r7.deposit(state, "M", D_M), r7.deposit(state, "K", a)), (set(), set()))
        result = r7.finish(D_M, a, state=state)
        fourteen = phase(result, "14")
        self.assertEqual(fourteen[0], ("attaque_robots", "FK", "K", "E0", 8))
        self.assertEqual(fourteen[-1], ("capture_robots", "E0", "K", None, None))
        self.assertLess(fourteen.index(("monde_bombe", "E0", "M", "E", 10)), len(fourteen) - 1)
        w = r7.world(result, "E0")
        self.assertEqual((w.owner, w.population, w.cap, w.industries, w.vp, "E0" in result.robots),
                         ("K", 8, 0, 0, 0, True))
        self.assertEqual(r7.points(result, "M")["populations_detruites"], 20)
        self.assertEqual(r7.points(result, "K")["populations_detruites"], 0)
        lots = (("M", (D_M,)), ("K", (a,)))
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        # Contrefaçons : conflit publié avant la bombe ; monde laissé rasé et neutre.
        def conflict_first(r):
            events = list(r.events)
            capture = next(e for e in events if e.kind == "capture_robots")
            events.remove(capture)
            events.insert(events.index(next(e for e in events if e.kind == "monde_bombe")), capture)
            return replace(r, events=tuple(events))
        self.assertEqual(restore_forged(state, lots, conflict_first), INCOHERENT)
        self.assertEqual(restore_forged(state, lots, lambda r: drop_robots(
            set_world(edit_events(lambda e: None if e.kind == "capture_robots" else e)(r), "E0", owner=None,
                      population=0), "E0")), INCOHERENT)

    def test_bomb_and_two_attacks(self):
        state = r7.setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 6), war("FJ", "J", "E0", 6),
                         bombs=("FM",))
        a, c = r5.attack("a", "K", "FK", 8), r5.attack("c", "J", "FJ", 4)
        result = r7.finish(D_M, a, c, state=state)
        self.assertEqual(phase(result, "14")[-3:], [("robots_detruits", "E0", "J", "K", 4),
                                                     ("robots_detruits", "E0", "K", "J", 4),
                                                     ("capture_robots", "E0", "K", None, None)])
        self.assertIsNone(mesure.cycle_restore(state, (("M", (D_M,)), ("K", (a,)), ("J", (c,))), 0))

    def test_same_player_bomb_and_attack_still_raise(self):
        state = r7.setup(war("FM", "M", "N", 1, peaceful=True), war("GM", "M", "N", 3, peaceful=True), bombs=("FM",))
        self.assertEqual(r7.refusal(state, D_M, r5.attack("a", "M", "GM", 2)), "bombe_et_attaque_robots_hors_tranche")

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
        self.assertIsNone(mesure.cycle_restore(state, lots, 0))
        # Contrefaçon : tout au premier largueur (lecture d'avant le lot Q).
        def all_to_first(r):
            out = []
            for x in r.events:
                if x.kind.endswith("_par_bombe") and x.player == "M":
                    continue
                if x.kind.endswith("_par_bombe"):
                    total = sum(y.amount for y in r.events if y.kind == x.kind)
                    x = replace(x, amount=total)
                out.append(x)
            return replace(r, events=tuple(out))
        self.assertEqual(restore_forged(state, lots, all_to_first), INCOHERENT)
        self.assertEqual(restore_forged(state, lots, edit_events(
            lambda x: replace(x, amount=6) if x.kind == "populations_tuees_par_bombe" and x.player == "K"
            else replace(x, amount=4) if x.kind == "populations_tuees_par_bombe" else x)), INCOHERENT)

    def test_shares(self):
        parts = engine.bomb_shares([("FM", "M"), ("FK", "K"), ("GM", "M")], {"humans": 10, "mp": 1})
        self.assertEqual(parts, (("K", "FK", {"humans": 4, "mp": 1}), ("M", "FM", {"humans": 6, "mp": 0})))


if __name__ == "__main__":
    unittest.main()
