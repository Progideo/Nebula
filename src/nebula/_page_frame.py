"""Cadre commun des écrans : en-tête à menus et onglets sans script (NBL-D492)."""

from html import escape

from ._board_icons import icon

LOGO = ('<svg class="logo" viewBox="0 0 40 32" aria-hidden="true"><circle cx="20" cy="16" r="9"/>'
        '<ellipse cx="20" cy="16" rx="17" ry="4.6" transform="rotate(-24 20 16)"/></svg>')


def unread(count: int) -> str:
    """Pastille des messages non lus ; rien à zéro."""
    return f' <span class="non-lus">{count}<span class="cache"> non lu{"s" if count > 1 else ""}</span></span>' if count else ""


def top_bar(home: str, links, *, tools=(), right: str = "", strip: str = "", leave: str = "", alert: bool = False) -> str:
    """`links` et `tools` : (adresse, texte, icône, écran affiché). `tools` se range sous « Outils », `strip` sous la barre ; `leave` ne se montre que dans le menu replié.
    `alert` : le bouton « Menu » signale lui aussi des messages non lus.

    Sous 960 pixels, la navigation se replie derrière le bouton « Menu », une case à cocher : aucun script n'est nécessaire.
    """
    def link(href, text, picture, current):
        return f'<a href="{href}"{" aria-current=\"page\"" if current else ""}>{icon(picture)}{text}</a>'

    nav = "".join(link(*item) for item in links)
    if tools:
        here = any(item[3] for item in tools)
        nav += (f'<details class="menu-outils{" ici" if here else ""}"><summary>{icon("outils")}Outils{icon("chevron", "chevron")}</summary>'
                f'<div>{"".join(link(*item) for item in tools)}</div></details>')
    return (f'<header id="entete"><div class="barre"><a class="marque" href="{home}" aria-label="Nebula">{LOGO}<span>Nebula</span></a>'
            f'<input type="checkbox" class="bascule" id="menu" aria-label="Menu"><label class="ouvrir-menu" for="menu" title="{"Menu, messages non lus" if alert else "Menu"}">{icon("menu")}{"<span class=\"point\"></span>" if alert else ""}</label>'
            f'<nav aria-label="Écrans">{nav}{leave}</nav>{right}</div>{strip}</header>')


def sign_out(home: str, more: str = "") -> str:
    return f'<form class="sortir{more}" method="post" action="{home}/deconnexion"><button class="discret">Se déconnecter</button></form>'


def tabs(name: str, items, active: str) -> str:
    """Onglets d'un écran. `items` : (clé, titre, contenu), et au choix le nombre de non lus ; un contenu vide retire son onglet. Six au plus, comme la feuille de style."""
    items = [item for item in items if item[2]]
    if active not in {item[0] for item in items}:
        active = items[0][0]
    marks = "".join(f'<input type="radio" name="{name}" id="{name}-{key}"{" checked" if key == active else ""}>'
                    f'<label for="{name}-{key}">{escape(title)}{unread(*new) if new else ""}</label>' for key, title, _, *new in items)
    return f'<div class="onglets generaux">{marks}{"".join(f"<div class=\"volet\">{item[2]}</div>" for item in items)}</div>'
