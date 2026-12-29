"""Décrire un choix par des nombres nommés, entre −2 et 2 environ, pour que les réglages appris puissent le noter.

Un trait absent vaut zéro. Changer un trait, ou son échelle, demande de refaire l’entraînement
(`outils/entrainement_ia.py`).
"""

from collections import Counter
from math import log2

from nebula.regles.orders import Action, Order, is_cruel
from nebula.regles.state import Fleet, World
from .situation import Situation, fleet_cargo, production_units
from .world_choices import Choice

Traits = dict[str, float]
_WORLD_SPENDING = {
    Action.BUILD_VI: "construit_vi", Action.RESEARCH_DEP: "cherche_dep", Action.RESEARCH_ATT: "cherche_att",
    Action.RESEARCH_DEF: "cherche_def", Action.RESEARCH_CAR: "cherche_car", Action.BUILD_VT: "construit_vt",
    Action.BUILD_VC: "construit_vc", Action.BUILD_INDUSTRY: "construit_industries",
    Action.RAISE_POPULATION_CAP: "agrandit", Action.BUILD_ROBOTS: "construit_robots",
}
_SIMPLE = {
    Action.FIRE_PROTECTIONS: "tire_protections", Action.TRANSFER_VC_TO_VI: "vc_en_vi", Action.FIRE_VI: "vi_tirent",
    Action.FIRE_VP: "vp_tirent", Action.CONVERT_VI_TO_INDUSTRY: "vi_en_industries",
    Action.TRANSFER_VI_TO_FLEET: "vi_en_vc", Action.ROBOTS_TO_VC: "robots_en_vc", Action.CONVERT_VC_TO_VT: "vc_en_vt",
    Action.UNLOAD_POPULATION: "debarque", Action.BUILD_BOMB: "construit_bombe",
}


def shared_traits(situation: Situation) -> Traits:
    """Ce que tous les choix du tour ont en commun : l'avancement du joueur et sa classe."""
    me, cruel, armed = situation.me, is_cruel(situation.state.profile), [f for f in situation.fleets if f.vc + f.vt]
    return {
        "toujours": 1, "tour": min(situation.state.turn, 40) / 20, "reste": situation.remaining / 20,
        "dernier_tour": float(situation.last), "mondes": len(situation.mine) / 20, "flottes": len(armed) / 10,
        "vaisseaux": min(sum(f.vc for f in armed), 300) / 100, "dep": me.dep / 5, "att": me.att / 6,
        "def": me.defence / 6, "car": me.car / 4,
        f"classe_{me.role}": float(not cruel), "cruel": float(cruel),
    }


def world_traits(situation: Situation, world: World) -> Traits:
    ships = sum(f.vc for f in situation.fleets if f.world == world.id)
    return {
        "monde": 1, "m_industries": world.industries / 30, "m_mp": min(world.mp, 90) / 30,
        "m_population": world.population / 100, "m_up": min(production_units(world), 60) / 30,
        "m_ennemis": min(situation.enemy_ships(world.id), 60) / 30, "m_protections": min(world.vi + world.vp, 30) / 10,
        "m_flotte": min(ships, 60) / 30, "m_flottes": sum(f.world == world.id for f in situation.fleets) / 5,
        "m_front": situation.distance(world.id, situation.targets) / 5,
        "m_plein": float(world.population >= world.cap * .95),
    }


def fleet_traits(situation: Situation, fleet: Fleet) -> Traits:
    world, me = situation.worlds[fleet.world], situation.me.id
    traits = {
        "flotte": 1, "f_taille": log2(fleet.vc + fleet.vt + 1) / 6, "f_vt": fleet.vt / 20, "f_mp": fleet.cargo_mp / 20,
        "f_places": (fleet_cargo(situation, fleet) - fleet.cargo_mp) / 20, "f_chez_moi": float(world.owner == me),
        "f_neutre": float(world.owner is None), "f_front": situation.distance(world.id, situation.targets) / 5,
        "f_ennemis": min(situation.enemy_ships(world.id), 60) / 30, "f_protections": min(world.vi + world.vp, 30) / 10,
        "f_avec": sum(f.world == fleet.world for f in situation.fleets) / 5,
    }
    if situation.me.role == "marchand":
        traits["f_marche"] = situation.distance(world.id, situation.markets) / 5
    return traits


