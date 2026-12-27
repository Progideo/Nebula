"""Dépôts, clôture et autorisation de la tranche Coloniser N, en mémoire."""

from collections import OrderedDict, defaultdict
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from hashlib import sha256
import json
from threading import Lock
from typing import Callable, Mapping, Optional

from .coloniser import (
    Action, COMBAT_ACTIONS, DrawSource, EngineOrder, FrozenOrders, FrozenOrdersWithNames, InvalidTurn, Order, DIRECTIONAL_DECLARATIONS, Player, Profile,
    RouteOrder, Snapshot, UnsupportedScenario, WorldNameOrder, _check_snapshot, frozen_names_supported, piracy_supported, pirate_plunder_supported,
    mp_loading_rights_supported, plunder_declarations_supported, transfer_supported, alliances_supported, diplomacy_supported,
    combat_fallback_supported, explorer_discovery_supported, explorer_meva_supported, missionary_converts_supported, missionary_jihad_supported, missionary_penalties_supported, missionary_possession_supported, order_shape, robotron_bomb_supported, robotron_combat_supported, robotron_construction_supported, robotron_robots_supported, static_treasures_supported, treasure_unload_available, treasure_unload_supported, treasure_web_supported,
    valid_mp_loading_grants, valid_alliance_grants, valid_plunder_grants, population_cargo_supported,
    POPULATION_DECLARATIONS, population_rights_supported, valid_population_grants, convert_cargo_supported,
    robot_cargo_supported, research_supported, complete_supported,
)
from ._combat_guard import combat_guard, fiche_research_refusals
from ._combat_turn import fire_may_deplete
from .exploration import ExplorerLedgerEntry
from ._jihad_turn import Jihad, declaration_refusal, jihad_fire_may_deplete, jihad_targets
from .knowledge import (
    Diagnostic, Knowledge, Review, TotalFleet, bombs_report_matches, converts_report_matches, robots_report_matches,
    population_cargo_report_matches, population_cargo_deposit_refusals, convert_cargo_report_matches,
    robot_cargo_report_matches,
    treasure_order_available, treasure_transfer_limited, validate,
)
from .research import ResearchCredit, ResearchOutsideSlice, ResearchTerms, Technology, allocate_research, standard_terms
from .publication import (
    GamePublication, OwnArchive, PlayerAccessDenied, PublicationError, PublishedReport, PublishedTreasureReport,
    following_snapshot, treasure_report_matches,
)
from .published_names import NamesFreeze, PublishedNames
from .refereeing import RefereeTurn, project_referee_turn
from .treasure_inventory import TreasureLocation, holder_fingerprints, valid_inventory
from .turn_account import TurnAccount, fleet_paths, turn_account, whole_facts


def own_research(me) -> tuple[tuple[Technology, ResearchTerms, ResearchCredit], ...]:
    """Niveau et crédit de chaque technologie que porte la fiche du joueur."""
    fields = {Technology.DEP: "dep", Technology.CAR: "car", Technology.ATT: "att", Technology.DEF: "def",
              Technology.RAD: "rad", Technology.ALI: "ali"}
    return tuple((category, standard_terms(me.role, category),
                  ResearchCredit(me.defence if category is Technology.DEF else getattr(me, name), getattr(me, f"{name}_credit")))
                 for category, name in fields.items() if hasattr(me, f"{name}_credit"))


def _jihad_overkill(initial: Snapshot, published: PublishedReport, player: str,
                   orders: tuple[Order, ...], *, every_shot: bool = False) -> dict[str, tuple[str, ...]]:
    """NBL-D63 : tirs du Missionnaire en Jihad qui pourraient vider une flotte de sa cible.

    La base refuse à la résolution une flotte vidée par un tir ; le +4 peut vider
    une flotte que M6 laisserait en vie. La garde ne lit que ce que l'auteur sait
    déjà : son Jihad (registre d'ouverture, ou déclaration du même lot, qui le
    remplace au poids 1), ses flottes et ses propres ordres, son ATT et son crédit
    de recherche, la taille et le propriétaire publiés de la flotte visée et, s'il
    est publié, le DEF de son propriétaire. Rend les identifiants des tirs refusés, par code.

    `every_shot` (lot C5, NBL-D134) : la cargaison de populations double au plus la défense de la
    flotte visée ; la garde couvre alors tous les tirs directs et conditionnels de toutes les classes
    sur une flotte d'autrui, au pire cas (`fire_may_deplete`, sans le +4 hors de la cible du Jihad).
    """
    me = next((p for p in initial.players if p.id == player), None)
    if me is None or me.role != "missionnaire" and not every_shot:
        return {}
    declared = [o.target for o in orders if o.action is Action.DECLARE_JIHAD]
    aim = declared[-1] if declared else jihad_targets(initial.jihad).get(player)
    if me.role != "missionnaire":
        aim = None
    if aim is None and not every_shot:
        return {}
    shots = [o for o in orders if o.action in (Action.FIRE, Action.CONDITIONAL_FIRE)]
    if not shots:
        return {}
    foreign = {f.id: f for f in published.foreign_fleets}
    own = {f.id: f for f in published.knowledge.own_fleets}
    # Pire cas de l'auteur : ses constructions et transferts du lot vers la flotte
    # tireuse comptent comme des VC, sa recherche ATT du lot comme acquise.
    added = defaultdict(int)
    for o in orders:
        if o.amount is not None and o.target in own and o.action not in (Action.FIRE, Action.CONDITIONAL_FIRE):
            added[o.target] += o.amount
    terms = standard_terms(me.role, Technology.ATT)
    invested = sum(o.amount for o in orders if o.action is Action.RESEARCH_ATT and o.amount)
    try:
        attack = allocate_research(terms, ResearchCredit(me.att, getattr(me, "att_credit", 0)), invested).level
    except (ValueError, ResearchOutsideSlice):
        attack = terms.maximum
    defences = {k.player: k.defence for k in published.known_military}
    by_target = defaultdict(list)
    for o in shots:
        target = foreign.get(o.target)
        if target is not None and (every_shot or aim is not None and target.owner == aim) and o.subject in own:
            by_target[o.target].append(o)
    refused = defaultdict(list)
    for ident, group in sorted(by_target.items()):
        target = foreign[ident]
        total = target.total if isinstance(target, TotalFleet) else target.vc + target.vt
        shooters = tuple((own[o.subject].vc + added[o.subject], own[o.subject].vt) for o in group)
        defence = defences.get(target.owner)
        if aim is not None and target.owner == aim:
            if jihad_fire_may_deplete(shooters, attack, total, defence):
                refused["tir_en_jihad_destruction_complete_hors_tranche"].extend(o.id for o in group)
        elif fire_may_deplete(shooters, attack, total, defence):
            refused["tir_destruction_complete_hors_tranche"].extend(o.id for o in group)
    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items())}


