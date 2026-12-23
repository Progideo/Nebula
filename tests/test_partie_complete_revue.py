"""Corrections de la revue indépendante du lot S1 (`complet/1`) : NBL-D306 à NBL-D313.

- B1 (NBL-D306) : flotte chargée d'une cargaison vivante envoyée dans un trou noir connu, refusée au dépôt.
- M1 (NBL-D307) : arrivées sur un monde propre dont une avance minière attend au registre, refusées au pire cas.
- M2 (NBL-D308) : lots des tours d'amorce mesurés seuls par le générateur.
- NBL-D313 : levée réelle trouvée par cette mesure (bombe d'une flotte sans VT qui sacrifie des VC en MEVA), refusée.
- B2 (NBL-D309 à NBL-D312) : contrefaçons du point de reprise refusées (piratage inventé, `pillages` et
  `livraisons_mp` inventés ou gonflés, cible du Jihad changée, largage effacé ou réattribué, propriétaire du monde
  bombé remplacé, part d'un tir concentré déplacée, montants d'un tir isolé ou d'une bombe changés avec leur trace,
  population et industries finales changées avec leur motif) ; chaque scène réelle, elle, est reprise à l'identique.

Seconde correction de la revue (NBL-D314 à NBL-D318) :

- B-1 (NBL-D314) : robots lancés, déchargés ou émigrés sur un monde à convertis publiés, refusés au dépôt ; l'excuse
  `hidden_mission` du générateur est réservée aux mondes sans converti publié, avec contre-épreuve.
- B-2 (NBL-D315) : déchargements et chargements de MP et pillages rejoués à la reprise (livraison inventée,
  déplacée, gonflée ou effacée ; chargement réduit ; issue d'un pillage changée) ; traces du barème une à une.
- B-3 (NBL-D316) : un monde n'est « touché » que par un ordre qui peut changer sa population ou ses industries.
- M-1 (NBL-D317) : robots que le lot détruit lui-même sur un monde robotisé dont une MEVA CM avance la mine ;
  horizon sans ordre du générateur étendu jusqu'à l'ouverture de la mine.
- Mineur (NBL-D318) : l'aperçu du brouillon reçoit le registre minier propre.

Pillages de `complet/1` (NBL-D319 à NBL-D323, § 5.8.11) :

- défaut 3 (NBL-D319) : un monde bombé est « vierge de pillage » ; monde pillé puis bombé, monde bombé puis pillé ;
- défaut 2 (NBL-D320) : convertis au prorata N / C, robots épargnés, monde rendu entièrement converti par le
  pillage, « PI » donné par le Missionnaire qui prend le monde ;
- défaut 1 (NBL-D321) : avance minière d'un monde pillé ; mine pillée ;
- NBL-D322 : oracle des pillages du générateur, joué à chaque tour des scènes ;
- NBL-D323 : nom d'un monde dont l'avance minière attend, refusé au dépôt.

Troisième correction de la revue (NBL-D324 à NBL-D328, § 5.8.12), point de reprise seul :

- B1 (NBL-D324) : un monde bombé ne garde aucun historique de pillage après le cadre « 14 », cadre final compris ;
- M1 (NBL-D325) : rang et délai `Pi` ancrés à l'instantané, décrémentation contrôlée au cadre final ;
- M3 (NBL-D326) : stock de MP des mondes et cargaison de MP des flottes suivis de cadre en cadre, même sans ordre de
  chargement ;
- M2 (NBL-D327) : population d'un monde dont le seul ordre touchant est un pillage ;
- NBL-D328 : limite connue (monde touché par une émigration, industries dans leurs bornes), vérifiée telle quelle à
  la reprise ; la vérification par rejeu (NBL-D329) détecte ces deux contrefaçons.

Les scènes de reprise suivent le banc du réviseur : départ réel du générateur, flottes placées, lots déposés par le
dépôt réel aux gardes neutralisées (les scènes réunissent ce que la garde refuse), clôture, résolution, publication,
puis reprise de la partie, avec le résultat réel puis avec chaque contrefaçon.
"""
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
import random
import unittest

from nebula import _checkpoint, _complete_guard as G
from nebula import destruction_scores as B
import nebula.turns as T
from nebula._jihad_turn import WorldRecord, jihad_targets
from nebula.coloniser import (
    COMPLETE_PROFILE, EXPLORER_MEVA_MINES_PROFILE, Action, Event, Order, PopulationCargo, World, _check_snapshot,
)
from nebula.replay_verification import Divergence, TurnStatus, _verify_turn
from nebula.knowledge import BlackHoleIntel, OwnPopulationFleet, OwnPosturedFleet, Review, WorldIntel, validate

import partie_complete_mesure as M
import robotron_mi_partie as rm

CARGO_LOSS = "UnsupportedScenario:cargaison_populations_et_perte_de_vaisseaux_hors_tranche"


def codes(found, severity="erreur"):
    return {code: ids for s, code, ids in found if s == severity}


@contextmanager
def unguarded():
    """Dépôt réel sans ses refus (comme `gardes_mesure.contourne`) : les scènes réunissent ce que la garde refuse."""
    saved = (T.validate, T.combat_guard, T._jihad_overkill, T.fiche_research_refusals)
    T.validate = lambda *a, **k: Review(())
    T.combat_guard = T._jihad_overkill = T.fiche_research_refusals = lambda *a, **k: {}
    try:
        yield
    finally:
        T.validate, T.combat_guard, T._jihad_overkill, T.fiche_research_refusals = saved


# --------------------------------------------------------------------------- dépôt (B1, M1)


def with_population(state, reports, fleet, count):
    """Instantané et rapport du propriétaire où `fleet` porte `count` non-convertis."""
    state = replace(state, population_cargo=(state.population_cargo or ()) + (PopulationCargo(fleet.id, count),))

    def loaded(f):
        if f.id != fleet.id:
            return f
        return OwnPopulationFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, getattr(f, "peaceful", True), count)

    reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
        loaded(f) for f in r.knowledge.own_fleets))) if r.knowledge.player == fleet.owner else r for r in reports)
    return state, reports


class BlackHoleCargoTests(unittest.TestCase):
    """NBL-D306 (B1) : R02 § III.3 p. 9, D14 ; trou noir connu et cargaison vivante."""

    def view(self, fleets):
        from types import SimpleNamespace
        worlds = (WorldIntel("A", 4, ("T", "B"), None, None), BlackHoleIntel("T", 1),
                  WorldIntel("B", None, (), None, None))
        return SimpleNamespace(player="J0", turn=4, own_fleets=tuple(fleets), worlds=worlds)

    def test_refus_au_pire_cas(self):
        loaded = OwnPopulationFleet("F", "A", 5, 2, 0, True, 7)
        move = Order("m", "J0", Action.MOVE, "F", "T")
        found = G.complete_diagnostics(self.view((loaded,)), (move,), own_car=3)
        self.assertEqual(codes(found), {G.BLACK_HOLE_CARGO: ("m",)})
        # Un déchargement du poids 5 peut être refusé : il ne lève pas le refus.
        unload = Order("d", "J0", Action.UNLOAD_POPULATION, "F", None, 7)
        self.assertEqual(codes(G.complete_diagnostics(self.view((loaded,)), (move, unload), own_car=3))[
            G.BLACK_HOLE_CARGO], ("m",))
        # Vers un monde ordinaire, ou non observé : rien (information cachée si c'est un trou noir inconnu).
        self.assertEqual(codes(G.complete_diagnostics(
            self.view((loaded,)), (Order("m", "J0", Action.MOVE, "F", "B"),), own_car=3)), {})

    def test_chargement_du_lot_et_mp(self):
        empty = OwnPosturedFleet("F", "A", 5, 2, 9, True)
        move = Order("m", "J0", Action.MOVE, "F", "T")
        # MP seules : l'excédent est perdu sans levée (D14), aucun refus.
        self.assertEqual(codes(G.complete_diagnostics(self.view((empty,)), (move,), own_car=3)), {})
        for action in (Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS, Action.LOAD_ROBOTS):
            load = Order("c", "J0", action, "F", None, 2)
            found = codes(G.complete_diagnostics(self.view((empty,)), (move, load), own_car=3))
            self.assertEqual(found.get(G.BLACK_HOLE_CARGO), ("c", "m"), action)

    def test_depot_reel_et_levee_sans_la_garde(self):
        state, reports, bindings = M.make_start(random.Random(23), 23)
        worlds = {w.id: w for w in state.worlds}
        fleet, hole = next((f, h) for f in state.fleets if f.owner is not None and f.vc + f.vt >= 3
                           for h in worlds[f.world].links if worlds[h].kind == "trou_noir")
        state, reports = with_population(state, reports, fleet, fleet.vc + fleet.vt)

        def known(report):
            # Le joueur a identifié le trou noir (sondage ou passage antérieur) : `BlackHoleIntel` dans sa vue.
            if report.knowledge.player != fleet.owner:
                return report
            intel = tuple(BlackHoleIntel(w.id, 0, coordinates=w.coordinates) if w.id == hole
                          else replace(w, links=tuple(sorted(set(w.links) | {hole}))) if w.id == fleet.world else w
                          for w in report.knowledge.worlds)
            return replace(report, knowledge=replace(report.knowledge, worlds=intel))

        reports = tuple(known(r) for r in reports)
        _check_snapshot(state)
        g = M.Game(state, reports, bindings)
        move = Order("m1", fleet.owner, Action.MOVE, fleet.id, hole)
        ok, errs = g.submit(fleet.owner, (move,))
        self.assertFalse(ok)
        self.assertEqual(errs["m1"], {G.BLACK_HOLE_CARGO})
        # Sans la garde, le lot seul lève dès que la traversée détruit une coque (NBL-D70).
        binding = g.current_binding()
        raised = Counter(str(M.chain(g.state, (move,), 9000 + s, binding, 0)) for s in range(12))
        self.assertGreater(raised[str((0, CARGO_LOSS))], 0, raised)
        # Le générateur ne range plus ce lot parmi les mondes non observés.
        report = g.report(fleet.owner)
        self.assertEqual(rm.entering_unobserved(report, (move,)), {"m1"})  # défaut inchangé (mesures existantes)
        self.assertEqual(rm.entering_unobserved(report, (move,), known_black_holes=True), set())
        seed = next(9000 + s for s in range(12) if M.chain(g.state, (move,), 9000 + s, binding, 0))
        self.assertEqual(M.classify_alone(g, report, (move,), seed, binding, (0, CARGO_LOSS)), "SEUL")
        # Une flotte sans cargaison vivante n'est pas refusée par cette règle.
        bare = Order("m2", fleet.owner, Action.MOVE, next(
            f.id for f in state.fleets if f.owner == fleet.owner and f.world == fleet.world and f.id != fleet.id
            and f.vc + f.vt), hole)
        self.assertNotIn(G.BLACK_HOLE_CARGO, g.submit(fleet.owner, (bare,))[1].get("m2", set()))

    def test_autres_profils_inchanges(self):
        loaded = OwnPopulationFleet("F", "A", 5, 2, 0, True, 7)
        move = Order("m", "J0", Action.MOVE, "F", "T")
        self.assertNotIn(G.BLACK_HOLE_CARGO, {
            code for _, code, _ in G.complete_diagnostics(self.view((loaded,)), ())})
        self.assertIn(G.BLACK_HOLE_CARGO, codes(G.complete_diagnostics(self.view((loaded,)), (move,))))


class BombMevaTests(unittest.TestCase):
    """NBL-D313 : R02 § VII.1.4 p. 39, § VI.6.2 ; bombe d'une flotte sans VT qui sacrifie des VC en MEVA."""

    def lot(self, vc, vt, meva, extra=()):
        fleet = OwnPosturedFleet("F", "A", vc, vt, 0, True)
        orders = [Order("b", "J0", Action.BUILD_BOMB, "F")] + [
            Order(f"m{i}", "J0", Action.MEVA, "F", "P", amount) for i, amount in enumerate(meva)] + list(extra)
        return codes(G.bomb_meva_diagnostics({"F": fleet}, orders))

    def test_regle_pure(self):
        self.assertEqual(self.lot(26, 0, (1,)), {G.BOMB_EMPTIED: ("b", "m0")})
        self.assertEqual(self.lot(30, 0, (2, 3)), {G.BOMB_EMPTIED: ("b", "m0", "m1")})
        self.assertEqual(self.lot(30, 0, (10,)), {G.BOMB_EMPTIED: ("b", "m0")})  # MEVA refusable : au pire cas.
        self.assertEqual(self.lot(30, 0, (4,)), {})  # 26 VC au plus bas.
        self.assertEqual(self.lot(26, 1, (1,)), {})  # Un VT reste.
        self.assertEqual(self.lot(26, 0, ()), {})
        self.assertEqual(self.lot(25, 0, (1,)), {})  # Déjà refusé par `combat_guard`.
        self.assertEqual(self.lot(26, 1, (1,), (Order("t", "J0", Action.TRANSFER_VT, "F", "G", 1),)),
                         {G.BOMB_EMPTIED: ("b", "m0")})

    def test_levee_du_moteur_et_refus_du_depot(self):
        state, reports, bindings = M.make_start(random.Random(23), 23)
        X = next(p.id for p in state.players if p.role == "explorateur")
        fleet = next(f for f in state.fleets if f.owner == X)
        state = replace(state, fleets=tuple(replace(f, vc=26, vt=0, cargo_mp=0) if f.id == fleet.id else f
                                            for f in state.fleets))
        reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
            replace(f, vc=26, vt=0, cargo_mp=0) if f.id == fleet.id else f for f in r.knowledge.own_fleets)))
            if r.knowledge.player == X else r for r in reports)
        _check_snapshot(state)
        g = M.Game(state, reports, bindings)
        lot = (Order("b", X, Action.BUILD_BOMB, fleet.id), Order("m", X, Action.MEVA, fleet.id, "P", 1))
        ok, errs = g.submit(X, lot)
        self.assertFalse(ok)
        self.assertEqual(errs, {"b": {G.BOMB_EMPTIED}, "m": {G.BOMB_EMPTIED}})
        # Sans la garde, le lot seul lève (NBL-D70) ; la bombe seule, ou avec un VC de plus, est acceptée.
        self.assertEqual(M.chain(g.state, lot, 5, g.current_binding(), 0),
                         (0, "UnsupportedScenario:bombe_flotte_videe_hors_tranche"))
        self.assertTrue(g.submit(X, lot[:1])[0])


