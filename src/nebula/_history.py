"""Historique des parties terminées et statistiques, d'après les classements gardés (NBL-D420).

Les statistiques ne comptent que les parties standard publiques, hors CRUEL (une seule classe) et hors parties lancées de force (essais), et les places réellement jouées. Un joueur y est son compte, montré
sous le pseudonyme de sa partie la plus récente ; une place dont le compte a été supprimé compte pour sa classe, pas pour un joueur.
"""

from dataclasses import dataclass
from html import escape
from typing import Optional

from ._board_html import plural
from ._board_icons import planet
from ._board_pages import _rank, progress_table, standings_table, winners
from ._deposit_html import _time
from ._page_frame import banner, tabs

TOP = 10
SHOWN = 100  # Parties terminées listées, les plus récentes d'abord.


@dataclass(frozen=True)
class Line:
    """Bilan d'une classe ou d'un joueur sur plusieurs parties."""

    name: str
    games: int
    wins: int
    best_place: int
    average: float  # Points par partie.
    best: int

    @property
    def rate(self) -> int:
        return round(100 * self.wins / self.games)


def _line(name: str, rows) -> Line:
    return Line(name, len(rows), sum(r.position == 1 for r in rows), min(r.position for r in rows),
                sum(r.total for r in rows) / len(rows), max(r.total for r in rows))


def _grouped(results, key) -> dict:
    groups = {}
    for row in results:
        groups.setdefault(key(row), []).append(row)
    return groups


def by_role(results) -> list[Line]:
    return sorted((_line(role.capitalize(), rows) for role, rows in _grouped(results, lambda r: r.role).items()),
                  key=lambda line: (-line.rate, -line.average, line.name))


def by_player(results) -> dict[str, Line]:
    """Bilan de chaque compte encore existant, sous son pseudonyme le plus récent."""
    return {account: _line(max(rows, key=lambda r: (r.ended, r.game)).player, rows)
            for account, rows in _grouped(results, lambda r: r.account).items() if account is not None}


def _pace(row) -> float:
    return row.total / max(1, len(row.history))


def _table(head: tuple[str, ...], rows: list[tuple], numbers: int) -> str:
    """Tableau dont les `numbers` dernières colonnes sont des nombres."""
    first = len(head) - numbers
    return ('<div class="referee-table"><table><thead><tr>' + "".join(
                f'<th scope="col"{" class=\"nombre\"" if i >= first else ""}>{escape(h)}</th>' for i, h in enumerate(head))
            + "</tr></thead><tbody>" + "".join(
                "<tr>" + "".join(f'<td{" class=\"nombre\"" if i >= first else ""}>{cell}</td>' for i, cell in enumerate(row)) + "</tr>"
                for row in rows) + "</tbody></table></div>")


def _lines(lines: list[Line], title: str) -> str:
    return _table((title, "Parties", "Victoires", "% de victoires", "Meilleure place", "Points en moyenne", "Meilleur total"), [
        (escape(line.name), line.games, line.wins, f"{line.rate} %", _rank(line.best_place), f"{line.average:.0f}", line.best)
        for line in lines], 6)


