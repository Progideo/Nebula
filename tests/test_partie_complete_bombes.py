"""NBL-D336, NBL-D337 et NBL-D274 (I6, I7, I26 pour la bombe ; PC10, PC18) : bombes dans `complet/1`.

R02 § VII.1.4 p. 39 : « Toute vie qui s'y trouvait est entièrement et instantanément tuée », industries à zéro, VP et VI
disparus, limite de population 0, monde neutre ; § VI.4 p. 29 : martyrs, bombe du Missionnaire sur un monde de l'ennemi de
son Jihad. Dépôt réel, tour joué, reprise et oracle, comme `test_partie_complete_foi_robots.py`.
"""

import unittest
from collections import Counter
from dataclasses import replace

import partie_complete_mesure as M
import test_partie_complete_foi_robots as F
import test_partie_complete_noms as N
import test_partie_complete_revue as RV
from nebula import coloniser as C
from nebula._jihad_turn import seed_jihad_ledger
from nebula.coloniser import Action, Event, MiningWorld, NamedMiningWorld, NamedWorld, Order, World, retyped_world

kinds = F.kinds
DEATHS = ("convertis_tues_par_bombe", "martyrs_bombe")


class RuleTests(unittest.TestCase):
    def test_partage_entre_largueurs(self):
        # Parts égales entre les flottes (NBL-D239), restes dans l'ordre des flottes ; tous les convertis meurent.
        kills = [Event("14", "populations_tuees_par_bombe", "W", p, None, 4) for p in ("J1", "J7")]
        present = Counter({"J7": 5})
        got = C.faith_death_events(kills, 8, present, [("f1", "J1"), ("f2", "J7")], {})
        self.assertEqual([(e.kind, e.player, e.target, e.amount) for e in got], [
            (DEATHS[0], "J1", "J7", 3), (DEATHS[1], "J7", "J1", 3), (DEATHS[0], "J7", "J7", 2)])
        self.assertEqual(+present, Counter())


