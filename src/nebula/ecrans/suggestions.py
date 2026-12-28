"""Ordres évidents proposés au joueur, tirés de son seul rapport. Aucun n'entre au brouillon sans son clic (NBL-D375)."""

from dataclasses import dataclass
from typing import Optional

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import carried_people
from nebula.partie.known_worlds import BlackHoleIntel
from nebula.partie.order_choices import OrderChoice, choices
from nebula.partie.order_review.exposure import production_cost, published_budget
from nebula.partie.order_review.review import validate
from nebula.partie.send_checks import reminders_of
from nebula.regles.orders import Action, Order, Profile
from .board_paths import world_order
from .order_labels import order_label

LIMIT = 12


@dataclass(frozen=True)
class Suggestion:
    order: Order
    world: str
    reason: str
    text: str

    @property
    def key(self) -> str:
        """La même proposition garde sa clef quand sa quantité change : un refus du joueur tient."""
        return f"idee:{self.order.action.value}:{self.order.subject}:{self.order.target or ''}"


def spent(view: Knowledge, orders: tuple[Order, ...], world: str, own_role: Optional[str]) -> int:
    details = next(w.details for w in view.worlds if w.id == world)
    return sum(production_cost(o, details, own_role) or 0 for o in orders if o.subject == world)


def owned_worlds(view: Knowledge):
    return [w for w in sorted(view.worlds, key=lambda w: world_order(w.id)) if w.seen_turn == view.turn
            and w.details is not None and w.details.owner == view.player]


def suggest(view: Knowledge, profile: Profile, orders: tuple[Order, ...], *, foreign_fleets=(),
            recipients: tuple[str, ...] = (), own_role: Optional[str] = None, own_car: Optional[int] = None,
            dismissed: frozenset[str] = frozenset()) -> tuple[Suggestion, ...]:
    """Propositions déjà acceptées par le contrôle du dépôt, une à une, avec le brouillon en l'état."""
    facts = dict(foreign_fleets=foreign_fleets, own_role=own_role, own_car=own_car)
    if not validate(view, profile, orders, **facts).accepted:
        return ()
    worlds = {w.id: w for w in view.worlds}
    owned = {w.id: w for w in owned_worlds(view)}
    idle = {r.subject for r in reminders_of(view, orders) if r.kind == "flotte"}
    fleets = sorted((f for f in view.own_fleets if f.id in idle), key=lambda f: world_order(f.id))
    offers: dict[str, tuple[OrderChoice, ...]] = {}
    found: list[Suggestion] = []

    def propose(world, reason, action, subject, target=None, amount=None) -> bool:
        if len(found) >= LIMIT:
            return False
        order = Order("idee", view.player, action, subject, target, amount)
        item = Suggestion(order, world, reason, order_label(view, order) + (f" · Quantité {amount}" if amount else ""))
        if world not in offers:
            offers[world] = choices(view, world, profile, foreign_fleets=foreign_fleets, recipients=recipients,
                                    own_role=own_role)
        if item.key in dismissed or not any(c.action is action and c.subject == subject
                                            and (target is None or target in c.targets) for c in offers[world]):
            return False
        if not validate(view, profile, (*orders, order), **facts).accepted:
            return False
        found.append(item)
        return True

    used = set()
    for fleet in fleets:
        world, here = worlds[fleet.world], owned.get(fleet.world)
        room = fleet.vc + fleet.vt * (own_car or 1) - fleet.cargo_mp - carried_people(fleet)
        if fleet.cargo_mp and here is not None and here.details.industries > here.details.mp:
            used.add(fleet.id)
            if propose(world.id, "Ce monde manque de matières premières pour ses industries.",
                       Action.UNLOAD_MP, fleet.id):
                continue
        if here is not None and fleet.vt and room > 0 and here.details.mp > 2 * max(here.details.industries, 1):
            if propose(world.id, "Ce monde a plus de matières premières que ses industries n’en consomment.",
                       Action.LOAD_MP, fleet.id):
                used.add(fleet.id)
                continue
    aimed = {o.target for o in orders if o.action is Action.MOVE}
    for fleet in fleets:
        if fleet.id in used or not fleet.vc + fleet.vt or fleet.cargo_mp or carried_people(fleet):
            continue
        for step in sorted(worlds[fleet.world].links, key=world_order):
            unseen = step in worlds and worlds[step].seen_turn is None and not isinstance(worlds[step], BlackHoleIntel)
            if unseen and step not in aimed and propose(fleet.world, f"Le monde {step} n’a jamais été observé.",
                                                        Action.MOVE, fleet.id, step):
                aimed.add(step)
                used.add(fleet.id)
                break
    for ident, world in owned.items():
        left = published_budget(world.details) - spent(view, orders, ident, own_role)
        if left > 0:
            hosts = [f.id for f in sorted(view.own_fleets, key=lambda f: world_order(f.id)) if f.world == ident]
            reason = f"Il reste {left} unités de production sur ce monde."
            if not (hosts and propose(ident, reason, Action.BUILD_VC, ident, hosts[0], left)):
                propose(ident, reason, Action.BUILD_VP, ident, None, left)
    for fleet in fleets:
        if fleet.vc + fleet.vt:
            continue
        donor = next((f for f in sorted(view.own_fleets, key=lambda f: -f.vc) if f.world == fleet.world and f.vc > 1), None)
        if donor is not None:
            propose(fleet.world, f"La flotte {fleet.id} est vide : un VC la rend utile.",
                    Action.TRANSFER_VC, donor.id, fleet.id, 1)
    return tuple(found)
