"""Lecture des fichiers de Nebutil : NBT (un joueur, un tour) et NBA (toute la partie), format 0.9 (NBL-D372).

Source : https://nebula.ludimail.net/nebutil-beta/fichier_NBT_NBA.html. Un fichier importé sert à la consultation. Il ne
touche jamais une partie en cours. Les noms réels, adresses et mots de passe sont retirés avant tout enregistrement.
"""

from collections import Counter
from dataclasses import dataclass, field
from re import ASCII, compile as pattern
from typing import Mapping, Optional

from nebula.regles.treasure_inventory import TreasureLocation
from .knowledge import Knowledge
from .known_fleets import (
    DetailedFleet, OwnBombFleet, OwnConvertFleet, OwnLoadedBombFleet, OwnMixedFleet, OwnPopulationFleet,
    OwnPosturedFleet, OwnRobotFleet,
)
from .known_worlds import (
    BlackHoleIntel, ConvertedWorldDetails, MevaWorldDetails, NamedWorldIntel, RobotWorldDetails, WorldDetails,
    WorldIntel,
)
from .player_report import OwnScore, OwnTreasure
from .publication import PublishedTreasureReport

MAX_BYTES = 1 << 20
# Bien au-delà d'une grande partie : un fichier piégé ne doit pas occuper le serveur.
_LIMITS = {"M": 1000, "F": 4000, "T": 1000, "J": 100}
_SECTION = pattern(r"\[([A-Z]+)(?:_(\d{1,6}))?\]", ASCII)
# Le mot clef `Nom` d'un joueur est son nom réel ; celui d'un monde ou d'un trésor est un nom de jeu, gardé.
_PRIVATE = frozenset(("nomarbitre", "emailarbitre", "passwordpartie", "adressesm", "lock", "email"))
# Une adresse commence où commence un mot : sans cela, un long mot sans `@` serait relu depuis chacun de ses caractères.
_ADDRESS = pattern(r"(?<![^\s@|,;<>])[^\s@|,;<>]+@[^\s@|,;<>]+", ASCII)
ROLES = (None, "empereur", "marchand", "pirate", "antiquaire", "robotron", "missionnaire", "explorateur")
SCORES = ("Populations", "Industries", "Capacités minières", "Flottes", "Mondes", "Mondes convertis", "Convertis",
          "Mondes robotisés", "Trésors", "Trésors maudits", "Pillages", "Martyrs", "Populations tuées",
          "Vaisseaux détruits", "Largage de bombe", "La Chose", "MP déchargées", "PC déchargés",
          "Malus vaisseaux détruits", "Malus populations tuées", "Nouvelles rencontres", "Mondes localisés",
          "Premier à localiser", "Mondes observés", "Premier à observer", "Exploration",
          "Observation de mondes de départ", "Musées", "Familles de trésors", "Bonus potentiel de fin de partie",
          "Déconversion")


class NbtError(ValueError):
    """Le fichier n'est pas un NBT ou un NBA lisible."""


