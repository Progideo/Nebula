"""Fiche d'un adversaire : tout ce que les comptes rendus du joueur disent de lui, et ses notes (NBL-D477)."""

from dataclasses import dataclass
from html import escape
from typing import Optional

from ._board_paths import world_order
from ._combat_turn import _ATTACK, _DEFENCE
from ._report_html import _trail, foreign_fleet_text
from .annexes import PlayerNote
from .knowledge import CONVERTED_DETAILS, ROBOT_DETAILS

# Ce qu'un joueur peut m'avoir accordé. Le jeu ne le publie pas : c'est lui qui le dit.
GRANTS = {"allie": "me traite en allié", "mp": "me laisse charger ses MP", "charge": "me laisse charger ses populations",
          "decharge": "me laisse décharger des populations", "pille": "me laisse piller ses mondes"}


@dataclass(frozen=True)
class Sighting:
    turn: int
    fleet: str
    world: str
    text: str


def followed(desk, name: str) -> tuple[Optional[int], tuple[Sighting, ...]]:
    """(premier tour de rencontre, dernière trace de chaque flotte), relus dans les comptes rendus déjà publiés."""
    met, seen = None, {}
    for turn in range(desk.view.turn, desk.first - 1, -1):
        report = desk.read(turn)
        if name in report.knowledge.encounters:
            met = turn
        for fleet in report.foreign_fleets:
            if fleet.owner == name:
                seen.setdefault(fleet.id, Sighting(turn, fleet.id, fleet.world, foreign_fleet_text(fleet) or "contenu inconnu"))
        for trail in report.trails:
            if trail.owner == name:
                seen.setdefault(trail.fleet, Sighting(turn, trail.fleet, trail.world, _trail(trail)))
    return met, tuple(sorted(seen.values(), key=lambda s: (-s.turn, world_order(s.fleet))))


def clues(desk, name: str) -> list[str]:
    """Ce que les mondes laissent deviner de sa classe."""
    if desk.cruel:
        return []
    details = [w.details for w in desk.view.worlds if w.details is not None]
    found = []
    if any(isinstance(d, CONVERTED_DETAILS) and d.faith == name for d in details):
        found.append("Des convertis suivent sa Foi : c’est un Missionnaire.")
    if any(isinstance(d, ROBOT_DETAILS) and d.owner == name for d in details):
        found.append("Un de ses mondes est peuplé de robots : sans doute un Robotron.")
    return found


def _levels(desk, name: str, note: PlayerNote) -> str:
    known = next((t for t in desk.report.known_military if t.player == name), None)
    rows = ""
    for label, exact, guess, table, meaning in (
            ("ATT", None if known is None else known.attack, note.attack, _ATTACK, "des VC touchent"),
            ("DEF", None if known is None else known.defence, note.defence, _DEFENCE, "des coups reçus portent")):
        value = exact if exact is not None else guess
        text = "inconnue" if value is None else f"{value}{'' if exact is not None else ' (votre estimation)'} · {table[value]} % {meaning}"
        rows += f"<dt>{label}</dt><dd>{text}</dd>"
    return f"<dl>{rows}</dl>"


def _worlds(desk, name: str) -> str:
    from ._sheets import on_map, origin  # Chargé ici : les fiches reçues lisent déjà les écrans.

    received = on_map(desk.view, desk.sheets) if desk.current else {}
    shown = [(w, None) for w in desk.view.worlds if w.id not in received] + [(s.world, s) for s in received.values()]
    rows = ""
    for world, sheet in sorted(shown, key=lambda pair: world_order(pair[0].id)):
        details = world.details
        if details is None or details.owner != name:
            continue
        cells = "".join(f"<td>{n}</td>" for n in (f"{details.population}/{details.cap}", details.industries, details.mp, details.vi, details.vp))
        source = f" <small>{escape(origin(sheet))}</small>" if sheet is not None else ""
        rows += (f'<tr><th scope="row"><a href="{desk.link(monde=world.id)}">{escape(world.id)}</a></th><td>T{world.seen_turn:02d}{source}</td>{cells}</tr>')
    if not rows:
        return "<p>Aucun monde connu.</p>"
    heads = "".join(f'<th scope="col">{h}</th>' for h in ("Monde", "Vu", "P", "I", "MP", "VI", "VP"))
    return f'<div class="tableau"><table><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table></div>'


def _fleets(desk, name: str, seen: tuple[Sighting, ...]) -> str:
    if not seen:
        return "<p>Aucune flotte vue.</p>"
    known = {w.id for w in desk.view.worlds}
    place = lambda ident: f'<a href="{desk.link(monde=ident)}">{escape(ident)}</a>' if ident in known else escape(ident)
    rows = "".join(f'<tr><th scope="row">{escape(s.fleet)}</th><td>T{s.turn:02d}</td><td>{place(s.world)}</td><td>{escape(s.text)}</td></tr>' for s in seen)
    heads = "".join(f'<th scope="col">{h}</th>' for h in ("Flotte", "Vue", "Monde", "Ce qu’on en sait"))
    return (f'<div class="tableau"><table><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="muted">Dernière trace de chaque flotte. Elle a pu bouger, changer de main ou disparaître depuis.</p>')


def grant_fields(desk, name: str) -> str:
    if desk.cruel:
        return ""
    held = desk.grants.get(name, frozenset())
    boxes = "".join(f'<label><input type="checkbox" name="accord_{key}" value="oui"{" checked" if key in held else ""}> {text}</label>'
                    for key, text in GRANTS.items())
    return f'<fieldset class="large accords"><legend>Ce joueur m’a dit qu’il</legend>{boxes}</fieldset>'


def rival_body(desk, name: str, note_form: str, tools: str) -> str:
    """`note_form` et `tools` viennent de l'écran « Joueurs », qui les montre aussi."""
    note = desk.player_notes.get(name, PlayerNote())
    met, seen = followed(desk, name)
    facts = [f"rencontré au tour {met:02d}" if met is not None else "pas encore rencontré"]
    if note.role is not None and not desk.cruel:
        facts.append(f"{note.role.capitalize()}, d’après vos notes")
    hints = "".join(f"<li>{escape(text)}</li>" for text in clues(desk, name))
    return (f'<p><a href="{desk.base}/joueurs">Tous les joueurs</a></p><p class="muted">{escape(" · ".join(facts))}</p>'
            f'<div class="draft-columns"><div><section><h2>Ses mondes connus</h2>{_worlds(desk, name)}</section>'
            f'<section><h2>Ses flottes vues</h2>{_fleets(desk, name, seen)}</section></div>'
            f'<div><section><h2>Sa force</h2>{_levels(desk, name, note)}{f"<h3>Indices sur sa classe</h3><ul>{hints}</ul>" if hints else ""}</section>'
            f'<section class="joueur"><h2>Mes notes</h2>{note_form}<p class="muted">Visibles de vous seul.</p>{tools}</section></div></div>')


def read_grants(form: dict[str, str]) -> Optional[str]:
    """Les cases cochées, en une petite marque ; rien si aucune ne l'est."""
    return ",".join(key for key in GRANTS if form.get(f"accord_{key}") == "oui") or None