class PendingMineTests(unittest.TestCase):
    """NBL-D307 (M1) : R02 § VI.6.2 pp. 33–35 (MEVA CM), § IV.6 p. 21 ; avance minière au registre du joueur."""

    def game(self, advance=6):
        state, reports, bindings = M.make_start(random.Random(11), 11)
        explorer = next(p for p in state.players if p.role == "explorateur")
        home = next(w for w in state.worlds if w.owner == explorer.id)
        fleet = next(f for f in state.fleets if f.owner == explorer.id and f.world == home.id and f.vc + f.vt >= 3)
        self.assertEqual(home.mining_capacity, 0)
        # Monde propre à son plafond, sans capacité minière ; une MEVA CM passée attend au registre.
        full = replace(home, cap=home.population)
        state = replace(state, worlds=tuple(full if w.id == home.id else w for w in state.worlds),
                        exploration=replace(state.exploration, mining=((home.id, explorer.id, advance),)))
        state, reports = with_population(state, reports, fleet, 3)

        def capped(report):
            if report.knowledge.player != explorer.id:
                return report
            intel = tuple(replace(w, details=replace(w.details, cap=home.population)) if w.id == home.id else w
                          for w in report.knowledge.worlds)
            return replace(report, knowledge=replace(report.knowledge, worlds=intel))

        reports = tuple(capped(r) for r in reports)
        _check_snapshot(state)
        return M.Game(state, reports, bindings), explorer, home, fleet

    def test_arrivee_refusee_et_levee_sans_la_garde(self):
        g, explorer, home, fleet = self.game()
        unload = Order("d1", explorer.id, Action.UNLOAD_POPULATION, fleet.id, None, 2)
        ok, errs = g.submit(explorer.id, (unload,))
        self.assertFalse(ok)
        self.assertEqual(errs["d1"], {G.MINE_CROWDING})
        # Sans la garde, le lot accepté lève seul, au tour où l'avance ouvre la mine (NBL-D70).
        bad = M.chain(g.state, (unload,), 7, g.current_binding())
        self.assertIsNotNone(bad)
        self.assertIn("surpopulation_et_mine_hors_tranche", bad[1])
        # Le tour sans ordre ne lève pas : c'est bien le lot qui crée la levée.
        self.assertIsNone(M.chain(g.state, (), 7, g.current_binding()))

    def test_sans_avance_ni_fiche(self):
        # Sans avance au registre, le même déchargement reste admis (tolérance de dix au-dessus du plafond).
        g, explorer, home, fleet = self.game()
        report = g.report(explorer.id)
        unload = Order("d1", explorer.id, Action.UNLOAD_POPULATION, fleet.id, None, 2)
        fiche = dict(foreign_fleets=report.foreign_fleets, own_role="explorateur", own_car=explorer.car)
        self.assertTrue(validate(report.knowledge, COMPLETE_PROFILE, (unload,), **fiche).accepted)
        refused = validate(report.knowledge, COMPLETE_PROFILE, (unload,), own_pending_mines=frozenset((home.id,)),
                           **fiche)
        self.assertEqual({d.code: d.orders for d in refused.diagnostics if d.severity == "erreur"},
                         {G.MINE_CROWDING: ("d1",)})
        # Hors de `complet/1`, le paramètre est sans effet.
        calls = []
        original = G.complete_diagnostics
        G.complete_diagnostics = lambda *a, **k: calls.append(1) or original(*a, **k)
        try:
            validate(report.knowledge, EXPLORER_MEVA_MINES_PROFILE, (), own_pending_mines=frozenset((home.id,)))
        finally:
            G.complete_diagnostics = original
        self.assertEqual(calls, [])

    def test_regle_pure(self):
        from types import SimpleNamespace
        from nebula.knowledge import WorldDetails
        details = {"28": WorldDetails("J0", 4, 4, 0, 0, 0, 0, 0), "30": WorldDetails("J0", 13, 26, 12, 9, 4, 0, 0)}
        view = SimpleNamespace(player="J0", turn=10, own_fleets=(), worlds=tuple(
            WorldIntel(i, 10, (), None, d) for i, d in details.items()))
        move = Order("e", "J0", Action.EMIGRATE, "30", "28", 2)
        back = Order("r", "J0", Action.EMIGRATE, "28", "30", 2)
        pending = frozenset(("28",))
        # Graine 203, tour 10 de la revue : J1 émigre de son monde 30 vers son monde 28 plein.
        self.assertEqual(codes(G.complete_diagnostics(view, (move,), own_pending_mines=pending)),
                         {G.MINE_CROWDING: ("e",)})
        self.assertEqual(codes(G.complete_diagnostics(view, (move,))), {})
        # Départs du lot décomptés ; un monde sans arrivée du lot n'est pas refusé.
        self.assertEqual(codes(G.complete_diagnostics(view, (move, back), own_pending_mines=pending)), {})
        self.assertEqual(codes(G.complete_diagnostics(view, (back,), own_pending_mines=pending)), {})


class RobotsOnConvertsTests(unittest.TestCase):
    """NBL-D314 (B-1) : R02 § VI.5.1 pp. 31–32 (robots), § VI.4.2 p. 30 (convertis) ; robots et Foi (PC10, PC11)."""

    def view(self):
        from types import SimpleNamespace
        from nebula.knowledge import ConvertedWorldDetails, OwnRobotFleet, RobotWorldDetails, WorldDetails
        worlds = (WorldIntel("C", 4, ("H", "R"), None, ConvertedWorldDetails(None, 7, 20, 0, 0, 0, 0, 0, 3, "J7")),
                  WorldIntel("H", 4, ("C", "R"), None, WorldDetails(None, 7, 20, 0, 0, 0, 0, 0)),
                  WorldIntel("R", 4, ("C", "H"), None, RobotWorldDetails("J0", 30, 30, 0, 9, 0, 0, 0, 30)),
                  WorldIntel("S", 3, ("R",), None, ConvertedWorldDetails(None, 7, 20, 0, 0, 0, 0, 0, 3, "J7")))
        fleets = (OwnRobotFleet("FC", "C", 9, 2, 0, True, 0, 4), OwnRobotFleet("FH", "H", 9, 2, 0, True, 0, 4))
        return SimpleNamespace(player="J0", turn=4, own_fleets=fleets, worlds=worlds)

    def refused(self, *orders):
        return codes(G.complete_diagnostics(self.view(), orders, own_role="robotron", own_car=2)).get(
            G.ROBOTS_ON_CONVERTS)

    def test_regle_pure(self):
        attack = Order("a", "J0", Action.ROBOT_ATTACK, "FC", None, 2)
        unload = Order("d", "J0", Action.UNLOAD_ROBOTS, "FC", None, 2)
        emigrate = Order("e", "J0", Action.EMIGRATE_ROBOTS, "R", "C", 5)
        # Les trois façons d'amener des robots sur un monde à convertis publiés.
        self.assertEqual(self.refused(attack), ("a",))
        self.assertEqual(self.refused(unload), ("d",))
        self.assertEqual(self.refused(emigrate), ("e",))
        self.assertEqual(self.refused(attack, unload, emigrate), ("a", "d", "e"))
        # Un monde sans converti publié reste ouvert aux robots.
        self.assertIsNone(self.refused(Order("a", "J0", Action.ROBOT_ATTACK, "FH", None, 2),
                                       Order("d", "J0", Action.UNLOAD_ROBOTS, "FH", None, 2),
                                       Order("e", "J0", Action.EMIGRATE_ROBOTS, "R", "H", 5)))
        # Convertis que le lot amène lui-même au poids 5 (« E x C », « E x P », « D x C », « D x P »).
        for bringing in (Order("c", "J0", Action.EMIGRATE_CONVERTS, "C", "H", 1),
                         Order("c", "J0", Action.EMIGRATE_POPULATIONS, "C", "H", 1),
                         Order("c", "J0", Action.UNLOAD_CONVERTS, "FH", None, 1),
                         Order("c", "J0", Action.UNLOAD_POPULATIONS, "FH", None, 1)):
            self.assertEqual(self.refused(bringing, Order("a", "J0", Action.ROBOT_ATTACK, "FH", None, 2)), ("a",))
        # La bombe sur un monde à convertis est déjà refusée (NBL-D290) : aucun « bombe puis robots ».
        found = codes(G.complete_diagnostics(self.view(), (Order("b", "J0", Action.DROP_BOMB, "FC"),)))
        self.assertEqual(found.get(G.BOMBED_CONVERTS), ("b",))

    def test_depot_reel_levee_sans_la_garde_et_classement(self):
        # Reproduction du réviseur (`mission2.py`) : le Missionnaire convertit un monde neutre, le Robotron l'attaque.
        b = Bench()
        Rb, Mi = b.player("robotron"), b.player("missionnaire")
        robots, mission = b.fleet(Rb), b.fleet(Mi)
        site = next(w for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire"
                    and not any(f.world == w.id for f in b.state0.fleets))
        site = replace(site, population=6, cap=max(site.cap, 12), industries=0, vi=0, vp=0, mining_capacity=0)
        raised = "UnsupportedScenario:convertis_sur_monde_robotise_hors_tranche"
        for leaves in (False, True):
            g = b.scene({robots.id: (site.id, {"vc": 9, "vt": 2, "peaceful": True}),
                         mission.id: (site.id, {"vc": 22, "vt": 1, "peaceful": False})}, (site,))
            self.assertIsNone(g.advance(4)[0])
            if leaves:
                Bench.deposit(g, {Mi: [Order("m", Mi, Action.MOVE, mission.id, site.links[0])]})
                self.assertIsNone(g.advance(5)[0])
            report = g.report(Rb)
            seen = next(w for w in report.knowledge.worlds if w.id == site.id)
            self.assertGreater(seen.details.converts, 0)
            attack = Order("a", Rb, Action.ROBOT_ATTACK, robots.id, None, 2)
            ok, errs = g.submit(Rb, (attack,))
            self.assertFalse(ok)
            self.assertEqual(errs, {"a": {G.ROBOTS_ON_CONVERTS}})
            # Sans la garde, le lot seul lève ; la partie sans ordre ne lève pas.
            binding = g.current_binding()
            self.assertIsNone(M.chain(g.state, (), 9000, None))
            bad = M.chain(g.state, (attack,), 9000, binding)
            self.assertEqual(bad, (0, raised))
            # Le générateur n'excuse plus ce lot, même sous la flotte en guerre du Missionnaire.
            self.assertEqual(M.hidden_mission(g.state, report, (attack,)), (set(), set()))
            self.assertEqual(M.classify_alone(g, report, (attack,), 9000, binding, bad), "SEUL")

    def test_mission_cachee_avec_contre_epreuve(self):
        # Monde sans converti publié, flotte en guerre d'un Missionnaire : excusé, parce que la levée disparaît quand
        # cette flotte est mise en paix dans l'état (ni sa classe ni sa posture ne sont publiées, NBL-D289).
        b = Bench()
        Rb, Mi = b.player("robotron"), b.player("missionnaire")
        robots, mission = b.fleet(Rb), b.fleet(Mi)
        site = next(w for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire"
                    and not any(f.world == w.id for f in b.state0.fleets))
        site = replace(site, population=0, industries=0, vi=0, vp=0, mining_capacity=0)
        g = b.scene({robots.id: (site.id, {"vc": 9, "vt": 2, "peaceful": True}),
                     mission.id: (site.id, {"vc": 22, "vt": 1, "peaceful": False})}, (site,))
        self.assertIsNone(g.advance(4)[0])
        report = g.report(Rb)
        attack = Order("a", Rb, Action.ROBOT_ATTACK, robots.id, None, 2)
        self.assertTrue(g.submit(Rb, (attack,))[0])
        binding = g.current_binding()
        bad = M.chain(g.state, (attack,), 9000, binding)
        self.assertIsNotNone(bad)
        self.assertEqual(M.hidden_mission(g.state, report, (attack,)), ({"a"}, {mission.id}))
        self.assertEqual(M.classify_alone(g, report, (attack,), 9000, binding, bad), "information_cachee")
        # Contre-épreuve refusée : si la levée demeure avec la flotte en paix, le lot n'est pas excusé.
        chain = M.chain
        M.chain = lambda state, orders, *a, **k: bad if orders else chain(state, orders, *a, **k)
        try:
            self.assertEqual(M.classify_alone(g, report, (attack,), 9000, binding, bad), "SEUL")
        finally:
            M.chain = chain
        g.submit(Rb, ())


class RobotMineDestructionTests(unittest.TestCase):
    """NBL-D317 (M-1) : R02 § VI.6.2 pp. 33–35 (MEVA CM), § VI.5.1 p. 32 ; NBL-D76, NBL-D299."""

    def view(self, robots=16, industries=4, owner="J9"):
        from types import SimpleNamespace
        from nebula.knowledge import OwnRobotFleet, RobotWorldDetails
        worlds = (WorldIntel("W", 4, ("V",), None, RobotWorldDetails(owner, robots, 40, industries, 9, 0, 0, 0, robots)),
                  WorldIntel("V", 4, ("W",), None, RobotWorldDetails("J0", 40, 40, 0, 9, 0, 0, 0, 40)))
        fleets = (OwnPosturedFleet("F1", "W", 10, 0, 0, True), OwnPosturedFleet("F2", "W", 6, 0, 0, False),
                  OwnRobotFleet("F3", "W", 9, 2, 0, True, 0, 4))
        return SimpleNamespace(player="J0", turn=4, own_fleets=fleets, worlds=worlds)

    def refused(self, view, *orders, pending=frozenset()):
        return codes(G.meva_robot_mine_diagnostics(
            {f.id: f for f in view.own_fleets}, lambda i: next(w.details for w in view.worlds if w.id == i), orders,
            lambda d: hasattr(d, "robots"), pending, view.player)).get(G.ROBOT_MINE_WORKFORCE)

    def test_regle_pure(self):
        meva = Order("m", "J0", Action.MEVA, "F1", "CM", 1)
        fire = Order("t", "J0", Action.FIRE_POPULATIONS, "F2")
        view = self.view()
        self.assertIsNone(self.refused(view, meva))  # 16 robots couvrent 4 industries + 10.
        # Tir sur les populations (robots) depuis l'orbite : au pire cas, tous détruits.
        self.assertEqual(self.refused(view, meva, fire), ("m", "t"))
        self.assertIsNone(self.refused(view, fire))  # Sans avance minière, le tir seul ne crée aucune mine.
        # Robots lancés ou déchargés sur le monde robotisé d'autrui : autant de robots détruits.
        self.assertEqual(self.refused(view, meva, Order("a", "J0", Action.ROBOT_ATTACK, "F3", None, 4)), ("a", "m"))
        self.assertEqual(self.refused(view, meva, Order("d", "J0", Action.UNLOAD_ROBOTS, "F3", None, 4)), ("d", "m"))
        self.assertIsNone(self.refused(view, meva, Order("a", "J0", Action.ROBOT_ATTACK, "F3", None, 2)))
        # La bombe vide le monde, qui devient neutre : aucune mine ne s'ouvre, rien n'est refusé ici.
        self.assertIsNone(self.refused(view, meva, Order("b", "J0", Action.DROP_BOMB, "F2")))
        # Un monde déjà sous le seuil : seule la MEVA est citée.
        self.assertEqual(self.refused(self.view(robots=12), meva, fire), ("m",))
        # Sur son propre monde robotisé, ses robots déchargés s'ajoutent.
        own = self.view(owner="J0")
        self.assertIsNone(self.refused(own, meva, Order("d", "J0", Action.UNLOAD_ROBOTS, "F3", None, 4)))
        self.assertEqual(self.refused(own, meva, Order("c", "J0", Action.LOAD_ROBOTS, "F3", None, 4)), ("c", "m"))
        self.assertEqual(self.refused(own, meva, Order("i", "J0", Action.ROBOTS_TO_INDUSTRY, "W", None, 12)),
                         ("i", "m"))

    def test_avance_au_registre_du_proprietaire(self):
        # Aux tours suivants, le propriétaire connaît l'avance (`own_pending_mines`) : ses retraits sont refusés.
        own, pending = self.view(owner="J0"), frozenset(("W",))
        leave = Order("e", "J0", Action.EMIGRATE_ROBOTS, "W", "V", 4)
        self.assertEqual(self.refused(own, leave, pending=pending), ("e",))
        self.assertIsNone(self.refused(own, leave))
        self.assertIsNone(self.refused(own, Order("e", "J0", Action.EMIGRATE_ROBOTS, "W", "V", 2), pending=pending))
        self.assertEqual(self.refused(own, Order("i", "J0", Action.BUILD_INDUSTRY, "W", None, 3), pending=pending),
                         ("i",))
        # Sans ordre du lot sur ce monde, ou si le monde ne couvrait déjà pas ses industries : rien (base sans ordre).
        self.assertIsNone(self.refused(own, pending=pending))
        self.assertIsNone(self.refused(self.view(robots=12, owner="J0"), leave, pending=pending))
        # Le monde d'un autre joueur n'est pas au registre du joueur.
        self.assertIsNone(self.refused(self.view(), Order("t", "J0", Action.FIRE_POPULATIONS, "F2"), pending=pending))

    def scene(self, vc=6):
        b = Bench()
        X, Rb = b.player("explorateur"), b.player("robotron")
        first, second = [f for f in b.state0.fleets if f.owner == X][:2]
        site = next(w for w in b.state0.worlds if w.id in (b.state0.robots or ()) and w.owner == Rb)
        site = replace(site, population=16, cap=40, industries=4, mining_capacity=0, vi=0, vp=0)
        g = b.scene({first.id: (site.id, {"vc": 10, "peaceful": True}),
                     second.id: (site.id, {"vc": vc, "peaceful": False})}, (site,))
        return b, g, X, first, second, site

    def test_depot_reel_et_levee_au_quatrieme_tour_sans_ordre(self):
        # Reproduction du réviseur (`deep39.py`, pc-4010039 tour 5) : MEVA CM et tir sur les robots du même monde.
        b, g, X, first, second, site = self.scene()
        self.assertIsNone(g.advance(4)[0])
        lot = (Order("m", X, Action.MEVA, first.id, "CM", 1), Order("t", X, Action.FIRE_POPULATIONS, second.id))
        ok, errs = g.submit(X, lot)
        self.assertFalse(ok)
        self.assertEqual(errs, {"m": {G.ROBOT_MINE_WORKFORCE}, "t": {G.ROBOT_MINE_WORKFORCE}})
        self.assertTrue(g.submit(X, lot[:1])[0])
        g.submit(X, ())
        # Sans la garde, le lot seul lève quand la mine s'ouvre, au quatrième tour sans ordre : l'horizon du
        # générateur s'étend jusque-là (trois tours ne suffisaient pas).
        binding = g.current_binding()
        self.assertIsNone(M.chain(g.state, (), 7000, None))
        self.assertIsNone(M.chain(g.state, lot[:1], 7000, binding))
        bad = M.chain(g.state, lot, 7000, binding)
        self.assertEqual(bad, (4, "UnsupportedScenario:mine_robotisee_main_d_oeuvre_hors_tranche"))
        self.assertEqual(M.classify_alone(g, g.report(X), lot, 7000, binding, bad), "SEUL")

    def test_bombe_sans_levee(self):
        # La bombe vide le monde : il devient neutre, l'avance disparaît (NBL-D42) et aucune mine ne s'ouvre.
        b, g, X, first, second, site = self.scene(vc=46)
        b.deposit(g, {X: [Order("c", X, Action.BUILD_BOMB, second.id)]})
        self.assertIsNone(g.advance(4)[0])
        lot = (Order("m", X, Action.MEVA, first.id, "CM", 1), Order("b", X, Action.DROP_BOMB, second.id))
        self.assertIsNone(M.chain(g.state, lot, 7000, g.current_binding(), 8))

    def test_horizon_et_avance_d_autrui(self):
        # Tour suivant la MEVA : l'Explorateur tire sur les robots du monde dont l'avance est au registre du Robotron.
        b, g, X, first, second, site = self.scene()
        b.deposit(g, {X: [Order("m", X, Action.MEVA, first.id, "CM", 1)]})
        self.assertIsNone(g.advance(4)[0])
        self.assertEqual(M.pending_mines(g.state), {site.id: 3})
        self.assertEqual(M.pending_mines(g.state, X), {})
        fire = (Order("t", X, Action.FIRE_POPULATIONS, second.id),)
        binding = g.current_binding()
        bad = M.chain(g.state, fire, 7000, binding)
        self.assertEqual(bad, (3, "UnsupportedScenario:mine_robotisee_main_d_oeuvre_hors_tranche"))
        # L'avance d'un monde d'autrui n'est pas publiée à l'Explorateur (registre du propriétaire, PC32).
        self.assertEqual(M.classify_alone(g, g.report(X), fire, 7000, binding, bad), "avance_miniere_d_autrui")


