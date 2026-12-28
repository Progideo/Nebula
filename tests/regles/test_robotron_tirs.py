"""Tirer sur les populations et les industries d'un monde (NBL-D145 à NBL-D153).

R02 § VII.1.1 p. 36 (cibles d'une flotte : « Les populations (sans distinction de convertis et de non-convertis) Les
VP seront détruits avant les populations. Une population est équivalente à un vaisseau au niveau des dommages » ; «
Les industries du monde. Les VI seront détruits avant les industries » ; ordres « F_f * P » et « F_f * I »), §
VII.1.2 p. 37 (résolution d'un tir), § VII.1.3 p. 39 (tout tir est une agression), § VII.4 p. 44 (« Un monde sans
population est toujours neutre » ; « Un monde robotisé ne peut être capturé sans détruire les robots qui le peuplent
en tirant sur les populations »), § VI.5 p. 31 (Robotron : 2 points par population et par industrie détruites), §
VI.1 p. 27 et § VI.3 p. 28 (Empereur, Antiquaire : −1 par population détruite), § VIII.1 p. 47 (poids 14). NBL-D145 à
NBL-D153.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec
from tests.partie.test_turns import H, TICK
from tests.regles import test_robotron_cargaison as robotron_cargaison, test_robotron_combat as robotron_combat
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
FP, FI = Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES
# Carte de `test_cargaison_capture` et `test_robotron_cargaison` : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains,
# 10 habitants, plafond 20 ; M0 (Robotron M, 10 robots, 10 industries) et P0 (Empereur P, 10 robots, 10 industries)
# robotisés ; N neutre, vide. Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. ATT et DEF 1 pour tous.
STATE = replace(robotron_cargaison.STATE, game="robotron-tirs", profile=PROFILE)

finish, refusal, deposit, final = robotron_cargaison.finish, robotron_cargaison.refusal, robotron_cargaison.deposit, robotron_cargaison.final


def setup(*fleets, state=STATE, **worlds):
    return robotron_cargaison.setup(*fleets, state=state, **worlds)

WORLD_FIRE_KINDS = frozenset(("tir_populations", "tir_industries", "populations_tuees_par_tir", "robots_detruits_par_tir",
                              "industries_detruites_par_tir", "monde_vide_apres_tir"))


def fire(ident, player, fleet, action=FP):
    return Order(ident, player, action, fleet)


def loss_events(result):
    kinds = WORLD_FIRE_KINDS | {"perte_vp_combat", "perte_vi_combat"}
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.kind in kinds]


def motives(result, ident):
    return dict(result.score(ident).motives)


def errors(review):
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


# --- Profil -------------------------------------------------------------------------------------------------


# --- Tir sur les populations ----------------------------------------------------------------------------------


class PopulationFireTests(unittest.TestCase):
    def test_vp_first_then_humans_and_points_of_the_robotron(self):
        # 10 VC d'ATT 1 (CAtt 50) touchent 5 ; DEF 1 (CDef 100) : 5 détruits, 2 VP puis 3 humains.
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result), [("tir_populations", "FM", "M", "J0", None),
                                               ("perte_vp_combat", "J0", "J", "FM", 2),
                                               ("populations_tuees_par_tir", "J0", "M", "J", 3)])
        # Sans VP ni VI, J0 n'est plus protégé : M, seul en guerre, le capture avec ses 7 habitants (§ VII.4).
        w = final(result, "J0")
        self.assertEqual((w.owner, w.vp, w.population >= 7), ("M", 0, True))
        # 2 points par VP (NBL-D69) et par humain tué (NBL-D150).
        self.assertEqual((motives(result, "M")["vaisseaux_detruits"], motives(result, "M")["populations_detruites"]),
                         (4, 6))

    def test_world_emptied_becomes_neutral(self):
        state = setup(war("FM", "M", "J0", 40))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertIn(("monde_vide_apres_tir", "J0", None, "J", None), loss_events(result))
        w = final(result, "J0")
        self.assertEqual((w.owner, w.population), (None, 0))
        self.assertEqual(motives(result, "M")["populations_detruites"], 20)

    def test_defence_of_the_owner_and_attack_of_the_shooter(self):
        # ATT 3 (CAtt 61) : 10 VC touchent 7 ; DEF 3 du propriétaire (CDef 81) : 7 × 0,81 = 5,67, soit 6.
        players = tuple(replace(p, att=3) if p.id == "M" else replace(p, defence=3) if p.id == "J" else p
                        for p in STATE.players)
        state = setup(war("FM", "M", "J0", 10), state=avec(STATE, players=players))
        result = finish(fire("a", "M", "FM"), state=state)
        self.assertEqual(loss_events(result)[1], ("populations_tuees_par_tir", "J0", "M", "J", 6))

    def test_fire_is_an_aggression_for_conditional_fire(self):
        state = setup(war("FM", "M", "J0", 4), war("FJ", "J", "J0", 4))
        result = finish(fire("a", "M", "FM"), Order("c", "J", Action.CONDITIONAL_FIRE, "FJ", "FM"), state=state)
        self.assertIn("tir_flotte", {e.kind for e in result.events})


class IndustryFireTests(unittest.TestCase):

    def test_populations_and_industries_of_one_world(self):
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 4))
        result = finish(fire("a", "M", "FM"), fire("b", "M", "GM", FI), state=state)
        w = final(result, "P0")
        self.assertEqual((w.owner, w.population, w.industries), (None, 0, 8))


# --- Dépôt, aperçu, reprise, pilote ----------------------------------------------------------------------------


class FlowTests(unittest.TestCase):

    def test_checkpoint_recomputes_the_fire(self):
        state = setup(war("FM", "M", "J0", 10), J0={"vp": 2})
        app, payload = checkpoint(state, {"M": (fire("a", "M", "FM"),)})
        restored, _ = restore(payload, lambda: H)
        self.assertEqual(restored._publication._resolved[STATE.turn].result, app._publication._resolved[STATE.turn].result)
        for old, new in (('"amount":3,"kind":"populations_tuees_par_tir"', '"amount":4,"kind":"populations_tuees_par_tir"'),
                         ('"kind":"populations_tuees_par_tir","phase":"14","player":"M"',
                          '"kind":"populations_tuees_par_tir","phase":"14","player":"E"'),
                         ('"amount":2,"kind":"perte_vp_combat","phase":"14","player":"J"',
                          '"amount":2,"kind":"perte_vp_combat","phase":"14","player":"E"'),
                         ('["populations_detruites",6]', '["populations_detruites",8]')):
            with self.subTest(forgery=new):
                self.assertGreaterEqual(payload.count(old), 1, old)  # Résultat (et rapport publié du score).

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.creation.first_turn import provision_pilot
        from nebula.partie.next_turn import next_snapshot
        from tests.regles.test_missionnaire_possession import DurableGame_reopen
        from tests.regles.test_robotron_destructions import dossier
        from tests.partie.test_turns import REFEREE
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tirs.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo), (PROFILE, ()))
                game.open(nxt, H + timedelta(days=7))


def checkpoint(state, lots):
    """Un tour joué par `GameTurns` (`c3.open_game`), résolu, publié et capturé ; rend (application, point)."""
    from tests.regles import test_cargaison_declarations as cargaison_declarations
    now = [H - TICK]
    app = cargaison_declarations.open_game(state, clock=lambda: now[0])
    for player, orders in lots.items():
        submitted = app.submit("compte-" + player.lower(), state.turn, orders)
        assert submitted.receipt is not None, submitted.review
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(4))
    result = app._publication._resolved[state.turn].result
    plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
        PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = capture(app, {state.turn: plan})
    return app, payload if isinstance(payload, str) else payload.decode()


# --- Tirage
# Chaque lot accepté au dépôt (`GameTurns.submit` sur le vrai rapport publié) est rejoué seul, puis suivi de trois
# tours sans ordre (NBL-D70) ; une levée est classée « monde non observé », « information cachée », « base » (la même
# levée avec le même lot sans ses tirs sur un monde) ou « seul », puis réduite aux ordres qui la causent.

COLOCATED = (Action.FIRE_PROTECTIONS, Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI, Action.ROBOT_ATTACK,
             Action.DROP_BOMB, Action.UNLOAD_ROBOTS, Action.UNLOAD_POPULATION, Action.LOAD_MP, Action.MOVE,
             Action.SET_PEACE, Action.SET_WAR, Action.FIRE, Action.LOAD_ROBOTS, Action.BUILD_BOMB)


def fire_state(rng, seed):
    """Départ de `robot_state` (`test_robotron_cargaison`) dans `robotron-tirs/1`, où certaines flottes sont posées
    sur le monde d'un autre joueur, pour que les tirs de `test_robotron_tirs` y soient plausibles."""
    state = robotron_cargaison.robot_state(rng, seed)
    owned = [w for w in state.worlds if w.owner is not None and w.kind == "ordinaire"]
    fleets = []
    for f in state.fleets:
        targets = [w for w in owned if w.owner != f.owner]
        if f.owner is not None and targets and rng.random() < 0.35:
            f = replace(f, world=rng.choice(targets).id, vc=f.vc + rng.randint(0, 12), peaceful=rng.random() < 0.2)
        fleets.append(f)
    return avec(state, game=f"r9-{seed}", profile=PROFILE, fleets=tuple(fleets))


