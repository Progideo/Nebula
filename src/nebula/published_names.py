"""La rubrique officielle des noms connus, distincte de la messagerie."""

from dataclasses import dataclass
from typing import Collection, Optional

from .coloniser import InvalidTurn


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
        if (type(self.turn) is not int or type(turn) is not int or turn < 1
                or (self.game, self.turn, self.player) != (game, turn - 1, player)):
            raise InvalidTurn("noms_publies_non_rattaches")
        return type(target) is str and target != player and target in self.names


def bind_published_names(prior_names: tuple[PublishedNames, ...], players: Collection[str], *,
                         game: str, turn: int) -> dict[str, PublishedNames]:
    """Attache une et une seule rubrique officielle par participant au poids résolu."""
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
