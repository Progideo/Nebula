"""Transport de l'écran de jeu : carte et ordres sur la même page, envoi, joueurs, messages, fichiers (NBL-D370).

Tout vient du rapport publié au joueur, de son brouillon et de son carnet privé. Le service de tours reste seul juge du
dépôt. Une commande refusée ramène à l'écran avec un message : elle ne coupe jamais le jeu.
"""

from collections import Counter
from dataclasses import dataclass, field, replace
from functools import cached_property
from hmac import compare_digest, digest
from json import dumps
import logging
from re import IGNORECASE, fullmatch
from secrets import token_bytes
from typing import Callable, Optional
from urllib.parse import parse_qs, urlencode

from . import _board_html as html, _board_pages as pages
from ._board_map import RINGS, Scene, layout, propose
from ._board_paths import best_path, dangers, distances, world_order
from ._deposit_web import _closed, read_context
from ._diplomacy_web import diplomacy_page
from ._draft_route import decode_path, graph_of
from ._draft_web import _body, _number, _params, command
from ._faith_odds import FIELDS as FAITH_FIELDS
from ._route_turn import connected_path
from ._rival_html import read_grants
from ._send_checks import reminders_of
from ._sheets import merged, on_map, origin, panel as sheet_panel, sendable, sheet_of
from ._team import team_page
from ._world_panel import world_panel
from .annexes import MAX_CELL, AnnexError, Annexes, PlayerNote, WorldNote
from .coloniser import ALL_RESEARCH_ACTIONS, Action, Order, RouteOrder, treasure_web_supported
from .diplomacy import ConversationStorageError
from .durable import DurabilityError
from .drafts import (
    GENERAL_ORDERS, TREASURE_ORDERS, Draft, DraftRevisionConflict, DraftStorage, DraftUnavailable, OrderChoice, choices,
    published_recipients, world_of,
)
from .forecast import ForecastUnavailable, forecast
from .knowledge import Diagnostic, Knowledge, Review, published_links, treasure_order_available, validate, weight_one_exposure
from .nbt import MAX_BYTES, NbtError, clean, decode, parse
from .publication import OwnArchive, PlayerAccessDenied, PublishedReport, PublishedTreasureReport
from .research import ResearchOutsideSlice, allocate_research
from .suggestions import owned_worlds, suggest
from .turn_account import TurnAccount
from .turns import PlayerTurn, TurnFlowError

PATHS = frozenset(("/", "/bilan", "/rapport", "/ordres", "/depot", "/diplomatie", "/archive", "/classement", "/revoir", "/carte", "/carte/note", "/carte/ecarter", "/carte/placer", "/carte/envoyer",
                   "/envoi", "/joueurs", "/joueurs/note", "/joueurs/declarer", "/messages", "/messages/anonyme", "/messages/fiche", "/messages/arbitre",
                   "/aide", "/simulation", "/equipe", "/equipe/partager", "/simulateur", "/fichiers", "/fichiers/voir", "/fichiers/retirer"))
_POSTS = frozenset(("/carte", "/carte/note", "/carte/ecarter", "/carte/placer", "/carte/envoyer", "/envoi", "/joueurs/note", "/joueurs/declarer", "/messages",
                    "/messages/anonyme", "/messages/fiche", "/messages/arbitre", "/equipe/partager", "/fichiers", "/fichiers/retirer"))
_LOG = logging.getLogger("nebula")
_RETURNS = {"envoi": "/envoi", "joueurs": "/joueurs", "equipe": "/equipe"}


class Stale(ValueError):
    """Jeton d'une page ouverte avant un redémarrage ou une autre session."""