class TurnFlowError(PublicationError):
    """Transition incompatible avec l'état du tour."""


class AuthorizationDenied(PermissionError):
    def __init__(self):
        super().__init__("autorisation_indisponible")


class Mode(str, Enum):
    AUTOMATED = "automatise"
    AUTOMATED_ONR = "automatise_validation_onr"
    REFEREED = "arbitre"


class Role(str, Enum):
    ADMINISTRATOR = "administrateur"
    REFEREE = "arbitre"


@dataclass(frozen=True)
class Receipt:
    turn: int
    revision: int
    registered_at: datetime
    order_count: int


@dataclass(frozen=True)
class PlayerTurn:
    """Un contexte de dépôt propre au joueur, à partir du rapport publié."""

    number: int
    deadline: datetime
    knowledge: Knowledge
    profile: Profile
    receipt: Optional[Receipt]
    sealed: bool
    cutoff_observed: bool = False
    # Classe du joueur lui-même, jointe seulement dans le profil MEVA (T09z-d).
    own_role: Optional[str] = None
    # Lot Q, bloc E (Q36, NBL-D257) : classe et CAR de la fiche, dans tout profil, pour que l'aperçu du brouillon
    # contrôle le lot comme le dépôt (`knowledge.validate`, NBL-D104, NBL-D157). Données propres du joueur.
    fiche_role: Optional[str] = None
    fiche_car: Optional[int] = None
    # NBL-D378 : niveau et crédit de recherche de la fiche, que R02 § IV.3 montre au joueur. Données propres.
    fiche_research: tuple[tuple[Technology, ResearchTerms, ResearchCredit], ...] = ()


@dataclass(frozen=True)
class OwnFiche:
    """Ce que le joueur sait de lui-même hors de son rapport : niveaux, crédits et déclarations toujours en vigueur."""

    player: Player
    plunder: tuple[str, ...] = ()
    mp_loading: tuple[str, ...] = ()
    population_loading: tuple[str, ...] = ()
    population_unloading: tuple[str, ...] = ()
    alliances: tuple[str, ...] = ()
    jihad: Optional[Jihad] = None
    memory: Optional[ExplorerLedgerEntry] = None


def own_fiche(state: Snapshot, player: str) -> OwnFiche:
    """La fiche d'un joueur, tirée de l'instantané par le service : rien de ce qu'un autre a déclaré ou possède."""
    given = lambda grants: tuple(other for giver, other in grants or () if giver == player)
    return OwnFiche(
        next(p for p in state.players if p.id == player), given(state.plunder_grants), given(state.mp_loading_grants),
        given(state.population_loading_grants), given(state.population_unloading_grants), given(state.alliance_grants),
        None if state.jihad is None else next((j for j in state.jihad.jihads if j.missionary == player), None),
        None if state.exploration is None else next((e for e in state.exploration.explorers if e.player == player), None))


@dataclass(frozen=True)
class SubmissionResult:
    review: Review
    receipt: Optional[Receipt] = None


@dataclass(frozen=True)
class AcceptedSubmission:
    player: str
    receipt: Receipt
    orders: tuple[EngineOrder, ...]


@dataclass(frozen=True)
class BatchRef:
    game: str
    turn: int
    snapshot_revision: str
    digest: str


@dataclass(frozen=True)
class ClosedBatch:
    """Trace interne du gel. Ne jamais renvoyer cette structure à un joueur."""

    reference: BatchRef
    accepted: tuple[AcceptedSubmission, ...]
    onr: tuple[str, ...]
    required_role: Optional[Role]
    engine_batch: FrozenOrders
    local_order_ids: tuple[tuple[str, str], ...]
    closed_at: datetime


@dataclass(frozen=True)
class Authorization:
    actor: str
    role: Role
    reference: BatchRef
    recorded_at: datetime
    reason: str


@dataclass
class _Turn:
    initial: Snapshot
    deadline: datetime
    submissions: dict[str, AcceptedSubmission] = field(default_factory=dict)
    batch: Optional[ClosedBatch] = None
    authorization: Optional[Authorization] = None
    cutoff_observed_at: Optional[datetime] = None


def _utc(value: datetime) -> datetime:
    if type(value) is not datetime or value.utcoffset() != timedelta(0):
        raise TurnFlowError("heure_utc_requise")
    return value.astimezone(timezone.utc)


def _label(value) -> bool:
    return type(value) is str and bool(value.strip())


_snapshot_digests: "OrderedDict[int, tuple[Snapshot, object]]" = OrderedDict()  # Identité → (instantané retenu, empreinte commencée).
_snapshot_lock = Lock()


