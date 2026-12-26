"""Lot S1-b (PC6, PC7 ; NBL-D273, NBL-D274, NBL-D282) : barème croisé unique des destructions de `complet/1`.

Un seul module calcule les points de toutes les destructions du tour, par auteur, par classe et par moyen
(NBL-D284). Il n'est appelé que dans `complet/1` : les
autres profils gardent leurs comptes par chaîne, à l'octet près.

Moyens (`MEANS`) : tir de flotte sur une flotte (`tir`), tir de flotte sur les protections d'un monde
(`tir_protections`), tir sur un monde (`tir_monde` : VP et populations, VI et industries), embuscade (`embuscade` :
flottes ou protections qui embusquent), robots lancés, émigrés ou déchargés (`robots`), bombe (`bombe`), populations
détruites en cargaison (`cargaison`). Natures (`NATURES`) : vaisseaux (VC, VT, VI, VP), populations humaines (non
converties ou converties), industries. Un robot détruit n'est pas une destruction (§ VI.2.1 p. 27 : « Les robots ne
comptent pas comme des populations ») ; le pillage, la surpopulation, les trous noirs et les excédents de cargaison
non plus : ils n'ont pas d'entrée. Une population tuée à bord d'une flotte ne coûte rien à son auteur, qui « ne pouvait
pas savoir » (FAQ N03, NBL-D354) ; elle rapporte au Robotron et au Missionnaire en Jihad.

Barème (R02 § VI.1 à VI.7, NBL-D273) :

- Robotron : +2 par vaisseau, population ou industrie détruit (§ VI.5 p. 31), et 200 par bombe larguée ;
- Missionnaire : −1 par vaisseau, population ou industrie détruit (§ VI.4 p. 29) ; +2 au lieu de −1 si la victime est
  la cible de son Jihad, ou, pour un vaisseau ou une population, si la destruction a lieu sur un monde corrompu par
  cette cible (§ VI.4.1, NBL-D64, NBL-D181) ; −100 par bombe, sauf sur un monde possédé par la cible de son Jihad au
  moment du largage (§ VI.4, § VII.1.4 p. 39, NBL-D274) ;
- Empereur, Pirate, Antiquaire, Explorateur, Marchand : −1 par population détruite (« Il perd un point par population
  (convertie ou non convertie) détruite ») et −100 par bombe (§ VII.1.4 p. 39).

Les motifs gardent les noms publiés par les chaînes : `vaisseaux_detruits`, `populations_detruites`,
`industries_detruites` et `bombes_larguees` (Robotron, publiés à chaque tour) ; `destructions_en_combat` et
`destructions_en_jihad` (Missionnaire) ; `populations_detruites` et `bombes_larguees` (autres classes). Ceux du
Missionnaire et des autres classes ne sont publiés que s'ils ne sont pas nuls.
"""
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Optional

MEANS = ("tir", "tir_protections", "tir_monde", "embuscade", "robots", "bombe", "cargaison")
NATURES = ("vaisseaux", "populations", "industries")
TRACE = "bareme"  # Préfixe des traces internes, non publiées : `bareme:<moyen>:<nature>[:jihad]`.
JIHAD_SUFFIX = "jihad"
ROBOTRON_POINTS, JIHAD_POINTS = 2, 2
BOMB_POINTS, BOMB_PENALTY = 200, -100
# Motifs que le barème décide.
MOTIVES = ("vaisseaux_detruits", "populations_detruites", "industries_detruites", "bombes_larguees",
           "destructions_en_combat", "destructions_en_jihad")


@dataclass(frozen=True)
class Destruction:
    """Une destruction du tour : `author` détruit `count` unités de `nature` de `victim` (joueur, ou `None` pour un
    neutre ou des émigrants mêlés), par `means`, sur le monde `site` (monde visé, orbite de la flotte visée, monde de
    l'embuscade). `holy` : destruction en Jihad (NBL-D64), décidée par `holy_destruction`."""
    author: str
    means: str
    nature: str
    count: int
    victim: Optional[str]
    site: str
    holy: bool = False

    def __post_init__(self):
        if self.means not in MEANS or self.nature not in NATURES or type(self.count) is not int or self.count < 1:
            raise ValueError("destruction_invalide")


@dataclass(frozen=True)
class Drop:
    """Une bombe larguée : `author` la largue sur `site`, possédé par `owner` au moment du largage. `corrupted` : la
    cible du Jihad de l'auteur a corrompu ce monde."""
    author: str
    site: str
    owner: Optional[str]
    corrupted: bool = False


