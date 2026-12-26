"""Lot S1-b : barème croisé unique des destructions de `complet/1` (PC4 à PC7 ; NBL-D282 à NBL-D286).

Module `destruction_scores` (barème par auteur, classe et moyen), points de chaque classe par tir de flotte, tir sur
un monde, embuscade, robots, bombe et cargaison dans la résolution, contrôle unique du point de reprise
(`_checkpoint._valid_complete_destructions`) et Explorateur en guerre.
"""
from collections import Counter
from dataclasses import replace
import random
import unittest

from nebula.coloniser import (
    Action, BombLedger, Event, Order, PopulationCargo, RouteOrder, UnsupportedScenario, _check_snapshot, resolve_turn,
)
from nebula.coloniser import complete_destructions
from nebula.destruction_scores import (
    Destruction, Drop, MOTIVES, destruction_motives, holy_destruction, parse_trace, tally, trace_kind,
)

import partie_complete_mesure as M

ROLES = {"R": "robotron", "M": "missionnaire", "E": "empereur", "P": "pirate", "X": "explorateur",
         "C": "marchand", "A": "antiquaire"}


def never(aim, site):
    return False


class ModuleTests(unittest.TestCase):
    """Barème de NBL-D273 et NBL-D274, par classe et par moyen."""

    def test_robotron_two_points_per_destruction(self):
        entries = [Destruction("R", "embuscade", "vaisseaux", 3, "E", "w1"),
                   Destruction("R", "tir_monde", "populations", 4, "E", "w1"),
                   Destruction("R", "bombe", "industries", 5, "E", "w1")]
        motives = destruction_motives(entries, [Drop("R", "w1", "E")], ROLES, {})
        self.assertEqual(motives["R"], {"vaisseaux_detruits": 6, "populations_detruites": 8, "bombes_larguees": 200,
                                        "industries_detruites": 10})
        # Publiés à chaque tour, même à zéro (NBL-D67, NBL-D84, NBL-D99).
        self.assertEqual(destruction_motives([], [], ROLES, {})["R"],
                         {"vaisseaux_detruits": 0, "populations_detruites": 0, "bombes_larguees": 0,
                          "industries_detruites": 0})

    def test_human_classes_lose_one_per_population(self):
        for player in ("E", "P", "X", "C", "A"):
            entries = [Destruction(player, means, "populations", 2, "R", "w1")
                       for means in ("tir_monde", "robots", "bombe", "cargaison")]  # NBL-D354 : rien pour `cargaison`.
            entries += [Destruction(player, "tir", "vaisseaux", 9, "R", "w1"),
                        Destruction(player, "tir_monde", "industries", 9, "R", "w1")]
            motives = destruction_motives(entries, [Drop(player, "w1", "R")], ROLES, {})
            self.assertEqual(motives[player], {"populations_detruites": -6, "bombes_larguees": -100}, player)
        self.assertEqual(destruction_motives([], [], ROLES, {})["E"], {})

    def test_missionary_penalty_and_jihad(self):
        entries = [Destruction("M", "embuscade", "vaisseaux", 3, "P", "w1"),
                   Destruction("M", "tir_monde", "industries", 2, "P", "w1"),
                   Destruction("M", "cargaison", "populations", 1, "E", "w2"),  # Sans pénalité (NBL-D354).
                   Destruction("M", "tir_monde", "populations", 1, "E", "w2")]
        decided = [replace(e, holy=holy_destruction(e, "missionnaire", {"M": "P"}, never)) for e in entries]
        self.assertEqual([e.holy for e in decided], [True, True, False, False])
        motives = destruction_motives(decided, [], ROLES, {"M": "P"})
        self.assertEqual(motives["M"], {"destructions_en_combat": -1, "destructions_en_jihad": 6})  # NBL-D457 : industries, rien.

    def test_corrupted_world_covers_ships_and_populations_only(self):
        # NBL-D181 : sur un monde corrompu par la cible, une industrie d'un tiers reste à −1.
        corrupted = lambda aim, site: site == "w9"  # noqa: E731
        ships = Destruction("M", "tir", "vaisseaux", 1, "E", "w9")
        people = Destruction("M", "robots", "populations", 1, "E", "w9")
        works = Destruction("M", "bombe", "industries", 1, "E", "w9")
        self.assertEqual([holy_destruction(e, "missionnaire", {"M": "P"}, corrupted) for e in (ships, people, works)],
                         [False, True, False])  # NBL-D462 : les vaisseaux, seulement s'ils sont à la cible.
        self.assertFalse(holy_destruction(ships, "missionnaire", {}, corrupted))
        self.assertFalse(holy_destruction(replace(ships, author="R"), "robotron", {"R": "P"}, corrupted))

    def test_missionary_bomb_on_jihad_target_world(self):
        # NBL-D274 : pas de pénalité de 100 sur un monde de la cible ; ailleurs −100.
        self.assertEqual(destruction_motives([], [Drop("M", "w1", "P")], ROLES, {"M": "P"})["M"], {})
        self.assertEqual(destruction_motives([], [Drop("M", "w1", "E")], ROLES, {"M": "P"})["M"],
                         {"bombes_larguees": -100})
        self.assertEqual(destruction_motives([], [Drop("M", "w1", None)], ROLES, {"M": "P"})["M"],
                         {"bombes_larguees": -100})

    def test_robot_and_bomb_events(self):
        # Robots lancés, émigrés ou déchargés (`populations_tuees`, poids 5 et 14) et bombe ; robots détruits : rien.
        events = (Event("5", "populations_tuees", "w1", "P", "E", 9), Event("5", "populations_comptees", "w1", "P", amount=4), Event("5", "robots_detruits", "w1", "P", "E", 1),
                  Event("14", "robots_detruits_par_bombe", "w2", "R", "E", 3),
                  Event("14", "protections_detruites_par_bombe", "w2", "R", "E", 2))
        found = complete_destructions([], events)
        self.assertEqual(found, [Destruction("P", "robots", "populations", 4, None, "w1"),
                                 Destruction("R", "bombe", "vaisseaux", 2, "E", "w2")])
        self.assertEqual(destruction_motives(found, [], ROLES, {})["P"], {"populations_detruites": -4})

    def test_robots_and_unknown_means_refused(self):
        with self.assertRaises(ValueError):
            Destruction("R", "tir", "robots", 1, "E", "w1")
        with self.assertRaises(ValueError):
            Destruction("R", "pillage", "populations", 1, "E", "w1")
        with self.assertRaises(ValueError):
            Destruction("R", "tir", "vaisseaux", 0, "E", "w1")

    def test_trace_round_trip_and_tally(self):
        e = Destruction("M", "tir_monde", "populations", 2, "P", "w1", True)
        self.assertEqual(trace_kind(e), "bareme:tir_monde:populations:jihad")
        self.assertEqual(parse_trace(trace_kind(e)), ("tir_monde", "populations", True))
        self.assertIsNone(parse_trace("tir_flotte"))
        for bad in ("bareme:tir", "bareme:tir:robots", "bareme:tir:vaisseaux:x", "bareme:vol:vaisseaux"):
            with self.assertRaises(ValueError):
                parse_trace(bad)
        self.assertEqual(tally([e, e]), Counter({("M", "tir_monde", "populations", True): 4}))
        self.assertEqual(set(MOTIVES), {"vaisseaux_detruits", "populations_detruites", "industries_detruites",
                                        "bombes_larguees", "destructions_en_combat", "destructions_en_jihad"})


