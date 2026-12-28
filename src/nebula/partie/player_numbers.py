"""Le numéro de chaque joueur d'une partie, celui que les ordres d'origine écrivent : « A : 3 » (NBL-D506).

Il ne dépend que du nom de la partie et des pseudonymes : il ne change jamais, vaut aussi pour les parties déjà
commencées, et ne demande rien à enregistrer. Un rang alphabétique renseignerait sur les pseudonymes que le joueur ne
connaît pas encore ; l'ordre suit donc une empreinte, sans rapport avec le nom.
"""

from hashlib import sha256
from typing import Iterable


def player_numbers(game: str, players: Iterable[str]) -> dict[str, int]:
    """Tous les joueurs, de 1 à leur nombre. À ne montrer que pour un pseudonyme déjà connu du lecteur."""
    def drawn(player: str) -> bytes:
        return sha256(f"{game}\n{player}".encode()).digest()

    return {player: number for number, player in enumerate(sorted(players, key=drawn), 1)}
