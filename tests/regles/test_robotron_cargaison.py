"""Charger, transporter et décharger des robots (NBL-D136 à NBL-D141).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « F_f C (x) R » et « F_f D (x) R » ; il faut être propriétaire
du monde, déchargeur déclaré ou devant un monde sans population « (ni même un robot) », alors capturé ; « Le
déchargement ne peut donc pas servir d'arme pour envahir quelqu'un »), § VI.5 et § VI.5.1 pp. 31–32 (1 robot tue 4
populations et réciproquement ; robots contre robots : le plus nombreux l'emporte ; points du Robotron), § IV.2 p. 15
(robots émigrés « traités comme une attaque de robots »), § VII.1.2 (défense : « nombre de MP et de pop transportes
»), § VIII.1 pp. 46–47 (poids 5 : « Les populations et robots déchargés par les flottes sont comptées comme des
populations émigrées » ; poids 13 : chargements). NBL-D136 à NBL-D141.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import json
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import OwnRobotFleet
from nebula.partie.report_matches import robot_cargo_report_matches
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import RobotCargo
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import (
    test_cargaison_capture as c4, test_cargaison_declarations as cargaison_declarations, test_cargaison_populations as cargaison_populations,
)
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
LR, UR = Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de `test_cargaison_capture` : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10 habitants, plafond 20 ;
# M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; N neutre, vide. Liaisons : M0–E0, M0–J0, M0–N,
# E0–N, E0–P0, N–K0. CAR 1 pour tous.
STATE = replace(c4.STATE, game="robotron-cargaison", profile=PROFILE, robot_cargo=())


def setup(*fleets, robots=(), cargo=(), cp=(), dp=(), state=STATE, **worlds):
    state = c4.setup(*fleets, cargo=cargo, cp=cp, dp=dp, state=state, **worlds)
    return replace(state, robot_cargo=tuple(RobotCargo(f, n) for f, n in sorted(robots)))


def load_r(ident, player, fleet, amount=None):
    return Order(ident, player, LR, fleet, None, amount)


def unload_r(ident, player, fleet, amount=None):
    return Order(ident, player, UR, fleet, None, amount)


finish, refusal, load, unload, cargo, population, kinds, reason = (
    cargaison_populations.finish, cargaison_populations.refusal, cargaison_populations.load, cargaison_populations.unload, cargaison_populations.cargo, cargaison_populations.population, cargaison_populations.kinds, cargaison_populations.reason)
deposit, conditions, report, world, final = cargaison_declarations.deposit, cargaison_declarations.conditions, cargaison_declarations.report, c4.world, c4.final


def robots(result):
    return {e.fleet: e.count for e in result.robot_cargo}


def owner_pop(result, ident):
    w = final(result, ident)
    return w.owner, w.population, ident in result.robots


def motive(result, ident):
    return dict(result.score(ident).motives).get("populations_detruites")


# --- Profil -------------------------------------------------------------------------------------------------


# --- « F_f C (x) R » (poids 13) -------------------------------------------------------------------------------


# --- « F_f D (x) R » (poids 5) -------------------------------------------------------------------------------


class UnloadTests(unittest.TestCase):

    def test_capture_of_an_empty_neutral_world(self):
        # § V.3 p. 24 : « aucune population (ni même un robot) » : le monde est capturé, robotisé, avec ses VI.
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 3),), N={"population": 0, "vi": 2})
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual(owner_pop(result, "N"), ("M", 3, True))
        self.assertEqual(world(result, "5", "N").vi, 2)
        self.assertEqual(kinds(result, "capture_robots"), [("N", "M", None, None)])
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM")), set())
        self.assertIn("prise_par_dechargement_a_verifier", conditions(state, "M", unload_r("d", "M", "FM")))
        # Un monde neutre peuplé refuse le déchargement (refus motivé, puis au dépôt).
        peopled = setup(fm, robots=(("FM", 3),), N={"population": 5})
        result = finish(unload_r("d", "M", "FM"), state=peopled)
        self.assertEqual((reason(result, "d"), robots(result), final(result, "N").owner),
                         ("dechargement_sur_monde_neutre_peuple", {"FM": 3}, None))
        self.assertEqual(deposit(peopled, "M", unload_r("d", "M", "FM")), {"dechargement_sur_monde_neutre_peuple"})


class ConcurrencyTests(unittest.TestCase):

    def test_robots_of_two_players_on_one_world_stay_outside(self):
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        fp = replace(war("FP", "P", "N", 4), peaceful=True)
        state = setup(fm, fp, robots=(("FM", 2), ("FP", 3)))
        # Sur N, neutre et vide, les forces s'affrontent (A4) : P garde 3 − 2 = 1 robot et prend N (NBL-D203).
        both = (unload_r("a", "M", "FM"), unload_r("b", "P", "FP"))
        self.assertIsNone(refusal(state, *both))
        n = next(w for w in finish(*both, state=state).final.worlds if w.id == "N")
        self.assertEqual((n.owner, n.population), ("P", 1))
        # Sur un monde possédé (M0, robotisé de M, déchargeur P déclaré) : les robots de M0 comptent avec
        # ceux de M (NBL-D234).
        owned = setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                      robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        self.assertIsNone(refusal(owned, unload_r("a", "M", "FM"), unload_r("b", "P", "FP")))
        # Chacun seul passe : l'autre déchargement est une information cachée (cargaison d'autrui).
        self.assertIsNone(refusal(state, unload_r("a", "M", "FM")))
        self.assertIsNone(refusal(state, unload_r("b", "P", "FP")))


# --- Combat (poids 14)-------------------------------------------------------------------------------------


# --- Visibilité, brouillon, reprise ------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def cycle(self, state, player, orders, draws=4):
        now = [H - TICK]
        app = cargaison_declarations.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-" + player.lower(), state.turn, orders).receipt)
        now[0] = H
        batch = app.close(state.turn)
        app.resolve(state.turn, seeded_draws(draws))
        result = app._publication._resolved[state.turn].result
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(draws)), result)
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(state.turn)
        return app, result, plan

    def test_checkpoint_checks_the_rights_and_the_kills(self):
        # Droits de « C x R » et « D x R » et populations tuées recalculés, comme `test_cargaison_declarations` et
        # `test_cargaison_capture` pour les non-convertis (NBL-D143). FM (M) décharge 4 robots sur J0 (« DP : M ») ; HM
        # (M, vide) et IM (M, 2 robots) sont sur K0, monde humain de K, qui n'a rien déclaré.
        state = setup(replace(war("FM", "M", "J0", 4), peaceful=True), replace(war("HM", "M", "K0", 4), peaceful=True),
                      replace(war("IM", "M", "K0", 4), peaceful=True), robots=(("FM", 4), ("IM", 2)),
                      dp=(("J", "M"),))
        app, result, plan = self.cycle(state, "M", (unload_r("d", "M", "FM"),))
        payload = capture(app, {4: plan})
        base = json.loads(payload)
        self.assertEqual(capture(*restore(payload, lambda: H)), payload)


        self.assertEqual(base["turns"][-1]["result"]["robot_cargo"], [{"count": 2, "fleet": "IM"}])

    def test_combat_losses_are_checked_at_restore(self):
        # 3 VC d'ATT 4 sur FM (4 VC + 5 VT, CAR 2, 6 N et 6 R) : la garde accepte (la flotte survit au pire cas) ;
        # 4 populations perdues, 2 N et 2 R.
        state = setup(cargaison_populations.laden("FM", "M", "E0", 4, 5), war("FX", "K", "E0", 3), cargo=(("FM", 6),),
                      robots=(("FM", 6),))
        state = cargaison_populations.with_car(state, "M", 2)
        state = avec(state, players=tuple(replace(p, att=4) if p.id == "K" else p for p in state.players))
        app, result, plan = self.cycle(state, "K", (Order("t", "K", Action.FIRE, "FX", "FM"),))
        self.assertEqual(kinds(result, "perte_r_combat"), [("FM", "M", "FX", 2)])
        payload = capture(app, {4: plan})
        text = payload if isinstance(payload, str) else payload.decode()
        old = '"amount":2,"kind":"perte_r_combat","phase":"14","player":"M"'
        self.assertEqual(text.count(old), 1)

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
            path = Path(folder) / "robots.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo, nxt.population_cargo), (PROFILE, (), ()))
                game.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs de `test_cargaison_populations` à `test_cargaison_capture` étendus aux robots transportés


def robot_state(rng, seed):
    """Départ de `capture_state` (`test_cargaison_capture`) dans `robotron-cargaison/1` : une flotte possédée sur
    quatre porte quelques robots dans la place restante (MP et non-convertis d'abord), porteuses de bombe exclues."""
    state = c4.capture_state(rng, seed)
    car = {p.id: p.car for p in state.players}
    carriers = set(state.bombs.fleets)
    people = {e.fleet: e.count for e in state.population_cargo or ()}
    entries = []
    for f in state.fleets:
        room = f.vc + f.vt * car.get(f.owner, 0) - f.cargo_mp - people.get(f.id, 0)
        if f.owner in car and f.id not in carriers and room > 0 and rng.random() < 0.25:
            entries.append(RobotCargo(f.id, rng.randint(1, room)))
    return replace(state, game=f"r8-{seed}", profile=PROFILE, robot_cargo=tuple(entries))


def robot_orders(rng, state, ident):
    """Lot de `capture_orders` (`test_cargaison_capture`), plus des chargements de robots (sur ses mondes robotisés
    surtout, ailleurs parfois : refus attendus) et des déchargements de robots, parfois avec des humains ou des robots
    émigrés vers le même monde."""
    orders = list(c4.capture_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    robotized = set(state.robots or ())
    carried = {e.fleet: e.count for e in state.robot_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident:
            continue
        here = worlds.get(f.world)
        own_robots = here is not None and here.owner == ident and f.world in robotized
        if (own_robots or rng.random() < 0.05) and rng.random() < 0.5:
            out.append(load_r(f"{ident.lower()}-r{len(out)}", ident, f.id,
                              None if rng.random() < 0.5 else rng.randint(1, 8)))
        if (carried.get(f.id) or rng.random() < 0.03) and rng.random() < 0.6:
            out.append(unload_r(f"{ident.lower()}-r{len(out)}", ident, f.id,
                                None if rng.random() < 0.5 else rng.randint(1, carried.get(f.id, 0) + 1)))
            sources = [w for w in state.worlds if w.owner == ident and w.id in robotized and f.world in w.links]
            if sources and rng.random() < 0.2:
                out.append(Order(f"{ident.lower()}-r{len(out)}", ident, Action.EMIGRATE_ROBOTS, sources[0].id,
                                 f.world, 1))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def foreign_info(report, orders):
    """Ordres qui dépendent d'une cargaison d'autrui non publiée : tirs (`test_cargaison_populations`), et ses
    déchargements de robots ou de populations sur un monde où un autre joueur a une flotte (robots déchargés
    concurrents, NBL-D140)."""
    secret = set(cargaison_populations.foreign_fire(report, orders))
    crowded = {f.world for f in report.foreign_fleets if f.owner is not None}
    own = {f.id: f.world for f in report.knowledge.own_fleets}
    secret |= {o.id for o in orders if o.action in (UR, UNLOAD) and own.get(o.subject) in crowded}
    secret |= {o.id for o in orders if o.action in (Action.EMIGRATE_ROBOTS, Action.EMIGRATE) and o.target in crowded}
    return secret


R8_KINDS = frozenset(("chargement_robots", "dechargement_robots", "perte_r_combat"))
# Contrôles de `test_cargaison_populations` à `test_cargaison_capture` qui ignorent les robots à bord : place (N seuls)
# et robots des mondes (sans « C x R » ni « D x R »). Comptés à part (`<clé>_tour_r8`) quand le tour porte une cargaison
# de robots ; `test_robotron_cargaison` les reprend. La prise par déchargement de `test_cargaison_capture` ignore les
# robots arrivés au même tour sur le monde (NBL-D204, et NBL-D234), rejoués par le point de reprise
# (`registre_robots_incoherent`).
C4_BLIND = ("partage_incoherent", "robots_incoherents", "partage_incoherent_c3", "ensemble_robotise_incoherent",
            "prise_incoherente")
# « monde_vide_apres_tir » (NBL-D149), pour les contrôles repris par `test_robotron_tirs`.
EMPTIED = frozenset(("monde_vide_apres_attaque", "monde_vide_apres_emigration_de_robots",
                     "monde_vide_apres_dechargement_de_robots", "monde_vide_apres_tir"))


def landing_kills(result):
    """Populations humaines tuées au poids 5 par des robots déchargés ou émigrés, par joueur (NBL-D142 et NBL-D219)."""
    kills = Counter()
    for e in result.events:
        if e.kind == "populations_tuees" and e.phase == "5":
            kills[e.player] += e.amount
    return kills


def without_landing_kills(result):
    """Le résultat sans le −1 de NBL-D142 (Empereur, Antiquaire), pour les contrôles de `test_cargaison_populations` à
    `test_cargaison_capture` et de `test_robotron_attaque` à `test_robotron_bombe`.

    Ceux-ci recomptent `populations_detruites` des autres classes d'après la bombe et la cargaison seules ; les
    populations tuées par des robots déchargés sont contrôlées à part (`_valid_result_robot_cargo`).
    """
    roles = {p.id: p.role for p in result.players}
    kills = {k: n for k, n in landing_kills(result).items() if roles[k] != "robotron"}
    if not kills:
        return result
    scores = []
    for score in result.scores:
        k = kills.get(score.player, 0)
        if not k:
            scores.append(score)
            continue
        motives = tuple((name, points + k) if name == "populations_detruites" else (name, points)
                        for name, points in score.motives)
        motives = tuple(m for m in motives if m != ("populations_detruites", 0))
        scores.append(replace(score, total=score.total + k, motives=motives))
    return replace(result, scores=tuple(scores))


class _LandingScoreView:
    """L'application, avec les rapports publiés au score de `without_landing_kills` (contrôles de
    `test_cargaison_populations` à `test_cargaison_capture`)."""

    def __init__(self, app, adjusted):
        self._app, self._scores = app, {s.player: s for s in adjusted.scores}

    def __getattr__(self, name):
        return getattr(self._app, name)

    def report(self, account):
        report = self._app.report(account)
        score = self._scores[report.knowledge.player]
        return replace(report, score=replace(report.score, delta=score.delta, total=score.total, motives=score.motives))


def check_turn(stats, state, result, app):
    """Contrôles de `test_cargaison_populations` à `test_cargaison_capture` (`test_cargaison_capture.check_turn`),
    puis ceux de `test_robotron_cargaison` sur un tour publié.

    Ceux de `test_cargaison_populations` à `test_cargaison_capture` qui ne voient pas les robots à bord (`C4_BLIND`)
    sont comptés à part sur les tours où des robots sont à bord, chargés ou déchargés ; ailleurs ils restent stricts.
    Registre recalculé (`_valid_result_robot_cargo` : ouverture, évènements, partage des pertes, points) ; partage des
    pertes (MP d'abord, place pleine) ; ensemble robotisé ; partage des chargements de non-convertis avec les robots à
    bord ; robots pris sur le monde chargé ; place MP + N + R ; chaque chargement sur un monde robotisé de l'auteur au
    poids 13, qui garde un robot ; chaque déchargement chez soi, chez un déclarant ou sur un monde neutre vide au
    poids 4 ; registre publié au seul propriétaire ; aucun évènement de cargaison de robots publié.
    """
    labels = [frame.phase for frame in result.phases]
    seen = Counter()
    adjusted = without_landing_kills(result)
    c4.check_turn(seen, state, adjusted, _LandingScoreView(app, adjusted) if adjusted is not result else app)
    stats["points_de_dechargement"] += sum(landing_kills(result).values())
    touched = bool(state.robot_cargo or result.robot_cargo) or any(e.kind in R8_KINDS for e in result.events)
    for key, n in seen.items():
        stats[f"{key}_tour_r8" if key in C4_BLIND and touched else key] += n
    # Ensemble robotisé : ouverture + prises (`test_robotron_attaque`, `test_robotron_emigration`,
    # `test_robotron_cargaison`) + robotisation de son monde par déchargement − mondes vidés − mondes bombés ; un monde
    # attaqué par son propriétaire et robotisé (`test_robotron_attaque`) compte aussi.
    expected = set(state.robots or ())
    for e in result.events:
        if e.kind in ("capture_robots", "robotisation_par_dechargement"):
            expected.add(e.subject)
        elif e.kind in EMPTIED:
            expected.discard(e.subject)
        elif e.kind == "monde_bombe":
            expected.discard(e.subject)
    attackers = {e.target: e.player for e in result.events if e.kind == "attaque_robots" and e.amount}
    for ident, player in attackers.items():
        if final(result, ident).owner == player and ident in result.robots:
            expected.add(ident)
    stats["ensemble_robotise_r8_incoherent"] += set(result.robots) != expected
    # Robots chargés au poids 13 : pris sur le monde, qui en garde au moins un (NBL-D137).
    before13 = {w.id: w for w in result.phases[labels.index("13") - 1].worlds}
    taken = Counter()
    for e in result.events:
        if e.kind == "chargement_robots":
            taken[e.target] += e.amount
    for ident, n in taken.items():
        stats["robots_charges_incoherents"] += (
            world(result, "13", ident).population != before13[ident].population - n
            or world(result, "13", ident).population < 1)
    # Partage des chargements de non-convertis (`test_cargaison_declarations`) avec les robots à bord : demande = min(x,
    # place après les MP, les non-convertis et les robots restés à bord) ; les robots se chargent après (NBL-D137).
    frame13 = result.phase("13")
    worlds13, fleets13 = {w.id: w for w in frame13.worlds}, {f.id: f for f in frame13.fleets}
    aboard = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    aboard.update({e.fleet: e.count for e in state.robot_cargo or ()})
    for e in result.events:
        if e.kind in ("dechargement_populations", "dechargement_robots"):
            aboard[e.subject] -= e.amount
    loads = {e.subject: e for e in result.events if e.kind == "chargement_populations"}
    for o in app._publication._resolved[result.turn].batch.orders:
        if o.action is not LOAD or o.subject not in loads:
            continue
        e, f = loads[o.subject], fleets13[o.subject]
        room = f.vc + f.vt * {p.id: p.car for p in result.players}[f.owner] - f.cargo_mp - aboard[f.id]
        request = min(room, o.amount if o.amount is not None else room)
        stats["partage_r8_incoherent"] += e.amount > request or (
            e.amount < request and worlds13[e.target].population != 1)
    # Une flotte qui perd des robots ou des non-convertis a perdu toutes ses MP, et garde autant de populations (N + R)
    # que sa place (NBL-D139).
    after_14 = {f.id: f for f in result.phase("14").fleets}
    lost = Counter()
    for e in result.events:
        if e.kind in ("perte_n_combat", "perte_r_combat"):
            lost[e.subject] += e.amount
    at_14 = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    at_14.update({e.fleet: e.count for e in state.robot_cargo or ()})
    for e in result.events:
        if e.kind in ("chargement_robots", "chargement_populations"):
            at_14[e.subject] += e.amount
        elif e.kind in ("dechargement_robots", "dechargement_populations"):
            at_14[e.subject] -= e.amount
    car = {p.id: p.car for p in result.players}
    for ident in lost:
        f = after_14[ident]
        stats["partage_robots_incoherent"] += (f.cargo_mp != 0
                                               or at_14[ident] - lost[ident] != f.vc + f.vt * car[f.owner])
    owners = {f.id: f.owner for f in result.final.fleets}
    before5 = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    # Registre du poids 1 : celui de l'ouverture avec les déclarations du lot gelé (« DP », « NDP »).
    grants = set(result.population_unloading_grants or ())
    for e in result.events:
        if e.kind == "chargement_robots":
            stats["chargements_robots"] += 1
            w = world(result, "13", e.target)
            stats["chargement_robots_incoherent"] += w.owner != e.player or w.population < 1
        elif e.kind == "dechargement_robots":
            stats["dechargements_robots"] += 1
            w = before5[e.target]
            ok = w.owner == e.player or (w.owner, e.player) in grants or (w.owner is None and not w.population)
            stats["dechargement_robots_incoherent"] += not ok
            stats["dechargements_robots_chez_autrui"] += w.owner not in (None, e.player)
            stats["dechargements_robots_monde_vide"] += w.owner is None
        elif e.kind == "perte_r_combat":
            stats["robots_perdus_en_combat"] += e.amount
        elif e.kind == "monde_vide_apres_dechargement_de_robots":
            stats["mondes_vides_par_dechargement"] += 1
    cars = {p.id: p.car for p in result.players}
    people = Counter({e.fleet: e.count for e in result.population_cargo or ()})
    fleets = {f.id: f for f in result.final.fleets}
    for e in result.robot_cargo or ():
        f = fleets.get(e.fleet)
        stats["robots_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + people[e.fleet] + e.count > f.vc + f.vt * cars[f.owner])
    for p in state.players:
        report = app.report("c-" + p.id)
        stats["registre_robots_publie_incoherent"] += not robot_cargo_report_matches(
            report.knowledge, tuple(e for e in result.robot_cargo or () if owners.get(e.fleet) == p.id))
        published = repr(asdict(report))
        stats["fuite_robots"] += any(kind in published for kind in (
            "chargement_robots", "dechargement_robots", "perte_r_combat"))
        stats["fuite_robots"] += any(type(f) is OwnRobotFleet for f in report.foreign_fleets)


if __name__ == "__main__":
    unittest.main()
