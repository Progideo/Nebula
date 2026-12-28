"""Charger, transporter et décharger des non-convertis, et le combat d'une flotte chargée (NBL-D108 à NBL-D118).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]`, ordres « F_f C (x) N » et « F_f D (x) N », propriétaire du
monde), § IV.3.5 p. 18 (place : 1 par VC, CAR par VT), § IV.6 p. 21 (au plus 10 au-delà de la limite), § VIII.1 pp.
46–47 (déchargement au poids 5 compté comme émigration ; chargement au poids 13, MP d'abord). NBL-D108 à NBL-D113. §
VII.1.2 pp. 36–38 (la cargaison, « nombre de MP et de pop transportes », entre dans la défense ; exemple de Miria et
GASKOR), § VI.1, § VI.3, § VI.5 (points des populations détruites), § VII.4 p. 44 (seules les flottes vides sont
capturées). NBL-D114 à NBL-D118.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import OwnPopulationFleet, carried_population
from nebula.partie.report_matches import population_cargo_report_matches
from nebula.partie.turn_records import TurnFlowError
from nebula.regles.orders import COMBAT_ACTIONS, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import BombLedger, Fleet, PopulationCargo
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles import test_robotron_bombe as robotron_bombe, test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de `test_robotron_bombe` : M0 (Robotron M) et P0 (Empereur P) robotisés ; E0 (Empereur E), J0 et K0 (Robotrons J
# et K) humains, 10 habitants, plafond 20 ; N neutre (8 humains). CAR 1 pour tous. Liaisons : M0–E0, M0–J0, M0–N, E0–N,
# E0–P0, N–K0.
STATE = replace(robotron_bombe.STATE, game="cargaison-populations", profile=PROFILE, population_cargo=())


def setup(*fleets, cargo=(), bombs=(), state=STATE, **worlds):
    state = robotron_robots.setup(*fleets, state=state, **worlds)
    return replace(state, bombs=BombLedger(tuple(sorted(bombs)), ()),
                   population_cargo=tuple(PopulationCargo(f, n) for f, n in sorted(cargo)))


def with_car(state, ident, car):
    return avec(state, players=tuple(replace(p, car=car) if p.id == ident else p for p in state.players))


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def load(ident, player, fleet, amount=None):
    return Order(ident, player, LOAD, fleet, None, amount)


def unload(ident, player, fleet, amount=None):
    return Order(ident, player, UNLOAD, fleet, None, amount)


def cargo(result):
    return {e.fleet: e.count for e in result.population_cargo}


def population(result, phase, ident):
    return next(w.population for w in result.phase(phase).worlds if w.id == ident)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def reason(result, ident):
    return next(o.reason for o in result.outcomes if o.id == ident)


# --- Tirage : cargaison ajoutée aux générateurs de `test_robotron_combat` à `test_robotron_bombe`


def cargo_state(rng, seed):
    """Départ de `bomb_state` (`test_robotron_bombe`) avec des non-convertis à bord d'une flotte possédée sur trois.

    Les porteuses de bombe restent vides (NBL-D113) ; la quantité tient dans la place restante après les MP.
    """
    state = robotron_bombe.bomb_state(rng, seed)
    car = {p.id: p.car for p in state.players}
    carriers = set(state.bombs.fleets)
    entries = []
    for f in state.fleets:
        room = f.vc + f.vt * car.get(f.owner, 0) - f.cargo_mp
        if f.owner in car and f.id not in carriers and room > 0 and rng.random() < 0.35:
            entries.append(PopulationCargo(f.id, rng.randint(1, room)))
    return replace(state, game=f"c1-{seed}", profile=PROFILE, population_cargo=tuple(entries))


def cargo_orders(rng, state, ident):
    """Lot de `test_robotron_bombe` puis chargements et déchargements tirés de l'instantané, sans filtre de tranche.

    Une flotte charge deux fois sur cinq (n'importe où : refus compris) et une flotte chargée décharge une
    fois sur deux ; quantité absente une fois sur deux, parfois au-delà de la cargaison.
    """
    orders = list(robotron_bombe.bomb_orders(rng, state, ident))
    if rng.random() < 0.5:
        orders = rng.sample(orders, min(len(orders), rng.randint(0, 3)))
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident:
            continue
        if rng.random() < 0.4:
            out.append(load(f"{ident.lower()}-c{len(out)}", ident, f.id,
                            None if rng.random() < 0.5 else rng.randint(1, 15)))
        if (f.id in carried or rng.random() < 0.03) and rng.random() < 0.5:
            out.append(unload(f"{ident.lower()}-c{len(out)}", ident, f.id,
                              None if rng.random() < 0.5 else rng.randint(1, carried.get(f.id, 0) + 2)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def combat_orders(rng, state, ident):
    """Le lot de `cargo_orders`, plus des tirs sur les flottes chargées d'autrui (directs ou
    conditionnels, tirés de l'instantané : le dépôt juge sur le rapport publié) et des sondages et cessions
    de vaisseaux de ses flottes chargées, parfois au-delà de la place."""
    orders = list(cargo_orders(rng, state, ident))
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    own = [f for f in state.fleets if f.owner == ident]
    busy = {o.subject for o in orders}
    out = []
    for f in own:
        if f.id in busy or not f.vc + f.vt:
            continue
        targets = [g for g in state.fleets if g.world == f.world and g.owner not in (None, ident) and g.vc + g.vt]
        loaded = [g for g in targets if carried.get(g.id)]
        if (loaded or targets) and rng.random() < 0.5:
            g = rng.choice(loaded or targets)
            action = Action.FIRE if rng.random() < 0.7 else Action.CONDITIONAL_FIRE
            out.append(Order(f"{ident.lower()}-t{len(out)}", ident, action, f.id, g.id))
            continue
        if carried.get(f.id) and rng.random() < 0.5:
            others = [g for g in own if g.id != f.id and g.world == f.world]
            roll = rng.random()
            if roll < 0.4 and f.vc:
                out.append(Order(f"{ident.lower()}-s{len(out)}", ident, Action.PROBE_VC, f.id,
                                 rng.choice(next(w for w in state.worlds if w.id == f.world).links)))
            elif others and (f.vc or f.vt):
                ship = Action.TRANSFER_VC if f.vc and (not f.vt or rng.random() < 0.5) else Action.TRANSFER_VT
                most = f.vc if ship is Action.TRANSFER_VC else f.vt
                out.append(Order(f"{ident.lower()}-x{len(out)}", ident, ship, f.id, rng.choice(others).id,
                                 rng.randint(1, most)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def foreign_fire(report, orders):
    """Tirs sur une flotte d'autrui : sa cargaison n'est pas publiée (p. 52, `[?]`, NBL-D112)."""
    foreign = {f.id for f in report.foreign_fleets}
    return {o.id for o in orders if o.action in COMBAT_ACTIONS and o.target in foreign}


CARGO_KILL = "populations_detruites_en_cargaison"
r5_MOTIVE = "populations_detruites"


def without_cargo_kills(result):
    """Le résultat sans les points des populations transportées détruites (NBL-D116), pour les contrôles de
    `test_robotron_bombe`.

    `test_robotron_bombe` recompte `populations_detruites` d'après les seules bombes (autres classes) ou attaques et
    émigrations de robots (Robotron) ; `test_cargaison_populations` y ajoute les populations transportées détruites,
    contrôlées à part.
    """
    roles = {p.id: p.role for p in result.players}
    kills = Counter()
    for e in result.events:
        if e.kind == CARGO_KILL:
            kills[e.player] += e.amount
    if not kills:
        return result
    scores = []
    for score in result.scores:
        k = kills[score.player]
        if not k:
            scores.append(score)
            continue
        change = 2 * k if roles[score.player] == "robotron" else -k
        motives = tuple((name, points - change) if name == r5_MOTIVE else (name, points)
                        for name, points in score.motives)
        if roles[score.player] != "robotron":
            motives = tuple(m for m in motives if m != (r5_MOTIVE, 0))
        scores.append(replace(score, total=score.total - change, motives=motives))
    return replace(result, scores=tuple(scores))


class _ScoreView:
    """Les rapports publiés, avec le score du résultat sans les points de NBL-D116 (contrôles de
    `test_robotron_attaque` à `test_robotron_bombe`)."""

    def __init__(self, app, adjusted):
        self._app, self._scores = app, {s.player: s for s in adjusted.scores}

    def report(self, account):
        report = self._app.report(account)
        score = self._scores[report.knowledge.player]
        return replace(report, score=replace(report.score, delta=score.delta, total=score.total, motives=score.motives))


def check_turn(stats, state, result, app):
    """Contrôles de `test_cargaison_populations` sur un tour publié, puis ceux de `test_robotron_bombe` (et, sans
    bombe, de `test_robotron_emigration`).

    Cargaison finale = ouverture − déchargements + chargements − pertes du combat ; place respectée (MP +
    non-convertis) ; un habitant reste sur chaque monde chargé ; populations perdues seulement quand les MP
    sont toutes perdues (NBL-D115) ; points des populations détruites (NBL-D116) ; chaque joueur ne voit que sa
    propre cargaison (NBL-D112, NBL-D118).
    """
    adjusted = without_cargo_kills(result)
    robotron_bombe.check_turn(stats, state, adjusted, _ScoreView(app, adjusted) if adjusted is not result else app)
    expected = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    lost, killed = Counter(), Counter()
    for e in result.events:
        if e.kind == "dechargement_populations":
            expected[e.subject] -= e.amount
            stats["dechargements_populations"] += 1
        elif e.kind == "chargement_populations":
            expected[e.subject] += e.amount
            stats["chargements_populations"] += 1
            stats["monde_vide_par_chargement"] += population(result, "13", e.target) < 1
        elif e.kind == "perte_n_combat":
            expected[e.subject] -= e.amount
            lost[e.subject] += e.amount
        elif e.kind == CARGO_KILL:
            killed[e.player] += e.amount
    opening = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    loaded_13 = Counter(opening)
    for e in result.events:
        if e.kind == "dechargement_populations":
            loaded_13[e.subject] -= e.amount
        elif e.kind == "chargement_populations":
            loaded_13[e.subject] += e.amount
    stats["sondages_cessions_de_flotte_chargee"] += sum(
        opening[e.subject] > 0 for e in result.events
        if e.kind == "sondage_vc" or e.kind.startswith("transfert_vc") or e.kind.startswith("transfert_vt"))
    fired_at = {e.target for e in result.events if e.kind == "tir_flotte"}
    concentrated = {e.subject for e in result.events if e.kind == "tir_concentre"}
    stats["tirs_sur_flotte_chargee"] += len({t for t in fired_at | concentrated if loaded_13[t] > 0})
    stats["populations_perdues_en_combat"] += sum(lost.values())
    stats["pertes_populations_incoherentes"] += sum(lost.values()) != sum(killed.values())
    after_14 = {f.id: f for f in result.phase("14").fleets}
    cars = {p.id: p.car for p in result.players}
    for ident in lost:
        # Les MP sont perdues d'abord ; la flotte garde autant de populations que sa place (NBL-D115).
        f = after_14[ident]
        stats["partage_incoherent"] += f.cargo_mp != 0 or loaded_13[ident] - lost[ident] != f.vc + f.vt * cars[f.owner]
    final = cargo(result) if result.population_cargo is not None else None
    stats["cargaison_incoherente"] += final != {k: n for k, n in expected.items() if n}
    fleets = {f.id: f for f in result.final.fleets}
    for ident, count in (final or {}).items():
        f = fleets.get(ident)
        stats["cargaison_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + count > f.vc + f.vt * cars[f.owner])
    owners = {f.id: f.owner for f in result.final.fleets}
    roles = {p.id: p.role for p in state.players}
    bomb_humans = Counter()
    for e in result.events:
        if e.kind == "populations_tuees_par_bombe":
            bomb_humans[e.player] += e.amount
        elif e.kind == "populations_tuees" and e.phase == "5" and result.robot_cargo is None:
            # −1 par humain tué par des robots émigrés (Empereur, Antiquaire) (NBL-D219). Dès `test_robotron_cargaison`,
            # `test_robotron_cargaison.without_landing_kills` retire ces points avant ce contrôle.
            bomb_humans[e.player] += e.amount
    for p in state.players:
        report = app.report("c-" + p.id)
        stats["cargaison_publiee_incoherente"] += not population_cargo_report_matches(
            report.knowledge, tuple(e for e in result.population_cargo or () if owners.get(e.fleet) == p.id))
        published = repr(asdict(report))
        stats["fuite_cargaison"] += any(kind in published for kind in (
            "chargement_populations", "dechargement_populations", "perte_n_combat", CARGO_KILL))
        stats["fuite_cargaison"] += any(type(f) is OwnPopulationFleet for f in report.foreign_fleets)
        if roles[p.id] != "robotron":
            # −1 par population transportée détruite, avec les humains tués par sa bombe (NBL-D99, NBL-D116).
            got = dict(result.score(p.id).motives).get(r5_MOTIVE)
            stats["points_cargaison_incoherents"] += got != (-(killed[p.id] + bomb_humans[p.id]) or None)
        stats["points_cargaison"] += killed[p.id]


# --- Profil et instantané ----------------------------------------------------------------------------------


# --- Règles chiffrées --------------------------------------------------------------------------------------


class RulesTests(unittest.TestCase):
    def test_load_fills_the_hold_at_phase_13(self):
        # § IV.3.5 : 3 VC + 2 VT à CAR 1 portent 5 ; E0 passe de 10 à 5 au poids 13.
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(load("c", "E", "FE"), state=state)
        self.assertEqual(cargo(result), {"FE": 5})
        self.assertEqual((population(result, "11", "E0"), population(result, "13", "E0")), (10, 5))
        self.assertEqual(kinds(result, "chargement_populations"), [("FE", "E", "E0", 5)])
        # La croissance de fin de tour vaut pour la seule population du monde : même fin qu'un monde de 5
        # habitants sans chargement ; la cargaison ne travaille ni ne croît (NBL-D111).
        five = finish(state=setup(war("FE", "E", "E0", 3, 2, True), E0={"population": 5}))
        self.assertEqual(population(result, "mise_au_point", "E0"), population(five, "mise_au_point", "E0"))


# --- Visibilité, brouillons, déroulé -----------------------------------------------------------------------


def laden(ident, owner, at, vc, vt=0, mp=0, peaceful=False):
    return Fleet(ident, owner, at, vc, vt, mp, peaceful)


def gaskor(shooter="K", att=4, people=7, mp=5):
    """Exemple de R02 p. 38 : F_258 de GASKOR [12]=4+13T à CAR 2, visée par les 18 VC de Miria (CAtt 67).

    Ici FE d'E (DEF 1, CAR 2) porte `mp` MP et `people` non-convertis ; FX, 18 VC de `shooter` (ATT 4, CAtt 67).
    """
    state = setup(laden("FE", "E", "E0", 4, 13, mp), war("FX", shooter, "E0", 18),
                  cargo=(("FE", people),) if people else ())
    state = with_car(state, "E", 2)
    return avec(state, players=tuple(replace(p, att=att) if p.id == shooter else p for p in state.players))


def motive(result, ident, name="populations_detruites"):
    return dict(result.score(ident).motives).get(name)


class CombatTests(unittest.TestCase):
    """Combat d'une flotte chargée de populations (NBL-D115, NBL-D116)."""


    def test_fleeing_loaded_fleet(self):
        # VII.1.6 : la défense d'une flotte qui fuit est divisée par deux, après la cargaison. FE (3 VC + 2 VT,
        # 5 non-convertis) fuit vers N : CD = 0,88 ; n = 1, 1 VC détruit ; place 4, un non-converti perdu.
        state = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 5),))
        result = finish(Order("m", "E", Action.MOVE, "FE", "N"), Order("t", "K", Action.FIRE, "FK", "FE"),
                        state=state)
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.world, fe.vc, fe.vt), ("N", 2, 2))
        self.assertEqual(cargo(result), {"FE": 4})


