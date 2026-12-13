"""Poids 1 de R02, résolution des déclarations directionnelles."""

from collections import defaultdict
from dataclasses import dataclass, field, replace
from enum import Enum
from types import MappingProxyType

from .coloniser import InvalidTurn, Outcome
from .published_names import PublishedNames, bind_published_names


DECLARATION_RULE = "declarations-r02/1"


class Permission(str, Enum):
    ALLIANCE = "alliance"
    LOAD_MP = "charge_mp"
    LOAD_POPULATION = "charge_population"
    UNLOAD_POPULATION = "decharge_population"
    PLUNDER = "pillage"


class DeclarationAction(str, Enum):
    ALLY = "declarer_allie"
    ENEMY = "declarer_ennemi"
    GRANT_LOAD_MP = "declarer_chargeur_mp"
    REVOKE_LOAD_MP = "retirer_chargeur_mp"
    GRANT_LOAD_POPULATION = "declarer_chargeur_population"
    REVOKE_LOAD_POPULATION = "retirer_chargeur_population"
    GRANT_UNLOAD_POPULATION = "declarer_dechargeur_population"
    REVOKE_UNLOAD_POPULATION = "retirer_dechargeur_population"
    GRANT_PLUNDER = "declarer_pilleur"
    REVOKE_PLUNDER = "retirer_pilleur"


_RULES = MappingProxyType({
    DeclarationAction.ALLY: (Permission.ALLIANCE, True, "A : j"),
    DeclarationAction.ENEMY: (Permission.ALLIANCE, False, "E : j"),
    DeclarationAction.GRANT_LOAD_MP: (Permission.LOAD_MP, True, "C : j"),
    DeclarationAction.REVOKE_LOAD_MP: (Permission.LOAD_MP, False, "N : j"),
    DeclarationAction.GRANT_LOAD_POPULATION: (Permission.LOAD_POPULATION, True, "CP : j"),
    DeclarationAction.REVOKE_LOAD_POPULATION: (Permission.LOAD_POPULATION, False, "NCP : j"),
    DeclarationAction.GRANT_UNLOAD_POPULATION: (Permission.UNLOAD_POPULATION, True, "DP : j"),
    DeclarationAction.REVOKE_UNLOAD_POPULATION: (Permission.UNLOAD_POPULATION, False, "NDP : j"),
    DeclarationAction.GRANT_PLUNDER: (Permission.PLUNDER, True, "PI : j"),
    DeclarationAction.REVOKE_PLUNDER: (Permission.PLUNDER, False, "NPI : j"),
})
HISTORICAL_DECLARATIONS = MappingProxyType({action: rule[2] for action, rule in _RULES.items()})


@dataclass(frozen=True)
class DeclarationState:
    """État d'arbitrage privé au dernier poids 1 résolu. Les droits absents sont inactifs."""

    game: str
    turn: int
    players: frozenset[str]
    grants: frozenset[tuple[str, str, Permission]] = frozenset()

    def allows(self, declarant: str, target: str, permission: Permission) -> bool:
        return (type(permission) is Permission and _label(declarant) and _label(target)
                and (declarant, target, permission) in self.grants)

    def pairs(self, permission: Permission) -> frozenset[tuple[str, str]]:
        """Sens (déclarant, bénéficiaire), utilisable par une phase ultérieure."""
        return frozenset((source, target) for source, target, granted in self.grants if granted is permission)


@dataclass(frozen=True)
class DeclarationOrder:
    id: str
    player: str
    action: DeclarationAction
    target: str


@dataclass(frozen=True)
class DeclarationBatch:
    game: str
    turn: int
    orders: tuple[DeclarationOrder, ...]


@dataclass(frozen=True)
class DeclarationChange:
    declarant: str
    target: str
    permission: Permission
    enabled: bool