def history_body(home: str, games, results, account: Optional[str]) -> str:
    """Corps de la page, en onglets : parties terminées, statistiques par classe et par joueur, meilleurs résultats."""
    if not games:
        return "<section><p>Aucune partie n’est encore terminée. Les classements et les statistiques apparaîtront ici.</p></section>"
    label = {game.id: game.label for game, _ in games}
    kind = lambda game: ("tous Empereurs, essai" if game.cruel and game.forced else "tous Empereurs" if game.cruel else "privée" if game.private else "essai" if game.forced else "")
    listing = _table(("Partie", "Fin", "Joueurs", "Tours", "Vainqueur", "Classe", "Points"), [
        (f'<a href="{home}/historique?partie={game.id}">{escape(game.label)}</a>{f" · {kind(game)}" if kind(game) else ""}', _time(final[0].ended),
         sum(r.played for r in final), len(final[0].history),
         escape(" et ".join(r.player for r in final if r.position == 1)),
         escape(" et ".join(r.role.capitalize() for r in final if r.position == 1)), final[0].total)
        for game, final in games[:SHOWN]], 1)
    more = f'<p class="muted">Les {SHOWN} parties les plus récentes sont montrées.</p>' if len(games) > SHOWN else ""
    ended = ("terminees", "Parties terminées", f"<section><h2>Parties terminées</h2>{listing}{more}</section>")
    if not results:
        return tabs("historique", (ended,), "terminees") + banner("info", "Pas encore de statistiques", "Elles ne comptent que les parties standard publiques qui n’ont pas été lancées de force : aucune n’est encore terminée.")
    players = by_player(results)
    mine = [r for r in results if r.account == account] if account in players else []
    own = "" if not mine else (f"<section><h2>Mes statistiques</h2>{_lines([players[account]], 'Joueur')}"
                               + (_lines(by_role(mine), "Classe jouée") if len(mine) > 1 else "") + "</section>")
    ranked = sorted(players.values(), key=lambda line: (-line.wins, -line.average, line.name))
    everyone = (f"<section><h2>Par joueur</h2>{_lines(ranked[:50], 'Joueur')}"
                '<p class="muted">Un joueur est montré sous le pseudonyme de sa partie la plus récente'
                f'{", les 50 premiers seulement" if len(ranked) > 50 else ""}.</p></section>')

    def game_link(r):
        return f'<a href="{home}/historique?partie={r.game}">{escape(label.get(r.game, f"Partie n° {r.game}"))}</a>'

    totals = sorted(results, key=lambda r: (-r.total, r.game, r.player))[:TOP]
    pace = sorted(results, key=lambda r: (-_pace(r), r.game, r.player))[:TOP]
    wins = [line for line in ranked if line.wins][:TOP]
    best = "<section><h2>Les dix meilleurs</h2><h3>Plus grands totaux</h3>" + _table(
        ("Joueur", "Classe", "Partie", "Tours", "Points"),
        [(escape(r.player), r.role.capitalize(), game_link(r), len(r.history), r.total) for r in totals], 2)
    best += "<h3>Plus de points par tour</h3>" + _table(
        ("Joueur", "Classe", "Partie", "Points par tour"),
        [(escape(r.player), r.role.capitalize(), game_link(r), f"{_pace(r):.1f}") for r in pace], 1)
    if wins:
        best += "<h3>Plus de victoires</h3>" + _table(("Joueur", "Parties", "Victoires"), [
            (escape(line.name), line.games, line.wins) for line in wins], 2)
    return tabs("historique", (
        ended, ("moi", "Mes statistiques", own), ("classes", "Par classe", f"<section><h2>Par classe</h2>{_lines(by_role(results), 'Classe')}</section>"),
        ("joueurs", "Par joueur", everyone), ("dix", "Les dix meilleurs", best + "</section>")), "terminees") + banner(
        "info", "Périmètre des statistiques", "Elles comptent les parties publiques terminées, sauf les parties CRUEL et les essais lancés de force, et les places réellement jouées. "
        "Les totaux de parties de longueurs différentes ne se comparent pas directement.")


def game_facts(game, final) -> str:
    """Une partie terminée en une ligne."""
    return (f'Terminée le {_time(final[0].ended)} / {plural(len(final[0].history), "tour")} / {plural(sum(r.played for r in final), "joueur")}'
            f'{" / partie privée" if game.private else ""}')


def game_body(game, final) -> str:
    """Corps de la page d'une partie terminée : son classement, son vainqueur et les points tour après tour."""
    first = [r for r in final if r.position == 1]
    title = f"{escape(first[0].player)} remporte la partie" if len(first) == 1 else f"{escape(' et '.join(r.player for r in first))} gagnent ex æquo"
    return (f'<div class="deux large"><section><h2>Classement final</h2>{standings_table(final)}</section>'
            f'<section class="vainqueur"><div class="ciel-etoile">{planet("ambre")}</div><h2>{title}</h2><p class="muted">{escape(winners(final))}</p></section></div>'
            f'<section><h2>Points tour après tour</h2>{progress_table(final)}</section>')
