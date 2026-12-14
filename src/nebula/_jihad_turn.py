"""Lot M7 : le Jihad du Missionnaire (R02 § VI.4 et § VI.4.1 p. 29, § VIII.1 pp. 46–47).

Registre privé de l'instantané et du résultat : le Jihad de chaque Missionnaire
(cible et tour de déclaration, NBL-D62) et, monde par monde, les compteurs qui
disent s'il est corrompu (premier propriétaire et tours de possession cumulés,
NBL-D65). Ce module n'importe pas le moteur : il est partagé par la résolution,
le dépôt et la projection des rapports.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Mapping, Optional

from ._combat_turn import _ATTACK, fire_may_deplete

# R02 § VI.4.1 p. 29.
JIHAD_ATTACK_BONUS = 4  # « il dispose de +4 en ATT contre son ennemi, quel que soit son niveau d'ATT »
JIHAD_POINTS = 2  # « 2 points par population ou vaisseau ennemi ou industrie détruit »
JIHAD_CHANGE_DELAY = 5  # « Le missionnaire peut changer son Jihad 5 tours après l'avoir déclaré »
CORRUPTION_TURNS = 5  # « L'ennemi a possédé 5 tours ou plus le monde (pas forcément consécutivement) »


@dataclass(frozen=True)
class Jihad:
    """Jihad actif d'un Missionnaire : cible et tour de la déclaration (NBL-D62)."""

    missionary: str
    target: str
    declared: int


@dataclass(frozen=True)
class WorldRecord:
    """Compteurs de corruption d'un monde (NBL-D65).

    `first_owner` est le premier propriétaire connu du registre ; `possession`
    donne, par joueur trié, le nombre de mises au point où il possédait le monde.
    """

    world: str
    first_owner: Optional[str]
    possession: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class JihadLedger:
    jihads: tuple[Jihad, ...] = ()  # Triés par Missionnaire, un seul Jihad chacun.
    worlds: tuple[WorldRecord, ...] = ()  # Triés par monde, seulement les mondes ayant un historique.


class JihadLedgerError(ValueError):
    """Registre du Jihad incohérent."""


def seed_jihad_ledger(worlds) -> JihadLedger:
    """NBL-D65 : registre au lancement du profil.

    Chaque monde possédé a son propriétaire actuel pour premier propriétaire ;
    aucun Jihad et aucun tour de possession compté. Exact au tour 1 de
    `provision_pilot` (mondes de départ) ; sur un instantané en cours de partie,
    le passé que l'instantané ne porte pas est écrasé : propriétaire actuel
    déclaré premier propriétaire, monde neutre sans historique (limite de D65).
    """
    return JihadLedger((), tuple(WorldRecord(w.id, w.owner) for w in sorted(worlds, key=lambda w: w.id)
                                 if w.owner is not None))


def _label(value) -> bool:
    return type(value) is str and bool(value.strip())


