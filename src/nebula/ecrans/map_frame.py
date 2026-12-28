"""Le cadre de la carte : recherche, réglages, zoom et légende."""

from html import escape

from .board_icons import icon
from .board_map import MODES, RINGS, Scene, legend, render_map
from .page_frame import hidden, plural


def search_box(desk, index) -> str:
    options = "".join(f'<option value="{escape(text)}">' for text, _, _ in index)
    return (f'<form method="get" id="recherche" class="recherche" role="search" action="{desk.base}/carte">'
            f'{hidden("tour", desk.view.turn) if not desk.current else ""}'
            '<input type="search" name="cherche" list="connus" placeholder="Monde, flotte ou trésor" '
            f'aria-label="Chercher un monde, une flotte ou un trésor" required><datalist id="connus">'
            f'{options}</datalist><button aria-label="Aller" title="Chercher">{icon("loupe")}</button>'
            f'<kbd aria-hidden="true">/</kbd></form>')


_MODE_FACTS = {"general": "Propriétaires et flottes", "eco": "Production, population et matières",
               "mil": "Défenses, vaisseaux et risque",
               "explo": "Ancienneté et mises en valeur", "tresors": "Pièces et musées actifs"}


def _fold(key: str, title: str, picture: str, body: str, more: str = "") -> str:
    """Un menu de la carte : il s'ouvre par-dessus elle, sans script."""
    return (f'<details class="menu-carte {key}"><summary>{icon(picture)}{title}{icon("chevron", "chevron")}</summary>'
            f'<div>{body}</div></details>' + more)


def map_tools(*, past: bool, rings: bool = True, more: str = "") -> str:
    """Les réglages de la carte, rangés dans trois menus. `more` : commandes à ajouter aux options."""
    modes = "".join(f'<label><input type="radio" name="mode" id="mode-{key}"{" checked" if key == "general" else ""}>'
                    f'<span><strong>{text}</strong><small>{_MODE_FACTS[key]}</small></span></label>' for key,
                    text in MODES.items())
    current = "".join(f'<span class="mode m-{key}">{text}</span>' for key, text in MODES.items())
    choice = "".join(f'<option value="{n}">{plural(n, "déplacement")}</option>' for n in range(1, RINGS + 1))
    options = ('<label class="choix-passes"><input type="checkbox" id="voir-passes" checked> Afficher les trajets du '
               'tour passé</label>' if past else "") + more
    return (_fold("modes", current, "carte", f'<fieldset><legend>Affichage de la carte</legend>{modes}</fieldset>')
            + (_fold("portee", "Portée", "cible", '<label>Portée depuis le monde choisi <select id="couronnes">'
                                                  '<option value="0">Ne pas montrer</option>'
                     f'{choice}</select></label>') if rings else "")
            + (_fold("options", "Options", "reglages", options) if options else "")
            + f'<button type="button" class="avec-script tout-voir" data-tout hidden>{icon("cadre")}Tout voir</button>')


_ZOOM = '<span class="zoom avec-script" hidden>' + "".join(
    f'<button type="button" {what} aria-label="{name}" title="{name}">{icon(picture)}</button>' for what, name,
    picture in (
        ('data-zoom="1.25"', "Agrandir", "plus"), ('data-zoom="0.8"', "Réduire", "moins"),
        ("data-recentrer", "Recentrer", "cible"))) + "</span>"


def map_section(scene: Scene, href, tools: str, spot=None) -> str:
    """La carte et ses réglages. Sur un téléphone, la légende et les réglages rares se replient derrière deux cases à
    cocher."""
    more = "".join(f'<input type="checkbox" class="bascule" id="voir-{key}" aria-label="{text}">'
                   f'<label class="outil" for="voir-{key}" title="{text}">{icon(picture)}</label>' for key, text,
                   picture in (("reglages", "Réglages de la carte", "reglages"), ("legende", "Légende", "aide")))
    names = legend(scene.view, received=bool(scene.received), homes=bool(scene.homes),
                   supposed=any(note.home for note in scene.notes.values()))
    return (f'<section id="carte" aria-label="Carte"><div class="petits-outils">{more}</div><div id="reglages">'
            f'{tools}</div><div class="cadre-carte"><span class="reperes-bord" aria-hidden="true"></span>'
            f'<div id="dessin" class="map" role="region" aria-label="Zone de carte" tabindex="0">'
            f'{render_map(scene, href, spot)}</div>{_ZOOM}</div><div id="legende">{names}</div></section>')


# Sous 960 pixels, la fiche est une feuille en bas de l'écran : repliée, à mi-hauteur ou haute. Trois boutons radio,
# sans script.
SHEET = ('<input type="radio" name="feuille" class="bascule" id="feuille-basse" aria-label="Fiche repliée">'
         '<input type="radio" name="feuille" class="bascule" id="feuille-mi" aria-label="Carte et fiche" checked>'
         '<input type="radio" name="feuille" class="bascule" id="feuille-haute" aria-label="Fiche en grand">'
         f'<div class="poignee"><label for="feuille-basse" class="vers-basse">{icon("chevron")}Réduire</label>'
         f'<label for="feuille-mi" class="vers-mi">{icon("outils")}Carte et fiche</label>'
         f'<label for="feuille-haute" class="vers-haute">{icon("monter")}Agrandir la fiche</label></div>')