class DraftPendingMinesTests(unittest.TestCase):
    """NBL-D318 (mineur) : l'aperçu du brouillon reçoit le registre minier propre, comme le dépôt (NBL-D307)."""

    def test_contexte_et_page_du_brouillon(self):
        from nebula.drafts import Draft
        from nebula._draft_html import render_draft
        g, explorer, home, fleet = PendingMineTests.game(self)
        context = g.app.player_turn("c-" + explorer.id)
        self.assertEqual(context.fiche_pending_mines, frozenset((home.id,)))
        other = next(p for p in g.state.players if p.id != explorer.id)
        self.assertEqual(g.app.player_turn("c-" + other.id).fiche_pending_mines, frozenset())
        unload = Order("d1", explorer.id, Action.UNLOAD_POPULATION, fleet.id, None, 2)
        fiche = dict(fiche_role=context.fiche_role, fiche_car=context.fiche_car)
        refusal = "surpopulation sur un monde minier"
        for revision in (None, 3):  # Sans aperçu, puis avec l'aperçu de la révision.
            draft = Draft(3, (unload,), revision, "jeton", 4)
            page = render_draft(context.knowledge, COMPLETE_PROFILE, draft, home.id, None, "/ordres", **fiche,
                                fiche_pending_mines=context.fiche_pending_mines)
            self.assertIn(refusal, page)
            # Sans le registre (paramètre absent), la page reste celle d'avant : le lot y paraît admis.
            self.assertNotIn(refusal, render_draft(context.knowledge, COMPLETE_PROFILE, draft, home.id, None,
                                                   "/ordres", **fiche))

    def test_hors_de_complet(self):
        # Les profils existants ne reçoivent rien : le champ garde sa valeur par défaut.
        g = rm.Game(*rm.make_start(random.Random(7), 7))
        for p in g.state.players:
            self.assertEqual(g.app.player_turn("c-" + p.id).fiche_pending_mines, frozenset())


# --------------------------------------------------------------------------- reprise (B2)


MOTIVES = set(B.MOTIVES)


def rescored(result, changes):
    """Motifs remplacés pour quelques joueurs ; totaux refaits (contrefaçon cohérente avec le total)."""
    out = []
    for s in result.scores:
        if s.player in changes:
            motives = tuple(changes[s.player])
            out.append(replace(s, total=s.total - s.delta + sum(v for _, v in motives), motives=motives))
        else:
            out.append(s)
    return replace(result, scores=tuple(out))


def bumped(result, player, name, delta):
    score = next(s for s in result.scores if s.player == player)
    if name in dict(score.motives):
        motives = tuple((n, v + delta) if n == name else (n, v) for n, v in score.motives)
    else:
        motives = score.motives + ((name, delta),)
    return rescored(result, {player: motives})


def rebareme(result, events):
    """Évènements contrefaits, motifs du barème refaits par le module du moteur : contrefaçon cohérente."""
    roles = {p.id: p.role for p in result.players}
    aims = jihad_targets(result.jihad)
    traces = []
    for e in events:
        found = B.parse_trace(e.kind) if isinstance(e.kind, str) and e.kind.startswith("bareme:") else None
        if found:
            traces.append(B.Destruction(e.player, found[0], found[1], e.amount, e.target, e.subject, found[2]))
    owners = {e.subject: e.target for e in events if e.kind == "monde_bombe"}
    drops = [B.Drop(e.player, e.target, owners.get(e.target)) for e in events if e.kind == "largage_bombe"]
    motives = B.destruction_motives(traces, drops, roles, aims)
    changes = {}
    for s in result.scores:
        new = motives.get(s.player, {})
        rebuilt = [(n, new[n]) if n in MOTIVES else (n, v) for n, v in s.motives if n not in MOTIVES or n in new]
        rebuilt += [(n, new[n]) for n in new if n not in dict(s.motives)]
        if tuple(rebuilt) != s.motives:
            changes[s.player] = rebuilt
    return replace(rescored(result, changes), events=tuple(events)), bool(changes)


def with_final(result, final):
    return replace(result, phases=tuple(final if p.phase == "mise_au_point" else p for p in result.phases))


class Bench:
    """Départ réel du générateur, scènes placées, cycle réel et reprise de chaque contrefaçon."""

    def __init__(self, seed=11):
        self.state0, self.reports, self.bindings = M.make_start(random.Random(seed), seed, M.CLASSES)
        self.roles = {p.id: p.role for p in self.state0.players}

    def player(self, role):
        return next(p for p, r in sorted(self.roles.items()) if r == role)

    def fleet(self, player):
        return next(f for f in self.state0.fleets if f.owner == player)

    def scene(self, moves, worlds=(), **fields):
        fleets = tuple(replace(f, **{"world": moves[f.id][0], "vc": 40, "vt": 0, "cargo_mp": 0, "peaceful": False,
                                     **moves[f.id][1]}) if f.id in moves else f for f in self.state0.fleets)
        changed = {w.id: w for w in worlds}
        state = replace(self.state0, fleets=fleets,
                        worlds=tuple(changed.get(w.id, w) for w in self.state0.worlds), **fields)
        _check_snapshot(state)
        return M.Game(state, self.reports, self.bindings)

    @staticmethod
    def deposit(g, lots):
        with unguarded():
            for player, orders in lots.items():
                assert g.app.submit("c-" + player, g.state.turn, tuple(orders)).review.accepted

    def cycle(self, g, lots, seed=5):
        """Dépose, clôt, résout ; rend (résultat réel, verdict) où `verdict(contrefaçon)` vaut « reprise » si la
        reprise la refuse, « publication » si la publication la refuse déjà, `None` si elle est acceptée ;
        `verdict.verified` porte alors le verdict de la vérification par rejeu sur la partie reprise (NBL-D329)."""
        self.deposit(g, lots)
        g.now[0] = g.deadline
        turn = g.state.turn
        batch = g.app.close(turn)
        plans = dict(g.__dict__.setdefault("plans", {}))
        closed = _checkpoint.capture(g.app, plans)
        g.app.resolve(turn, rm.seeded_draws(seed))
        result = g.app._publication._resolved[turn].result
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))

        def verdict(fake):
            verdict.verified = None
            app, restored = _checkpoint.restore(closed, lambda: g.deadline)
            app.resolve(turn, rm.seeded_draws(seed))
            stored = app._publication._resolved[turn]
            app._publication._resolved[turn] = replace(stored, result=fake)
            try:
                app.publish(turn)
            except Exception:
                return "publication"
            try:
                app, restored = _checkpoint.restore(_checkpoint.capture(app, {**restored, turn: plan}),
                                                    lambda: g.deadline)
            except ValueError:
                return "reprise"
            verdict.verified = _verify_turn(app, restored, turn)
            return None

        return result, verdict