class SceneTests(unittest.TestCase):
    setUpClass = classmethod(N.NamesTests.setUpClass.__func__)
    tearDownClass = classmethod(N.NamesTests.tearDownClass.__func__)
    tearDown = F.SceneTests.tearDown
    turn = N.NamesTests.turn
    world = N.NamesTests.world
    play = F.SceneTests.play
    jihad = F.SceneTests.jihad
    faith = F.SceneTests.faith
    motives = F.SceneTests.motives

    def bombs(self, authors, world, worlds=None, converts=(), lots=None, meet=None, extra=None):
        """Chaque joueur de `authors` construit une bombe en orbite de `world`, puis la largue au tour suivant."""
        fleets = {p: self.bench.fleet(p).id for p in authors}
        g = self.play({world: worlds or {}}, converts, {
            **{f: {"world": world, "vc": 40} for f in fleets.values()}, **(extra or {})}, meet=meet)
        self.turn(g, {p: [Order("c", p, Action.BUILD_BOMB, f)] for p, f in fleets.items()})
        lots = {p: list(orders) for p, orders in (lots or {}).items()}
        for p, f in fleets.items():
            lots.setdefault(p, []).append(Order("b", p, Action.DROP_BOMB, f))
        before = self.world(g, world), self.faith(g, world)
        return g, before, self.turn(g, lots)

    # ------------------------------------------------------------------------------------- convertis (I6)

    def test_convertis_et_martyrs(self):
        g, (w, faithful), result = self.bombs([self.E], "10", {"population": 11, "cap": 30}, [("10", self.Mi, 5)])
        self.assertGreater(faithful, 0)
        self.assertEqual(kinds(result, *DEATHS), [("14", DEATHS[0], "10", self.E, self.Mi, faithful),
                                                  ("14", DEATHS[1], "10", self.Mi, self.E, faithful)])
        self.assertEqual(self.motives(result, self.Mi)["martyrs"], 2 * faithful)
        self.assertEqual(self.faith(g, "10"), 0)
        after = self.world(g, "10")
        self.assertEqual((after.owner, after.population, after.cap), (None, 0, 0))

    def test_cible_du_jihad_sans_martyre(self):
        g, (_, faithful), result = self.bombs(
            [self.E], "10", {"population": 11, "cap": 30}, [("10", self.Mi, 5)], self.jihad(self.E), "10")
        self.assertEqual(kinds(result, *DEATHS), [("14", DEATHS[0], "10", self.E, self.Mi, faithful)])
        self.assertFalse(self.motives(result, self.Mi).get("martyrs"))

    def test_deux_bombes(self):
        g, (_, faithful), result = self.bombs([self.E, self.Mi], "10", {"population": 11, "cap": 30}, [("10", self.Mi, 5)])
        dead = {e[3]: e[5] for e in kinds(result, DEATHS[0])}
        self.assertEqual(sum(dead.values()), faithful)
        self.assertLessEqual(abs(dead[self.E] - dead[self.Mi]), 1)
        # Les fidèles que tue sa propre bombe ne sont pas des martyrs.
        self.assertEqual(kinds(result, DEATHS[1]), [("14", DEATHS[1], "10", self.Mi, self.E, dead[self.E])])

    # -------------------------------------------------------------------------------- Jihad (I7, NBL-D274)

    def test_bombe_du_missionnaire(self):
        # « Larguer la bombe sur un des mondes de cet ennemi ne lui fait plus perdre de points » (§ VI.4 p. 29).
        for target, owner, penalty in ((self.E, self.E, None), (self.E, self.X, -100), (None, self.E, -100)):
            with self.subTest(target=target, owner=owner):
                enemy = self.bench.fleet(self.E).id
                g, (w, _), result = self.bombs(
                    [self.Mi], "10", {"population": 11, "cap": 30, "owner": owner},
                    lots=self.jihad(target) if target else None, extra={enemy: {"world": "10"}})
                self.assertEqual(w.owner, owner)
                got = self.motives(result, self.Mi)
                self.assertEqual(got.get("bombes_larguees") or None, penalty)
                killed = kinds(result, "populations_tuees_par_bombe")[0][-1]
                jihad = sum(v for k, v in got.items() if "jihad" in k)
                self.assertEqual(jihad, 2 * killed if penalty is None else 0)

    # ---------------------------------------------------------------------------------- mines (I26, PC18)

    def mine(self):
        return next(w for w in self.bench.state0.worlds if w.mining_capacity and w.id not in self.bench.state0.robots)

    def bombed_mine(self, owner=None, names=False):
        """Une mine (possédée si `owner`), bombardée par l'Empereur."""
        b, base = self.bench, self.mine()
        fleet = b.fleet(self.E).id
        mine = replace(base, population=9, mp=6)
        if owner:
            mine = retyped_world(mine, mining=True, possession_turns=3, owner=owner,
                                 **({"named": True, "name": "Germinal"} if names else {}))
        placed = tuple(mine if w.id == mine.id else w for w in b.state0.worlds)
        g = RV.PlunderReviewTests.game(self, [mine], (), jihad=seed_jihad_ledger(placed), fleets=tuple(
            replace(f, world=mine.id, vc=40, vt=0, peaceful=True) if f.id == fleet else f for f in b.state0.fleets))
        self.turn(g, {self.E: []})
        self.turn(g, {self.E: [Order("c", self.E, Action.BUILD_BOMB, fleet)]})
        return g, self.world(g, mine.id), fleet

    def test_mine_neutre(self):
        g, before, fleet = self.bombed_mine()
        result = self.turn(g, {self.E: [Order("b", self.E, Action.DROP_BOMB, fleet)]})
        after = self.world(g, before.id)
        self.assertEqual((after.owner, after.population, after.cap, after.mp, after.industries), (None, 0, 0, 0, 0))
        self.assertEqual(after.mining_capacity, before.mining_capacity)
        self.assertEqual(kinds(result, "mp_detruites_par_bombe")[0][-1], before.mp)

    def test_mine_possedee_et_nommee(self):
        for names in (False, True):
            g, before, fleet = self.bombed_mine(self.X, names)
            self.assertIs(type(before), NamedMiningWorld if names else MiningWorld)
            self.turn(g, {self.E: [Order("b", self.E, Action.DROP_BOMB, fleet)]})
            after = self.world(g, before.id)
            # Neutre comme une mine neutralisée : plus de compteur ; capacité et nom demeurent.
            self.assertIs(type(after), NamedWorld if names else World)
            self.assertEqual(after.mining_capacity, before.mining_capacity)
            # La partie continue, sans extraction ni levée.
            self.turn(g, {})
            self.assertEqual(self.world(g, before.id).mp, 0)

    def test_flotte_en_guerre_sur_la_mine_videe(self):
        # Un monde sans population ne se prend pas au poids 15, mine ou non : la mine reste neutre.
        g, before, fleet = self.bombed_mine(self.X)
        self.turn(g, {self.E: [Order("b", self.E, Action.DROP_BOMB, fleet), Order("w", self.E, Action.SET_WAR, fleet)]})
        after = self.world(g, before.id)
        self.assertEqual((type(after), after.owner, after.mining_capacity), (World, None, before.mining_capacity))

    # --------------------------------------------------------------------------------------------- reprise

    def test_contrefacons_mine(self):
        g, before, fleet = self.bombed_mine(self.X)
        result, verdict = self.bench.cycle(g, {self.E: [Order("b", self.E, Action.DROP_BOMB, fleet)]})
        self.assertIsNone(verdict(result))
        self.assertEqual(verdict.verified.status.value, "conforme")

        def framed(change, start=0):
            return replace(result, phases=tuple(replace(p, worlds=tuple(
                change(w) if w.id == before.id else w for w in p.worlds)) if n >= start else p
                for n, p in enumerate(result.phases)))

        fourteen = [p.phase for p in result.phases].index("14")
        forged = {
            "capacité rasée": framed(lambda w: replace(w, mining_capacity=0), fourteen),
            "capacité gonflée": framed(lambda w: replace(w, mining_capacity=w.mining_capacity + 1), fourteen),
            "MP gardées": framed(lambda w: replace(w, mp=1), fourteen),
            "propriétaire gardé": framed(lambda w: retyped_world(w, mining=True, owner=self.X, possession_turns=4),
                                         fourteen),
            "palier inventé": replace(result, events=result.events + (
                Event("mise_au_point", "augmentation_capacite_miniere", before.id, self.X, amount=1),)),
        }
        for label, fake in forged.items():
            with self.subTest(label):
                self.assertIn(verdict(fake), ("reprise", "publication"))

    def test_contrefacons_foi(self):
        fleet = self.bench.fleet(self.E).id
        g = self.play({"10": {"population": 11, "cap": 30}}, [("10", self.Mi, 5)], {fleet: {"world": "10", "vc": 40}})
        self.turn(g, {self.E: [Order("c", self.E, Action.BUILD_BOMB, fleet)]})
        faithful = self.faith(g, "10")
        result, verdict = self.bench.cycle(g, {self.E: [Order("b", self.E, Action.DROP_BOMB, fleet)]})
        self.assertIsNone(verdict(result))
        self.assertEqual(verdict.verified.status.value, "conforme")
        forged = M.faith_forgeries(result)
        self.assertEqual(set(forged), {"foi:morts_en_plus", "foi:morts_effacees", "foi:auteur", "foi:martyrs_effaces",
                                       "foi:martyrs_en_plus"})
        forged["survivants"] = replace(result, converts=(C.Converts("10", self.Mi, faithful),))
        # La pénalité de la bombe effacée, total cohérent.
        score = next(s for s in result.scores if s.player == self.E)
        forged["penalite"] = RV.rescored(result, {self.E: [m for m in score.motives if m[0] != "bombes_larguees"]})
        for label, fake in forged.items():
            with self.subTest(label):
                self.assertNotEqual(fake, result)
                self.assertIn(verdict(fake), ("reprise", "publication"))


if __name__ == "__main__":
    unittest.main()
