"""Les règles complètes et l'histoire du jeu (NBL-D518).

Les textes sont dans `textes/`, en HTML simple. Deux sortes de repères y sont remplacées ici, pour que les chiffres
et les ordres viennent toujours du moteur :

- `<!--tableau recherche-->` : un tableau de `_TABLES` ;
- `<!--ordres EMIGRATE BUILD_VC-->` : les deux façons de saisir ces ordres, au formulaire et en texte.

Le sommaire se lit dans les titres : un `h2` ou un `h3` qui porte un `id` y figure. Les adresses internes sont
relatives, car les mêmes pages se lisent avant la connexion, dans le hall et dans une partie.
"""

from dataclasses import dataclass
from functools import cached_property
from html import escape
from pathlib import Path
from re import compile as pattern

from nebula.partie.order_families import DIPLOMATIC_ORDERS, TREASURE_ORDERS
from nebula.partie.order_text import SPY_LETTERS
from nebula.regles.combat_turn import _ATTACK, _DEFENCE
from nebula.regles.espionage import CATEGORIES, ERRORS, LABELS
from nebula.regles.industry import CLASS_ROLES, industrial_plan
from nebula.regles.orders import CATALOGUE, MOVEMENTS, Action
from nebula.regles.research import Technology, standard_terms
from nebula.regles.treasure_scores import (
    FAMILY_MAX_SIZE, FAMILY_MIN_SIZE, FAVOURITES, SpecialTreasure, family_points, ordinary_treasure_points,
    special_treasure_points,
)
from nebula.regles.world_phase import pirate_plunder_points
from .fleet_panels import on_fleet
from .help import CLASSES
from .legacy_html import ORDER_NAMES
from .page_frame import action_link
from .world_panel import tile_of

_TEXTS = Path(__file__).parent / "textes"
_MARK = pattern(r"<!--(tableau|ordres) ([^>]+?)-->")
_TITLE = pattern(r'<h([23]) id="([^"]+)">(.+?)</h\1>')
_LEVELS = range(1, 13)  # Aucune classe ne dépasse le niveau 12 en ATT ni en DEF.
_OTHER_CLASS = "robotron"  # Une classe sans tarif ni trésor particulier, pour les colonnes « autres classes ».
_SPECIAL_NAMES = {
    SpecialTreasure.SMALL_DIAMOND: "Petit diamant", SpecialTreasure.LARGE_DIAMOND: "Grand diamant",
    SpecialTreasure.HUGE_DIAMOND: "Très grand diamant", SpecialTreasure.GIANT_DIAMOND: "Diamant gigantesque",
    SpecialTreasure.SMALL_EATER: "Petit mangeur de points", SpecialTreasure.LARGE_EATER: "Grand mangeur de points",
    SpecialTreasure.HUGE_EATER: "Très grand mangeur de points",
    SpecialTreasure.GIANT_EATER: "Mangeur de points gigantesque",
    SpecialTreasure.TOME: "Tome magique (il y en a 9)", SpecialTreasure.THING: "La Chose",
}


