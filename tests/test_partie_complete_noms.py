"""NBL-D333 (I26, PC32 pour le nom) : nom de tout monde possédé dans `complet/1`, mines comprises (R02 § III.1.1)."""

import unittest
from collections import Counter
from dataclasses import fields, replace

import partie_complete_mesure as M
import test_partie_complete_revue as RV
from nebula._jihad_turn import seed_jihad_ledger
from nebula.coloniser import (
    Action, COMPLETE_PROFILE, Event, EXPLORER_MEVA_MINES_PROFILE, InvalidTurn, NamedMiningWorld,
    NamedWorld, Order, PlunderedNamedMiningWorld, World,
    WorldNameOrder, _check_snapshot, _WORLD_TYPES, retyped_world,
)


def name(ident, player, world, text):
    return WorldNameOrder(ident, player, Action.NAME_WORLD, world, name=text)


class RetypedWorldTests(unittest.TestCase):
    """La classe d'un monde est (mine possédée, nommé, pillé) ; un changement garde le reste."""

    def test_huit_classes(self):
        plain = World("1", (), (0, 0), "J1", 9, 20, 3, 0, 0, 4, 2)
        for (mining, named, plundered), kind in _WORLD_TYPES.items():
            world = retyped_world(plain, mining=mining, named=named, plundered=plundered,
                                  **({"possession_turns": 5} if mining else {}), **({"name": "Terra"} if named else {}),
                                  **({"plunder_count": 2, "plunder_countdown": 3} if plundered else {}))
            self.assertIs(type(world), kind)
            for f in fields(World):
                self.assertEqual(getattr(world, f.name), getattr(plain, f.name))
            # Aller et retour : seule la qualité demandée change.
            other = retyped_world(world, mining=False)
            self.assertIs(type(other), _WORLD_TYPES[False, named, plundered])
            self.assertEqual(getattr(other, "name", None), "Terra" if named else None)
            self.assertEqual(getattr(other, "plunder_count", 0), 2 if plundered else 0)

    def test_instantane(self):
        # Une mine nommée n'est admise que dans `complet/1`.
        b = RV.Bench()
        owner = b.player("explorateur")
        mine = next(w for w in b.state0.worlds if w.mining_capacity)

        def placed(**changes):
            worlds = tuple(retyped_world(w, mining=True, owner=owner, possession_turns=1, **changes)
                           if w.id == mine.id else w for w in b.state0.worlds)
            return replace(b.state0, worlds=worlds, jihad=seed_jihad_ledger(worlds))

        _check_snapshot(placed())
        _check_snapshot(placed(named=True, name="Mine"))
        with self.assertRaises(InvalidTurn):
            _check_snapshot(placed(named=True, name=" "))


