"""Départ d'une partie à sept classes : univers tiré au hasard sur le modèle des parties d'origine.

Les valeurs viennent du tour 0 de 18 parties jouées de 1997 à 2003 (NBL-D402).
"""

from collections import Counter
from dataclasses import dataclass, replace
from random import Random
from secrets import randbits, token_hex
from typing import Optional

from nebula.partie.turn_records import Mode
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES
from nebula.regles.state import Fleet, World
from nebula.regles.treasure_scores import SpecialTreasure
from .archive_galaxy import generate_archive_galaxy
from .galaxy import DraftGalaxy, GalaxyError
from .map_balance import map_gap
from .start_balance import level_worlds, share_fleets, surroundings, worth
from .start_cruel import draw_world, level_cruel, share_cruel_fleets
from .start_setup import ArchiveStartSettings, ChosenEntry, EntryChoice, Resources, StartDossier, freeze_start
from .treasure_setup import EVEN_VERSION, OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup

MIN_PLAYERS, MAX_PLAYERS = 7, 24
WORLDS_PER_PLAYER = 21
MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER = 16, 30
MIN_TURNS, MAX_TURNS = 10, 40
CRUEL_PLAYERS, CRUEL_ROLE = 8, "empereur"  # Mode CRUEL (NBL-D468).
_MAPS = 40  # Cartes comparées ; celle dont les départs se valent le plus est gardée.
_FURNISHINGS = 12  # Répartitions des ressources comparées sur cette carte ; la plus égale est gardée.
_ATTEMPTS = 400
_HOME = Resources(50, 100, 30, 30, 2, 1, 1)  # R02 § III.2 p. 9 et toutes les archives.
# R02 § III.6 p. 12 : le trésor le plus recherché de chaque classe est le croisement de son nom et de son adjectif.
_NOUNS = ("couronne", "épée", "croix", "statue", "machine", "arche", "monnaie")
_ADJECTIVES = ("royal", "brillant", "sacré", "ancien", "noir", "perdu", "doré", "maudit")
_MORE_NOUNS = ("bague", "gemme", "perle", "potion", "arme", "armure", "sceptre")
_MORE_ADJECTIVES = ("magique", "légendaire", "merveilleux", "précieux", "ultime")
_ALL_TREASURES_FROM = 20  # Joueurs. Aucune archive n'en a moins.
_TREASURES_PER_PLAYER, _FEWEST_TREASURES = 9, 73  # Choix du projet, pour garder la densité des archives (0,4 par monde).
# Tirages de l'outil d'origine (NBL-D466) : capacités minières de 0 à 9, pour cent mondes, et plafonds.
_MINES = (15, 22, 25, 10, 10, 8, 3, 3, 2, 2)
_CAPS, _CAP_WEIGHTS = (100, 260, 500), (4, 5, 1)


@dataclass(frozen=True)
class Seat:
    account: str
    pseudonym: str
    role: str
    final_turn: int = 20


def treasure_catalogue(players: int = _ALL_TREASURES_FROM, *, thing: bool = True):
    """Les 200 trésors d'une grande partie d'origine ; au-dessous de 20 joueurs, neuf par joueur, 73 au moins, et la Chose.

    `thing` : l'arbitre peut retirer la Chose (NBL-D467)."""
    pairs = [(noun, adjective) for noun in _NOUNS for adjective in _ADJECTIVES]
    more = [(noun, adjective) for noun in _NOUNS + _MORE_NOUNS for adjective in _ADJECTIVES + _MORE_ADJECTIVES
            if (noun, adjective) not in pairs]
    pairs += more if players >= _ALL_TREASURES_FROM else more[:max(0, _TREASURES_PER_PLAYER * players - _FEWEST_TREASURES)]
    single = [kind for kind in SpecialTreasure if kind not in (SpecialTreasure.TOME, SpecialTreasure.THING)]
    kinds = single + [SpecialTreasure.TOME] * 9 + [SpecialTreasure.THING] * thing
    return (*(OrdinaryTreasureSpec(str(i), *pair) for i, pair in enumerate(pairs, 1)),
            *(SpecialTreasureSpec(str(i), kind) for i, kind in enumerate(kinds, len(pairs) + 1)))


def _draw(world: World, rng: Random) -> World:
    """Un monde neutre tiré à neuf : toujours peuplé, avec VI et VP seulement là où il y a des industries."""
    cap = rng.randint(1, rng.choices(_CAPS, _CAP_WEIGHTS)[0])
    industries = rng.randint(1, 4) if rng.randrange(7) < 2 else 0
    vi, vp = (rng.randint(0, 3) if industries and rng.randrange(3) < 2 else 0 for _ in range(2))
    return replace(world, cap=cap, population=rng.randint(1, cap), mp=rng.randint(0, 7), industries=industries, vi=vi, vp=vp,
                   mining_capacity=rng.choices(range(len(_MINES)), _MINES)[0])


