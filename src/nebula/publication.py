"""Application en mémoire de V09, indépendante de tout transport joueur."""

from dataclasses import dataclass, field, replace
from itertools import combinations
from threading import Lock
from typing import Mapping, Optional, Union

from .coloniser import (
    DrawSource, FrozenOrders, FrozenOrdersWithNames, InvalidTurn, Resolution, Snapshot,
    frozen_names_supported, terminal_turn_supported, treasure_web_supported,
)
from .espionage import OwnStatistics, PublishedSurvey
from .fallback import resolve_turn, unforeseen_code
from .knowledge import (
    BombDetailedFleet, BombTotalFleet, DetailedFleet, JihadIntel, KnownMilitaryTechnology, Knowledge, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome, OwnOutcome, OwnScore,
    OwnTreasure,
    PlayerReport, PlayerTreasureReport, TotalFleet, project_own_treasures, project_report,
)
from .published_names import NamesFreeze, PublishedNames, bind_published_names, canonical_published_names
from .report_mentions import FleetTrail
from .treasure_inventory import TreasureLocation
from .treasure_scores import museum_points


INTERIM_TURNS = (10, 15)  # Classement partiel d'une partie CRUEL, comme dans l'original (NBL-D471).


class PlayerAccessDenied(PermissionError):
    """Même refus pour un objet absent, non publié ou non autorisé."""

    def __init__(self):
        super().__init__("acces_indisponible")


class PublicationError(ValueError):
    """Commande interne incompatible avec l'état de la partie."""


@dataclass(frozen=True)
class PublishedReport:
    knowledge: Knowledge
    foreign_fleets: tuple[Union[DetailedFleet, TotalFleet, BombDetailedFleet, BombTotalFleet], ...] = ()
    captures: tuple[str, ...] = ()
    orders: tuple[Union[OwnOutcome, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome], ...] = ()
    score: Optional[OwnScore] = None
    known_names: Optional[PublishedNames] = None
    known_military: tuple[KnownMilitaryTechnology, ...] = ()
    # Lot M7, rapport du seul Missionnaire en Jihad. Python 3.9 n'a pas `kw_only` :
    # ce champ précède ceux de `PublishedTreasureReport`, à passer par mot-clé (NBL-D65).
    jihad: Optional[JihadIntel] = None
    # NBL-D363 à NBL-D365, `complet/1` seulement.
    statistics: Optional[OwnStatistics] = field(default=None, kw_only=True)
    surveys: tuple[PublishedSurvey, ...] = field(default=(), kw_only=True)
    trails: tuple[FleetTrail, ...] = field(default=(), kw_only=True)

    def __post_init__(self):
        if self.jihad is not None and (type(self.jihad) is not JihadIntel
                                       or self.jihad.target == self.knowledge.player):
            raise ValueError("jihad_publie_invalide")
        if type(self.known_military) is not tuple:
            raise ValueError("renseignements_militaires_non_rattaches")
        if not self.known_military:
            return
        names = self.known_names
        if (type(names) is not PublishedNames
                or (names.game, names.turn, names.player) !=
                (self.knowledge.game, self.knowledge.turn, self.knowledge.player)
                or any(type(item) is not KnownMilitaryTechnology or item.player == names.player
                       or item.player not in names.names for item in self.known_military)):
            raise ValueError("renseignements_militaires_non_rattaches")
        ids = tuple(item.player for item in self.known_military)
        if ids != tuple(sorted(set(ids))):
            raise ValueError("renseignements_militaires_non_rattaches")

    @classmethod
    def _from_candidate(cls, report: PlayerReport) -> "PublishedReport":
        view = report.knowledge
        knowledge = Knowledge(
            view.game, view.player, view.turn, view.dep, view.worlds,
            view.own_fleets, view.encounters,
        )
        fields = (knowledge, report.foreign_fleets, report.captures, report.orders, report.score,
                  report.known_names, report.known_military)
        extras = dict(statistics=report.statistics, surveys=report.surveys, trails=report.trails)
        if type(report) is PlayerTreasureReport:
            return PublishedTreasureReport(*fields, own_treasures=report.own_treasures,
                                           museum_worlds=report.museum_worlds, **extras)
        # Lot M7 : Jihad et mondes corrompus, au seul Missionnaire en Jihad (NBL-D65).
        return cls(*fields, jihad=report.jihad, **extras)


