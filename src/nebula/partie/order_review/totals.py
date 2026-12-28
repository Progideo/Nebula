"""Ce que les ordres d’un lot prennent ensemble à un monde ou à une flotte, comparé à ce que le rapport y montre."""

from collections import Counter

from nebula.partie.known_worlds import (
    CONVERTED_DETAILS, ActiveIndustryMineDetails, ActiveMevaMineDetails, robotized,
)
from nebula.regles.industry_turn import industry_cost_range
from nebula.regles.orders import EMIGRATIONS, Action
from .diagnostic import refuse, warn
from .transfers import total


def of(orders, *actions):
    return [order for order in orders if order.action in actions]


def check_probes(lot):
    for ident, orders in sorted(lot.probes.items()):
        if len(orders) > lot.fleets[ident].vc:
            yield refuse("vc_de_sondage_insuffisants", *orders)
    for (ident, ship), orders in sorted(lot.world_probes.items()):
        if len(orders) > getattr(lot.owned(ident), ship):
            yield refuse(f"{ship}_de_sondage_insuffisants", *orders)


def conversion_costs(lot) -> dict[str, tuple[int, int]]:
    """VI que les conversions en industries prennent à chaque monde, au moins et au plus."""
    return {ident: industry_cost_range(lot.role_on(lot.fresh(ident)), total(orders), conversion=True)
            for ident, orders in sorted(lot.conversions.items())}


def check_conversions(lot, costs):
    for ident, (lowest, _) in costs.items():
        details = lot.fresh(ident)  # `None` : un monde que l'auteur espère prendre sans l'avoir vu ce tour.
        if details is not None and lowest > lot.world_stock(ident, details, "vi"):
            yield refuse("vi_de_conversion_insuffisants", *lot.conversions[ident])


def check_robots(lot):
    """Robots transformés au poids 3, émigrés au poids 5, puis changés en industries au poids 6 (NBL-D80, NBL-D91).

    Les robots construits ou reçus n'arrivent qu'au poids 5.
    """
    arrivals = Counter()
    for orders in lot.robot_uses.values():
        for order in of(orders, Action.EMIGRATE_ROBOTS):
            arrivals[order.target] += order.amount
    for ident, orders in sorted(lot.robot_uses.items()):
        users = [order for order in orders if order.action is not Action.BUILD_ROBOTS]
        late = total(of(orders, Action.ROBOTS_TO_INDUSTRY))
        early = total(users) - late
        present = getattr(lot.owned(ident), "robots", 0)
        remaining = present - early + total(of(orders, Action.BUILD_ROBOTS)) + arrivals[ident]
        if early > present or late > remaining:
            yield refuse("robots_insuffisants", *users)
        elif late == remaining:
            yield warn("monde_vide_devient_neutre", *users)


def check_expenses(lot):
    for ident, orders in sorted(lot.expenses.items()):
        if lot.owned(ident) is not None:
            yield from check_departures(lot, ident, lot.owned(ident), orders)
            yield from check_budget(lot, lot.owned(ident), orders)
        elif lot.fresh(ident) is not None:
            yield from check_taken_budget(lot, lot.worlds[ident], orders)


def check_departures(lot, ident, details, orders):
    """Émigrations d'un monde, si la surpopulation y tue d'abord tout l'excédent, dans la catégorie qui part.

    « E x P » se sert dans le reste (NBL-D53) : le budget suffit à le borner.
    """
    converts = details.converts if isinstance(details, CONVERTED_DETAILS) else 0
    excess = max(0, details.population - details.cap) if converts else 0
    others = of(orders, Action.EMIGRATE)
    if others and total(others) > max(0, details.population - converts - excess):
        yield refuse("emigration_non_convertis_insuffisants", *others)
    faithful = of(orders, Action.EMIGRATE_CONVERTS)
    if faithful and total(faithful) > max(0, converts - excess):
        yield refuse("emigration_convertis_insuffisants", *faithful)
    leaving = of(orders, *EMIGRATIONS)
    arriving = total(order for order in lot.emigrations if order.target == ident)
    if leaving and total(leaving) >= min(details.population, details.cap) + arriving:
        yield warn("monde_vide_devient_neutre", *leaving)


def check_budget(lot, details, orders):
    """Une unité de production demande une industrie, un habitant et une MP."""
    industries = of(orders, Action.BUILD_INDUSTRY)
    lowest, highest = industry_cost_range(lot.role_on(details), total(industries), conversion=False)
    spent = total(orders) - total(industries)
    known_active = isinstance(details, (ActiveIndustryMineDetails, ActiveMevaMineDetails))
    budget = min(details.industries, details.population, details.mp)
    if known_active:
        budget = min(budget, details.active)
    if spent + lowest > budget:
        yield refuse("budget_connu_insuffisant", *orders)
    elif details.mining_capacity and not known_active:
        yield warn("activite_miniere_non_publiee", *orders)
    elif details.population > details.cap and not robotized(details):  # Des robots n'en meurent pas (NBL-D76).
        guaranteed = min(details.industries, details.cap, details.mp)
        if guaranteed < budget and spent + highest > guaranteed:
            yield warn("budget_apres_surpopulation_a_verifier", *orders)


def check_taken_budget(lot, world, orders):
    """Un monde pris au poids 5 ne sert plus qu'à construire des industries, avec ses industries actives."""
    details = world.details
    lowest, _ = industry_cost_range(lot.role_on(details), total(orders), conversion=False)
    if lowest > (min(details.industries, details.population, details.mp) if world.active is None else world.active):
        yield refuse("budget_connu_insuffisant", *orders)


def check_meva(lot):
    """Un simple avertissement : des VC reçus au poids 11 peuvent combler l'écart."""
    for ident, orders in sorted(lot.meva.items()):
        given = total(order for order in lot.orders if order.action is Action.TRANSFER_VC and order.subject == ident)
        if total(orders) > lot.fleet_stock(lot.fleets[ident], "vc") - given:
            yield warn("vc_meva_au_dela_des_vc_connus", *orders)
