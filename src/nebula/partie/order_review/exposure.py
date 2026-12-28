"""Ordres de production qu’un blocage ou une surpopulation pourrait faire refuser : un avertissement, sans refus."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional, Union

from nebula.partie.knowledge import Knowledge, industry_role
from nebula.partie.known_fleets import DetailedFleet, TotalFleet
from nebula.partie.known_worlds import (
    BlackHoleIntel, WorldDetails, WorldIntel, active_industries, lowest_population,
)
from nebula.regles.industry_turn import industry_cost_range
from nebula.regles.orders import ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, CATALOGUE, EMIGRATIONS, Action, Order
from nebula.regles.population import plan_capacity


@dataclass(frozen=True)
class WeightOneExposure:
    """Budget d'un monde du joueur dans le pire cas, et les ordres de production qu'il pourrait refuser."""

    world: str
    published: int
    lowest: int
    required: int
    orders: tuple[str, ...]


def production_cost(order: Order, details: WorldDetails, own_role: Optional[str] = None) -> Optional[int]:
    """UP qu'un ordre demande à son monde, `None` s'il n'en dépense pas. Classe inconnue : le coût le plus haut."""
    if (order.action in BUILD_ACTIONS or order.action in ALL_RESEARCH_ACTIONS or order.action in EMIGRATIONS
            or order.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
        return order.amount
    if order.action is Action.RAISE_POPULATION_CAP:
        return plan_capacity(details.cap, order.amount).production_units
    if order.action is Action.BUILD_INDUSTRY:
        return industry_cost_range(industry_role(details) or own_role, order.amount, conversion=False)[1]
    return None


def published_budget(world: WorldIntel) -> int:
    """UP que le dernier rapport promet à un monde possédé."""
    details = world.details
    budget = min(details.industries, details.population, details.mp)
    active = active_industries(world)
    return budget if active is None else min(budget, active)


def weight_one_exposure(
    view: Knowledge, orders: tuple[Order, ...], *,
    foreign_fleets: tuple[Union["DetailedFleet", "TotalFleet"], ...] = (),
    own_role: Optional[str] = None) -> dict[str, WeightOneExposure]:
    """Ordres de production que la résolution pourrait refuser faute de budget ; simple avertissement (NBL-D263).

    Au début du tour, le budget d'un monde peut tomber sous celui que le rapport promet : des flottes en orbite bloquent
    ses industries, ou une surpopulation fait mourir une part de ses habitants. On suppose le pire : toute flotte d'un
    autre joueur est ennemie et en guerre, une flotte dont seul le total est connu n'a que des VC, la perte
    d'habitants est la plus forte possible, une industrie coûte le prix de la classe la plus chère si la classe est
    inconnue. Les ordres dépensent ensuite par phase, puis dans l'ordre du brouillon ; celui qui ne tient plus dans le
    budget est refusé en entier.
    """
    rank = {o.id: index for index, o in enumerate(orders)}
    own = {w.id: w.details for w in view.worlds
           if not isinstance(w, BlackHoleIntel) and w.seen_turn == view.turn and w.details is not None
           and w.details.owner == view.player}
    claims = defaultdict(list)
    for o in orders:
        details = own.get(o.subject)
        if details is None or type(o.amount) is not int or o.amount <= 0:
            continue
        cost = production_cost(o, details, own_role)
        if cost is None:
            continue
        claims[o.subject].append((o, cost))
    found = {}
    for ident, items in sorted(claims.items()):
        details = own[ident]
        published = min(details.industries, details.population, details.mp)
        survivors = lowest_population(details)
        lowest = min(details.industries, survivors, details.mp)
        active = getattr(details, "active", None)
        if details.mining_capacity and active is not None:
            published, lowest = min(published, active), min(lowest, active)
        hostile = sum(f.vc if isinstance(f, DetailedFleet) else f.total for f in foreign_fleets
                      if f.world == ident and f.owner not in (None, view.player))
        defence = 2 * details.vi + details.vp + sum(f.vc for f in view.own_fleets if f.world == ident)
        lowest -= min(lowest, max(0, hostile - defence))
        required = sum(cost for _, cost in items)
        if required <= lowest or required > published:
            continue
        spent, exposed = 0, []
        for o, cost in sorted(items, key=lambda item: (int(CATALOGUE[item[0].action].phase), rank[item[0].id])):
            if spent + cost > lowest:
                exposed.append(o.id)
            else:
                spent += cost
        found[ident] = WeightOneExposure(ident, published, lowest, required, tuple(exposed))
    return found
