"""Dépôts, clôture et autorisation de la tranche Coloniser N, en mémoire."""

from collections import OrderedDict, defaultdict
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from hashlib import sha256
import json
from threading import Lock
from typing import Callable, Mapping, Optional

from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.exploration import ExplorerLedgerEntry
from nebula.regles.jihad_turn import Jihad, declaration_refusal
from nebula.regles.order_shape import order_shape, valid_grants
from nebula.regles.orders import (
    DIRECTIONAL_DECLARATIONS, POPULATION_DECLARATIONS, Action, EngineOrder, Order, Profile, RouteOrder,
    WorldNameOrder, diplomacy_supported,
)
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.research import ResearchCredit, ResearchTerms, Technology, standard_terms
from nebula.regles.result import DrawSource, following_snapshot
from nebula.regles.state import FrozenOrders, FrozenOrdersWithNames, Player, Snapshot
from nebula.regles.state_checks import _check_snapshot
from nebula.regles.treasure_inventory import TreasureLocation, holder_fingerprints
from .deposit_guard import combat_guard
from .knowledge import (
    Diagnostic, Knowledge, Review, bombs_report_matches, convert_cargo_report_matches, converts_report_matches,
    population_cargo_report_matches, robot_cargo_report_matches, robots_report_matches, treasure_order_available,
    treasure_transfer_limited, validate,
)
from .publication import (
    GamePublication, OwnArchive, PlayerAccessDenied, PublicationError, PublishedReport, treasure_report_matches,
)
from .turn_account import TurnAccount, fleet_paths, turn_account, whole_facts


def own_research(me) -> tuple[tuple[Technology, ResearchTerms, ResearchCredit], ...]:
    """Niveau et crédit de chaque technologie que porte la fiche du joueur."""
    fields = {Technology.DEP: "dep", Technology.CAR: "car", Technology.ATT: "att", Technology.DEF: "def",
              Technology.RAD: "rad", Technology.ALI: "ali"}
    return tuple((category, standard_terms(me.role, category),
                  ResearchCredit(me.defence if category is Technology.DEF else getattr(me, name), getattr(me, f"{name}_credit")))
                 for category, name in fields.items() if hasattr(me, f"{name}_credit"))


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
    given = lambda grants: tuple(other for giver, other in grants if giver == player)
    return OwnFiche(
        next(p for p in state.players if p.id == player), given(state.plunder_grants), given(state.mp_loading_grants),
        given(state.population_loading_grants), given(state.population_unloading_grants), given(state.alliance_grants),
        next((j for j in state.jihad.jihads if j.missionary == player), None),
        next((e for e in state.exploration.explorers if e.player == player), None))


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


# Déclarations en vigueur, portées d'un tour au suivant : registres, code si l'un est mal formé, code s'il diffère du
# résultat officiel du tour précédent.
_DECLARATION_REGISTERS = (
    (("plunder_grants",), "declarations_pilleurs_invalides", "declarations_pilleurs_differentes_du_resultat"),
    (("mp_loading_grants",), "declarations_chargeurs_mp_invalides",
     "declarations_chargeurs_mp_differentes_du_resultat"),
    (("alliance_grants",), "declarations_allies_invalides", "declarations_allies_differentes_du_resultat"),
    (("population_loading_grants", "population_unloading_grants"), "declarations_chargeurs_populations_invalides",
     "declarations_chargeurs_populations_differentes_du_resultat"),
)

