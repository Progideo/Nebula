"""Ce qu’un joueur a sous les yeux pour un tour : son rapport, son brouillon, ses notes, et ce qui s’en déduit."""

from dataclasses import dataclass, field, replace
from functools import cached_property
from typing import Callable, Optional

from nebula.partie.annexes import PlayerNote, WorldNote
from nebula.partie.drafts import Draft
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_treasures import treasure_order_available
from nebula.partie.order_choices import OrderChoice, choices, published_recipients
from nebula.partie.order_families import TREASURE_ORDERS
from nebula.partie.order_review.diagnostic import Diagnostic, Review
from nebula.partie.order_review.exposure import weight_one_exposure
from nebula.partie.order_review.review import validate
from nebula.partie.publication import OwnArchive, PublishedReport, PublishedTreasureReport
from nebula.partie.send_checks import reminders_of
from nebula.partie.turn_account import TurnAccount
from nebula.partie.turn_records import PlayerTurn
from nebula.regles.orders import ALL_RESEARCH_ACTIONS, Action, Order
from nebula.regles.research import ResearchOutsideSlice, allocate_research
from .board_paths import world_order
from .legacy_orders import OrderText, current_text, read_text
from .page_frame import url
from .suggestions import owned_worlds, suggest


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
    cruel: bool = False  # Mode CRUEL : tous Empereurs, vingt tours (NBL-D468).
    name: str = ""  # Nom actuel de la partie. `view.game` garde celui du départ, qui rattache les carnets (NBL-D514).
    has_referee: bool = False  # Un arbitre peut lire ce que ce joueur lui écrit.
    diplomacy: bool = True  # Sinon, ni messages entre joueurs, ni cartes partagées, ni déclarations (NBL-D510).
    _interim: Callable[[int], Optional[tuple[int, int]]] = field(default=lambda turn: None, repr=False)
    shared_with: frozenset[str] = frozenset()  # Joueurs qui voient ma carte (NBL-D427).
    sharers: tuple[str, ...] = field(default=(), repr=False)  # Comptes qui me montrent la leur : jamais affichés.
    _sheets: Callable[[], tuple] = field(default=tuple, repr=False)
    _grants: Callable[[], dict[str, str]] = field(default=dict, repr=False)
    _active: Callable[[], "Desk"] = field(default=None, repr=False)
    referee: tuple = ()  # Messages échangés avec l'arbitre (NBL-D500).
    _unread: Callable[[], dict[str, int]] = field(default=dict, repr=False)

    legacy: bool = False  # Les ordres s'écrivent dans un seul texte, comme dans Nebutil (NBL-D505).
    typed: Optional[str] = field(default=None, repr=False)  # Texte refusé, à remontrer tel que le joueur l'a écrit.
    _saved_text: Callable[[], Optional[str]] = field(default=lambda: None, repr=False)

    _numbers: Callable[[], dict[str, int]] = field(default=dict, repr=False)  # De tous : voir `number_of`.

    @property
    def may_write_referee(self) -> bool:
        """Répondre à l'arbitre, toujours ; lui écrire le premier, quand il est le seul à qui écrire (NBL-D510)."""
        return bool(self.referee) or self.has_referee and not self.diplomacy and self.archive is None

    @cached_property
    def _all_numbers(self) -> dict[str, int]:
        return self._numbers()

    def number_of(self, name: str) -> Optional[int]:
        """Le numéro d'un joueur dont l'appelant tient déjà le nom du rapport (NBL-D506)."""
        return self._all_numbers.get(name)

    @cached_property
    def order_text(self) -> OrderText:
        """Le texte des ordres du tour en mode Legacy, avec les lignes qui ne donnent aucun ordre."""
        return read_text(self, self.typed) if self.typed is not None else current_text(self, self._saved_text())

    @property
    def without_forms(self) -> "Desk":
        """En mode Legacy, la fiche d'un monde et la liste des flottes n'ont pas de formulaires d'ordres."""
        return replace(self, open=False) if self.legacy else self

    @cached_property
    def entry_facts(self) -> dict:
        """Ce qu'il faut savoir, en plus du rapport, pour admettre un ordre dans le brouillon."""
        report = self.report if type(self.report) is PublishedTreasureReport else None
        return dict(foreign_fleets=self.report.foreign_fleets, recipients=self.recipients, treasure_report=report,
                    treasure_active=report is not None, own_role=self.context.own_role)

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
        return None if self.context is None else self.context.own_role

    @property
    def car(self) -> Optional[int]:
        return None if self.context is None else self.context.own_car

    @cached_property
    def research(self) -> dict:
        """Par ordre de recherche : technologie, barème et crédit de la fiche."""
        known = {} if self.context is None else {row[0]: row for row in self.context.own_research}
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
        return url(f"{self.base}/carte", **values)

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
        return tuple(weight_one_exposure(self.view, self.draft.orders, foreign_fleets=self.report.foreign_fleets,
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


def start_world(report: PublishedReport) -> Optional[str]:
    """Le seul monde possédé au départ de la partie ; rien si le rapport n'en donne pas un seul."""
    owned = [w.id for w in owned_worlds(report.knowledge)]
    return owned[0] if report.knowledge.turn == 0 and len(owned) == 1 else None
