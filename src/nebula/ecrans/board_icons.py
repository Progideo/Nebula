"""Icônes au trait de l'écran de jeu (NBL-D414). Tracés locaux : la page ne charge rien, et la couleur vient de la feuille de style."""

from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, COMBAT_ACTIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS, POSTURES,
    PROTECTION_FIRES, ROBOT_ACTIONS, VESSEL_TRANSFERS, WORLD_BUILD_TYPES, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action,
)

_PATHS = {
    "population": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M2.5 20c0-4 3-6 6.5-6s6.5 2 6.5 6M16 4.6a3.3 3.3 0 0 1 0 6.2M18 14.4c2.2.8 3.5 2.7 3.5 5.6",
    "robot": "M6 9h12v10H6zM12 9V5M9.5 13v1M14.5 13v1M3 12v4M21 12v4M10 5h4",
    "industrie": "M3 20V10l6 4v-4l6 4V4h5v16zM7 17h1M12 17h1M16.5 17h.5",
    "mp": "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9",
    "mine": "M4 20L14 10M6 5.5c5-2.5 12.5 5 12.5 12.5M11.5 7.5l5 5",
    "bouclier": "M12 3l8 3v6c0 5-3.5 8-8 9.5C7.5 20 4 17 4 12V6z",
    "recherche": "M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 15h9",
    "vaisseau": "M12 2c3 3 4 7 4 11l4 6h-5l-1 3h-4l-1-3H4l4-6c0-4 1-8 4-11z",
    "transport": "M12 2l5 5v12H7V7zM7 12H3v7h4M17 12h4v7h-4M7 12h10",
    "aller": "M4 12h15M13 6l6 6-6 6",
    "charger": "M12 13V3M8 7l4-4 4 4M4 13v7h16v-7",
    "decharger": "M12 3v10M8 9l4 4 4-4M4 13v7h16v-7",
    "tir": "M12 5a7 7 0 1 0 0 14 7 7 0 0 0 0-14M12 2v5M12 17v5M2 12h5M17 12h5",
    "echange": "M4 8h14M14 4l4 4-4 4M20 16H6M10 12l-4 4 4 4",
    "drapeau": "M6 21V4M6 4h11l-2.5 4L17 12H6",
    "hausse": "M12 20V5M6 11l6-6 6 6",
    "oeil": "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
    "rapport": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "historique": "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M12 8v4.5l3 2",
    "crayon": "M4 20l1-4L16 5l3 3L8 19zM14 7l3 3",
    "envoyer": "M21 3L3 10.5l7 3 3 7zM10 13.5L21 3",
    "courriel": "M3 6h18v12H3zM3 7l9 7 9-7",
    "flotte": "M12 3l8.5 17L12 16l-8.5 4z",
    "fermer": "M6 6l12 12M18 6L6 18",
    "autres": "M4.5 12h1M11.5 12h1M18.5 12h1",
    "bombe": "M11 8a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M15 9l2.5-2.5M17.5 3v1.5M21 6.5h-1.5",
    "cadeau": "M4 11h16v9H4zM3 7h18v4H3zM12 7v13M12 7C7 7 7 3 9.5 3S12 7 12 7s0-4 2.5-4S17 7 12 7",
    "pillage": "M9 3h6l-2 4c4 2 6 5 6 9 0 3-2 5-7 5s-7-2-7-5c0-4 2-7 6-9z",
    "annuler": "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M6.5 6.5l11 11",
    "carte": "M3 6.5l6-3 6 3 6-3v14l-6 3-6-3-6 3zM9 3.5v14M15 6.5v14",
    "messages": "M4 4.5h16v12H10l-5 4v-4H4zM8 9h8M8 12.5h5",
    "outils": "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
    "menu": "M4 7h16M4 12h16M4 17h16",
    "chevron": "M6 9.5l6 6 6-6",
    "monter": "M6 14.5l6-6 6 6",
    "retour": "M20 12H5M11 6l-6 6 6 6",
    "plus": "M12 5v14M5 12h14",
    "moins": "M5 12h14",
    "suite": "M9.5 6l6 6-6 6",
    "coche": "M4.5 12.5l5 5 10-11",
    "alerte": "M12 3.5L22 20H2zM12 10v5M12 17.3v.2",
    "info": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 11v5.5M12 7.5v.3",
    "cadenas": "M5.5 11h13v9.5h-13zM8 11V8a4 4 0 0 1 8 0v3M12 14.5v2.5",
    "dossier": "M3 6h6.5l2 2.5H21V19H3z",
    "cible": "M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10M12 2v4M12 18v4M2 12h4M18 12h4",
    "cadre": "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
    "loupe": "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M15.5 15.5L21 21",
    "aide": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.1 1-1.1 1.8M12 16.5v.3",
    "compte": "M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4.5 20c.5-4 3.5-5.5 7.5-5.5s7 1.5 7.5 5.5",
    "reglages": "M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4",
    "trophee": "M8 4h8v6a4 4 0 0 1-8 0zM8 6H4c0 3 1.5 5 4 5M16 6h4c0 3-1.5 5-4 5M12 14v4M8 20h8",
    "tresor": "M7 4h10l4 6-9 11L3 10zM3 10h18M9 10l3 11 3-11",
}