@dataclass(frozen=True)
class PublishedTreasureReport(PublishedReport):
    own_treasures: tuple[OwnTreasure, ...] = ()
    museum_worlds: tuple[str, ...] = ()

    def __post_init__(self):
        super().__post_init__()
        if self.jihad is not None:
            # Aucun profil à trésors n'a de Jihad : un inventaire passé par position
            # dans le champ hérité `jihad` est refusé (NBL-D65).
            raise ValueError("jihad_publie_hors_profil")
        if (type(self.own_treasures) is not tuple
                or any(type(item) is not OwnTreasure for item in self.own_treasures)
                or type(self.museum_worlds) is not tuple
                or any(type(world) is not str for world in self.museum_worlds)):
            raise ValueError("inventaire_publie_invalide")
        known = self.knowledge
        fleets = {fleet.id: fleet.world for fleet in known.own_fleets}
        worlds = {world.id for world in known.worlds if world.seen_turn == known.turn
                  and world.details is not None and world.details.owner == known.player}
        ids = tuple(item.id for item in self.own_treasures)
        if (ids != tuple(sorted(set(ids))) or self.museum_worlds != tuple(sorted(set(self.museum_worlds)))
                or any(item.world not in worlds if item.location is TreasureLocation.WORLD
                       else fleets.get(item.holder) != item.world for item in self.own_treasures)
                or any(not museum_points(sum(t.location is TreasureLocation.WORLD and t.holder == world
                                             for t in self.own_treasures)).per_turn
                       for world in self.museum_worlds)):
            raise ValueError("inventaire_publie_invalide")


def treasure_report_matches(report, player, worlds, fleets, treasures) -> bool:
    """Lie l'inventaire individuel conservé à sa seule source de confiance."""
    return (type(report) is PublishedTreasureReport
            and (report.own_treasures, report.museum_worlds) ==
            project_own_treasures(player, worlds, fleets, treasures))


def seed_treasure_reports(initial: Snapshot, reports: tuple[PublishedReport, ...]) -> tuple[PublishedReport, ...]:
    """Prépare l'amorce privée d'une partie neuve avant son premier enregistrement."""
    if not treasure_web_supported(initial.profile):
        return reports
    players = {player.id: player for player in initial.players}
    projected = []
    for report in reports:
        view = report.knowledge
        if (view.game != initial.game or view.turn != initial.turn - 1 or view.player not in players
                or type(report) not in (PublishedReport, PublishedTreasureReport)):
            raise PublicationError("amorce_tresors_non_rattachee")
        own, museums = project_own_treasures(players[view.player], initial.worlds, initial.fleets,
                                              initial.treasures or ())
        if type(report) is PublishedTreasureReport and (report.own_treasures, report.museum_worlds) != (own, museums):
            raise PublicationError("amorce_tresors_non_rattachee")
        projected.append(PublishedTreasureReport(
            view, report.foreign_fleets, report.captures, report.orders, report.score,
            report.known_names, report.known_military, own_treasures=own, museum_worlds=museums,
        ))
    return tuple(projected)


@dataclass(frozen=True)
class _ResolvedTurn:
    initial: Snapshot
    batch: FrozenOrders
    result: Resolution
    local_order_ids: tuple[tuple[str, str], ...]


