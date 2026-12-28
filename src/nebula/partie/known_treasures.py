"""Les trésors d’un joueur : leur nom publié, et où il peut les porter."""

from collections import Counter

from nebula.regles.orders import Action
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure, museum_points
from .known_worlds import BlackHoleIntel
from .player_report import OwnTreasure


_SPECIAL_LABELS = {
    SpecialTreasure.SMALL_DIAMOND: "Petit diamant",
    SpecialTreasure.LARGE_DIAMOND: "Grand diamant",
    SpecialTreasure.HUGE_DIAMOND: "Très grand diamant",
    SpecialTreasure.GIANT_DIAMOND: "Diamant gigantesque",
    SpecialTreasure.SMALL_EATER: "Petit mangeur de points",
    SpecialTreasure.LARGE_EATER: "Grand mangeur de points",
    SpecialTreasure.HUGE_EATER: "Très grand mangeur de points",
    SpecialTreasure.GIANT_EATER: "Mangeur de points gigantesque",
    SpecialTreasure.TOME: "Tome magique",
    SpecialTreasure.THING: "La Chose",
}
# Le moteur compare des clés de famille. L'accord est une présentation,
# jamais une modification des clés canoniques qui calculent les points.
_FEMININE_NOUNS = frozenset(("arche", "couronne", "croix", "épée", "graine", "machine",
                            "monnaie", "potion", "serpe", "statue", "flûte"))
_FEMININE_ADJECTIVES = {
    "ancien": "ancienne", "brillant": "brillante", "doré": "dorée", "maudit": "maudite",
    "noir": "noire", "perdu": "perdue", "royal": "royale", "sacré": "sacrée",
}


def treasure_label(piece) -> str:
    if type(piece) is OrdinaryTreasure:
        adjective = (_FEMININE_ADJECTIVES.get(piece.adjective, piece.adjective)
                     if piece.noun in _FEMININE_NOUNS else piece.adjective)
        return f"{piece.noun.capitalize()} {adjective}"
    label = _SPECIAL_LABELS[piece.kind]
    return f"{label} · {piece.id}" if piece.kind is SpecialTreasure.TOME else label


def treasure_piece(own: OwnTreasure):
    """La pièce que le nom publié désigne, ou rien si ce nom n'est pas lisible : l'inverse de `treasure_label`."""
    kind = next((kind for kind, label in _SPECIAL_LABELS.items()
                 if own.label == (f"{label} · {own.id}" if kind is SpecialTreasure.TOME else label)), None)
    if kind is not None:
        return SpecialTreasurePiece(own.id, own.location, own.holder, kind)
    noun, _, shown = own.label.lower().partition(" ")
    adjective = next((key for key, feminine in _FEMININE_ADJECTIVES.items() if feminine == shown), shown)
    piece = OrdinaryTreasure(own.id, own.location, own.holder, noun, adjective)
    return piece if adjective and treasure_label(piece) == own.label else None


def project_own_treasures(player, worlds, fleets, treasures):
    """Liste blanche de possession. Ne projette ni observations adverses ni catalogue."""
    by_world = {world.id: world for world in worlds if world.owner == player.id}
    by_fleet = {fleet.id: fleet for fleet in fleets if fleet.owner == player.id}
    own, on_world = [], Counter()
    for piece in treasures:
        if piece.location is TreasureLocation.WORLD:
            if piece.holder not in by_world:
                continue
            world = piece.holder
            on_world[world] += 1
        else:
            carrier = by_fleet.get(piece.holder)
            if carrier is None:
                continue
            world = carrier.world
        own.append(OwnTreasure(piece.id, treasure_label(piece), piece.location, piece.holder, world))
    museums = (tuple(sorted(w for w, count in on_world.items() if museum_points(count).per_turn))
               if player.role == "antiquaire" else ())
    return tuple(own), museums


def treasure_transfer_limited(role) -> bool:
    """NBL-D358 : dans `complet/1`, seul l'Antiquaire fait passer un trésor d'une de ses flottes à une autre."""
    return role is not None and role != "antiquaire"


def treasure_destinations(view, foreign_fleets, piece, *, limited=False):
    """Destinations de l'écran, calculées exclusivement depuis le rapport.

    `limited` : `treasure_transfer_limited` de l'auteur. La classe des autres joueurs n'est pas publiée : leurs flottes
    restent proposées, et la résolution refuse celles qui ne sont pas à un Antiquaire."""
    orbit = next((world for world in view.worlds if world.id == piece.world), None)
    if orbit is None or isinstance(orbit, BlackHoleIntel):
        return ()
    own_fleets = () if limited and piece.location is TreasureLocation.FLEET else view.own_fleets
    return tuple(fleet for fleet in (*own_fleets, *(f for f in foreign_fleets if f.owner is not None))
                 if fleet.world == piece.world
                 and (piece.location is not TreasureLocation.FLEET or fleet.id != piece.holder))


def treasure_order_available(report, order, *, limited=False) -> bool:
    """Ne déduit jamais la détention lors de la résolution."""
    piece = next((t for t in getattr(report, "own_treasures", ()) if t.id == order.subject), None)
    if piece is None:
        return False
    if order.action is Action.UNLOAD_TREASURE:
        return (piece.location is TreasureLocation.FLEET
                and any(w.id == piece.world and not isinstance(w, BlackHoleIntel)
                        for w in report.knowledge.worlds))
    return (order.action is Action.LOAD_TREASURE
            and any(f.id == order.target for f in treasure_destinations(
                report.knowledge, report.foreign_fleets, piece, limited=limited)))
