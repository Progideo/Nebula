"""Brouillons privés et transitions, séparés des dépôts et du moteur."""

from dataclasses import dataclass, replace
from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from threading import Lock
from typing import Optional, Protocol, Union

from ._draft_route import graph_of, initial_steps
from .coloniser import (
    complete_supported,
    Action, BUILD_ACTIONS, COMBAT_ACTIONS, CONVERT_EMIGRATIONS, FLEET_BUILD_TYPES, FLEET_TRANSFER_TYPES, MP_ACTIONS,
    POSTURES, ROBOT_ACTIONS, POPULATION_CARGO_ACTIONS, WORLD_FIRE_ACTIONS,
    BATTERY_FIRES, BATTERY_FLEET_FIRES, BATTERY_POPULATION_FIRES, PROTECTION_FIRES, SPY_CATEGORIES,
    DIRECTIONAL_DECLARATIONS, VESSEL_TRANSFERS, WORLD_PROBES, Order, Profile, action_supported,
    armed_neutrals_supported, explorer_meva_mines_supported, missionary_penalties_supported,
    mp_loading_rights_supported, population_capture_supported, population_rights_supported,
)
from .knowledge import (
    CONVERTED_DETAILS, BlackHoleIntel, DetailedFleet, Knowledge, MevaWorldDetails, OwnTreasure, TotalFleet, merchant_is_published,
    carried_converts, carried_people, carried_population, carried_robots, carries_bomb, lowest_population, robotized,
)
from .published_names import PublishedNames


# T09z-d : seul l'effet population est résolu par le profil `explorateur-meva/1`,
# qui refuse la capacité minière (CM) au dépôt. T09z-e : le profil
# `explorateur-meva-mines/1` propose les deux effets.
MEVA_DRAFT_EFFECTS = ("P",)
MEVA_MINES_DRAFT_EFFECTS = ("P", "CM")
MEVA_PLACES = 8

# Liste d'interface distincte des recherches reconnues par le moteur.
DRAFT_RESEARCH = (
    Action.RESEARCH_DEP, Action.RESEARCH_CAR, Action.RESEARCH_ATT,
    Action.RESEARCH_DEF, Action.RESEARCH_RAD, Action.RESEARCH_ALI,
)

ForeignFleet = Union[DetailedFleet, TotalFleet]
FLEET_SCOUTING = PROTECTION_FIRES | {Action.PROBE_VC}
WORLD_TO_FLEET = (Action.TRANSFER_VI_TO_FLEET, Action.TRANSFER_VP_TO_FLEET)
WORLD_TO_MERCHANT_FLEET = (Action.CONVERT_VI_TO_VT_ON_FLEET, Action.CONVERT_VP_TO_VT_ON_FLEET)
FLEET_TO_WORLD = (Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)
TRANSFER_TO_FLEET = (frozenset(FLEET_TRANSFER_TYPES) | frozenset((*WORLD_TO_FLEET, *WORLD_TO_MERCHANT_FLEET))
                     | {Action.CONVERT_VC_TO_VT_ON_FLEET})
DIPLOMATIC_ORDERS = DIRECTIONAL_DECLARATIONS | {Action.GIFT_FLEET, Action.GIFT_WORLD}
TREASURE_ORDERS = frozenset((Action.LOAD_TREASURE, Action.UNLOAD_TREASURE))
# Lot R4 : ordres de robots d'un monde robotisé du Robotron ; « M_m T x R F_f » vise une flotte en orbite.
ROBOT_ORDERS = (Action.BUILD_ROBOTS, Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP,
                Action.ROBOTS_TO_INDUSTRY)
# Lot Q, bloc F (Q40, NBL-D262) : ordres généraux, sans monde ni flotte. Seuls ces ordres resteront hors de l'écran
# de la carte dans la refonte de l'interface.
GENERAL_ORDERS = DIRECTIONAL_DECLARATIONS | {Action.DECLARE_JIHAD, Action.SUPPRESS_AMBUSHES}
TARGETED_ORDERS = (frozenset((Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.MOVE, Action.PROBE_VC, Action.ROBOTS_TO_VC))
                   | frozenset(WORLD_PROBES) | frozenset(FLEET_BUILD_TYPES) | COMBAT_ACTIONS | TRANSFER_TO_FLEET
                   | DIPLOMATIC_ORDERS | CONVERT_EMIGRATIONS | frozenset(BATTERY_FLEET_FIRES)
                   | {Action.LOAD_TREASURE, Action.MEVA, Action.DECLARE_JIHAD, Action.SPY})