class CheckpointReviewTests(unittest.TestCase):
    """NBL-D309 à NBL-D312 (B2) : contrefaçons de la revue refusées ; le résultat réel de chaque scène est repris."""

    @classmethod
    def setUpClass(cls):
        cls.bench = b = Bench()
        cls.R, cls.E, cls.P, cls.Mi, cls.A, cls.X, cls.Ma = (b.player(r) for r in (
            "robotron", "empereur", "pirate", "missionnaire", "antiquaire", "explorateur", "marchand"))
        cls.target = next(w for w in b.state0.worlds if w.owner == cls.A and w.population > 5)
        M.RESTORE = Counter()

    @classmethod
    def tearDownClass(cls):
        M.RESTORE = None
        M.RESTORE_SAMPLES.clear()

    def refused(self, verdict, forgeries):
        self.assertTrue(forgeries)
        self.assertEqual({name: verdict(fake) for name, fake in forgeries.items()},
                         dict.fromkeys(forgeries, "reprise"))

    def test_tir_concentre_parts_deplacees(self):
        # g : R02 § VII.1.2 p. 37, NBL-D11, NBL-D60, NBL-D68.
        b = self.bench
        fr, fm, fe, fp = (b.fleet(p) for p in (self.R, self.Mi, self.E, self.P))
        g = b.scene({fr.id: (self.target.id, {"vc": 30}), fm.id: (self.target.id, {"vc": 20}),
                     fe.id: (self.target.id, {"vc": 10}), fp.id: (self.target.id, {"vc": 60, "peaceful": True})})
        result, verdict = b.cycle(g, {
            self.R: [Order("t1", self.R, Action.FIRE, fr.id, fp.id)],
            self.Mi: [Order("t2", self.Mi, Action.FIRE, fm.id, fp.id)],
            self.E: [Order("t3", self.E, Action.FIRE, fe.id, fp.id)]})
        self.assertIsNone(verdict(result))
        events = list(result.events)
        self.assertIn("tir_concentre", {e.kind for e in events})
        shares = {e.player: (i, e) for i, e in enumerate(events) if e.kind == "bareme:tir:vaisseaux"}
        self.assertEqual(set(shares), {self.R, self.Mi, self.E})
        forgeries = {}
        for giver, taker in ((self.Mi, self.R), (self.R, self.Mi), (self.E, self.R), (self.Mi, self.E)):
            moved = list(events)
            (i, x), (j, y) = shares[giver], shares[taker]
            moved[i], moved[j] = replace(x, amount=x.amount - 1), replace(y, amount=y.amount + 1)
            forgeries[f"part:{b.roles[giver]}>{b.roles[taker]}"], changed = rebareme(result, moved)
            self.assertTrue(changed)
        # h : perte commune et traces augmentées ensemble (combat non recalculé avant NBL-D311).
        loss = next(i for i, e in enumerate(events) if e.kind == "perte_vc_combat" and e.subject == fp.id)
        grown = list(events)
        grown[loss] = replace(events[loss], amount=events[loss].amount + 2)
        i, x = shares[self.R]
        grown[i] = replace(x, amount=x.amount + 2)
        forgeries["perte_commune+2"], _ = rebareme(result, grown)
        self.refused(verdict, forgeries)

    def test_tir_isole_montant_et_trace(self):
        # h : R02 § VII.1.2 p. 37 ; tir isolé, perte publiée et trace changées ensemble.
        b = self.bench
        fr, fp = b.fleet(self.R), b.fleet(self.P)
        g = b.scene({fr.id: (self.target.id, {"vc": 30}), fp.id: (self.target.id, {"vc": 60, "peaceful": True})})
        result, verdict = b.cycle(g, {self.R: [Order("t1", self.R, Action.FIRE, fr.id, fp.id)]})
        self.assertIsNone(verdict(result))
        events = list(result.events)
        trace = next(i for i, e in enumerate(events) if e.kind == "bareme:tir:vaisseaux")
        loss = next(i for i, e in enumerate(events) if e.kind == "perte_vc_combat" and e.subject == fp.id)
        self.assertEqual(events[trace].amount, events[loss].amount)
        forgeries = {}
        for delta in (-1, 3):
            fake = list(events)
            fake[trace] = replace(events[trace], amount=events[trace].amount + delta)
            fake[loss] = replace(events[loss], amount=events[loss].amount + delta)
            forgeries[f"tir_isole{delta:+d}"], changed = rebareme(result, fake)
            self.assertTrue(changed)
        # a : piratage inventé (propriétaire final, évènement, +5 de `flottes_possedees`).
        final = result.final
        taken = replace(final, fleets=tuple(replace(f, owner=self.P) if f.id == fr.id else f for f in final.fleets))
        fake = replace(result, events=result.events + (Event("piratage", "piratage_flotte", fr.id, self.P, self.R),))
        forgeries["piratage_invente"] = bumped(with_final(fake, taken), self.P, "flottes_possedees", 5)
        # b, c : motifs inventés ou gonflés, qui changent le classement.
        last = min(result.scores, key=lambda s: s.total).player
        forgeries["pillages+100000"] = bumped(result, last, "pillages", 100000)
        forgeries["pillages_pirate+30"] = bumped(result, self.P, "pillages", 30)
        forgeries["pillages_autre-40"] = bumped(result, self.E, "pillages", -40)
        forgeries["livraisons_mp+30"] = bumped(result, self.Ma, "livraisons_mp", 30)
        forgeries["livraisons_mp+100000"] = bumped(result, self.Ma, "livraisons_mp", 100000)
        # i : population ou industries finales d'un monde de l'Empereur que rien ne touche, motif ajusté.
        robots = set(result.robots or ())
        world = next(w for w in final.worlds if w.owner == self.E and w.id not in robots)
        more = replace(final, worlds=tuple(replace(w, population=w.population + 10) if w.id == world.id else w
                                           for w in final.worlds))
        forgeries["population_finale+10"] = bumped(with_final(result, more), self.E, "populations", 1)
        more = replace(final, worlds=tuple(replace(w, industries=w.industries + 1) if w.id == world.id else w
                                           for w in final.worlds))
        forgeries["industrie_finale+1"] = bumped(with_final(result, more), self.E, "industries", 1)
        grow = next((e for e in events if e.kind == "croissance" and e.amount), None)
        if grow is not None:
            # Croissance publiée gonflée avec la population finale.
            fake = replace(result, events=tuple(replace(e, amount=e.amount + 1) if e is grow else e for e in events))
            more = replace(final, worlds=tuple(replace(w, population=w.population + 1) if w.id == grow.subject else w
                                               for w in final.worlds))
            forgeries["croissance+1"] = with_final(fake, more)
        self.refused(verdict, forgeries)

    def bombing(self, author, jihad=None):
        """Tour 1 : la flotte de `author`, en orbite du monde de l'Antiquaire, construit sa bombe. Tour 2 : largage."""
        b = self.bench
        fleet = b.fleet(author)
        world = replace(self.target, vi=2, vp=3, industries=4)
        g = b.scene({fleet.id: (world.id, {"vc": 40, "peaceful": True})}, (world,))
        b.deposit(g, {author: [Order("c1", author, Action.BUILD_BOMB, fleet.id)]})
        self.assertIsNone(g.advance(4)[0])
        self.assertIn(fleet.id, g.state.bombs.fleets)
        lot = [Order("b1", author, Action.DROP_BOMB, fleet.id)]
        if jihad:
            lot.append(Order("j1", author, Action.DECLARE_JIHAD, author, jihad))
        result, verdict = b.cycle(g, {author: lot})
        self.assertIsNone(verdict(result))
        return fleet, world, result, verdict

    def test_bombe_du_missionnaire_en_jihad(self):
        # d, e, f, h : R02 § VI.4 p. 29, § VII.1.4 p. 39 ; NBL-D274.
        fleet, world, result, verdict = self.bombing(self.Mi, jihad=self.E)
        events = list(result.events)
        motives = dict(next(s for s in result.scores if s.player == self.Mi).motives)
        self.assertEqual(motives["bombes_larguees"], -100)  # Monde d'un tiers : la pénalité reste due.
        drop = next(i for i, e in enumerate(events) if e.kind == "largage_bombe")
        hit = next(i for i, e in enumerate(events) if e.kind == "monde_bombe")
        self.assertEqual((events[hit].target, events[drop].player), (self.A, self.Mi))
        forgeries = {}
        forgeries["largage_efface"], changed = rebareme(result, events[:drop] + events[drop + 1:])
        self.assertTrue(changed)
        forgeries["largage_au_robotron"], changed = rebareme(
            result, events[:drop] + [replace(events[drop], player=self.R)] + events[drop + 1:])
        self.assertTrue(changed)
        forgeries["monde_bombe_a_la_cible"], changed = rebareme(
            result, events[:hit] + [replace(events[hit], target=self.E)] + events[hit + 1:])
        self.assertTrue(changed)
        # d : cible du Jihad changée dans le registre pour sanctifier les destructions (victime : l'Antiquaire).
        ledger = result.jihad
        holy = replace(result, jihad=replace(ledger, jihads=tuple(
            replace(j, target=self.A) if j.missionary == self.Mi else j for j in ledger.jihads)))
        sanctified = [replace(e, kind=e.kind + ":jihad") if e.kind.startswith("bareme:") and e.player == self.Mi
                      and e.target == self.A and not e.kind.endswith(":jihad") else e for e in events]
        forgeries["cible_du_jihad_changee"], changed = rebareme(holy, sanctified)
        self.assertTrue(changed)
        self.assertGreater(dict(next(s for s in forgeries["cible_du_jihad_changee"].scores
                                     if s.player == self.Mi).motives).get("destructions_en_jihad", 0), 0)
        # h : montant d'une destruction de la bombe et sa trace changés ensemble.
        for kind, nature in (("populations_tuees_par_bombe", "populations"),
                             ("industries_detruites_par_bombe", "industries"),
                             ("protections_detruites_par_bombe", "vaisseaux")):
            i = next(i for i, e in enumerate(events) if e.kind == kind)
            t = next(i for i, e in enumerate(events) if e.kind == f"bareme:bombe:{nature}")
            for delta in (-1, 3):
                fake = list(events)
                fake[i] = replace(events[i], amount=events[i].amount + delta)
                fake[t] = replace(events[t], amount=events[t].amount + delta)
                forgeries[f"{kind}{delta:+d}"], changed = rebareme(result, fake)
                self.assertTrue(changed)
        self.refused(verdict, forgeries)

    def test_bombe_de_l_empereur(self):
        fleet, world, result, verdict = self.bombing(self.E)
        events = list(result.events)
        drop = next(i for i, e in enumerate(events) if e.kind == "largage_bombe")
        forgeries = {}
        forgeries["largage_efface"], changed = rebareme(result, events[:drop] + events[drop + 1:])
        self.assertTrue(changed)
        forgeries["largage_au_robotron"], changed = rebareme(
            result, events[:drop] + [replace(events[drop], player=self.R)] + events[drop + 1:])
        self.assertTrue(changed)
        self.refused(verdict, forgeries)

    def test_deux_bombes_d_un_joueur_dans_tout_ordre_de_lot(self):
        # Faux refus trouvé à la mesure (seed 201, partie 5, tour 2) : deux flottes d'un joueur larguent sur le même
        # monde ; le moteur publie les largages dans son ordre, pas dans celui du lot gelé.
        b = self.bench
        first, second = [f for f in b.state0.fleets if f.owner == self.E][:2]
        world = replace(self.target, vi=2, vp=3, industries=4)
        for flip in (False, True):
            g = b.scene({f.id: (world.id, {"vc": 40, "peaceful": True}) for f in (first, second)}, (world,))
            b.deposit(g, {self.E: [Order("c" + f.id, self.E, Action.BUILD_BOMB, f.id) for f in (first, second)]})
            self.assertIsNone(g.advance(4)[0])
            lot = [Order("b2", self.E, Action.DROP_BOMB, second.id), Order("b1", self.E, Action.DROP_BOMB, first.id)]
            result, verdict = b.cycle(g, {self.E: lot[::-1] if flip else lot})
            self.assertEqual(sum(e.kind == "largage_bombe" for e in result.events), 2)
            self.assertIsNone(verdict(result))
            events = list(result.events)
            drop = next(i for i, e in enumerate(events) if e.kind == "largage_bombe")
            fake, changed = rebareme(result, events[:drop] + events[drop + 1:])
            self.assertTrue(changed)
            self.assertEqual(verdict(fake), "reprise")

    def test_piratage_reel_et_efface(self):
        # a : R02 § VI.2.2 p. 28, D18 ; le plan de piratage est rejoué.
        b = self.bench
        fp, fe = b.fleet(self.P), b.fleet(self.E)
        busy = {f.world for f in b.state0.fleets}
        calm = next(w for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire" and not w.vi + w.vp
                    and w.id not in busy and not w.population)
        g = b.scene({fp.id: (calm.id, {"vc": 60}), fe.id: (calm.id, {"vc": 3, "peaceful": True})})
        result, verdict = b.cycle(g, {})
        self.assertIsNone(verdict(result))
        events = list(result.events)
        taken = next(i for i, e in enumerate(events) if e.kind == "piratage_flotte")
        self.assertEqual((events[taken].subject, events[taken].player, events[taken].target), (fe.id, self.P, self.E))
        # Piratage effacé : la flotte rendue à l'Empereur dans les cadres, l'évènement retiré, le motif réduit.
        back = replace(result, events=tuple(events[:taken] + events[taken + 1:]), phases=tuple(
            replace(p, fleets=tuple(replace(f, owner=self.E, peaceful=True) if f.id == fe.id else f for f in p.fleets))
            if p.phase in ("piratage", "17", "mise_au_point") else p for p in result.phases))
        forgeries = {"piratage_efface": bumped(back, self.P, "flottes_possedees", -5),
                     "piratage_a_un_autre": replace(result, events=tuple(
                         replace(e, target=self.A) if i == taken else e for i, e in enumerate(events)))}
        self.refused(verdict, forgeries)

    def test_pillage_et_livraison_reels(self):
        # b, c : R02 § VI.2 pp. 27–28 (pillage : 80, 50, 40, 30, 20 ; −40 hors Pirate), § VI.7 p. 35 (livraisons).
        b = self.bench
        home = next(w for w in b.state0.worlds if w.owner == self.P)
        market = replace(next(w for w in b.state0.worlds if w.owner == self.E), industries=6)
        fm = b.fleet(self.Ma)
        g = b.scene({fm.id: (market.id, {"vc": 2, "vt": 4, "cargo_mp": 6, "peaceful": True})}, (market,))
        result, verdict = b.cycle(g, {
            self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)],
            self.Ma: [Order("l1", self.Ma, Action.UNLOAD_MP, fm.id, None, 6)]})
        self.assertIsNone(verdict(result))
        pirate = dict(next(s for s in result.scores if s.player == self.P).motives)
        merchant = dict(next(s for s in result.scores if s.player == self.Ma).motives)
        self.assertEqual(pirate.get("pillages"), 80)
        self.assertGreater(merchant.get("livraisons_mp", 0), 0)
        events = list(result.events)
        plunder = next(i for i, e in enumerate(events) if e.kind == "pillage_monde")
        forgeries = {
            "pillages+30": bumped(result, self.P, "pillages", 30),
            "pillages_retire": rescored(result, {self.P: tuple(m for m in next(
                s for s in result.scores if s.player == self.P).motives if m[0] != "pillages")}),
            "pillage_a_un_autre": replace(result, events=tuple(
                replace(e, player=self.E) if i == plunder else e for i, e in enumerate(events))),
            "pillage_double": bumped(replace(result, events=result.events + (events[plunder],)), self.P, "pillages", 50),
            "livraisons_mp+1": bumped(result, self.Ma, "livraisons_mp", 1),
            "livraisons_mp+100000": bumped(result, self.Ma, "livraisons_mp", 100000),
            "livraisons_mp_retire": rescored(result, {self.Ma: tuple(m for m in next(
                s for s in result.scores if s.player == self.Ma).motives if m[0] != "livraisons_mp")}),
        }
        self.refused(verdict, forgeries)

    def delivery(self, order=True):
        b = self.bench
        market = replace(next(w for w in b.state0.worlds if w.owner == self.E), industries=6)
        fm = b.fleet(self.Ma)
        g = b.scene({fm.id: (market.id, {"vc": 2, "vt": 4, "cargo_mp": 6, "peaceful": True})}, (market,))
        lots = {self.Ma: [Order("l1", self.Ma, Action.UNLOAD_MP, fm.id, None, 6)]} if order else {}
        return (fm, market) + b.cycle(g, lots)

    def test_livraison_deplacee_gonflee_effacee(self):
        # B-2 (NBL-D315) : R02 § VI.7 p. 35, § VIII.1 p. 46 (poids 8) ; reproductions `b2.py`, `b2c.py` du réviseur.
        fm, market, result, verdict = self.delivery()
        self.assertIsNone(verdict(result))
        events = list(result.events)
        at = next(i for i, e in enumerate(events) if e.kind == "dechargement_mp")
        self.assertEqual((events[at].subject, events[at].player, events[at].target, events[at].amount),
                         (fm.id, self.Ma, market.id, 6))
        points = dict(next(s for s in result.scores if s.player == self.Ma).motives)["livraisons_mp"]
        other = self.bench.fleet(self.E)

        def swapped(**changes):
            return replace(result, events=tuple(replace(e, **changes) if i == at else e
                                                for i, e in enumerate(events)))

        def shifted(amount):
            # Cargaison et stock des cadres ajustés à partir du poids 8, avec l'évènement.
            delta = amount - 6
            return replace(swapped(amount=amount), phases=tuple(replace(
                p, fleets=tuple(replace(f, cargo_mp=f.cargo_mp - delta) if f.id == fm.id else f for f in p.fleets),
                worlds=tuple(replace(w, mp=w.mp + delta) if w.id == market.id else w for w in p.worlds))
                if n >= 8 else p for n, p in enumerate(result.phases)))

        self.assertEqual(result.phases[8].phase, "8")
        forgeries = {
            "montant_gonfle": swapped(amount=600),
            "montant_reduit_cadres_ajustes": shifted(3),
            "autre_flotte": swapped(subject=other.id),
            "autre_monde": swapped(target=next(w.id for w in self.bench.state0.worlds if w.id != market.id)),
            "autre_joueur": swapped(player=self.E),
            "effacee": rescored(replace(result, events=tuple(events[:at] + events[at + 1:])), {self.Ma: tuple(
                m for m in next(x for x in result.scores if x.player == self.Ma).motives
                if m[0] != "livraisons_mp")}),
            "doublee": replace(result, events=tuple(events[:at + 1] + events[at:])),
            "issue_refusee": replace(result, outcomes=tuple(
                replace(o, applied=False, reason="aucune_mp_a_decharger") if o.id.endswith("l1") else o
                for o in result.outcomes)),
        }
        self.assertEqual(points, 42)
        self.assertNotEqual(forgeries["issue_refusee"].outcomes, result.outcomes)
        self.assertNotIn("livraisons_mp", dict(next(
            s for s in forgeries["effacee"].scores if s.player == self.Ma).motives))
        self.refused(verdict, forgeries)

    def test_livraison_inventee(self):
        # B-2 : reproduction `b2d.py` ; aucune livraison ordonnée, un évènement et son motif ajoutés.
        fm, market, real, _ = self.delivery()
        points = dict(next(s for s in real.scores if s.player == self.Ma).motives)["livraisons_mp"]
        fm, market, result, verdict = self.delivery(order=False)
        self.assertIsNone(verdict(result))
        self.assertFalse([e for e in result.events if e.kind == "dechargement_mp"])
        at = next(i for i, e in enumerate(result.events) if e.phase not in ("initialisation", "1"))
        invented = Event("8", "dechargement_mp", fm.id, self.Ma, market.id, 6)
        self.refused(verdict, {
            "inventee_en_tete": bumped(replace(result, events=(invented,) + result.events), self.Ma,
                                       "livraisons_mp", points),
            "inventee_a_sa_place": bumped(replace(result, events=result.events[:at] + (invented,)
                                                  + result.events[at:]), self.Ma, "livraisons_mp", points)})

    def test_chargement_de_mp_reduit(self):
        # B-2 : même faiblesse aux chargements (poids 13) : quantité chargée réduite, issue, évènement et cadres
        # ajustés ensemble ; le plan des chargements est rejoué.
        b = self.bench
        home = replace(next(w for w in b.state0.worlds if w.owner == self.Ma), mp=30)
        fm = b.fleet(self.Ma)
        g = b.scene({fm.id: (home.id, {"vc": 2, "vt": 4, "cargo_mp": 0, "peaceful": True})}, (home,))
        result, verdict = b.cycle(g, {self.Ma: [Order("c1", self.Ma, Action.LOAD_MP, fm.id, None, 5)]})
        self.assertIsNone(verdict(result))
        at = next(i for i, e in enumerate(result.events) if e.kind == "chargement_mp")
        self.assertEqual(result.events[at].amount, 5)
        index = [p.phase for p in result.phases].index("13")

        def loaded(amount):
            delta = 5 - amount
            events = tuple(replace(e, amount=amount) if i == at else e for i, e in enumerate(result.events))
            if not amount:
                events = events[:at] + events[at + 1:]
            return replace(
                result, events=events,
                outcomes=tuple(replace(o, amount=amount, applied=bool(amount),
                                       reason=None if amount else "aucune_mp_chargeable")
                               if o.id.endswith("c1") else o for o in result.outcomes),
                phases=tuple(replace(
                    p, fleets=tuple(replace(f, cargo_mp=f.cargo_mp - delta) if f.id == fm.id else f for f in p.fleets),
                    worlds=tuple(replace(w, mp=w.mp + delta) if w.id == home.id else w for w in p.worlds))
                    if n >= index else p for n, p in enumerate(result.phases)))

        self.assertNotEqual(loaded(2).outcomes, result.outcomes)
        self.refused(verdict, {"chargement_reduit": loaded(2), "chargement_efface": loaded(0)})

    def test_issue_d_un_pillage_rejouee(self):
        # B-2 : même contrôle aux pillages (poids 16) : `_apply_world_plunder` est rejoué, l'issue ne se lit plus du
        # résultat. Un pillage refusé (monde d'autrui, R02 § VI.2 p. 27) dont le motif de refus est changé.
        b = self.bench
        home = next(w for w in b.state0.worlds if w.owner == self.P)
        foreign = next(w for w in b.state0.worlds if w.owner == self.E)
        result, verdict = b.cycle(b.scene({}), {self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id),
                                                         Order("p2", self.P, Action.PLUNDER_WORLD, foreign.id)]})
        self.assertIsNone(verdict(result))
        issues = {o.id[-2:]: (o.applied, o.reason) for o in result.outcomes}
        self.assertEqual(issues, {"p1": (True, None), "p2": (False, "pillage_monde_non_possede")})
        second = next(o.id for o in result.outcomes if o.id.endswith("p2"))
        self.refused(verdict, {"motif_de_refus_change": replace(result, outcomes=tuple(
            replace(o, reason="pillage_monde_en_recuperation") if o.id == second else o for o in result.outcomes))})
        # Contrôle direct : le résultat réel passe, une issue retirée ou un pillage doublé ne passent pas.
        frozen = [Order(o.id, self.P, Action.PLUNDER_WORLD, home.id if o.applied else foreign.id)
                  for o in result.outcomes]
        labels = [p.phase for p in result.phases]
        players = {p.id: p for p in result.players}
        initial = replace(b.state0, turn=result.turn)
        check = _checkpoint._valid_complete_cargo_flows
        self.assertTrue(check(initial, frozen, result, labels, players))
        self.assertFalse(check(initial, frozen, replace(result, outcomes=tuple(
            o for o in result.outcomes if o.id != second)), labels, players))
        plunder = next(e for e in result.events if e.kind == "pillage_monde")
        self.assertFalse(check(initial, frozen, replace(result, events=result.events + (plunder,)), labels, players))

    def test_trace_de_bombe_scindee(self):
        # NBL-D315 : une trace du barème par destruction publiée des robots ou de la bombe, et non leur seule somme.
        fleet, world, result, verdict = self.bombing(self.E)
        events = list(result.events)
        at = next(i for i, e in enumerate(events) if e.kind == "bareme:bombe:populations" and e.amount > 1)
        half = events[at].amount // 2
        split = events[:at] + [replace(events[at], amount=events[at].amount - half),
                               replace(events[at], amount=half)] + events[at + 1:]
        fake, changed = rebareme(result, split)
        self.assertFalse(changed)  # Mêmes motifs : seule la représentation change.
        self.refused(verdict, {"trace_scindee": fake})

    def test_monde_touche_par_un_ordre_anodin(self):
        # B-3 (NBL-D316) : reproduction `b2e.py` ; « P » ou un nom ne touchent ni la population ni les industries.
        from nebula.coloniser import WorldNameOrder
        b = self.bench
        fe = b.fleet(self.E)
        home = next(w for w in b.state0.worlds if w.id == fe.world)
        self.assertEqual(home.owner, self.E)
        for name, lot in (("paix", [Order("p1", self.E, Action.SET_PEACE, fe.id)]),
                          ("nom", [WorldNameOrder("n1", self.E, Action.NAME_WORLD, home.id, name="Terra")]),
                          ("industrie", [Order("i1", self.E, Action.BUILD_INDUSTRY, home.id, None, 1)])):
            result, verdict = b.cycle(b.scene({}), {self.E: lot})
            self.assertIsNone(verdict(result), name)
            built = name == "industrie"
            if built:
                self.assertEqual(next(w for w in result.final.worlds if w.id == home.id).industries,
                                 home.industries + 1)
            forgeries = {}
            for k in (1, 5, 14, len(result.phases) - 2):
                phases = tuple(replace(p, worlds=tuple(
                    replace(w, industries=w.industries + 1) if w.id == home.id else w for w in p.worlds))
                    if n >= k else p for n, p in enumerate(result.phases))
                if built and result.phases[k].phase == "1":
                    continue  # Avant sa construction, une industrie de plus reste sous la borne du lot.
                forgeries[f"industries+1_depuis_{k}"] = bumped(replace(result, phases=phases), self.E,
                                                               "industries", 1)
            self.refused(verdict, forgeries)

    def test_mondes_touches_par_effet(self):
        # B-3 (NBL-D316) : liste des actions par leur effet sur la population et les industries d'un monde.
        from types import SimpleNamespace
        from nebula.coloniser import RouteOrder, WorldNameOrder
        fleet = SimpleNamespace(id="F", world="A")
        initial = SimpleNamespace(fleets=(fleet,))
        result = SimpleNamespace(phases=(SimpleNamespace(fleets=(fleet,)),
                                         SimpleNamespace(fleets=(SimpleNamespace(id="F", world="Z"),))))

        def touched(*orders):
            peopled, built, razed = _checkpoint._complete_touched_worlds(initial, orders, result)
            return peopled, dict(built), razed

        quiet = (Order("o1", "J0", Action.SET_PEACE, "F"), Order("o2", "J0", Action.SET_WAR, "F"),
                 WorldNameOrder("o3", "J0", Action.NAME_WORLD, "A", name="Terra"),
                 Order("o4", "J0", Action.DECLARE_ENEMY, "J0", "J1"), Order("o5", "J0", Action.DECLARE_JIHAD, "J0", "J1"),
                 Order("o6", "J0", Action.PROBE_VC, "F", "B"), Order("o7", "J0", Action.MOVE, "F", "B"),
                 RouteOrder("o8", "J0", Action.ROUTE, "F", "C", path=("B", "C")),
                 Order("o9", "J0", Action.FIRE, "F", "G"), Order("o10", "J0", Action.FIRE_PROTECTIONS, "F"),
                 Order("o11", "J0", Action.UNLOAD_MP, "F", None, 2), Order("o12", "J0", Action.LOAD_MP, "F", None, 2),
                 Order("o13", "J0", Action.BUILD_VC, "A", "F", 2), Order("o14", "J0", Action.RAISE_POPULATION_CAP, "A", None, 2),
                 Order("o15", "J0", Action.MEVA, "F", "CM", 1), Order("o16", "J0", Action.GIFT_FLEET, "F", "J1"),
                 Order("o17", "J0", Action.RESEARCH_ATT, "A", None, 1), Order("o18", "J0", Action.BUILD_BOMB, "F"),
                 Order("o19", "J0", Action.TRANSFER_VC_TO_VP, "F", None, 1), Order("o20", "J0", Action.UNLOAD_PC, "F", None, 1))
        self.assertEqual(touched(*quiet), (set(), {}, set()))
        # Population : monde sujet, mondes de départ et d'arrivée, orbite de la flotte (ouverture et cadres).
        # NBL-D327 : le pillage ne « touche » plus le monde ; sa perte rejouée est retirée à partir du cadre « 16 ».
        self.assertEqual(touched(Order("a", "J0", Action.PLUNDER_WORLD, "A")), (set(), {}, set()))
        self.assertEqual(touched(Order("a", "J0", Action.BUILD_ROBOTS, "A", None, 2)), ({"A"}, {}, set()))
        self.assertEqual(touched(Order("a", "J0", Action.ROBOTS_TO_VC, "A", "F", 2)), ({"A"}, {}, set()))
        for action in (Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS, Action.EMIGRATE_ROBOTS):
            self.assertEqual(touched(Order("a", "J0", action, "A", "B", 2)), ({"A", "B"}, {}, set()))
        for action in (Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS,
                       Action.UNLOAD_ROBOTS, Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS,
                       Action.LOAD_ROBOTS, Action.FIRE_POPULATIONS, Action.ROBOT_ATTACK):
            self.assertEqual(touched(Order("a", "J0", action, "F", None, 2)), ({"A", "Z"}, {}, set()), action)
        # Industries : construites au plus (borne haute), détruites par un tir ou une bombe depuis l'orbite.
        self.assertEqual(touched(Order("a", "J0", Action.BUILD_INDUSTRY, "A", None, 3),
                                 Order("b", "J0", Action.CONVERT_VI_TO_INDUSTRY, "A", None, 2)), (set(), {"A": 5}, set()))
        self.assertEqual(touched(Order("a", "J0", Action.ROBOTS_TO_INDUSTRY, "A", None, 24)), ({"A"}, {"A": 2}, set()))
        self.assertEqual(touched(Order("a", "J0", Action.FIRE_INDUSTRIES, "F")), (set(), {}, {"A", "Z"}))
        self.assertEqual(touched(Order("a", "J0", Action.DROP_BOMB, "F")), ({"A", "Z"}, {}, {"A", "Z"}))

    def test_autres_profils_inchanges(self):
        from types import SimpleNamespace
        fake = SimpleNamespace(profile=EXPLORER_MEVA_MINES_PROFILE)
        self.assertTrue(_checkpoint._valid_complete_replays(fake, (), None))
        # m1 : aucune trace du barème hors de `complet/1` (le moteur n'en écrit que dans ce profil).
        quiet = SimpleNamespace(events=(Event("14", "tir_flotte", "F1", "J0", "F2"),))
        traced = SimpleNamespace(events=(Event("14", "bareme:tir:vaisseaux", "W", "J0", "J1", 2),))
        self.assertTrue(_checkpoint._valid_complete_destructions(fake, (), quiet))
        self.assertFalse(_checkpoint._valid_complete_destructions(fake, (), traced))

    def test_scenes_reelles_reprises(self):
        # Témoin d'ensemble : aucune reprise des scènes de cette classe n'a été refusée (`Game.advance`).
        self.assertEqual([k for k in M.RESTORE if k.startswith("REPRISE_")], [], dict(M.RESTORE))


