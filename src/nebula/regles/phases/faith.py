"""Convertis et conflits de Foi : morts et martyrs, déconversion par les PC (poids 9), conversion (poids 15)."""

from collections import Counter, defaultdict
from dataclasses import replace
from types import MappingProxyType

from ..combat_turn import split_cargo_loss, split_grouped_loss
from ..conversion import resolve_faith, round_converts
from ..orders import Action
from ..result import Event
from ..world_fire_turn import is_martyrdom

# Tués par des robots (poids 5 et 14) ou par une bombe (poids 14) : nom du moyen dans les évènements de Foi.
FAITH_KILLS = MappingProxyType({"populations_tuees": "robots", "populations_tuees_par_bombe": "bombe"})


def faiths_present(ident, converts, contested=MappingProxyType({})) -> Counter:
    """Convertis de chaque Foi sur un monde.

    Plusieurs Foi ne se côtoient que pendant le poids 5, où `contested` les garde jusqu'à leur conflit.
    """
    if ident in contested:
        return Counter(contested[ident])
    if ident in converts:
        faith, count = converts[ident]
        return Counter({faith: count})
    return Counter()


def store_faiths(ident, present, converts, contested=None) -> None:
    """Range les convertis restants d'un monde : une Foi dans `converts`, plusieurs dans `contested`."""
    converts.pop(ident, None)
    if contested:
        contested.pop(ident, None)
    left = Counter({faith: count for faith, count in present.items() if count})
    if len(left) > 1:
        contested[ident] = left
    elif left:
        converts[ident] = next(iter(left.items()))


def split_faith_loss(lost, present) -> Counter:
    """Partage `lost` convertis tués entre les Foi présentes, au prorata et aux plus forts restes (NBL-D334).

    À égalité : la Foi qui a le plus de convertis, puis l'ordre des joueurs.
    """
    total = sum(present.values())
    if not lost:
        return Counter()
    shares = {faith: divmod(lost * count, total) for faith, count in present.items() if count}
    taken = Counter({faith: whole for faith, (whole, _) in shares.items()})
    order = sorted(shares, key=lambda faith: (-shares[faith][1], -present[faith], faith))
    for faith in order[:lost - sum(taken.values())]:
        taken[faith] += 1
    return +taken


def bomb_shares(droppers, totals) -> tuple:
    """Part de chaque joueur dans les destructions d'un monde bombé plusieurs fois (NBL-D239).

    `droppers` : `[(flotte, joueur)]` ; `totals` : `{nature: destructions}`. Chaque nature se partage à parts égales
    entre les flottes, puis les parts d'un même joueur s'additionnent. Rend `((joueur, première flotte, {nature:
    part}), …)` dans l'ordre des premières flottes.
    """
    fleets = sorted(droppers)
    split = {kind: split_grouped_loss(count, tuple((fleet, 1) for fleet, _ in fleets)) if count else {}
             for kind, count in totals.items()}
    shares = {}
    for fleet, player in fleets:
        if player not in shares:
            shares[player] = (player, fleet, dict.fromkeys(totals, 0))
        for kind in totals:
            shares[player][2][kind] += split[kind].get(fleet, 0)
    return tuple(shares.values())


def faith_death_events(kills, humans, present, droppers, aims) -> list:
    """Convertis d'un monde tués par des robots ou des bombes, et martyrs (NBL-D334, NBL-D336).

    `kills` : évènements de populations tuées d'un même monde et d'une même étape ; `humans` : habitants avant eux ;
    `present` : `{Foi: convertis}`, modifié sur place ; `droppers` : `[(flotte, joueur)]` des bombes du monde.
    Un martyr est un converti tué par un autre joueur qui n'est pas la cible du Jihad de sa Foi (R02 § VI.4 p. 29).
    """
    held = sum(present.values())
    means, phase, ident = FAITH_KILLS[kills[0].kind], kills[0].phase, kills[0].subject
    lost = split_cargo_loss(sum(event.amount for event in kills), humans - held, held)[1]
    if means == "bombe":
        parts = [(player, part["converts"]) for player, _, part in bomb_shares(droppers, {"converts": lost})]
    else:
        parts = [(kills[0].player, lost)]
    found = []
    for author, count in parts:
        taken = split_faith_loss(count, present)
        present.subtract(taken)
        for faith, dead in sorted(taken.items()):
            found.append(Event(phase, f"convertis_tues_par_{means}", ident, author, faith, dead))
            if is_martyrdom(faith, author, aims):
                found.append(Event(phase, f"martyrs_{means}", ident, faith, author, dead))
    return found


def apply_faith_deaths(turn, start, humans, contested=None) -> None:
    """Retire les convertis parmi les tués des évènements `turn.events[start:]`, monde par monde.

    `humans` : `{monde: population humaine avant ces tués}` ; `contested` : voir `faiths_present`.
    """
    contested = {} if contested is None else contested
    kills, droppers = defaultdict(list), defaultdict(list)
    for event in turn.events[start:]:
        if event.kind in FAITH_KILLS:
            kills[event.subject].append(event)
        elif event.kind == "largage_bombe":
            droppers[event.target].append((event.subject, event.player))
    for ident, found in kills.items():
        present = faiths_present(ident, turn.converts, contested)
        if not present:
            continue
        deaths = faith_death_events(found, humans[ident], present, droppers[ident], turn.aims)
        store_faiths(ident, present, turn.converts, contested)
        turn.events.extend(deaths)
        for event in deaths:
            if event.kind.startswith("martyrs_"):
                turn.martyrs[event.player] += event.amount


