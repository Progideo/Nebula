"""Départ d'une partie à sept classes, avec le profil `complet/1` : carte équilibrée, dotations, flottes, trésors (NBL-D344)."""

from dataclasses import dataclass, replace
from random import Random
from secrets import randbits, token_hex
from typing import Optional

from .coloniser import Fleet
from .galaxy import (
    DraftGalaxy, GalaxyError, GalaxySpec, MapWorld, _neighbours, distances, generate_galaxy, validate_galaxy,
)
from .start_setup import CLASSIC_ROLES, ChosenEntry, EntryChoice, Resources, StartDossier, StartSettings, freeze_start
from .treasure_scores import SpecialTreasure
from .treasure_setup import OrdinaryTreasureSpec, SpecialTreasureSpec, TreasureSetup
from .turns import Mode

MIN_PLAYERS, MAX_PLAYERS = 7, 9
WORLDS, BLACK_HOLES = 60, 2
MIN_TURNS, MAX_TURNS = 10, 40
_MAPS = 40  # Cartes comparées ; la plus égale entre les joueurs est gardée.
# Monde de départ de R02 § III.2 p. 9. NBL-D344 : un stock plus grand remplace sa petite mine.
_HOME = Resources(50, 100, 30, 60, 0, 1, 1)
# R02 § III.6 p. 12 : le trésor le plus recherché de chaque classe est le croisement de son nom et de son adjectif.
_NOUNS = ("couronne", "épée", "croix", "statue", "machine", "arche", "monnaie")
_ADJECTIVES = ("royal", "brillant", "sacré", "ancien", "noir", "perdu", "doré")


@dataclass(frozen=True)
class Seat:
    account: str
    pseudonym: str
    role: str
    final_turn: int = 20


def treasure_catalogue():
    """31 trésors : trois par nom et par adjectif recherché, trois maudits, quatre diamants ou mangeurs, trois tomes."""
    pairs = [(noun, _ADJECTIVES[(i + step) % 7]) for step in (0, 1, 3) for i, noun in enumerate(_NOUNS)]
    pairs += [(noun, "maudit") for noun in ("serpe", "potion", "graine")]
    kinds = (SpecialTreasure.SMALL_DIAMOND, SpecialTreasure.LARGE_DIAMOND, SpecialTreasure.SMALL_EATER,
             SpecialTreasure.LARGE_EATER, *[SpecialTreasure.TOME] * 3)
    return (*(OrdinaryTreasureSpec(str(i), *pair) for i, pair in enumerate(pairs, 1)),
            *(SpecialTreasureSpec(str(i), kind) for i, kind in enumerate(kinds, len(pairs) + 1)))


def _with_link(draft: DraftGalaxy, one: str, other: str) -> DraftGalaxy:
    """Ajoute une liaison, ou lève `GalaxyError` si elle rapproche trop deux départs ou dépasse huit liaisons."""
    ends = {one: other, other: one}
    changed = replace(draft, worlds=tuple(replace(w, links=tuple(sorted((*w.links, ends[w.id])))) if w.id in ends else w
                                          for w in draft.worlds))
    validate_galaxy(changed)
    return changed


def _open_starts(draft: DraftGalaxy, rng: Random) -> DraftGalaxy:
    """Donne à chaque départ un monde voisin de plus, lui-même relié plus loin quand c'est possible.

    `generate_galaxy` éloigne les départs, donc les pose surtout au bout d'une branche, avec une seule sortie.
    """
    for home in draft.starts:
        cells = {w.position: w for w in draft.worlds}
        spec = draft.spec
        origin = next(w.position for w in draft.worlds if w.id == home)
        free = sorted(_neighbours(spec, origin) - cells.keys())
        if not free:
            raise GalaxyError("depart_sans_case_libre")
        # La case libre qui touche le plus de mondes offre le plus de chances d'une seconde route.
        position = max(free, key=lambda p: (len(_neighbours(spec, p) & cells.keys()), rng.random()))
        name = str(len(draft.worlds) + 1)
        draft = replace(draft, spec=replace(spec, worlds=spec.worlds + 1), worlds=(
            *(replace(w, links=tuple(sorted((*w.links, name)))) if w.id == home else w for w in draft.worlds),
            MapWorld(name, position, (home,))))
        validate_galaxy(draft)
        around = [cells[p] for p in sorted(_neighbours(spec, position) & cells.keys())]
        for other in rng.sample(around, len(around)):
            if other.id != home and not other.black_hole:
                try:
                    draft = _with_link(draft, name, other.id)
                    break
                except GalaxyError:
                    continue
    return _renumber(draft, rng)