def with_converts(state, reports, world, faith, count):
    """Instantané où `world` porte `count` convertis de `faith`, et rapports frais qui les publient."""
    from dataclasses import fields as dataclass_fields
    from nebula.coloniser import Converts
    from nebula.knowledge import _CONVERTED_VARIANTS, MevaWorldDetails, WorldDetails
    state = replace(state, converts=tuple(sorted((state.converts or ()) + (Converts(world, faith, count),),
                                                 key=lambda c: c.world)))

    actual = next(w for w in state.worlds if w.id == world)

    def published(w):
        if w.id != world or isinstance(w, BlackHoleIntel) or w.details is None:
            return w
        d = w.details
        if type(d) is MevaWorldDetails:
            # NBL-D278 : dans `complet/1`, l'indicateur E est omis sur un monde à convertis.
            d = WorldDetails(**{f.name: getattr(d, f.name) for f in dataclass_fields(WorldDetails)})
        d = replace(d, population=actual.population, cap=actual.cap)
        return replace(w, details=_CONVERTED_VARIANTS[type(d)](
            **{f.name: getattr(d, f.name) for f in dataclass_fields(d)}, converts=count, faith=faith))

    reports = tuple(replace(r, knowledge=replace(r.knowledge, worlds=tuple(
        published(w) for w in r.knowledge.worlds))) for r in reports)
    return state, reports