class Describer:
    """Décrit les choix d'un monde ou d'une flotte, en tenant compte des destinations déjà retenues ce tour."""

    def __init__(self, situation: Situation):
        self.situation = situation
        self.aimed: Counter[str] = Counter()  # Mondes déjà visés, et combien de fois.

    def commit(self, choice: Choice) -> None:
        self.aimed.update(set(map(_destination, choice)) - {None})

    def world(self, world: World, choice: Choice) -> Traits:
        units, traits = max(1, production_units(world)), _start(choice)
        for order in choice:
            if order.action in _WORLD_SPENDING:
                _add(traits, _WORLD_SPENDING[order.action], (order.amount or 0) / units)
                if order.action is Action.BUILD_VC:
                    _add(traits, "vc_repartis", .25)
            elif order.action is Action.PLUNDER_WORLD:
                _add(traits, "pille", 1)
                _add(traits, "deja_pille", min(getattr(world, "plunder_count", 0), 4) / 4)
                _add(traits, "pille_tard", min(self.situation.state.turn, 40) / 20)
            elif order.action in (Action.EMIGRATE, Action.EMIGRATE_ROBOTS):
                goal = self.situation.worlds[order.target]
                _add(traits, "emigre", .5)
                _add(traits, "emigre_population", goal.population / 100)
                _add(traits, "emigre_industries", goal.industries / 20)
                _add(traits, "emigre_inconnu", float(goal.id in self.situation.unseen))
                if order.action is Action.EMIGRATE_ROBOTS:
                    _add(traits, "robots_prennent", float(4 * order.amount > goal.population))
            else:
                _add(traits, _SIMPLE[order.action], 1)
        return traits

    def fleet(self, fleet: Fleet, choice: Choice) -> Traits:
        traits = _start(choice)
        for order in choice:
            if order.action in (Action.MOVE, Action.ROUTE):
                self._move(traits, fleet, order, any(o.action is Action.LOAD_MP for o in choice))
            else:
                self._stay(traits, fleet, order)
        return traits

    def _move(self, traits: Traits, fleet: Fleet, order: Order, loading: bool) -> None:
        now, goal_id = self.situation, _destination(order)
        goal, ships = now.worlds[goal_id], fleet.vc + fleet.vt
        guards = goal.vi + goal.vp + sum(f.vc + f.vt for f in now.armed_fleets(goal_id))
        free, capture = self.aimed[goal_id] == 0, goal_id in now.targets
        nearer = lambda goals: (now.distance(goal_id, goals) - now.distance(fleet.world, goals)) / 3
        traits |= {
            "bouge": 1, "but_a_moi": float(goal.owner == now.me.id), "but_neutre": float(goal.owner is None),
            "but_rival": float(goal_id in now.rivals), "but_inconnu": float(goal_id in now.unseen),
            "but_population": goal.population / 100, "but_industries": goal.industries / 20,
            "but_production": min(now.production(goal_id), 60) / 20,
            "but_vi": min(goal.vi, 40) / 20 * (goal.owner == now.me.id),
            "but_stock": min(now.stock(goal_id), 60) / 20, "but_mines": goal.mining_capacity / 6,
            "but_protections": min(goal.vi + goal.vp, 30) / 10,
            "but_defenseurs": min(guards, 60) / 30, "rapport_de_force": max(-2, min(2, (ships - guards) / 20)),
            "trajet": (len(order.path) if order.action is Action.ROUTE else 1) / 3,
            "vers_le_front": nearer(now.targets), "vers_les_ateliers": nearer(now.workshops),
            "deja_vise": min(self.aimed[goal_id], 3) / 2, "but_menace": float(goal_id in now.threatened),
            "prise_libre": float(capture and free),
            "prise_neutre": goal.population / 100 * (capture and free and goal.owner is None),
        }
        if now.me.role == "explorateur":
            traits["but_a_observer"] = max(0, 4 - now.improved.get(goal_id, 0)) / 4 * (goal_id not in now.observed)
        if now.foe is not None:
            traits["but_jihad"] = float(goal.owner == now.foe)
        cargo = fleet_cargo(now, fleet) if loading else fleet.cargo_mp
        if cargo:
            traits["porte_aux_ateliers"] = cargo / 20 * (goal_id in now.workshops)
            if now.me.role == "marchand":
                traits["porte_au_marche"] = min(cargo, 2 * goal.industries) / 20 * (capture and free)
                traits["vers_le_marche"] = nearer(now.markets)

    def _stay(self, traits: Traits, fleet: Fleet, order: Order) -> None:
        now, world = self.situation, self.situation.worlds[fleet.world]
        if order.action is Action.UNLOAD_MP:
            own = world.owner == now.me.id
            shed = min(fleet.cargo_mp, order.amount or fleet.cargo_mp)
            traits["garde_des_mp"] = (fleet.cargo_mp - shed) / 20
            traits["livre" if not own else "decharge"] = min(shed, 40 if own else 2 * world.industries) / 20
            traits["decharge_a_l_atelier"] = float(own and world.id in now.workshops)
        elif order.action is Action.LOAD_MP:
            traits["charge"] = order.amount / max(1, fleet_cargo(now, fleet))
        elif order.action is Action.FIRE:
            other = next(f for f in now.armed_fleets(world.id) if f.id == order.target)
            traits |= {"tire": 1, "tire_avantage": max(-2, min(2, (fleet.vc - other.vc - other.vt) / 20)),
                       "tire_neutre": float(other.owner is None),
                       "tire_jihad": float(now.foe is not None and other.owner == now.foe)}
        elif order.action in (Action.TRANSFER_VC, Action.TRANSFER_VT):
            _add(traits, "garnit", .5)
        elif order.action is Action.MEVA:
            traits["met_en_valeur" if order.target == "P" else "ouvre_une_mine"] = order.amount / 4
        elif order.action in (Action.ROBOT_ATTACK, Action.FIRE_POPULATIONS, Action.DROP_BOMB):
            name = {Action.ROBOT_ATTACK: "robots_attaquent", Action.FIRE_POPULATIONS: "tire_habitants",
                    Action.DROP_BOMB: "bombarde"}[order.action]
            traits |= {name: 1, f"{name}_population": world.population / 100}
            if order.action is Action.ROBOT_ATTACK:
                traits["robots_prennent"] = float(4 * order.amount > world.population)
                traits["robots_tuent"] = min(4 * order.amount, world.population) / 50
                traits["robots_depenses"] = order.amount / (2 * fleet.vc)
        elif order.action is Action.FIRE_INDUSTRIES:
            traits |= {"tire_industries": world.industries / 20}
        else:
            _add(traits, _SIMPLE[order.action], 1)


def _start(choice: Choice) -> Traits:
    return {} if choice else {"rien": 1}


def _add(traits: Traits, name: str, value: float) -> None:
    traits[name] = traits.get(name, 0) + value


def _destination(order: Order):
    if order.action is Action.ROUTE:
        return order.path[-1]
    return order.target if order.action in (Action.MOVE, Action.EMIGRATE, Action.EMIGRATE_ROBOTS) else None