def _furnish(start: StartDossier, rng: Random, cruel: bool = False) -> StartDossier:
    """Mondes neutres peuplés et flottes neutres vides, réparties également entre les joueurs. Une flotte par monde en tout."""
    draw = draw_world if cruel else _draw
    worlds = {w.id: draw(w, rng) if w.owner is None and w.kind == "ordinaire" else w for w in start.worlds}
    neutral = [w.id for w in worlds.values() if w.owner is None and w.kind == "ordinaire"]
    fleets = list(start.fleets)
    fleets += [Fleet(f"neutre-{i}", None, rng.choice(neutral), 0, 0, 0, peaceful=False)
               for i in range(len(worlds) - len(fleets))]
    if cruel:
        fleets = share_cruel_fleets(start.galaxy, fleets, neutral, rng)
        level_cruel(start.galaxy, worlds, rng)
    else:
        fleets = share_fleets(start.galaxy, fleets, neutral, rng)
        level_worlds(start.galaxy, worlds, fleets, lambda world: draw(world, rng))
    # Numéros tirés au sort : `départ-rang` donnerait le monde de départ à quiconque croise une flotte.
    numbers = rng.sample(range(101, 101 + len(fleets)), len(fleets))
    new = {fleet.id: str(number) for fleet, number in zip(fleets, numbers)}

    def renamed(items):
        return tuple(sorted((replace(f, id=new[f.id]) for f in items), key=lambda f: f.id))

    reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=renamed(r.knowledge.own_fleets)))
                    for r in start.reports)
    return replace(start, worlds=tuple(worlds.values()), fleets=renamed(fleets), reports=reports)


def _spread(start: StartDossier) -> float:
    """Écart relatif, entre le mieux et le moins bien placé, de la valeur des mondes à trois sauts au plus de son départ."""
    worlds = {w.id: w for w in start.worlds}
    fleets = Counter(f.world for f in start.fleets if f.owner is None)
    values = [sum(worth(worlds[name], fleets[name]) for name in near) for near in surroundings(start.galaxy, 3).values()]
    return (max(values) - min(values)) * len(values) / sum(values)


def _fairest_map(worlds: int, players: int, rng: Random) -> DraftGalaxy:
    """La carte la plus égale entre les départs, parmi `_MAPS` tirages réussis."""
    maps = []
    for _ in range(_ATTEMPTS):
        try:
            maps.append(generate_archive_galaxy(worlds, players, round(0.85 * players), rng.getrandbits(64)))
        except GalaxyError:
            continue
        if len(maps) == _MAPS:
            break
    if not maps:
        raise GalaxyError("generation_impossible_avec_ces_parametres")
    return min(maps, key=map_gap)


def prepare_start(game: str, seats: tuple[Seat, ...], *, worlds: Optional[int] = None,
                  seed: Optional[int] = None, thing: bool = True, cruel: bool = False) -> tuple[StartDossier, TreasureSetup]:
    """Dossier privé et trésors d'une partie automatique. `seed` sert aux essais ; sinon le tirage est secret.

    `cruel` : huit Empereurs, vingt tours, et la répartition propre à ce mode (NBL-D468, NBL-D470)."""
    count = len(seats)
    if cruel:
        if count != CRUEL_PLAYERS or {(seat.role, seat.final_turn) for seat in seats} != {(CRUEL_ROLE, CRUEL_TURNS)}:
            raise ValueError("huit_empereurs_et_vingt_tours_requis")
    elif not MIN_PLAYERS <= count <= MAX_PLAYERS or {seat.role for seat in seats} != CLASSES:
        raise ValueError(f"sept_classes_et_{MIN_PLAYERS}_a_{MAX_PLAYERS}_joueurs_requis")
    worlds = WORLDS_PER_PLAYER * count if worlds is None else worlds
    if type(worlds) is not int or not MIN_WORLDS_PER_PLAYER * count <= worlds <= MAX_WORLDS_PER_PLAYER * count:
        raise ValueError(f"{MIN_WORLDS_PER_PLAYER}_a_{MAX_WORLDS_PER_PLAYER}_mondes_par_joueur_requis")
    rng = Random(randbits(128) if seed is None else seed)
    settings = ArchiveStartSettings(game, _HOME, Resources(0, 0, 0, 0, 0), duration_min=MIN_TURNS, duration_max=MAX_TURNS,
                                    mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry(s.account, (EntryChoice(s.role, s.pseudonym, s.final_turn),), 0) for s in seats)
    draft = _fairest_map(worlds, count, rng)
    starts = []
    for _ in range(_FURNISHINGS):
        homes = rng.sample(draft.starts, count)
        starts.append(_furnish(freeze_start(draft, settings, entries, tuple(zip((s.pseudonym for s in seats), homes))), rng, cruel))
    seal = token_hex(32) if seed is None else f"{rng.getrandbits(256):064x}"
    return min(starts, key=_spread), TreasureSetup(treasure_catalogue(count, thing=thing), seal, EVEN_VERSION)