def _snapshot_digest(initial: Snapshot):
    """Début de l'empreinte d'un lot : `["nebula/lot-gele/1",<instantané>,`. Chaque relecture de la partie refait celle de tous les tours ;
    un instantané est immuable, son début d'empreinte ne se calcule qu'une fois (NBL-D433)."""
    with _snapshot_lock:
        known = _snapshot_digests.get(id(initial))  # L'instantané est retenu : son identité ne resservira pas.
        if known is not None:
            _snapshot_digests.move_to_end(id(initial))
            return known[1]
    initial_fields = asdict(initial)
    if initial.plunder_grants is None:
        initial_fields.pop("plunder_grants")  # Empreinte historique des instantanés sans PI/NPI.
    if initial.mp_loading_grants is None:
        initial_fields.pop("mp_loading_grants")
    if initial.treasures is None:
        initial_fields.pop("treasures")
    if initial.exploration is None:
        initial_fields.pop("exploration")
    if initial.converts is None:
        initial_fields.pop("converts")  # Empreinte historique des instantanés sans convertis.
    if initial.jihad is None:
        initial_fields.pop("jihad")  # Lot M7 : empreinte historique des instantanés sans Jihad.
    if initial.robots is None:
        initial_fields.pop("robots")  # Lot R3 : empreinte historique des instantanés sans robots.
    if initial.bombs is None:
        initial_fields.pop("bombs")  # Lot R7 : empreinte historique des instantanés sans bombes.
    if initial.population_cargo is None:
        initial_fields.pop("population_cargo")  # Lot C1 : empreinte historique sans cargaison de populations.
    for name in ("population_loading_grants", "population_unloading_grants"):
        if getattr(initial, name) is None:
            initial_fields.pop(name)  # Lot C3 : empreinte historique sans « CP : j » ni « DP : j ».
    if initial.convert_cargo is None:
        initial_fields.pop("convert_cargo")  # Lot C5 : empreinte historique sans convertis transportés.
    if initial.robot_cargo is None:
        initial_fields.pop("robot_cargo")  # Lot R8 : empreinte historique sans robots transportés.
    if initial.alliance_grants is None:
        initial_fields.pop("alliance_grants")  # Lot « Alliances » : empreinte historique sans « A : j ».
    begun = sha256(b'["nebula/lot-gele/1",')
    begun.update(json.dumps(initial_fields, sort_keys=True, separators=(",", ":")).encode("ascii"))
    begun.update(b",")
    with _snapshot_lock:
        _snapshot_digests[id(initial)] = initial, begun
        while len(_snapshot_digests) > 256:
            _snapshot_digests.popitem(last=False)
    return begun


def _close(
    turn: _Turn, players: tuple[str, ...], mode: Mode, now: datetime,
    *, prior_names: Optional[tuple[PublishedNames, ...]] = None,
) -> ClosedBatch:
    onr = tuple(player for player in players if player not in turn.submissions)
    accepted = tuple(turn.submissions[player] for player in players if player in turn.submissions)
    required = None
    if mode is Mode.REFEREED:
        required = Role.REFEREE
    elif mode is Mode.AUTOMATED_ONR and onr:
        required = Role.ADMINISTRATOR

    # Les identifiants de saisie sont uniques par dépôt, pas par partie.
    # Préfixer par une longueur rend la qualification injective.
    engine_orders = []
    local_ids = []
    revisions = []
    for submission in accepted:
        orders = []
        for order in submission.orders:
            ident = f"{len(order.player)}:{order.player}{order.id}"
            engine_orders.append(replace(order, id=ident))
            local_ids.append((ident, order.id))
            entry = (order.id, order.action.value, order.subject, order.target, order.amount)
            if isinstance(order, RouteOrder):
                entry = (*entry, order.path)
            elif isinstance(order, WorldNameOrder):
                entry = (*entry, order.name)
            orders.append(entry)
        revisions.append((submission.player, submission.receipt.revision,
                          submission.receipt.registered_at.isoformat(), orders))
    initial = turn.initial
    context = (initial.game, initial.turn, initial.revision)
    rest = json.dumps((turn.deadline.isoformat(), mode.value, revisions, onr), sort_keys=True, separators=(",", ":"))
    begun = _snapshot_digest(initial).copy()
    begun.update(rest[1:].encode("ascii"))
    digest = begun.hexdigest()
    if frozen_names_supported(initial.profile):
        if prior_names is None:
            raise TurnFlowError("source_des_noms_geles_non_publiee")
        binding = NamesFreeze.bind(digest, prior_names, players, game=initial.game, turn=initial.turn)
        digest = binding.lot_digest()
        engine_batch = FrozenOrdersWithNames(*context, tuple(engine_orders), binding)
    else:
        if prior_names is not None:
            raise TurnFlowError("noms_geles_hors_profil")
        engine_batch = FrozenOrders(*context, tuple(engine_orders))
    return ClosedBatch(BatchRef(*context, digest), accepted, onr, required,
                       engine_batch, tuple(local_ids), now)