def check_jihad_ledger(ledger, roles: Mapping[str, str], worlds: Mapping[str, object], *, last_turn: int) -> None:
    """Invariants du registre ; `last_turn` est le dernier tour de déclaration admis."""
    if type(ledger) is not JihadLedger or type(ledger.jihads) is not tuple or type(ledger.worlds) is not tuple:
        raise JihadLedgerError("registre_jihad_invalide")
    missionaries = []
    for jihad in ledger.jihads:
        if (type(jihad) is not Jihad or roles.get(jihad.missionary) != "missionnaire"
                or not _label(jihad.target) or jihad.target not in roles or jihad.target == jihad.missionary
                or type(jihad.declared) is not int or not 1 <= jihad.declared <= last_turn):
            raise JihadLedgerError("jihad_invalide")
        missionaries.append(jihad.missionary)
    if missionaries != sorted(set(missionaries)):
        raise JihadLedgerError("jihads_non_tries_ou_multiples")
    idents = []
    for record in ledger.worlds:
        if (type(record) is not WorldRecord or not _label(record.world) or record.world not in worlds
                or record.first_owner is not None and record.first_owner not in roles
                or type(record.possession) is not tuple):
            raise JihadLedgerError("compteurs_de_corruption_invalides")
        holders = []
        for entry in record.possession:
            if (type(entry) is not tuple or len(entry) != 2 or entry[0] not in roles
                    or type(entry[1]) is not int or entry[1] < 1):
                raise JihadLedgerError("compteurs_de_corruption_invalides")
            holders.append(entry[0])
        if holders != sorted(set(holders)) or record.first_owner is None and not holders:
            raise JihadLedgerError("compteurs_de_corruption_invalides")
        idents.append(record.world)
    if idents != sorted(set(idents)):
        raise JihadLedgerError("compteurs_de_corruption_non_tries")
    known = {record.world: record for record in ledger.worlds}
    for ident, world in worlds.items():
        if getattr(world, "owner", None) is not None and (ident not in known or known[ident].first_owner is None):
            # Tout monde possédé a déjà un premier propriétaire : au lancement, à sa prise.
            raise JihadLedgerError("premier_proprietaire_manquant")


def jihad_targets(ledger: Optional[JihadLedger]) -> dict[str, str]:
    return {} if ledger is None else {j.missionary: j.target for j in ledger.jihads}


def declaration_refusal(ledger: JihadLedger, roles: Mapping[str, str], turn: int,
                        author: str, target) -> Optional[str]:
    """NBL-D62 : même règle au dépôt et à la résolution, sur le registre d'ouverture."""
    if roles.get(author) != "missionnaire":
        return "jihad_reserve_au_missionnaire"
    if not _label(target) or target not in roles or target == author:
        return "cible_de_jihad_invalide"
    current = next((j for j in ledger.jihads if j.missionary == author), None)
    if current is None:
        return None
    if current.target == target:
        return "jihad_deja_declare_a_cette_cible"
    if turn < current.declared + JIHAD_CHANGE_DELAY:
        return "changement_de_jihad_trop_tot"
    return None


def change_allowed_from(jihad: Jihad) -> int:
    """Premier tour où une nouvelle déclaration est admise (NBL-D62)."""
    return jihad.declared + JIHAD_CHANGE_DELAY


def jihad_conflicts(orders, action) -> tuple[tuple[str, ...], ...]:
    """Un seul ordre « J:j » par Missionnaire et par tour."""
    by_author = defaultdict(list)
    for order in orders:
        if order.action is action:
            by_author[order.player].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_author.values() if len(ids) > 1))


def declare(ledger: JihadLedger, author: str, target: str, turn: int) -> JihadLedger:
    """La nouvelle déclaration annule la précédente (« un seul Jihad à la fois »)."""
    jihads = {j.missionary: j for j in ledger.jihads}
    jihads[author] = Jihad(author, target, turn)
    return JihadLedger(tuple(jihads[k] for k in sorted(jihads)), ledger.worlds)


def is_corrupted(record: Optional[WorldRecord], owner: Optional[str], player: Optional[str]) -> bool:
    """R02 § VI.4.1 : premier capteur, propriétaire actuel, ou 5 tours de possession cumulés."""
    if player is None:
        return False
    if owner == player:
        return True
    if record is None:
        return False
    return record.first_owner == player or dict(record.possession).get(player, 0) >= CORRUPTION_TURNS


def corruption_index(ledger: Optional[JihadLedger]) -> dict[str, WorldRecord]:
    return {} if ledger is None else {record.world: record for record in ledger.worlds}


