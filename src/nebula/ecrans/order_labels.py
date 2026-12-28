"""Le nom d'un ordre et sa description en français, pour les listes, les formulaires et le compte rendu."""

from nebula.partie.knowledge import Knowledge
from nebula.partie.order_families import DRAFT_RESEARCH, TREASURE_ORDERS, WORLD_DEVELOPMENT, world_of
from nebula.partie.player_report import OwnTreasure
from nebula.regles.espionage import CATEGORIES, LABELS
from nebula.regles.orders import (
    BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, COMBAT_ACTIONS, DIRECTIONAL_DECLARATIONS, FLEET_BUILD_TYPES,
    MP_ACTIONS, POPULATION_CARGO_ACTIONS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS, VESSEL_TRANSFERS,
    WORLD_FIRE_ACTIONS, Action, Order, RouteOrder, WorldNameOrder,
)

ACTIONS = {
    Action.EMIGRATE: "Émigrer des non-convertis",
    Action.EMIGRATE_CONVERTS: "Émigrer des convertis",
    Action.EMIGRATE_POPULATIONS: "Émigrer des populations, converties ou non",
    Action.EMIGRATE_ROBOTS: "Émigrer des robots",
    Action.LOAD_TREASURE: "Charger un trésor",
    Action.UNLOAD_TREASURE: "Décharger un trésor",
    Action.NAME_WORLD: "Nommer le monde",
    Action.PLUNDER_WORLD: "Piller le monde",
    Action.GRANT_LOAD_MP: "Autoriser le chargement de matières premières",
    Action.REVOKE_LOAD_MP: "Retirer l’autorisation de charger des matières premières",
    Action.GRANT_LOAD_POPULATION: "Autoriser le chargement de populations",
    Action.REVOKE_LOAD_POPULATION: "Retirer l’autorisation de charger des populations",
    Action.GRANT_UNLOAD_POPULATION: "Autoriser le déchargement de populations",
    Action.REVOKE_UNLOAD_POPULATION: "Retirer l’autorisation de décharger des populations",
    Action.DECLARE_ALLY: "Déclarer allié",
    Action.DECLARE_ENEMY: "Déclarer ennemi",
    Action.DECLARE_PLUNDERER: "Déclarer un pilleur",
    Action.DECLARE_JIHAD: "Déclarer le Jihad",
    Action.SUPPRESS_AMBUSH: "Annuler l’embuscade sur le monde",
    Action.SUPPRESS_AMBUSHES: "Annuler toutes mes embuscades",
    Action.REVOKE_PLUNDERER: "Retirer un pilleur",
    Action.GIFT_WORLD: "Offrir le monde",
    Action.GIFT_FLEET: "Offrir la flotte",
    Action.MOVE: "Déplacer la flotte",
    Action.PROBE_VC: "Sonder un monde",
    Action.MEVA: "Mettre en valeur le monde",
    Action.PROBE_VI: "Sonder un monde avec un VI",
    Action.PROBE_VP: "Sonder un monde avec un VP",
    Action.FIRE_PROTECTIONS: "Tirer sur les protections du monde",
    Action.FIRE_POPULATIONS: "Tirer sur les populations du monde",
    Action.FIRE_INDUSTRIES: "Tirer sur les industries du monde",
    Action.CONDITIONAL_PROTECTIONS: "Tir conditionnel sur les protections du monde",
    Action.CONDITIONAL_POPULATIONS: "Tir conditionnel sur les populations du monde",
    Action.CONDITIONAL_INDUSTRIES: "Tir conditionnel sur les industries du monde",
    Action.FIRE_VI: "Tirer sur une flotte avec les VI",
    Action.FIRE_VP: "Tirer sur une flotte avec les VP",
    Action.CONDITIONAL_VI: "Tir conditionnel des VI sur une flotte",
    Action.CONDITIONAL_VP: "Tir conditionnel des VP sur une flotte",
    Action.FIRE_VP_NONCONVERTS: "Tirer sur les non-convertis du monde avec les VP",
    Action.FIRE_VP_CONVERTS: "Tirer sur les convertis du monde avec les VP",
    Action.CONDITIONAL_VP_CONVERTS: "Tir conditionnel des VP sur les convertis du monde",
    Action.SPY: "Envoyer des espions",
    Action.FIRE: "Tir direct",
    Action.CONDITIONAL_FIRE: "Tir conditionnel",
    Action.SET_PEACE: "Mettre en paix",
    Action.SET_WAR: "Mettre en guerre",
    Action.VP_TO_VI: "Convertir des VP en VI",
    Action.VI_TO_VP: "Convertir des VI en VP",
    Action.TRANSFER_VC: "Transférer des VC à une flotte",
    Action.TRANSFER_VT: "Transférer des VT à une flotte",
    Action.TRANSFER_VI_TO_FLEET: "Transférer des VI à une flotte",
    Action.TRANSFER_VP_TO_FLEET: "Transférer des VP à une flotte",
    Action.TRANSFER_VC_TO_VI: "Renforcer les industries avec des VC",
    Action.TRANSFER_VC_TO_VP: "Renforcer les populations avec des VC",
    Action.CONVERT_VC_TO_VT: "Transformer des VC en VT",
    Action.CONVERT_VC_TO_VT_ON_FLEET: "Transformer des VC en VT sur une autre flotte",
    Action.CONVERT_VI_TO_VT_ON_FLEET: "Transformer des VI du monde en VT",
    Action.CONVERT_VP_TO_VT_ON_FLEET: "Transformer des VP du monde en VT",
    Action.BUILD_VC: "Construire des VC",
    Action.BUILD_VT: "Construire des VT",
    Action.BUILD_VI: "Construire des VI",
    Action.BUILD_VP: "Construire des VP",
    Action.LOAD_MP: "Charger des matières premières",
    Action.UNLOAD_MP: "Décharger des matières premières",
    Action.LOAD_POPULATION: "Charger des populations non converties",
    Action.UNLOAD_POPULATION: "Décharger des populations non converties",
    Action.LOAD_CONVERTS: "Charger des convertis",
    Action.UNLOAD_CONVERTS: "Décharger des convertis",
    Action.LOAD_POPULATIONS: "Charger des populations (au prorata)",
    Action.UNLOAD_POPULATIONS: "Décharger des populations (au prorata)",
    Action.LOAD_ROBOTS: "Charger des robots",
    Action.UNLOAD_ROBOTS: "Décharger des robots",
    Action.UNLOAD_PC: "Décharger des produits de consommation (PC)",
    Action.RESEARCH_DEP: "Rechercher le déplacement (DEP)",
    Action.RESEARCH_CAR: "Rechercher la cargaison (CAR)",
    Action.RESEARCH_ATT: "Rechercher l’attaque (ATT)",
    Action.RESEARCH_DEF: "Rechercher la défense (DEF)",
    Action.RESEARCH_RAD: "Rechercher le radar (RAD)",
    Action.RESEARCH_ALI: "Étudier les civilisations (ALI)",
    Action.BUILD_INDUSTRY: "Construire des industries",
    Action.CONVERT_VI_TO_INDUSTRY: "Transformer des VI en industries",
    Action.RAISE_POPULATION_CAP: "Augmenter le plafond de population",
    Action.BUILD_ROBOTS: "Construire des robots",
    Action.ROBOTS_TO_VC: "Transformer des robots en VC",
    Action.ROBOTS_TO_VI: "Transformer des robots en VI",
    Action.ROBOTS_TO_VP: "Transformer des robots en VP",
    Action.ROBOTS_TO_INDUSTRY: "Transformer des robots en industries",
    Action.ROBOT_ATTACK: "Lancer une attaque de robots",
    Action.DROP_BOMB: "Larguer la bombe",
    Action.BUILD_BOMB: "Construire la bombe",
}
MEVA_EFFECTS = {"P": "population", "CM": "capacité minière"}

