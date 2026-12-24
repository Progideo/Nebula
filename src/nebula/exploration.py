"""Faits et mémoire de découverte de l'Explorateur, sans publication."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional


def _world_ids(values):
    if (type(values) is not frozenset
            or any(type(ident) is not str or not ident.strip() for ident in values)):
        raise ValueError("identifiants_exploration_invalides")


@dataclass(frozen=True)
class ExplorationMemory:
    localized: frozenset[str] = frozenset()
    observed: frozenset[str] = frozenset()

    def __post_init__(self):
        _world_ids(self.localized)
        _world_ids(self.observed)
        if not self.observed <= self.localized:
            raise ValueError("observation_sans_localisation")


@dataclass(frozen=True)
class Discovery:
    memory: ExplorationMemory
    localized: frozenset[str]
    observed: frozenset[str]

    @property
    def localization_points(self) -> int:
        return 20 * len(self.localized)


def _exploration_presences(players, worlds, fleets):
    """Index des présences éligibles, limité aux joueurs demandés."""
    present = {player: set() for player in players}
    ordinary = {world.id: world for world in worlds if world.kind == "ordinaire"}
    for world in ordinary.values():
        if world.owner in present and (world.vi or world.vp):
            present[world.owner].add(world.id)
    for fleet in fleets:
        if fleet.owner in present and fleet.world in ordinary and (fleet.vc or fleet.vt):
            present[fleet.owner].add(fleet.world)
    return {player: frozenset(sites) for player, sites in present.items()}


def exploration_presence(player: str, worlds, fleets) -> frozenset[str]:
    """Présence finale dans un instantané, pas une vue du joueur."""
    if type(player) is not str or not player.strip():
        raise ValueError("joueur_exploration_invalide")
    return _exploration_presences((player,), worlds, fleets)[player]


def discover(memory: ExplorationMemory, mentioned: frozenset[str], present: frozenset[str]) -> Discovery:
    """Sépare les nouveaux mondes publiables des premières présences finales."""
    if type(memory) is not ExplorationMemory:
        raise ValueError("memoire_exploration_invalide")
    _world_ids(mentioned)
    _world_ids(present)
    if not present <= mentioned:
        raise ValueError("presence_sans_localisation_publiable")
    return Discovery(
        ExplorationMemory(memory.localized | mentioned, memory.observed | present),
        mentioned - memory.localized,
        present - memory.observed,
    )


def observation_points(previous_count: int) -> int:
    """Barème pour un compteur antérieur attesté (R02, complété par R99)."""
    if type(previous_count) is not int or previous_count < 0:
        raise ValueError("compteur_exploration_invalide")
    return max(0, 40 - 10 * previous_count)


@dataclass(frozen=True)
class ObservationAward:
    scores: tuple[tuple[str, int], ...]
    increments: tuple[tuple[str, int], ...]


def award_simultaneous_observations(
    previous_counts: Mapping[str, int], first_observations: Mapping[str, frozenset[str]],
) -> ObservationAward:
    """D30 : le même compteur antérieur sert à tous les observateurs du tour."""
    if not isinstance(previous_counts, Mapping) or not isinstance(first_observations, Mapping):
        raise ValueError("observations_simultanees_invalides")
    _world_ids(frozenset(previous_counts))
    _world_ids(frozenset(first_observations))
    rate = {ident: observation_points(count) for ident, count in previous_counts.items()}
    scores, increments = [], Counter()
    for player, worlds in sorted(first_observations.items()):
        _world_ids(worlds)
        if not worlds <= rate.keys():
            raise ValueError("compteur_exploration_absent")
        scores.append((player, sum(rate[ident] for ident in worlds)))
        increments.update(worlds)
    return ObservationAward(tuple(scores), tuple(sorted(increments.items())))


@dataclass(frozen=True)
class ExplorationFacts:
    memory: ExplorationMemory
    mentioned: frozenset[str]
    present: frozenset[str]


@dataclass(frozen=True)
class ExplorationInput:
    """Mémoire privée et mentions du tour déjà autorisées pour ce joueur."""
    memory: ExplorationMemory
    mentioned: frozenset[str]


@dataclass(frozen=True)
class ExplorerTurnDiscovery:
    player: str
    discovery: Discovery
    observation_points: int


@dataclass(frozen=True)
class ExplorationTurn:
    players: tuple[ExplorerTurnDiscovery, ...]
    next_counts: tuple[tuple[str, int], ...]


def settle_exploration(
    previous_counts: Mapping[str, int], facts: Mapping[str, ExplorationFacts],
) -> ExplorationTurn:
    """Bilan privé des découvertes, sur faits filtrés et compteurs après les MEVA."""
    if (not isinstance(facts, Mapping) or
            any(type(entry) is not ExplorationFacts for entry in facts.values())):
        raise ValueError("faits_exploration_invalides")
    _world_ids(frozenset(facts))
    discoveries = {
        player: discover(entry.memory, entry.mentioned, entry.present)
        for player, entry in facts.items()
    }
    award = award_simultaneous_observations(
        previous_counts, {player: discovery.observed for player, discovery in discoveries.items()},
    )
    increments = dict(award.increments)
    return ExplorationTurn(
        tuple(ExplorerTurnDiscovery(player, discoveries[player], score) for player, score in award.scores),
        tuple((world, previous_counts[world] + increments.get(world, 0)) for world in sorted(previous_counts)),
    )


def settle_exploration_from_final_state(
    previous_counts: Mapping[str, int], inputs: Mapping[str, ExplorationInput], *, worlds, fleets,
) -> ExplorationTurn:
    """Compose le bilan privé depuis un seul état final, sans choisir les mentions."""
    if (not isinstance(inputs, Mapping) or
            any(type(entry) is not ExplorationInput for entry in inputs.values())):
        raise ValueError("entrees_exploration_invalides")
    _world_ids(frozenset(inputs))
    present = _exploration_presences(inputs, worlds, fleets)
    return settle_exploration(previous_counts, {
        player: ExplorationFacts(entry.memory, entry.mentioned, present[player])
        for player, entry in inputs.items()
    })


@dataclass(frozen=True)
class ExplorerLedgerEntry:
    """Mémoire privée d'un Explorateur, listes triées pour le stockage."""
    player: str
    localized: tuple[str, ...]
    observed: tuple[str, ...]


