"""Transferts et transformations de vaisseaux du lot, joués tous ensemble au poids 11."""

from collections import Counter, defaultdict

from nebula.regles.orders import VESSEL_TRANSFERS
from .diagnostic import refuse, warn


class Transfers:
    """Les transferts admis, et ceux que leur lieu ou la classe de l'auteur interdit."""

    def __init__(self, lot):
        self.lot = lot
        self.refused = set()
        self.from_fleets, self.from_worlds = defaultdict(list), defaultdict(list)  # {(source, type): [ordres]}
        # {(flotte, type): vaisseaux reçus de l'auteur, moins ceux qu'elle cède}.
        self.net = Counter()
        for order in lot.by_id:
            if order.action in VESSEL_TRANSFERS:
                self._add(order, VESSEL_TRANSFERS[order.action])

    def _add(self, order, rule):
        if rule.merchant_only and not self.lot.merchant or not self._allowed(order, rule):
            self.refused.add(order.id)
            return
        claims = self.from_worlds if rule.source_world else self.from_fleets
        claims[order.subject, rule.source_ship].append(order)
        if not rule.source_world:
            self.net[order.subject, rule.source_ship] -= order.amount
        if not rule.destination_world:
            self.net[order.subject if rule.same_fleet else order.target, rule.destination_ship] += order.amount

    def _allowed(self, order, rule):
        """La source est à l'auteur, et la flotte d'arrivée au même endroit, à qui qu'elle soit (NBL-D449)."""
        orbit = self._orbit(order, rule)
        if orbit is None or self.lot.is_black_hole(orbit):
            return False
        if rule.destination_world or rule.same_fleet:
            return True
        return self.lot.fleet_worlds.get(order.target) == orbit and (rule.source_world or order.target != order.subject)

    def _orbit(self, order, rule):
        if rule.source_world:  # Un monde pris au poids 5 peut servir au poids 11.
            taken = order.subject in self.lot.captures and order.subject in self.lot.worlds
            return order.subject if taken or self.lot.owned(order.subject) is not None else None
        fleet = self.lot.fleets.get(order.subject)
        return fleet.world if fleet is not None else None

    def ships_left(self, fleet):
        """Vaisseaux d'une flotte de l'auteur après le poids 11, sans compter les dons des autres joueurs."""
        return self.left(fleet, "vc") + self.left(fleet, "vt")

    def left(self, fleet, ship):
        return self.lot.fleet_stock(fleet, ship) + self.net[fleet.id, ship]

    def check(self, order):
        if order.id in self.refused:
            merchant_only = VESSEL_TRANSFERS[order.action].merchant_only
            yield refuse("transformation_vt_non_autorisee" if merchant_only
                         else "transfert_vaisseaux_ou_orbite_non_autorise", order)

    def check_fleet_stocks(self):
        for (ident, ship), orders in sorted(self.from_fleets.items()):
            if total(orders) > self.lot.fleet_stock(self.lot.fleets[ident], ship):
                yield refuse(f"{ship}_de_transfert_insuffisants", *orders)

    def check_world_stocks(self, conversion_costs):
        """`conversion_costs` : VI que les conversions en industries prennent à chaque monde, au moins et au plus."""
        for (ident, ship), orders in sorted(self.from_worlds.items()):
            details = self.lot.owned(ident)
            if details is None:
                low, _ = conversion_costs.get(ident, (0, 0)) if ship == "vi" else (0, 0)
                yield self._check_captured_stock(ident, ship, orders, low)
                continue
            stock = self.lot.world_stock(ident, details, ship)
            low, high = conversion_costs.get(ident, (0, 0)) if ship == "vi" else (0, 0)
            if total(orders) + low > stock:
                yield refuse(f"{ship}_connus_insuffisants", *orders)
            elif total(orders) + high > stock:
                yield warn("vi_a_verifier_apres_conversion", *orders)

    def _check_captured_stock(self, ident, ship, orders, converted):
        """Rien ne renforce un monde neutre avant le poids 11 : plus que son stock publié échouera (NBL-D129)."""
        details = self.lot.fresh(ident)
        neutral = details is not None and details.owner is None
        if neutral and total(orders) + converted > self.lot.world_stock(ident, details, ship):
            return refuse(f"{ship}_connus_insuffisants", *orders)
        return warn("possession_et_vaisseaux_a_verifier", *orders)


def total(orders) -> int:
    return sum(order.amount for order in orders)