WORLD_DEVELOPMENT = (Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY, Action.RAISE_POPULATION_CAP)
REQUIRED_QUANTITY = (frozenset((Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.MEVA, Action.ROBOT_ATTACK, Action.SPY,
                                *WORLD_DEVELOPMENT))
                     | BUILD_ACTIONS | ROBOT_ACTIONS | CONVERT_EMIGRATIONS
                     | frozenset(DRAFT_RESEARCH) | frozenset(VESSEL_TRANSFERS))
# Quantité facultative : « le plus possible » (MP, PC du lot M5, populations des lots C1, C5 et R8).
OPTIONAL_QUANTITY = MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC}
DRAFT_ACTIONS = (TARGETED_ORDERS | REQUIRED_QUANTITY | OPTIONAL_QUANTITY | frozenset(POSTURES)
                 | FLEET_SCOUTING | TREASURE_ORDERS | WORLD_FIRE_ACTIONS
                 | {Action.ROUTE, Action.NAME_WORLD, Action.PLUNDER_WORLD, Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES}
                 | BATTERY_FIRES
                 | {Action.DROP_BOMB, Action.BUILD_BOMB})


class DraftUnavailable(LookupError):
    """Réponse commune à une demande inconnue ou non autorisée."""


class DraftRevisionConflict(ValueError):
    """Le formulaire ne correspond plus à la révision courante."""


class DraftStorageError(RuntimeError):
    """Stockage privé indisponible ou illisible, sans détail à publier."""


@dataclass(frozen=True)
class Draft:
    revision: int
    orders: tuple[Order, ...]
    preview_revision: Optional[int]
    token: str
    _next_id: int


class DraftStorage(Protocol):
    """Seule frontière utilisée par les formulaires. Le service de tours reste distinct."""

    def read(self, account: str, view: Knowledge) -> Draft:
        ...

    def peek(self, account: str, view: Knowledge) -> Optional[Draft]:
        """Lit un brouillon existant sans créer la révision zéro."""
        ...

    def checked(self, account: str, view: Knowledge, *, revision: int, token: str) -> Draft:
        ...

    def change(
        self, account: str, view: Knowledge, *, revision: int, token: str, operation: str,
        row: Optional[str] = None, order: Optional[Order] = None,
    ) -> Draft:
        ...


def _new_draft() -> Draft:
    return Draft(0, (), None, token_urlsafe(32), 1)


def _check_draft(draft: Optional[Draft], revision: int, token: str) -> Draft:
    if draft is None or not compare_digest(draft.token.encode("ascii"), token.encode("utf-8")):
        raise DraftUnavailable()
    if revision != draft.revision:
        raise DraftRevisionConflict()
    return draft


def _change_draft(draft: Draft, operation: str, row: Optional[str], order: Optional[Order]) -> Draft:
    if operation == "apercu":
        return replace(draft, preview_revision=draft.revision)
    if operation == "ajouter" and order is not None:
        new = replace(order, id=f"o{draft._next_id:03d}")
        return replace(draft, revision=draft.revision + 1, orders=(*draft.orders, new),
                       _next_id=draft._next_id + 1)
    if operation == "enlever" or operation == "modifier" and order is not None:
        if not any(line.id == row for line in draft.orders):
            raise DraftUnavailable()
        if operation == "enlever":
            orders = tuple(line for line in draft.orders if line.id != row)
        else:
            orders = tuple(replace(order, id=line.id) if line.id == row else line for line in draft.orders)
        return replace(draft, revision=draft.revision + 1, orders=orders)
    raise DraftUnavailable()