_BY_ACTION = {
    **dict.fromkeys(WORLD_FIRE_ACTIONS | PROTECTION_FIRES | COMBAT_ACTIONS | frozenset(BATTERY_FIRES), "tir"),
    **dict.fromkeys(ALL_RESEARCH_ACTIONS, "recherche"), **dict.fromkeys(ROBOT_ACTIONS, "robot"),
    **dict.fromkeys(VESSEL_TRANSFERS, "echange"), **dict.fromkeys(WORLD_PROBES, "oeil"), **dict.fromkeys(POSTURES, "drapeau"),
    **dict.fromkeys(INDUSTRY_ACTIONS, "industrie"), **dict.fromkeys(WORLD_BUILD_TYPES, "bouclier"),
    **dict.fromkeys(FLEET_BUILD_TYPES, "vaisseau"),
    **dict.fromkeys((Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS), "population"),
    **dict.fromkeys((Action.LOAD_MP, Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS, Action.LOAD_ROBOTS), "charger"),
    **dict.fromkeys((Action.UNLOAD_MP, Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS,
                     Action.UNLOAD_ROBOTS, Action.UNLOAD_PC), "decharger"),
    **dict.fromkeys((Action.LOAD_TREASURE, Action.UNLOAD_TREASURE), "tresor"),
    **dict.fromkeys((Action.PROBE_VC, Action.SPY), "oeil"), **dict.fromkeys((Action.MOVE, Action.ROUTE), "flotte"),
    **dict.fromkeys((Action.GIFT_WORLD, Action.GIFT_FLEET), "cadeau"),
    **dict.fromkeys((Action.DROP_BOMB, Action.BUILD_BOMB), "bombe"),
    **dict.fromkeys((Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES), "annuler"),
    Action.EMIGRATE_ROBOTS: "robot", Action.ROBOT_ATTACK: "robot", Action.BUILD_VT: "transport",
    Action.RAISE_POPULATION_CAP: "hausse", Action.NAME_WORLD: "crayon", Action.PLUNDER_WORLD: "pillage", Action.MEVA: "mine",
}


def icon(name: str, more: str = "") -> str:
    """Décor seulement : le texte voisin, visible ou réservé aux lecteurs d'écran, dit la même chose."""
    return f'<svg class="icone{f" {more}" if more else ""}" viewBox="0 0 24 24" aria-hidden="true"><path d="{_PATHS[name]}"/></svg>'


def action_icon(action: Action) -> str:
    return icon(_BY_ACTION.get(action, "autres"))


def _globe() -> str:
    """Planète striée à deux anneaux, comme celle de l'accueil : les stries s'allongent et pâlissent vers le bas, l'anneau passe devant."""
    bands = []
    for rank in range(12):
        y = -16.5 + 3 * rank
        half = (20 ** 2 - y ** 2) ** .5 - .6
        bands.append(f'<path d="M{-half:.1f} {y:.1f}h{half * (.5 + rank * .125):.1f}" opacity="{1 - rank * .065:.2f}"/>')
    ring = lambda way, wide, high: f'<path class="anneau" d="M{-wide} 0A{wide} {high} 0 0 {way} {wide} 0"/>'
    return (f'<g transform="translate(34 34) rotate(-24)">{ring(1, 32, 9.5)}{ring(1, 29, 7.5)}<circle r="20"/><g class="bandes">{"".join(bands)}</g>'
            f'{ring(0, 32, 9.5)}{ring(0, 29, 7.5)}</g>')


_GLOBE = _globe()


def planet(kind: str) -> str:
    return f'<svg class="planete p-{kind}" viewBox="0 0 68 68" aria-hidden="true">{_GLOBE}</svg>'