class PlunderReviewTests(unittest.TestCase):
    """NBL-D319 à NBL-D321 : pillage d'un monde possédé dans `complet/1` (R02 § V.2 pp. 22–23, § VI.2.1 pp. 27–28,
    § VII.1.4 p. 39). Les trois défauts trouvés par `--pillages` (§ 5.8.10) et leurs cas voisins ; chaque tour joué
    est repris (`reprise_ok`), sans faux refus."""

    @classmethod
    def setUpClass(cls):
        cls.bench = b = Bench()
        cls.R, cls.E, cls.P, cls.Mi, cls.A, cls.X, cls.Ma = (b.player(r) for r in (
            "robotron", "empereur", "pirate", "missionnaire", "antiquaire", "explorateur", "marchand"))
        cls.saved = M.RESTORE
        M.RESTORE = Counter()

    @classmethod
    def tearDownClass(cls):
        M.RESTORE = cls.saved
        M.RESTORE_SAMPLES.clear()

    def home(self, player):
        return next(w for w in self.bench.state0.worlds if w.owner == player and w.id not in self.bench.state0.robots)

    def game(self, worlds=(), converts=(), **fields):
        """Partie ouverte sur le départ du banc, avec des mondes remplacés et des convertis publiés."""
        b = self.bench
        changed = {w.id: w for w in worlds}
        state = replace(b.state0, worlds=tuple(changed.get(w.id, w) for w in b.state0.worlds), **fields)
        reports = b.reports
        for world, faith, count in converts:
            state, reports = with_converts(state, reports, world, faith, count)
        _check_snapshot(state)
        return M.Game(state, reports, b.bindings)

    def turn(self, g, lots, seed=5):
        """Dépôt réel (gardes comprises, sauf sous `unguarded`), tour joué, reprise ; rend le résultat."""
        for player, orders in lots.items():
            ok, errs = g.submit(player, tuple(orders))
            self.assertTrue(ok, errs)
        before = M.RESTORE["reprise_ok"]
        err, info = g.advance(seed)
        self.assertIsNone(err)
        self.assertTrue(info[0])  # Rejeu identique.
        self.assertEqual(M.RESTORE["reprise_ok"], before + 1)
        self.assertEqual(set(M.RESTORE), {"reprise_ok"})
        self.assertEqual(M.oracle_points(replace(g.state, turn=info[1].turn), info[1]), {})
        # Oracle des pillages (NBL-D322), joué par `advance` : points, perte et convertis.
        self.assertFalse([k for k in M.ORACLE if "ECART" in k and "PILLAGE" in k.upper()])
        return info[1]

    def motives(self, result, player):
        return dict(next(s for s in result.scores if s.player == player).motives)

    def world(self, g, ident):
        return next(w for w in g.state.worlds if w.id == ident)

    # ----------------------------------------------------------------- défaut 3 : bombe et pillage (NBL-D319)

    def test_monde_pille_puis_bombe(self):
        # Défaut 3 : ouverture du tour suivant refusée, `bombes_publiees_differentes_de_l_instantane` (le monde
        # gardait son historique `Pi`, publié à la place de la marque `M#`). R02 § VII.1.4 p. 39 : « Un monde bombé
        # est considéré comme vierge de pillage. »
        from nebula.coloniser import PlunderedWorld
        from nebula.knowledge import BombedWorldIntel, PlunderedWorldIntel
        b = self.bench
        fleet, home = b.fleet(self.E), self.home(self.A)
        g = b.scene({fleet.id: (home.id, {"vc": 40, "peaceful": True})})
        with unguarded():
            first = self.turn(g, {self.E: [Order("c1", self.E, Action.BUILD_BOMB, fleet.id)],
                                  self.A: [Order("p1", self.A, Action.PLUNDER_WORLD, home.id)]})
        self.assertEqual(self.motives(first, self.A).get("pillages"), -40)
        self.assertIsInstance(self.world(g, home.id), PlunderedWorld)
        self.assertIsInstance(next(w for w in g.report(self.A).knowledge.worlds if w.id == home.id),
                              PlunderedWorldIntel)
        with unguarded():
            self.turn(g, {self.E: [Order("b1", self.E, Action.DROP_BOMB, fleet.id)]})
        bombed = self.world(g, home.id)
        self.assertEqual((type(bombed), bombed.owner, bombed.population, bombed.cap), (World, None, 0, 0))
        self.assertEqual(g.state.bombs.worlds, (home.id,))
        seen = next(w for w in g.report(self.E).knowledge.worlds if w.id == home.id)
        self.assertEqual(type(seen), BombedWorldIntel)
        # La partie continue : trois tours sans ordre, puis le tour suivant s'ouvre et se reprend.
        self.assertIsNone(M.chain(g.state, (), 9, g.current_binding(), 3))
        self.turn(g, {})

    def test_monde_bombe_puis_pille(self):
        # « Vierge de pillage » : le monde bombé, repeuplé, se pille de nouveau au premier rang ; la marque `M#` et
        # le décompte `Pi` sont publiés ensemble.
        from nebula.coloniser import BombLedger, PlunderedWorld
        from nebula.knowledge import BombedWorldIntel, PlunderedBombedWorldIntel, PlunderedWorldIntel
        b = self.bench
        home = replace(self.home(self.P), cap=0, population=9, industries=0, vp=0, vi=0, mp=0)
        reports = tuple(replace(r, knowledge=replace(r.knowledge, worlds=tuple(
            BombedWorldIntel(w.id, w.seen_turn, w.links, w.coordinates, w.details)
            if w.id == home.id and w.details is not None else w for w in r.knowledge.worlds))) for r in b.reports)
        state = replace(b.state0, worlds=tuple(home if w.id == home.id else w for w in b.state0.worlds),
                        bombs=BombLedger((), (home.id,)))
        _check_snapshot(state)
        g = M.Game(state, reports, b.bindings)
        result = self.turn(g, {self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)]})
        self.assertEqual(self.motives(result, self.P).get("pillages"), 80)
        after = self.world(g, home.id)
        self.assertIsInstance(after, PlunderedWorld)
        self.assertEqual((after.plunder_count, after.plunder_countdown), (1, 4))
        seen = next(w for w in g.report(self.P).knowledge.worlds if w.id == home.id)
        self.assertEqual(type(seen), PlunderedBombedWorldIntel)
        self.assertIsInstance(seen, BombedWorldIntel)
        self.assertIsInstance(seen, PlunderedWorldIntel)
        self.assertEqual((seen.plunder_count, seen.plunder_countdown), (1, 4))
        self.turn(g, {})

    def test_reprise_refuse_un_monde_bombe_reste_pille(self):
        # Contrefaçon : le monde bombé garde son historique de pillage dans les cadres du résultat.
        from nebula.coloniser import PlunderedWorld
        b = self.bench
        fleet, home = b.fleet(self.E), self.home(self.A)
        g = b.scene({fleet.id: (home.id, {"vc": 40, "peaceful": True})})
        with unguarded():
            self.turn(g, {self.E: [Order("c1", self.E, Action.BUILD_BOMB, fleet.id)],
                          self.A: [Order("p1", self.A, Action.PLUNDER_WORLD, home.id)]})
        result, verdict = b.cycle(g, {self.E: [Order("b1", self.E, Action.DROP_BOMB, fleet.id)]})
        self.assertIsNone(verdict(result))
        labels = [p.phase for p in result.phases]

        def kept(frame):
            return replace(frame, worlds=tuple(
                PlunderedWorld(**{k: getattr(w, k) for k in World.__dataclass_fields__}, plunder_count=1,
                               plunder_countdown=4) if w.id == home.id else w for w in frame.worlds))

        fake = replace(result, phases=tuple(
            kept(p) if i >= labels.index("14") else p for i, p in enumerate(result.phases)))
        self.assertIsNotNone(verdict(fake))

    # ----------------------------------------------------------------- défaut 1 : avance minière (NBL-D321)

    def test_explorateur_pille_son_monde_dont_l_avance_attend(self):
        # Défaut 1 : lot accepté, puis levée seule `avance_miniere_meva_hors_tranche`. D17 : le pillage bloque
        # l'extraction, pas le compteur ; la mine s'ouvre sur le monde pillé, sans extraire pendant la récupération.
        from nebula.coloniser import PlunderedMiningWorld, PlunderedWorld
        home = self.home(self.X)
        self.assertEqual(home.mining_capacity, 0)
        for advance in (3, 6):
            g = self.game(exploration=replace(self.bench.state0.exploration, mining=((home.id, self.X, advance),)))
            lot = (Order("p1", self.X, Action.PLUNDER_WORLD, home.id),)
            self.assertIsNone(M.chain(g.state, lot, 7, g.current_binding(), 8))
            result = self.turn(g, {self.X: lot})
            self.assertEqual(self.motives(result, self.X).get("pillages"), -40)
            after = self.world(g, home.id)
            self.assertEqual(after.population, home.population - (home.population + 1) // 3)
            if advance == 6:
                # 6 + 1 = 7 : la mine s'ouvre ce tour, capacité 1, rien n'est extrait (monde pillé au tour même).
                self.assertEqual((type(after), after.mining_capacity, after.mp, after.plunder_countdown),
                                 (PlunderedMiningWorld, 1, home.mp, 4))
            else:
                self.assertEqual(type(after), PlunderedWorld)
                self.assertEqual(M.pending_mines(g.state), {home.id: advance + 1})
            for _ in range(4):
                self.turn(g, {})
            final = self.world(g, home.id)
            self.assertEqual((type(final), final.mining_capacity, final.plunder_countdown),
                             (PlunderedMiningWorld, 1, 0))
            if advance == 6:
                # Délais 4, 3, 2 : rien ; au délai 1 (quatrième tour après le pillage) la mine produit de nouveau.
                self.assertEqual(final.mp - home.mp, 1)
        # Hors de `complet/1`, la levée de la chaîne de l'Explorateur reste en place (aucun pillage n'y existe).
        import inspect
        from nebula import coloniser
        self.assertIn("if complete_supported(state.profile) else (World, MiningWorld)",
                      inspect.getsource(coloniser.resolve_turn))

    def test_mine_pillee(self):
        # Cas voisin : mine possédée pillée (D17) : rien n'est extrait tant que le délai dépasse 1.
        from nebula.coloniser import MiningWorld, PlunderedMiningWorld
        home = self.home(self.E)
        mine = MiningWorld(**{k: getattr(home, k) for k in World.__dataclass_fields__ if k != "mining_capacity"},
                           mining_capacity=3, possession_turns=2)
        g = self.game((mine,))
        result = self.turn(g, {self.E: [Order("p1", self.E, Action.PLUNDER_WORLD, home.id)]})
        after = self.world(g, home.id)
        self.assertEqual((type(after), after.mp, after.plunder_countdown), (PlunderedMiningWorld, home.mp, 4))
        self.assertFalse(any(e.kind == "extraction_mp" and e.subject == home.id for e in result.events))
        self.assertEqual(self.motives(result, self.E).get("pillages"), -40)
        self.assertEqual(self.motives(result, self.E)["capacite_miniere"], 0)

    def test_monde_a_tresor_pille(self):
        # Cas voisin : le pillage ne touche ni le trésor ni son support (R02 § III.6 p. 12).
        state, reports, bindings = M.make_start(random.Random(12), 12, M.CLASSES, "petit", None, "mondes")
        holders = {t.holder for t in state.treasures if t.location.value == "monde"}
        owned = [w for w in state.worlds if w.owner and w.id in holders]
        self.assertTrue(owned)
        g = M.Game(state, reports, bindings)
        for w in owned:
            lot = (Order("p1", w.owner, Action.PLUNDER_WORLD, w.id),)
            self.assertTrue(g.submit(w.owner, lot)[0])
            self.assertIsNone(M.chain(g.state, lot, 7, g.current_binding(), 3))
        result = self.turn(g, {})  # Lots déposés ci-dessus : tous les pillages du tour.
        self.assertEqual(sorted(e.subject for e in result.events if e.kind == "pillage_monde"),
                         sorted(w.id for w in owned))
        self.assertEqual(result.treasures, state.treasures)
        self.assertEqual(M.oracle_treasures(replace(state, turn=result.turn), result), {})

    # ----------------------------------------------------------------- défaut 2 : convertis et robots (NBL-D320)

    def plundered(self, owner, converts, population=30):
        home = replace(self.home(owner), population=population, cap=60)
        g = self.game((home,), ((home.id, self.Mi, converts),))
        result = self.turn(g, {owner: [Order("p1", owner, Action.PLUNDER_WORLD, home.id)]})
        labels = [p.phase for p in result.phases]
        at_16 = next(w for w in result.phases[labels.index("16") - 1].worlds if w.id == home.id)
        gained = sum(e.amount for e in result.events if e.kind == "conversion" and e.subject == home.id)
        left = {c.world: c.count for c in g.state.converts}.get(home.id, 0)
        return g, home, result, at_16, converts + gained, left

    def shared(self, lost, population, converts):
        """Convertis perdus : `lost × C / P` au plus proche, la demi-unité aux non-convertis (NBL-D53)."""
        whole, rest = divmod(lost * converts, population)
        return whole + (2 * rest > population)

    def test_regle_pure_du_prorata(self):
        # R02 § VI.2.1 p. 27 : « la disparition des populations se fait au prorata du rapport entre les convertis et
        # les non-convertis ». `_apply_world_plunder` avec le registre : (population, convertis) → convertis restants.
        from nebula import coloniser as C
        b = self.bench
        home = self.home(self.P)
        players = {p.id: p for p in b.state0.players}
        order = Order("p1", self.P, Action.PLUNDER_WORLD, home.id)
        for population, converts, left in ((30, 15, 10), (30, 12, 8), (30, 30, 20), (30, 1, 1), (2, 1, 1),
                                           (3, 2, 1), (6, 5, 3), (11, 9, 6), (1, 1, 1)):
            worlds = {home.id: replace(home, population=population)}
            registry, events = {home.id: (self.Mi, converts)}, []
            C._apply_world_plunder(b.state0, worlds, (order,), players, events, lambda *a: None, converts=registry,
                                   robotized=frozenset())
            lost = events[0].amount
            self.assertEqual(lost, min(population - 1, (population + 1) // 3))
            self.assertEqual(registry.get(home.id, (None, 0))[1], left, (population, converts))
            self.assertEqual(left, converts - self.shared(lost, population, converts))
            self.assertEqual(worlds[home.id].population, population - lost)
        # Robots épargnés ; sans les paramètres facultatifs, le pillage des autres profils est inchangé.
        worlds, events = {home.id: replace(home, population=30)}, []
        C._apply_world_plunder(b.state0, worlds, (order,), players, events, lambda *a: None,
                               robotized=frozenset((home.id,)))
        self.assertEqual((events[0].amount, worlds[home.id].population, worlds[home.id].plunder_countdown),
                         (0, 30, 4))
        worlds, events = {home.id: replace(home, population=30)}, []
        C._apply_world_plunder(b.state0, worlds, (order,), players, events, lambda *a: None)
        self.assertEqual((events[0].amount, worlds[home.id].population), (10, 20))

    def test_missionnaire_pille_son_monde_a_convertis(self):
        # Défaut 2 : lot accepté, puis levée seule `convertis_au_dela_de_la_population` (la perte ne touchait que la
        # population). R02 § VI.2.1 p. 27 : prorata N / C ; arrondi de NBL-D53.
        g, home, result, at_16, held, left = self.plundered(self.Mi, 25)
        self.assertEqual(at_16.population, 30)
        self.assertGreater(held, 20)  # Sans le prorata : plus de convertis que d'habitants après la perte de 10.
        lost = next(e.amount for e in result.events if e.kind == "pillage_monde")
        self.assertEqual(lost, 10)
        self.assertEqual(left, held - self.shared(lost, 30, held))
        self.assertEqual(self.world(g, home.id).population, 20)
        self.assertEqual(self.motives(result, self.Mi).get("pillages"), -40)
        self.assertIsNone(M.chain(g.state, (), 9, g.current_binding(), 3))

    def test_pirate_pille_un_monde_a_convertis(self):
        # Cas voisin : les points du Pirate sont dus (PC23) ; le pillage n'est pas une destruction (PC6).
        g, home, result, at_16, held, left = self.plundered(self.P, 15)
        self.assertEqual((left, self.world(g, home.id).population), (held - self.shared(10, 30, held), 20))
        self.assertEqual(self.world(g, home.id).owner, self.P)
        self.assertEqual(self.motives(result, self.P).get("pillages"), 80)
        self.assertNotIn("populations_detruites", self.motives(result, self.P))
        seen = next(w for w in g.report(self.P).knowledge.worlds if w.id == home.id)
        self.assertEqual((seen.details.converts, seen.details.faith), (left, self.Mi))

    def test_pilleur_declare_par_le_missionnaire_qui_prend_le_monde(self):
        # R02 § VI.2.1 p. 28, NOTE : le monde du Pirate, entièrement converti au tour, passe au Missionnaire avant le
        # pillage ; « Si le missionnaire déclare le pirate pilleur, le pillage aura quand même lieu. »
        b = self.bench
        home = replace(self.home(self.P), population=30, cap=60)
        fleet = b.fleet(self.Mi)
        state = replace(b.state0, worlds=tuple(home if w.id == home.id else w for w in b.state0.worlds),
                        fleets=tuple(replace(f, world=home.id, vc=40, peaceful=True) if f.id == fleet.id else f
                                     for f in b.state0.fleets))
        state, reports = with_converts(state, b.reports, home.id, self.Mi, 20)
        _check_snapshot(state)
        g = M.Game(state, reports, b.bindings)
        self.turn(g, {}, seed=4)  # Les deux joueurs se rencontrent ; le monde n'est pas encore entièrement converti.
        self.assertEqual(self.world(g, home.id).owner, self.P)
        with unguarded():
            result = self.turn(g, {
                self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)],
                self.Mi: [Order("d1", self.Mi, Action.DECLARE_PLUNDERER, self.Mi, self.P),
                          Order("w1", self.Mi, Action.SET_WAR, fleet.id)]})
        kinds = [e.kind for e in result.events if e.subject == home.id]
        self.assertEqual(kinds[-2:], ["capture_conversion", "pillage_monde"])
        after = self.world(g, home.id)
        lost = next(e.amount for e in result.events if e.kind == "pillage_monde")
        # Monde entièrement converti : toute la perte est faite de convertis, il reste entièrement converti.
        self.assertEqual((after.owner, {c.world: c.count for c in g.state.converts}[home.id]),
                         (self.Mi, after.population))
        self.assertEqual(lost, (after.population + lost + 1) // 3)
        self.assertEqual(self.motives(result, self.P).get("pillages"), 80)

    def test_monde_rendu_entierement_converti_par_le_pillage(self):
        # R02 § VI.2.1 p. 27 : « A la fin du tour, ce monde, bien qu'entièrement converti, n'appartiendra pas au
        # missionnaire propriétaire des convertis. » Seul cas avec l'arrondi de NBL-D53 : 1 N et 1 C.
        g, home, result, at_16, held, left = self.plundered(self.E, 1, population=2)
        after = self.world(g, home.id)
        self.assertEqual((held, left, after.population, after.owner, after.plunder_countdown),
                         (1, 1, 1, self.E, 4))
        self.assertFalse(any(e.kind == "capture_conversion" for e in result.events))
        # Hors du pillage du tour, l'invariant de M2 reste entier.
        from nebula.coloniser import Converts, InvalidTurn, check_converts
        players = {p.id: p for p in g.state.players}
        worlds = {w.id: w for w in g.state.worlds}
        entry = (Converts(home.id, self.Mi, 1),)
        self.assertEqual(check_converts(entry, players, worlds, plunder_exception=True), {home.id: (self.Mi, 1)})
        with self.assertRaises(InvalidTurn):
            check_converts(entry, players, worlds)
        with self.assertRaises(InvalidTurn):
            check_converts(entry, players, {**worlds, home.id: replace(after, plunder_countdown=3)},
                           plunder_exception=True)
        # Au tour suivant, l'étape de capture le donne à sa Foi.
        following = self.turn(g, {})
        self.assertTrue(any(e.kind == "capture_conversion" and e.subject == home.id and e.player == self.Mi
                            for e in following.events))
        self.assertEqual(self.world(g, home.id).owner, self.Mi)
        self.turn(g, {})

    def test_reprise_refuse_des_convertis_epargnes_par_le_pillage(self):
        # Contrefaçon : le registre final garde les convertis que le prorata retire.
        from nebula.coloniser import Converts
        b = self.bench
        home = replace(self.home(self.P), population=30, cap=60)
        g = self.game((home,), ((home.id, self.Mi, 15),))
        result, verdict = b.cycle(g, {self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)]})
        self.assertIsNone(verdict(result))
        real = {c.world: c.count for c in result.converts}[home.id]
        for count in (real - 1, real + 1, real + 5):
            fake = replace(result, converts=tuple(
                Converts(c.world, c.faith, count) if c.world == home.id else c for c in result.converts))
            self.assertIsNotNone(verdict(fake), count)

    def test_robotron_pille_son_monde_robotise(self):
        # Cas voisin, R02 § VI.2.1 p. 27 : « Les robots ne comptent pas comme des populations dans ce cas et ne
        # disparaissent donc pas suite à un pillage. » Le monde est pillé (rang, délai, −40) sans perte.
        from nebula.coloniser import PlunderedWorld
        b = self.bench
        site = next(w for w in b.state0.worlds if w.id in b.state0.robots and w.population > 3)
        owner = site.owner
        g = self.game()
        self.turn(g, {})  # Le rapport du tour publie le monde robotisé à son propriétaire.
        site = self.world(g, site.id)
        lot = (Order("p1", owner, Action.PLUNDER_WORLD, site.id),)
        self.assertIsNone(M.chain(g.state, lot, 7, g.current_binding(), 3))
        result = self.turn(g, {owner: lot})
        after = self.world(g, site.id)
        self.assertIsInstance(after, PlunderedWorld)
        self.assertEqual((after.population, after.plunder_count, after.plunder_countdown), (site.population, 1, 4))
        self.assertIn(site.id, g.state.robots)
        self.assertEqual([e.amount for e in result.events if e.kind == "pillage_monde"], [0])
        self.assertEqual(self.motives(result, owner).get("pillages"), -40)
        # Contrefaçon : un tiers des robots retiré, comme sur un monde humain.
        site = next(w for w in b.state0.worlds if w.id == site.id)
        result, verdict = b.cycle(self.game(), {owner: lot})
        self.assertIsNone(verdict(result))
        lost = (site.population + 1) // 3
        labels = [p.phase for p in result.phases]
        fake = replace(
            result,
            events=tuple(replace(e, amount=lost) if e.kind == "pillage_monde" else e for e in result.events),
            phases=tuple(replace(p, worlds=tuple(
                replace(w, population=w.population - lost) if w.id == site.id else w for w in p.worlds))
                if i >= labels.index("16") else p for i, p in enumerate(result.phases)))
        self.assertIsNotNone(verdict(fake))

    def test_autres_profils_inchanges(self):
        # Paramètres nouveaux facultatifs : sans eux, pillage et bombe gardent leur résultat.
        from nebula import coloniser as C
        world = C.PlunderedWorld("1", (), (0, 0), "a", 9, 20, 0, 0, 0, 0, plunder_count=1, plunder_countdown=0)
        self.assertIs(C._unplundered(World("1", (), (0, 0), "a", 9, 20, 0, 0, 0, 0)).__class__, World)
        self.assertEqual(type(C._unplundered(world)), World)
        self.assertEqual(C._plunder_exception(EXPLORER_MEVA_MINES_PROFILE), {})
        self.assertEqual(C._plunder_exception(COMPLETE_PROFILE), {"plunder_exception": True})
        import inspect
        for function, names in ((C._apply_world_plunder, ("converts", "robotized")), (C._resolve_bombs, ("virgin",)),
                                (C.check_converts, ("plunder_exception",))):
            parameters = inspect.signature(function).parameters
            for name in names:
                self.assertIsNot(parameters[name].default, inspect.Parameter.empty)