# La phrase qui décrit un ordre. Une famille d'ordres d'abord, puis les ordres qui ont la leur.
_CARGO = MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC}
_SENTENCES = {
    **dict.fromkeys((*DRAFT_RESEARCH, *WORLD_DEVELOPMENT, *BUILD_ACTIONS), "{action} sur {sujet}"),
    **dict.fromkeys(FLEET_BUILD_TYPES, "{action} sur la flotte {cible}"),
    **dict.fromkeys(ROBOT_ACTIONS, "{action} sur {sujet} · {nombre} robots"),
    **dict.fromkeys((*POSTURES, *_CARGO), "{action} · flotte {sujet}"),
    **dict.fromkeys(VESSEL_TRANSFERS, "{action} · {sujet} vers {cible}"),
    **dict.fromkeys(DIRECTIONAL_DECLARATIONS, "{action} · {cible}"),
    **dict.fromkeys(COMBAT_ACTIONS, "{action} · {sujet} vise {cible}"),
    **dict.fromkeys((*PROTECTION_FIRES, *WORLD_FIRE_ACTIONS), "{action} avec {sujet}"),
    **dict.fromkeys(BATTERY_FIRES, "{action} · {sujet}"),
    **dict.fromkeys(BATTERY_FLEET_FIRES, "{action} · {sujet} · vise {cible}"),
    Action.BUILD_BOMB: "{action} · flotte {sujet}",
    Action.CONVERT_VC_TO_VT: "{action} sur {sujet}",
    Action.DECLARE_JIHAD: "{action} · {cible}",
    Action.DROP_BOMB: "{action} · flotte {sujet} sur {monde}",
    Action.EMIGRATE: "Émigrer des non-convertis de {sujet} vers {cible}",
    Action.EMIGRATE_CONVERTS: "Émigrer des convertis de {sujet} vers {cible}",
    Action.EMIGRATE_POPULATIONS: "Émigrer des populations de {sujet} vers {cible}",
    Action.EMIGRATE_ROBOTS: "Émigrer {nombre} robots de {sujet} vers {cible}",
    Action.FIRE_PROTECTIONS: "Tirer sur les protections avec {sujet}",
    Action.GIFT_FLEET: "{action} {sujet} à {cible}",
    Action.GIFT_WORLD: "{action} {sujet} à {cible}",
    Action.MEVA: "Mettre en valeur {monde} avec {nombre} VC de {sujet} · {effet}",
    Action.MOVE: "Déplacer {sujet} de {monde} vers {cible}",
    Action.PLUNDER_WORLD: "Piller {sujet}",
    Action.PROBE_VC: "Sonder {cible} avec {sujet}",
    Action.PROBE_VI: "Sonder {cible} avec un VI de {sujet}",
    Action.PROBE_VP: "Sonder {cible} avec un VP de {sujet}",
    Action.ROBOTS_TO_VC: "{action} de {sujet} vers la flotte {cible} · {nombre} robots",
    Action.ROBOT_ATTACK: "{action} · flotte {sujet} sur {monde} · {nombre} robots",
    Action.SPY: "Envoyer {nombre} espions depuis {sujet} · {statistique}",
    Action.SUPPRESS_AMBUSH: "Annuler l’embuscade sur {sujet}",
    Action.SUPPRESS_AMBUSHES: "{action}",
    Action.VI_TO_VP: "{action} · {sujet}",
    Action.TRANSFER_VC_TO_VI: "{action} · {sujet}",
    Action.TRANSFER_VC_TO_VP: "{action} · {sujet}",
    Action.VP_TO_VI: "{action} sur {sujet}",
}