def fire_orders(rng, state, ident, *, plausible=None):
    """Lot de `robot_orders` (`test_robotron_cargaison`), plus des tirs sur les populations ou les industries des
    mondes d'autrui où l'auteur a une flotte (ordres plausibles), parfois hors tranche (son monde, un monde neutre),
    et d'autres ordres de l'auteur sur le même monde (protections, VC vers VP ou VI, attaque de robots, bombe,
    déchargements, MP, arrivées, postures, tirs de flotte)."""
    orders = list(robotron_cargaison.robot_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    mine = [f for f in state.fleets if f.owner == ident]
    extra = []
    for f in mine:
        here = worlds[f.world]
        foreign = here.owner not in (None, ident) and here.kind == "ordinaire"
        if not (foreign and rng.random() < 0.7 or rng.random() < 0.05):
            continue
        orders = [o for o in orders if not (o.subject == f.id and CATALOGUE[o.action].exclusive)]
        extra = [o for o in extra if not (o.subject == f.id and CATALOGUE[o.action].exclusive)]
        exclusive = {o.subject for o in orders + extra if CATALOGUE[o.action].exclusive} | {f.id}
        o = fire(f"{ident.lower()}-t{len(extra)}", ident, f.id, FP if rng.random() < 0.6 else FI)
        extra.append(o)
        if plausible is not None and foreign and not here.mining_capacity:
            plausible.add((state.game, state.turn, o.id))
        if rng.random() < 0.5:
            others = [g for g in mine if g.id != f.id and g.id not in exclusive]
            action = rng.choice(COLOCATED)
            if not others and CATALOGUE[action].exclusive:
                continue
            subject = rng.choice(others).id if others else f.id
            target, amount = None, None
            if action in (Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI):
                amount = rng.randint(1, 3)
            elif action is Action.ROBOT_ATTACK:
                amount = 2 * rng.randint(1, 3)
            elif action is Action.MOVE:
                near = [g for g in mine if g.world in here.links and g.id not in exclusive]
                if near:
                    subject, target = rng.choice(near).id, here.id
                else:
                    continue
            elif action is Action.FIRE:
                foes = [g for g in state.fleets if g.world == here.id and g.owner not in (None, ident)]
                if not foes:
                    continue
                target = rng.choice(foes).id
            elif action in (Action.UNLOAD_ROBOTS, Action.UNLOAD_POPULATION, Action.LOAD_MP, Action.LOAD_ROBOTS):
                amount = None if rng.random() < 0.5 else rng.randint(1, 4)
            extra.append(Order(f"{ident.lower()}-x{len(extra)}", ident, action, subject, target, amount))
    orders += extra
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") if not o.id.startswith(f"{ident.lower()}-t") else o
                 for n, o in enumerate(orders))


