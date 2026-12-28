"""Tout ce qu’un lot d’ordres doit satisfaire pour être reçu : le contrôle du brouillon, puis la fiche du joueur."""

from collections import defaultdict

from nebula.regles.jihad_turn import declaration_refusal
from nebula.regles.order_shape import order_shape
from nebula.regles.orders import DIRECTIONAL_DECLARATIONS, POPULATION_DECLARATIONS, Action
from nebula.regles.state import Player, Snapshot
from nebula.regles.treasure_inventory import TreasureLocation
from .deposit_guard import combat_guard
from .known_treasures import treasure_order_available, treasure_transfer_limited
from .order_review.diagnostic import Diagnostic, Review
from .order_review.review import validate
from .publication import PublishedReport

GIFTS = (Action.GIFT_FLEET, Action.GIFT_WORLD)
TREASURE_TRANSFERS = (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE)


def review_deposit(orders, published: PublishedReport, state: Snapshot, me: Player) -> Review:
    """Contrôle le lot de `me` pour le tour `state`, d'après son dernier rapport publié.

    Une fois ses ordres acceptés, un joueur ne doit pas les voir rejetés à la résolution pour une limite qu'il pouvait
    prévoir (NBL-D70). Sa classe et sa CAR viennent de sa fiche : son rapport ne les publie pas toujours (NBL-D104,
    NBL-D157).
    """
    unloadable = frozenset(t.id for t in published.own_treasures if t.location is TreasureLocation.FLEET)
    review = validate(published.knowledge, state.profile, orders, foreign_fleets=published.foreign_fleets,
                      own_unloadable_treasures=unloadable, own_role=me.role, own_car=me.car)
    if isinstance(orders, tuple) and all(order_shape(o) and o.player == me.id for o in orders):
        unavailable = unavailable_treasures(orders, published, me)
        if unavailable:
            return Review((Diagnostic("erreur", "ordre_tresor_indisponible", unavailable),))
    for check in (undisclosed_recipients, reserved_meva, refused_jihads, combat_refusals):
        if not review.accepted:
            break
        refused = check(orders, published, state, me)
        review = Review((*review.diagnostics, *(Diagnostic("erreur", code, tuple(sorted(ids)))
                                                for code, ids in sorted(refused.items()) if ids)))
    return review


def unavailable_treasures(orders, published, me) -> tuple[str, ...]:
    limited = treasure_transfer_limited(me.role)
    return tuple(sorted(o.id for o in orders if o.action in TREASURE_TRANSFERS
                        and not treasure_order_available(published, o, limited=limited)))


# Chacun des contrôles suivants rend les ordres refusés, par code d'erreur.

def undisclosed_recipients(orders, published, state, me):
    """Un cadeau ou une déclaration ne nomme qu'un joueur dont l'auteur connaît le nom."""
    def known(order):
        met = order.target != me.id and order.target in published.knowledge.encounters
        if met and order.action in POPULATION_DECLARATIONS:  # Comme pour un Jihad (NBL-D120).
            return True
        names = published.known_names
        return names is not None and names.permits_reference(order.target, game=state.game, turn=state.turn,
                                                             player=me.id)

    named = (o for o in orders if o.action in GIFTS or o.action in DIRECTIONAL_DECLARATIONS)
    return {"destinataire_non_autorise": [o.id for o in named if not known(o)]}


def reserved_meva(orders, published, state, me):
    """Seule la classe Explorateur met un monde en valeur (R02 § VI.6.2)."""
    if me.role == "explorateur":
        return {}
    return {"meva_reservee_a_l_explorateur": [o.id for o in orders if o.action is Action.MEVA]}


def refused_jihads(orders, published, state, me):
    """Mêmes règles et mêmes codes qu'à la résolution (NBL-D62)."""
    roles = {p.id: p.role for p in state.players}
    refused = defaultdict(list)
    for order in orders:
        if order.action is Action.DECLARE_JIHAD:
            code = declaration_refusal(state.jihad, roles, state.turn, me.id, order.target)
            if code is not None:
                refused[code].append(order.id)
    return refused


def combat_refusals(orders, published, state, me):
    return combat_guard(published, me, orders)