# Registres du moteur qui passent d'un tour au suivant sans être touchés. Pour chacun : le code d'erreur s'il manque ou
# s'il diffère du résultat officiel du tour précédent ; puis, s'il figure dans les rapports (le dépôt et l'aperçu l'y
# lisent), le contrôle qui le compare à chaque rapport publié et le code d'erreur s'ils se contredisent.
_FOLLOWED_REGISTERS = (
    ("exploration", "registre_exploration_absent_ou_hors_tranche", "registre_exploration_different_du_resultat",
     None, None),
    ("converts", "convertis_absents_ou_hors_tranche", "convertis_differents_du_resultat",
     lambda report, register: converts_report_matches(report.knowledge, register),
     "convertis_publies_differents_de_l_instantane"),
    ("jihad", "registre_jihad_absent_ou_hors_tranche", "registre_jihad_different_du_resultat", None, None),
    ("robots", "robots_absents_ou_hors_tranche", "robots_differents_du_resultat",
     lambda report, register: robots_report_matches(report.knowledge, register),
     "robots_publies_differents_de_l_instantane"),
    ("bombs", "bombes_absentes_ou_hors_tranche", "bombes_differentes_du_resultat",
     bombs_report_matches, "bombes_publiees_differentes_de_l_instantane"),
    ("population_cargo", "cargaison_populations_absente_ou_hors_tranche",
     "cargaison_populations_differente_du_resultat",
     lambda report, register: population_cargo_report_matches(report.knowledge, register),
     "cargaison_populations_publiee_differente_de_l_instantane"),
    ("convert_cargo", "cargaison_convertis_absente_ou_hors_tranche", "cargaison_convertis_differente_du_resultat",
     lambda report, register: convert_cargo_report_matches(report.knowledge, register),
     "cargaison_convertis_publiee_differente_de_l_instantane"),
    ("robot_cargo", "cargaison_robots_absente_ou_hors_tranche", "cargaison_robots_differente_du_resultat",
     lambda report, register: robot_cargo_report_matches(report.knowledge, register),
     "cargaison_robots_publiee_differente_de_l_instantane"),
)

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
    if prior_names is None:
        raise TurnFlowError("source_des_noms_geles_non_publiee")
    binding = NamesFreeze.bind(digest, prior_names, players, game=initial.game, turn=initial.turn)
    digest = binding.lot_digest()
    engine_batch = FrozenOrdersWithNames(*context, tuple(engine_orders), binding)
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
            prior = None if previous is None else self._publication._resolved.get(initial.turn - 1)
            for names, malformed, different in _DECLARATION_REGISTERS:
                if not all(valid_grants(self._players, getattr(initial, name)) for name in names):
                    raise TurnFlowError(malformed)
                if previous is not None and (prior is None or any(
                        getattr(initial, name) != getattr(prior.result, name) for name in names)):
                    raise TurnFlowError(different)
            for name, absent, different, matches, misreported in _FOLLOWED_REGISTERS:
                register = getattr(initial, name)
                if register is None:
                    raise TurnFlowError(absent)
                if previous is not None and (prior is None or register != getattr(prior.result, name)):
                    raise TurnFlowError(different)
                if matches is not None and any(not matches(report, register)
                                               for report in self._publication._published[last.turn].values()):
                    raise TurnFlowError(misreported)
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
            if previous is None:
                reports = self._publication._published[last.turn]
                if any(not treasure_report_matches(reports[player.id], player, initial.worlds,
                                                   initial.fleets, initial.treasures) for player in initial.players):
                    raise TurnFlowError("amorce_tresors_non_rattachee")
            self._publication._previous_names_at(initial)
            if previous is not None:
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
            candidates = frozenset(t.id for t in published.own_treasures
                                   if t.location is TreasureLocation.FLEET)
            review = validate(published.knowledge, turn.initial.profile, orders,
                              foreign_fleets=published.foreign_fleets, own_unloadable_treasures=candidates,
                              own_role=own_role, own_car=own_car)
            if isinstance(orders, tuple) and all(order_shape(o) and o.player == player for o in orders):
                limited = treasure_transfer_limited(own_role)
                unavailable = tuple(sorted(o.id for o in orders
                                           if o.action in (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE)
                                           and not treasure_order_available(published, o, limited=limited)))
                if unavailable:
                    review = Review((Diagnostic("erreur", "ordre_tresor_indisponible", unavailable),))
            if review.accepted:
                undisclosed_targets = tuple(sorted(o.id for o in orders
                                                   if (o.action in (Action.GIFT_FLEET, Action.GIFT_WORLD)
                                                       or o.action in DIRECTIONAL_DECLARATIONS)
                                                   and not (o.action in POPULATION_DECLARATIONS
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
            if (review.accepted
                    and any(p.id == player and p.role != "explorateur" for p in turn.initial.players)):
                # R02 § VI.6.2 : seule la classe Explorateur met en valeur un monde.
                reserved = tuple(sorted(o.id for o in orders if o.action is Action.MEVA))
                if reserved:
                    review = Review((*review.diagnostics,
                                     Diagnostic("erreur", "meva_reservee_a_l_explorateur", reserved)))
            if review.accepted:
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
            if review.accepted:
                # Lot R2 (NBL-D70) : un lot accepté ne doit jamais lever à la résolution
                # pour une limite de la base que le joueur peut prévoir.
                me = next(p for p in turn.initial.players if p.id == player)
                guarded = combat_guard(published, me, orders)
                if guarded:
                    review = Review((*review.diagnostics, *(Diagnostic("erreur", code, ids)
                                                            for code, ids in guarded.items())))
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
            own_role = next(p.role for p in turn.initial.players if p.id == player)
            me = next((p for p in turn.initial.players if p.id == player), None)
            return PlayerTurn(number, turn.deadline, view, turn.initial.profile,
                              None if submission is None else submission.receipt,
                              turn.batch is not None, turn.cutoff_observed_at is not None, own_role,
                              me.role if me is not None else None, me.car if me is not None else None,
                              () if me is None else own_research(me))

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
                source = self._publication._previous_names_at(turn.initial)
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