class NamesTests(unittest.TestCase):
    """Dépôt réel (gardes comprises), tour joué, reprise et vérification par rejeu ; aucune garde n'est levée."""

    @classmethod
    def setUpClass(cls):
        cls.bench = b = RV.Bench()
        cls.R, cls.E, cls.P, cls.Mi, cls.A, cls.X, cls.Ma = (b.player(r) for r in (
            "robotron", "empereur", "pirate", "missionnaire", "antiquaire", "explorateur", "marchand"))
        cls.saved, M.RESTORE = M.RESTORE, Counter()

    @classmethod
    def tearDownClass(cls):
        M.RESTORE = cls.saved
        M.RESTORE_SAMPLES.clear()

    def game(self, worlds=(), converts=(), **fields):
        """Le registre des premiers propriétaires suit les mondes placés."""
        changed = {w.id: w for w in worlds}
        fields.setdefault("jihad", seed_jihad_ledger(tuple(changed.get(w.id, w) for w in self.bench.state0.worlds)))
        return RV.PlunderReviewTests.game(self, worlds, converts, **fields)

    turn = RV.PlunderReviewTests.turn
    world = RV.PlunderReviewTests.world
    home = RV.PlunderReviewTests.home

    def seen(self, g, player, world):
        return next(w for w in g.report(player).knowledge.worlds if w.id == world)

    def mine(self, owner):
        """Un monde minier du départ, donné à `owner` et publié à lui par un tour joué."""
        b = self.bench
        world = next(w for w in b.state0.worlds if w.mining_capacity and w.id not in b.state0.robots)
        return retyped_world(world, mining=True, possession_turns=1, owner=owner), b.fleet(owner)

    def open_mine(self, owner):
        """Partie où `owner` possède une mine et la voit : un premier tour sans ordre publie l'état placé."""
        mine, fleet = self.mine(owner)
        b = self.bench
        others = tuple(f for f in b.state0.fleets if f.world == mine.id and f.owner != owner)
        away = next(w.id for w in b.state0.worlds if w.owner == owner)
        fleets = tuple(replace(f, world=mine.id) if f.id == fleet.id else replace(f, world=away) if f in others else f
                       for f in b.state0.fleets)
        g = self.game([replace(mine, vi=max(mine.vi, 3))], fleets=fleets)
        self.turn(g, {})
        return g, mine.id, fleet.id

    # ------------------------------------------------------------------------------------------- nommer

    def test_nommer_une_mine(self):
        # R02 § III.1.1 : « Seul le propriétaire d'un monde peut le nommer », sans exclure les mines.
        g, mine, _ = self.open_mine(self.X)
        before = self.world(g, mine)
        result = self.turn(g, {self.X: [name("n1", self.X, mine, "Germinal")]})
        after = self.world(g, mine)
        self.assertIs(type(after), NamedMiningWorld)
        self.assertEqual((after.name, after.mining_capacity), ("Germinal", before.mining_capacity))
        self.assertIn(Event("16", "nommage_monde", mine, self.X), result.events)
        # Nom et données de la mine publiés ensemble, à qui voit le monde.
        seen = self.seen(g, self.X, mine)
        self.assertEqual((seen.name, seen.details.mining_capacity), ("Germinal", before.mining_capacity))
        # « Chaque ordre de ce type annule et remplace le précédent. »
        result = self.turn(g, {self.X: [name("n1", self.X, mine, "Montsou"), name("n2", self.X, mine, "Voreux")]})
        self.assertEqual(self.world(g, mine).name, "Voreux")
        self.assertEqual(sorted(str(o.reason) for o in result.outcomes if o.phase == "16"),
                         ["None", "nommage_remplace"])
        self.assertIsNone(M.chain(g.state, (), 3, g.current_binding(), 3))

    def test_brouillon_propose_la_mine(self):
        from nebula.drafts import choices
        g, mine, _ = self.open_mine(self.X)
        knowledge = g.report(self.X).knowledge
        self.assertIn(mine, {c.subject for c in choices(knowledge, mine, COMPLETE_PROFILE)
                             if c.action is Action.NAME_WORLD})
        self.assertNotIn(Action.NAME_WORLD, {c.action for c in choices(knowledge, mine, EXPLORER_MEVA_MINES_PROFILE)})

    def test_seul_le_proprietaire(self):
        g, mine, _ = self.open_mine(self.X)
        knowledge = g.report(self.E).knowledge
        site = next((w for w in knowledge.worlds if w.id == mine), None)
        ok, errs = g.submit(self.E, (name("n1", self.E, mine, "Vol"),))
        if ok:  # Monde inconnu de l'Empereur : l'ordre est admis et sans effet.
            self.assertTrue(site is None or site.details is None)
            result = self.turn(g, {})
            self.assertEqual([o.applied for o in result.outcomes if o.phase == "16"], [False])
        self.assertIsNone(getattr(self.world(g, mine), "name", None))

    def test_monde_robotise_et_monde_a_convertis(self):
        b = self.bench
        robots = next(w for w in b.state0.worlds if w.id in b.state0.robots)
        home = self.home(self.A)
        g = self.game([], [(home.id, self.Mi, 3)])
        self.turn(g, {})  # Les mondes robotisés du départ ne sont publiés qu'au premier rapport.
        self.turn(g, {robots.owner: [name("n1", robots.owner, robots.id, "Acier")],
                      self.A: [name("n2", self.A, home.id, "Abbaye")]})
        self.assertEqual((self.world(g, robots.id).name, self.world(g, home.id).name), ("Acier", "Abbaye"))
        self.assertIn(robots.id, g.state.robots)
        self.assertEqual(next(c.count for c in g.state.converts if c.world == home.id) >= 3, True)
        self.assertEqual(self.seen(g, self.A, home.id).name, "Abbaye")

    # ------------------------------------------------------------------------------- avance minière de MEVA

    def test_mine_qui_s_ouvre_sur_un_monde_nomme(self):
        # NBL-D323 remplacée : le nom et la MEVA CM du même lot, puis l'ouverture au premier multiple de 7.
        b = self.bench
        fleet = b.fleet(self.X)
        home = next(w for w in b.state0.worlds if w.id == fleet.world)
        self.assertEqual((home.owner, home.mining_capacity), (self.X, 0))
        state = replace(b.state0, exploration=replace(b.state0.exploration, mining=((home.id, self.X, 5),)))
        g = M.Game(state, b.reports, b.bindings)
        meva = Order("m1", self.X, Action.MEVA, fleet.id, "CM", 1)
        self.turn(g, {self.X: [name("n1", self.X, home.id, "Terra"), meva]})
        self.assertIsInstance(self.world(g, home.id), NamedWorld)
        for _ in range(3):
            if self.world(g, home.id).mining_capacity:
                break
            self.turn(g, {})
        after = self.world(g, home.id)
        self.assertIs(type(after), NamedMiningWorld)
        self.assertEqual((after.name, after.mining_capacity > 0), ("Terra", True))
        self.assertEqual(self.seen(g, self.X, home.id).name, "Terra")

    # -------------------------------------------------------------------------- changements de type

    def test_pillage_puis_nom(self):
        g, mine, _ = self.open_mine(self.X)
        # Nom et pillage du même tour (poids 16), puis nouveau nom d'un monde pillé.
        self.turn(g, {self.X: [name("n1", self.X, mine, "Germinal"),
                               Order("p1", self.X, Action.PLUNDER_WORLD, mine)]})
        world = self.world(g, mine)
        self.assertEqual((type(world), world.name, world.plunder_count), (PlunderedNamedMiningWorld, "Germinal", 1))
        self.turn(g, {self.X: [name("n1", self.X, mine, "Voreux")]})
        self.assertEqual(self.world(g, mine).name, "Voreux")
        # Fin de l'historique publié : le nom reste.
        for _ in range(4):
            self.turn(g, {})
        self.assertEqual(self.world(g, mine).name, "Voreux")

    def taken(self, attacker):
        """Mine nommée sans défense, flotte de guerre de `attacker` en orbite."""
        b = self.bench
        mine, _ = self.mine(self.A)
        fleet = b.fleet(attacker)
        away = next(w.id for w in b.state0.worlds if w.owner == self.A)
        fleets = tuple(replace(f, world=mine.id, vc=40, vt=0, peaceful=False, cargo_mp=0) if f.id == fleet.id
                       else replace(f, world=away) if f.world == mine.id else f for f in b.state0.fleets)
        return self.game([retyped_world(replace(mine, vi=0, vp=0), named=True, name="Germinal")],
                         fleets=fleets), mine.id, fleet.id

    def test_prise_d_une_mine_nommee(self):
        # Le nom suit le monde : le nouveau propriétaire le lit, et peut le changer.
        g, mine, _ = self.taken(self.E)
        self.turn(g, {})
        world = self.world(g, mine)
        self.assertEqual((type(world), world.owner, world.name, world.possession_turns),
                         (NamedMiningWorld, self.E, "Germinal", 1))
        self.assertEqual(self.seen(g, self.E, mine).name, "Germinal")
        self.turn(g, {self.E: [name("n1", self.E, mine, "Austerlitz")]})
        self.assertEqual(self.world(g, mine).name, "Austerlitz")

    def test_neutralisation_d_une_mine_nommee(self):
        # Émigration de toute la population ou deux ennemis : ici deux flottes de guerre ennemies neutralisent.
        g, mine, fleet = self.taken(self.E)
        other = self.bench.fleet(self.P)
        g = self.game([self.world(g, mine)], fleets=tuple(
            replace(f, world=mine, vc=40, vt=0, peaceful=False, cargo_mp=0) if f.id == other.id else f
            for f in g.state.fleets))
        self.turn(g, {})
        world = self.world(g, mine)
        if world.owner is None:
            self.assertIs(type(world), NamedWorld)
        self.assertEqual(world.name, "Germinal")

    def test_monde_bombe_sans_nom_publie(self):
        # Règle existante gardée : un monde bombé publie `M#` sans son nom ; le nom reste au monde.
        from nebula.knowledge import BombedWorldIntel
        b = self.bench
        home, fleet = self.home(self.A), b.fleet(self.E)
        state = replace(b.state0, fleets=tuple(replace(f, world=home.id, vc=40, vt=0, cargo_mp=0, peaceful=True)
                                              if f.id == fleet.id else f for f in b.state0.fleets))
        g = M.Game(state, b.reports, b.bindings)
        self.turn(g, {self.A: [name("n1", self.A, home.id, "Terra")]})
        with RV.unguarded():
            self.turn(g, {self.E: [Order("c1", self.E, Action.BUILD_BOMB, fleet.id)]})
            self.turn(g, {self.E: [Order("b1", self.E, Action.DROP_BOMB, fleet.id)]})
        world = self.world(g, home.id)
        self.assertEqual((type(world), world.name, world.population), (NamedWorld, "Terra", 0))
        seen = self.seen(g, self.E, home.id)
        self.assertIs(type(seen), BombedWorldIntel)
        self.assertFalse(hasattr(seen, "name"))

    # ---------------------------------------------------------------------------------------- reprise

    def test_contrefacons_refusees(self):
        g, mine, _ = self.open_mine(self.X)
        b = self.bench
        result, verdict = b.cycle(g, {self.X: [name("n1", self.X, mine, "Germinal")]})
        self.assertIsNone(verdict(result))
        forged = {}
        for key, change in {
                "change": lambda w: replace(w, name="Voreux"),
                "perdu": lambda w: retyped_world(w, named=False),
                "mine_perdue": lambda w: retyped_world(w, mining=False)}.items():
            forged[key] = RV.with_final(result, replace(result.final, worlds=tuple(
                change(w) if w.id == mine else w for w in result.final.worlds)))
        other = next(w for w in result.final.worlds if type(w) is World)
        forged["invente"] = RV.with_final(result, replace(result.final, worlds=tuple(
            retyped_world(w, named=True, name="Faux") if w.id == other.id else w for w in result.final.worlds)))
        forged["evenement"] = replace(result, events=tuple(e for e in result.events if e.kind != "nommage_monde"))
        forged["issue"] = replace(result, outcomes=tuple(
            replace(o, applied=False, reason="nommage_monde_non_possede") if o.phase == "16" else o for o in result.outcomes))
        for key, fake in forged.items():
            with self.subTest(key):
                self.assertIn(verdict(fake), ("reprise", "publication"))


if __name__ == "__main__":
    unittest.main()