@dataclass
class Desk:
    """Ce qu'un joueur a sous les yeux : un rapport, son brouillon, ses notes."""

    base: str
    account: str
    report: PublishedReport
    current: bool
    context: Optional[PlayerTurn]
    open: bool
    draft: Optional[Draft]
    archive: Optional[OwnArchive]
    first: int
    player_notes: dict[str, PlayerNote]
    world_notes: dict[str, WorldNote]
    dismissed: frozenset[str]
    sent: str
    may_talk: bool
    anonymous: tuple = ()
    home: Optional[str] = None  # Préfixe du site à plusieurs parties ; absent quand la partie est seule.
    _read: Callable[[int], PublishedReport] = field(default=None, repr=False)
    _ticket: Callable[[str], str] = field(default=None, repr=False)
    _peek: Callable[[Knowledge], Optional[Draft]] = field(default=None, repr=False)
    _account: Callable[[int], Optional[TurnAccount]] = field(default=None, repr=False)
    latest: int = 0  # Dernier tour publié.
    cruel: bool = False  # Mode CRUEL : ni messages, ni cartes partagées (NBL-D469).
    _interim: Callable[[int], Optional[tuple[int, int]]] = field(default=lambda turn: None, repr=False)
    shared_with: frozenset[str] = frozenset()  # Joueurs qui voient ma carte (NBL-D427).
    sharers: tuple[str, ...] = field(default=(), repr=False)  # Comptes qui me montrent la leur : jamais affichés.
    _sheets: Callable[[], tuple] = field(default=tuple, repr=False)
    _grants: Callable[[], dict[str, str]] = field(default=dict, repr=False)
    _active: Callable[[], "Desk"] = field(default=None, repr=False)
    referee: tuple = ()  # Messages échangés avec l'arbitre (NBL-D500).
    _unread: Callable[[], dict[str, int]] = field(default=dict, repr=False)

    @cached_property
    def unread(self) -> dict[str, int]:
        """Messages reçus et pas encore lus, par onglet : `arbitre`, `fiches`, `anonymes`, et chaque conversation par son numéro (NBL-D496)."""
        return self._unread()

    @cached_property
    def waiting(self) -> tuple[str, ...]:
        """Mondes où un rappel attend encore un ordre, dans l'ordre des numéros (NBL-D497). Une flotte vide n'attend rien."""
        if not self.open:
            return ()
        return tuple(sorted({r.world for r in self.reminders if not r.empty}, key=world_order))

    def next_world(self, world: Optional[str]) -> Optional[str]:
        """Le monde suivant à traiter après celui-ci, en revenant au premier ; rien s'il n'en reste pas d'autre."""
        rest = [ident for ident in self.waiting if ident != world]
        after = [ident for ident in rest if world is not None and world_order(ident) > world_order(world)]
        return (after or rest or [None])[0]

    @cached_property
    def active(self) -> "Desk":
        """Le tour en cours, même quand la page montre un tour passé (NBL-D491)."""
        return self if self.current else self._active()

    @cached_property
    def start(self) -> Optional[str]:
        """Le monde de départ du joueur, relu dans son premier rapport (NBL-D493)."""
        return start_world(self._read(0)) if self.first == 0 else None

    @property
    def homes(self) -> frozenset[str]:
        """Mondes de départ sûrs : le sien, et ceux que révèlent les fiches posées sur sa carte."""
        return frozenset({self.start, *(sheet.world.id for sheet in self.sheets if sheet.kept and sheet.home)} - {None})

    @cached_property
    def sheets(self) -> tuple:
        """Fiches de mondes reçues d'autres joueurs (NBL-D476)."""
        return self._sheets()

    @cached_property
    def grants(self) -> dict[str, frozenset[str]]:
        """Ce que chaque joueur m'a dit m'avoir accordé (NBL-D477)."""
        return {name: frozenset(text.split(",")) for name, text in self._grants().items()}

    @property
    def view(self) -> Knowledge:
        return self.report.knowledge

    @property
    def profile(self):
        return self.context.profile

    @property
    def role(self) -> Optional[str]:
        return None if self.context is None else self.context.fiche_role

    @property
    def car(self) -> Optional[int]:
        return None if self.context is None else self.context.fiche_car

    @cached_property
    def research(self) -> dict:
        """Par ordre de recherche : technologie, barème et crédit de la fiche."""
        known = {} if self.context is None else {row[0]: row for row in self.context.fiche_research}
        return {action: known[category] for action, category in ALL_RESEARCH_ACTIONS.items() if category in known}

    @property
    def interim(self) -> Optional[tuple[int, int]]:
        """Score du premier et place du joueur, à certains tours d'une partie CRUEL (NBL-D471)."""
        return self._interim(self.view.turn)

    def ticket(self, operation: str) -> str:
        return self._ticket(operation)

    def link(self, **values) -> str:
        """Adresse échappée de la carte, pour le rapport affiché."""
        values.setdefault("tour", None if self.current else self.view.turn)
        if values["tour"] is not None and self.current and values["tour"] == self.view.turn:
            values["tour"] = None
        return html.url(f"{self.base}/carte", **values)

    @cached_property
    def recipients(self) -> tuple[str, ...]:
        if self.context is None:
            return ()
        return published_recipients(self.view, self.report.known_names, self.profile)

    def offers(self, world: Optional[str]) -> tuple[OrderChoice, ...]:
        return choices(self.view, world, self.profile, foreign_fleets=self.report.foreign_fleets, recipients=self.recipients,
                       own_role=self.context.own_role)

    @cached_property
    def _facts(self) -> dict:
        return dict(foreign_fleets=self.report.foreign_fleets, own_role=self.role, own_car=self.car)

    @cached_property
    def review(self) -> Review:
        unloadable = frozenset(
            piece.id for piece in getattr(self.report, "own_treasures", ())
            if treasure_order_available(self.report, Order("en-attente", self.view.player, Action.UNLOAD_TREASURE, piece.id)))
        review = validate(self.view, self.profile, self.draft.orders, own_unloadable_treasures=unloadable, **self._facts)
        known = {ident for d in review.diagnostics if d.code == "up_au_dela_du_plafond" for ident in d.orders}
        over = []
        for action, (_, terms, credit) in self.research.items():  # Le rapport ne donne que le DEP ; la fiche donne le reste.
            group = tuple(o for o in self.draft.orders if o.action is action and o.id not in known)
            try:
                allocate_research(terms, credit, sum(o.amount or 0 for o in group))
            except ResearchOutsideSlice:
                over.append(Diagnostic("erreur", "up_au_dela_du_plafond", tuple(o.id for o in group)))
        return Review((*review.diagnostics, *over)) if over else review

    @cached_property
    def exposures(self):
        if not self.review.accepted:
            return ()
        return tuple(weight_one_exposure(self.view, self.profile, self.draft.orders, foreign_fleets=self.report.foreign_fleets,
                                         own_role=self.role).values())

    @cached_property
    def reminders(self):
        return tuple(r for r in reminders_of(self.view, self.draft.orders, getattr(self.report, "own_treasures", ())) if r.key not in self.dismissed)

    @property
    def hidden_count(self) -> int:
        return len(self.dismissed)

    @cached_property
    def suggestions(self):
        if not self.open:
            return ()
        # Les ordres de trésor ont leur propre contrôle ; ils ne changent aucune suggestion.
        orders = tuple(o for o in self.draft.orders if o.action not in TREASURE_ORDERS)
        return suggest(self.view, self.profile, orders, recipients=self.recipients, dismissed=self.dismissed, **self._facts)

    def read(self, turn: int) -> PublishedReport:
        return self._read(turn)

    @cached_property
    def before(self) -> Optional[PublishedReport]:
        """Le rapport sur lequel les ordres de ce tour ont été donnés."""
        return self._read(self.view.turn - 1) if self.view.turn > self.first else None

    @cached_property
    def account_of_turn(self) -> Optional[TurnAccount]:
        """Ce que sont devenus les ordres joués, et les faits du tour. Rien pour la position de départ."""
        return None if self.before is None else self._account(self.view.turn)

    @cached_property
    def never_sent(self) -> tuple[Order, ...]:
        """Ordres du brouillon d'alors qui ne figurent pas dans le dernier envoi."""
        draft = None if self.account_of_turn is None else self._peek(self.before.knowledge)
        if draft is None:
            return ()
        played = [replace(item.order, id="") for item in self.account_of_turn.orders]
        return tuple(o for o in draft.orders if replace(o, id="") not in played)

    def history(self, world: str):
        """(tour, monde, flottes) des seuls rapports où ce monde a été vu, du plus récent au plus ancien."""
        for turn in range(self.view.turn, self.first - 1, -1):
            report = self._read(turn)
            seen = next((w for w in report.knowledge.worlds if w.id == world), None)
            if seen is not None and seen.seen_turn == turn:
                yield turn, seen, tuple(f.id for f in (*report.knowledge.own_fleets, *report.foreign_fleets) if f.world == world)


@dataclass(frozen=True)
class Plan:
    fleet: object
    edit: Optional[Order]
    limit: int
    fixed: tuple[str, ...]
    path: tuple[str, ...]
    target: Optional[str]
    safest: bool
    reach: dict[str, int]
    risks: dict


def start_world(report: PublishedReport) -> Optional[str]:
    """Le seul monde possédé au départ de la partie ; rien si le rapport n'en donne pas un seul."""
    owned = [w.id for w in owned_worlds(report.knowledge)]
    return owned[0] if report.knowledge.turn == 0 and len(owned) == 1 else None