def _table(heads, rows, style: str = "") -> str:
    """La première case de chaque ligne en est le titre. Les cases sont déjà échappées."""
    head = "".join(f'<th scope="col">{text}</th>' for text in heads)
    body = "".join(f'<tr><th scope="row">{first}</th>{"".join(f"<td>{cell}</td>" for cell in cells)}</tr>'
                   for first, *cells in rows)
    return (f'<div class="tableau{f" {style}" if style else ""}"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def _signed(points: int) -> str:
    return f"+{points}" if points > 0 else f"−{-points}" if points else "0"


def _research() -> str:
    def cell(role, technology):
        terms = standard_terms(role, technology)
        return f'{terms.cost}{"" if terms.maximum is None else f" (max. {terms.maximum})"}'

    starts = " ; ".join(f"{t.value} {standard_terms(_OTHER_CLASS, t).initial}" for t in Technology)
    return (_table(("UP par niveau", *(t.value for t in Technology)),
                   ((role.capitalize(), *(cell(role, t) for t in Technology)) for role in CLASSES))
            + f"<p>Niveaux de départ : {starts}. Entre parenthèses, le niveau le plus haut ; CAR et ALI n’en ont pas."
              "</p>")


def _combat() -> str:
    return _table(("Niveau", *_LEVELS), (("ATT", *(_ATTACK[n] for n in _LEVELS)),
                                         ("DEF", *(_DEFENCE[n] for n in _LEVELS))))


def _favourites() -> str:
    return _table(("Classe", "Nom", "Adjectif", "Le plus recherché"),
                  ((role.capitalize(), *FAVOURITES[role], CLASSES[role][2]) for role in CLASSES))


def _treasures() -> str:
    noun, adjective = FAVOURITES[_OTHER_CLASS]
    old_noun, old_adjective = FAVOURITES["antiquaire"]
    kinds = (("Le plus recherché", (noun, adjective), (old_noun, old_adjective)),
             ("Recherché : l’un des deux", (noun, "ultime"), (old_noun, "ultime")),
             ("Autre", ("bague", "ultime"), ("bague", "ultime")))
    rows = [(name, _signed(ordinary_treasure_points(_OTHER_CLASS, *other)),
             _signed(ordinary_treasure_points("antiquaire", *antique))) for name, other, antique in kinds]
    rows += [(name, _signed(special_treasure_points(_OTHER_CLASS, kind)),
              _signed(special_treasure_points("antiquaire", kind))) for kind, name in _SPECIAL_NAMES.items()]
    return _table(("Trésor", "Toute classe", "Antiquaire"), rows)


def _families() -> str:
    sizes = range(FAMILY_MIN_SIZE, FAMILY_MAX_SIZE + 1)
    points = {n: family_points(n, same_adjective=True) for n in sizes}
    return _table(("Trésors", *sizes), (("Par tour", *(points[n].per_turn for n in sizes)),
                                        ("À la fin", *(points[n].end_bonus for n in sizes))))


def _plunders() -> str:
    # Hors du Pirate, le pillage coûte la moitié de ce qu'il lui rapporte (NBL-D459).
    ranks = range(1, 6)
    return _table(("Pillage du monde", "1er", "2e", "3e", "4e", "5e et suivants"),
                  (("Pirate", *(_signed(pirate_plunder_points(n)) for n in ranks)),
                   ("Autre classe", *(_signed(-(pirate_plunder_points(n) // 2)) for n in ranks))))


def _industries() -> str:
    plans = ((role, industrial_plan(role, built=1, converted=1)) for role in sorted(CLASS_ROLES))
    return _table(("Une industrie", "Construite", "Faite de VI"),
                  ((role.capitalize(), f"{plan.up} UP", f"{plan.vi} VI") for role, plan in plans))


def _spies() -> str:
    count = len(ERRORS)
    return _table(("Espions", *range(1, count), f"{count} ou plus"),
                  (("Erreur au plus", *(f"{error} %" for error in ERRORS)),))


def _subjects() -> str:
    codes = {number: letters for letters, number in SPY_LETTERS.items()}
    return _table(("Sujet", "Code", "Numéro"),
                  ((LABELS[column], f"<code>{codes[number]}</code>", f"<code>{number}</code>")
                   for number, column in CATEGORIES.items()))


def _form_place(action: Action) -> str:
    """Où le formulaire de cet ordre se trouve."""
    if action in DIPLOMATIC_ORDERS or action is Action.DECLARE_JIHAD:
        return "Joueurs, « Déclarations et cadeaux »"
    if action is Action.SUPPRESS_AMBUSHES:
        return "Joueurs, « Ordres généraux »"
    if action in MOVEMENTS:
        return "La flotte, « Déplacer »"
    if action in TREASURE_ORDERS:
        return "Le monde, « Trésors »"
    return "La flotte en orbite" if on_fleet(action) else f"Le monde, « {tile_of(action)} »"


def _order_rows(actions):
    for action in actions:
        yield (escape(ORDER_NAMES[action]), escape(_form_place(action)),
               f"<code>{escape(CATALOGUE[action].historical)}</code>")


def _orders(names: str) -> str:
    return _table(("Ordre", "Formulaire", "Texte"), _order_rows(Action[name] for name in names.split()), "saisies")


def _all_orders() -> str:
    phases = sorted({rule.phase for rule in CATALOGUE.values()}, key=int)
    rows = []
    for phase in phases:
        actions = [action for action, rule in CATALOGUE.items() if rule.phase == phase]
        rows += [(f'{name}{" (exclusif)" if CATALOGUE[action].exclusive else ""}', phase, place, text)
                 for action, (name, place, text) in zip(actions, _order_rows(actions))]
    return _table(("Ordre", "Phase", "Formulaire", "Texte"), rows, "saisies")


_TABLES = {
    "recherche": _research, "combat": _combat, "favoris": _favourites, "tresors": _treasures, "familles": _families,
    "pillages": _plunders, "industries": _industries, "espions": _spies, "sujets": _subjects, "ordres": _all_orders,
}


def _filled(text: str) -> str:
    return _MARK.sub(lambda mark: _TABLES[mark[2]]() if mark[1] == "tableau" else _orders(mark[2]), text)


def _contents(text: str) -> str:
    """Le sommaire : un titre de chapitre, puis ses sections."""
    links = "".join(f'<li class="niveau-{level}"><a href="#{ident}">{title}</a></li>'
                    for level, ident, title in _TITLE.findall(text))
    return f'<nav class="sommaire" aria-label="Sommaire"><ul>{links}</ul></nav>'


def _long_page(files) -> str:
    text = _filled("".join(path.read_text("utf-8") for path in files))
    return f'<div class="long-texte">{_contents(text)}<article class="aide">{text}</article></div>'


@dataclass(frozen=True)
class Reading:
    """Une longue page à lire : son titre, sa phrase d'introduction et les textes qui la composent."""

    title: str
    lead: str
    files: str

    @cached_property
    def body(self) -> str:
        return _long_page(sorted(_TEXTS.glob(self.files)))

    @property
    def head(self) -> dict[str, str]:
        """Le haut de l'écran, pour `page_frame.heading`."""
        return {"lead": self.lead, "back": action_link("aide", "Règles simplifiées", "retour")}


READINGS = {
    "/regles": Reading("Règles complètes", "Le règlement en entier, avec les deux façons de donner chaque ordre.",
                       "regles-*.html"),
    "/histoire": Reading("Histoire du jeu", "De Starweb à ce site, et les personnes qui ont fait Nebula.",
                         "histoire.html"),
}


def reading_links() -> str:
    """Les liens de l'aide, qui sert de règles simplifiées, vers les longues pages."""
    icons = {"/regles": "rapport", "/histoire": "historique"}
    return "".join(action_link(path[1:], page.title, icons[path], "bouton") for path, page in READINGS.items())
