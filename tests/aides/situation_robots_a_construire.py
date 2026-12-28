"""Situation partagée : un Robotron construit des robots et les transforme (NBL-D77 à NBL-D81).

R02 § VI.5.1 p. 32 (`M_m C x R` : 1 UP par robot ; `M_m T x R I` : x/12 industries ; `M_m T x R F_f`, `VI`, `VP` :
x/2 vaisseaux ; « le robotron est le seul à pouvoir à l'inverse construire des VC à partir de ses robots »), §
III.1.5 pp. 7–8 (seul un Robotron construit des robots, après avoir détruit toutes les populations humaines du monde
: robots et humains ne coexistent pas), § VII.4 p. 44 (un monde sans population est neutre), § VIII.1 pp. 46–47
(robots construits et transformés au poids 3, « également comptés comme étant émigrés » au poids 5, industries au
poids 6). NBL-D77 à NBL-D81.
"""

from collections import Counter
from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, ROBOT_TRANSFORMS, Action, Order
from nebula.regles.state import MiningWorld
from tests.aides.parties import avec
from tests.regles import test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
C, VC, VI, VP, IND = (Action.BUILD_ROBOTS, Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP,
                      Action.ROBOTS_TO_INDUSTRY)
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont
# les mondes humains des Robotrons J et K ; E0 celui de l'Empereur E ; N neutre.
STATE = replace(robotron_robots.STATE, game="robotrons-construction", profile=PROFILE)


def setup(*fleets, state=STATE, robots=(), **worlds):
    return robotron_robots.setup(*fleets, state=state, robots=robots, **worlds)


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def world(result, ident):
    return robotron_robots.world(result, ident)


def fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


def order(ident, player, action, subject, target=None, amount=None):
    return Order(ident, player, action, subject, target, amount)


def m(ident, action, amount, target=None, subject="M0"):
    return order(ident, "M", action, subject, target, amount)


# --- Tirage : ordres de robots ajoutés aux générateurs de `test_robotron_combat` et `test_robotron_robots`


def construction_state(rng, seed):
    """Départ de `robot_state` (`test_robotron_robots`), Robotrons plus souvent propriétaires de mondes robotisés
    industriels.

    Une fois sur deux, un monde robotisé d'un Robotron reçoit des robots en plus (jusqu'à 40), des
    industries et des MP, pour que les transformations en industries (12 robots) et les constructions
    aient lieu ; la réserve des mines robotisées industrielles (NBL-D76) est préservée.
    """
    state = robotron_robots.robot_state(rng, seed)
    roles = {p.id: p.role for p in state.players}
    robots = set(state.robots)
    worlds = []
    for w in state.worlds:
        if w.id in robots and roles[w.owner] == "robotron" and rng.random() < 0.5:
            industries = w.industries if isinstance(w, MiningWorld) else max(w.industries, rng.randint(0, 12))
            population = w.population + rng.randint(0, 40)
            if isinstance(w, MiningWorld) and industries:
                population = max(population, industries + 10)
            w = replace(w, industries=industries, population=population, mp=w.mp + rng.randint(0, 20))
        worlds.append(w)
    return avec(state, game=f"r4-{seed}", profile=PROFILE, worlds=tuple(worlds))


def robot_orders(rng, state, ident, orders=()):
    """Ordres de robots d'un joueur, tirés de l'instantané sans filtre (refus de l'aperçu compris).

    Mondes robotisés propres (Robotron ou non), parfois un monde humain propre ; constructions jusqu'au
    budget publié plus deux ; transformations en VC (flotte propre en orbite), VI, VP, industries ;
    quantités paires ou multiples de 12, parfois impaires, parfois tous les robots du monde ; une
    construction au-delà du budget publié une fois sur sept.
    """
    out = list(orders)
    robots = set(state.robots or ())
    own_fleets = [f for f in state.fleets if f.owner == ident]

    def new(action, subject, target=None, amount=None):
        out.append(Order(f"{ident.lower()}r{len(out) + 1}", ident, action, subject, target, amount))

    robotron = next(p.role for p in state.players if p.id == ident) == "robotron"
    for w in state.worlds:
        # Refus attendus : monde humain, ou monde robotisé d'un autre que le Robotron (une fois sur dix).
        if w.owner != ident or (w.id not in robots or not robotron) and rng.random() < 0.9:
            continue
        budget = min(w.industries, w.population, w.mp)
        for _ in range(rng.randint(1, 3)):
            roll = rng.random()
            odd = rng.random() < 0.1
            if roll < 0.3 and (budget or rng.random() < 0.2):
                new(C, w.id, None, rng.randint(1, budget) if budget and rng.random() < 0.85 else budget + 1)
            elif roll < 0.75:
                action = rng.choice((VC, VI, VP))
                here = [f for f in own_fleets if f.world == w.id]
                if action is VC and not here:
                    action = VI
                pairs = rng.randint(1, max(1, w.population // 4))
                amount = w.population if rng.random() < 0.05 else 2 * pairs + odd
                new(action, w.id, rng.choice(here).id if action is VC else None, amount)
            else:
                dozens = rng.randint(1, max(1, w.population // 12))
                new(IND, w.id, None, 12 * dozens + (rng.randint(1, 11) if odd else 0))
    rng.shuffle(out)
    return tuple(out)


def construction_orders(rng, state, ident):
    """Lot de `test_robotron_combat` (toutes familles) puis ordres de robots du même joueur ; une fois sur trois,
    quelques ordres de `test_robotron_combat` seulement avec les ordres de robots."""
    orders = robotron_combat.fuzz_orders(rng, state, ident)
    if rng.random() < 0.35:
        orders = tuple(rng.sample(orders, min(len(orders), rng.randint(0, 2))))
    return robot_orders(rng, state, ident, orders)


def check_turn(stats, state, result, app):
    """Contrôles de `situation_robots_a_construire` : ceux de `test_robotron_robots`, où les robots d'un monde suivent
    les ordres du tour."""
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in ROBOT_TRANSFORMS}:
            change[e.subject] -= e.amount
            stats["robots_transformes"] += e.amount
        elif e.kind == Action.BUILD_ROBOTS.value:
            stats["robots_construits"] += e.amount
    before = {w.id: w for w in state.worlds}
    for ident in robots:
        w = world(result, ident)
        stats["robots_incoherents"] += (w.population, w.owner) != (before[ident].population + change[ident],
                                                                    before[ident].owner)
    stats["robots_hors_monde_robotise"] += any(ident not in robots for ident in change)
    stats["ensemble_robotise_modifie"] += result.robots != state.robots
    unchanged = avec(state, worlds=tuple(
        replace(w, population=world(result, w.id).population) if w.id in robots else w for w in state.worlds))
    inner = Counter()
    robotron_robots.check_turn(inner, unchanged, result, app)
    for key in ("points_robotises_incoherents", "motif_robotise_a_tort", "populations_incoherentes",
                "visibilite_incoherente", "robots_publies_hors_population"):
        stats[key] += inner[key]
    stats["points_robotises"] += inner["points_robotises"]
    stats["mondes_robotises_vus"] += inner["mondes_robotises_vus"]


if __name__ == "__main__":
    unittest.main()