def _renumber(draft: DraftGalaxy, rng: Random) -> DraftGalaxy:
    """Mélange les numéros : dans l'ordre de création, ils trahiraient les trous noirs et la proximité d'un départ."""
    names = [w.id for w in draft.worlds]
    new = dict(zip(names, rng.sample(names, len(names))))
    worlds = tuple(replace(w, id=new[w.id], links=tuple(sorted(new[i] for i in w.links))) for w in draft.worlds)
    return replace(draft, worlds=tuple(sorted(worlds, key=lambda w: int(w.id))), starts=tuple(new[i] for i in draft.starts))


def _furnish(start: StartDossier, rng: Random) -> StartDossier:
    """Mondes neutres variés et flottes neutres, hors des mondes de départ et des trous noirs (R02 § III.1 et III.4)."""
    worlds, fleets = [], list(start.fleets)
    for world in start.worlds:
        if world.owner is not None or world.kind != "ordinaire":
            worlds.append(world)
            continue
        cap = rng.randint(10, 60)
        population = rng.choice((0, rng.randint(1, cap), rng.randint(1, cap)))
        worlds.append(replace(
            world, cap=cap, population=population, mp=rng.randint(0, 25),
            mining_capacity=rng.randint(1, 5) if rng.random() < 0.7 else 0,
            industries=rng.randint(1, 5) if population and rng.random() < 0.15 else 0,
            vp=rng.randint(1, 3) if population and rng.random() < 0.15 else 0))
        if rng.random() < 0.35:
            armed = rng.randint(1, 5) if rng.random() < 0.25 else 0
            fleets.append(Fleet(f"{world.id}-1", None, world.id, armed, 0, 0, peaceful=False))
    # Numéros tirés au sort : `départ-rang` donnerait le monde de départ à quiconque croise une flotte.
    numbers = rng.sample(range(101, 101 + len(fleets)), len(fleets))
    new = {fleet.id: str(number) for fleet, number in zip(fleets, numbers)}

    def renamed(items):
        return tuple(sorted((replace(f, id=new[f.id]) for f in items), key=lambda f: f.id))

    reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=renamed(r.knowledge.own_fleets)))
                    for r in start.reports)
    return replace(start, worlds=tuple(worlds), fleets=renamed(fleets), reports=reports)


def _spread(start: StartDossier) -> int:
    """Écart, entre le mieux et le moins bien placé, de ce qui se trouve à moins de quatre sauts de son départ."""
    worlds = {w.id: w for w in start.worlds}
    fleets = {f.world for f in start.fleets if f.owner is None}
    values = []
    for home in start.galaxy.starts:
        near = [(world, jumps) for world, jumps in distances(start.galaxy, home).items() if 1 <= jumps <= 3]
        values.append(sum((4 - jumps) * (5 + 2 * worlds[w].mining_capacity + 2 * worlds[w].industries
                                         + worlds[w].population // 10 + 3 * (w in fleets)) for w, jumps in near))
    return max(values) - min(values)


def prepare_start(game: str, seats: tuple[Seat, ...], *, worlds: int = WORLDS,
                  seed: Optional[int] = None) -> tuple[StartDossier, TreasureSetup]:
    """Dossier privé et trésors d'une partie automatique. `seed` sert aux essais ; sinon le tirage est secret."""
    if not MIN_PLAYERS <= len(seats) <= MAX_PLAYERS or {seat.role for seat in seats} != CLASSIC_ROLES:
        raise ValueError("sept_classes_et_sept_a_neuf_joueurs_requis")
    rng = Random(randbits(128) if seed is None else seed)
    settings = StartSettings(game, _HOME, Resources(0, 0, 0, 0, 0), duration_min=MIN_TURNS, duration_max=MAX_TURNS,
                             mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry(s.account, (EntryChoice(s.role, s.pseudonym, s.final_turn),), 0) for s in seats)
    spec = GalaxySpec(12, 10, worlds - len(seats), len(seats), BLACK_HOLES, density=5)
    best = None
    for _ in range(_MAPS):
        try:
            draft = _open_starts(generate_galaxy(spec, rng.getrandbits(64)), rng)
        except GalaxyError:
            continue
        homes = rng.sample(draft.starts, len(seats))
        start = _furnish(freeze_start(draft, settings, entries,
                                      tuple(zip((s.pseudonym for s in seats), homes))), rng)
        spread = _spread(start)
        if best is None or spread < best[0]:
            best = spread, start
    if best is None:
        raise GalaxyError("generation_impossible_avec_ces_parametres")
    seal = token_hex(32) if seed is None else f"{rng.getrandbits(256):064x}"
    return best[1], TreasureSetup(treasure_catalogue(), seal)