def following_snapshot(initial: Snapshot, result: Resolution, revision: str) -> Snapshot:
    """Instantané du tour suivant : l'état final du résultat officiel et ses scores, sans aucun calcul du moteur."""
    points = {score.player: score.total for score in result.scores}
    players = tuple(replace(p, score=points[p.id]) for p in result.players)
    return replace(initial, turn=initial.turn + 1, revision=revision, players=players,
                   worlds=result.final.worlds, fleets=result.final.fleets, plunder_grants=result.plunder_grants,
                   mp_loading_grants=result.mp_loading_grants, treasures=result.treasures,
                   exploration=result.exploration, converts=result.converts, jihad=result.jihad,
                   robots=result.robots, bombs=result.bombs, population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   convert_cargo=result.convert_cargo, robot_cargo=result.robot_cargo,
                   alliance_grants=result.alliance_grants)


@dataclass(frozen=True)
class OwnArchive:
    """Projection privée d'une partie terminée et officiellement publiée."""

    turn: int
    player: str
    position: int
    total: int
    tied: bool
    report_turns: tuple[int, ...]


@dataclass(frozen=True)
class Standing:
    """Une ligne du classement final, lisible de tous les joueurs une fois la partie terminée (NBL-D419)."""

    player: str
    role: str
    total: int
    position: int
    tied: bool
    history: tuple[int, ...]  # Total à la fin de chaque tour résolu, du premier au dernier.


@dataclass(frozen=True)
class ReplayFrame:
    """L'univers entier à la fin d'un tour publié (tour 0 : le départ). Un joueur ne le lit qu'une fois la partie terminée (NBL-D421) ;
    l'arbitre de la partie le lit aussi pendant qu'elle se joue (NBL-D499)."""

    turn: int
    last: int  # Dernier tour publié.
    worlds: tuple
    fleets: tuple
    roles: tuple[tuple[str, str], ...]  # (pseudonyme, classe), dans l'ordre du classement final ; par nom tant que la partie dure.
    totals: tuple[tuple[str, int], ...]  # Points de chacun à la fin de ce tour.
    # NBL-D426, vides pour le départ : faits de tous, étapes des flottes, et par joueur son compte rendu d'ordres et le
    # rapport sur lequel il les a donnés.
    facts: tuple = ()
    paths: tuple[tuple[str, tuple[str, ...]], ...] = ()
    orders: tuple[tuple[str, object, PublishedReport], ...] = ()
    origins: tuple[tuple[str, str, Optional[str]], ...] = ()  # Flotte, monde et propriétaire au début du tour.
    # NBL-D498 : (tour, mondes, flottes) du départ à ce tour, et ce tour en entier, pour les cargaisons, les trésors et les convertis.
    past: tuple[tuple[int, tuple, tuple], ...] = ()
    state: Optional[Union[Snapshot, Resolution]] = None
    over: bool = True