class VisibilityTests(unittest.TestCase):
    def test_only_the_owner_sees_the_cargo(self):
        # `F_8 [4N]=3T` pour soi ; `[?]=3` pour les autres, ici sans cargaison publiée (NBL-D112).
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FK", "K", "E0", 1, 0, True))
        result = finish(load("c", "E", "FE"), state=state)
        own = robotron_robots.report_of(state, result, "E")
        fe = next(f for f in own.knowledge.own_fleets if f.id == "FE")
        self.assertIsInstance(fe, OwnPopulationFleet)
        self.assertEqual(carried_population(fe), 5)
        self.assertTrue(population_cargo_report_matches(own.knowledge, result.population_cargo))
        foreign = robotron_robots.report_of(state, result, "K")
        published = repr(asdict(foreign))
        self.assertNotIn("population=5", published)
        self.assertNotIn("chargement_populations", published)
        self.assertFalse(any(isinstance(f, OwnPopulationFleet) for f in foreign.foreign_fleets))
        self.assertTrue(population_cargo_report_matches(foreign.knowledge, ()))
        with self.assertRaisesRegex(ValueError, "cargaison_populations_publiee_invalide"):
            OwnPopulationFleet(*(getattr(fe, n) for n in ("id", "world", "vc", "vt", "cargo_mp", "peaceful")), 0)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FE", "E", "E0", 3, 2, True))
        now = [H - TICK]
        app = robotron_combat.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (load("c", "E", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.population_cargo, (PopulationCargo("FE", 5),))
        plan = DrawPlan(batch.reference, DRAW_VERSION, tuple(
            PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = capture(app, {4: plan})
        restored, plans = restore(payload, lambda: H)
        self.assertEqual(capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resoudre(state, batch.engine_batch, seeded_draws(4)), result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_cargo":[{"count":5,"fleet":"FE"}]'
        self.assertIn(original, text)
        nxt = robotron_combat.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "cargaison_populations_differente_du_resultat"):
            restored.open(replace(nxt, population_cargo=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        fe = next(f for f in restored.report("compte-e").knowledge.own_fleets if f.id == "FE")
        self.assertEqual(carried_population(fe), 5)
        # Tour suivant : 2 déchargés depuis le rapport publié.
        self.assertIsNotNone(restored.submit("compte-e", 5, (unload("d", "E", "FE", 2),)).receipt)


if __name__ == "__main__":
    unittest.main()
