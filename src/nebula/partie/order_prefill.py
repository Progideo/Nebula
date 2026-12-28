"""Le texte de départ d'une saisie d'ordres : le rapport du joueur en commentaires, monde par monde, et les ordres à
compléter, comme Nebutil les prépare (NBL-D505).

Tout vient du rapport publié à ce joueur. Une proposition reste sans effet tant qu'elle n'est pas complétée : elle
commence par « ? », ou il lui manque un nombre.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Mapping, Optional

from nebula.regles.treasure_inventory import TreasureLocation
from .known_fleets import DetailedFleet, OwnFleet, carries_bomb, published_cargo
from .known_worlds import (
    CONVERTED_DETAILS, BlackHoleIntel, BombedWorldIntel, MevaWorldDetails, active_industries, robotized,
)
from .order_sections import GENERAL, heading
from .publication import PublishedReport

_FRAME = "#" * 50


@dataclass(frozen=True)
class PrefillFacts:
    """Ce que le rapport du tour ne dit pas, et que le joueur sait par ailleurs."""

    number: int  # Tour auquel les ordres s'appliquent.
    car: int = 1
    start: Optional[str] = None  # Son monde de départ.
    origins: Mapping[str, str] = None  # Par flotte qui vient d'arriver, le monde d'où elle vient.
    names: tuple[str, ...] = ()  # Joueurs qu'il peut nommer dans un ordre, chacun précédé de son numéro.
    game: str = ""  # Nom actuel de la partie ; sans lui, celui du départ.


def prefill(report: PublishedReport, facts: PrefillFacts) -> str:
    view = report.knowledge
    fleets, pieces = defaultdict(list), defaultdict(list)
    for fleet in sorted((*view.own_fleets, *report.foreign_fleets), key=lambda f: _rank(f.id)):
        fleets[fleet.world].append(fleet)
    for piece in getattr(report, "own_treasures", ()):
        pieces[piece.location, piece.holder].append(piece)
    own = {fleet.world for fleet in view.own_fleets}
    lines = [_FRAME, f'# Ordres de "{view.player}" pour le tour {facts.number}', f"# {facts.game or view.game}", _FRAME]
    for world in sorted(view.worlds, key=lambda w: _rank(w.id)):
        if world.seen_turn != view.turn and world.id not in own:
            continue
        lines += ["", "", "", heading(world.id), *_described(view, world, fleets[world.id], pieces, facts), ""]
        lines += _proposed(view, world, fleets[world.id], facts.car)
        lines += _forces(view, world, fleets[world.id])
    lines += ["", "", "", heading(GENERAL)]
    if facts.names:
        lines.append(f"; Joueurs que vous pouvez nommer : {', '.join(facts.names)}")
    return "\n".join([*lines, ""])


def _rank(ident: str) -> tuple:
    return (0, int(ident), ident) if ident.isascii() and ident.isdigit() else (1, 0, ident)


# ------------------------------------------------------------------------------------- le rapport en commentaires


def _described(view, world, fleets, pieces, facts) -> list[str]:
    name = getattr(world, "name", None)
    lines = [f'; "{name}"'] if name else []
    lines.append(f"; {_world_line(world, facts.start)}")
    lines += [f";         T_{piece.id}  <{piece.label}>" for piece in pieces[TreasureLocation.WORLD, world.id]]
    for fleet in fleets:
        lines.append(f"; {_fleet_line(view, fleet, facts.origins or {})}".rstrip())
        lines += [f";         T_{piece.id}  <{piece.label}>" for piece in pieces[TreasureLocation.FLEET, fleet.id]]
    return lines


def _world_line(world, start: Optional[str]) -> str:
    mark = ("d" if world.id == start else "") + ("#" if isinstance(world, BombedWorldIntel) else "_")
    parts = [f"M{mark}{world.id}".ljust(6)]
    if isinstance(world, BlackHoleIntel):
        parts.append("*** Trou noir ***")
    else:
        parts.append(f"({','.join(sorted(world.links, key=_rank))})")
    details = world.details
    if details is not None:
        if details.owner is not None:
            parts.append(f'"{details.owner}"')
        parts += _strengths(world, details)
    if world.coordinates is not None:
        parts.append(f"[{world.coordinates[0]},{world.coordinates[1]}]")
    return " ".join(parts)


def _strengths(world, details) -> list[str]:
    """Industries, populations, réserves : « [I=3/4]=2 P=39(57) MP=5(+3) », 3 industries actives sur 4."""
    found, active = [], active_industries(world)
    if details.industries or details.vi:
        short = active is not None and active < details.industries
        text = f"I={active}/{details.industries}" if short else f"I={details.industries}"
        found.append(f"[{text}]={details.vi}" if details.vi else text)
    text = f"P={details.population}{'R' if robotized(details) else ''}({details.cap})"
    if isinstance(details, CONVERTED_DETAILS):
        text += f"/{details.converts}C" + (f':"{details.faith}"' if details.faith != details.owner else "")
    found.append(f"[{text}]={details.vp}" if details.vp else text)
    if details.mp or details.mining_capacity:
        found.append(f"MP={details.mp or ''}" + (f"(+{details.mining_capacity})" if details.mining_capacity else ""))
    if getattr(world, "plunder_count", 0):
        found.append(f"Pi={world.plunder_count}" + (f"/{world.plunder_countdown}" if world.plunder_countdown else ""))
    if isinstance(details, MevaWorldDetails) and details.meva_count:
        found.append(f"E={details.meva_count}/8")
    return found


def _fleet_line(view, fleet, origins: Mapping[str, str]) -> str:
    """« F_45 "Cythère" [2,7N]=1+3T du M_376 ». Les parenthèses disent une flotte en paix."""
    owner = view.player if isinstance(fleet, OwnFleet) else fleet.owner
    named = "" if owner is None else f'"{owner}"'
    text = f"       F{'#' if carries_bomb(fleet) else '_'}{fleet.id}".ljust(14)
    text += f"({named})" if getattr(fleet, "peaceful", False) else named
    cargo = "?"
    if isinstance(fleet, OwnFleet):
        cargo = ",".join(f"{count}{kind}" for count, kind in zip(published_cargo(fleet), ("", "N", "C", "R")) if count)
    if isinstance(fleet, (OwnFleet, DetailedFleet)):
        ships = "+".join(filter(None, (str(fleet.vc) if fleet.vc else "", f"{fleet.vt}T" if fleet.vt else "")))
    else:
        ships = f"{fleet.total}?" if fleet.total else ""
    text += f" [{cargo}]={ships}" if ships else ""
    return text + (f" du M_{origins[fleet.id]}" if fleet.id in origins else "")


# ------------------------------------------------------------------------------------------ les ordres à compléter


def _proposed(view, world, fleets, car: int) -> list[str]:
    details = world.details if world.seen_turn == view.turn else None
    owned = details is not None and details.owner == view.player
    ready = min(details.industries, details.population, details.mp) if owned else 0  # Industries qui peuvent produire.
    lines = [f"M_{world.id} C {ready} "] if ready else []
    for fleet in fleets:
        if not isinstance(fleet, OwnFleet):
            continue
        mp, *people = published_cargo(fleet)
        if mp and details is not None and details.industries:
            lines.append(f"?F_{fleet.id} D MP")
        lines += [f"?F_{fleet.id} D {kind}" for count, kind in zip(people, "NCR") if count]
        if not fleet.vc + fleet.vt:
            lines.append(f"F_ T x VC F_{fleet.id}")
        elif (owned and details.mining_capacity >= details.industries and details.mp > ready
              and fleet.vc + fleet.vt * car > mp + sum(people)):  # Il reste des MP que ce monde n'emploie pas.
            lines.append(f"?F_{fleet.id} C MP")
        lines.append(f"F_{fleet.id} -> ")
    return lines


def _forces(view, world, fleets) -> list[str]:
    """Qui est là, et avec combien de vaisseaux ; les protections comptent pour le propriétaire du monde."""
    warships, merchants, count = Counter(), Counter(), Counter()
    for fleet in fleets:
        owner = view.player if isinstance(fleet, OwnFleet) else fleet.owner
        count[owner] += 1
        warships[owner] += fleet.vc if hasattr(fleet, "vc") else fleet.total
        merchants[owner] += getattr(fleet, "vt", 0)
    if world.details is not None and world.details.vi + world.details.vp:
        warships[world.details.owner] += world.details.vi + world.details.vp
    lines = []
    present = set(count) | set(warships)
    for owner in sorted(present, key=lambda name: (name is not None, name != view.player, name or "")):
        ships = " + ".join(filter(None, (f"{merchants[owner]} VT" if merchants[owner] else "",
                                         f"{warships[owner]} VC" if warships[owner] else ""))) or "0"
        flown = f" ({count[owner]} flotte{'s' if count[owner] > 1 else ''})" if count[owner] else ""
        lines.append(f"# {(owner or 'neutre'):<30} : {ships}{flown}")
    return ["", *lines] if lines else []