class DraftStore:
    """Une copie par compte, partie et rapport publié, dans ce processus."""

    def __init__(self):
        self._drafts: dict[tuple[str, str, int], Draft] = {}
        self._lock = Lock()

    def _get(self, key: tuple[str, str, int]) -> Draft:
        if key not in self._drafts:
            self._drafts[key] = _new_draft()
        return self._drafts[key]

    def read(self, account: str, view: Knowledge) -> Draft:
        with self._lock:
            return self._get((account, view.game, view.turn))

    def peek(self, account: str, view: Knowledge) -> Optional[Draft]:
        with self._lock:
            return self._drafts.get((account, view.game, view.turn))

    def checked(self, account: str, view: Knowledge, *, revision: int, token: str) -> Draft:
        """Capture atomiquement la révision explicitement confirmée."""
        with self._lock:
            return _check_draft(self._get((account, view.game, view.turn)), revision, token)

    def change(
        self, account: str, view: Knowledge, *, revision: int, token: str, operation: str,
        row: Optional[str] = None, order: Optional[Order] = None,
    ) -> Draft:
        """Vérification et édition indivisibles. Ne reçoit aucun dépôt officiel."""
        key = account, view.game, view.turn
        with self._lock:
            draft = _check_draft(self._get(key), revision, token)
            result = _change_draft(draft, operation, row, order)
            self._drafts[key] = result
            return result


@dataclass(frozen=True)
class OrderChoice:
    action: Action
    subject: str
    targets: tuple[str, ...] = ()
    neutral_targets: tuple[str, ...] = ()
    conditional_loading: bool = False
    vacant_world: bool = False  # Lot C4 : déchargement sur un monde neutre sans population (NBL-D125).


def published_recipients(view: Knowledge, names: Optional[PublishedNames],
                         profile: Optional[Profile] = None) -> tuple[str, ...]:
    if names is None:
        if profile is not None and population_rights_supported(profile):
            # Lot C3 (NBL-D120) : sans rubrique des noms, les rencontres publiées, comme « J:j » (NBL-D62).
            return tuple(sorted(set(view.encounters) - {view.player}))
        return ()
    if (type(names) is not PublishedNames
            or (names.game, names.player, names.turn) != (view.game, view.player, view.turn)
            or type(names.names) is not tuple or any(type(name) is not str or not name for name in names.names)):
        raise DraftUnavailable()
    return tuple(sorted(set(names.names) - {view.player}))


def meva_places(view: Knowledge, world: str) -> Optional[int]:
    """Places restantes `max(0, 8 − E)` (D31) d'après le seul indicateur du dernier rapport."""
    intel = next((item for item in view.worlds if item.id == world), None)
    if intel is None or intel.seen_turn != view.turn or not isinstance(intel.details, MevaWorldDetails):
        return None
    return max(0, MEVA_PLACES - intel.details.meva_count)


