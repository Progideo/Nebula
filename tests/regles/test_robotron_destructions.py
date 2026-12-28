"""Premier lot du Robotron : profil `robotron-destructions/1`.

R02 § VI.5 p. 31 (points du Robotron : « 2 points par vaisseau détruit »),
§ IV.3.2–3 pp. 16–17 (ATT et DEF au plus 10 pour « les autres personnages »),
§ VIII.1 p. 47 (combats au poids 14, points à la mise au point) ; NBL-D67.
Base `trajet-ordinaire/1`.
"""

from collections import Counter
from dataclasses import asdict, replace
import random
import unittest

from nebula.ecrans.report_html import _MOTIVES, _report
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet, TotalFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.order_choices import choices
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import following_snapshot
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_missionnaire_possession import dossier as missionary_dossier


PROFILE = COMPLETE_PROFILE
MOTIVE, TRACE = "vaisseaux_detruits", "destruction_du_robotron"
FIRE, CFIRE = Action.FIRE, Action.CONDITIONAL_FIRE


def world(ident, links, owner=None, cap=10):
    population = 10 if owner else 0
    return World(ident, links, (1, 2), owner, population, cap, 3, 9, 0, 0)


# R et S sont Robotrons, E est Empereur. N est neutre.
WORLDS = (
    world("R0", ("R1", "N"), "R"), world("R1", ("E0", "R0"), "R", cap=20),
    world("N", ("E0", "R0")), world("E0", ("R1", "N"), "E"),
)
PLAYERS = (ObservationResearchPlayer("R", "robotron", 0, 1, 3, 1, 40), ObservationResearchPlayer("S", "robotron", 0, 1, 3, 1),
           ObservationResearchPlayer("E", "empereur", 0, 1, 3, 1, 7))
STATE = etat(
    "robotrons", 4, "r4", PROFILE, 12, PLAYERS, WORLDS,
    (Fleet("FR", "R", "R0", 6, 0, 0), Fleet("FS", "S", "N", 1, 0, 0), Fleet("FE", "E", "R0", 5, 0, 0)),
)
R_FIRES_E = Order("r-tir", "R", FIRE, "FR", "FE")


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE, draw=fixed_draw):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def motives(result, player):
    return dict(result.score(player).motives)


def lost(result, fleet):
    return {e.kind: e.amount for e in result.events if e.subject == fleet and e.kind.startswith("perte_")}


def following(state, result, revision):
    return following_snapshot(state, result, revision)


def as_emperors(state):
    """Le même instantané dans la base, chaque Robotron joué en Empereur."""
    return avec(state, profile=COMPLETE_PROFILE, players=tuple(
        replace(p, role="empereur") if p.role == "robotron" else p for p in state.players))


def fleets(*items, state=STATE):
    return avec(state, fleets=items)


class ProfileTests(unittest.TestCase):


    def test_robotron_combat_levels_follow_r02_maxima(self):
        for field in ("att", "defence"):
            with self.subTest(field=field):
                finish(state=avec(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "R" else p
                                                          for p in PLAYERS)))
                with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
                    finish(state=avec(STATE, players=tuple(replace(p, **{field: 11}) if p.id == "R" else p
                                                              for p in PLAYERS)))

    def test_label(self):
        self.assertEqual(_MOTIVES[MOTIVE], "Vaisseaux détruits")


class PointsTests(unittest.TestCase):


    def test_everything_but_robotron_scores_is_the_route_profile(self):
        orders = (R_FIRES_E, Order("e-emigre", "E", Action.EMIGRATE, "E0", "N", 3))
        result, base = finish(*orders), finish(*orders, state=as_emperors(STATE))
        self.assertEqual((result.final, result.draws, result.outcomes, result.phases[:-1]),
                         (base.final, base.draws, base.outcomes, base.phases[:-1]))
        self.assertEqual(tuple(e for e in result.events if e.kind != TRACE), base.events)
        self.assertEqual(result.score("E"), base.score("E"))

    def test_replay_and_input_order_give_the_same_result(self):
        orders = (R_FIRES_E, Order("e-cond", "E", CFIRE, "FE", "FR"), Order("s-va", "S", Action.MOVE, "FS", "E0"))
        self.assertEqual(finish(*orders), finish(*reversed(orders)))

    def test_motive_is_published_at_zero_without_destruction(self):
        result = finish()
        for robotron in ("R", "S"):
            self.assertEqual(motives(result, robotron), {
                MOTIVE: 0, "mondes_robotises": 0, "populations_detruites": 0, "bombes_larguees": 0, "industries_detruites": 0})
        self.assertEqual(result.score("R").total, 40)