class AnchorReviewTests(unittest.TestCase):
    """NBL-D324 à NBL-D328 (troisième revue de S1) : historique de pillage, stock de MP et cargaison de MP ancrés à
    l'instantané et suivis de cadre en cadre. Scènes du réviseur (`vb.py`, `vc.py`) ; le résultat réel de chaque scène
    est repris, chaque contrefaçon est refusée à la reprise."""

    @classmethod
    def setUpClass(cls):
        cls.bench = b = Bench()
        cls.R, cls.E, cls.P, cls.Mi, cls.A, cls.X, cls.Ma = (b.player(r) for r in (
            "robotron", "empereur", "pirate", "missionnaire", "antiquaire", "explorateur", "marchand"))
        cls.saved = M.RESTORE
        M.RESTORE = Counter()

    @classmethod
    def tearDownClass(cls):
        M.RESTORE = cls.saved
        M.RESTORE_SAMPLES.clear()

    def home(self, player):
        return next(w for w in self.bench.state0.worlds if w.owner == player and w.id not in self.bench.state0.robots)

    @staticmethod
    def pillaged(w, count, countdown):
        from nebula.coloniser import PlunderedWorld
        return PlunderedWorld(**{k: getattr(w, k) for k in World.__dataclass_fields__}, plunder_count=count,
                              plunder_countdown=countdown)

    @staticmethod
    def plain(w):
        return World(**{k: getattr(w, k) for k in World.__dataclass_fields__})

    @staticmethod
    def index(result, label):
        return [p.phase for p in result.phases].index(label)

    @staticmethod
    def reframe(result, start, worlds=None, fleets=None, stop=None):
        """Cadres d'indice `start` à `stop` exclu (jusqu'au dernier sans `stop`) : mondes et flottes transformés."""
        return replace(result, phases=tuple(
            replace(p, worlds=tuple(worlds(w) for w in p.worlds) if worlds else p.worlds,
                    fleets=tuple(fleets(f) for f in p.fleets) if fleets else p.fleets)
            if n >= start and (stop is None or n < stop) else p for n, p in enumerate(result.phases)))

    @staticmethod
    def on(ident, change):
        return lambda item: change(item) if item.id == ident else item

    def checked(self, real, verdict, forgeries):
        self.assertIsNone(verdict(real))  # Le résultat réel est repris : aucun faux refus.
        self.assertTrue(forgeries)
        self.assertTrue(all(fake != real for fake in forgeries.values()))
        self.assertEqual({name: verdict(fake) for name, fake in forgeries.items()},
                         dict.fromkeys(forgeries, "reprise"))

    def with_points(self, result, player, points):
        score = next(s for s in result.scores if s.player == player)
        motives = tuple(m for m in score.motives if m[0] != "pillages") + ((("pillages", points),) if points else ())
        return rescored(result, {player: motives})

    # ----------------------------------------------------------------- B1 : monde bombé (NBL-D324)

    def bombed(self, extra=None):
        b = self.bench
        fleet, home = b.fleet(self.E), self.pillaged(self.home(self.A), 2, 3)
        g = b.scene({fleet.id: (home.id, {"vc": 40, "peaceful": True})}, worlds=(home,))
        with unguarded():
            ok, errs = g.submit(self.E, (Order("c1", self.E, Action.BUILD_BOMB, fleet.id),))
            self.assertTrue(ok, errs)
            self.assertIsNone(g.advance(5)[0])
        lots = {self.E: [Order("b1", self.E, Action.DROP_BOMB, fleet.id)]}
        if extra:
            lots[self.A] = [Order("p1", self.A, extra, home.id)]
        return home, b.cycle(g, lots)

    def test_monde_bombe_sans_historique_apres_le_cadre_14(self):
        # Défaut B1 : `_valid_complete_bombs` ne regardait que le cadre « 14 » ; l'historique rétabli à partir d'un
        # cadre suivant était accepté, et le monde bombé repartait pillé au tour suivant.
        home, (real, verdict) = self.bombed()
        final = next(w for w in real.final.worlds if w.id == home.id)
        self.assertEqual((type(final), final.owner, final.population), (World, None, 0))
        forgeries = {}
        for label in ("14", "capture", "16", "piratage", "17", "mise_au_point"):
            for count, countdown in ((2, 2), (2, 1), (1, 4), (1, 0)):
                forgeries[f"historique ({count}, {countdown}) depuis le cadre {label}"] = self.reframe(
                    real, self.index(real, label), self.on(home.id, lambda w, c=count, d=countdown:
                                                           self.pillaged(w, c, d)))
        at = self.index(real, "17")
        forgeries["historique au cadre 17 seul"] = self.reframe(
            real, at, self.on(home.id, lambda w: self.pillaged(w, 2, 2)), stop=at + 1)
        self.checked(real, verdict, forgeries)

    def test_monde_bombe_et_pille_au_meme_tour(self):
        # Seule exception de la règle : un `pillage_monde` du tour donne le rang 1. Ici le pillage est refusé (le
        # monde bombé n'a plus de propriétaire) : aucun historique, et le résultat réel est repris.
        home, (real, verdict) = self.bombed(Action.PLUNDER_WORLD)
        self.assertFalse([e for e in real.events if e.kind == "pillage_monde"])
        self.assertEqual([(o.applied, o.reason) for o in real.outcomes if o.id.endswith("p1")],
                         [(False, "pillage_monde_non_possede")])
        self.checked(real, verdict, {"historique (1, 4) depuis le cadre 16 sans pillage appliqué": self.reframe(
            real, self.index(real, "16"), self.on(home.id, lambda w: self.pillaged(w, 1, 4)))})

    # ----------------------------------------------------------------- M1 : rang et délai `Pi` (NBL-D325)

    def test_rang_ancre_a_l_instantane(self):
        # Défaut M1 : le rang se lisait du cadre qui précède « 16 » ; effacer l'historique de ce cadre donnait le
        # premier rang (80 points au lieu de 30).
        b = self.bench
        home = self.pillaged(self.home(self.P), 3, 1)
        real, verdict = b.cycle(b.scene({}, worlds=(home,)),
                                {self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)]})
        self.assertEqual(dict(next(s for s in real.scores if s.player == self.P).motives).get("pillages"), 30)
        final = next(w for w in real.final.worlds if w.id == home.id)
        self.assertEqual((final.plunder_count, final.plunder_countdown), (4, 4))
        k = self.index(real, "16")
        first = self.on(home.id, lambda w: replace(w, plunder_count=1))
        forgeries = {
            f"historique effacé des cadres {start} à {k - 1}, rang 1, 80 points": self.with_points(self.reframe(
                self.reframe(real, start, self.on(home.id, self.plain), stop=k), k, first), self.P, 80)
            for start in (k - 1, k - 3, 2, 1, 0)}
        forgeries["historique ramené à (1, 1) avant 16, rang 2, 50 points"] = self.with_points(self.reframe(
            self.reframe(real, 0, first, stop=k), k, self.on(home.id, lambda w: replace(w, plunder_count=2))),
            self.P, 50)
        forgeries["cadre d'ouverture seul sans historique"] = self.reframe(
            real, 0, self.on(home.id, self.plain), stop=1)
        forgeries["rang 5 et 20 points"] = self.with_points(self.reframe(
            real, k, self.on(home.id, lambda w: replace(w, plunder_count=5))), self.P, 20)
        forgeries["délai 1 au lieu de 4 depuis le cadre 16"] = self.reframe(
            real, k, self.on(home.id, lambda w: replace(w, plunder_countdown=1)))
        last = len(real.phases) - 1
        for countdown in (0, 1, 3):
            forgeries[f"délai {countdown} au cadre final seul"] = self.reframe(
                real, last, self.on(home.id, lambda w, d=countdown: replace(w, plunder_countdown=d)))
        forgeries["historique effacé au cadre final"] = self.reframe(real, last, self.on(home.id, self.plain))
        self.checked(real, verdict, forgeries)

    def test_pillage_d_un_monde_en_recuperation(self):
        # Défaut M1 : le délai se lisait du cadre qui précède « 16 » ; ramené à 1, le pillage refusé en vrai
        # (`pillage_monde_en_recuperation`) passait pour appliqué, avec ses 50 points.
        from nebula.coloniser import ordinary_plunder_loss
        b = self.bench
        home = self.pillaged(self.home(self.P), 1, 3)
        real, verdict = b.cycle(b.scene({}, worlds=(home,)),
                                {self.P: [Order("p1", self.P, Action.PLUNDER_WORLD, home.id)]})
        self.assertEqual([(o.applied, o.reason) for o in real.outcomes], [(False, "pillage_monde_en_recuperation")])
        k, last, lost = self.index(real, "16"), len(real.phases) - 1, ordinary_plunder_loss(home.population)
        fake = self.reframe(real, 0, self.on(home.id, lambda w: replace(w, plunder_countdown=1)), stop=k)
        fake = self.reframe(fake, k, self.on(home.id, lambda w: replace(
            w, plunder_count=2, plunder_countdown=4, population=home.population - lost)), stop=last)
        fake = self.reframe(fake, last, self.on(home.id, lambda w: replace(
            w, plunder_count=2, plunder_countdown=4, population=home.population - lost,
            active=min(w.active, home.population - lost))))
        events = [e for e in fake.events if not (e.kind == "croissance" and e.subject == home.id)]
        at = next((i for i, e in enumerate(events) if e.phase in ("piratage", "17", "mise_au_point")), len(events))
        events.insert(at, Event("16", "pillage_monde", home.id, self.P, None, lost))
        fake = replace(fake, events=tuple(events),
                       outcomes=tuple(replace(o, applied=True, reason=None) for o in fake.outcomes),
                       draws=tuple(d for d in fake.draws if not (d.key[3] == "croissance" and d.key[4] == home.id)))
        self.checked(real, verdict, {"délai ramené à 1 avant 16, pillage appliqué, 50 points":
                                     self.with_points(fake, self.P, 50)})

    def test_delai_decremente_a_la_mise_au_point(self):
        # Sans aucun ordre : l'historique d'un monde pillé ne s'efface pas, son rang ne change pas, son délai baisse
        # de 1 au cadre final ; un monde jamais pillé ne reçoit pas d'historique.
        b = self.bench
        home, other = self.pillaged(self.home(self.P), 3, 3), self.home(self.A)
        ready = self.pillaged(self.home(self.E), 2, 0)
        real, verdict = b.cycle(b.scene({}, worlds=(home, ready)), {})
        finals = {w.id: w for w in real.final.worlds}
        self.assertEqual((finals[home.id].plunder_count, finals[home.id].plunder_countdown), (3, 2))
        self.assertEqual((finals[ready.id].plunder_count, finals[ready.id].plunder_countdown), (2, 0))  # Plancher.
        last = len(real.phases) - 1
        forgeries = {
            "historique effacé au cadre final, sans bombe": self.reframe(real, last, self.on(home.id, self.plain)),
            "historique effacé depuis le cadre 14, sans bombe": self.reframe(
                real, self.index(real, "14"), self.on(home.id, self.plain)),
            "historique effacé depuis le cadre 1": self.reframe(real, 1, self.on(home.id, self.plain)),
            "rang 3 devenu 1 au cadre final": self.reframe(
                real, last, self.on(home.id, lambda w: replace(w, plunder_count=1))),
            "monde jamais pillé dit pillé (1, 4) au cadre final": self.reframe(
                real, last, self.on(other.id, lambda w: self.pillaged(w, 1, 4))),
            "monde jamais pillé dit pillé (1, 0) depuis le cadre 16": self.reframe(
                real, self.index(real, "16"), self.on(other.id, lambda w: self.pillaged(w, 1, 0))),
            "délai décrémenté dès le cadre 17": self.reframe(
                real, self.index(real, "17"), self.on(home.id, lambda w: replace(w, plunder_countdown=2)), stop=last),
        }
        for countdown in (0, 1, 3, 4):
            forgeries[f"délai {countdown} au cadre final"] = self.reframe(
                real, last, self.on(home.id, lambda w, d=countdown: replace(w, plunder_countdown=d)))
        self.checked(real, verdict, forgeries)

    # ----------------------------------------------------------------- M3 : MP des mondes et des flottes (NBL-D326)

    def merchant(self, lot):
        b = self.bench
        home = replace(self.home(self.Ma), mp=30)
        first, second = [f for f in b.state0.fleets if f.owner == self.Ma][:2]
        berth = {"vc": 2, "vt": 4, "cargo_mp": 0, "peaceful": True}
        g = b.scene({first.id: (home.id, berth), second.id: (home.id, berth)}, worlds=(home,))
        return home, first, second, b.cycle(g, {self.Ma: lot(first)} if lot else {})

    def test_chargement_de_mp_invente_sans_ordre(self):
        # Défaut M3 : sans ordre de chargement (`if loads:`), le passage du cadre « 12 » au cadre « 13 » n'était pas
        # contrôlé ; avec un ordre, seule la flotte de l'ordre l'était. Une cargaison de MP s'inventait sans évènement.
        for name, lot in (("aucun ordre", None),
                          ("chargement d'une autre flotte", lambda f: [Order("c1", self.Ma, Action.LOAD_MP, f.id,
                                                                             None, 5)]),
                          ("déchargement sans cargaison", lambda f: [Order("d1", self.Ma, Action.UNLOAD_MP, f.id)])):
            with self.subTest(lot=name):
                home, first, second, (real, verdict) = self.merchant(lot)
                k, last = self.index(real, "13"), len(real.phases) - 1
                stock = lambda d: self.on(home.id, lambda w: replace(w, mp=w.mp + d))
                cargo = lambda d: self.on(second.id, lambda f: replace(f, cargo_mp=f.cargo_mp + d))
                forgeries = {
                    "+4 MP à bord depuis le cadre 13, −4 au monde, sans évènement": self.reframe(
                        real, k, stock(-4), cargo(4)),
                    "+4 MP à bord depuis le cadre 13, rien retiré au monde": self.reframe(real, k, None, cargo(4)),
                    "+6 MP à bord au cadre final seul": self.reframe(real, last, None, cargo(6)),
                    "+40 MP à bord (au-delà de la place) au cadre final": self.reframe(real, last, None, cargo(40)),
                    "+4 MP à bord depuis le cadre 8": self.reframe(real, self.index(real, "8"), None, cargo(4)),
                    "+4 MP à bord depuis le cadre 1": self.reframe(real, 1, None, cargo(4)),
                    "+4 MP à bord dès le cadre d'ouverture": self.reframe(real, 0, None, cargo(4)),
                    "+10 MP au monde au cadre final": self.reframe(real, last, stock(10)),
                    "+10 MP au monde depuis le cadre 13": self.reframe(real, k, stock(10)),
                    "+10 MP au monde depuis le cadre 16": self.reframe(real, self.index(real, "16"), stock(10)),
                    "−10 MP au monde depuis le cadre 17": self.reframe(real, self.index(real, "17"), stock(-10)),
                    "+10 MP au monde dès le cadre d'ouverture": self.reframe(real, 0, stock(10)),
                    "flotte passée en guerre au cadre 13": self.reframe(
                        real, k, None, self.on(second.id, lambda f: replace(f, peaceful=False))),
                }
                invented = replace(self.reframe(real, last, stock(3)), events=real.events + (
                    Event("mise_au_point", "extraction_mp", home.id, self.Ma, None, 3),))
                forgeries["extraction inventée sur un monde sans mine (évènement et +3 MP)"] = invented
                self.checked(real, verdict, forgeries)

    def test_cargaison_et_stock_avec_un_chargement_reel(self):
        home, first, second, (real, verdict) = self.merchant(
            lambda f: [Order("c1", self.Ma, Action.LOAD_MP, f.id, None, 5)])
        self.assertEqual([(e.subject, e.amount) for e in real.events if e.kind == "chargement_mp"], [(first.id, 5)])
        last = len(real.phases) - 1
        self.checked(real, verdict, {
            "cargaison de la flotte chargée +3 au cadre final seul": self.reframe(
                real, last, None, self.on(first.id, lambda f: replace(f, cargo_mp=f.cargo_mp + 3))),
            "cargaison de la flotte chargée −3 au cadre final seul": self.reframe(
                real, last, None, self.on(first.id, lambda f: replace(f, cargo_mp=f.cargo_mp - 3))),
            "cargaison de la flotte chargée −3 depuis le cadre 16": self.reframe(
                real, self.index(real, "16"), None, self.on(first.id, lambda f: replace(f, cargo_mp=f.cargo_mp - 3))),
            "stock du monde +10 au cadre final": self.reframe(
                real, last, self.on(home.id, lambda w: replace(w, mp=w.mp + 10))),
        })

    def test_cargaison_d_une_flotte_piratee(self):
        # D19 : la flotte prise garde sa cargaison de MP dans la limite de la capacité du Pirate ; ni plus, ni moins.
        b = self.bench
        fp, fe = b.fleet(self.P), b.fleet(self.E)
        busy = {f.world for f in b.state0.fleets}
        calm = next(w for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire" and not w.vi + w.vp
                    and w.id not in busy and not w.population)
        cars = {p.id: p.car for p in b.state0.players}
        players = tuple(replace(p, car=cars[self.P] + 1) if p.id == self.E else p for p in b.state0.players)
        g = b.scene({fp.id: (calm.id, {"vc": 60}),
                     fe.id: (calm.id, {"vc": 3, "vt": 2, "cargo_mp": 3 + 2 * (cars[self.P] + 1), "peaceful": True})},
                    players=players)
        real, verdict = b.cycle(g, {})
        self.assertEqual([(e.subject, e.amount) for e in real.events
                          if e.kind == "perte_mp_changement_proprietaire"], [(fe.id, 2)])
        taken = next(f for f in real.final.fleets if f.id == fe.id)
        self.assertEqual((taken.owner, taken.cargo_mp), (self.P, 3 + 2 * cars[self.P]))
        k, last = self.index(real, "piratage"), len(real.phases) - 1
        cargo = lambda d: self.on(fe.id, lambda f: replace(f, cargo_mp=f.cargo_mp + d))
        self.checked(real, verdict, {
            "excédent gardé depuis le cadre du piratage": self.reframe(real, k, None, cargo(2)),
            "cargaison vidée au piratage": self.reframe(real, k, None, cargo(-3)),
            "excédent rendu au cadre final seul": self.reframe(real, last, None, cargo(2)),
            "excédent perdu dès le cadre 16": self.reframe(real, k - 1, None, cargo(-2), stop=k),
        })

    def test_suite_des_cadres(self):
        # Les règles par cadre supposent la suite de cadres de `complet/1` : un cadre « 13 » ou « 14 » ajouté, un
        # cadre retiré ou renommé sont refusés.
        home, first, second, (real, verdict) = self.merchant(None)
        self.assertEqual(tuple(p.phase for p in real.phases), _checkpoint._COMPLETE_FRAMES)
        k = self.index(real, "13")
        self.checked(real, verdict, {
            "cadre 13 doublé": replace(real, phases=real.phases[:k + 1] + real.phases[k:]),
            "cadre 9 retiré": replace(real, phases=tuple(p for p in real.phases if p.phase != "9")),
            "cadre 17 renommé 14": replace(real, phases=tuple(
                replace(p, phase="14") if p.phase == "17" else p for p in real.phases)),
        })

    # ----------------------------------------------------------------- M2 : monde pillé (NBL-D327)

    def test_population_du_monde_pille(self):
        # Défaut M2 : le pillage « touchait » le monde, dont la population de tous les cadres se lisait alors du
        # résultat. Seul ordre touchant : la population vaut celle de l'ouverture, puis celle-ci moins la perte.
        b = self.bench
        home = self.home(self.E)
        real, verdict = b.cycle(b.scene({}), {self.E: [Order("p1", self.E, Action.PLUNDER_WORLD, home.id)]})
        lost = next(e.amount for e in real.events if e.kind == "pillage_monde")
        k, last = self.index(real, "16"), len(real.phases) - 1
        self.assertGreater(lost, 0)
        self.assertEqual([next(w.population for w in p.worlds if w.id == home.id) for p in real.phases[:last]],
                         [home.population] * k + [home.population - lost] * (last - k))
        forgeries = {}
        for delta in (2, -2):
            shift = self.on(home.id, lambda w, d=delta: replace(w, population=w.population + d))
            forgeries[f"population {delta:+d} depuis le cadre 5"] = self.reframe(real, self.index(real, "5"), shift)
            forgeries[f"population {delta:+d} depuis le cadre 14"] = self.reframe(real, self.index(real, "14"), shift)
            forgeries[f"population {delta:+d} depuis le cadre 17"] = self.reframe(real, k + 2, shift)
            forgeries[f"population {delta:+d} au cadre final seul"] = self.reframe(real, last, shift)
            forgeries[f"population {delta:+d} au cadre d'ouverture seul"] = self.reframe(real, 0, shift, stop=1)
        self.checked(real, verdict, forgeries)

    def test_limite_connue_monde_touche_par_une_emigration(self):
        # NBL-D328, limite gardée : le point de reprise n'est pas un rejeu complet du tour. Sur un monde touché par
        # une émigration, la population des cadres reste lue du résultat ; une industrie construite par le lot peut
        # être retirée avec son motif. Ces deux contrefaçons sont ACCEPTÉES à la reprise, qui ne relance jamais le
        # moteur sur un tour commité (`docs/reprise-durable.md`) ; la vérification par rejeu, lancée à la demande,
        # les détecte toutes les deux (NBL-D329, lot S2).
        b = self.bench
        home = self.home(self.E)
        target = next(w for w in b.state0.worlds if w.id == home.links[0])
        real, verdict = b.cycle(b.scene({}), {self.E: [Order("e1", self.E, Action.EMIGRATE, home.id, target.id, 2)]})
        divergent = (TurnStatus.DIVERGENT, Divergence.DIFFERENT_RESULT)
        self.assertIsNone(verdict(real))
        self.assertIs(verdict.verified.status, TurnStatus.CONFORMING)
        fake = self.reframe(real, self.index(real, "14"),
                            self.on(target.id, lambda w: replace(w, population=w.population + 1)))
        self.assertIsNone(verdict(fake))
        self.assertEqual((verdict.verified.status, verdict.verified.divergence), divergent)
        real, verdict = b.cycle(b.scene({}), {self.E: [Order("i1", self.E, Action.BUILD_INDUSTRY, home.id, None, 1)]})
        self.assertIsNone(verdict(real))
        fake = bumped(self.reframe(real, self.index(real, "6"),
                                   self.on(home.id, lambda w: replace(w, industries=w.industries - 1))),
                      self.E, "industries", -1)
        self.assertIsNone(verdict(fake))
        self.assertEqual((verdict.verified.status, verdict.verified.divergence), divergent)
        # Dans les bornes seulement : une industrie de plus que celles du lot reste refusée (NBL-D316).
        self.assertEqual(verdict(bumped(self.reframe(
            real, self.index(real, "6"), self.on(home.id, lambda w: replace(w, industries=w.industries + 1))),
            self.E, "industries", 1)), "reprise")

    def test_autres_profils_inchanges(self):
        # Tout est gardé par `complete_supported` : hors de `complet/1`, le contrôle rend vrai sans lire le résultat.
        from types import SimpleNamespace
        self.assertTrue(_checkpoint._valid_complete_replays(
            SimpleNamespace(profile=EXPLORER_MEVA_MINES_PROFILE), (), None))
        self.assertEqual(_checkpoint._plunder_history(World("1", (), (0, 0), "a", 9, 20, 0, 0, 0, 0)), None)