def search_index(report: PublishedReport) -> list[tuple[str, str, Optional[str]]]:
    """(texte, monde, flotte) de tout ce que la recherche sait trouver."""
    found = []
    for world in sorted(report.knowledge.worlds, key=lambda w: html.world_order(w.id)):
        name = getattr(world, "name", None)
        found.append((f"Monde {world.id}" + (f" · {name}" if name else ""), world.id, None))
    for fleet in sorted((*report.knowledge.own_fleets, *report.foreign_fleets), key=lambda f: html.world_order(f.id)):
        owner = getattr(fleet, "owner", report.knowledge.player) or "neutre"
        found.append((f"Flotte {fleet.id} · {owner}", fleet.world, fleet.id))
    found += [(f"{piece.label}", piece.world, piece.holder if piece.holder != piece.world else None)
              for piece in getattr(report, "own_treasures", ())]
    return found


def search(index, text: str) -> Optional[tuple[str, Optional[str]]]:
    wanted = " ".join(text.split()).casefold()
    numbered = fullmatch(r"(?:(m|monde|f|flotte)[ _]?)?(\d+)", wanted, IGNORECASE)
    if numbered:
        kind = (numbered[1] or "")[:1]
        for prefix, start in (("m", "monde"), ("f", "flotte")):
            if kind in ("", prefix):
                for label, world, fleet in index:
                    if label.casefold().split(" · ")[0] == f"{start} {numbered[2]}":
                        return world, fleet
        return None
    for match in (lambda label: label == wanted, lambda label: label.partition(" · ")[2].startswith(wanted), lambda label: wanted in label):
        for label, world, fleet in index:
            if match(label.casefold()):
                return world, fleet
    return None