def report_view(ident, state):
    """Rapport publié du tour précédent de la base des trajets, cohérent avec l'instantané."""
    player = next(p for p in state.players if p.id == ident)
    seen = {w.id for w in state.worlds if w.owner == ident} | {f.world for f in state.fleets if f.owner == ident}
    worlds = {w.id: w for w in state.worlds}
    intel = []
    for w in state.worlds:
        if w.id in seen:
            intel.append(WorldIntel(w.id, state.turn - 1, w.links, w.coordinates if w.owner == ident else None,
                                    WorldDetails(w.owner, w.population, w.cap, w.industries, w.mp,
                                                 w.mining_capacity, w.vp, w.vi)))
        elif any(w.id in worlds[s].links for s in seen):
            intel.append(WorldIntel(w.id))
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == ident)
    foreign = tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt) for f in state.fleets
                    if f.owner != ident and f.world in seen)
    return rapport(Knowledge(state.game, ident, state.turn - 1, player.dep, tuple(intel), own), foreign)


def open_game(state):
    reports = tuple(report_view(p.id, state) for p in state.players)
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports,
                    clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


class DepositTests(unittest.TestCase):
    def test_deposit_accepts_the_robotron_fire_and_the_draft_offers_it(self):
        app = open_game(STATE)
        for action in (FIRE, CFIRE):
            with self.subTest(action=action):
                accepted = app.submit("compte-r", 4, (Order("r-tir", "R", action, "FR", "FE"),))
                self.assertIsNotNone(accepted.receipt, accepted.review.diagnostics)
        view = report_view("R", STATE)
        options = {o.action for o in choices(view.knowledge, "R0", PROFILE, foreign_fleets=view.foreign_fleets)}
        self.assertEqual({FIRE, CFIRE} & options, {FIRE, CFIRE})


class PublicationTests(unittest.TestCase):
    def test_private_report_labels_the_motive_and_nothing_leaks(self):
        result = finish(R_FIRES_E)
        own = PublishedReport._from_candidate(project_report(result, report_view("R", STATE).knowledge))
        self.assertIn("Vaisseaux détruits · +6", _report(own, lambda ident: "#" + ident))
        other = PublishedReport._from_candidate(project_report(result, report_view("E", STATE).knowledge))
        self.assertNotIn(MOTIVE, repr(asdict(other)))
        self.assertNotIn(TRACE, repr(asdict(own)) + repr(asdict(other)))
        # Le rapport de l'Empereur est celui de la base, Robotron joué en Empereur.
        base = finish(R_FIRES_E, state=as_emperors(STATE))
        self.assertEqual(other, PublishedReport._from_candidate(
            project_report(base, report_view("E", as_emperors(STATE)).knowledge)))


def dossier():
    start = missionary_dossier()
    return avec(start, players=tuple(replace(p, role="robotron") if p.role == "missionnaire" else p
                                        for p in start.players))


# --- Fuzz multi-tours -------------------------------------------------------------------------------