class SceneTests(unittest.TestCase):
    """Résolution de `complet/1` : chaque moyen, pour chaque classe, et le contrôle unique du point de reprise."""

    @classmethod
    def setUpClass(cls):
        cls.state, _, _ = M.make_start(random.Random(11), 11, M.CLASSES)
        cls.roles = {p.id: p.role for p in cls.state.players}

    def player(self, role, other=None):
        return next(p for p, r in sorted(self.roles.items()) if r == role and p != other)

    def fleet(self, player):
        return next(f for f in self.state.fleets if f.owner == player)

    def victim_world(self, victim):
        return next(w for w in self.state.worlds if w.owner == victim and w.population > 5)

    def scene(self, moves, worlds=(), **fields):
        """Instantané où les flottes de `moves` ({flotte: (monde, champs)}) sont placées et armées."""
        fleets = tuple(replace(f, **{"world": moves[f.id][0], "vc": 40, "vt": 0, "cargo_mp": 0, "peaceful": False,
                                     **moves[f.id][1]}) if f.id in moves else f for f in self.state.fleets)
        changed = {w.id: w for w in worlds}
        state = replace(self.state, fleets=fleets, worlds=tuple(changed.get(w.id, w) for w in self.state.worlds),
                        **fields)
        _check_snapshot(state)
        return state

    def resolve(self, state, orders, seed=5):
        result = resolve_turn(state, M.frozen(state, orders), M.rm.seeded_draws(seed))
        self.assertEqual(M.oracle_points(state, result), {})
        return result

    def motives(self, result, player):
        return {m: v for s in result.scores if s.player == player for m, v in s.motives if m in MOTIVES}

    def amount(self, result, kind, player=None):
        return sum(e.amount for e in result.events if e.kind == kind and (player is None or e.player == player))

    def test_world_fire_by_every_human_class(self):
        # PC6 : levées `populations_tuees_par_tir_hors_tranche` et `industries_detruites_par_tir_hors_tranche`
        # supprimées dans `complet/1` ; −1 par population, rien par industrie.
        victim = self.player("empereur")
        for role in ("pirate", "explorateur", "marchand", "antiquaire"):
            shooter = self.player(role)
            world = replace(self.victim_world(victim), vp=0, vi=0, industries=6)
            f = self.fleet(shooter)
            state = self.scene({f.id: (world.id, {})}, (world,))
            for action in (Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES):
                result = self.resolve(state, (Order("t1", shooter, action, f.id),))
                killed = self.amount(result, "populations_tuees_par_tir", shooter)
                if action is Action.FIRE_POPULATIONS:
                    self.assertGreater(killed, 0, role)
                    self.assertEqual(self.motives(result, shooter), {"populations_detruites": -killed}, role)
                else:
                    self.assertGreater(self.amount(result, "industries_detruites_par_tir", shooter), 0, role)
                    self.assertEqual(self.motives(result, shooter), {}, role)

    def test_missionary_world_fire_and_jihad(self):
        # NBL-D457 : une industrie détruite ne lui rapporte ni ne lui coûte rien, même chez la cible de son Jihad.
        missionary, victim = self.player("missionnaire"), self.player("empereur")
        world = replace(self.victim_world(victim), vp=0, vi=0, industries=6)
        f = self.fleet(missionary)
        state = self.scene({f.id: (world.id, {})}, (world,))
        fire = Order("t1", missionary, Action.FIRE_INDUSTRIES, f.id)
        plain = self.resolve(state, (fire,))
        lost = self.amount(plain, "industries_detruites_par_tir", missionary)
        self.assertGreater(lost, 0)
        self.assertEqual(self.motives(plain, missionary), {})
        holy = self.resolve(state, (fire, Order("j1", missionary, Action.DECLARE_JIHAD, missionary, victim)))
        self.assertEqual(self.motives(holy, missionary), {})

    def test_fleet_fire_points_by_class(self):
        # Robotron +2, Missionnaire −1 par vaisseau ; aucune autre classe ne paie un vaisseau.
        victim = self.player("pirate")
        target = self.fleet(victim)
        world = self.victim_world(self.player("empereur")).id
        for role, sign in (("robotron", 2), ("missionnaire", -1), ("empereur", 0), ("explorateur", 0)):
            shooter = self.player(role)
            f = self.fleet(shooter)
            state = self.scene({f.id: (world, {}), target.id: (world, {"vc": 10, "peaceful": True})})
            result = self.resolve(state, (Order("t1", shooter, Action.FIRE, f.id, target.id),))
            lost = self.amount(result, "perte_vc_combat") + self.amount(result, "perte_vt_combat")
            self.assertGreater(lost, 0, role)
            got = self.motives(result, shooter)
            if role == "robotron":
                self.assertEqual(got["vaisseaux_detruits"], 2 * lost)
            elif role == "missionnaire":
                self.assertEqual(got, {"destructions_en_combat": -lost})
            else:
                self.assertEqual(got, {}, role)

    def test_cargo_destroyed_by_every_class(self):
        # PC6 : levée `populations_detruites_en_cargaison_hors_tranche` supprimée ; NBL-D354 et
        # NBL-D441 : une population transportée détruite ne coûte ni ne rapporte rien, même au Robotron.
        owner = self.player("empereur")
        target = self.fleet(owner)
        world = self.victim_world(self.player("antiquaire")).id
        for role in ("pirate", "explorateur", "marchand", "robotron"):
            shooter = self.player(role)
            f = self.fleet(shooter)
            state = self.scene({f.id: (world, {"vc": 60}), target.id: (world, {"vc": 3, "peaceful": True})},
                               population_cargo=(PopulationCargo(target.id, 3),))
            result = self.resolve(state, (Order("t1", shooter, Action.FIRE, f.id, target.id),))
            lost = self.amount(result, "populations_detruites_en_cargaison", shooter)
            self.assertGreater(lost, 0, role)
            got = self.motives(result, shooter)
            if role == "robotron":
                self.assertEqual(got["populations_detruites"], 0)
            else:
                self.assertEqual(got, {}, role)

    def ambush_scene(self, role):
        """Une flotte de `role` en guerre sur B ; une flotte du Pirate passe de A à C par B (PC4)."""
        worlds = {w.id: w for w in self.state.worlds}
        busy = {f.world for f in self.state.fleets}
        for b in sorted(worlds):
            w = worlds[b]
            if b in busy or w.owner is not None or len(w.links) < 2:
                continue
            a, c = w.links[0], w.links[1]
            if a in busy or c in busy:
                continue
            author, victim = self.player(role), self.player("pirate")
            fa, fv = self.fleet(author), self.fleet(victim)
            state = self.scene({fa.id: (b, {}), fv.id: (a, {"vc": 6, "peaceful": True})})
            return state, author, victim, RouteOrder("r1", victim, Action.ROUTE, fv.id, path=(b, c))
        self.fail("aucune scène d'embuscade")

    def test_ambush_points(self):
        # PC4 (NBL-D283) : Robotron +2 et Missionnaire −1 par vaisseau ; +2 contre la cible de son Jihad.
        for role in ("robotron", "missionnaire", "empereur"):
            state, author, victim, route = self.ambush_scene(role)
            result = self.resolve(state, (route,))
            lost = self.amount(result, "perte_vc_embuscade") + self.amount(result, "perte_vt_embuscade")
            self.assertGreater(lost, 0, role)
            got = self.motives(result, author)
            if role == "robotron":
                self.assertEqual(got["vaisseaux_detruits"], 2 * lost)
            elif role == "missionnaire":
                self.assertEqual(got, {"destructions_en_combat": -lost})
                holy = self.resolve(state, (route, Order("j1", author, Action.DECLARE_JIHAD, author, victim)))
                self.assertEqual(self.motives(holy, author), {"destructions_en_jihad": 2 * lost})
            else:
                self.assertEqual(got, {})
            self.assertIn("bareme:embuscade:vaisseaux", {e.kind.rsplit(":jihad", 1)[0] for e in result.events})

    def test_ambush_by_fleet_and_world_of_same_number(self):
        # NBL-D416 : la flotte d'un Empereur stationne sur le monde d'un Robotron qui porte son numéro, et les deux
        # embusquent. Mêmes pertes et mêmes points que sous deux numéros différents : +2 au Robotron par vaisseau
        # que ses VI détruisent, rien à l'Empereur.
        home = next(w for w in self.state.worlds if self.roles.get(w.owner) == "robotron" and len(w.links) > 1)
        owner, site, (start, end) = home.owner, home.id, home.links[:2]
        author, victim = self.player("empereur"), self.player("pirate")
        fa, fv = self.fleet(author), self.fleet(victim)
        state = self.scene({fa.id: (site, {}), fv.id: (start, {"vc": 200, "peaceful": True})}, (replace(home, vi=30),))
        same = replace(state, fleets=tuple(replace(f, id=site) if f.id == fa.id else f for f in state.fleets))
        _check_snapshot(same)
        route = RouteOrder("r1", victim, Action.ROUTE, fv.id, path=(site, end))
        found = []
        for scene, ident in ((state, fa.id), (same, site)):
            # Sans l'oracle de `resolve` : il lit les évènements, qui ne portent que le numéro de l'auteure.
            result = resolve_turn(scene, M.frozen(scene, (route,)), M.rm.seeded_draws(5))
            by = [(e.target, e.amount) for e in result.events if e.kind == "perte_vc_embuscade"]
            # À numéro égal, la part de la flotte est publiée avant celle du monde ; sinon dans l'ordre des numéros.
            self.assertEqual(by, [(site, 40), (site, 30)] if ident == site else sorted([(ident, 40), (site, 30)]))
            found.append((self.motives(result, owner)["vaisseaux_detruits"], self.motives(result, author)))
        self.assertEqual(found, [(60, {})] * 2)

    def bomb_scene(self, role, owner_role="empereur", jihad=False):
        author, owner = self.player(role), self.player(owner_role, other=self.player(role))
        world = replace(self.victim_world(owner), vi=2, vp=3, industries=4)
        f = self.fleet(author)
        state = self.scene({f.id: (world.id, {"peaceful": True})}, (world,), bombs=BombLedger((f.id,), ()))
        orders = (Order("b1", author, Action.DROP_BOMB, f.id),)
        if jihad:
            orders += (Order("j1", author, Action.DECLARE_JIHAD, author, owner),)
        return state, author, world, orders

    def test_missionary_bomb(self):
        # PC7 corrigé (NBL-D274) : −100 et −1 par population, VI et VP, rien par industrie (NBL-D457) ; sur un monde de la cible de son
        # Jihad, ni pénalité ni −1, mais +2 par destruction.
        state, author, world, orders = self.bomb_scene("missionnaire")
        total = world.population + 5
        self.assertEqual(self.motives(self.resolve(state, orders), author),
                         {"bombes_larguees": -100, "destructions_en_combat": -total})
        state, author, world, orders = self.bomb_scene("missionnaire", jihad=True)
        self.assertEqual(self.motives(self.resolve(state, orders), author), {"destructions_en_jihad": 2 * total})

    def test_bomb_by_explorer_and_robotron(self):
        state, author, world, orders = self.bomb_scene("explorateur")
        self.assertEqual(self.motives(self.resolve(state, orders), author),
                         {"bombes_larguees": -100, "populations_detruites": -world.population})
        state, author, world, orders = self.bomb_scene("robotron")
        self.assertEqual(self.motives(self.resolve(state, orders), author),
                         {"vaisseaux_detruits": 10, "populations_detruites": 2 * world.population,
                          "bombes_larguees": 200, "industries_detruites": 8})

    def test_fire_and_bomb_in_one_turn(self):
        # Faux refus de reprise de S1-a (NBL-D279) : un Empereur qui tire sur des populations et bombarde au même
        # tour ; le contrôle unique cumule les deux sources.
        emperor, victim = self.player("empereur"), self.player("pirate")
        shooter = next(f for f in self.state.fleets if f.owner == emperor)
        bomber = next(f for f in self.state.fleets if f.owner == emperor and f.id != shooter.id) \
            if sum(f.owner == emperor for f in self.state.fleets) > 1 else None
        target = replace(self.victim_world(victim), vp=0)
        other = replace(next(w for w in self.state.worlds if w.owner not in (None, emperor) and w.id != target.id
                             and w.population > 3), vi=0, vp=0)
        if bomber is None:
            bomber = self.fleet(self.player("antiquaire"))
            bomber = replace(bomber, owner=emperor)
            fleets = tuple(bomber if f.id == bomber.id else f for f in self.state.fleets)
            base = replace(self.state, fleets=fleets)
        else:
            base = self.state
        saved = self.state
        self.state = base
        try:
            state = self.scene({shooter.id: (target.id, {}), bomber.id: (other.id, {"peaceful": True})},
                               (target, other), bombs=BombLedger((bomber.id,), ()))
        finally:
            self.state = saved
        orders = (Order("t1", emperor, Action.FIRE_POPULATIONS, shooter.id),
                  Order("b1", emperor, Action.DROP_BOMB, bomber.id))
        result = self.resolve(state, orders)
        killed = self.amount(result, "populations_tuees_par_tir", emperor)
        self.assertGreater(killed, 0)
        self.assertEqual(self.motives(result, emperor),
                         {"bombes_larguees": -100, "populations_detruites": -(killed + other.population)})