class Board:
    def __init__(self, source, drafts: DraftStorage, annexes: Annexes, conversations, clock,
                 home: Optional[str] = None):
        self._home = home
        self._source, self._drafts, self._annexes, self._talks, self._clock = source, drafts, annexes, conversations, clock
        self._secret = token_bytes(32)

    # ---------------------------------------------------------------------------------------------- lecture

    def _report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        report = self._source.report(account, turn)
        if type(report) not in (PublishedReport, PublishedTreasureReport) or turn is not None and report.knowledge.turn != turn:
            raise PlayerAccessDenied()
        return report

    def _first(self, account: str, turn: int) -> int:
        """Premier rapport lisible. La suite des rapports publiés ne saute aucun tour."""
        while turn > 0:
            try:
                self._report(account, turn - 1)
            except PlayerAccessDenied:
                break
            turn -= 1
        return turn

    def desk(self, base: str, account: str, turn: Optional[int] = None) -> Desk:
        latest = self._report(account)
        report = latest if turn is None or turn == latest.knowledge.turn else self._report(account, turn)
        view, current = report.knowledge, report is latest
        archive = self._source.own_archive(account)
        marks = self._annexes.marks(account, view.game, "envoi")
        context = draft = None
        if archive is None:
            context = read_context(self._source, account)
            # Publication entre deux lectures : pas d'ordres sur cette page, la suivante sera juste.
            if context is not None and context.knowledge != latest.knowledge:
                context = None
        is_open = current and context is not None and not _closed(context, self._clock)
        sent = "jamais"
        if context is not None:
            draft = self._drafts.read(account, latest.knowledge)
            if context.receipt is not None:
                mark = marks.get(str(context.number))
                sent = "a-jour" if mark == str(draft.revision) else "modifie"
        dismissed = frozenset(self._annexes.marks(account, view.game, f"ecarte:{view.turn}")) if current else frozenset()
        cruel = self._cruel(account)
        may_talk = self._talks is not None and archive is None and not cruel
        return Desk(base, account, report, current, context, is_open, draft if current or context is None else None, archive,
                    self._first(account, view.turn), self._annexes.notes(account, view.game, "joueur"),
                    self._annexes.notes(account, view.game, "monde"), dismissed, sent,
                    may_talk, cruel=cruel, referee=self._annexes.referee_messages(view.game, view.player),
                    _unread=lambda: self._unread(account, view, may_talk),
                    _interim=lambda number: self._source.interim_standing(account, number) if cruel else None,
                    _read=lambda number: self._report(account, number),
                    _ticket=lambda operation: self._token(account, view.game, operation), home=self._home,
                    _peek=lambda before: self._drafts.peek(account, before),
                    _account=lambda number: self._source.turn_account(account, number), latest=latest.knowledge.turn,
                    _grants=lambda: self._annexes.marks(account, view.game, "accord"),
                    _active=lambda: self.desk(base, account),
                    **({} if archive is not None or cruel else dict(
                        _sheets=lambda: self._received(view),
                        shared_with=frozenset(self._annexes.marks(account, view.game, "partage")),
                        sharers=self._annexes.holders(view.game, "partage", view.player))))

    def _unread(self, account: str, view: Knowledge, may_talk: bool) -> dict[str, int]:
        found = {"arbitre": sum(not m.from_player and not m.read for m in self._annexes.referee_messages(view.game, view.player))}
        if may_talk:
            seen = {key: int(value) for key, value in self._annexes.marks(account, view.game, "lu").items()}
            found["anonymes"] = len(self._annexes.anonymous_for(view.game, view.player)) - seen.get("anonymes", 0)
            found["fiches"] = sum(row.id > seen.get("fiches", 0) and not row.kept for row in self._annexes.sheets_for(view.game, view.player))
            try:
                rooms = self._talks.list(account)
            except ConversationStorageError:  # Une pastille ne coupe pas le jeu.
                _LOG.warning("messages non lus non comptés", exc_info=True)
                rooms = ()
            for room in rooms:
                # Qui a répondu avait lu ce qui précède : une conversation d'avant cette version ne revient pas tout entière.
                own = max((rank for rank, m in enumerate(room.messages, 1) if m.author == view.player), default=0)
                found[room.id] = sum(m.author != view.player for m in room.messages[max(own, seen.get(room.id, 0)):])
        return {key: count for key, count in found.items() if count > 0}

    def _mark_read(self, desk: Desk, tab: str, room: Optional[str] = None) -> None:
        """Ce que la page montre est lu. Le reste garde sa pastille. Une marque perdue ne coupe pas la lecture."""
        view, key = desk.view, room or tab
        if desk.unread.pop(key, None) is None:
            return
        try:
            if tab == "arbitre":
                self._annexes.read_referee(view.game, view.player, by_player=True)
                return
            value = (len(desk.anonymous) if tab == "anonymes" else
                     max(row.id for row in self._annexes.sheets_for(view.game, view.player)) if tab == "fiches" else
                     len(self._talks.read(desk.account, room).messages))
            self._annexes.mark(desk.account, view.game, "lu", key, str(value))
        except (AnnexError, ValueError):
            _LOG.warning("message lu non marqué", exc_info=True)

    def _received(self, view: Knowledge) -> tuple:
        """Chaque fiche se relit dans le compte rendu de son expéditeur."""
        found = []
        for row in self._annexes.sheets_for(view.game, view.player):
            try:
                found.append(sheet_of(row, self._report(row.sender, row.turn), self._start(row.sender)))
            except PlayerAccessDenied:
                continue
        return tuple(sheet for sheet in found if sheet is not None)

    def _start(self, account: str) -> Optional[str]:
        try:
            return start_world(self._report(account, 0))
        except PlayerAccessDenied:
            return None

    def _cruel(self, account: str) -> bool:
        ask = getattr(self._source, "is_cruel", None)  # Absent d'une source d'essai.
        return bool(ask(account)) if callable(ask) else False

    def _token(self, account: str, game: str, operation: str) -> str:
        return digest(self._secret, dumps((account, game, operation)).encode("ascii"), "sha256").hex()

    def _check(self, desk: Desk, form: dict[str, str], operation: str) -> None:
        if not compare_digest(desk.ticket(operation).encode("ascii"), form.pop("jeton", "").encode("utf-8")):
            raise Stale("jeton")

    # --------------------------------------------------------------------------------------------- aiguillage

    def handle(self, environ, account: str, base: str) -> tuple[str, str, Optional[str]]:
        """(statut, page, redirection). Lève `PlayerAccessDenied`, `DraftUnavailable` ou `ValueError` si rien n'est à montrer."""
        path = environ["PATH_INFO"]
        if environ["REQUEST_METHOD"] == "POST":
            if path not in _POSTS:
                raise PlayerAccessDenied()
            return self._post(environ, path, account, base)
        query = environ.get("QUERY_STRING", "")
        if path == "/classement" or path in ("/", "/archive") and not query:
            read = getattr(self._source, "final_standings", None)  # Refusé à qui ne joue pas cette partie.
            standings = read(account) if callable(read) else None
            if standings is not None:  # Partie terminée : l'accueil de la partie est son classement.
                if path != "/classement":
                    return self._go(f"{base}/classement")
                return "200 OK", pages.standings_page(self.desk(base, account), standings), None
            if path == "/classement":
                return self._go(f"{base}/carte")
        if path == "/revoir":
            read = getattr(self._source, "replay", None)
            last = self._source.own_archive(account)
            if not callable(read) or last is None:  # Partie en cours : rien de l'univers entier ne se lit.
                return self._go(f"{base}/carte")
            from ._replay_web import replay_screen  # Ce module se sert de `Desk`.
            title, head, body = replay_screen(self._source, lambda turn: read(account, turn), base, query, last.turn)
            return "200 OK", pages.replay_page(self.desk(base, account), title, body, **head), None
        if path in ("/", "/rapport", "/ordres", "/archive"):  # Adresses de l'ancienne interface, gardées pour les signets.
            old = parse_qs(query[:4096])
            kept = {key: old[key][0] for key in ("tour", "monde") if key in old}
            return self._go(f"{base}/carte", **kept)
        if path == "/depot":
            return self._go(f"{base}/envoi")
        if path == "/diplomatie":
            return self._go(f"{base}/messages")
        if path in _POSTS and path.count("/") == 2:
            return self._go(f"{base}/{path.split('/')[1]}")
        values = _params(query, 4096, max_fields=16, allow_blank=True)
        code = values.pop("avis", None)
        if path == "/carte":
            return self._board(values, code, account, base)
        if path == "/bilan":
            if values.keys() - {"tour"}:
                raise PlayerAccessDenied()
            return "200 OK", pages.account_page(self.desk(base, account, _number(values["tour"]) if values else None)), None
        desk = self.desk(base, account)
        if path == "/aide" and not values:
            return "200 OK", pages.help_page(desk), None
        if path == "/messages":
            return self._messages(environ, desk, code, {**values})
        if path == "/simulateur":
            return self._simulator(desk, values)
        if path == "/fichiers/voir":
            return self._imported(desk, values)
        if path == "/equipe":
            if desk.archive is not None or desk.cruel:  # Partie terminée : « Revoir » montre l'univers entier.
                return self._go(f"{base}/carte")
            if values.keys() - {"monde"}:
                raise PlayerAccessDenied()
            others = self._shared_reports(desk)
            return "200 OK", team_page(desk, tuple(others.values()), values.get("monde"), code, frozenset(filter(None, map(self._start, others)))), None
        if path == "/joueurs" and "joueur" in values and values.keys() <= {"joueur", "voir"}:
            if values["joueur"] not in pages.known_players(desk):
                return self._go(f"{base}/joueurs")
            return "200 OK", pages.players_page(desk, code, values["joueur"], values.get("voir", "observations")), None
        if values:
            raise PlayerAccessDenied()
        if path == "/envoi":
            if desk.context is None:
                return self._go(f"{base}/carte")
            return "200 OK", pages.send_page(desk, code), None
        if path == "/simulation":
            if desk.context is None:
                return self._go(f"{base}/carte")
            return "200 OK", pages.forecast_page(desk, self._forecast(desk)), None
        if path == "/joueurs":
            return "200 OK", pages.players_page(desk, code), None
        return "200 OK", pages.files_page(desk, self._annexes.files(account), code), None

    @staticmethod
    def _go(route: str, **values) -> tuple[str, str, str]:
        kept = {key: value for key, value in values.items() if value is not None}
        return "303 See Other", "", f"{route}?{urlencode(kept)}" if kept else route

    def _forecast(self, desk: Desk):
        """Le tour simulé sur les seules connaissances du joueur (NBL-D425), ou rien si le moteur ne sait pas le jouer."""
        fiche = self._source.own_fiche(desk.account)
        if fiche is None:
            return None
        blocked = frozenset(ident for d in desk.review.diagnostics if d.severity == "erreur" for ident in d.orders)
        try:
            return forecast(desk.report, desk.profile, fiche, desk.draft.orders, desk.player_notes, blocked=blocked)
        except ForecastUnavailable:
            _LOG.info("simulation impossible", exc_info=True)
            return None

    # ------------------------------------------------------------------------------------------------- carte

    def _board(self, values: dict[str, str], code: Optional[str], account: str, base: str):
        if values.keys() - {"tour", "rapport", "monde", "flotte", "modifier", "trajet", "chemin", "vers", "calcul", "voir", "cherche", "fait", "placer", "proposer", "x", "y"}:
            raise PlayerAccessDenied()
        turn = values.get("tour") or values.get("rapport")
        desk = self.desk(base, account, None if turn is None else _number(turn))
        report, view = desk.report, desk.view
        shown = None if desk.current else view.turn
        received = on_map(view, desk.sheets) if desk.current else {}
        known = {w.id for w in view.worlds}
        index = [*search_index(report), *((f"Monde {ident} · {origin(sheet)}", ident, None) for ident, sheet in received.items() if ident not in known)]
        if "cherche" in values:
            found = search(index, values["cherche"])
            if found is None:
                return self._go(f"{base}/carte", tour=shown, avis="introuvable")
            return self._go(f"{base}/carte", tour=shown, monde=found[0], flotte=found[1])
        worlds = {w.id: w for w in view.worlds}
        selected = values.get("monde") or None
        if selected not in worlds and selected not in received and selected is not None:
            # Monde inconnu à ce tour : l'écran reste utilisable, sans dire si ce monde existe.
            selected, code = None, code or "introuvable"
        edit = None
        if desk.draft is not None and desk.open and values.get("modifier"):
            edit = next((o for o in desk.draft.orders if o.id == values["modifier"]), None)
        moving = values.get("trajet") or (edit.subject if edit is not None and edit.action in (Action.MOVE, Action.ROUTE) else None)
        risks = dangers(view, report.foreign_fleets, desk.player_notes)
        plan = self._plan(desk, moving, values, edit, risks) if moving and desk.open else None
        if edit is not None and plan is None:
            selected = world_of(view, edit, getattr(report, "own_treasures", ()), report.foreign_fleets) or selected
        if plan is not None:
            selected = plan.fleet.world
        elif selected is None:
            owned = sorted((w.id for w in owned_worlds(view)), key=html.world_order)
            selected = (owned or sorted(worlds, key=html.world_order) or [None])[0]
        placing = None
        if plan is None and values.get("placer") and any(self._can_place(desk, w.id) for w in view.worlds):
            placing = selected = values["placer"] if self._can_place(desk, values["placer"]) else ""
        scene = self._scene(desk, selected, plan, risks)
        world, spot, cell = worlds.get(selected), None, None
        if placing is not None:
            if placing and {"x", "y"} & set(values):
                try:
                    scene, cell = replace(scene, notes=_placed(scene, placing, _cell(values))), _cell(values)
                except ValueError as error:  # Case prise depuis, ou adresse retouchée.
                    code = error.args[0]
            if values.get("proposer") == "oui":
                proposal, placing, selected, world, cell = propose(view.worlds, scene.notes), "", None, None, None
                scene = replace(scene, selected=None, notes=_arranged(scene, proposal.places), proposed=proposal.faults)
            scene = replace(scene, placing=placing, reachable=None)
            if scene.proposed is None:
                spot = lambda x, y: desk.link(placer=placing, x=x, y=y) if placing else None
        elif plan is None and received:  # Pour l'affichage seul : les mondes du joueur gardent leur place.
            whole, place = merged(view, received), layout(view.worlds, scene.notes)
            scene = replace(scene, view=whole, received={ident: origin(sheet) for ident, sheet in received.items()},
                            risks=dangers(whole, report.foreign_fleets, desk.player_notes),
                            notes=_noted(scene, place, place.grid))
        panel = (html.proposal_panel(desk, proposal) if scene.proposed is not None else html.place_panel(desk, scene, world, cell) if placing is not None else "" if world is None else
                 html.route_panel(desk, plan) if plan is not None else world_panel(
            desk, world, fleet=values.get("flotte"),
            edit=edit if edit is not None and edit.action not in GENERAL_ORDERS else None))
        if plan is None and placing is None and selected in received:
            panel += sheet_panel(desk, received[selected], alone=world is None)
        if placing is not None:
            href = lambda ident: desk.link(placer=ident)
        elif plan is None:
            href = lambda ident: desk.link(monde=ident)
        else:
            common = dict(trajet=plan.fleet.id, modifier=plan.edit.id if plan.edit is not None else None,
                          chemin=html.encode_path(plan.fixed) if plan.fixed else None, calcul="sur" if plan.safest else None)
            href = lambda ident: desk.link(**common, vers=ident)
        tab = values.get("voir") if values.get("voir") in ("monde", "ordres", "flottes", "rapport") else "monde"
        orders = () if desk.draft is None else desk.draft.orders
        done = next((o for o in orders if o.id == values.get("fait")), None)
        page = html.board_page(desk, scene, href, index, tab=tab, code=code, world_html=panel, done=done, spot=spot)
        return "200 OK", page, None

    @staticmethod
    def _can_place(desk: Desk, ident: Optional[str]) -> bool:
        return desk.current and any(w.id == ident and w.coordinates is None for w in desk.view.worlds)

    def _plan(self, desk: Desk, ident: str, values, edit, risks) -> Optional[Plan]:
        view = desk.view
        fleet = next((f for f in view.own_fleets if f.id == ident), None)
        if fleet is None:
            return None
        if edit is None or edit.subject != ident:
            edit = html.move_order(desk, ident)
        graph, limit = graph_of(view, desk.profile), max(1, view.dep)
        fixed = decode_path(values["chemin"]) if values.get("chemin") else ()
        # Un déplacement déjà préparé se montre tel quel ; en choisir un autre repart du monde de la flotte.
        saved = () if edit is None else edit.path if isinstance(edit, RouteOrder) else (edit.target,)
        fixed, saved = (p if len(p) <= limit and connected_path(fleet.world, p, graph) else () for p in (fixed, saved))
        end = fixed[-1] if fixed else fleet.world
        reach = distances(graph, end, limit - len(fixed))
        safest, target, path = values.get("calcul") == "sur", values.get("vers"), fixed
        if target in reach:
            path = (*fixed, *best_path(graph, end, target, limit - len(fixed), risks, safest=safest))
        else:
            target = None
            if not {"chemin", "vers"} & set(values):
                path = saved
        return Plan(fleet, edit, limit, fixed, path, target, safest, reach, risks)

    def _scene(self, desk: Desk, selected: Optional[str], plan: Optional[Plan], risks) -> Scene:
        report, view = desk.report, desk.view
        pieces = getattr(report, "own_treasures", ())
        graph = published_links(view.worlds)
        past = []
        if view.turn > desk.first:
            before = {f.id: f.world for f in desk._read(view.turn - 1).knowledge.own_fleets}
            past = [(f.id, True, (before[f.id], f.world)) for f in view.own_fleets if before.get(f.id, f.world) != f.world]
        for trail in report.trails:
            past.append((trail.fleet, False, tuple(w for w in (trail.origin, trail.world, trail.destination) if w)))
        planned, prepared = [], Counter()
        if desk.draft is not None:
            for order in desk.draft.orders:
                world = world_of(view, order, pieces, report.foreign_fleets)
                if world is not None:
                    prepared[world] += 1
                if order.action in (Action.MOVE, Action.ROUTE) and (plan is None or plan.fleet.id != order.subject):
                    planned.append((order.subject, (world, *(order.path if isinstance(order, RouteOrder) else (order.target,)))))
        return Scene(
            view, report.foreign_fleets, desk.player_notes, desk.world_notes, desk.homes, risks=risks, selected=selected,
            rings={} if selected is None else distances(graph, selected, RINGS), treasures=Counter(p.world for p in pieces),
            museums=getattr(report, "museum_worlds", ()), past=tuple(past), planned=tuple(planned),
            route=(plan.fleet.world, *plan.path) if plan is not None else (),
            reachable=frozenset(plan.reach) if plan is not None else None, prepared=prepared)

    # ---------------------------------------------------------------------------------------------- écritures

    def _post(self, environ, path: str, account: str, base: str):
        if path == "/fichiers":
            return self._upload(environ, account, base)
        if path == "/messages":
            return self._messages(environ, self.desk(base, account), None, {})
        form = _body(environ, max_fields=16, allow_blank=True, limit=32768)
        desk = self.desk(base, account)
        back = form.pop("retour", "") if path in ("/carte", "/carte/ecarter", "/equipe/partager") else ""
        target = f"{base}{_RETURNS.get(back, '/carte')}"
        extra = {"voir": "ordres"} if back == "ordres" else self._player_tab(desk, form) if back == "joueurs" else {}
        try:
            if path == "/carte":
                return self._command(desk, form, target, extra)
            if path == "/envoi":
                return self._send(desk, form)
            code, place = getattr(self, "_do" + path.replace("/", "_"))(desk, form)
            if path == "/carte/ecarter" or path == "/equipe/partager" and back == "joueurs":
                return self._go(target, **extra, **place, avis=code)
            return self._go(f"{base}/{path.split('/')[1]}", **place, avis=code)
        except Stale:
            return self._go(target, **extra, avis="perime")
        except DurabilityError:  # Une panne d'écriture est un `ValueError`, pas une saisie fautive.
            raise
        except (DraftUnavailable, PlayerAccessDenied):
            return self._go(target, **extra, avis="indisponible")
        except (ValueError, KeyError) as error:
            full = error.args and error.args[0] in ("carnet_plein", "trop_de_fichiers")
            code = "plein" if full else {"trop_de_messages": "trop", "trop_de_fiches": "trop_fiches", "trop_de_reponses": "trop_reponses"}.get(error.args[0] if error.args else None, "saisie")
            if path == "/carte/placer":  # Le mode et le monde choisi restent, pour corriger la saisie.
                code = error.args[0] if error.args and error.args[0] in ("case_prise", "case_invalide", "perime") else code
                extra = {"placer": form.get("monde") or "oui"}
            return self._go(f"{base}/{path.split('/')[1]}" if path != "/carte" else target, **extra, avis=code)

    @staticmethod
    def _player_tab(desk: Desk, form: dict[str, str]) -> dict:
        """Après une action sur l'écran « Joueurs », la fiche et l'onglet d'où elle vient."""
        name = form.get("joueur") or form.get("cible")
        if name is None and desk.draft is not None:
            name = next((o.target for o in desk.draft.orders if o.id == form.get("ordre")), None)
        return {"joueur": name, "voir": "partage" if "joueur" in form else "ordres"} if name in pages.known_players(desk) else {}

    def _treasures(self, desk: Desk) -> dict:
        report = desk.report if treasure_web_supported(desk.profile) and type(desk.report) is PublishedTreasureReport else None
        return dict(foreign_fleets=desk.report.foreign_fleets, recipients=desk.recipients, treasure_report=report,
                    treasure_active=report is not None, own_role=desk.context.own_role)

    def _command(self, desk: Desk, form: dict[str, str], target: str, extra: dict):
        if not desk.open:
            return self._go(target, **extra, avis="clos")
        row = next((o for o in desk.draft.orders if o.id == form.get("ordre")), None)
        subject, pieces = form.get("sujet"), getattr(desk.report, "own_treasures", ())
        place = None if row is None else world_of(desk.view, row, pieces, desk.report.foreign_fleets)
        same = _repeated(desk, form)
        try:
            order = same or command(form, desk.view, desk.account, desk.profile, self._drafts, **self._treasures(desk))
        except (DraftRevisionConflict, DraftUnavailable, ValueError, KeyError) as error:
            code = ("revision" if isinstance(error, DraftRevisionConflict) else
                    "indisponible" if isinstance(error, DraftUnavailable) else "saisie")
            if place is None and subject is not None:  # Revenir là où l'ordre se préparait.
                place = (subject if any(w.id == subject for w in desk.view.worlds) else
                         next((f.world for f in desk.view.own_fleets if f.id == subject), None))
        else:
            code = "deja" if same else {"ajouter": "ajoute", "modifier": "modifie"}.get(form["operation"], "enleve")
            if order is not None:
                place = world_of(desk.view, order, pieces, desk.report.foreign_fleets)
        fait = {"modifie": form.get("ordre"), "deja": same and same.id}.get(code)
        if code == "ajoute":  # Un ordre ajouté est le dernier de la liste.
            fait = self._drafts.peek(desk.account, desk.view).orders[-1].id
        if not target.endswith("/carte") or extra:
            return self._go(target, **extra, avis=code, fait=fait if target.endswith("/carte") else None)
        fleet = subject if any(f.id == subject for f in desk.view.own_fleets) else None
        return self._go(target, monde=place, flotte=fleet, avis=code, fait=fait)

    def _send(self, desk: Desk, form: dict[str, str]):
        route = f"{desk.base}/envoi"
        if desk.context is None:
            return self._go(f"{desk.base}/carte", avis="clos")
        if (form.keys() - {"confirmer_vide"} != {"rapport", "tour", "revision", "jeton"}
                or _number(form["rapport"]) != desk.view.turn or _number(form["tour"]) != desk.context.number):
            return self._go(route, avis="perime")
        try:
            draft = self._drafts.checked(desk.account, desk.view, revision=_number(form["revision"]), token=form["jeton"])
        except DraftRevisionConflict:
            return self._go(route, avis="revision")
        if not draft.orders and form.get("confirmer_vide") != "oui":
            return self._go(route, avis="vide")
        try:
            result = self._source.submit(desk.account, desk.context.number, draft.orders)
        except TurnFlowError as error:
            if error.args not in (("depot_tardif",), ("tour_gele",)):
                raise DraftUnavailable() from error
            return self._go(route, avis="clos")
        if result.receipt is None:
            return "422 Unprocessable Entity", pages.send_page(desk, None, result.review), None
        try:  # L'envoi est reçu : un carnet en panne ne doit pas le nier.
            self._annexes.mark(desk.account, desk.view.game, "envoi", str(desk.context.number), str(draft.revision))
        except AnnexError:
            pass
        return self._go(route, avis="envoye")

    def _do_carte_note(self, desk: Desk, form):
        self._check(desk, form, "note")
        world = form["monde"]
        if not any(w.id == world for w in desk.view.worlds):
            raise PlayerAccessDenied()
        note = replace(desk.world_notes.get(world, WorldNote()), text=form.get("texte", "").strip(), home=form.get("depart") == "oui")
        self._annexes.save_note(desk.account, desk.view.game, "monde", world, note)
        return "note", {"monde": world}

    def _do_carte_placer(self, desk: Desk, form):
        """Garde toute la carte telle qu'elle est dessinée, avec ce monde sur la case choisie."""
        self._check(desk, form, "placer")
        if "places" in form:
            spots = {ident: _cell({"x": x, "y": y}) for ident, x, y in (part.split(":") for part in form["places"].split())}
            notes = _arranged(Scene(desk.view, notes=desk.world_notes), spots)
            self._annexes.place_worlds(desk.account, desk.view.game, {key: (n.x, n.y) for key, n in notes.items() if n.x is not None})
            return "place", {"placer": "oui"}
        world = form["monde"]
        places = {}
        if form.get("automatique") != "oui":
            if not self._can_place(desk, world):
                raise PlayerAccessDenied()
            scene = Scene(desk.view, notes=desk.world_notes)
            places = {key: (note.x, note.y) for key, note in _placed(scene, world, _cell(form)).items() if note.x is not None}
        self._annexes.place_worlds(desk.account, desk.view.game, places)
        return "place" if places else "plan", {"placer": form["monde"] or "oui"}

    def _do_carte_ecarter(self, desk: Desk, form):
        self._check(desk, form, "ecarter")
        kind = f"ecarte:{desk.view.turn}"
        if "lieu" in form:  # « Rien à faire ici » : tous les rappels de ce monde, puis le suivant (NBL-D497).
            if not desk.open or form.get("tour") != str(desk.view.turn):  # Page d'un tour passé : le nouveau tour garde ses rappels.
                return "perime", {}
            for mark in [r.key for r in desk.reminders if r.world == form["lieu"]]:
                self._annexes.mark(desk.account, desk.view.game, kind, mark, "1")
            return "ecarte", {"monde": desk.next_world(form["lieu"]) or form["lieu"]}
        key = form["cle"]
        for mark in ([key] if key else desk.dismissed):
            self._annexes.mark(desk.account, desk.view.game, kind, mark, "1" if key else None)
        return ("ecarte" if key else None), {}

    def _do_joueurs_note(self, desk: Desk, form):
        self._check(desk, form, "note")
        if form["joueur"] not in pages.known_players(desk):
            raise PlayerAccessDenied()
        level = lambda name: _number(form[name], digits=2) if form.get(name) else None
        self._annexes.save_note(desk.account, desk.view.game, "joueur", form["joueur"], PlayerNote(
            form.get("classe") or None, form["confiance"], level("att"), level("def"), form.get("texte", "").strip()))
        if not desk.cruel:
            self._annexes.mark(desk.account, desk.view.game, "accord", form["joueur"], read_grants(form))
        return "note", {"joueur": form["joueur"], "voir": "notes"}

    def _do_carte_envoyer(self, desk: Desk, form):
        self._check(desk, form, "fiche")
        name, world = form["joueur"], next((w for w in desk.view.worlds if w.id == form["monde"]), None)
        if not desk.may_talk or world is None or not sendable(world):
            raise PlayerAccessDenied()
        self._source.authorize_exchange(desk.account, (name,))  # Joueurs qui se sont rencontrés seulement.
        self._annexes.send_sheet(desk.account, desk.view.game, name, world.id, desk.view.turn)
        return "fiche", {"monde": world.id}

    def _do_messages_fiche(self, desk: Desk, form):
        self._check(desk, form, "fiche")
        keep = form["operation"] == "ajouter"
        sheet = next((s for s in desk.sheets if s.id == _number(form["fiche"])), None)
        if sheet is None or not keep and form["operation"] != "retirer":
            raise PlayerAccessDenied()
        self._annexes.keep_sheet(desk.view.game, desk.view.player, sheet.id, keep)
        return "posee" if keep else "otee", {}

    def _shared_reports(self, desk: Desk) -> dict[str, PublishedReport]:
        """Par compte, le rapport du même tour de chaque joueur qui montre sa carte à celui-ci."""
        found = {}
        for account in desk.sharers:
            try:
                report = self._report(account, desk.view.turn)
                self._source.authorize_exchange(desk.account, (report.knowledge.player,))
            except PlayerAccessDenied:
                continue
            found[account] = report
        return found

    def _do_equipe_partager(self, desk: Desk, form):
        self._check(desk, form, "equipe")
        name, show = form["joueur"], form["operation"] == "montrer"
        if desk.archive is not None or not show and form["operation"] != "arreter":
            raise PlayerAccessDenied()
        if show:
            self._source.authorize_exchange(desk.account, (name,))  # Joueurs qui se sont rencontrés seulement.
        self._annexes.mark(desk.account, desk.view.game, "partage", name, "oui" if show else None)
        return "montree" if show else "cachee", {}

    def _do_joueurs_declarer(self, desk: Desk, form):
        self._check(desk, form, "declarer")
        name = form["joueur"]
        if not desk.open:
            return "clos", {}
        offered = {c.action for c in desk.offers(None) if name in c.targets}
        if not offered >= set(pages.DECLARE_ALL):
            raise DraftUnavailable()
        draft = desk.draft
        for action in pages.DECLARE_ALL:
            if not any(o.action is action and o.target == name for o in draft.orders):
                draft = self._drafts.change(
                    desk.account, desk.view, revision=draft.revision, token=draft.token, operation="ajouter",
                    order=Order("en-attente", desk.view.player, action, desk.view.player, name))
        return "declare", {"joueur": name, "voir": "ordres"}

    # ------------------------------------------------------------------------------------------------ messages

    def _messages(self, environ, desk: Desk, code: Optional[str], values: dict[str, str]):
        reading = environ["REQUEST_METHOD"] == "GET"
        if not desk.may_talk:  # Mode CRUEL ou partie terminée : l'arbitre seul a pu écrire.
            if not desk.referee or environ["REQUEST_METHOD"] == "POST" or values:
                return self._go(f"{desk.base}/carte")
            if reading:
                self._mark_read(desk, "arbitre")
            return "200 OK", pages.referee_page(desk, code), None
        environ = {**environ, "QUERY_STRING": urlencode(values)}
        desk.anonymous = self._annexes.anonymous_for(desk.view.game, desk.view.player)
        tab = pages.messages_tab(desk, code, "fil" in values)
        if reading and (tab != "conversations" or values.get("fil") in desk.unread):
            self._mark_read(desk, tab, values.get("fil"))
        return diplomacy_page(environ, self._source, self._talks, desk.account, f"{desk.base}/messages", self._secret,
                              pages.messages_page(desk, code, tab))

    def _do_messages_arbitre(self, desk: Desk, form):
        """Un joueur répond à l'arbitre ; il n'ouvre pas la conversation (NBL-D500)."""
        self._check(desk, form, "arbitre")
        self._annexes.answer_referee(desk.view.game, desk.view.player, form["message"])
        return "reponse", {}

    def _do_messages_anonyme(self, desk: Desk, form):
        self._check(desk, form, "anonyme")
        if not desk.may_talk:
            raise PlayerAccessDenied()
        self._source.authorize_exchange(desk.account, (form["destinataire"],))  # Joueurs qui se sont rencontrés seulement.
        self._annexes.send_anonymous(desk.account, desk.view.game, form["destinataire"], form["message"])
        return "message", {}

    # --------------------------------------------------------------------------------- simulateur et fichiers

    def _simulator(self, desk: Desk, values: dict[str, str]):
        numbers, asked, faith_asked = {}, "cas" in values, values.pop("calcul", None) == "conversion"
        converting, faith_asked = faith_asked, faith_asked and any(row[0] in values for row in FAITH_FIELDS)
        faith = {}
        for name, _, low, high, start in FAITH_FIELDS:
            raw = values.pop(name, "")
            faith[name] = min(high, max(low, _number(raw, digits=9))) if raw else start
        for side in "ab":
            for name, _, low, high in pages.SIDES:
                raw = values.pop(f"{side}_{name}", "")
                start = {"car": desk.car or 1 if side == "a" else 1, "vc": 0, "vt": 0, "cargo": 0}.get(name, 1)
                numbers[f"{side}_{name}"] = min(high, max(low, _number(raw, digits=9))) if raw else start
        case = values.pop("cas", "echange")
        if values or case not in pages.CASES:
            raise PlayerAccessDenied()
        return "200 OK", pages.simulator_page(desk, numbers, case, asked, faith, faith_asked, converting), None

    def _upload(self, environ, account: str, base: str):
        desk = self.desk(base, account)
        try:
            fields = multipart(environ)
            name, raw = fields.pop("fichier")
            self._check(desk, {key: value.decode("utf-8") for key, (_, value) in fields.items()}, "fichier")
            text = decode(raw)
            try:
                turn = parse(text)
                kind, text = "nba" if turn.whole else "nbt", clean(text)
            except NbtError:
                if "[GENERAL]" in text or not text.strip():
                    raise
                kind, text = "txt", clean(text)
            stored = self._annexes.add_file(account, name.replace("\\", "/").rpartition("/")[2].strip() or "sans nom", kind, text)
        except Stale:
            return self._go(f"{base}/fichiers", avis="perime")
        except (ValueError, KeyError) as error:
            full = error.args and error.args[0] == "trop_de_fichiers"
            return self._go(f"{base}/fichiers", avis="plein" if full else "illisible")
        return self._go(f"{base}/fichiers/voir", id=stored.id)

    def _imported(self, desk: Desk, values: dict[str, str]):
        stored = self._annexes.file(desk.account, values.get("id", ""))
        if stored is None or values.keys() - {"id", "monde"}:
            raise PlayerAccessDenied()
        if stored.kind == "txt":
            return "200 OK", pages.text_page(desk, stored), None
        return "200 OK", pages.imported_page(desk, stored, parse(stored.content), values.get("monde")), None

    def _do_fichiers_retirer(self, desk: Desk, form):
        self._check(desk, form, "fichier")
        self._annexes.remove_file(desk.account, form["id"])
        return "retire", {}