def fuzz_state(rng, seed):
    """Petite galaxie : deux Robotrons, un Empereur et un Antiquaire, flottes souvent en orbite commune."""
    count = rng.randint(4, 7)
    ids = [f"W{i}" for i in range(count)]
    links = {w: set() for w in ids}
    for i, w in enumerate(ids):
        other = ids[(i + 1) % count]
        links[w].add(other)
        links[other].add(w)
    for _ in range(rng.randint(0, count)):
        a, b = rng.sample(ids, 2)
        links[a].add(b)
        links[b].add(a)
    owners = ["R", "S", "E", "A"]
    rng.shuffle(owners)
    worlds = []
    for i, w in enumerate(ids):
        owner = owners[i] if i < len(owners) and rng.random() < 0.9 else None
        population = rng.randint(2, 25) if owner else rng.choice((0, 0, rng.randint(1, 10)))
        worlds.append(World(w, tuple(sorted(links[w])), (i, 2 * i), owner, population, 30,
                            rng.randint(0, 6) if owner else 0, rng.randint(0, 12), 0, 0))
    players = tuple(ObservationResearchPlayer(ident, role, 0, 1, 3, 1, rng.randint(0, 50), rng.randint(1, 10), rng.randint(1, 10))
                    for ident, role in (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire")))
    arenas = rng.sample(ids, min(len(ids), rng.randint(1, 3)))
    fleet_list = []
    for ident in ("R", "S", "E", "A"):
        for n in range(rng.randint(1, 3)):
            vc, vt = rng.randint(1, 30), rng.choice((0, 0, rng.randint(1, 3)))
            fleet_list.append(Fleet(f"F{ident}{n}", ident, rng.choice(arenas) if rng.random() < 0.8
                                    else rng.choice(ids), vc, vt, rng.randint(0, vc)))
    return etat(f"robotrons-{seed}", 3, "v3", PROFILE, 30, players, tuple(worlds), tuple(fleet_list))


def fuzz_orders(rng, state):
    """Ordres de tous les joueurs, tirés ensemble pour rester le plus souvent dans la base.

    La base `trajet-ordinaire/1` n'admet par orbite qu'un tir ou un échange entre deux flottes,
    sans fuite de la cible ni flotte vidée (limites communes à toutes les classes). Une fois sur
    dix, un monde reçoit des tirs sans ces précautions, pour recetter la parité de ces refus.

    Biais assumé : le filtre `b.vc + b.vt > 3 * (a.vc + a.vt) + 2` ne garde, neuf fois sur dix,
    que des cibles plus de trois fois plus grosses que le tireur, qui survivent au tir. Ce
    générateur recette la parité avec la base, pas la fréquence des refus : sans ce filtre,
    58 % à 72 % des lots contenant un tir accepté d'un Robotron lèvent à la résolution
    (surtout `combat_flotte_detruite_hors_tranche`), à l'identique dans la base
    (docs/archives/robotron.md, recette de R1).
    """
    worlds = {w.id: w for w in state.worlds}
    orders, engaged = {p.id: [] for p in state.players}, set()
    count = Counter()

    def new(ident, action, subject, target=None, amount=None):
        count[ident] += 1
        orders[ident].append(Order(f"{ident.lower()}-{count[ident]}", ident, action, subject, target, amount))

    live = [f for f in state.fleets if f.vc + f.vt]
    for w in sorted({f.world for f in live}):
        here = [f for f in live if f.world == w]
        pairs = [(a, b) for a in here for b in here if a.owner != b.owner]
        if not pairs or rng.random() < 0.3:
            continue
        careless = rng.random() < 0.1
        if not careless:
            pairs = [(a, b) for a, b in pairs if b.vc + b.vt > 3 * (a.vc + a.vt) + 2]
            if not pairs:
                continue
        for shooter, target in rng.sample(pairs, 3 if careless and len(pairs) >= 3 else 1):
            new(shooter.owner, rng.choice((FIRE, FIRE, CFIRE)), shooter.id, target.id)
            engaged |= {shooter.id, target.id}
            if rng.random() < 0.4 and (careless or shooter.vc + shooter.vt > 3 * (target.vc + target.vt) + 2):
                new(target.owner, rng.choice((FIRE, CFIRE)), target.id, shooter.id)
    for f in live:
        if f.id in engaged:
            continue
        mates = [g for g in live if g.world == f.world and g.owner == f.owner and g.id != f.id
                 and g.id not in engaged]
        roll = rng.random()
        if roll < 0.3:
            new(f.owner, Action.MOVE, f.id, rng.choice(worlds[f.world].links))
        elif mates and roll < 0.45 and f.vc:
            new(f.owner, Action.TRANSFER_VC, f.id, rng.choice(mates).id, rng.randint(1, f.vc))
    for w in state.worlds:
        if w.owner is None:
            continue
        if w.population > 1 and rng.random() < 0.3:
            new(w.owner, Action.EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, w.population - 1))
        docked = [f for f in state.fleets if f.owner == w.owner and f.world == w.id]
        if docked and w.industries and rng.random() < 0.3:
            new(w.owner, Action.BUILD_VC, w.id, rng.choice(docked).id, rng.randint(1, 3))
    return {ident: tuple(items) for ident, items in orders.items()}


def submit_with_retry(app, ident, orders, turn):
    account = "compte-" + ident.lower()
    first = app.submit(account, turn, orders)
    if first.receipt is not None:
        return orders
    flagged = {i for d in first.review.diagnostics if d.severity == "erreur" for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    return kept if kept and app.submit(account, turn, kept).receipt is not None else ()


def outcome(state, orders, seed):
    def draw(key, bound):
        return random.Random(repr((seed, key))).randrange(bound)
    try:
        return finish(*orders, state=state, draw=draw), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, f"{type(error).__name__}:{error}"


if __name__ == "__main__":
    unittest.main()