class GamePublication:
    """Une instance par partie, amorcée avec des rapports déjà officiels.

    Le constructeur, _resolve et publish sont réservés à l'orchestrateur de
    confiance. Pour les deux opérations joueur, le futur adaptateur fournit
    l'identifiant du compte authentifié, jamais un compte choisi par le client.
    """

    def __init__(
        self, members: Mapping[str, str], initial_reports: tuple[PublishedReport, ...],
    ):
        members = dict(members)  # Compte privé vers pseudonyme local à la partie.
        if not members or any(type(key) is not str or not key.strip()
                              for item in members.items() for key in item):
            raise PublicationError("membres_invalides")
        players = frozenset(members.values())
        if len(players) != len(members):
            raise PublicationError("pseudonyme_duplique")
        if any(type(report) not in (PublishedReport, PublishedTreasureReport)
               or type(report.knowledge) is not Knowledge for report in initial_reports):
            raise PublicationError("rapports_deja_publies_requis")
        by_player = {report.knowledge.player: report for report in initial_reports}
        origins = {(r.knowledge.game, r.knowledge.turn) for r in initial_reports}
        if (by_player.keys() != players or len(initial_reports) != len(players)
                or len(origins) != 1):
            raise PublicationError("ensemble_initial_incomplet_ou_incoherent")
        game, turn = next(iter(origins))
        if type(game) is not str or not game or type(turn) is not int or turn < 0:
            raise PublicationError("identite_de_partie_invalide")
        names = tuple(r.known_names for r in initial_reports if r.known_names is not None)
        if names:
            try:
                bind_published_names(names, players, game=game, turn=turn + 1)
                if any(r.known_names.player != r.knowledge.player for r in initial_reports):
                    raise InvalidTurn("noms_publies_non_rattaches")
            except InvalidTurn as error:
                raise PublicationError("noms_publies_non_rattaches") from error

        self._game = game
        self._members = members
        self._players = players
        self._published: dict[int, dict[str, PublishedReport]] = {turn: by_player}
        self._resolved: dict[int, _ResolvedTurn] = {}
        self._lock = Lock()

    def _previous_names_at(self, initial: Snapshot) -> tuple[PublishedNames, ...]:
        """Source interne. L'appelant sérialise le cycle de publication."""
        previous = initial.turn - 1
        if initial.game != self._game or previous != next(reversed(self._published)):
            raise PublicationError("source_des_noms_geles_non_publiee")
        rubrics = []
        for player, report in self._published[previous].items():
            names = report.known_names
            if (type(names) is not PublishedNames
                    or (report.knowledge.game, report.knowledge.turn, report.knowledge.player)
                    != (initial.game, previous, player)
                    or names.player != player):
                raise PublicationError("noms_publies_non_rattaches")
            rubrics.append(names)
        try:
            return canonical_published_names(tuple(rubrics), self._players, game=initial.game, turn=initial.turn)
        except InvalidTurn as error:
            raise PublicationError("noms_publies_non_rattaches") from error

    def _resolve(
        self, initial: Snapshot, batch: FrozenOrders, draw: DrawSource,
        local_order_ids: tuple[tuple[str, str], ...] = (),
    ) -> None:
        """Scelle au plus un résultat officiel sans modifier ce que les joueurs voient."""
        with self._lock:
            if initial.game != self._game:
                raise PublicationError("instantane_d_une_autre_partie")
            prior = self._resolved.get(initial.turn)
            if prior is not None:
                if (prior.initial, prior.batch, prior.local_order_ids) != (initial, batch, local_order_ids):
                    raise PublicationError("tour_deja_resolu_avec_d_autres_entrees")
                return
            if initial.turn != next(reversed(self._published)) + 1:
                raise PublicationError("tour_non_suivant")
            previous = self._resolved.get(initial.turn - 1)
            if previous is not None:
                if initial.profile != previous.initial.profile:
                    raise PublicationError("profil_de_partie_inchangeable")
                if initial.final_turn != previous.initial.final_turn:
                    raise PublicationError("tour_final_inchangeable")
            if {player.id for player in initial.players} != self._players:
                raise PublicationError("participants_differents")
            if frozen_names_supported(initial.profile):
                if not isinstance(batch, FrozenOrdersWithNames) or type(batch.name_binding) is not NamesFreeze:
                    raise PublicationError("noms_geles_requis")
                if batch.name_binding.reports != self._previous_names_at(initial):
                    raise PublicationError("noms_geles_differents_de_la_publication")
            result = resolve_turn(initial, batch, draw)
            self._resolved[initial.turn] = _ResolvedTurn(initial, batch, result, local_order_ids)

    def _unforeseen(self, turn: int) -> tuple[tuple[str, int], ...]:
        """NBL-D339 : codes des cas non prévus d'un tour résolu et nombre d'ordres sans effet, pour le suivi arbitre."""
        with self._lock:
            stored = self._resolved.get(turn)
            found = [] if stored is None else [unforeseen_code(o) for o in stored.result.outcomes]
            return tuple(sorted((code, found.count(code)) for code in set(found) if code))

    def publish(self, turn: int) -> None:
        """Prépare tous les rapports, puis les rend visibles en une opération."""
        with self._lock:
            if type(turn) is not int:
                raise PublicationError("numero_de_tour_invalide")
            if turn in self._published:
                return
            prior_turn = next(reversed(self._published))
            pending = self._resolved.get(turn)
            if pending is None or turn != prior_turn + 1:
                raise PublicationError("tour_non_resolu")
            prior = self._published[prior_turn]
            prepared = {}
            local_ids = dict(pending.local_order_ids)
            frozen_names = ({entry.player: entry for entry in pending.batch.name_binding.reports}
                            if isinstance(pending.batch, FrozenOrdersWithNames) else None)
            for player in sorted(self._players):
                previous = prior[player]
                names = frozen_names[player] if frozen_names is not None else previous.known_names
                prior_names = {} if names is None else {"prior_names": names}
                candidate = project_report(pending.result, previous.knowledge, **prior_names)
                if (candidate.knowledge.game, candidate.knowledge.turn,
                        candidate.knowledge.player) != (self._game, turn, player):
                    raise PublicationError("projection_mal_rattachee")
                if local_ids:
                    candidate = replace(candidate, orders=tuple(
                        replace(outcome, id=local_ids[outcome.id]) for outcome in candidate.orders
                    ))
                prepared[player] = PublishedReport._from_candidate(candidate)

            # L'unique écriture visible est faite après toutes les projections.
            # Les droits se lisent dans ce même ensemble, pas dans un autre registre.
            self._published[turn] = prepared

    def _progress(self, turn: int) -> tuple[bool, bool]:
        """Lecture interne de l'avancement, sans résultat ni vues."""
        with self._lock:
            return turn in self._resolved, turn in self._published

    def _pseudonym(self, account: str) -> str:
        if type(account) is not str or account not in self._members:
            raise PlayerAccessDenied()
        return self._members[account]

    def report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        """Le compte ne permet de lire que son propre rapport, même dans l'historique."""
        with self._lock:
            player = self._pseudonym(account)
            if turn is None:
                turn = next(reversed(self._published))
            if type(turn) is not int or turn not in self._published:
                raise PlayerAccessDenied()
            return self._published[turn][player]

    def _published_result(self, turn: int) -> Optional[Resolution]:
        """Résultat officiel d'un tour déjà publié. Interne : seul `turn_account` en tire ce qu'un joueur peut lire."""
        with self._lock:
            return self._resolved[turn].result if turn in self._published and turn in self._resolved else None

    def own_archive(self, account: str) -> Optional[OwnArchive]:
        with self._lock:
            player = self._pseudonym(account)
            pending = self._published_terminal()
            if pending is None:
                return None
            scores = pending.result.scores
            total = pending.result.score(player).total
            position = 1 + sum(score.total > total for score in scores)
            tied = sum(score.total == total for score in scores) > 1
            return OwnArchive(pending.result.turn, player, position, total, tied,
                              tuple(sorted(self._published, reverse=True)))

    def latest(self) -> int:
        with self._lock:
            return max(self._published)

    def standings(self) -> Optional[tuple[Standing, ...]]:
        """Classement final complet, du premier au dernier ; rien tant que le dernier tour n'est pas publié.

        Sans compte : pour le courriel de fin et pour le site. `final_standings` est la lecture d'un joueur.
        """
        with self._lock:
            pending = self._published_terminal()
            if pending is None:
                return None
            scores, roles = pending.result.scores, {player.id: player.role for player in pending.result.players}
            turns = [self._resolved[turn].result for turn in sorted(self._published) if turn in self._resolved]
            return tuple(Standing(
                score.player, roles[score.player], score.total, 1 + sum(other.total > score.total for other in scores),
                sum(other.total == score.total for other in scores) > 1,
                tuple(result.score(score.player).total for result in turns),
            ) for score in sorted(scores, key=lambda score: (-score.total, score.player)))

    def interim_standing(self, account: str, turn: int) -> Optional[tuple[int, int]]:
        """Score du premier et place du joueur à la fin d'un tour publié de `INTERIM_TURNS` ; l'appelant dit si la partie le permet."""
        player = self._pseudonym(account)
        with self._lock:
            if turn not in INTERIM_TURNS or turn not in self._published or turn not in self._resolved:
                return None
            totals = {score.player: score.total for score in self._resolved[turn].result.scores}
        return max(totals.values()), 1 + sum(total > totals[player] for total in totals.values())

    def final_standings(self, account: str) -> Optional[tuple[Standing, ...]]:
        """Le classement final, pour un joueur de la partie seulement."""
        self._pseudonym(account)
        return self.standings()

    def replay(self, account: str, turn: int) -> Optional[ReplayFrame]:
        """L'univers à la fin du tour `turn`, pour un joueur d'une partie terminée ; rien tant qu'elle ne l'est pas."""
        self._pseudonym(account)
        return None if self.standings() is None else self.observe(turn)

    def observe(self, turn: int, start: Optional[Snapshot] = None) -> ReplayFrame:
        """Le même univers, sans compte : l'appelant a déjà vérifié le droit de tout voir (NBL-D499).

        Seuls les tours publiés se lisent. `start` : l'état de départ, tant qu'aucun tour n'est publié."""
        final = self.standings()
        with self._lock:
            turns = [number for number in sorted(self._published) if number in self._resolved]
            start = self._resolved[turns[0]].initial if turns else start
            if start is None or type(turn) is not int:
                raise PlayerAccessDenied()
            opening = start.turn - 1  # Un instantané porte le numéro du tour qu'il ouvre.
            if turn not in (opening, *turns):
                raise PlayerAccessDenied()
            roles = (tuple((s.player, s.role) for s in final) if final is not None else
                     tuple(sorted((player.id, player.role) for player in start.players)))
            last = turns[-1] if turns else opening
            past = ((opening, start.worlds, start.fleets), *(
                (number, state.worlds, state.fleets) for number in turns if number <= turn for state in (self._resolved[number].result.final,)))
            common = dict(past=past, over=final is not None)
            if turn == opening:
                return ReplayFrame(turn, last, start.worlds, start.fleets, roles, tuple((p.id, p.score) for p in start.players), state=start, **common)
            result = self._resolved[turn].result
            return ReplayFrame(turn, last, result.final.worlds, result.final.fleets, roles,
                               tuple((score.player, score.total) for score in result.scores),
                               origins=tuple((f.id, f.world, f.owner) for f in self._resolved[turn].initial.fleets), state=result, **common)

    def _published_terminal(self) -> Optional[_ResolvedTurn]:
        """À appeler sous verrou. Le calcul privé n'entraîne pas de fin visible."""
        last = next(reversed(self._published))
        pending = self._resolved.get(last)
        if (pending is not None and terminal_turn_supported(pending.initial.profile)
                and pending.initial.final_turn == last):
            return pending
        return None

    def authorize_exchange(self, account: str, recipients: tuple[str, ...]) -> None:
        """Autorise l'ensemble ou refuse sans indiquer quel participant manque."""
        with self._lock:
            sender = self._pseudonym(account)
            if self._published_terminal() is not None:
                raise PlayerAccessDenied()
            if (type(recipients) is not tuple or not recipients
                    or any(type(player) is not str for player in recipients)):
                raise PlayerAccessDenied()
            participants = (sender, *recipients)
            if len(set(participants)) != len(participants) or any(
                player not in self._players for player in participants
            ):
                raise PlayerAccessDenied()
            reports = self._published[next(reversed(self._published))]
            for left, right in combinations(participants, 2):
                if (right not in reports[left].knowledge.encounters
                        or left not in reports[right].knowledge.encounters):
                    raise PlayerAccessDenied()