class ExplorerAtWarTests(unittest.TestCase):
    """PC5 (NBL-D272, NBL-D286) : l'Explorateur a les postures, les captures et le combat de toute classe."""

    def test_explorer_war_capture_and_points(self):
        state, _, _ = M.make_start(random.Random(11), 11, M.CLASSES)
        roles = {p.id: p.role for p in state.players}
        explorer = next(p for p, r in sorted(roles.items()) if r == "explorateur")
        f = next(f for f in state.fleets if f.owner == explorer)
        # Posture : « mettre en guerre » appliqué.
        result = resolve_turn(state, M.frozen(state, (Order("g1", explorer, Action.SET_WAR, f.id),)),
                              M.rm.seeded_draws(3))
        self.assertTrue(next(o for o in result.outcomes if o.id == "g1").applied)
        self.assertFalse(next(x for x in result.final.fleets if x.id == f.id).peaceful)
        # Capture ordinaire d'un monde neutre peuplé et sans protections par une flotte en guerre (§ VII.4 p. 44).
        neutral = next(w for w in state.worlds if w.owner is None and w.population and w.kind == "ordinaire"
                       and not getattr(w, "mining_capacity", 0) and w.id not in {x.world for x in state.fleets})
        neutral = replace(neutral, vp=0, vi=0)
        fleets = tuple(replace(x, world=neutral.id, peaceful=False, vc=20) if x.id == f.id else x
                       for x in state.fleets)
        scene = replace(state, fleets=fleets, worlds=tuple(neutral if w.id == neutral.id else w for w in state.worlds))
        _check_snapshot(scene)
        taken = resolve_turn(scene, M.frozen(scene, ()), M.rm.seeded_draws(3))
        self.assertEqual(next(w for w in taken.final.worlds if w.id == neutral.id).owner, explorer)
        self.assertIn("capture_ordinaire", {e.kind for e in taken.events if e.subject == neutral.id})
        # Combat : −1 par population détruite, publié avec ses motifs d'Explorateur.
        fire = resolve_turn(scene, M.frozen(scene, (Order("t1", explorer, Action.FIRE_POPULATIONS, f.id),)),
                            M.rm.seeded_draws(3))
        motives = dict(next(s for s in fire.scores if s.player == explorer).motives)
        self.assertIn("observations", motives)
        killed = sum(e.amount for e in fire.events if e.kind == "populations_tuees_par_tir")
        self.assertEqual(motives.get("populations_detruites", 0), -killed)


if __name__ == "__main__":
    unittest.main()