def choices(view: Knowledge, world: Optional[str], profile: Profile = Profile(), *,
            foreign_fleets: tuple[ForeignFleet, ...] = (), recipients: tuple[str, ...] = (),
            own_role: Optional[str] = None) -> tuple[OrderChoice, ...]:
    """`own_role` est la classe du joueur lui-même, fournie seulement par les profils MEVA, Missionnaire et R4 à R6."""
    if world is None:
        general = [OrderChoice(action, view.player, recipients) for action in Action
                   if recipients and action in DIRECTIONAL_DECLARATIONS and action_supported(profile, action)]
        met = tuple(sorted(set(view.encounters) - {view.player}))
        if met and own_role == "missionnaire" and action_supported(profile, Action.DECLARE_JIHAD):
            # Lot Q, bloc F (Q40) : « J:j » vise un joueur rencontré (NBL-D62) ; classe et délai au dépôt.
            general.append(OrderChoice(Action.DECLARE_JIHAD, view.player, met))
        if action_supported(profile, Action.SUPPRESS_AMBUSHES):
            general.append(OrderChoice(Action.SUPPRESS_AMBUSHES, view.player))
        return tuple(general)
    worlds = {item.id: item for item in view.worlds}
    intel = worlds.get(world)
    if intel is None:
        return ()
    targets = tuple(sorted(set(intel.links) & worlds.keys()))
    complete = complete_supported(profile)  # NBL-D347, NBL-D348, NBL-D350 : neutre, mines, flottes vidées.
    own_fleets = tuple(f for f in sorted(view.own_fleets, key=lambda f: f.id) if f.world == world)
    owned = intel.seen_turn == view.turn and intel.details and intel.details.owner == view.player
    # NBL-D384 (`complet/1`) : flottes d'autrui, puis neutres, qui reçoivent aussi des VC et des VT construits.
    others = {f.id: f.owner for f in foreign_fleets if complete and f.world == world and f.owner != view.player}
    neutral_hosts = tuple(sorted(ident for ident, owner in others.items() if owner is None))
    hosts = tuple(f.id for f in own_fleets) + tuple(sorted(set(others) - set(neutral_hosts))) + neutral_hosts
    options = []
    if targets and owned:
        if action_supported(profile, Action.EMIGRATE_ROBOTS) and robotized(intel.details):
            # Lot R6 (R02 § IV.2 p. 15, NBL-D90) : un monde robotisé, quel que soit son propriétaire, émigre
            # des robots ; ses voisins vus au tour sont proposés, l'aperçu tranche (NBL-D93).
            options.append(OrderChoice(Action.EMIGRATE_ROBOTS, world, targets))
        else:
            options.append(OrderChoice(Action.EMIGRATE, world, targets))
        options.extend(OrderChoice(action, world, targets) for action, ship in WORLD_PROBES.items()
                       if action_supported(profile, action) and getattr(intel.details, ship) > 0)
        if action_supported(profile, Action.EMIGRATE_POPULATIONS) and not robotized(intel.details):
            # Lot Q, bloc F (Q40) : « E x C » et « E x P » du lot M4, jusqu'ici ordres structurés seulement.
            converts = intel.details.converts if isinstance(intel.details, CONVERTED_DETAILS) else 0
            options.extend(OrderChoice(action, world, targets) for action in CONVERT_EMIGRATIONS
                           if converts or action is Action.EMIGRATE_POPULATIONS)
    if (owned or complete) and action_supported(profile, Action.SUPPRESS_AMBUSH):  # NBL-D437 dans `complet/1`.
        # Lot Q, bloc F (Q40) : « Z m » sur son propre monde, au poids 1 et pour ce tour (M10d).
        options.append(OrderChoice(Action.SUPPRESS_AMBUSH, world))
    if targets:
        options.extend(OrderChoice(Action.MOVE, fleet.id, targets) for fleet in own_fleets)
    if (own_fleets and view.dep >= 2 and action_supported(profile, Action.ROUTE)
            and initial_steps(graph_of(view, profile), world)):
        options.extend(OrderChoice(Action.ROUTE, fleet.id) for fleet in own_fleets)
    # Une conversion peut être préparée pour un monde signalé en prévision
    # d'une acquisition ; l'aperçu n'annonce jamais que celle-ci réussira.
    options.append(OrderChoice(Action.VP_TO_VI, world))
    if owned:
        for action in (Action.BUILD_VC, Action.BUILD_VT, Action.BUILD_VI, Action.BUILD_VP):
            if not action_supported(profile, action):
                continue
            if action not in FLEET_BUILD_TYPES:
                options.append(OrderChoice(action, world))
            elif hosts:
                options.append(OrderChoice(action, world, hosts, neutral_hosts))
        options.extend(OrderChoice(action, world) for action in DRAFT_RESEARCH if action_supported(profile, action))
        options.extend(OrderChoice(action, world) for action in WORLD_DEVELOPMENT if action_supported(profile, action))
        if action_supported(profile, Action.SPY):
            options.append(OrderChoice(Action.SPY, world, SPY_CATEGORIES))
        hostile = tuple(sorted({f.id for f in foreign_fleets if f.world == world and f.owner != view.player}))
        if complete and hostile:
            unowned = tuple(sorted({f.id for f in foreign_fleets if f.world == world and f.owner is None}))
            options.extend(OrderChoice(action, world, hostile, unowned) for action in BATTERY_FLEET_FIRES)
        if complete and not robotized(intel.details):
            # Les convertis, et leur Foi à surveiller, ne se visent que s'il y en a.
            converted = isinstance(intel.details, CONVERTED_DETAILS)
            options.extend(OrderChoice(action, world) for action in sorted(BATTERY_POPULATION_FIRES)
                           if converted or action is Action.FIRE_VP_NONCONVERTS)
        if own_role == "robotron" and complete and not robotized(intel.details):
            options.append(OrderChoice(Action.BUILD_ROBOTS, world))  # NBL-D389 : ils attaquent sa population.
        if own_role == "robotron" and robotized(intel.details):
            # Lot R4 (R02 § VI.5.1 p. 32, NBL-D77) : seulement sur un monde robotisé du Robotron.
            for action in ROBOT_ORDERS:
                if not action_supported(profile, action):
                    continue
                if action is not Action.ROBOTS_TO_VC:
                    options.append(OrderChoice(action, world))
                elif hosts:
                    options.append(OrderChoice(action, world, hosts, neutral_hosts))
    if not isinstance(intel, BlackHoleIntel):
        if recipients and action_supported(profile, Action.GIFT_WORLD):
            options.append(OrderChoice(Action.GIFT_WORLD, world, recipients))
        if recipients and action_supported(profile, Action.GIFT_FLEET):
            options.extend(OrderChoice(Action.GIFT_FLEET, fleet.id, recipients) for fleet in own_fleets)
            if own_fleets:  # NBL-D398 : une flotte prise ou piratée ce tour peut être offerte aussitôt.
                options.extend(OrderChoice(Action.GIFT_FLEET, ident, recipients) for ident in sorted(others))
        known_merchant = bool(own_fleets) and merchant_is_published(view)
        if known_merchant and action_supported(profile, Action.CONVERT_VC_TO_VT):
            options.extend(OrderChoice(Action.CONVERT_VC_TO_VT, f.id) for f in own_fleets)
        merchant_transfer = Action.CONVERT_VC_TO_VT_ON_FLEET
        if len(own_fleets) + len(others) > 1 and known_merchant and action_supported(profile, merchant_transfer):
            options.extend(OrderChoice(merchant_transfer, source.id,  # NBL-D449 : aussi vers la flotte d'autrui.
                                       tuple(ident for ident in hosts if ident != source.id), neutral_hosts)
                           for source in own_fleets)
        if targets and action_supported(profile, Action.PROBE_VC):
            options.extend(OrderChoice(Action.PROBE_VC, f.id, targets) for f in own_fleets if f.vc)
        if action_supported(profile, Action.MEVA) and own_role == "explorateur":
            # R02 § VI.6.2 : flotte propre en orbite avec au moins un VC publié.
            effects = MEVA_MINES_DRAFT_EFFECTS if explorer_meva_mines_supported(profile) else MEVA_DRAFT_EFFECTS
            options.extend(OrderChoice(Action.MEVA, f.id, effects) for f in own_fleets if f.vc)
        details = intel.details if intel.seen_turn == view.turn else None
        # La possession peut être acquise par émigration au poids 5. Ce
        # choix ne permet pas à lui seul de déposer l’ordre sur un monde neutre.
        if known_merchant and (details is None or details.owner in (None, view.player)):
            options.extend(OrderChoice(action, world, hosts, neutral_hosts)
                           for action in WORLD_TO_MERCHANT_FLEET if action_supported(profile, action))
        if action_supported(profile, Action.NAME_WORLD) and (details is None or not details.mining_capacity
                                                             or complete_supported(profile)):  # NBL-D333 : mines.
            options.append(OrderChoice(Action.NAME_WORLD, world))
        if action_supported(profile, Action.PLUNDER_WORLD):
            options.append(OrderChoice(Action.PLUNDER_WORLD, world))
        if (own_role == "robotron" and action_supported(profile, Action.ROBOT_ATTACK) and details is not None
                and (complete or not details.mining_capacity)):
            # Lot R5 (R02 § VI.5.1 pp. 31–32, NBL-D83) : la flotte lance des robots sur son monde d'orbite.
            options.extend(OrderChoice(Action.ROBOT_ATTACK, f.id) for f in own_fleets if f.vc)
        if action_supported(profile, Action.BUILD_BOMB):
            # Lot R7 (R02 § VII.1.4 p. 39, NBL-D96) : toute classe admise transforme 25 VC d'une flotte en bombe ;
            # une flotte qui porte déjà une bombe (`bombe_deja_transportee`) ou que la construction viderait
            # (`bombe_flotte_videe_hors_tranche`) n'est pas proposée.
            options.extend(OrderChoice(Action.BUILD_BOMB, f.id) for f in own_fleets
                           if f.vc >= 25 and (complete or f.vc - 25 + f.vt > 0) and not carries_bomb(f))
        if action_supported(profile, Action.DROP_BOMB) and details is not None and (
                not details.mining_capacity or complete_supported(profile)):
            # Lot R7 (NBL-D97, NBL-D101) : une flotte qui porte la bombe (`F#`) la largue sur son monde d'orbite ;
            # mines comprises dans `complet/1` (NBL-D337).
            options.extend(OrderChoice(Action.DROP_BOMB, f.id) for f in own_fleets if carries_bomb(f))
        foreign_world = (details is not None and (complete or details.owner != view.player  # NBL-D440 : aussi le sien.
                         and details.owner is not None and not details.mining_capacity))
        if (action_supported(profile, Action.FIRE_PROTECTIONS) and details is not None
                and (own_role != "missionnaire" or missionary_penalties_supported(profile))
                and foreign_world and (details.vi or details.vp)):
            options.extend(OrderChoice(action, f.id) for action in sorted(PROTECTION_FIRES)
                           if action_supported(profile, action) for f in own_fleets if f.vc + f.vt)
        if (foreign_world
                and (own_role != "missionnaire" or missionary_penalties_supported(profile))):
            # Lot Q, bloc F (Q40) : « F_f * P » et « F_f * I » du lot R9 sur le monde d'orbite d'un autre joueur.
            options.extend(OrderChoice(action, f.id) for action in sorted(WORLD_FIRE_ACTIONS, key=lambda a: a.value)
                           if action_supported(profile, action) for f in own_fleets if f.vc + f.vt)
        for action in POSTURES:
            if action_supported(profile, action):
                options.extend(OrderChoice(action, f.id) for f in own_fleets)
        seen_targets = tuple(sorted({f.id for f in foreign_fleets
                                     if f.world == world and f.owner not in (None, view.player)}))
        present = set(seen_targets) | {f.id for f in own_fleets}
        if owned:
            if action_supported(profile, Action.VI_TO_VP):
                options.append(OrderChoice(Action.VI_TO_VP, world))
            if present:
                options.extend(OrderChoice(action, world, tuple(sorted(present | set(neutral_hosts))), neutral_hosts)
                               for action in WORLD_TO_FLEET
                               if action_supported(profile, action))
        if details is not None and (complete or details.owner is not None):  # NBL-D392 : sur un monde neutre aussi.
            for action in FLEET_TO_WORLD:
                if action_supported(profile, action):
                    options.extend(OrderChoice(action, f.id) for f in own_fleets)
        neutral_targets = (tuple(sorted({f.id for f in foreign_fleets if f.world == world and f.owner is None}))
                           if armed_neutrals_supported(profile) else ())
        for source in own_fleets:
            recipients = tuple(sorted((present | set(neutral_targets)) - {source.id}))
            if recipients:
                options.extend(OrderChoice(action, source.id, recipients, neutral_targets)
                               for action in FLEET_TRANSFER_TYPES if action_supported(profile, action))
        # Lot M6 : le Missionnaire peut tirer, au prix de ses points (NBL-D59).
        if complete:
            seen_targets = tuple(sorted({f.id for f in foreign_fleets if f.world == world and f.owner != view.player}))
        if seen_targets and (own_role != "missionnaire" or missionary_penalties_supported(profile)):
            for action in (Action.FIRE, Action.CONDITIONAL_FIRE):
                if action_supported(profile, action):
                    options.extend(OrderChoice(action, f.id, seen_targets) for f in own_fleets if f.vc + f.vt)
        if action_supported(profile, Action.UNLOAD_MP):
            options.extend(OrderChoice(Action.UNLOAD_MP, fleet.id) for fleet in own_fleets)
        if action_supported(profile, Action.UNLOAD_PC):
            # Lot Q, bloc F (Q40) : « F_f D (x) PC » du lot M5, sur tout monde ordinaire (NBL-D56).
            options.extend(OrderChoice(Action.UNLOAD_PC, fleet.id) for fleet in own_fleets if fleet.cargo_mp)
        foreign_loading = (mp_loading_rights_supported(profile) and details is not None
                           and details.owner not in (None, view.player))
        if action_supported(profile, Action.LOAD_MP) and (owned or foreign_loading):
            options.extend(OrderChoice(Action.LOAD_MP, fleet.id, conditional_loading=foreign_loading)
                           for fleet in own_fleets)
        # Lot C3 (NBL-D121) : aussi sur le monde ordinaire d'un autre joueur, sous réserve de sa déclaration.
        foreign_cargo = (population_rights_supported(profile) and details is not None
                         and details.owner not in (None, view.player))
        if (action_supported(profile, Action.LOAD_POPULATION) and (owned or foreign_cargo)
                and (complete or not details.mining_capacity) and (complete or not robotized(details))):
            # NBL-D401 : dans `complet/1`, des humains se déchargent aussi sur un monde robotisé et le combattent.
            # Lot C1 (NBL-D108, NBL-D113) : son propre monde ordinaire et humain, hors mine ; une flotte
            # porteuse de bombe ne charge pas de populations ; on décharge seulement ce qu'on transporte.
            options.extend(OrderChoice(Action.UNLOAD_POPULATION, f.id, conditional_loading=foreign_cargo)
                           for f in own_fleets if carried_population(f))
            # On charge seulement s'il reste de la place (VC + CAR × VT − MP − cargaison) et que le monde garde
            # un habitant (NBL-D109). La vue publiée ne porte pas la CAR, connue d'au moins 1 : une flotte
            # qui a des VT peut avoir de la place ; une flotte sans VT n'en a que si VC > MP + cargaison.
            if details.population > (not complete) and not robotized(details):  # NBL-D447 : on peut vider le monde.
                options.extend(OrderChoice(Action.LOAD_POPULATION, f.id, conditional_loading=foreign_cargo)
                               for f in own_fleets
                               if (f.vt or f.vc > f.cargo_mp + carried_population(f)) and (complete or not carries_bomb(f)))
        # NBL-D396 : dans `complet/1`, le droit déclaré vaut aussi pour les convertis et pour les robots.
        foreign_people = complete and foreign_cargo
        if (action_supported(profile, Action.LOAD_CONVERTS) and (owned or foreign_people)
                and (complete or not details.mining_capacity)
                and (complete or not robotized(details))):
            # Lot Q, bloc F (Q40) : « C x C », « D x C », « C x P », « D x P » du lot C5, sur son propre monde.
            mine = (details.converts if isinstance(details, CONVERTED_DETAILS) and details.faith == view.player
                    else 0)
            options.extend(OrderChoice(Action.UNLOAD_CONVERTS, f.id, conditional_loading=foreign_people)
                           for f in own_fleets if carried_converts(f))
            options.extend(OrderChoice(Action.UNLOAD_POPULATIONS, f.id, conditional_loading=foreign_people)
                           for f in own_fleets
                           if carried_population(f) + carried_converts(f))
            if details.population > (not complete) and not robotized(details):
                roomy = tuple(f for f in own_fleets
                              if (f.vt or f.vc > f.cargo_mp + carried_people(f)) and (complete or not carries_bomb(f)))
                if mine and own_role in (None, "missionnaire"):
                    options.extend(OrderChoice(Action.LOAD_CONVERTS, f.id, conditional_loading=foreign_people)
                                   for f in roomy)
                options.extend(OrderChoice(Action.LOAD_POPULATIONS, f.id, conditional_loading=foreign_people)
                               for f in roomy)
        if (population_capture_supported(profile) and details is not None and details.owner is None
                and (complete or not details.mining_capacity) and not lowest_population(details)):
            # Lot C4 (NBL-D125, NBL-D126) : R02 § V.3 p. 24, un monde neutre sans population (ni même un robot)
            # est pris par le déchargement, comme par une émigration.
            options.extend(OrderChoice(Action.UNLOAD_POPULATION, f.id, conditional_loading=True, vacant_world=True)
                           for f in own_fleets if carried_population(f))
            if complete:  # NBL-D396 : les convertis déchargés prennent aussi le monde, pour leur Foi.
                options.extend(OrderChoice(action, f.id, conditional_loading=True, vacant_world=True)
                               for action, carried in ((Action.UNLOAD_CONVERTS, carried_converts),
                                                       (Action.UNLOAD_POPULATIONS,
                                                        lambda f: carried_population(f) + carried_converts(f)))
                               for f in own_fleets if carried(f))
        if action_supported(profile, Action.LOAD_ROBOTS) and details is not None and (
                complete or not details.mining_capacity):
            # Lot R8 (NBL-D137, NBL-D138) : robots chargés sur son propre monde robotisé qui en garde un ; déchargés
            # sur son monde, sur celui d'un déclarant (« DP ») ou sur un monde neutre sans population.
            if (owned or foreign_people) and (  # NBL-D448 : tout chargeur déclaré.
                    robotized(details) and details.population > (not complete)):
                options.extend(OrderChoice(Action.LOAD_ROBOTS, f.id, conditional_loading=foreign_people)
                               for f in own_fleets
                               if (f.vt or f.vc > f.cargo_mp + carried_people(f)) and (complete or not carries_bomb(f)))
            if details.owner is not None or not lowest_population(details):
                foreign = details.owner not in (None, view.player)
                options.extend(OrderChoice(Action.UNLOAD_ROBOTS, f.id, conditional_loading=foreign,
                                           vacant_world=details.owner is None)
                               for f in own_fleets if carried_robots(f))
    return tuple(options)


