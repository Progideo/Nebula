"""Lot J (NBL-D203 à NBL-D205) : robots de plusieurs joueurs, ou robots et populations, arrivés sur un même monde au
poids 5.

Carte de R8 (`test_robotron_cargaison`) : M0 robotisé de M (lié à N), N neutre et vide ; M émigre des robots de M0
vers N, J ou P déchargent des robots sur N, E ou P y déchargent des non-convertis. Chaque lot est accepté et se résout
seul (NBL-D70) ; le tour combiné levait `emigrations_robots_concurrentes_hors_tranche` ou
`emigration_robots_et_populations_hors_tranche` (NBL-D93, NBL-D140).
"""

from dataclasses import replace
import unittest

from nebula.coloniser import Action, Event, Order, UnsupportedScenario
import test_robotron_cargaison as r8
from test_missionnaire_conversion import war
from test_tours_combines import restore_forged
from test_attaques_concurrentes import edit_events, set_world
import test_attaques_concurrentes as attaques
from test_robotron_attaque import attack


def emigrate(ident, amount):
    return Order(ident, "M", Action.EMIGRATE_ROBOTS, "M0", "N", amount)


def neutral(landed=1, people=0):
    """N neutre et vide : FM (M) observe, FJ (J) porte `landed` robots, FP (P) porte `people` non-convertis."""
    fleets = [war("FM", "M", "N", 2), war("FJ", "J", "N", 2, 4)]
    if people:
        fleets.append(war("FP", "P", "N", 2, 4))
    return r8.setup(*fleets, robots=(("FJ", landed),), cargo=(("FP", people),) if people else (), N={"population": 0})


def fives(result):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == "5"]


def set_world_5(r, ident, **kw):
    """Contrefaçon du monde au cadre « 5 » et aux cadres suivants."""
    labels = [p.phase for p in r.phases]
    frames = list(r.phases)
    for i in range(labels.index("5"), len(frames)):
        frames[i] = replace(frames[i], worlds=tuple(replace(w, **kw) if w.id == ident else w for w in frames[i].worlds))
    return replace(r, phases=tuple(frames))


LAND = r8.unload_r("j", "J", "FJ")
PEOPLE = r8.unload("p", "P", "FP")


class ConcurrentRobotArrivalTests(unittest.TestCase):
    """NBL-D203 : conflit A4 des robots arrivés, puis les survivants comme une émigration seule."""

    def test_each_lot_is_accepted_alone(self):
        state = neutral()
        self.assertEqual(r8.deposit(state, "M", emigrate("m", 3)), set())
        self.assertEqual(r8.deposit(state, "J", LAND), set())

    def test_strongest_keeps_the_difference_and_takes_the_world(self):
        # M 3 robots émigrés, J 1 robot déchargé : M garde 3 − 1 = 2 robots et prend N, vide.
        result = r8.finish(emigrate("m", 3), LAND, state=neutral())
        self.assertEqual(fives(result)[2:], [
            ("robots_detruits", "N", "J", "M", 1), ("robots_detruits", "N", "M", "J", 1),
            ("capture_robots", "N", "M", None, None)])
        self.assertEqual(r8.owner_pop(result, "N"), ("M", 2, True))
        # L'ordre de saisie ne change rien.
        self.assertEqual(r8.finish(LAND, emigrate("m", 3), state=neutral()).events, result.events)

    def test_tie_leaves_the_world_neutral(self):
        result = r8.finish(emigrate("m", 2), r8.unload_r("j", "J", "FJ"), state=neutral(landed=2))
        self.assertNotIn("capture_robots", {e.kind for e in result.events})
        self.assertEqual(r8.owner_pop(result, "N"), (None, 0, False))

    def test_owned_world_is_resolved_since_q14(self):
        # Robots de M (renfort de M0) et de P (déchargeur déclaré) sur M0 : levé jusqu'au lot Q ; bloc C (Q14,
        # NBL-D234) : conflit A4, les robots de M0 comptés avec ceux de M (voir `tests/test_lot_q_robots.py`).
        state = r8.setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                         robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        result = r8.finish(r8.unload_r("a", "M", "FM"), r8.unload_r("b", "P", "FP"), state=state)
        self.assertEqual(r8.owner_pop(result, "M0")[0], "M")


class RobotsAndPopulationsTests(unittest.TestCase):
    """NBL-D204 : les populations arrivent d'abord (§ IV.2), puis les robots attaquent toute la population."""

    def test_populations_then_robots(self):
        # P décharge 4 non-convertis et prend N ; les 3 robots de M en tuent 4 et 1 robot meurt : M prend N avec 2.
        result = r8.finish(emigrate("m", 3), PEOPLE, state=neutral(people=4))
        self.assertIn(("capture_emigration", "N", "P", None, None), fives(result))
        self.assertEqual(fives(result)[-3:], [
            ("populations_tuees", "N", "M", "P", 4), ("robots_detruits", "N", "M", "P", 1),
            ("capture_robots", "N", "M", "P", None)])
        self.assertEqual(r8.owner_pop(result, "N"), ("M", 2, True))

    def test_populations_and_robots_both_die(self):
        # 1 robot contre 4 non-convertis : il en tue 4 et 4 populations le tuent : N redevient neutre et vide.
        result = r8.finish(emigrate("m", 1), PEOPLE, state=neutral(people=4))
        self.assertEqual(r8.owner_pop(result, "N"), (None, 0, False))
        self.assertIn(("monde_vide_apres_emigration_de_robots", "N", "M", "P", None), fives(result))
        # 1 robot contre 3 : il les tue et survit (3 // 4 = 0) : M prend N.
        result = r8.finish(emigrate("m", 1), r8.unload("p", "P", "FP", 3), state=neutral(people=4))
        self.assertEqual(r8.owner_pop(result, "N"), ("M", 1, True))

    def test_three_players(self):
        # M 3 et J 1 robots, P 4 non-convertis : M garde 2 robots, qui tuent les 4 non-convertis ; 1 robot meurt.
        result = r8.finish(emigrate("m", 3), LAND, PEOPLE, state=neutral(people=4))
        self.assertEqual(r8.owner_pop(result, "N"), ("M", 1, True))

    def test_same_player_robots_and_populations_still_raise(self):
        state = r8.setup(war("FM", "M", "N", 2, 4), cargo=(("FM", 2),), N={"population": 0})
        with self.assertRaises(UnsupportedScenario) as raised:
            r8.finish(emigrate("m", 2), r8.unload("p", "M", "FM"), state=state)
        self.assertEqual(str(raised.exception), "emigration_robots_et_populations_hors_tranche")