@dataclass(frozen=True)
class StartPotential:
    """PE d'un monde de départ et son titulaire de création (D33, D34)."""
    world: str
    initial_owner: str
    pe: int


@dataclass(frozen=True)
class ExplorationLedger:
    """État privé d'exploration porté par l'instantané, jamais projeté tel quel.

    `counts` donne le compteur brut E (D31) de chaque monde ordinaire.
    """
    explorers: tuple[ExplorerLedgerEntry, ...]
    counts: tuple[tuple[str, int], ...]
    starts: tuple[StartPotential, ...]


@dataclass(frozen=True)
class MevaLedger(ExplorationLedger):
    """Registre du profil MEVA : VC de population déjà appliqués par monde.

    `growth` liste, triés, les mondes ayant reçu au moins un effet P
    (R02 § VI.6.2 : +2,5 % de croissance par VC, de façon permanente).
    Le maximum de population (+5 par VC) est porté par le monde lui-même.
    """
    growth: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class MevaMinesLedger(MevaLedger):
    """Registre du profil `explorateur-meva-mines/1` (T09z-e).

    `mining` liste, triés par monde, les triplets (monde, propriétaire,
    avance) des mondes possédés dont le compteur de possession a été avancé
    par des effets CM (R02 § VI.6.2 : trois tours par VC, NBL-D37). Sur un
    monde de capacité nulle, l'avance est le compteur lui-même (R02, M_55).
    L'entrée disparaît si le monde change de propriétaire (NBL-D42). Dans
    `complet/1` (NBL-D390), un monde neutre en a une aussi (propriétaire
    `None`) et le preneur garde l'avance qui n'a pas encore servi.
    """
    mining: tuple[tuple[str, Optional[str], int], ...] = ()


def _sorted_ids(values) -> bool:
    return (type(values) is tuple and all(type(v) is str and v.strip() for v in values)
            and list(values) == sorted(set(values)))


