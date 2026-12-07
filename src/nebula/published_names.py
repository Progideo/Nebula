"""La rubrique officielle des noms connus, distincte de la messagerie."""

from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
import json
from re import fullmatch
from typing import Collection, Optional


@dataclass(frozen=True)
class PublishedNames:
    """Rubrique individuelle du rapport publié, issue de l'orchestrateur de confiance.

    Ce ne sont ni les participants de la partie, ni les rencontres de la
    messagerie, ni les noms observés dans un résultat encore non publié.
    """

    game: str
    turn: int
    player: str
    names: tuple[str, ...]

    def permits_reference(self, target: Optional[str], *, game: str, turn: int, player: str) -> bool:
        """Précondition directionnelle de R02 VII.3, commune aux cadeaux et déclarations."""
        from .coloniser import InvalidTurn

        if (type(self.turn) is not int or type(turn) is not int or turn < 1
                or (self.game, self.turn, self.player) != (game, turn - 1, player)):
            raise InvalidTurn("noms_publies_non_rattaches")
        return type(target) is str and target != player and target in self.names


def bind_published_names(prior_names: tuple[PublishedNames, ...], players: Collection[str], *,
                         game: str, turn: int) -> dict[str, PublishedNames]:
    """Attache une et une seule rubrique officielle par participant au poids résolu."""
    from .coloniser import InvalidTurn

    entries = {}
    if type(prior_names) is not tuple:
        raise InvalidTurn("noms_publies_non_rattaches")
    for report in prior_names:
        if (type(report) is not PublishedNames or report.game != game
                or type(report.turn) is not int or report.turn != turn - 1
                or type(report.player) is not str or report.player not in players or report.player in entries
                or type(report.names) is not tuple or any(
                    type(name) is not str or name == report.player or name not in players
                    for name in report.names
                ) or len(set(report.names)) != len(report.names)):
            raise InvalidTurn("noms_publies_non_rattaches")
        entries[report.player] = report
    if entries.keys() != set(players):
        raise InvalidTurn("noms_publies_non_rattaches")
    return entries


def canonical_published_names(reports: tuple[PublishedNames, ...], players: Collection[str], *,
                              game: str, turn: int) -> tuple[PublishedNames, ...]:
    """Le rang dans une liste de noms n'a pas de sens dans R02."""
    entries = bind_published_names(reports, players, game=game, turn=turn)
    return tuple(PublishedNames(game, turn - 1, player, tuple(sorted(entries[player].names)))
                 for player in sorted(entries))


def _digest(value) -> str:
    encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return sha256(encoded).hexdigest()


def _rubrics_digest(reports: tuple[PublishedNames, ...]) -> str:
    return _digest(("nebula/noms-geles/1", tuple(
        (report.game, report.turn, report.player, report.names) for report in reports
    )))


def _valid_hash(value) -> bool:
    return type(value) is str and fullmatch(r"[0-9a-f]{64}", value) is not None


@dataclass(frozen=True)
class NamesFreeze:
    """Preuve interne du lien entre le gel et la publication du tour précédent."""

    base_sha256: str
    names_sha256: str
    reports: tuple[PublishedNames, ...]

    @classmethod
    def bind(cls, base_sha256: str, reports: tuple[PublishedNames, ...], players: Collection[str], *,
             game: str, turn: int) -> "NamesFreeze":
        from .coloniser import InvalidTurn

        if not _valid_hash(base_sha256):
            raise InvalidTurn("noms_geles_incoherents")
        ordered = canonical_published_names(reports, players, game=game, turn=turn)
        return cls(base_sha256, _rubrics_digest(ordered), ordered)

    def verify(self, players: Collection[str], *, game: str, turn: int) -> None:
        from .coloniser import InvalidTurn

        canonical = self.bind(self.base_sha256, self.reports, players, game=game, turn=turn)
        if (self.reports != canonical.reports or not _valid_hash(self.names_sha256)
                or not compare_digest(self.names_sha256, canonical.names_sha256)):
            raise InvalidTurn("noms_geles_incoherents")

    def lot_digest(self) -> str:
        """Les anciens lots sans annexe conservent leur empreinte originale."""
        return _digest(("nebula/lot-gele/2", self.base_sha256, self.names_sha256))
