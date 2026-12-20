"""Corrections de la revue indépendante du lot S1 (`complet/1`) : NBL-D306 à NBL-D313.

- B1 (NBL-D306) : flotte chargée d'une cargaison vivante envoyée dans un trou noir connu, refusée au dépôt.
- M1 (NBL-D307) : arrivées sur un monde propre dont une avance minière attend au registre, refusées au pire cas.
- M2 (NBL-D308) : lots des tours d'amorce mesurés seuls par le générateur.
- NBL-D313 : levée réelle trouvée par cette mesure (bombe d'une flotte sans VT qui sacrifie des VC en MEVA), refusée.
- B2 (NBL-D309 à NBL-D312) : contrefaçons du point de reprise refusées (piratage inventé, `pillages` et
  `livraisons_mp` inventés ou gonflés, cible du Jihad changée, largage effacé ou réattribué, propriétaire du monde
  bombé remplacé, part d'un tir concentré déplacée, montants d'un tir isolé ou d'une bombe changés avec leur trace,
  population et industries finales changées avec leur motif) ; chaque scène réelle, elle, est reprise à l'identique.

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
        reprise la refuse, « publication » si la publication la refuse déjà, `None` si elle est acceptée."""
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
            app, restored = _checkpoint.restore(closed, lambda: g.deadline)
            app.resolve(turn, rm.seeded_draws(seed))
            stored = app._publication._resolved[turn]
            app._publication._resolved[turn] = replace(stored, result=fake)
            try:
                app.publish(turn)
            except Exception:
                return "publication"
            try:
                _checkpoint.restore(_checkpoint.capture(app, {**restored, turn: plan}), lambda: g.deadline)
            except ValueError:
                return "reprise"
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
                knowledge=SimpleNamespace(player=R, own_fleets=(replace(robots, world=site.id),)),
                foreign_fleets=(DetailedFleet(mission.id, Mi, site.id, 22, 1),))
            seen[peaceful] = (M.chain(g.state, (attack,), 5, None, 0), M.hidden_mission(g.state, report, (attack,)))
        self.assertEqual(seen[False], ((0, "UnsupportedScenario:convertis_sur_monde_robotise_hors_tranche"), {"a"}))
        self.assertEqual(seen[True], (None, set()))


if __name__ == "__main__":
    unittest.main()