def settle_counters(ledger: JihadLedger, worlds, events) -> JihadLedger:
    """Mise au point (R02 § VIII.1 p. 47 : « On augmente les compteurs (possession, corruption de mondes) »).

    Chaque monde possédé dans l'état final ajoute un tour au compteur de son
    propriétaire. Un monde sans premier propriétaire reçoit le premier preneur
    des événements de capture du tour, sinon son propriétaire final (NBL-D65).
    """
    records = {record.world: record for record in ledger.worlds}
    first_takers = {}
    for event in events:
        if event.kind in ("capture_emigration", "capture_ordinaire", "capture_conversion") and event.player:
            first_takers.setdefault(event.subject, event.player)
    for world in worlds:
        if world.owner is None:
            continue
        record = records.get(world.id, WorldRecord(world.id, None))
        first = record.first_owner
        if first is None:
            first = first_takers.get(world.id, world.owner)
        counts = Counter(dict(record.possession))
        counts[world.owner] += 1
        records[world.id] = WorldRecord(world.id, first, tuple(sorted(counts.items())))
    return JihadLedger(ledger.jihads, tuple(records[k] for k in sorted(records)))


def jihad_awards(destructions, roles: Mapping[str, str], targets: Mapping[str, str],
                 corrupted_sites, uncorrupted=()) -> tuple[Counter, tuple, tuple]:
    """NBL-D64 : +2 points par vaisseau détruit en Jihad ; sépare les destructions de D59.

    `destructions` : sextuplets (auteur, unité, joueur visé, cible, nombre,
    monde du tir) ; `corrupted_sites(auteur, monde)` dit si le monde du tir (le
    monde visé, ou l'orbite de la flotte visée au poids 14) est corrompu par la
    cible du Jihad de l'auteur. Le monde est porté par la destruction : il
    n'est jamais déduit de l'identifiant de la cible, qu'une flotte peut
    partager avec un monde. Une destruction
    en Jihad ne coûte jamais le point de pénalité de D59. Rend les gains, les
    destructions ordinaires (pour D59) et les destructions en Jihad.

    `uncorrupted` : identités (`id`) des destructions que le monde corrompu ne
    couvre pas (industries d'un monde par « F_f * I », R02 § VI.4.1 : le +2 du
    monde corrompu ne vaut que pour « vaisseaux et populations », NBL-D181) ;
    elles ne rapportent +2 que si le joueur visé est la cible du Jihad.
    """
    gains, rest, holy = Counter(), [], []
    for entry in destructions:
        author, _, victim, _, count, site = entry
        aim = targets.get(author)
        if (count and roles.get(author) == "missionnaire" and aim is not None
                and (victim == aim or (id(entry) not in uncorrupted and corrupted_sites(author, site)))):
            gains[author] += JIHAD_POINTS * count
            holy.append(entry)
        else:
            rest.append(entry)
    return gains, tuple(rest), tuple(holy)


def jihad_fire_may_deplete(shooters, attack: int, total: int, defence: Optional[int]) -> bool:
    """NBL-D63 : le tir en Jihad peut-il, au pire cas, vider la flotte visée ?

    Garde du dépôt (code `tir_en_jihad_destruction_complete_hors_tranche`) : la
    base refuse à la résolution une flotte vidée par un tir
    (`combat_flotte_detruite_hors_tranche`, `fuite_flotte_detruite_hors_tranche`),
    et le +4 peut vider une flotte que M6 laisserait en vie. `shooters` donne
    les (VC, VT) des flottes du Missionnaire qui tirent sur la flotte, `attack`
    son ATT au plus haut ce tour, `total` la taille publiée de la flotte visée
    et `defence` le DEF publié de sa cible, `None` s'il ne le connaît pas.

    Même formule que la résolution (R02 § VII.1.2 p. 37, NBL-D11 pour plusieurs
    flottes du même tireur) : puissance exacte avec le +4, un seul arrondi.
    Pire cas pour la cible : DEF 1 s'il est inconnu, le plus fort des
    coefficients VC et VT (70), cargaison pleine (coefficient doublé) et pas de
    fuite (qui divise la défense par deux).
    """
    return fire_may_deplete(shooters, min(attack + JIHAD_ATTACK_BONUS, len(_ATTACK) - 1), total, defence)