class CheckpointTests(unittest.TestCase):
    """NBL-D205 : le point de reprise rejoue le conflit du poids 5 ; contrefaçons refusées."""

    CASES = {
        "robots": (lambda: neutral(), (("M", (emigrate("m", 3),)), ("J", (LAND,)))),
        "egalite": (lambda: neutral(landed=2), (("M", (emigrate("m", 2),)), ("J", (r8.unload_r("j", "J", "FJ"),)))),
        "mixte": (lambda: neutral(people=4), (("M", (emigrate("m", 3),)), ("P", (PEOPLE,)))),
        "trois": (lambda: neutral(people=4), (("M", (emigrate("m", 3),)), ("J", (LAND,)), ("P", (PEOPLE,)))),
    }

    def test_restore_is_exact(self):
        for name, (state, lots) in self.CASES.items():
            with self.subTest(name):
                self.assertIsNone(restore_forged(state(), lots, lambda r: r))

    def test_forgeries_are_refused(self):
        forges = {
            "perte_gonflee": edit_events(lambda e: replace(e, amount=e.amount + 1)
                                         if e.kind == "robots_detruits" and e.phase == "5" else e),
            "perte_retiree": edit_events(lambda e: None if e.kind == "robots_detruits" and e.player == "J" else e),
            "capture_retiree": edit_events(lambda e: None if e.kind == "capture_robots" else e),
            "capture_vers_J": edit_events(lambda e: replace(e, player="J") if e.kind == "capture_robots" else e),
            "survivants": lambda r: set_world_5(r, "N", population=5),
            "proprietaire": lambda r: set_world_5(r, "N", owner="J"),
            "tues_retires": edit_events(lambda e: None if e.kind == "populations_tuees" else e),
            "capture_emigration_vers_M": edit_events(
                lambda e: replace(e, player="M") if e.kind == "capture_emigration" else e),
        }
        for case in ("robots", "mixte", "trois"):
            state, lots = self.CASES[case]
            for name, forge in forges.items():
                with self.subTest(case=case, forge=name):
                    probe = forge(r8.finish(*(o for _, lot in lots for o in lot), state=state()))
                    if probe == r8.finish(*(o for _, lot in lots for o in lot), state=state()):
                        continue  # Contrefaçon sans objet dans ce cas.
                    self.assertEqual(restore_forged(state(), lots, forge), "point_de_reprise_incoherent")


class SingleAttackForgeryTests(unittest.TestCase):
    """NBL-D205 (lacune relevée par la revue du lot I) : l'issue d'une attaque de robots seule est rejouée."""

    def test_single_attack_forgeries_are_refused(self):
        lots = (("M", (attack("a", "M", "FM", 20),)),)
        to_j = edit_events(lambda e: replace(e, player="J") if e.kind == "capture_robots" else e)
        dropped = edit_events(lambda e: None if e.kind == "capture_robots" else e)
        self.assertIsNone(restore_forged(attaques.robotized(), lots, lambda r: r))
        forges = {
            "capture_retiree": dropped,
            "capture_vers_J": to_j,
            "capture_vers_J_et_monde": lambda r: set_world(to_j(r), "P0", owner="J"),
            "proprietaire_inchange": lambda r: set_world(dropped(r), "P0", owner="P"),
            "survivants": lambda r: set_world(r, "P0", population=7),
            "monde_retire_des_robots": lambda r: replace(r, robots=tuple(x for x in r.robots if x != "P0")),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(attaques.robotized(), lots, forge), "point_de_reprise_incoherent")
        # Monde humain : populations tuées retirées ; monde vidé : évènement retiré.
        human = (("M", (attaques.A4,)),)
        self.assertIsNone(restore_forged(attaques.human(), human, lambda r: r))
        self.assertEqual(restore_forged(attaques.human(), human, edit_events(
            lambda e: None if e.kind == "populations_tuees" else e)), "point_de_reprise_incoherent")
        emptied = (("M", (attack("a", "M", "FM", 10),)),)
        self.assertIsNone(restore_forged(attaques.robotized(), emptied, lambda r: r))
        self.assertEqual(restore_forged(attaques.robotized(), emptied, edit_events(
            lambda e: None if e.kind == "monde_vide_apres_attaque" else e)), "point_de_reprise_incoherent")


if __name__ == "__main__":
    unittest.main()