def check_ledger(ledger, *, explorers, ordinary_worlds, players, worlds=None, meva=False,
                 mines=False, owners=None, neutral=False) -> None:
    """Refuse un registre incomplet, désordonné ou incohérent avec l'instantané.

    `owners`, fourni avec `mines`, donne le propriétaire de chaque monde.
    `neutral` (NBL-D390) : un monde neutre peut garder une avance minière.
    """
    expected = MevaMinesLedger if mines else MevaLedger if meva else ExplorationLedger
    if type(ledger) is not expected:
        raise ValueError("registre_exploration_invalide")
    entries, counts, starts = ledger.explorers, ledger.counts, ledger.starts
    if (type(entries) is not tuple or any(type(e) is not ExplorerLedgerEntry for e in entries)
            or [e.player for e in entries] != sorted(explorers)
            or any(not _sorted_ids(e.localized) or not _sorted_ids(e.observed)
                   or not set(e.observed) <= set(e.localized)
                   or not set(e.observed) <= set(ordinary_worlds)
                   or worlds is not None and not set(e.localized) <= set(worlds) for e in entries)):
        raise ValueError("memoire_exploration_invalide")
    if (type(counts) is not tuple or any(type(item) is not tuple or len(item) != 2 for item in counts)
            or [ident for ident, _ in counts] != sorted(ordinary_worlds)
            or any(type(value) is not int or value < 0 for _, value in counts)):
        raise ValueError("compteurs_exploration_invalides")
    if (type(starts) is not tuple or any(type(s) is not StartPotential for s in starts)
            or [s.world for s in starts] != sorted({s.world for s in starts})
            or any(s.world not in ordinary_worlds or s.initial_owner not in players
                   or type(s.pe) is not int or s.pe < 0 for s in starts)):
        raise ValueError("departs_exploration_invalides")
    if meva:
        growth = ledger.growth
        if (type(growth) is not tuple or any(type(item) is not tuple or len(item) != 2 for item in growth)
                or [ident for ident, _ in growth] != sorted({ident for ident, _ in growth})
                or any(ident not in ordinary_worlds or type(value) is not int or not 1 <= value <= 8
                       for ident, value in growth)):
            raise ValueError("croissance_meva_invalide")
    if mines:
        mining = ledger.mining
        if (type(mining) is not tuple or any(type(item) is not tuple or len(item) != 3 for item in mining)
                or [ident for ident, _, _ in mining] != sorted({ident for ident, _, _ in mining})
                or any(ident not in ordinary_worlds or owner not in players and not (neutral and owner is None)
                       or owners is None or owners.get(ident) != owner
                       or type(advance) is not int or advance < 1
                       for ident, owner, advance in mining)):
            raise ValueError("avance_miniere_meva_invalide")


def ledger_memory(entry: ExplorerLedgerEntry) -> ExplorationMemory:
    return ExplorationMemory(frozenset(entry.localized), frozenset(entry.observed))


def seed_exploration_ledger(players, worlds, fleets, reports, *, meva=False, mines=False) -> ExplorationLedger:
    """D33 : amorce du tour zéro, sans point ni compteur.

    Chaque Explorateur mémorise comme localisés les mondes de son rapport du
    tour zéro et comme observés son départ et ceux où il a déjà une présence
    recevable.
    Les compteurs E valent 0 et le PE de chaque départ commence à 0. Le
    titulaire d'un départ est le propriétaire du monde à la création.
    """
    by_player = {}
    for report in reports:
        knowledge = report.knowledge
        if knowledge.turn != 0 or knowledge.player in by_player:
            raise ValueError("rapports_du_tour_zero_invalides")
        by_player[knowledge.player] = frozenset(item.id for item in knowledge.worlds)
    explorers = sorted(p.id for p in players if p.role == "explorateur")
    if any(player not in by_player for player in explorers):
        raise ValueError("rapports_du_tour_zero_invalides")
    presences = _exploration_presences(explorers, worlds, fleets)
    homes = {}
    for world in worlds:
        if world.kind == "ordinaire" and world.owner is not None:
            homes.setdefault(world.owner, set()).add(world.id)
    entries = []
    for player in explorers:
        localized = by_player[player]
        # D33 : le départ ne rapportera jamais d'observation, même sans flotte.
        observed = presences[player] | frozenset(homes.get(player, ()))
        if not observed <= localized:
            raise ValueError("presence_sans_localisation_publiable")
        entries.append(ExplorerLedgerEntry(player, tuple(sorted(localized)), tuple(sorted(observed))))
    ordinary = sorted(w.id for w in worlds if w.kind == "ordinaire")
    starts = sorted((w.id, w.owner) for w in worlds if w.kind == "ordinaire" and w.owner is not None)
    # T09z-e : aucune avance minière avant le premier poids 12.
    return (MevaMinesLedger if mines else MevaLedger if meva else ExplorationLedger)(
        tuple(entries), tuple((ident, 0) for ident in ordinary),
        tuple(StartPotential(world, owner, 0) for world, owner in starts),
    )