def chain(state, orders, seed, idle, profile=None):
    if profile is not None:
        state = replace(state, profile=profile)
    return robotron_combat.chain(state, orders, seed, idle)


def ddmin(orders, fails):
    """Réduction delta classique (Zeller) : plus petit sous-lot qui lève encore."""
    orders, n = list(orders), 2
    while len(orders) >= 2:
        size = max(1, len(orders) // n)
        chunks = [orders[i:i + size] for i in range(0, len(orders), size)]
        reduced = False
        for i, chunk in enumerate(chunks):
            rest = [o for j, c in enumerate(chunks) if j != i for o in c]
            if fails(tuple(chunk)):
                orders, n, reduced = chunk, 2, True
                break
            if n > 2 and fails(tuple(rest)):
                orders, n, reduced = rest, max(n - 1, 2), True
                break
        if not reduced:
            if n >= len(orders):
                break
            n = min(len(orders), 2 * n)
    return tuple(orders)


# Contrôles de `test_robotron_robots` à `test_robotron_cargaison` qui ignorent les tirs du populations ou robots d'un
# monde changés au poids 14, points recalculés sans ces tirs : comptés à part (`<clé>_tour_r9`) sur les tours où un tir
# de `test_robotron_tirs` est appliqué ; `test_robotron_tirs` les remplace par `registre_robots_r9_incoherent` et
# `tirs_monde_incoherents`.
R9_BLIND = ("registre_robots_incoherent", "ensemble_robotise_incoherent", "robots_incoherents",
            "populations_incoherentes")


def check_turn(stats, state, result, app):
    """Contrôles de `test_robotron_cargaison` (`r8.check_turn`) sur le résultat sans les points des tirs de
    `test_robotron_tirs`, puis ceux de `test_robotron_tirs` : plan recalculé (`checkpoint`), mondes vidés neutres,
    aucun évènement de tir publié."""
    seen = Counter()
    adjusted = _without_fire_points(result)
    robotron_cargaison.check_turn(seen, state, adjusted, _ScoreView(app, adjusted))
    touched = any(e.kind in ("tir_populations", "tir_industries") for e in result.events)
    for key, n in seen.items():
        stats[f"{key}_tour_r9" if key in R9_BLIND and touched else key] += n
    for e in result.events:
        if e.kind in ("tir_populations", "tir_industries"):
            stats[f"{e.kind}_appliques"] += 1
        elif e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir", "industries_detruites_par_tir"):
            stats[e.kind] += e.amount
        elif e.kind == "monde_vide_apres_tir":
            stats["mondes_vides_par_tir"] += 1
            after = {w.id: w for w in result.phase("14").worlds}[e.subject]
            attacked = any(a.kind == "attaque_robots" and a.target == e.subject for a in result.events)
            stats["monde_vide_non_neutre"] += not attacked and (after.owner is not None or after.population != 0)
    # État du monde après les tirs : sur un monde que rien d'autre ne touche au poids 14 (ni attaque de robots, ni
    # bombe), VP, VI, population et industries baissent des pertes publiées, et un monde vidé est neutre.
    labels = [frame.phase for frame in result.phases]
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    after = {w.id: w for w in result.phase("14").worlds}
    lost = defaultdict(Counter)
    for e in result.events:
        if e.phase == "14" and e.kind in ("perte_vp_combat", "perte_vi_combat"):
            lost[e.subject][e.kind[6:8]] += e.amount
        elif e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir"):
            lost[e.subject]["population"] += e.amount
        elif e.kind == "industries_detruites_par_tir":
            lost[e.subject]["industries"] += e.amount
    other = {e.target if e.kind in ("attaque_robots", "largage_bombe") else e.subject for e in result.events
             if e.phase == "14" and e.kind in ("attaque_robots", "largage_bombe", "tir_protections")}
    fired = {e.target for e in result.events if e.kind in ("tir_populations", "tir_industries")}
    for ident in fired - other:
        b, a = before[ident], after[ident]
        stats["etat_apres_tir_incoherent"] += (
            any(getattr(a, k) != getattr(b, k) - lost[ident][k] for k in ("vp", "vi", "population", "industries"))
            or (a.owner is None) != (a.population == 0) or (a.owner is not None and a.owner != b.owner))
    for p in state.players:
        published = repr(asdict(app.report("c-" + p.id)))
        stats["fuite_tirs"] += any(kind in published for kind in WORLD_FIRE_KINDS)


def _without_fire_points(result):
    """Le résultat sans les points des tirs de `test_robotron_tirs`, pour les contrôles de `test_robotron_combat` à
    `test_robotron_cargaison` qui ne les connaissent pas."""
    roles = {p.id: p.role for p in result.players}
    kills, industries = Counter(), Counter()
    for e in result.events:
        if e.kind == "populations_tuees_par_tir":
            kills[e.player] += e.amount
        elif e.kind == "industries_detruites_par_tir":
            industries[e.player] += e.amount
    if not kills and not industries:
        return result
    scores = []
    for score in result.scores:
        k, i = kills[score.player], industries[score.player]
        robotron = roles[score.player] == "robotron"
        delta = {"populations_detruites": 2 * k if robotron else -k, "industries_detruites": 2 * i if robotron else 0}
        motives = tuple((name, points - delta.get(name, 0)) for name, points in score.motives)
        if not robotron:
            motives = tuple(m for m in motives if m != ("populations_detruites", 0))
        scores.append(replace(score, total=score.total - sum(points for _, points in score.motives)
                              + sum(points for _, points in motives), motives=motives))
    return replace(result, scores=tuple(scores))


class _ScoreView(robotron_cargaison._LandingScoreView):
    pass


# Levées que seuls les ordres d'autres joueurs (ou un monde non observé) peuvent provoquer dans un lot combiné.
# `protection_de_monde_neutre_hors_tranche` : levée d'un lot combiné sans tir de `test_robotron_tirs` (ordres d'autres
# joueurs qui rendent neutre, avant le poids 11, un monde où l'auteur transfère des VC vers les protections ; graine 2,
# `/tmp/r9dev/combined_probe.py`), information cachée antérieure au lot.
HIDDEN = {"tir_monde_et_protections_hors_tranche", "protection_de_monde_neutre_hors_tranche"}


if __name__ == "__main__":
    unittest.main()
