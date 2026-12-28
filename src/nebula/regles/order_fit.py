"""Ordres de production qui demandent trop : exécutés au maximum possible (NBL-D443).

Règle du moteur d'origine : dans l'ordre des étapes 2 à 7, puis de saisie, chaque ordre prend ce qui reste au monde ou à la
flotte (vaisseaux, UP, robots, populations). Sans reste, il est sans effet. Les étapes elles-mêmes ne changent pas : elles
reçoivent des quantités déjà ramenées au possible.
"""

from collections import Counter
from dataclasses import replace

from .industry_turn import industry_cost
from .orders import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, CATALOGUE, HIDDEN_BUDGET_REFUSAL, ROBOT_TRANSFORMS, WORLD_PROBES, Action,
)
from .research_turn import research_room

TOP_LEVEL = "technologie_au_maximum"
_WORLD_ORDERS = BUILD_ACTIONS | frozenset(ALL_RESEARCH_ACTIONS) | frozenset(WORLD_PROBES) | frozenset(ROBOT_TRANSFORMS) | {
    Action.SPY, Action.BUILD_ROBOTS, Action.RAISE_POPULATION_CAP, Action.EMIGRATE, Action.EMIGRATE_CONVERTS,
    Action.EMIGRATE_POPULATIONS, Action.EMIGRATE_ROBOTS, Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY}


def fit_orders(orders, worlds, fleets, players, converts, robotized, budgets, positions):
    """`(ordres ramenés au possible, {ordre: motif} de ceux qui n'ont plus rien à prendre)`.

    `worlds`, `fleets`, `players` : état du poids 1 ; `budgets` : UP de chaque monde. Un ordre sur un monde ou une flotte
    que l'auteur ne possède pas est rendu tel quel : le contrôle ordinaire le refuse ensuite."""
    up = dict(budgets)
    people = {ident: Counter({"r" if ident in robotized else "n": w.population}) for ident, w in worlds.items()}
    for ident, (_, count) in (converts or {}).items():
        people[ident]["c"], people[ident]["n"] = count, people[ident]["n"] - count
    protections = {(ident, ship): getattr(w, ship) for ident, w in worlds.items() for ship in ("vi", "vp")}
    ships = {ident: f.vc for ident, f in fleets.items()}
    progress = {}
    amounts, refused = {}, {}
    reinforced = set()  # Mondes qui construisent des robots : ils n'arrivent qu'au poids 5, trop tard pour servir ici.
    gone = set()  # Mondes dont tous les robots se sont transformés, neutres pour les ordres suivants (NBL-D486).

    def fit(o):
        """Quantité possible, puis retrait de ce qu'elle consomme ; zéro : l'ordre est sans effet."""
        action, here = o.action, o.subject
        if action is Action.PROBE_VC:
            taken, reason = min(1, ships[here]), "vc_insuffisants"
            ships[here] -= taken
        elif action in WORLD_PROBES:
            ship = WORLD_PROBES[action]
            taken, reason = min(1, protections[here, ship]), f"{ship}_insuffisants"
            protections[here, ship] -= taken
        elif action in ROBOT_TRANSFORMS:
            divisor = ROBOT_TRANSFORMS[action][1]
            taken, reason = min(o.amount, people[here]["r"]) // divisor * divisor, "robots_insuffisants"
            people[here]["r"] -= taken
            if action is Action.ROBOTS_TO_VI:
                protections[here, "vi"] += taken // divisor
        elif action is Action.CONVERT_VI_TO_INDUSTRY:
            cost = industry_cost(players[o.player].role, 1, conversion=True)
            taken, reason = min(o.amount, protections[here, "vi"] // cost), "vi_insuffisants"
            protections[here, "vi"] -= taken * cost
        elif action is Action.BUILD_INDUSTRY:
            cost = industry_cost(players[o.player].role, 1, conversion=False)
            taken, reason = min(o.amount, up[here] // cost), HIDDEN_BUDGET_REFUSAL
            up[here] -= taken * cost
        else:
            taken, reason = min(o.amount, up[here]), HIDDEN_BUDGET_REFUSAL
            if action in ALL_RESEARCH_ACTIONS:
                key = o.player, ALL_RESEARCH_ACTIONS[action]
                room = progress.get(key, research_room(players[o.player], key[1]))
                if room is not None:
                    if not room:
                        reason = TOP_LEVEL
                    taken = min(taken, room)
                    progress[key] = room - taken
            elif action in (Action.EMIGRATE, Action.EMIGRATE_CONVERTS, Action.EMIGRATE_ROBOTS):
                kind = {Action.EMIGRATE: "n", Action.EMIGRATE_CONVERTS: "c", Action.EMIGRATE_ROBOTS: "r"}[action]
                if people[here][kind] < taken:
                    taken = people[here][kind]
                    reason = "robots_insuffisants" if kind == "r" else "populations_insuffisantes"
                people[here][kind] -= taken
            elif action is Action.EMIGRATE_POPULATIONS:
                crowd = people[here]["n"] + people[here]["c"]
                if crowd < taken:
                    taken, reason = crowd, "populations_insuffisantes"
                converted = people[here]["c"] * taken // crowd if crowd else 0
                people[here]["c"] -= converted
                people[here]["n"] -= taken - converted
            elif action is Action.BUILD_ROBOTS and here in robotized:
                if taken:
                    reinforced.add(here)
            elif action is Action.BUILD_VI:
                protections[here, "vi"] += taken
            up[here] -= taken
        if not taken:
            refused[o.id] = reason
        elif o.amount is not None and taken != o.amount:
            amounts[o.id] = taken

    for o in sorted(orders, key=lambda o: (int(CATALOGUE[o.action].phase), positions[o.id])):
        if o.action is Action.PROBE_VC:
            if o.subject in fleets and fleets[o.subject].owner == o.player:
                fit(o)
        elif o.action in _WORLD_ORDERS and o.subject in worlds and worlds[o.subject].owner == o.player:
            if o.action in ROBOT_TRANSFORMS and o.subject not in robotized:
                continue
            if o.action is Action.ROBOTS_TO_INDUSTRY:
                # Le poids 6 le ramène aux robots présents après les arrivées et les combats du poids 5.
                amounts[o.id] = o.amount // 12 * 12
                if not amounts[o.id]:
                    refused[o.id] = "robots_insuffisants"
                continue
            if o.subject in gone and CATALOGUE[o.action].phase in ("3", "4"):
                refused[o.id] = "possession_requise"
                continue
            fit(o)
            if o.action in ROBOT_TRANSFORMS and not +people[o.subject] and o.subject not in reinforced:
                gone.add(o.subject)
    return tuple(replace(o, amount=amounts[o.id]) if o.id in amounts else o for o in orders if o.id not in refused), refused
