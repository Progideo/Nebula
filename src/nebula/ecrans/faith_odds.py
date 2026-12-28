"""Chances de conversion d'un monde en un tour, par le calcul même de la résolution (NBL-D475)."""

from fractions import Fraction
from html import escape
from itertools import product
from typing import Optional

from nebula.partie.known_fleets import OwnPosturedFleet
from nebula.partie.known_worlds import CONVERTED_DETAILS, ROBOT_DETAILS
from nebula.regles.conversion import faith_probabilities, standing_faiths
from .board_icons import icon
from .page_frame import url

# (champ, libellé, minimum, maximum, valeur de départ)
FIELDS = (("population", "Population du monde", 1, 9999, 20), ("convertis", "Convertis de la Foi A", 0, 9999, 0),
          ("vc", "VC en guerre de la Foi A", 0, 99999, 0), ("convertis_b", "Convertis de la Foi B", 0, 9999, 0),
          ("vc_b", "VC en guerre de la Foi B", 0, 99999, 0))


def outcomes(population: int, sides: tuple[tuple[int, int], ...]) -> dict[tuple[Optional[int], int], Fraction]:
    """Probabilité de chaque fin de tour (rang de la Foi, convertis). `sides` : convertis présents et VC de chaque Foi."""
    choices = []
    for converts, ships in sides:
        whole, rest = divmod(converts + ships, 4)
        odds = Fraction(rest, 4)
        choices.append([(converts + whole + extra, p) for extra, p in ((0, 1 - odds), (1, odds)) if p])
    found: dict[tuple[Optional[int], int], Fraction] = {}
    for case in product(*choices):
        weight = Fraction(1)
        for _, p in case:
            weight *= p
        potential = {str(rank): value for rank, (value, _) in enumerate(case)}
        for name, p in faith_probabilities(standing_faiths(potential)) or ((None, Fraction(1)),):
            end = (None, 0) if name is None else (int(name), min(population, potential[name]))
            found[end] = found.get(end, Fraction(0)) + weight * p
    return found


def needed(population: int, converts: int) -> tuple[int, int]:
    """VC en guerre pour convertir tout le monde sans rival : pour avoir une chance, puis à coup sûr."""
    sure = max(0, 4 * (population - converts) - converts)
    return max(0, sure - 3), sure


def percent(chance: Fraction) -> str:
    if 0 < chance < Fraction(1, 100):
        return "moins de 1 %"
    if Fraction(99, 100) < chance < 1:
        return "plus de 99 %"
    return f"{round(chance * 100)} %"


def _span(values) -> str:
    low, high = min(values), max(values)
    return str(low) if low == high else f"{low} à {high}"


def result(values: dict[str, int]) -> str:
    population = values["population"]
    if values["convertis"] + values["convertis_b"] > population:
        return '<p class="avis blocking">Il y a plus de convertis que d’habitants.</p>'
    sides = ((values["convertis"], values["vc"]), (values["convertis_b"], values["vc_b"]))
    duel, found = any(sides[1]), outcomes(population, sides)
    rows = ""
    for rank, letter in enumerate("AB" if duel else "A"):
        ends = {count: p for (side, count), p in found.items() if side == rank}
        whole = ends.get(population, Fraction(0))
        rows += (f'<tr><th scope="row">Foi {letter}</th>' + (f"<td>{percent(sum(ends.values(), Fraction(0)))}</td>" if duel else "")
                 + f'<td>{_span(ends) if ends else "aucun"}</td><td><strong>{percent(whole)}</strong></td></tr>')
    heads = "".join(f'<th scope="col">{text}</th>' for text in (
        "", *(("Garde le monde à sa Foi",) if duel else ()), "Convertis à la fin du tour" + (" si elle l’emporte" if duel else ""),
        "Convertit toute la population"))
    advice = ""
    if not duel:
        some, sure = needed(population, values["convertis"])
        advice = ("<p>Les convertis déjà présents suffisent à convertir le reste ce tour-ci.</p>" if not sure else
                  f"<p>Pour tout convertir en un tour : {sure} VC en guerre à coup sûr"
                  + ("" if some == sure else f", une chance dès {some}" if some else ", mais c’est déjà possible sans aucun") + ".</p>")
    return f'<div class="tableau"><table><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table></div>{advice}'


def section(base: str, values: dict[str, int], asked: bool) -> str:
    field = lambda name, label, low, high: (f'<label>{label} <input type="number" name="{name}" min="{low}" max="{high}" '
                                            f'value="{values[name]}" required></label>')
    fields = [field(*row[:4]) for row in FIELDS]
    return ('<div id="conversion"><p>Quatre unités font un converti : les convertis déjà présents, les VC des flottes en '
            'guerre du Missionnaire et, sur son propre monde, les VP. Le reste de la division donne une chance de plus. Un monde dont toute la population est convertie passe à sa Foi. Les robots ne se convertissent pas.</p>'
            f'<form method="get" class="simulateur" action="{base}/simulateur#conversion"><input type="hidden" name="calcul" value="conversion">'
            f'<div class="deux moitie"><section class="camp-a"><h2>{icon("population")}Monde et Foi A</h2><div class="champs trois">{"".join(fields[:3])}</div></section>'
            f'<section class="camp-b"><h2>{icon("population")}Foi rivale, s’il y en a une</h2><div class="champs trois">{"".join(fields[3:])}</div></section></div>'
            f'<div class="lancer"><button class="principal">{icon("recherche")}Calculer</button></div></form>{result(values) if asked else ""}</div>')


def link_values(desk, world) -> Optional[dict[str, int]]:
    """Le calcul prérempli d'un monde, quand une Foi le concerne : la mienne, ou celle de ses convertis."""
    details, me = world.details, desk.view.player
    if details is None or not details.population or isinstance(details, ROBOT_DETAILS):
        return None
    faith, converts = (details.faith, details.converts) if isinstance(details, CONVERTED_DETAILS) else (None, 0)
    mine = desk.role == "missionnaire"
    if not mine and faith is None:
        return None
    ours = sum(f.vc for f in desk.view.own_fleets if f.world == world.id and not (isinstance(f, OwnPosturedFleet) and f.peaceful)) if mine else 0
    ours += details.vp if mine and details.owner == me else 0
    values = dict(population=details.population)
    rival = faith if faith != me else None
    theirs = 0
    if rival is not None:
        theirs = sum(getattr(f, "vc", 0) for f in desk.report.foreign_fleets if f.world == world.id and f.owner == rival)
        theirs += details.vp if details.owner == rival else 0
    if not mine:
        return values | dict(convertis=converts, vc=theirs)
    return values | (dict(convertis=converts, vc=ours) if rival is None else dict(vc=ours, convertis_b=converts, vc_b=theirs))


def world_link(desk, world) -> str:
    values = link_values(desk, world)
    if values is None:
        return ""
    mine = desk.role == "missionnaire"
    first = "la vôtre" if mine else f"celle de {escape(world.details.faith)}"
    second = f", la Foi B celle de {escape(world.details.faith)}" if mine and "convertis_b" in values else ""
    return f'<p class="muted">Dans ce calcul, la Foi A est {first}{second}.</p><p><a class="bouton" href="{url(f"{desk.base}/simulateur", calcul="conversion", **values)}#conversion">Chances de conversion</a></p>'
