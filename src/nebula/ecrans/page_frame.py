"""Cadre commun des écrans : en-tête à menus et onglets sans script (NBL-D492)."""

from html import escape
from urllib.parse import urlencode

from .board_icons import icon

LOGO = ('<svg class="logo" viewBox="0 0 40 32" aria-hidden="true"><circle cx="19" cy="17" r="9.2"/>'
        '<ellipse class="ombre" cx="19" cy="17" rx="17" ry="4.6" transform="rotate(-32 19 17)"/><ellipse cx="19" cy="17" rx="17" ry="4.6" transform="rotate(-32 19 17)"/>'
        '<path d="M26.5 1l1 3.2 2.7 1-2.7 1-1 3.2-1-3.2-2.7-1 2.7-1z"/></svg>')


def unread(count: int) -> str:
    """Pastille des messages non lus ; rien à zéro."""
    return f' <span class="non-lus">{count}<span class="cache"> non lu{"s" if count > 1 else ""}</span></span>' if count else ""


def top_bar(home: str, links, *, tools=(), more: str = "", right: str = "", strip: str = "", leave: str = "", alert: bool = False, name: str = "") -> str:
    """`links` et `tools` : (adresse, texte, icône, écran affiché). `tools` se range sous « Outils », `more` à leur suite, `strip` sous la barre ; `leave` ne se montre que dans le menu replié.
    `name` : le nom de la partie, à la place du logo sur un écran étroit.
    `alert` : le bouton « Menu » signale lui aussi des messages non lus.

    Sous 960 pixels, la navigation se replie derrière le bouton « Menu », une case à cocher : aucun script n'est nécessaire.
    """
    def link(href, text, picture, current):
        return f'<a href="{href}"{" aria-current=\"page\"" if current else ""}>{icon(picture)}{text}</a>'

    nav = "".join(link(*item) for item in links)
    if tools:
        here = any(item[3] for item in tools)
        nav += (f'<details class="menu-outils{" ici" if here else ""}"><summary>{icon("outils")}Outils{icon("chevron", "chevron")}</summary>'
                f'<div>{"".join(link(*item) for item in tools)}{more}</div></details>')
    return (f'<header id="entete"><div class="barre"><a class="marque" href="{home}" aria-label="Nebula">{LOGO}<span>Nebula</span></a>'
            f'<input type="checkbox" class="bascule" id="menu" aria-label="Menu"><label class="ouvrir-menu" for="menu" title="{"Menu, messages non lus" if alert else "Menu"}">{icon("menu")}{"<span class=\"point\"></span>" if alert else ""}</label>'
            f'{name}<nav aria-label="Écrans">{nav}{leave}</nav>{right}</div>{strip}</header>')


def sign_out(home: str, more: str = "") -> str:
    return f'<form class="sortir{more}" method="post" action="{home}/deconnexion"><button>Se déconnecter</button></form>'


_SIGNS = {"ok": "coche", "condition": "alerte", "blocking": "alerte", "projection": "recherche", "archive": "cadenas", "info": "info"}


def banner(tone: str, title: str, text: str = "", *, role: str = "") -> str:
    """Bandeau d'état. `title` et `text` sont déjà échappés. Tons : ceux de `_SIGNS` ; le titre dit toujours l'état, la couleur ne fait que l'appuyer."""
    return (f'<div class="avis {tone}"{f" role=\"{role}\"" if role else ""}>{icon(_SIGNS[tone])}<div><strong>{title}</strong>{f"<p>{text}</p>" if text else ""}</div></div>')


def chip(text: str, tone: str = "", picture: str = "") -> str:
    """Étiquette courte d'un état, d'un type ou d'un nombre. `text` est déjà échappé."""
    return f'<span class="etiquette{f" {tone}" if tone else ""}">{icon(picture) if picture else ""}{text}</span>'


def action_link(href: str, text: str, picture: str, style: str = "lien") -> str:
    """Lien d'action, avec son icône. `style` : `lien`, `bouton` ou `bouton principal`."""
    return f'<a class="{style}" href="{href}">{icon(picture)}{text}</a>'


def heading(title: str, *, lead: str = "", mark: str = "", actions: str = "", back: str = "", marks: str = "", titled: bool = True) -> str:
    """`marks` : une rangée d'étiquettes sous le titre. Haut d'un écran : retour éventuel, titre et étiquette, phrase d'introduction, actions à droite. Seul `title` est échappé ici.
    `titled` : faux quand le contenu porte lui-même le titre."""
    if not titled:
        return f'<p class="revenir">{back}</p>'
    return ((f'<p class="revenir">{back}</p>' if back else "") + f'<div class="titre-page"><div><h1>{escape(title)}{f" {mark}" if mark else ""}</h1>'
            f'{f"<p class=\"chapeau\">{lead}</p>" if lead else ""}{f"<div class=\"etiquettes\">{marks}</div>" if marks else ""}</div>{f"<div class=\"actions-page\">{actions}</div>" if actions else ""}</div>')


def tabs(name: str, items, active: str, *, side: bool = False) -> str:
    """Onglets d'un écran. `items` : (clé, titre, contenu), et au choix le nombre de non lus ; un contenu vide retire son onglet. Dix au plus, comme la feuille de style.
    `side` : la liste se place à gauche du contenu, comme un sommaire."""
    items = [item for item in items if item[2]]
    if active not in {item[0] for item in items}:
        active = items[0][0]
    marks = "".join(f'<input type="radio" name="{name}" id="{name}-{key}"{" checked" if key == active else ""}>'
                    f'<label for="{name}-{key}">{escape(title)}{unread(*new) if new else ""}</label>' for key, title, _, *new in items)
    folds = "".join(f'<div class="volet">{item[2]}</div>' for item in items)
    return f'<div class="onglets generaux{" lateraux" if side else ""}">{marks}{folds}</div>'


def hidden(name: str, value) -> str:
    """Un champ que le formulaire renvoie sans le montrer."""
    return f'<input type="hidden" name="{name}" value="{escape(str(value))}">'


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def url(route: str, **values) -> str:
    kept = {key: value for key, value in values.items() if value is not None}
    return escape(f"{route}?{urlencode(kept)}" if kept else route)