@dataclass(frozen=True)
class DeclarationResult:
    """Résultat d'arbitrage interne. Ni les droits ni les changements ne sont des rapports joueurs."""

    state: DeclarationState
    outcomes: tuple[Outcome, ...]
    changes: tuple[DeclarationChange, ...]
    version: str = field(default=DECLARATION_RULE, init=False)


def _label(value):
    return type(value) is str and bool(value.strip())


def _check_state(state):
    if (type(state) is not DeclarationState or not _label(state.game)
            or type(state.turn) is not int or state.turn < 0
            or type(state.players) is not frozenset or not state.players or not all(map(_label, state.players))
            or type(state.grants) is not frozenset):
        raise InvalidTurn("etat_declarations_invalide")
    for grant in state.grants:
        if (type(grant) is not tuple or len(grant) != 3 or not _label(grant[0]) or not _label(grant[1])
                or grant[0] not in state.players or grant[1] not in state.players
                or grant[0] == grant[1] or type(grant[2]) is not Permission):
            raise InvalidTurn("etat_declarations_invalide")


def resolve_declarations_v1(state: DeclarationState, batch: DeclarationBatch,
                             prior_names: tuple[PublishedNames, ...]) -> DeclarationResult:
    """Applique chaque changement admissible au poids 1, sans ordre de priorité."""
    _check_batch(state, batch)
    names = bind_published_names(prior_names, state.players, game=state.game, turn=batch.turn)
    return _apply(state, batch, lambda order: names[order.player].permits_reference(
        order.target, game=state.game, turn=batch.turn, player=order.player))


def resolve_declarations_among_players(state: DeclarationState, batch: DeclarationBatch) -> DeclarationResult:
    """Même résolution, pour un profil sans rubrique des noms officiels (lot C3, NBL-D120).

    La cible doit être un autre participant ; le dépôt a déjà exigé qu'elle figure parmi les rencontres
    publiées de l'auteur (comme « J:j », NBL-D62). Un pseudonyme inconnu ou le sien reçoivent le même refus.
    """
    _check_batch(state, batch)
    return _apply(state, batch, lambda order: order.target in state.players and order.target != order.player)


def _check_batch(state, batch):
    _check_state(state)
    if (type(batch) is not DeclarationBatch or batch.game != state.game
            or type(batch.turn) is not int or batch.turn != state.turn + 1):
        raise InvalidTurn("lot_declarations_non_rattache")
    if (type(batch.orders) is not tuple or any(
        type(o) is not DeclarationOrder or not _label(o.id) or not _label(o.player)
        or o.player not in state.players or not _label(o.target) or type(o.action) is not DeclarationAction
        for o in batch.orders
    ) or len({o.id for o in batch.orders}) != len(batch.orders)):
        raise InvalidTurn("ordre_declaration_invalide")


def _apply(state, batch, permits) -> DeclarationResult:
    outcomes = []
    requests = defaultdict(lambda: defaultdict(list))
    for order in sorted(batch.orders, key=lambda o: o.id):
        permitted = permits(order)
        outcomes.append(Outcome(order.id, order.player, "1", permitted,
                                None if permitted else "destinataire_non_autorise"))
        if permitted:
            permission, enabled, _ = _RULES[order.action]
            requests[order.player, order.target, permission][enabled].append(order.id)

    conflicts = tuple(sorted(tuple(sorted(signs[False] + signs[True]))
                             for signs in requests.values() if len(signs) > 1))
    if conflicts:
        raise InvalidTurn("declarations_contradictoires", conflicts)
    grants = set(state.grants)
    changes = []
    for key, signs in sorted(requests.items()):
        enabled = next(iter(signs))  # Une seule valeur possible, pas de priorité de saisie.
        if enabled != (key in grants):
            changes.append(DeclarationChange(*key, enabled))
            if enabled:
                grants.add(key)
            else:
                grants.remove(key)
    return DeclarationResult(replace(state, turn=batch.turn, grants=frozenset(grants)),
                             tuple(outcomes), tuple(changes))
