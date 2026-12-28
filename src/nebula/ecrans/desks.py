"""Prépare le bureau d’un joueur (`Desk`) : lit son rapport, son brouillon, son carnet et ses messages."""

from dataclasses import dataclass, field
from hmac import compare_digest, digest
from json import dumps
import logging
from secrets import token_bytes
from typing import Any, Optional

from nebula.partie.annexes import AnnexError, Annexes
from nebula.partie.diplomacy import ConversationStorageError
from nebula.partie.drafts import DraftStorage
from nebula.partie.knowledge import Knowledge
from nebula.partie.publication import PlayerAccessDenied, PublishedReport, PublishedTreasureReport
from .deposit_web import _closed, read_context
from .desk import Desk, start_world
from .legacy_orders import MODE
from .sheets import sheet_of


_LOG = logging.getLogger("nebula")


class Stale(ValueError):
    """Jeton d'une page ouverte avant un redémarrage ou une autre session."""


@dataclass(frozen=True)
class Desks:
    """`talks` : la messagerie, s'il y en a une. `home` : l'accueil du site, absent quand une partie est servie seule."""
    source: Any
    drafts: DraftStorage
    annexes: Annexes
    talks: Any
    clock: Any
    home: Optional[str]
    secret: bytes = field(default_factory=lambda: token_bytes(32), repr=False)

    def report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        report = self.source.report(account, turn)
        if (type(report) not in (PublishedReport, PublishedTreasureReport)
                or turn is not None and report.knowledge.turn != turn):
            raise PlayerAccessDenied()
        return report

    def _first(self, account: str, turn: int) -> int:
        """Premier rapport lisible. La suite des rapports publiés ne saute aucun tour."""
        while turn > 0:
            try:
                self.report(account, turn - 1)
            except PlayerAccessDenied:
                break
            turn -= 1
        return turn

    def desk(self, base: str, account: str, turn: Optional[int] = None) -> Desk:
        latest = self.report(account)
        report = latest if turn is None or turn == latest.knowledge.turn else self.report(account, turn)
        view, current = report.knowledge, report is latest
        archive = self.source.own_archive(account)
        marks = self.annexes.marks(account, view.game, "envoi")
        context = draft = None
        if archive is None:
            context = read_context(self.source, account)
            # Publication entre deux lectures : pas d'ordres sur cette page, la suivante sera juste.
            if context is not None and context.knowledge != latest.knowledge:
                context = None
        is_open = current and context is not None and not _closed(context, self.clock)
        sent = "jamais"
        if context is not None:
            draft = self.drafts.read(account, latest.knowledge)
            if context.receipt is not None:
                mark = marks.get(str(context.number))
                sent = "a-jour" if mark == str(draft.revision) else "modifie"
        dismissed = frozenset(self.annexes.marks(account, view.game, f"ecarte:{view.turn}")) if current else frozenset()
        cruel, diplomacy = self._asked("is_cruel", account, False), self._asked("has_diplomacy", account, True)
        may_talk = self.talks is not None and archive is None and diplomacy
        return Desk(base, account, report, current, context, is_open, draft if current or context is None else None,
                    archive, self._first(account, view.turn), self.annexes.notes(account, view.game, "joueur"),
                    self.annexes.notes(account, view.game, "monde"), dismissed, sent,
                    may_talk, legacy=self.annexes.marks(account, view.game, "saisie").get("mode") == MODE,
                    _saved_text=lambda: self.annexes.order_text(account, view.game, view.turn), cruel=cruel,
                    diplomacy=diplomacy, name=self._game_name(view),
                    has_referee=self._asked("has_referee", account, False),
                    _numbers=lambda: self._player_numbers(account),
                    referee=self.annexes.referee_messages(view.game, view.player),
                    _unread=lambda: self._unread(account, view, may_talk),
                    _interim=lambda number: self.source.interim_standing(account, number) if cruel else None,
                    _read=lambda number: self.report(account, number),
                    _ticket=lambda operation: self._token(account, view.game, operation), home=self.home,
                    _peek=lambda before: self.drafts.peek(account, before),
                    _account=lambda number: self.source.turn_account(account, number), latest=latest.knowledge.turn,
                    _grants=lambda: self.annexes.marks(account, view.game, "accord"),
                    _active=lambda: self.desk(base, account),
                    **({} if archive is not None or not diplomacy else dict(
                        _sheets=lambda: self._received(view),
                        shared_with=frozenset(self.annexes.marks(account, view.game, "partage")),
                        sharers=self.annexes.holders(view.game, "partage", view.player))))

    def _unread(self, account: str, view: Knowledge, may_talk: bool) -> dict[str, int]:
        letters = self.annexes.referee_messages(view.game, view.player)
        found = {"arbitre": sum(not m.from_player and not m.read for m in letters)}
        if may_talk:
            seen = {key: int(value) for key, value in self.annexes.marks(account, view.game, "lu").items()}
            found["anonymes"] = len(self.annexes.anonymous_for(view.game, view.player)) - seen.get("anonymes", 0)
            found["fiches"] = sum(row.id > seen.get("fiches", 0) and not row.kept
                                  for row in self.annexes.sheets_for(view.game, view.player))
            try:
                rooms = self.talks.list(account)
            except ConversationStorageError:  # Une pastille ne coupe pas le jeu.
                _LOG.warning("messages non lus non comptés", exc_info=True)
                rooms = ()
            for room in rooms:
                # Qui a répondu avait lu ce qui précède, même sans marque de lecture.
                own = max((rank for rank, m in enumerate(room.messages, 1) if m.author == view.player), default=0)
                found[room.id] = sum(m.author != view.player for m in room.messages[max(own, seen.get(room.id, 0)):])
        return {key: count for key, count in found.items() if count > 0}

    def mark_read(self, desk: Desk, tab: str, room: Optional[str] = None) -> None:
        """Ce que la page montre est lu. Le reste garde sa pastille. Une marque perdue ne coupe pas la lecture."""
        view, key = desk.view, room or tab
        if desk.unread.pop(key, None) is None:
            return
        try:
            if tab == "arbitre":
                self.annexes.read_referee(view.game, view.player, by_player=True)
                return
            value = (len(desk.anonymous) if tab == "anonymes" else
                     max(row.id for row in self.annexes.sheets_for(view.game, view.player)) if tab == "fiches" else
                     len(self.talks.read(desk.account, room).messages))
            self.annexes.mark(desk.account, view.game, "lu", key, str(value))
        except (AnnexError, ValueError):
            _LOG.warning("message lu non marqué", exc_info=True)

    def _received(self, view: Knowledge) -> tuple:
        """Chaque fiche se relit dans le compte rendu de son expéditeur."""
        found = []
        for row in self.annexes.sheets_for(view.game, view.player):
            try:
                found.append(sheet_of(row, self.report(row.sender, row.turn), self.start(row.sender)))
            except PlayerAccessDenied:
                continue
        return tuple(sheet for sheet in found if sheet is not None)

    def start(self, account: str) -> Optional[str]:
        try:
            return start_world(self.report(account, 0))
        except PlayerAccessDenied:
            return None

    def _asked(self, question: str, account: str, usual: bool) -> bool:
        ask = getattr(self.source, question, None)  # Absent d'une source d'essai.
        return bool(ask(account)) if callable(ask) else usual

    def _game_name(self, view: Knowledge) -> str:
        ask = getattr(self.source, "game_name", None)  # Absent d'une source d'essai.
        return callable(ask) and ask() or view.game

    def _player_numbers(self, account: str) -> dict[str, int]:
        ask = getattr(self.source, "player_numbers", None)  # Absent d'une source d'essai.
        return ask(account) if callable(ask) else {}

    def _token(self, account: str, game: str, operation: str) -> str:
        return digest(self.secret, dumps((account, game, operation)).encode("ascii"), "sha256").hex()

    def check(self, desk: Desk, form: dict[str, str], operation: str) -> None:
        if not compare_digest(desk.ticket(operation).encode("ascii"), form.pop("jeton", "").encode("utf-8")):
            raise Stale("jeton")

    def shared_reports(self, desk: Desk) -> dict[str, PublishedReport]:
        """Par compte, le rapport du même tour de chaque joueur qui montre sa carte à celui-ci."""
        found = {}
        for account in desk.sharers:
            try:
                report = self.report(account, desk.view.turn)
                self.source.authorize_exchange(desk.account, (report.knowledge.player,))
            except PlayerAccessDenied:
                continue
            found[account] = report
        return found