def _repeated(desk: Desk, form: dict[str, str]) -> Optional[Order]:
    """Le même ordre sans quantité, déjà préparé : le répéter ne peut rien ajouter et bloquerait souvent l'envoi."""
    if form.get("operation") != "ajouter" or form.get("quantite") or {"chemin", "nom"} & form.keys():
        return None
    wanted = form.get("action"), form.get("sujet"), form.get("cible") or None
    return next((o for o in desk.draft.orders if o.amount is None and not isinstance(o, RouteOrder)
                 and (o.action.value, o.subject, o.target or None) == wanted), None)


def _cell(values) -> tuple[int, int]:
    cell = tuple(values.get(axis, "") for axis in "xy")
    if not all(fullmatch(r"-?[0-9]{1,2}", n) for n in cell):
        raise ValueError("case_invalide")
    return int(cell[0]), int(cell[1])


def _placed(scene: Scene, world: str, cell: tuple[int, int]) -> dict[str, WorldNote]:
    """Toutes les places de la carte affichée, avec ce monde sur une case libre."""
    plan = layout(scene.view.worlds, scene.notes)
    spot = plan.find(world, cell)
    if spot is None:
        raise ValueError("case_prise")
    return _noted(scene, plan, {**plan.grid, world: spot})


def _arranged(scene: Scene, places: dict[str, tuple[int, int]]) -> dict[str, WorldNote]:
    """Toutes les places de la carte, avec celles d'une proposition, qui doit concerner les mondes de ce rapport."""
    plan = layout(scene.view.worlds, scene.notes)
    grid = {**plan.grid, **{ident: plan.drawn(cell) for ident, cell in places.items()}}
    if (not places.keys() <= {w.id for w in scene.view.worlds if w.coordinates is None}
            or len({plan.named(cell) for cell in grid.values()}) != len(grid)):
        raise ValueError("perime")
    return _noted(scene, plan, grid)


