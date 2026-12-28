"""L'état d'un tour pendant sa résolution : ce que les phases lisent, modifient et enregistrent."""

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Optional

from ..blockade_turn import BlockadeWindow
from ..combat_turn import split_cargo_loss
from ..errors import InvalidTurn, UnsupportedScenario
from ..jihad_turn import jihad_targets
from ..orders import CATALOGUE
from ..result import Draw, DrawSource, Event, MpLoadOutcome, Outcome, PhaseFrame
from ..state import FrozenOrders, Snapshot

POPULATION_CARGO_LOSS = "cargaison_populations_et_perte_de_vaisseaux_hors_tranche"
# Après un sondage, une flotte peut rester trop chargée jusqu'aux transferts du poids 11 (NBL-D488).
OVERLOAD_ALLOWED = frozenset(("2", "3", "4", "5", "6", "7", "8", "9", "10"))


@dataclass
class Turn:
    """Un tour en cours. Les mondes, flottes et joueurs sont figés : les changer remplace leur entrée ici."""

    state: Snapshot
    batch: FrozenOrders
    source: DrawSource
    players: dict[str, Any] = field(default_factory=dict)
    worlds: dict[str, Any] = field(default_factory=dict)
    fleets: dict[str, Any] = field(default_factory=dict)
    orders: tuple = ()
    positions: dict[str, int] = field(default_factory=dict)  # Rang de saisie de chaque ordre (NBL-D40).
    expenses: dict[str, int] = field(default_factory=dict)  # Départs du poids 5, par monde.
    budgets: dict[str, int] = field(default_factory=dict)  # UP de chaque monde au poids 1, même neutre.
    late_industries: set[str] = field(default_factory=set)  # Industries sur un monde pas encore pris.

    # Populations. Un monde robotisé n'a que des robots ; ailleurs, les convertis d'un monde ont une seule Foi.
    converts: dict[str, tuple[str, int]] = field(default_factory=dict)  # {monde: (Foi, convertis)}
    robotized: set[str] = field(default_factory=set)
    opening_robots: frozenset[str] = frozenset()

    # À bord des flottes, avec le dernier propriétaire connu de chaque flotte chargée.
    population_cargo: dict[str, int] = field(default_factory=dict)  # Non-convertis.
    convert_cargo: dict[str, int] = field(default_factory=dict)
    robot_cargo: dict[str, int] = field(default_factory=dict)
    cargo_owners: dict[str, Optional[str]] = field(default_factory=dict)

    # Travail du tour, par monde : qui a travaillé n'extrait pas de MP à la mise au point.
    construction_workers: Counter = field(default_factory=Counter)
    built_robots: Counter = field(default_factory=Counter)
    transformed: Counter = field(default_factory=Counter)  # Transformés ou tués, mais comptés dans la main-d'œuvre.
    robot_builders: dict[str, str] = field(default_factory=dict)  # (NBL-D389)
    crews: dict[str, int] = field(default_factory=dict)

    # Droits accordés, en paires (déclarant, bénéficiaire).
    alliances: tuple = ()
    plunderers: tuple = ()
    mp_loaders: tuple = ()
    population_loaders: tuple = ()
    population_unloaders: tuple = ()
    ambush_bans: dict[str, frozenset[str]] = field(default_factory=dict)  # {monde: joueurs qui n'y embusquent pas}
    truces: set[str] = field(default_factory=set)  # Joueurs qui n'embusquent nulle part (NBL-D362).
    blockades: Optional[BlockadeWindow] = None

    jihads: Any = None  # Registre des Jihads et de la corruption.
    martyrs: Counter = field(default_factory=Counter)
    bomb_carriers: set[str] = field(default_factory=set)
    bombed_worlds: set[str] = field(default_factory=set)
    treasures: Any = None
    treasure_unloads: tuple = ()
    exploration: Any = None
    trade_markets: dict[str, Any] = field(default_factory=dict)  # Mondes juste après les livraisons de MP.

    captured: set[str] = field(default_factory=set)
    plundered: set[str] = field(default_factory=set)
    gifted: Any = frozenset()

    # Points à compter en fin de tour.
    destruction_motives: dict[str, dict[str, int]] = field(default_factory=dict)
    meva_points: Counter = field(default_factory=Counter)
    plunder_points: Counter = field(default_factory=Counter)
    thing_points: dict[str, int] = field(default_factory=dict)

    # Journal du tour, repris tel quel dans la `Resolution`.
    phases: list[PhaseFrame] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    outcomes: list = field(default_factory=list)
    draws: list[Draw] = field(default_factory=list)

    @property
    def aims(self):
        """Cible du Jihad de chaque Missionnaire, `{Missionnaire: joueur visé}`."""
        return jihad_targets(self.jihads)

    @property
    def living(self):
        """Les trois registres d'êtres à bord : non-convertis, convertis, robots."""
        return self.population_cargo, self.convert_cargo, self.robot_cargo

    def people_aboard(self):
        """`{flotte: êtres à bord}`. Tous prennent une place chacun, comme les MP (R02 § V.3 p. 23)."""
        people = Counter(self.population_cargo)
        people.update(self.convert_cargo)
        people.update(self.robot_cargo)
        return dict(people)

    def owners(self):
        return {ident: world.owner for ident, world in self.worlds.items()}

    def event(self, *details, **named):
        """Ajoute un `Event` au journal : phase, genre, sujet, puis joueur, cible et montant s'il y en a."""
        self.events.append(Event(*details, **named))

    def outcome(self, order, reason=None, *, loaded_mp=None):
        """Enregistre le sort d'un ordre : exécuté, ou sans effet pour `reason`."""
        phase = CATALOGUE[order.action].phase
        if loaded_mp is None:
            self.outcomes.append(Outcome(order.id, order.player, phase, reason is None, reason))
        else:
            self.outcomes.append(MpLoadOutcome(order.id, order.player, phase, reason is None, loaded_mp, reason))

    def key(self, phase, label, subject, rank=0):
        """Clé d'un tirage. Elle identifie le tirage dans la partie : la changer change les parties rejouées."""
        return self.state.game, self.state.turn, phase, label, subject, rank

    def draw(self, key, bound):
        """Tire un entier de 0 à `bound` exclu et le garde au journal."""
        try:
            value = self.source(key, bound)
        except LookupError as exc:
            raise InvalidTurn(f"tirage_manquant:{key}") from exc
        if type(value) is not int or not 0 <= value < bound:
            raise InvalidTurn(f"tirage_hors_borne:{key}")
        self.draws.append(Draw(key, bound, value))
        return value

    def frame(self, label):
        """Photographie les mondes et les flottes à la fin d'une phase."""
        if self.cargo_owners and label not in OVERLOAD_ALLOWED:
            self._check_people_aboard()
        self.phases.append(PhaseFrame(label, tuple(self.worlds.values()), tuple(self.fleets.values())))

    def _check_people_aboard(self):
        """Garde interne : une flotte chargée a toujours le propriétaire connu et la place de ses passagers."""
        for ident, count in self.people_aboard().items():
            if not count:
                continue
            fleet = self.fleets.get(ident)
            if (fleet is None or fleet.owner != self.cargo_owners[ident]
                    or fleet.cargo_mp + count > fleet.vc + fleet.vt * self.players[fleet.owner].car):
                raise UnsupportedScenario(POPULATION_CARGO_LOSS)

    def hand_over_people(self, phase):
        """Les passagers suivent la flotte piratée ou offerte (NBL-D341).

        Des convertis d'une autre Foi que celle du preneur redeviennent non convertis. Ce qui dépasse sa place, une
        fois les MP perdues, est perdu au prorata, sans compter comme une destruction.
        """
        for ident, count in sorted(self.people_aboard().items()):
            fleet = self.fleets[ident]
            if not count or fleet.owner == self.cargo_owners[ident]:
                continue
            self.cargo_owners[ident] = fleet.owner
            lapsed = self.convert_cargo.pop(ident, 0)
            if lapsed:
                self.population_cargo[ident] = self.population_cargo.get(ident, 0) + lapsed
                self.event(phase, "convertis_a_bord_sans_foi", ident, fleet.owner, amount=lapsed)
            lost = max(0, fleet.cargo_mp + count - (fleet.vc + fleet.vt * self.players[fleet.owner].car))
            shares = split_cargo_loss(lost, self.population_cargo.get(ident, 0), self.robot_cargo.get(ident, 0))
            for cargo, kind, amount in ((self.population_cargo, "populations", shares[0]),
                                        (self.robot_cargo, "robots", shares[1])):
                if amount:
                    cargo[ident] -= amount
                    self.event(phase, f"perte_{kind}_changement_proprietaire", ident, fleet.owner, amount=amount)