def order_label(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = ()) -> str:
    """Un ordre en une ligne, sans échappement."""
    if order.action in TREASURE_ORDERS:
        return _treasure_label(order, own_treasures)
    if isinstance(order, WorldNameOrder):
        return f"Nommer {order.subject} « {order.name} »"
    if isinstance(order, RouteOrder):
        worlds = " → ".join((world_of(view, order) or "Départ inconnu", *order.path))
        return f"Itinéraire {order.subject} · {worlds}"
    sentence = _SENTENCES[order.action].format(
        action=ACTIONS[order.action], sujet=order.subject, cible=order.target, nombre=order.amount,
        monde=world_of(view, order), effet=MEVA_EFFECTS.get(order.target, order.target),
        statistique=LABELS[CATEGORIES[order.target]] if order.action is Action.SPY else "")
    return f"{sentence} · Quantité maximale" if order.action in _CARGO and order.amount is None else sentence


def _treasure_label(order, own_treasures):
    piece = next((item for item in own_treasures if item.id == order.subject), None)
    if piece is None:
        return "Trésor indisponible dans le rapport"
    if order.action is Action.LOAD_TREASURE:
        return f"Charger {piece.label} sur la flotte {order.target}"
    return f"Décharger {piece.label} sur le monde {piece.world}"


def order_words(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = ()) -> tuple[str, str]:
    """Un ordre en deux lignes, sans échappement : ce qui est fait, puis où, sur quoi ou combien."""
    if order.action is Action.MOVE or isinstance(order, RouteOrder) and order.path:
        known = world_of(view, order)
        start = f"Du monde {known}" if known else "Départ inconnu,"
        *steps, end = order.path if isinstance(order, RouteOrder) else (order.target,)
        middle = f", par {', '.join(steps)}" if steps else ""
        return f"Déplacer la flotte {order.subject}", f"{start} au monde {end}{middle}"
    name = ACTIONS.get(order.action, "")
    if order.amount is not None and name.startswith("Construire des "):
        built = name.removeprefix("Construire des ")
        built = built.removesuffix("s") if order.amount == 1 else built
        where = f"Flotte {order.target} · monde {order.subject}" if order.target else f"Monde {order.subject}"
        return f"Construire {order.amount} {built}", where
    if order.action in DRAFT_RESEARCH and order.amount is not None:
        return name, f"Monde {order.subject} · {order.amount} UP"
    title, _, rest = order_label(view, order, own_treasures).partition(" · ")
    if order.amount is not None and f" {order.amount} " not in f"{title} {rest} ":
        rest = " · ".join(filter(None, (rest, str(order.amount))))
    return title, rest