def holy_destruction(entry: Destruction, role: Optional[str], aims: Mapping[str, str],
                     corrupted: Callable[[str, str], bool]) -> bool:
    """NBL-D64, NBL-D181 : destruction d'un Missionnaire en Jihad. `aims` : cible du Jihad de chaque Missionnaire ;
    `corrupted(cible, monde)` dit si le monde est corrompu par la cible. Une industrie d'un tiers sur un monde
    corrompu reste ordinaire (§ VI.4.1 : « vaisseaux et populations » seulement)."""
    aim = aims.get(entry.author)
    if role != "missionnaire" or aim is None:
        return False
    if entry.victim == aim:
        return True
    if entry.means in ("tir", "embuscade"):
        return False  # NBL-D462 (code d'origine) : un vaisseau d'une flotte ne compte que si elle est à la cible.
    return entry.nature != "industries" and corrupted(aim, entry.site)


def bomb_penalized(drop: Drop, role: Optional[str], aims: Mapping[str, str]) -> bool:
    """NBL-D274, NBL-D456 : la bombe d'un Missionnaire sur un monde possédé ou corrompu par la cible de son Jihad ne
    coûte pas 100 points."""
    return not (role == "missionnaire" and drop.author in aims
                and (drop.corrupted or aims[drop.author] == drop.owner))


def trace_kind(entry: Destruction) -> str:
    return ":".join((TRACE, entry.means, entry.nature) + ((JIHAD_SUFFIX,) if entry.holy else ()))


def parse_trace(kind: str) -> Optional[tuple]:
    """(moyen, nature, en Jihad) d'une trace `bareme:…`, ou `None` pour un autre évènement ; `ValueError` si la
    trace est mal formée."""
    if not isinstance(kind, str) or not kind.startswith(TRACE + ":"):
        return None
    parts = kind.split(":")
    if len(parts) not in (3, 4) or parts[1] not in MEANS or parts[2] not in NATURES or (
            len(parts) == 4 and parts[3] != JIHAD_SUFFIX):
        raise ValueError("trace_de_bareme_invalide")
    return parts[1], parts[2], len(parts) == 4


def tally(entries: Iterable[Destruction]) -> Counter:
    """Comptes par (auteur, moyen, nature, en Jihad) : le détail par auteur et par moyen du barème."""
    out = Counter()
    for e in entries:
        out[(e.author, e.means, e.nature, e.holy)] += e.count
    return out


def destruction_motives(entries: Iterable[Destruction], drops: Iterable[Drop], roles: Mapping[str, str],
                        aims: Mapping[str, str]) -> dict:
    """Motifs du barème par joueur, `{joueur: {motif: points}}`, dans l'ordre de `MOTIVES` ; seuls figurent les motifs
    publiés (toujours ceux du Robotron, sinon les motifs non nuls). Les entrées portent déjà leur décision de Jihad."""
    counts = {p: Counter() for p in roles}
    for e in entries:
        if e.means == "cargaison":
            continue  # NBL-D441 : ce qui meurt à bord d'une flotte ne rapporte et ne coûte rien, à aucune classe.
        role = roles[e.author]
        c = counts[e.author]
        if role == "robotron":
            c[{"vaisseaux": "vaisseaux_detruits", "populations": "populations_detruites",
               "industries": "industries_detruites"}[e.nature]] += ROBOTRON_POINTS * e.count
        elif role == "missionnaire":
            if e.nature == "industries":
                continue  # NBL-D457 (code d'origine) : une industrie détruite ne lui rapporte et ne lui coûte rien.
            if e.holy:
                c["destructions_en_jihad"] += JIHAD_POINTS * e.count
            else:
                c["destructions_en_combat"] -= e.count
        elif e.nature == "populations":
            c["populations_detruites"] -= e.count
    for d in drops:
        role = roles[d.author]
        if role == "robotron":
            counts[d.author]["bombes_larguees"] += BOMB_POINTS
        elif bomb_penalized(d, role, aims):
            counts[d.author]["bombes_larguees"] += BOMB_PENALTY
    out = {}
    for player, role in roles.items():
        c = counts[player]
        if role == "robotron":
            out[player] = {m: c[m] for m in ("vaisseaux_detruits", "populations_detruites", "bombes_larguees",
                                             "industries_detruites")}
        else:
            out[player] = {m: c[m] for m in MOTIVES if c[m]}
    return out