def settle_contested_arrival(turn, ident, present) -> None:
    """Des convertis de plusieurs Foi réunis par une arrivée se départagent aussitôt (NBL-D474)."""
    conflict = resolve_faith(present, sum(present.values()), turn.key("5", "conflit_de_foi", ident), turn.draw)
    turn.event("5", "conflit_de_foi", ident, conflict.winner, amount=conflict.converts)
    record_lost_converts(turn, "5", ident, conflict.winner, present)
    turn.converts[ident] = (conflict.winner, conflict.converts)


def record_lost_converts(turn, phase, ident, winner, present) -> None:
    """Les convertis des Foi perdantes redeviennent des non-convertis."""
    for loser in sorted(present):
        if loser != winner and present[loser]:
            turn.event(phase, "convertis_perdus", ident, loser, winner, present[loser])


def unload_pc(turn) -> None:
    """Poids 9 : les MP déchargées en PC déconvertissent, avec une chance sur deux chacune (R02 § VI.4.3 p. 31).

    Elles sont consommées, sur n'importe quel monde (NBL-D56).
    """
    by_world = defaultdict(list)
    for order in turn.orders:
        if order.action is not Action.UNLOAD_PC:
            continue
        fleet = turn.fleets[order.subject]
        amount = fleet.cargo_mp if order.amount is None else min(order.amount, fleet.cargo_mp)
        if not amount:
            turn.outcome(order, "aucun_pc_a_decharger")
            continue
        turn.fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp - amount)
        turn.outcome(order)
        turn.event("9", "dechargement_pc", fleet.id, order.player, fleet.world, amount)
        by_world[fleet.world].append((fleet.id, order.player, amount))
    for ident, unloads in sorted(by_world.items()):
        deconvert(turn, ident, sorted(unloads))


def deconvert(turn, ident, unloads) -> None:
    """Un tirage par PC tant qu'il reste des convertis ; les PC suivants sont perdus sans tirage."""
    faith, count = turn.converts.pop(ident, (None, 0))
    left, rank = count, 0
    for fleet, player, amount in unloads:
        effective = 0
        for _ in range(amount):
            if not left:
                break
            if turn.draw(turn.key("9", "deconversion", ident, rank), 2) == 0:
                left -= 1
                effective += 1
            rank += 1
        if effective:
            turn.event("9", "pc_efficaces", fleet, player, ident, effective)  # Non publié : points du Marchand.
    if left < count:
        turn.event("9", "deconversion", ident, faith, amount=count - left)
    if left:
        turn.converts[ident] = (faith, left)


def conversion(turn) -> None:
    """Après les combats : les Missionnaires convertissent (R02 § VI.4.2 pp. 30–31).

    Chaque converti, chaque VC d'une flotte en guerre et chaque VP d'un monde du Missionnaire (NBL-D355) convertit un
    quart d'habitant. Un robot ne se convertit pas (NBL-D335).
    """
    for ident, units in sorted(missionary_units(turn).items()):
        world = turn.worlds[ident]
        if ident not in turn.robotized and world.kind == "ordinaire" and world.population:
            convert_world(turn, world, units)


def missionary_units(turn) -> dict[str, Counter]:
    """`{monde: {Foi: unités qui convertissent}}`."""
    units = defaultdict(Counter)
    faiths = {player.id for player in turn.players.values() if player.role == "missionnaire"}
    for ident, (faith, count) in turn.converts.items():
        units[ident][faith] += count
    for fleet in turn.fleets.values():
        if fleet.owner in faiths and not fleet.peaceful and fleet.vc:
            units[fleet.world][fleet.owner] += fleet.vc
    for world in turn.worlds.values():
        if world.owner in faiths and world.vp and world.population:
            units[world.id][world.owner] += world.vp
    return units


def convert_world(turn, world, units) -> None:
    """Fait croître chaque Foi du monde, puis les départage : seule la gagnante garde des convertis."""
    ident = world.id
    present = faiths_present(ident, turn.converts)
    reached = {}
    for faith, count in sorted(units.items()):
        gained = count // 4
        if len(units) > 1 or present[faith] + gained < world.population:
            # Le tirage de l'arrondi ne se fait pas quand la seule Foi convertit déjà tout le monde.
            key = turn.key("conversion", "arrondi_conversion", f"{ident}:{faith}")
            gained, _ = round_converts(count, key, turn.draw)
        if present[faith] + gained:
            reached[faith] = present[faith] + gained
    if not reached:
        return
    result = resolve_faith(reached, world.population, turn.key("conversion", "conflit_de_foi", ident), turn.draw)
    winner, count = result.winner, result.converts
    if len(reached) > 1:
        turn.event("conversion", "conflit_de_foi", ident, winner, amount=count)
        record_lost_converts(turn, "conversion", ident, winner, present)
    if count > present[winner]:
        turn.event("conversion", "conversion", ident, winner, amount=count - present[winner])
    turn.converts[ident] = (winner, count)