class GameTurns:
    """Frontière applicative de confiance pour une partie, dans un processus.

    Le transport fournit les comptes depuis des sessions authentifiées. Seuls
    submit, receipt, player_turn, report et authorize_exchange sont des opérations joueur.
    L'horloge fournie par le serveur est consultée sous verrou, jamais par le moteur.
    """

    def __init__(
        self, members: Mapping[str, str], initial_reports: tuple[PublishedReport, ...],
        *, clock: Callable[[], datetime], mode: Mode, administrators: tuple[str, ...] = (),
        referee: Optional[str] = None,
    ):
        if type(mode) is not Mode or not callable(clock):
            raise TurnFlowError("configuration_gestion_invalide")
        if type(administrators) is not tuple or any(not _label(a) for a in administrators):
            raise TurnFlowError("administrateurs_invalides")
        if (referee is not None or mode is Mode.REFEREED) and not _label(referee):
            raise TurnFlowError("arbitre_designe_requis")
        if mode is Mode.AUTOMATED_ONR and not administrators:
            raise TurnFlowError("administrateur_habilite_requis")
        self._members = dict(members)
        validation_accounts = (
            (referee,) if mode is Mode.REFEREED else
            administrators if mode is Mode.AUTOMATED_ONR else ()
        )
        if self._members.keys() & set(validation_accounts):
            raise TurnFlowError("compte_joueur_et_role_d_arbitrage_incompatibles")
        self._publication = GamePublication(self._members, initial_reports)
        self._players = tuple(sorted(self._members.values()))
        self._mode, self._clock = mode, clock
        self._administrators, self._referee = frozenset(administrators), referee
        self._turns: dict[int, _Turn] = {}
        self._lock = Lock()

    def _player(self, account: str) -> str:
        if type(account) is not str or account not in self._members:
            raise PlayerAccessDenied()
        return self._members[account]

    def _turn(self, number: int) -> _Turn:
        if type(number) is not int or number not in self._turns:
            raise TurnFlowError("tour_non_ouvert")
        return self._turns[number]

    def _observe_time(self, turn: _Turn) -> datetime:
        """À appeler sous verrou. Une échéance observée ne peut être rouverte."""
        now = _utc(self._clock())
        if turn.cutoff_observed_at is None and now >= turn.deadline:
            turn.cutoff_observed_at = now
        return now

    def _may_authorize(self, actor: str, role: Optional[Role]) -> bool:
        return actor not in self._members and (
            (role is Role.ADMINISTRATOR and actor in self._administrators)
            or (role is Role.REFEREE and actor == self._referee)
        )

    def open(self, initial: Snapshot, deadline: datetime) -> None:
        """Enregistre l'instantané et l'échéance déjà décidés par l'orchestrateur."""
        deadline = _utc(deadline)
        with self._lock:
            if (type(initial) is not Snapshot or type(initial.turn) is not int
                    or type(initial.final_turn) is not int or initial.final_turn < 1
                    or not _label(initial.revision)):
                raise TurnFlowError("instantane_invalide")
            last = self._publication.report(next(iter(self._members))).knowledge
            if initial.game != last.game:
                raise TurnFlowError("instantane_d_une_autre_partie")
            existing = self._turns.get(initial.turn)
            if existing is not None:
                if (existing.initial, existing.deadline) != (initial, deadline):
                    raise TurnFlowError("tour_deja_ouvert")
                return
            if initial.turn != last.turn + 1:
                raise TurnFlowError("tour_non_suivant")
            previous = self._turns.get(initial.turn - 1)
            if previous is not None:
                if initial.profile != previous.initial.profile:
                    raise TurnFlowError("profil_de_partie_inchangeable")
                if initial.final_turn != previous.initial.final_turn:
                    raise TurnFlowError("tour_final_inchangeable")
            if initial.turn > initial.final_turn:
                raise TurnFlowError("partie_terminee")
            if sorted(player.id for player in initial.players) != list(self._players):
                raise TurnFlowError("participants_differents")
            if not valid_plunder_grants(initial.profile, self._players, initial.plunder_grants):
                raise TurnFlowError("declarations_pilleurs_invalides")
            if previous is not None and plunder_declarations_supported(initial.profile):
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.plunder_grants != prior.result.plunder_grants:
                    raise TurnFlowError("declarations_pilleurs_differentes_du_resultat")
            if not valid_mp_loading_grants(initial.profile, self._players, initial.mp_loading_grants):
                raise TurnFlowError("declarations_chargeurs_mp_invalides")
            if previous is not None and mp_loading_rights_supported(initial.profile):
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.mp_loading_grants != prior.result.mp_loading_grants:
                    raise TurnFlowError("declarations_chargeurs_mp_differentes_du_resultat")
            if not valid_alliance_grants(initial.profile, self._players, initial.alliance_grants):
                raise TurnFlowError("declarations_allies_invalides")
            if previous is not None and alliances_supported(initial.profile):
                # Lot « Alliances » (NBL-D171) : le registre suit exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.alliance_grants != prior.result.alliance_grants:
                    raise TurnFlowError("declarations_allies_differentes_du_resultat")
            if not all(valid_population_grants(initial.profile, self._players, grants)
                       for grants in (initial.population_loading_grants, initial.population_unloading_grants)):
                raise TurnFlowError("declarations_chargeurs_populations_invalides")
            if previous is not None and population_rights_supported(initial.profile):
                # Lot C3 (NBL-D120) : les droits « CP : j » et « DP : j » suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or (initial.population_loading_grants, initial.population_unloading_grants) != (
                        prior.result.population_loading_grants, prior.result.population_unloading_grants):
                    raise TurnFlowError("declarations_chargeurs_populations_differentes_du_resultat")
            if (initial.exploration is None) == explorer_discovery_supported(initial.profile):
                raise TurnFlowError("registre_exploration_absent_ou_hors_tranche")
            if previous is not None and initial.exploration is not None:
                # T09z : le registre privé suit exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.exploration != prior.result.exploration:
                    raise TurnFlowError("registre_exploration_different_du_resultat")
            if (initial.converts is None) == missionary_converts_supported(initial.profile):
                raise TurnFlowError("convertis_absents_ou_hors_tranche")
            if previous is not None and initial.converts is not None:
                # Lot M2 : les convertis suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.converts != prior.result.converts:
                    raise TurnFlowError("convertis_differents_du_resultat")
            if (initial.jihad is None) == missionary_jihad_supported(initial.profile):
                raise TurnFlowError("registre_jihad_absent_ou_hors_tranche")
            if previous is not None and initial.jihad is not None:
                # Lot M7 : Jihad et compteurs de corruption suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.jihad != prior.result.jihad:
                    raise TurnFlowError("registre_jihad_different_du_resultat")
            if (initial.robots is None) == robotron_robots_supported(initial.profile):
                raise TurnFlowError("robots_absents_ou_hors_tranche")
            if previous is not None and initial.robots is not None:
                # Lot R3 : les mondes robotisés suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.robots != prior.result.robots:
                    raise TurnFlowError("robots_differents_du_resultat")
            if initial.robots is not None and any(
                    not robots_report_matches(report.knowledge, initial.robots)
                    for report in self._publication._published[last.turn].values()):
                # NBL-D75 et NBL-D76 : l'aperçu et la garde lisent les robots publiés.
                raise TurnFlowError("robots_publies_differents_de_l_instantane")
            if (initial.bombs is None) == robotron_bomb_supported(initial.profile):
                raise TurnFlowError("bombes_absentes_ou_hors_tranche")
            if previous is not None and initial.bombs is not None:
                # Lot R7 : flottes porteuses et mondes bombés suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.bombs != prior.result.bombs:
                    raise TurnFlowError("bombes_differentes_du_resultat")
            if initial.bombs is not None and any(
                    not bombs_report_matches(report, initial.bombs)
                    for report in self._publication._published[last.turn].values()):
                # NBL-D100 et NBL-D102 : l'aperçu et la garde lisent les bombes publiées.
                raise TurnFlowError("bombes_publiees_differentes_de_l_instantane")
            if (initial.population_cargo is None) == population_cargo_supported(initial.profile):
                raise TurnFlowError("cargaison_populations_absente_ou_hors_tranche")
            if previous is not None and initial.population_cargo is not None:
                # Lot C1 : les populations transportées suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.population_cargo != prior.result.population_cargo:
                    raise TurnFlowError("cargaison_populations_differente_du_resultat")
            if initial.population_cargo is not None and any(
                    not population_cargo_report_matches(report.knowledge, initial.population_cargo)
                    for report in self._publication._published[last.turn].values()):
                # NBL-D112 et NBL-D113 : l'aperçu et la garde lisent la cargaison publiée.
                raise TurnFlowError("cargaison_populations_publiee_differente_de_l_instantane")
            if (initial.convert_cargo is None) == convert_cargo_supported(initial.profile):
                raise TurnFlowError("cargaison_convertis_absente_ou_hors_tranche")
            if previous is not None and initial.convert_cargo is not None:
                # Lot C5 : les convertis transportés suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.convert_cargo != prior.result.convert_cargo:
                    raise TurnFlowError("cargaison_convertis_differente_du_resultat")
            if initial.convert_cargo is not None and any(
                    not convert_cargo_report_matches(report.knowledge, initial.convert_cargo)
                    for report in self._publication._published[last.turn].values()):
                # Lot C5 (NBL-D130) : le dépôt lit les convertis publiés à bord.
                raise TurnFlowError("cargaison_convertis_publiee_differente_de_l_instantane")
            if (initial.robot_cargo is None) == robot_cargo_supported(initial.profile):
                raise TurnFlowError("cargaison_robots_absente_ou_hors_tranche")
            if previous is not None and initial.robot_cargo is not None:
                # Lot R8 : les robots transportés suivent exactement le résultat officiel.
                prior = self._publication._resolved.get(initial.turn - 1)
                if prior is None or initial.robot_cargo != prior.result.robot_cargo:
                    raise TurnFlowError("cargaison_robots_differente_du_resultat")
            if initial.robot_cargo is not None and any(
                    not robot_cargo_report_matches(report.knowledge, initial.robot_cargo)
                    for report in self._publication._published[last.turn].values()):
                # Lot R8 (NBL-D136) : le dépôt lit les robots publiés à bord.
                raise TurnFlowError("cargaison_robots_publiee_differente_de_l_instantane")
            if initial.converts is not None and any(
                    not converts_report_matches(report.knowledge, initial.converts)
                    for report in self._publication._published[last.turn].values()):
                # NBL-D46 : le dépôt lit les convertis publiés ; ils doivent être ceux du tour.
                raise TurnFlowError("convertis_publies_differents_de_l_instantane")
            if static_treasures_supported(initial.profile):
                try:
                    _, worlds, fleets = _check_snapshot(initial)
                except (InvalidTurn, UnsupportedScenario) as error:
                    raise TurnFlowError(str(error)) from error
                if previous is not None:
                    prior = self._publication._resolved.get(initial.turn - 1)
                    if prior is None or initial.treasures != prior.result.treasures:
                        raise TurnFlowError("inventaire_de_tresors_different_du_resultat")
                    final = prior.result.final
                    old_worlds = {w.id: w for w in final.worlds}
                    old_fleets = {f.id: f for f in final.fleets}
                    if holder_fingerprints(initial.treasures, worlds, fleets) != holder_fingerprints(
                        initial.treasures, old_worlds, old_fleets
                    ):
                        raise TurnFlowError("contenants_de_tresors_differents_du_resultat")
            elif not valid_inventory(initial.treasures, enabled=False):
                raise TurnFlowError("inventaire_de_tresors_invalide")
            if previous is None:
                reports = self._publication._published[last.turn]
                if treasure_web_supported(initial.profile):
                    if any(not treasure_report_matches(reports[player.id], player, initial.worlds,
                                                       initial.fleets, initial.treasures) for player in initial.players):
                        raise TurnFlowError("amorce_tresors_non_rattachee")
                elif any(type(report) is PublishedTreasureReport for report in reports.values()):
                    raise TurnFlowError("inventaire_publie_hors_profil")
            if frozen_names_supported(initial.profile):
                self._publication._previous_names_at(initial)
            if previous is not None and complete_supported(initial.profile):
                # NBL-D330 : mondes, flottes, joueurs et scores suivent aussi exactement le résultat officiel, ordre
                # compris. La reprise passe par ici : aucun calcul du moteur, seulement une copie de son résultat.
                prior = self._publication._resolved.get(initial.turn - 1)
                try:
                    derived = prior is not None and initial == following_snapshot(
                        prior.initial, prior.result, initial.revision)
                except KeyError:  # Résultat sans le score d'un joueur.
                    derived = False
                if not derived:
                    raise TurnFlowError("instantane_different_du_resultat")
            self._turns[initial.turn] = _Turn(initial, deadline)

    def submit(self, account: str, number: int, orders: tuple[Order, ...]) -> SubmissionResult:
        """Tente d'enregistrer une révision explicite, éventuellement vide."""
        with self._lock:
            player = self._player(account)
            turn = self._turn(number)
            if turn.batch is not None:
                raise TurnFlowError("tour_gele")
            if turn.cutoff_observed_at is not None or self._observe_time(turn) >= turn.deadline:
                raise TurnFlowError("depot_tardif")
            published = self._publication.report(account, number - 1)
            # NBL-D104 : la classe du joueur, donnée propre de sa fiche, fixe le coût de ses industries
            # au dépôt, même quand son rapport ne la publie pas (tour zéro, Pirate).
            own_role = next((p.role for p in turn.initial.players if p.id == player), None)
            # NBL-D157 : la CAR de la fiche borne la place d'une flotte qui charge des MP.
            own_car = next((p.car for p in turn.initial.players if p.id == player), None)
            if treasure_web_supported(turn.initial.profile):
                candidates = frozenset(t.id for t in published.own_treasures
                                       if t.location is TreasureLocation.FLEET)
                review = validate(published.knowledge, turn.initial.profile, orders,
                                  foreign_fleets=published.foreign_fleets, own_unloadable_treasures=candidates,
                                  own_role=own_role, own_car=own_car)
                if isinstance(orders, tuple) and all(order_shape(o) and o.player == player for o in orders):
                    limited = treasure_transfer_limited(turn.initial.profile, own_role)
                    unavailable = tuple(sorted(o.id for o in orders
                                               if o.action in (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE)
                                               and not treasure_order_available(published, o, limited=limited)))
                    if unavailable:
                        review = Review((Diagnostic("erreur", "ordre_tresor_indisponible", unavailable),))
            elif treasure_unload_supported(turn.initial.profile):
                # Ne transmettre au contrôle que les identifiants autorisés
                # pour ce joueur. Ni le rapport ni l'aperçu ne lisent l'inventaire.
                owned = frozenset(
                    item.id for item in turn.initial.treasures
                    if treasure_unload_available(turn.initial, player, item.id)
                )
                review = validate(published.knowledge, turn.initial.profile, orders,
                                  foreign_fleets=published.foreign_fleets, own_unloadable_treasures=owned,
                                  own_role=own_role, own_car=own_car)
            elif transfer_supported(turn.initial.profile):
                review = validate(published.knowledge, turn.initial.profile, orders,
                                  foreign_fleets=published.foreign_fleets, own_role=own_role, own_car=own_car)
            else:
                review = validate(published.knowledge, turn.initial.profile, orders, own_role=own_role, own_car=own_car)
            if review.accepted:
                undisclosed_targets = tuple(sorted(o.id for o in orders
                                                   if (o.action in (Action.GIFT_FLEET, Action.GIFT_WORLD)
                                                       or o.action in DIRECTIONAL_DECLARATIONS)
                                                   and not (o.action in POPULATION_DECLARATIONS
                                                            and population_rights_supported(turn.initial.profile)
                                                            # Lot C3 (NBL-D120) : sans rubrique des noms, les
                                                            # rencontres publiées, comme « J:j » (NBL-D62).
                                                            and o.target != player
                                                            and o.target in published.knowledge.encounters)
                                                   and (published.known_names is None or not
                                                        published.known_names.permits_reference(
                                                            o.target, game=turn.initial.game,
                                                            turn=number, player=player))))
                if undisclosed_targets:
                    review = Review((*review.diagnostics,
                                     Diagnostic("erreur", "destinataire_non_autorise", undisclosed_targets)))
            if (review.accepted and piracy_supported(turn.initial.profile)
                    and not pirate_plunder_supported(turn.initial.profile)
                    and any(p.id == player and p.role == "pirate" for p in turn.initial.players)):
                unsupported = tuple(sorted(o.id for o in orders if o.action is Action.PLUNDER_WORLD))
                if unsupported:
                    review = Review((*review.diagnostics,
                                     Diagnostic("erreur", "pillage_du_pirate_hors_tranche", unsupported)))
            if (review.accepted and explorer_meva_supported(turn.initial.profile)
                    and any(p.id == player and p.role != "explorateur" for p in turn.initial.players)):
                # R02 § VI.6.2 : seule la classe Explorateur met en valeur un monde.
                reserved = tuple(sorted(o.id for o in orders if o.action is Action.MEVA))
                if reserved:
                    review = Review((*review.diagnostics,
                                     Diagnostic("erreur", "meva_reservee_a_l_explorateur", reserved)))
            if (review.accepted and missionary_possession_supported(turn.initial.profile)
                    and not missionary_penalties_supported(turn.initial.profile)
                    and any(p.id == player and p.role == "missionnaire" for p in turn.initial.players)):
                # R02 § VI.4 p. 29 : les pertes de points du Missionnaire au combat
                # ne sont raccordées que par le lot M6. Refuser au dépôt plutôt qu'à la résolution.
                unsupported = tuple(sorted(o.id for o in orders
                                           if o.action in COMBAT_ACTIONS or o.action is Action.FIRE_PROTECTIONS))
                if unsupported:
                    review = Review((*review.diagnostics,
                                     Diagnostic("erreur", "tir_du_missionnaire_hors_tranche", unsupported)))
            if review.accepted and missionary_jihad_supported(turn.initial.profile):
                # NBL-D62 : mêmes règles et mêmes codes qu'à la résolution, sur le registre
                # d'ouverture ; l'aperçu a déjà vérifié la rencontre et l'unicité.
                roles = {p.id: p.role for p in turn.initial.players}
                refused = defaultdict(list)
                for o in orders:
                    if o.action is Action.DECLARE_JIHAD:
                        code = declaration_refusal(turn.initial.jihad, roles, number, player, o.target)
                        if code is not None:
                            refused[code].append(o.id)
                if refused:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, tuple(sorted(ids)))
                                                            for code, ids in sorted(refused.items()))))
            if (review.accepted and missionary_jihad_supported(turn.initial.profile)
                    and not combat_fallback_supported(turn.initial.profile)):
                # Lot C5 (NBL-D134) : tous les tirs sur une flotte d'autrui, qui peut porter des populations.
                # Lot G (NBL-D191) : depuis P8 (NBL-D163), la base vide la flotte visée sans lever ; la garde ne joue
                # plus que dans un profil du Jihad sans les règles complètes du combat (aucun aujourd'hui).
                overkill = _jihad_overkill(turn.initial, published, player, orders,
                                           every_shot=convert_cargo_supported(turn.initial.profile))
                if overkill:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, ids)
                                                            for code, ids in overkill.items())))
            if (review.accepted and research_supported(turn.initial.profile)
                    and not robotron_combat_supported(turn.initial.profile)):
                # Lot Q, bloc E (Q33, Q34, NBL-D252, NBL-D253) : plafonds de toutes les technologies, ALI sans
                # renseignements et DEP après recherche, d'après la fiche, comme la garde du Robotron.
                me = next(p for p in turn.initial.players if p.id == player)
                fiche = fiche_research_refusals(me, orders, turn.initial.profile)
                if fiche:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, ids)
                                                            for code, ids in fiche.items())))
            if review.accepted and robotron_combat_supported(turn.initial.profile):
                # Lot R2 (NBL-D70) : un lot accepté ne doit jamais lever à la résolution
                # pour une limite de la base que le joueur peut prévoir.
                me = next(p for p in turn.initial.players if p.id == player)
                guarded = combat_guard(published, me, orders, turn.initial.profile)
                if guarded:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, ids)
                                                            for code, ids in guarded.items())))
            if review.accepted and population_cargo_supported(turn.initial.profile):
                # Lot C2 (NBL-D117) : sondage et cession d'une flotte chargée, à la CAR de la fiche.
                me = next(p for p in turn.initial.players if p.id == player)
                shrinking = population_cargo_deposit_refusals(published.knowledge, me.car, orders,
                                                              mixed=complete_supported(turn.initial.profile))
                if shrinking:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, ids)
                                                            for code, ids in shrinking.items())))
            previous = turn.submissions.get(player)
            revision = 1 if previous is None else previous.receipt.revision + 1
            registered_at = self._observe_time(turn)
            if registered_at >= turn.deadline:
                raise TurnFlowError("depot_tardif")
            if not review.accepted:
                return SubmissionResult(review)
            receipt = Receipt(number, revision, registered_at, len(orders))
            turn.submissions[player] = AcceptedSubmission(player, receipt, orders)
            return SubmissionResult(review, receipt)

    def player_turn(self, account: str) -> Optional[PlayerTurn]:
        """Lit la fenêtre suivante et le dernier reçu propre, sans effet sur l'heure."""
        with self._lock:
            player = self._player(account)
            view = self._publication.report(account).knowledge
            number = view.turn + 1
            turn = self._turns.get(number)
            if turn is None:
                return None
            submission = turn.submissions.get(player)
            own_role = (next(p.role for p in turn.initial.players if p.id == player)
                         if explorer_meva_supported(turn.initial.profile)
                         or missionary_possession_supported(turn.initial.profile)
                         or robotron_construction_supported(turn.initial.profile) else None)
            me = next((p for p in turn.initial.players if p.id == player), None)
            return PlayerTurn(number, turn.deadline, view, turn.initial.profile,
                              None if submission is None else submission.receipt,
                              turn.batch is not None, turn.cutoff_observed_at is not None, own_role,
                              me.role if me is not None else None, me.car if me is not None else None,
                              () if me is None else own_research(me))

    def referee_turn(self, actor: str, number: Optional[int] = None) -> RefereeTurn:
        """Suivi privé destiné à l'arbitre ou à l'administrateur de garde ONR."""
        with self._lock:
            if not _label(actor):
                raise AuthorizationDenied()
            if self._mode is Mode.REFEREED and self._may_authorize(actor, Role.REFEREE):
                role = Role.REFEREE
            elif self._mode is Mode.AUTOMATED_ONR and self._may_authorize(actor, Role.ADMINISTRATOR):
                role = Role.ADMINISTRATOR
            else:
                raise AuthorizationDenied()
            if number is None and self._turns:
                number = max(self._turns)
            turn = self._turns.get(number) if type(number) is int else None
            if turn is None or (role is Role.ADMINISTRATOR and
                                (turn.batch is None or turn.batch.required_role is not role)):
                raise AuthorizationDenied()
            resolved, published = self._publication._progress(number)
            return project_referee_turn(turn, self._players, self._mode, role,
                                        resolved=resolved, published=published,
                                        unforeseen=self._publication._unforeseen(number))

    def receipt(self, account: str, number: int) -> Optional[Receipt]:
        with self._lock:
            player = self._player(account)
            submission = self._turn(number).submissions.get(player)
            return None if submission is None else submission.receipt

    def close(self, number: int) -> ClosedBatch:
        """Gèle les révisions inscrites avant H. Un rejeu retrouve le même objet."""
        with self._lock:
            turn = self._turn(number)
            if turn.batch is None:
                now = self._observe_time(turn)
                observed = turn.cutoff_observed_at
                if observed is None:
                    raise TurnFlowError("avant_echeance")
                source = (self._publication._previous_names_at(turn.initial)
                          if frozen_names_supported(turn.initial.profile) else None)
                turn.batch = _close(turn, self._players, self._mode, max(now, observed), prior_names=source)
            return turn.batch

    def authorize(self, actor: str, reference: BatchRef, reason: str) -> Authorization:
        """Inscrit l'autorisation sans exécuter le moteur ni publier."""
        with self._lock:
            if not (_label(actor) and _label(reason) and type(reference) is BatchRef
                    and type(reference.turn) is int):
                raise AuthorizationDenied()
            turn = self._turns.get(reference.turn)
            batch = turn.batch if turn is not None else None
            if batch is None or batch.reference != reference:
                raise AuthorizationDenied()
            role = batch.required_role
            if not self._may_authorize(actor, role):
                raise AuthorizationDenied()
            if turn.authorization is None:
                turn.authorization = Authorization(actor, role, reference, _utc(self._clock()), reason)
            return turn.authorization

    def resolve(self, number: int, draw: DrawSource) -> None:
        with self._lock:
            turn = self._turn(number)
            batch = turn.batch
            if batch is None:
                raise TurnFlowError("tour_non_gele")
            if batch.required_role is not None:
                grant = turn.authorization
                if grant is None or (grant.reference, grant.role) != (batch.reference, batch.required_role):
                    raise TurnFlowError("autorisation_requise")
            self._publication._resolve(turn.initial, batch.engine_batch, draw, batch.local_order_ids)

    def publish(self, number: int) -> None:
        with self._lock:
            self._turn(number)
            self._publication.publish(number)

    def report(self, account: str, number: Optional[int] = None) -> PublishedReport:
        return self._publication.report(account, number)

    def turn_account(self, account: str, number: int) -> Optional[TurnAccount]:
        """Compte rendu détaillé d'un tour publié, pour ce seul joueur. Rien pour l'ouverture de la partie."""
        player = self._player(account)
        self._publication.report(account, number)  # Même refus qu'un rapport absent ou non publié.
        result = self._publication._published_result(number)
        if result is None:
            return None
        with self._lock:
            batch = self._turns[number].batch
        return turn_account(result, player, next((entry for entry in batch.accepted if entry.player == player), None))

    def own_archive(self, account: str) -> Optional[OwnArchive]:
        return self._publication.own_archive(account)

    def final_standings(self, account: str):
        return self._publication.final_standings(account)

    def replay(self, account: str, turn: int):
        frame = self._publication.replay(account, turn)  # Refusé à qui ne joue pas la partie, absent tant qu'elle dure.
        return None if frame is None else self._whole(frame)

    def observe(self, turn: int):
        """Tout ce que « Revoir » montre, même pendant la partie. Sans compte : le site n'y mène que l'arbitre de la partie (NBL-D499)."""
        with self._lock:
            start = self._turns[min(self._turns)].initial
        return self._whole(self._publication.observe(turn, start))

    def published(self) -> int:
        """Dernier tour publié."""
        return self._publication.latest()

    def open_deadline(self) -> Optional[datetime]:
        """Échéance du tour ouvert ; rien une fois la partie terminée."""
        with self._lock:
            return None if self._publication.standings() is not None else self._turns[max(self._turns)].deadline

    def member(self, player: str) -> str:
        """Compte d'un joueur : il sert à relire son compte rendu, et ne s'affiche jamais."""
        with self._lock:
            found = next((account for account, name in self._members.items() if name == player), None)
        if found is None:
            raise PlayerAccessDenied()
        return found

    def _whole(self, frame):
        """Ajoute à l'univers d'un tour publié ses faits, ses trajets et les ordres de tous."""
        turn, result = frame.turn, self._publication._published_result(frame.turn)
        if result is None:  # Position de départ.
            return frame
        with self._lock:
            sent = {entry.player: entry for entry in self._turns[turn].batch.accepted}
        members = {player: member for member, player in self._members.items()}
        return replace(frame, facts=whole_facts(result), paths=fleet_paths(result), orders=tuple(
            (player, turn_account(result, player, sent[player], facts=False), self._publication.report(members[player], turn - 1))
            for player, _ in frame.roles if player in sent))

    def own_fiche(self, account: str) -> Optional[OwnFiche]:
        """Ce que le joueur sait de lui-même au tour ouvert, pour sa simulation (NBL-D425)."""
        with self._lock:
            player = self._player(account)
            turn = self._turns.get(self._publication.report(account).knowledge.turn + 1)
            return None if turn is None else own_fiche(turn.initial, player)

    def is_cruel(self, account: str) -> bool:
        """Partie en mode CRUEL (NBL-D468) : ni diplomatie, ni échange entre joueurs."""
        with self._lock:
            self._player(account)
            return any(not diplomacy_supported(turn.initial.profile) for turn in self._turns.values())

    def interim_standing(self, account: str, turn: int) -> Optional[tuple[int, int]]:
        """Aux tours 10 et 15 d'une partie CRUEL : le score du premier, et la place du joueur (NBL-D471)."""
        return self._publication.interim_standing(account, turn) if self.is_cruel(account) else None

    def authorize_exchange(self, account: str, recipients: tuple[str, ...]) -> None:
        if self.is_cruel(account):
            raise PlayerAccessDenied()
        self._publication.authorize_exchange(account, recipients)