class NamedMineTests(unittest.TestCase):
    """NBL-D323 : nom d'un monde dont une avance minière attend (cas voisin du défaut 1, même levée)."""

    def test_regle_pure(self):
        from types import SimpleNamespace
        fleets = {"f": SimpleNamespace(id="f", world="7")}
        name = Order("n", "J1", Action.NAME_WORLD, "7")
        meva = Order("m", "J1", Action.MEVA, "f", "CM", 1)
        growth = Order("g", "J1", Action.MEVA, "f", "P", 1)

        def refused(orders, named=frozenset(), pending=frozenset()):
            return codes(G.named_mine_diagnostics(fleets, lambda ident: ident in named, orders, pending)).get(
                G.NAMED_MINE)

        self.assertIsNone(refused((name,)))
        self.assertIsNone(refused((meva,)))
        self.assertIsNone(refused((name, growth)))  # La MEVA de croissance ne touche pas la mine.
        self.assertEqual(refused((name,), pending={"7"}), ("n",))
        self.assertEqual(refused((meva,), named={"7"}), ("m",))
        self.assertEqual(refused((name, meva)), ("m", "n"))
        self.assertIsNone(refused((meva,), named={"8"}))

    def test_depot_reel_et_levee_sans_la_garde(self):
        from nebula.coloniser import WorldNameOrder
        b = Bench()
        X = b.player("explorateur")
        home = next(w for w in b.state0.worlds if w.owner == X)
        fleet = next(f for f in b.state0.fleets if f.owner == X and f.vc >= 2)
        name = WorldNameOrder("n1", X, Action.NAME_WORLD, home.id, name="Terra")
        meva = Order("m1", X, Action.MEVA, fleet.id, "CM", 1)
        raised = "UnsupportedScenario:avance_miniere_meva_hors_tranche"
        # Avance au registre du joueur : le nom est refusé ; sans la garde, le lot lève seul.
        g = M.Game(replace(b.state0, exploration=replace(b.state0.exploration, mining=((home.id, X, 3),))),
                   b.reports, b.bindings)
        self.assertEqual(g.submit(X, (name,)), (False, {"n1": {G.NAMED_MINE}}))
        self.assertEqual(M.chain(g.state, (name,), 7, g.current_binding(), 8), (0, raised))
        self.assertIsNone(M.chain(g.state, (), 7, g.current_binding(), 8))
        # Nom et MEVA CM dans le même lot : les deux ordres sont refusés ; chacun seul est admis.
        g = M.Game(b.state0, b.reports, b.bindings)
        self.assertEqual(g.submit(X, (name, meva)), (False, {"n1": {G.NAMED_MINE}, "m1": {G.NAMED_MINE}}))
        self.assertEqual(M.chain(g.state, (name, meva), 7, g.current_binding(), 8), (0, raised))
        self.assertTrue(g.submit(X, (meva,))[0])
        self.assertIsNone(M.chain(g.state, (meva,), 7, g.current_binding(), 8))
        # Monde déjà nommé au rapport : la MEVA CM du tour suivant est refusée.
        self.assertTrue(g.submit(X, (name,))[0])
        self.assertIsNone(g.advance(4)[0])
        self.assertEqual(next(w for w in g.report(X).knowledge.worlds if w.id == home.id).name, "Terra")
        self.assertEqual(g.submit(X, (meva,)), (False, {"m1": {G.NAMED_MINE}}))
        self.assertEqual(M.chain(g.state, (meva,), 7, g.current_binding(), 8), (0, raised))


class GeneratorReviewTests(unittest.TestCase):
    """NBL-D308 (M2) : lots d'amorce mesurés seuls ; l'excuse « avance minière non publiée » a disparu."""

    def test_amorces_mesurees_seules(self):
        out = M.play(4, 1, 3, 1, warm_alone=True)
        self.assertGreater(out["stats"]["parties"], 0)
        self.assertGreater(out["stats"]["lots_amorce_mesures"], 0)
        self.assertEqual(out["stats"]["lots_amorce_mesures"], out["stats"]["lots_amorce"])
        self.assertEqual([k for k in out["warm_alone"] if k[1] == "levee_reelle"], [], dict(out["warm_alone"]))
        # Sans l'option, la partie est la même et rien n'est mesuré à l'amorce.
        plain = M.play(4, 1, 3, 1)
        self.assertNotIn("lots_amorce_mesures", plain["stats"])
        self.assertEqual(plain["stats"]["lots_amorce"], out["stats"]["lots_amorce"])
        self.assertEqual(plain["alone"], out["alone"])

    def test_excuse_retiree(self):
        self.assertFalse(hasattr(M, "pending_mine_advance"))

    def test_deux_causes_independantes(self):
        # Mesure de fin (graine 205, partie 2050023) : une émigration vers un monde jamais observé lève un code, le
        # reste du lot en lève un autre ; le lot n'est excusé que si le reste l'est aussi.
        from types import SimpleNamespace
        far = Order("far", "J0", Action.EMIGRATE, "A", "Z", 3)
        near = Order("near", "J0", Action.EMIGRATE, "A", "B", 3)
        report = SimpleNamespace(
            knowledge=SimpleNamespace(player="J0", turn=4, own_fleets=(), worlds=(
                WorldIntel("A", 4, ("B", "Z"), None, object()), WorldIntel("B", 4, ("A",), None, object()),
                WorldIntel("Z", None, (), None, None))),
            foreign_fleets=(), own_treasures=())
        crowd, trove = "UnsupportedScenario:surpopulation_et_mine_hors_tranche", (
            "UnsupportedScenario:contenant_de_tresor_non_statique")
        saved = M.chain
        try:
            for holder, expected in (("B", "monde_non_observe"), ("X", "SEUL")):
                g = SimpleNamespace(state=SimpleNamespace(
                    players=(), fleets=(), treasures=(SimpleNamespace(id="t", holder=holder),)))
                M.chain = lambda state, orders, *a, **k: (
                    (0, crowd) if any(o.id == "far" for o in orders) else (0, trove) if orders else None)
                self.assertEqual(M.classify_alone(g, report, (far, near), 5, None, (0, crowd)), expected)
            # Même code pour le reste : la levée ne tient pas au seul monde non observé.
            M.chain = lambda state, orders, *a, **k: (0, crowd) if orders else None
            self.assertEqual(M.classify_alone(g, report, (far, near), 5, None, (0, crowd)), "SEUL")
        finally:
            M.chain = saved

    def test_attaque_de_robots_sous_une_mission_cachee(self):
        # Mesure de fin (graine 202, partie 2020048) : R02 § VI.4.2 (conversion par VC en guerre), § VI.5 (robots) ;
        # le rapport publie la flotte d'autrui, ni sa classe ni sa posture (NBL-D289, PC10 et PC11 : lot S2).
        from types import SimpleNamespace
        from nebula.knowledge import DetailedFleet
        b = Bench()
        R, Mi = b.player("robotron"), b.player("missionnaire")
        robots, mission = b.fleet(R), b.fleet(Mi)
        site = next(w for w in b.state0.worlds if w.owner is None and w.kind == "ordinaire"
                    and not any(f.world == w.id for f in b.state0.fleets))
        site = replace(site, population=0, industries=0, vi=0, vp=0, mining_capacity=0)
        attack = Order("a", R, Action.ROBOT_ATTACK, robots.id, None, 2)
        seen = {}
        for peaceful in (False, True):
            g = b.scene({robots.id: (site.id, {"vc": 3, "vt": 2, "peaceful": True}),
                         mission.id: (site.id, {"vc": 22, "vt": 1, "peaceful": peaceful})}, (site,))
            report = SimpleNamespace(
                knowledge=SimpleNamespace(player=R, turn=g.state.turn - 1, worlds=(),
                                          own_fleets=(replace(robots, world=site.id),)),
                foreign_fleets=(DetailedFleet(mission.id, Mi, site.id, 22, 1),))
            seen[peaceful] = (M.chain(g.state, (attack,), 5, None, 0), M.hidden_mission(g.state, report, (attack,)))
        self.assertEqual(seen[False], ((0, "UnsupportedScenario:convertis_sur_monde_robotise_hors_tranche"),
                                       ({"a"}, {mission.id})))
        self.assertEqual(seen[True], (None, (set(), set())))


if __name__ == "__main__":
    unittest.main()