def treasure_entry_anchor(action: Action, piece: OwnTreasure) -> str:
    return f"saisie-tresors-{action.value}-{sha256(piece.id.encode('utf-8')).hexdigest()}"


def world_of(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = (),
             foreign_fleets: tuple[ForeignFleet, ...] = ()) -> Optional[str]:
    """Classement d'affichage, indépendant de l'ordre de résolution. `foreign_fleets` : pour le cadeau d'une flotte
    que l'auteur compte prendre (NBL-D398)."""
    if order.action in TREASURE_ORDERS:
        return next((piece.world for piece in own_treasures if piece.id == order.subject), None)
    transfer = VESSEL_TRANSFERS.get(order.action)
    if (order.action in {Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.NAME_WORLD, Action.PLUNDER_WORLD,
                         Action.GIFT_WORLD, Action.SUPPRESS_AMBUSH, Action.SPY, *BATTERY_FIRES, *CONVERT_EMIGRATIONS}
            or order.action in BUILD_ACTIONS or order.action in ROBOT_ACTIONS
            or transfer is not None and transfer.source_world
            or order.action in DRAFT_RESEARCH or order.action in WORLD_DEVELOPMENT or order.action in WORLD_PROBES):
        return order.subject
    if (order.action in (Action.MOVE, Action.ROUTE, Action.GIFT_FLEET) or transfer is not None
            or order.action in OPTIONAL_QUANTITY or order.action in COMBAT_ACTIONS
            or order.action in POSTURES or order.action in FLEET_SCOUTING or order.action in WORLD_FIRE_ACTIONS
            or order.action in (Action.MEVA, Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB)):
        fleets = view.own_fleets + (tuple(foreign_fleets or ()) if order.action is Action.GIFT_FLEET else ())
        return next((fleet.world for fleet in fleets if fleet.id == order.subject), None)
    return None
