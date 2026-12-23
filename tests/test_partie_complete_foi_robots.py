"""NBL-D334, NBL-D335 (I1, I2, I3, I5 ; PC10 à PC12, PC14) : robots et Foi dans `complet/1`.

R02 § VI.4 p. 29 (martyrs, Jihad), § VI.4.2 pp. 30–31 (conversion), § VI.5.1 pp. 31–32 (un robot tue quatre populations).
Chaque scène passe par le dépôt réel, gardes comprises, puis par le tour joué, la reprise et l'oracle du générateur ; les
montants attendus sont comptés à la main depuis R02.
"""

import inspect
import random
import unittest
from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

import partie_complete_mesure as M
import test_partie_complete_noms as N
import test_partie_complete_revue as RV
from nebula import _complete_guard as G
from nebula import coloniser as C
from nebula._jihad_turn import seed_jihad_ledger
from nebula.knowledge import (
    OwnConvertFleet, OwnPosturedFleet, OwnRobotFleet, carried_converts, carried_robots,
)
from nebula.coloniser import Action, Event, InvalidTurn, Order, UnsupportedScenario


def kinds(result, *names):
    return [(e.phase, e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.kind in names]


DEATHS = ("convertis_tues_par_robots", "martyrs_robots")


class RuleTests(unittest.TestCase):
    """Partage pur des tués."""

    def test_plusieurs_foi_aux_plus_forts_restes(self):
        self.assertEqual(C.split_faith_loss(0, {"A": 3}), Counter())
        self.assertEqual(C.split_faith_loss(3, {"A": 5}), {"A": 3})
        # 4 × 5/8 = 2,5 et 4 × 3/8 = 1,5 : restes égaux, à la Foi qui a le plus de convertis.
        self.assertEqual(C.split_faith_loss(4, {"A": 3, "B": 5}), {"A": 1, "B": 3})
        # Tout égal : ordre des joueurs.
        self.assertEqual(C.split_faith_loss(1, {"B": 2, "A": 2}), {"A": 1})
        for held in ({"A": 1, "B": 7}, {"A": 4, "B": 4, "C": 1}):
            for lost in range(sum(held.values()) + 1):
                got = C.split_faith_loss(lost, held)
                self.assertEqual(sum(got.values()), lost)
                self.assertTrue(all(got[f] <= n for f, n in held.items()))

    def test_morts_et_martyrs(self):
        killed = [Event("14", "populations_tuees", "W", "J1", None, 8)]
        present = Counter({"J7": 6})
        # 8 tués parmi 14 dont 6 convertis : 8 × 6/14 = 3,43, soit 3 convertis, 3 martyrs.
        self.assertEqual(C.faith_death_events(killed, 14, present, [], {}),
                         [Event("14", "convertis_tues_par_robots", "W", "J1", "J7", 3),
                          Event("14", "martyrs_robots", "W", "J7", "J1", 3)])
        self.assertEqual(present, {"J7": 3})
        # Demi-unité aux non-convertis (NBL-D53) : 1 tué parmi 2 dont 1 converti.
        self.assertEqual(C.faith_death_events([replace(killed[0], amount=1)], 2, Counter({"J7": 1}), [], {}), [])
        # Ni sa propre Foi, ni la cible du Jihad ne font de martyrs (R02 § VI.4 p. 29).
        for author, jihads in (("J7", {}), ("J1", {"J7": "J1"})):
            got = C.faith_death_events([replace(killed[0], player=author)], 14, Counter({"J7": 6}), [], jihads)
            self.assertEqual([e.kind for e in got], ["convertis_tues_par_robots"])

    def test_meme_joueur_robots_et_populations(self):
        # PC20 reste levé ; la Foi des convertis, elle, n'est pas un expéditeur (NBL-D235).
        call = lambda senders: C._robot_meetings({"W": 2}, {"W": Counter(J1=2)}, {"W": Counter(J1=3)}, {"W": Counter(J1=3)},
                                                 {}, set(), senders)
        self.assertEqual(call({"W": {"J2"}}), {"W"})
        with self.assertRaises(UnsupportedScenario):
            call({"W": {"J1"}})
        with self.assertRaises(UnsupportedScenario):  # Autres profils : convertis arrivés toujours levés.
            C._robot_meetings({"W": 2}, {"W": Counter(J1=2)}, {"W": Counter(J2=3)}, {"W": Counter(J1=3)}, {}, set())

    def test_code_retire(self):
        self.assertNotIn('UnsupportedScenario("convertis_sur_monde_robotise', inspect.getsource(C.resolve_turn))
        self.assertFalse(hasattr(M, "hidden_mission"))


class SceneTests(unittest.TestCase):
    setUpClass = classmethod(N.NamesTests.setUpClass.__func__)
    tearDownClass = classmethod(N.NamesTests.tearDownClass.__func__)
    turn = N.NamesTests.turn
    world = N.NamesTests.world

    def tearDown(self):
        self.assertEqual({k: v for k, v in M.ORACLE.items() if "ECART" in k}, {})

    def play(self, worlds=None, converts=(), moves=None, robots=(), meet=None):
        """Mondes modifiés, flottes placées, puis un tour sans ordre qui publie la scène.

        `meet` : monde où une flotte en paix du Missionnaire attend, pour rencontrer la cible de son Jihad."""
        b, worlds, moves = self.bench, worlds or {}, dict(moves or {})
        if meet:
            moves[b.fleet(self.Mi).id] = {"world": meet}
        placed = tuple(replace(w, **worlds.get(w.id, {})) for w in b.state0.worlds)
        fleets = tuple(replace(f, **{"vc": 9, "vt": 2, "peaceful": True, "cargo_mp": 0, **moves[f.id]})
                       if f.id in moves else f for f in b.state0.fleets)
        g = RV.PlunderReviewTests.game(self, [w for w in placed if w.id in worlds], converts, fleets=fleets,
                                       jihad=seed_jihad_ledger(placed),
                                       robots=tuple(sorted({*b.state0.robots, *robots})))
        self.turn(g, {})
        return g

    def jihad(self, target):
        """Déclaré le tour même, il est actif aussitôt (NBL-D62)."""
        return {self.Mi: [Order("j", self.Mi, Action.DECLARE_JIHAD, self.Mi, target)]}

    def faith(self, g, world):
        return sum(c.count for c in g.state.converts if c.world == world)

    def motives(self, result, player):
        return dict(next(s for s in result.scores if s.player == player).motives)

    # ------------------------------------------------------------------------------- attaques de robots (I1)

    def attack(self, vc, converts=5, amount=2, target=None):
        fleet = self.bench.fleet(self.R)
        g = self.play({"10": {"population": 11, "cap": 30}}, [("10", self.Mi, converts)],
                      {fleet.id: {"world": "10", "vc": vc}}, meet="10" if target else None)
        before = self.world(g, "10").population, self.faith(g, "10")
        return g, before, self.turn(g, {
            self.R: [Order("a", self.R, Action.ROBOT_ATTACK, fleet.id, None, amount)],
            **(self.jihad(target) if target else {})})

    def test_attaque_partielle(self):
        g, before, result = self.attack(9)
        self.assertEqual(before, (12, 6))
        # 2 robots tuent 8 des 12 populations ; 8 × 6/12 = 4 convertis, 4 martyrs à 2 points.
        self.assertEqual(kinds(result, *DEATHS), [("14", DEATHS[0], "10", self.R, self.Mi, 4),
                                                  ("14", DEATHS[1], "10", self.Mi, self.R, 4)])
        self.assertEqual(self.motives(result, self.Mi)["martyrs"], 8)
        self.assertEqual(self.motives(result, self.R)["populations_detruites"], 16)
        self.assertNotIn("10", g.state.robots)
        self.assertGreaterEqual(self.faith(g, "10"), 2)

    def test_attaque_qui_robotise(self):
        # Tous les humains meurent : le monde est robotisé, sans converti (§ VI.5.1 p. 31).
        g, before, result = self.attack(23, amount=10)
        self.assertEqual(kinds(result, *DEATHS)[1][-1], before[1])
        self.assertIn("10", g.state.robots)
        self.assertEqual(self.faith(g, "10"), 0)

    def test_attaque_par_la_cible_du_jihad(self):
        # « sauf s'ils sont tués par la cible de son Jihad » (§ VI.4 p. 29).
        g, before, result = self.attack(9, target=self.R)
        self.assertEqual(g.state.jihad.jihads[0].target, self.R)
        self.assertEqual(kinds(result, *DEATHS), [("14", DEATHS[0], "10", self.R, self.Mi, 4)])
        self.assertFalse(self.motives(result, self.Mi).get("martyrs"))

    # --------------------------------------------------------------------- robots et humains au poids 5 (I2, I5)

    def emigrate_robots(self, owner, sender_converts=False, target=None):
        fleet = self.bench.fleet(owner)
        worlds = {"7": {"industries": 0, "vi": 0, "vp": 0, **(target or {})}, "37": {"owner": owner, "mp": 9, "industries": 4}}
        converts = [("7", self.Mi, 5)] if not sender_converts else [("3", self.Mi, 6)]
        if sender_converts:
            worlds["3"] = {"owner": self.X, "population": 12, "cap": 20, "mp": 9, "industries": 9}
        return self.play(worlds, converts, {fleet.id: {"world": "7"}})

    def test_emigration_de_robots(self):
        g = self.emigrate_robots(self.R)
        self.assertEqual((self.world(g, "7").population, self.faith(g, "7")), (13, 6))
        result = self.turn(g, {self.R: [Order("e", self.R, Action.EMIGRATE_ROBOTS, "37", "7", 2)]})
        # 8 tués sur 13 : 8 × 6/13 = 3,69, soit 4 convertis.
        self.assertEqual(kinds(result, *DEATHS), [("5", DEATHS[0], "7", self.R, self.Mi, 4),
                                                  ("5", DEATHS[1], "7", self.Mi, self.R, 4)])

    def test_robots_du_missionnaire(self):
        # PC12 : −1 par population d'un joueur quelconque, +2 contre la cible du Jihad ; ses morts ne sont pas ses martyrs.
        g = self.emigrate_robots(self.Mi)
        result = self.turn(g, {self.Mi: [Order("e", self.Mi, Action.EMIGRATE_ROBOTS, "37", "7", 2)]})
        self.assertEqual(kinds(result, *DEATHS), [("5", DEATHS[0], "7", self.Mi, self.Mi, 4)])
        self.assertEqual(self.motives(result, self.Mi)["destructions_en_combat"], -8)
        self.assertFalse(self.motives(result, self.Mi).get("martyrs"))

    def test_robots_du_missionnaire_contre_la_cible(self):
        fleet, home = self.bench.fleet(self.Mi), "7"
        g = self.play({home: {"industries": 0, "vi": 0, "vp": 0, "owner": self.E}, "37": {"owner": self.Mi}},
                      moves={fleet.id: {"world": "37", "vt": 4}, self.bench.fleet(self.E).id: {"world": home}})
        self.turn(g, {self.Mi: [Order("c", self.Mi, Action.LOAD_ROBOTS, fleet.id, None, 2),
                                Order("m", self.Mi, Action.MOVE, fleet.id, home)]})
        before = self.world(g, home).population
        result = self.turn(g, {
            self.E: [Order("g", self.E, Action.GRANT_UNLOAD_POPULATION, self.E, self.Mi)],
            self.Mi: [*self.jihad(self.E)[self.Mi], Order("d", self.Mi, Action.UNLOAD_ROBOTS, fleet.id, None, 2)]})
        self.assertGreater(before, 8)
        self.assertEqual([e[-1] for e in kinds(result, "populations_tuees")], [8])
        got = self.motives(result, self.Mi)
        self.assertEqual((sum(v for k, v in got.items() if "jihad" in k), got.get("destructions_en_combat", 0)), (16, 0))

    def test_convertis_et_robots_arrives_ensemble(self):
        # NBL-D235 : populations d'abord, puis les robots ; les convertis comptent pour leur Foi.
        g = self.emigrate_robots(self.R, True, {"population": 2})
        result = self.turn(g, {
            self.R: [Order("r", self.R, Action.EMIGRATE_ROBOTS, "37", "7", 1)],
            self.X: [Order("e", self.X, Action.EMIGRATE_CONVERTS, "3", "7", 6)]})
        self.assertEqual(kinds(result, "emigration_convertis"), [("5", "emigration_convertis", "3", self.Mi, "7", 6)])
        # 4 tués sur 8 dont 6 convertis : 3.
        self.assertEqual(kinds(result, *DEATHS), [("5", DEATHS[0], "7", self.R, self.Mi, 3),
                                                  ("5", DEATHS[1], "7", self.Mi, self.R, 3)])

    def test_convertis_sur_un_monde_robotise(self):
        # I5 : ils combattent les robots comme des populations ; ceux de la cible du Jihad ne font pas de martyrs.
        for jihad in (False, True):
            g = self.play({"3": {"owner": self.X, "population": 12, "cap": 20, "mp": 9, "industries": 9},
                           "7": {"owner": self.R, "population": 4, "cap": 20, "industries": 0, "vi": 0, "vp": 0}},
                          [("3", self.Mi, 6)], {self.bench.fleet(self.R).id: {"world": "7"}}, robots=("7",), meet="7" if jihad else None)
            result = self.turn(g, {self.X: [Order("e", self.X, Action.EMIGRATE_CONVERTS, "3", "7", 6)],
                                   **(self.jihad(self.R) if jihad else {})})
            self.assertEqual(kinds(result, "populations_tuees", "robots_detruits"), [
                ("5", "populations_tuees", "7", self.R, None, 6), ("5", "robots_detruits", "7", self.R, None, 1)])
            self.assertEqual(kinds(result, *DEATHS)[1:], [] if jihad else [("5", DEATHS[1], "7", self.Mi, self.R, 6)])
            self.assertEqual((self.world(g, "7").population, "7" in g.state.robots), (3, True))

    # --------------------------------------------------------------------------- pas de conversion (I3, NBL-D335)

    def test_vc_en_guerre_sans_effet(self):
        fleet = self.bench.fleet(self.Mi)
        g = self.play({"7": {"owner": self.R, "population": 4, "cap": 20, "industries": 0, "vi": 0, "vp": 0}},
                      (), {fleet.id: {"world": "7", "vc": 30}}, robots=("7",))
        result = self.turn(g, {self.Mi: [Order("w", self.Mi, Action.SET_WAR, fleet.id)]})
        self.assertEqual([e for e in result.events if e.phase == "conversion"], [])
        self.assertEqual([d for d in result.draws if "conversion" in str(d.key)], [])
        self.assertEqual((self.world(g, "7").population, self.world(g, "7").owner, self.faith(g, "7")), (4, self.R, 0))

    def test_instantane_refuse(self):
        state = self.bench.state0
        world = next(w for w in state.worlds if w.id == "37")
        self.assertIn(world.id, state.robots)
        self.assertGreater(world.population, 1)
        with self.assertRaisesRegex(InvalidTurn, "convertis_sur_monde_robotise"):
            C._check_snapshot(replace(state, converts=(C.Converts(world.id, self.Mi, 1),)))

    # ------------------------------------------------------------------------------------------------- reprise

    def test_contrefacons_refusees(self):
        b = self.bench
        fleet = b.fleet(self.R)
        site = replace(next(w for w in b.state0.worlds if w.id == "10"), population=12, cap=30)
        g = RV.PlunderReviewTests.game(self, (site,), [("10", self.Mi, 6)], fleets=tuple(
            replace(f, world="10", vc=9, vt=2, peaceful=True) if f.id == fleet.id else f for f in b.state0.fleets))
        result, verdict = b.cycle(g, {self.R: [Order("a", self.R, Action.ROBOT_ATTACK, fleet.id, None, 2)]})
        self.assertIsNone(verdict(result))
        self.assertEqual(verdict.verified.status.value, "conforme")
        self.assertEqual(kinds(result, *DEATHS)[0][-1], 4)

        def edited(change, points=0, converts=0):
            fake = replace(result, events=tuple(x for e in result.events for x in change(e)))
            if points:
                fake = RV.bumped(fake, self.Mi, "martyrs", points)
            if converts:
                fake = replace(fake, converts=tuple(replace(c, count=c.count + converts) for c in fake.converts))
            return fake

        dead, martyr = DEATHS
        one = lambda *names: lambda e: (replace(e, amount=e.amount - 1) if e.kind in names else e,)
        forged = {
            "un mort de moins": edited(one(dead, martyr), -2, 1),
            "martyr oublié": edited(one(martyr), -2),
            "sans martyrs": edited(lambda e: () if e.kind == martyr else (e,), -8),
            "sans morts": edited(lambda e: () if e.kind in DEATHS else (e,), -8, 4),
            "auteur changé": edited(lambda e: (replace(e, player=self.E) if e.kind == dead else e,)),
            "registre seul": edited(lambda e: (e,), 0, 1),
            "points seuls": edited(lambda e: (e,), 2),
        }
        for label, fake in forged.items():
            with self.subTest(label):
                self.assertNotEqual(fake, result)
                self.assertIn(verdict(fake), ("reprise", "publication"))


class SeveralFaithsTests(unittest.TestCase):
    """PC14 appliquée aux tués par des robots : deux Foi sur le même monde avant la conversion (NBL-D54)."""

    def test_deux_foi(self):
        seed = next(s for s in range(200) if Counter(
            p.role for p in M.make_start(random.Random(s), s, M.CLASSES)[0].players)["missionnaire"] == 2)
        b = RV.Bench(seed)
        R = b.player("robotron")
        F, H = sorted(p for p, r in b.roles.items() if r == "missionnaire")
        sender = next(w for w in b.state0.worlds if w.id in b.state0.robots and w.owner == R)
        worlds = {w.id: w for w in b.state0.worlds}
        home = {w.owner: w.id for w in b.state0.worlds if w.owner}
        site = next(worlds[i] for i in sender.links if worlds[i].owner is None and worlds[i].kind == "ordinaire")
        other = next(w for w in b.state0.worlds if w.owner == H and w.id not in b.state0.robots)
        changed = {
            sender.id: replace(sender, population=9, cap=20, mp=9, industries=9),
            site.id: replace(site, population=8, cap=30, industries=0, vi=0, vp=0, mining_capacity=0, mp=0,
                             links=tuple(sorted({*site.links, other.id}))),
            other.id: replace(other, population=12, cap=30, mp=20, industries=9,
                              links=tuple(sorted({*other.links, site.id})))}
        placed = tuple(changed.get(w.id, w) for w in b.state0.worlds)
        g = RV.PlunderReviewTests.game(SimpleNamespace(bench=b), tuple(changed.values()),
                                       [(site.id, F, 5), (other.id, H, 6)], jihad=seed_jihad_ledger(placed))
        self.assertIn(R, home)
        result, verdict = b.cycle(g, {
            R: [Order("r", R, Action.EMIGRATE_ROBOTS, sender.id, site.id, 2)],
            H: [Order("e", H, Action.EMIGRATE_CONVERTS, other.id, site.id, 3)]})
        deaths = kinds(result, *DEATHS)
        # 8 tués sur 11 dont 8 convertis : 5,8 → 6 ; 6 × 5/8 = 3,75 et 6 × 3/8 = 2,25 : 4 et 2.
        self.assertEqual({e[4]: e[5] for e in deaths if e[1] == DEATHS[0]}, {F: 4, H: 2})
        self.assertEqual({e[3]: e[5] for e in deaths if e[1] == DEATHS[1]}, {F: 4, H: 2})
        self.assertIsNone(verdict(result))
        self.assertEqual(verdict.verified.status.value, "conforme")
        swapped = replace(result, events=tuple(
            replace(e, amount=3) if e.kind in DEATHS and e.phase == "5" else e for e in result.events))
        self.assertIn(verdict(swapped), ("reprise", "publication"))


class EmptyShotSceneTests(unittest.TestCase):
    """NBL-D340 : levée du moteur et refus du dépôt réel ; règle pure dans `test_partie_complete_revue`."""
    setUpClass = classmethod(N.NamesTests.setUpClass.__func__)
    tearDownClass = classmethod(N.NamesTests.tearDownClass.__func__)
    turn, play = N.NamesTests.turn, SceneTests.play

    def test_meva_puis_tir(self):
        X = self.bench.player("explorateur")
        fleet = self.bench.fleet(X)
        site = next(w for w in self.bench.state0.worlds if w.owner not in (None, X) and not w.mining_capacity)
        g = self.play({site.id: {"vi": 5}}, (), {fleet.id: {"world": site.id, "vc": 3, "vt": 0}})
        near = next(w.links[0] for w in g.report(X).knowledge.worlds if w.id == site.id)
        lot = (Order("t", X, Action.FIRE_PROTECTIONS, fleet.id), Order("m", X, Action.MEVA, fleet.id, "P", 2),
               Order("s", X, Action.PROBE_VC, fleet.id, near))
        self.assertEqual(g.submit(X, lot), (False, {"t": {G.EMPTY_SHOT}, "m": {G.EMPTY_SHOT}}))
        self.assertEqual(M.chain(g.state, lot, 5, g.current_binding(), 0),
                         (0, "UnsupportedScenario:" + G.EMPTY_SHOT))
        self.assertTrue(g.submit(X, lot[:2])[0])
        self.assertIsNone(M.chain(g.state, lot[:2], 5, g.current_binding(), 0))


class MixedCargoTests(unittest.TestCase):
    """NBL-D339 : la partie s'arrêtait après le commit quand une flotte portait robots et convertis."""

    def test_garde(self):
        fleets = {"F": OwnRobotFleet("F", "W", 5, 5, 0, True, 0, 2), "V": OwnConvertFleet("V", "W", 5, 5, 0, True, 0, 1),
                  "E": OwnPosturedFleet("E", "W", 5, 5, 0, True)}
        robots, converts, both = (lambda f, i="a", a=a: Order(i, "J7", a, f, None, 1) for a in (
            Action.LOAD_ROBOTS, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS))
        for orders, expected in (
                ((converts("F"),), ("a",)), ((both("F"),), ("a",)), ((robots("V"),), ("a",)),
                ((robots("E"), converts("E", "b")), ("a", "b")),
                ((robots("F"), converts("V", "b"), converts("E", "c")), None)):
            found = G.mixed_cargo_diagnostics(fleets, orders, carried_robots, carried_converts)
            self.assertEqual(found, [("erreur", G.ROBOTS_AND_CONVERTS, expected)] if expected else [])

    def test_levee_avant_commit(self):
        b = RV.Bench()
        Mi = b.player("missionnaire")
        fleet, world = b.fleet(Mi), next(w for w in b.state0.worlds if w.id == b.fleet(b.player("missionnaire")).world)
        state = replace(b.state0, robot_cargo=(C.RobotCargo(fleet.id, 2),), converts=(C.Converts(world.id, Mi, 6),),
                        fleets=tuple(replace(f, vc=9, vt=9) if f.id == fleet.id else f for f in b.state0.fleets))
        bad = M.chain(state, (Order("c", Mi, Action.LOAD_CONVERTS, fleet.id, None, 1),), 5, None, 0)
        self.assertEqual(bad, (0, "UnsupportedScenario:cargaison_robots_et_convertis_hors_tranche"))
        self.assertIsNone(M.chain(state, (), 5, None, 0))


if __name__ == "__main__":
    unittest.main()
