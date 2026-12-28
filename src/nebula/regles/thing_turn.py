"""La Chose, trésor spécial régi par le hasard (R02 § III.6 p. 12 ; NBL-D467, d'après le comportement du programme d'origine).

Elle agit une fois par tour, après la construction des bombes et avant la conversion et les captures. Chez un neutre, elle change
de monde. Chez un joueur, elle n'agit qu'un tour sur deux ; quelques-uns des dix-neuf tirages sont sans effet.
"""

from dataclasses import replace

from .research import Technology, standard_terms
from .research_turn import _FIELDS
from .treasure_inventory import SpecialTreasurePiece, TreasureLocation
from .treasure_scores import SpecialTreasure

EVENT, SHOWN = "action_de_la_chose", "monde_montre_par_la_chose"
DRAW = "la_chose"
_TECHNOLOGIES = (Technology.DEP, Technology.ATT, Technology.DEF, Technology.RAD, Technology.ALI, Technology.CAR)
_NEUTRAL_MOVE = 9
# Tirage → (champ du monde, plus grand écart, dans un sens comme dans l'autre).
_WORLD_CHANGES = {1: ("industries", 10), 2: ("cap", 20), 3: ("population", 20), 4: ("mining_capacity", 5), 14: ("vi", 10), 15: ("vp", 10)}


def find(treasures):
    return next((piece for piece in treasures or ()
                 if type(piece) is SpecialTreasurePiece and piece.kind is SpecialTreasure.THING), None)


def _shifted(player, technology, step):
    """Niveau gagné ou perdu, jusqu'au maximum de la classe et jamais sous 1 (0 pour RAD et ALI) ; au maximum, aucun crédit ne reste."""
    level, credit = _FIELDS[technology]
    terms = standard_terms(player.role, technology)
    value = max(min(terms.initial, 1), getattr(player, level) + step)
    if terms.maximum is not None and value >= terms.maximum:
        return replace(player, **{level: terms.maximum, credit: 0})
    return replace(player, **{level: value})


def act(treasures, worlds, fleets, players, robotized, draw, log):
    """Rend (trésors, points gagnés ou perdus par son possesseur). Modifie `worlds` et `players`.

    `draw(étape, borne)` : entier de 0 à cette borne exclue ; `log(genre, sujet, joueur, cible, montant)` : évènement du tour."""
    piece = find(treasures)
    if piece is None:
        return treasures, 0
    if piece.location is TreasureLocation.FLEET:
        carrier = fleets[piece.holder]
        owner, place = carrier.owner, carrier.world
    else:
        owner, place = worlds[piece.holder].owner, piece.holder
    if owner is None:
        action = _NEUTRAL_MOVE
    elif not draw("agir", 2):
        return treasures, 0
    else:
        action = 1 + draw("action", 19)
    points = 0
    if action in _WORLD_CHANGES:
        name, most = _WORLD_CHANGES[action]
        change = draw("ecart", 2 * most + 1) - most
        world = worlds[place]
        if name == "population" and place in robotized:
            change = max(0, change)  # Des robots s'ajoutent, aucun ne disparaît.
        worlds[place] = replace(world, **{name: max(0, getattr(world, name) + change)})
        log(EVENT, place, owner, name, change)
    elif action == 6 and players[owner].role != "explorateur":
        everywhere = sorted(worlds)
        for ident in sorted({everywhere[draw(f"monde-{i}", len(everywhere))] for i in range(1 + draw("mondes", 10))}):
            log(SHOWN, ident, owner, None, None)
    elif action == 7:
        points = draw("points", 2000) - 1000
        log(EVENT, piece.id, owner, "points", points)
    elif 9 <= action <= 12:
        refuges = sorted(ident for ident, world in worlds.items() if world.kind == "ordinaire")
        target = refuges[draw("refuge", len(refuges))]
        treasures = tuple(replace(item, location=TreasureLocation.WORLD, holder=target) if item is piece else item
                          for item in treasures)
        log(EVENT, piece.id, owner, target, None)
    elif action in (17, 18):
        technology = _TECHNOLOGIES[draw("technologie", 6)]
        step = (-2, -1, 1, 2)[draw("niveaux", 4)]
        players[owner] = _shifted(players[owner], technology, step)
        log(EVENT, piece.id, owner, technology.value, step)
    return treasures, points