def decode(raw: bytes) -> str:
    """UTF-8 si le texte s'y prête, sinon le codage de Windows des fichiers d'origine."""
    if len(raw) > MAX_BYTES or b"\0" in raw:
        raise NbtError("fichier_illisible")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("windows-1252", "replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def without_addresses(text: str) -> str:
    return _ADDRESS.sub("(adresse retirée)", text)


def _sections(text: str) -> dict[tuple[str, int], dict[str, str]]:
    found: dict[tuple[str, int], dict[str, str]] = {}
    current = None
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("["):
            match = _SECTION.fullmatch(line)
            current = found.setdefault((match[1], int(match[2] or 0)), {}) if match else None
        elif current is not None and "=" in line:
            key, _, value = line.partition("=")
            current[key.strip().lower()] = value.strip()
    return found


def clean(text: str) -> str:
    """Le même fichier, sans nom réel, adresse ni mot de passe."""
    lines, section = [], ""
    for line in text.split("\n"):
        start = _SECTION.fullmatch(line.strip())
        if start:
            section = start[1]
        key = line.partition("=")[0].strip().lower()
        if "=" in line and (key in _PRIVATE or section == "J" and key == "nom"):
            continue
        lines.append(without_addresses(line))
    return "\n".join(lines)


def _numbers(raw: Optional[str], count: int = 0) -> list[int]:
    values = []
    for part in (raw or "").split(","):
        part = part.strip()
        try:
            values.append(int(part) if part else 0)
        except ValueError:
            raise NbtError("liste_invalide") from None
        if abs(values[-1]) > 10**9:
            raise NbtError("liste_invalide")
    return values + [0] * (count - len(values))


def _known(raw: Optional[str]) -> list[int]:
    return [n for n in _numbers(raw) if n > 0]


@dataclass(frozen=True)
class ImportedPlayer:
    number: int
    name: str
    role: Optional[str]
    home: Optional[str]
    levels: Mapping[str, int]
    score: int
    motives: tuple[tuple[str, int], ...]
    relations: tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class ImportedTurn:
    """Un tour historique, exprimé avec les types publiés de Nebula pour que la carte l'affiche telle quelle."""

    whole: bool  # Archive de toute la partie (NBA).
    report: PublishedTreasureReport
    size: Optional[tuple[int, int]]
    players: tuple[ImportedPlayer, ...]
    me: Optional[ImportedPlayer]
    homes: frozenset[str]
    paths: tuple[tuple[str, Optional[str], tuple[Optional[str], ...]], ...]  # Flotte, propriétaire, mondes ; `None` : inconnu.
    facts: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    treasures: tuple[tuple[str, Optional[str], str], ...] = ()  # Nom, propriétaire, support.


def _fleet(ident, values):
    world, vc, vt, mp, people, converts, robots = values[:7]
    peaceful, bomb = bool(values[11]), bool(values[12])
    base = (ident, str(world), vc, vt, mp, peaceful)
    if bomb:
        return OwnLoadedBombFleet(*base, people, converts, robots) if people or converts or robots else OwnBombFleet(*base)
    if converts and robots:
        return OwnMixedFleet(*base, people, converts, robots)
    if converts:
        return OwnConvertFleet(*base, people, converts)
    if robots:
        return OwnRobotFleet(*base, people, robots)
    return OwnPopulationFleet(*base, people) if people else OwnPosturedFleet(*base)


def _details(values, names, explored):
    owner = names.get(values[4]) if values[4] else None
    people, converts, robots = values[6], min(values[7], values[6]), values[8]
    base = (owner, robots if robots and not people else people, values[9], values[5], values[10], values[2], values[12], values[11])
    if robots and not people:
        return RobotWorldDetails(*base, robots)
    if converts:
        return ConvertedWorldDetails(*base, converts, names.get(values[1]) or "Foi inconnue")
    return MevaWorldDetails(*base, explored) if explored else WorldDetails(*base)


def _world_facts(values):
    facts = []
    if values[21]:
        facts.append("Bombé")
    if values[13]:
        facts.append(f"Pillé {values[13]} fois" + (f", {values[14]} tours avant récupération" if values[14] else ""))
    for index, text in ((18, "Capturé ce tour"), (19, "Offert ce tour"), (22, "Pillé ce tour"), (23, "Corrompu")):
        if values[index]:
            facts.append(text)
    if values[16]:
        facts.append(f"{values[16]} industries actives")
    if values[0]:
        facts.append(f"Possédé depuis {values[0]} tours")
    return tuple(facts)


def _player(number, entry, names):
    levels = _numbers(entry.get("j"), 18)
    role = levels[0] or _numbers(entry.get("classeno"))[0]
    home = _numbers(entry.get("md"))[0]
    score = levels[17]
    motives = tuple((label, points) for label, points in zip(SCORES, _numbers(entry.get("detailscore"), len(SCORES))) if points)
    relations = tuple((label, tuple(names[n] for n in _known(entry.get(key)) if n in names))
                      for label, key in (("En contact", "contact"), ("Alliés", "allies"), ("Chargeurs", "chargeurs"),
                                         ("Chargeurs de populations", "chargeurspop"),
                                         ("Déchargeurs de populations", "dechargeurspop"), ("Pilleurs", "pilleurs")))
    return ImportedPlayer(number, names[number], ROLES[role] if 0 < role < len(ROLES) else None, str(home) if home > 0 else None,
                          dict(zip(("DEP", "ATT", "DEF", "RAD", "ALI", "CAR"), levels[3:9])), score, motives,
                          tuple((label, others) for label, others in relations if others))


def parse(text: str) -> ImportedTurn:
    """Lit un NBT ou un NBA. Lève `NbtError` si le fichier n'en est pas un ou porte une valeur impossible."""
    try:
        return _parse(_sections(text))
    except NbtError:
        raise
    except (ValueError, TypeError, IndexError, KeyError) as error:
        raise NbtError("fichier_invalide") from error


def _parse(sections) -> ImportedTurn:
    general = _general(sections)
    turn, me = _numbers(general["tour"])[0], _numbers(general.get("nojoueur"))[0]
    names = _names(sections, me)
    viewer = names[me] if me else "Archive de la partie"
    worlds, facts = _worlds(sections, turn, names)
    own, foreign, paths = _fleets(sections, worlds, names, me)
    listing, pieces = _treasures(sections, names, _Held(viewer, worlds, own, foreign))

    players = tuple(_player(number, sections.get(("J", number), {}), names) for number in sorted(names))
    mine = next((p for p in players if p.number == me), None)
    score = (mine.score or _numbers(general.get("score"))[0]) if mine else 0
    knowledge = Knowledge(general.get("nompartie") or "Partie importée", viewer, turn, mine.levels["DEP"] if mine else 0,
                          tuple(worlds.values()), tuple(own), ())
    report = PublishedTreasureReport(knowledge, tuple(foreign), score=OwnScore(0, score, ()) if score else None,
                                     own_treasures=tuple(sorted(pieces, key=lambda p: p.id)))
    width, height = _numbers(general.get("tailleplanx"))[0], _numbers(general.get("tailleplany"))[0]
    homes = frozenset((*(p.home for p in players if p.home), *(str(n) for n in _known(general.get("mds")))))
    return ImportedTurn(not me, report, (width, height) if width > 1 and height > 1 else None,
                        players, mine, homes, tuple(paths), facts, tuple(listing))


def _general(sections) -> dict[str, str]:
    """La section des réglages, une fois vérifié que le fichier est un NBT ou un NBA de taille raisonnable."""
    general = sections.get(("GENERAL", 0))
    if general is None or "tour" not in general or not any(kind == "M" for kind, _ in sections):
        raise NbtError("ce_n_est_pas_un_nbt")
    if not 0 <= _numbers(general["tour"])[0] <= 999:
        raise NbtError("tour_invalide")
    counts = Counter(kind for kind, _ in sections)
    if any(counts[kind] > limit for kind, limit in _LIMITS.items()):
        raise NbtError("fichier_trop_grand")
    return general


def _numbered(sections, wanted):
    """Les sections d'un genre, par numéro ; le numéro 0 ne désigne rien."""
    return ((number, entry) for (kind, number), entry in sorted(sections.items()) if kind == wanted and number)


def _names(sections, me) -> dict[int, str]:
    """Le pseudonyme de chaque joueur cité. Un joueur jamais décrit garde son seul numéro."""
    names: dict[int, str] = {}
    for number, entry in _numbered(sections, "J"):
        name = entry.get("pseudo") or f"Joueur {number}"
        names[number] = name if name not in names.values() else f"{name} ({number})"
    for number in (*_owners(sections), me):
        if number > 0:
            names.setdefault(number, f"Joueur {number}")
    if len(names) > _LIMITS["J"]:
        raise NbtError("fichier_trop_grand")
    return names


def _owners(sections):
    for (kind, _), entry in sections.items():
        if kind == "M":
            values = _numbers(entry.get("m"), 24)
            yield from (values[4], values[1])  # Le propriétaire, puis la Foi des convertis.
        elif kind == "F":
            yield _numbers(entry.get("f"), 19)[7]
        elif kind == "T":
            yield _numbers((entry.get("t") or "0").partition(",")[0])[0]


def _worlds(sections, turn, names) -> tuple[dict[str, WorldIntel], dict[str, tuple[str, ...]]]:
    """Les mondes du fichier, et les faits à montrer pour ceux qui y sont décrits."""
    worlds: dict[str, WorldIntel] = {}
    facts = {}
    for number, entry in _numbered(sections, "M"):
        ident, values = str(number), _numbers(entry.get("m"), 24)
        worlds[ident] = _world(number, entry, values, turn, names)
        if worlds[ident].details is not None:
            facts[ident] = _world_facts(values)
    for world in tuple(worlds.values()):  # Un voisin cité sans section reste signalé.
        for link in world.links:
            worlds.setdefault(link, WorldIntel(link))
    if len(worlds) > _LIMITS["M"]:
        raise NbtError("fichier_trop_grand")
    return worlds, facts


def _world(number, entry, values, turn, names) -> WorldIntel:
    ident, explored = str(number), _numbers(entry.get("explo"), 8)
    place = _numbers(entry.get("coord"), 3)[:2] if entry.get("coord") else ()
    coordinates = tuple(place) if place and all(0 <= n < 1000 for n in place) else None
    if values[20]:
        return BlackHoleIntel(ident, turn, (), coordinates)
    links = tuple(sorted({str(n) for n in _known(entry.get("c")) if n != number}))
    if not any(values) and not explored[6]:
        return WorldIntel(ident, None, links, coordinates)
    seen = (ident, turn, links, coordinates, _details(values, names, explored[0]))
    try:
        return NamedWorldIntel(*seen, name=entry["nom"]) if entry.get("nom") else WorldIntel(*seen)
    except ValueError:  # Un nom que Nebula n'accepte pas.
        return WorldIntel(*seen)


def _fleets(sections, worlds, names, me):
    """Les flottes du joueur, celles des autres, et le chemin de chacune."""
    own, foreign, paths = [], [], []
    for number, entry in _numbered(sections, "F"):
        ident, values = str(number), _numbers(entry.get("f"), 19)
        world, owner = str(values[0]), names.get(values[7])
        if world not in worlds or min(values[1:7]) < 0:
            continue
        if me and values[7] == me:
            own.append(_fleet(ident, values))
        else:
            foreign.append(DetailedFleet(ident, owner, world, values[1], values[2]))
        steps = [str(n) for n in _numbers(entry.get("chemin")) if n]
        if steps:
            paths.append((ident, owner, (*(step if step in worlds else None for step in steps), world)))
    return own, foreign, paths


class _Held:
    """Ce qui peut porter un trésor : où est chaque flotte, et ce que tient le joueur."""

    def __init__(self, viewer, worlds, own, foreign):
        self.viewer = viewer
        self.place = {fleet.id: fleet.world for fleet in (*own, *foreign)}
        self.fleets = {fleet.id for fleet in own}
        self.worlds = {w.id for w in worlds.values() if getattr(w, "details", None) and w.details.owner == viewer}


def _treasures(sections, names, held):
    """Tous les trésors du fichier, et parmi eux ceux que le joueur possède."""
    listing, pieces = [], []
    for number, entry in _numbered(sections, "T"):
        owner, support, holder = (entry.get("t", "") + ",,").split(",")[:3]
        name, owner = entry.get("nom") or f"Trésor {number}", names.get(_numbers(owner)[0])
        holder = str(_numbers(holder)[0])
        on_fleet = support.strip().upper() == "F"
        listing.append((name, owner, f"Flotte {holder}" if on_fleet else f"Monde {holder}"))
        if owner == held.viewer and holder in (held.fleets if on_fleet else held.worlds):
            location = TreasureLocation.FLEET if on_fleet else TreasureLocation.WORLD
            world = held.place[holder] if on_fleet else holder
            pieces.append(OwnTreasure(str(number), name, location, holder, world))
    return listing, pieces