def _noted(scene: Scene, plan, grid) -> dict[str, WorldNote]:
    notes = {key: replace(note, x=None, y=None) for key, note in scene.notes.items()}
    for ident, drawn in grid.items():
        x, y = plan.noted(drawn)
        if max(abs(x), abs(y)) <= MAX_CELL:
            notes[ident] = replace(notes.get(ident, WorldNote()), x=x, y=y)
    return notes


def multipart(environ) -> dict[str, tuple[str, bytes]]:
    """Champs d'un envoi de fichier : (nom de fichier, contenu). Le corps entier tient en mémoire, borné."""
    kind, _, options = environ.get("CONTENT_TYPE", "").partition(";")
    boundary = fullmatch(r'\s*boundary="?([\x21-\x7e ]{1,70}?)"?\s*', options)
    size = _number(environ.get("CONTENT_LENGTH", ""))
    if kind.strip().lower() != "multipart/form-data" or boundary is None or not 0 < size <= MAX_BYTES + 4096:
        raise ValueError("envoi_invalide")
    raw = environ["wsgi.input"].read(size)
    mark = b"--" + boundary[1].encode("ascii")
    parts = (b"\r\n" + raw).split(b"\r\n" + mark)
    if len(raw) != size or not 2 < len(parts) <= 10:
        raise ValueError("envoi_invalide")
    fields = {}
    for part in parts[1:-1]:
        head, _, content = part.partition(b"\r\n\r\n")
        text = head.decode("utf-8")
        name = _attribute(text, "name")
        if name is None or name in fields:
            raise ValueError("envoi_invalide")
        fields[name] = (_attribute(text, "filename") or "", content)
    return fields


def _attribute(head: str, name: str) -> Optional[str]:
    for part in head.replace("\r\n", ";").split(";"):
        key, _, value = part.strip().partition("=")
        if key.lower() == name:
            return value.strip('"')
    return None

