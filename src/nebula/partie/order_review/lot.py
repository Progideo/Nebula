"""Le lot d’ordres d’un joueur, face à son dernier rapport."""

from collections import Counter, defaultdict
from functools import cached_property

from nebula.partie.knowledge import industry_role, merchant_is_published, published_links
from nebula.partie.known_worlds import BlackHoleIntel, robotized
from nebula.regles.orders import (
    CARGO_ACTIONS, EMIGRATIONS, FLEET_BUILD_TYPES, POPULATION_CARGO_ACTIONS, ROBOT_TRANSFORMS, WORLD_BUILD_TYPES,
    WORLD_PROBES, Action,
)
from nebula.regles.research_turn import dep_investment_limit, potential_dep
from .captures import HUMAN_LANDINGS, possible_captures, robot_captures
from .transfers import Transfers


class Lot:
    """Les ordres, ce que l'auteur sait, et ce que ses ordres ajoutent ou prennent à ses mondes et à ses flottes.

    Les contrôles d'un ordre (`fleet_orders`, `world_orders`) y inscrivent les dépenses qu'ils admettent ; `totals`
    vérifie ensuite que le stock de chaque monde y suffit.
    """

    def __init__(self, view, orders, *, foreign_fleets=(), own_role=None, own_car=None):
        self.view, self.orders = view, orders
        self.by_id = sorted(orders, key=lambda order: order.id)
        self.foreign_fleets, self.own_car = foreign_fleets, own_car
        self.given_role = own_role  # Classe de la fiche. Un rapport ne la publie pas toujours (NBL-D104).
        self.worlds = {w.id: w for w in view.worlds}
        self.fleets = {f.id: f for f in view.own_fleets}
        self.merchant = own_role == "marchand" or merchant_is_published(view)

        # Dépenses admises, `{monde ou flotte: [ordres]}`.
        self.expenses, self.conversions = defaultdict(list), defaultdict(list)
        self.robot_uses, self.meva = defaultdict(list), defaultdict(list)

    def without(self, refused):
        """Le même lot sans les ordres refusés. Il garde ses captures possibles, déjà prudentes."""
        rest = Lot(self.view, tuple(order for order in self.orders if order.id not in refused),
                   foreign_fleets=self.foreign_fleets, own_role=self.given_role, own_car=self.own_car)
        rest.captures = self.captures
        return rest

    @cached_property
    def captures(self):
        return possible_captures(self)

    def usable(self, ident):
        """Le monde est à l'auteur, ou son lot peut le prendre au poids 5 et s'en servir ensuite (NBL-D507)."""
        return self.owned(ident) is not None or ident in self.worlds and ident in self.captures | robot_captures(self)

    @cached_property
    def transfers(self):
        return Transfers(self)

    # Mondes.

    def fresh(self, ident):
        """Ce que le rapport dit d'un monde vu ce tour ; `None` pour un monde inconnu, ou vu plus tôt."""
        world = self.worlds.get(ident)
        return world.details if world is not None and world.seen_turn == self.view.turn else None

    def owned(self, ident):
        """Comme `fresh`, pour un monde de l'auteur seulement."""
        details = self.fresh(ident)
        return details if details is not None and details.owner == self.view.player else None

    def is_black_hole(self, ident):
        return isinstance(self.worlds.get(ident), BlackHoleIntel)

    def role_on(self, details):
        """Classe de l'auteur, qui fixe le coût d'une industrie ; `None` si elle n'est connue ni du rapport ni de la
        fiche (NBL-D257)."""
        return industry_role(details) or self.given_role

    def under(self, fleet):
        """Ce que le rapport dit du monde où est la flotte."""
        return self.fresh(fleet.world) if fleet is not None else None

    @cached_property
    def links(self):
        return published_links(self.view.worlds)

    # Flottes.

    @cached_property
    def fleet_worlds(self):
        """`{flotte: monde}` de toutes les flottes connues."""
        return {**{f.id: f.world for f in self.foreign_fleets}, **{f.id: f.world for f in self.fleets.values()}}

    @cached_property
    def fire_targets(self):
        """`{flotte: monde}` des flottes des autres, neutres compris (NBL-D347)."""
        return {f.id: f.world for f in self.foreign_fleets if f.owner != self.view.player}

    # Ordres admis d'après leur seul lieu.

    def can_build(self, order):
        """Sur son monde ; des vaisseaux, sur toute flotte en orbite, même d'un autre joueur (NBL-D384)."""
        return self.owned(order.subject) is not None and (
            order.action in WORLD_BUILD_TYPES or self.fleet_worlds.get(order.target) == order.subject)

    def can_probe(self, order):
        """Une flotte sonde tout monde relié au sien."""
        fleet = self.fleets.get(order.subject)
        origin = self.worlds.get(fleet.world) if fleet is not None else None
        return origin is not None and order.target in origin.links

    def can_probe_from_world(self, order):
        return (self.owned(order.subject) is not None and order.target in self.worlds[order.subject].links
                and order.target in self.worlds)

    def can_emigrate(self, order):
        """D'un monde de l'auteur vers un monde relié, sauf un trou noir connu."""
        return (self.owned(order.subject) is not None and order.target in self.worlds[order.subject].links
                and not self.is_black_hole(order.target))

    def robot_refusal(self, order):
        """Motif de refus d'une construction ou d'une transformation de robots, ou `None`."""
        details = self.owned(order.subject)
        if details is None:
            return "robots_monde_non_possede"
        if getattr(details, "own_role", None) != "robotron":
            return "robots_reserves_au_robotron"
        if not robotized(details) and order.action is not Action.BUILD_ROBOTS:
            return "robots_monde_humain"  # On n'y peut qu'en construire (R02 § III.1.5 p. 8, NBL-D77, NBL-D389).
        if order.action in ROBOT_TRANSFORMS and order.amount % ROBOT_TRANSFORMS[order.action][1]:
            return "robots_quantite_non_multiple"
        if order.action is Action.ROBOTS_TO_VC and self.fleet_worlds.get(order.target) != order.subject:
            return "construction_source_ou_flotte_non_autorisee"
        return None

    # Vaisseaux.

    @cached_property
    def built(self):
        """Vaisseaux construits au poids 3, disponibles aux poids suivants : `{(flotte ou monde, type): nombre}`."""
        built = Counter()
        for order in self.orders:
            if order.action in ROBOT_TRANSFORMS and order.action is not Action.ROBOTS_TO_INDUSTRY:
                if self.robot_refusal(order) is None:
                    kind, robots = ROBOT_TRANSFORMS[order.action]
                    place = order.target if order.action is Action.ROBOTS_TO_VC else order.subject
                    built[place, kind] += order.amount // robots
            elif order.action in FLEET_BUILD_TYPES and self.can_build(order):
                built[order.target, FLEET_BUILD_TYPES[order.action]] += order.amount
            elif order.action in WORLD_BUILD_TYPES and self.can_build(order):
                built[order.subject, WORLD_BUILD_TYPES[order.action]] += order.amount
        return built

    @cached_property
    def probes(self):
        """Sondages de chaque flotte. Chacun coûte un VC, au poids 2."""
        probes = defaultdict(list)
        for order in self.by_id:
            if order.action is Action.PROBE_VC and self.can_probe(order):
                probes[order.subject].append(order)
        return probes

    @cached_property
    def world_probes(self):
        """Sondages d'un monde, `{(monde, type): [ordres]}`. Chacun coûte un VI ou un VP."""
        probes = defaultdict(list)
        for order in self.by_id:
            if order.action in WORLD_PROBES and self.can_probe_from_world(order):
                probes[order.subject, WORLD_PROBES[order.action]].append(order)
        return probes

    def fleet_stock(self, fleet, ship):
        """VC ou VT d'une flotte de l'auteur avant les transferts du poids 11."""
        probes = len(self.probes.get(fleet.id, ())) if ship == "vc" else 0
        return getattr(fleet, ship) + self.built[fleet.id, ship] - probes

    def world_stock(self, ident, details, ship):
        """VI ou VP d'un monde avant les transferts du poids 11."""
        return getattr(details, ship) + self.built[ident, ship] - len(self.world_probes.get((ident, ship), ()))

    # Ordres d'une même famille.

    @cached_property
    def emigrations(self):
        return [order for order in self.by_id if order.action in EMIGRATIONS]

    @cached_property
    def mp_orders(self):
        return [order for order in self.by_id if order.action in CARGO_ACTIONS]

    @cached_property
    def people_orders(self):
        return [order for order in self.by_id if order.action in POPULATION_CARGO_ACTIONS]

    def sends_humans(self, ident) -> bool:
        """Le lot envoie-t-il des humains sur ce monde, par émigration ou depuis une flotte (NBL-D128, NBL-D334) ?"""
        if any(order.target == ident for order in self.emigrations):
            return True
        return any(order.subject in self.fleets and self.fleets[order.subject].world == ident
                   for order in self.people_orders if order.action in HUMAN_LANDINGS)

    # Propulsion.

    @cached_property
    def dep_investments(self):
        return [order for order in self.by_id
                if order.action is Action.RESEARCH_DEP and self.owned(order.subject) is not None]

    @cached_property
    def dep_role(self):
        published = {industry_role(self.owned(ident)) for ident in self.worlds} - {None}
        return (next(iter(published)) if len(published) == 1 else None) or self.given_role

    @cached_property
    def dep_over_limit(self):
        return sum(order.amount for order in self.dep_investments) > dep_investment_limit(self.view.dep, self.dep_role)

    @cached_property
    def dep(self):
        """DEP le plus haut que l'auteur puisse avoir au poids 14, recherches du lot comprises."""
        if self.dep_over_limit:
            return self.view.dep
        # Sans classe connue, la plus favorable : un trajet n'est refusé que s'il est sûrement trop long.
        return potential_dep(self.view.dep, sum(order.amount for order in self.dep_investments),
                             self.dep_role or "marchand")
