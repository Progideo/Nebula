"""Contrôle d’un lot d’ordres au dépôt, d’après le seul rapport publié.

`deposit_guard` le complète avec la fiche du joueur. Aucun des deux ne lit l'état réel : un refus n'apprend au joueur
que ce qu'il a le droit de savoir.
"""

from typing import Optional, Union

from nebula.partie.cargo_guard import cargo_loss_diagnostics
from nebula.partie.knowledge import Knowledge, require_published
from nebula.partie.known_fleets import DetailedFleet, TotalFleet, published_cargo
from nebula.regles.capture_turn import posture_conflicts
from nebula.regles.jihad_turn import jihad_conflicts
from nebula.regles.order_shape import (
    declaration_conflicts, exclusive_conflicts, order_shape, plunder_conflicts, treasure_unload_conflicts,
    world_gift_conflicts,
)
from nebula.regles.orders import POSTURES, VESSEL_TRANSFERS, Action, Order, Profile, action_supported, profile_supported
from . import fleet_orders, totals, world_orders
from .diagnostic import Diagnostic, Review, refuse
from .lot import Lot
from .mp_cargo import check_mp, check_pc, check_room
from .people_cargo import check_people
from .robot_landing import check_robot_landings

CHECKS = {**world_orders.CHECKS, **fleet_orders.CHECKS}


def validate(
    view: Knowledge, profile: Profile, orders: tuple[Order, ...], *,
    foreign_fleets: tuple[Union[DetailedFleet, TotalFleet], ...] = (),
    own_unloadable_treasures: frozenset[str] = frozenset(),
    own_role: Optional[str] = None,
    own_car: Optional[int] = None,
) -> Review:
    """Refus et avertissements d'un lot.

    `own_role` et `own_car` viennent de la fiche du joueur. Sans la classe, une industrie n'a pas de coût certain
    (NBL-D104) ; sans la CAR, la place d'une flotte avec des VT n'est pas contrôlée (NBL-D157).
    """
    require_published(view)
    malformed = malformed_batch(view, profile, orders)
    if malformed is not None:
        return Review((Diagnostic("erreur", malformed),))
    lot = Lot(view, orders, foreign_fleets=foreign_fleets, own_role=own_role, own_car=own_car)
    found = [*incompatible_orders(profile, orders), *check_dep(lot)]
    for order in lot.by_id:
        if not action_supported(profile, order.action):
            found.append(refuse("ordre_hors_tranche", order))
        elif order.action is Action.UNLOAD_TREASURE:
            if order.subject not in own_unloadable_treasures:
                found.append(refuse("tresor_a_decharger_indisponible", order))
        elif order.action in VESSEL_TRANSFERS:
            found.extend(lot.transfers.check(order))
        elif order.action in CHECKS:
            found.extend(CHECKS[order.action](lot, order))
        # Restent les cargaisons, vues dans `check_totals`, et ce qui ne dépend pas du rapport : les déclarations, dont
        # `deposit_review` contrôle le destinataire, et la trêve générale « Z » (NBL-D362).
    found.extend(check_totals(lot))
    found.extend(check_robot_landings(lot))
    refused = {ident for d in found if d.severity == "erreur" for ident in d.orders}
    found.extend(check_room(lot.without(refused)))  # Un ordre refusé n'en fait pas refuser d'autres.
    found.extend(Diagnostic(*loss) for loss in cargo_loss_diagnostics(lot.fleets, orders, own_car, published_cargo))
    return Review(tuple(found))


def malformed_batch(view, profile, orders) -> Optional[str]:
    if not profile_supported(profile):
        return "profil_hors_tranche"
    if not isinstance(orders, tuple) or any(not order_shape(o) or o.player != view.player for o in orders):
        return "ordre_mal_forme_ou_non_autorise"
    if len({o.id for o in orders}) != len(orders):
        return "identifiant_ordre_duplique"
    return None


def incompatible_orders(profile, orders):
    """Ordres qui s'excluent entre eux, quel que soit l'état de la partie."""
    supported = tuple(order for order in orders if action_supported(profile, order.action))
    postures = tuple(order for order in supported if order.action in POSTURES)
    for code, groups in (
            ("ordres_exclusifs", exclusive_conflicts(orders)),
            ("postures_incompatibles", posture_conflicts(postures, POSTURES)),
            ("pillages_multiples_meme_monde", plunder_conflicts(orders)),
            ("cadeaux_monde_multiples", world_gift_conflicts(orders)),
            ("dechargements_tresor_multiples", treasure_unload_conflicts(orders)),
            ("declarations_de_jihad_multiples", jihad_conflicts(orders, Action.DECLARE_JIHAD)),
            ("declarations_contradictoires", declaration_conflicts(supported))):
        yield from (Diagnostic("erreur", code, group) for group in groups)


def check_dep(lot):
    if lot.dep_over_limit:
        yield refuse("up_au_dela_du_plafond", *lot.dep_investments)


def check_totals(lot):
    """Contrôles d'ensemble : ce que les ordres admis prennent, chacun, au même monde ou à la même flotte."""
    yield from check_mp(lot)
    yield from check_people(lot)
    yield from check_pc(lot)
    yield from totals.check_probes(lot)
    yield from lot.transfers.check_fleet_stocks()
    costs = totals.conversion_costs(lot)
    yield from totals.check_conversions(lot, costs)
    yield from lot.transfers.check_world_stocks(costs)
    yield from totals.check_robots(lot)
    yield from totals.check_expenses(lot)
    yield from totals.check_meva(lot)
