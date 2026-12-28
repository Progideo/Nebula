"""Poids 5 : émigrations et déchargements, prises de mondes neutres et combats entre humains et robots."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

from ..errors import UnsupportedScenario
from ..orders import EMIGRATIONS, Action
from .cargo import unload_people
from .faith import apply_faith_deaths, settle_contested_arrival
from .mines import follow_mines, with_owner
from .robots import concurrent_robot_attacks, robot_assault, robots_lost


def _counters():
    return defaultdict(Counter)


@dataclass
class Arrivals:
    """Ce qui arrive sur chaque monde au poids 5. Tout arrive en même temps, avant tout combat."""

    humans: dict[str, Counter] = field(default_factory=_counters)  # {monde: {joueur: habitants, convertis compris}}
    converts: dict[str, Counter] = field(default_factory=_counters)  # {monde: {Foi: convertis}}
    robots: Counter = field(default_factory=Counter)
    robot_sender: dict[str, str] = field(default_factory=dict)
    robots_by_player: dict[str, Counter] = field(default_factory=_counters)
    robot_landings: set[str] = field(default_factory=set)  # Mondes où des robots sont déchargés d'une flotte.
    neutral_before: frozenset[str] = frozenset()  # Mondes neutres et sans robots avant les arrivées de robots.
    built: Counter = field(default_factory=Counter)  # Robots construits au poids 3, pas encore arrivés.
    home_built: frozenset[str] = frozenset()  # Mondes humains où n'arrivent que des robots construits sur place.
    humans_on_robots: dict[str, int] = field(default_factory=dict)  # Humains arrivés sur un monde robotisé.
    contested: dict[str, Counter] = field(default_factory=dict)  # Mondes à plusieurs Foi, départagées plus tard.
    garrisons: dict[str, Counter] = field(default_factory=dict)  # {monde robotisé: {propriétaire: robots}}.
    exposed: dict[str, int] = field(default_factory=dict)  # Humains de chaque monde avant combat.
    before_robots: dict[str, int] = field(default_factory=dict)  # Humains avant l'attaque des robots arrivés.

    def add_robots(self, ident, player, count):
        self.robots[ident] += count
        self.robots_by_player[ident][player] += count
        self.robot_sender[ident] = player


def arrivals(turn) -> None:
    owners = turn.owners()
    landing = Arrivals()
    emigrate(turn, landing)
    unload_people(turn, landing)
    refuse_mixed_senders(turn, landing)
    landing.neutral_before = frozenset(ident for ident in landing.robots
                                       if turn.worlds[ident].owner is None and ident not in turn.robotized)
    settle_humans(turn, landing)
    settle_converts(turn, landing)
    fight_robots(turn, landing)
    neutralize_deserted_worlds(turn)
    follow_mines(turn, owners, turn.captured)
    count_crews(turn, landing)


def emigration_parts(claims, nonconverted: int, converted: int) -> dict[str, tuple[int, int]]:
    """Part (non-convertis, convertis) de chaque départ d'un monde. Sert aussi à l'aperçu du dépôt.

    « E x N » et « E x C » disent qui part. « E x P » se sert ensuite, au prorata de ce qui reste, la part des convertis
    étant arrondie vers le bas à chaque ordre (NBL-D53, NBL-D445). `claims` : ordres triés par identifiant.
    """
    explicit_n = sum(order.amount for order in claims if order.action is Action.EMIGRATE)
    explicit_c = sum(order.amount for order in claims if order.action is Action.EMIGRATE_CONVERTS)
    if explicit_n > nonconverted:
        raise UnsupportedScenario("emigration_non_convertis_insuffisants")
    if explicit_c > converted:
        raise UnsupportedScenario("emigration_convertis_insuffisants")
    left_n, left_c = nonconverted - explicit_n, converted - explicit_c
    if sum(order.amount for order in claims if order.action is Action.EMIGRATE_POPULATIONS) > left_n + left_c:
        raise UnsupportedScenario("emigration_populations_insuffisantes")
    parts = {}
    for order in claims:
        if order.action is Action.EMIGRATE:
            parts[order.id] = (order.amount, 0)
        elif order.action is Action.EMIGRATE_CONVERTS:
            parts[order.id] = (0, order.amount)
        else:
            share = left_c * order.amount // (left_n + left_c) if left_n + left_c else 0
            parts[order.id] = (order.amount - share, share)
            left_n, left_c = left_n - order.amount + share, left_c - share
    return parts


def emigration_shares(turn) -> dict[str, tuple[int, int]]:
    """`emigration_parts` de tous les mondes de départ."""
    by_world = defaultdict(list)
    for order in turn.orders:
        if order.action in EMIGRATIONS:
            by_world[order.subject].append(order)
    parts = {}
    for ident, claims in sorted(by_world.items()):
        converted = turn.converts.get(ident, (None, 0))[1]
        parts.update(emigration_parts(claims, turn.worlds[ident].population - converted, converted))
    return parts


def emigrate(turn, landing) -> None:
    """Fait partir tous les émigrés à la fois, puis les compte à leur arrivée."""
    parts = emigration_shares(turn)
    departed = Counter()
    for order in turn.orders:
        if order.action is Action.EMIGRATE_ROBOTS:
            landing.add_robots(order.target, order.player, order.amount)
            turn.event("5", "emigration_robots", order.subject, order.player, order.target, order.amount)
            turn.outcome(order)
        elif order.action in EMIGRATIONS:
            departed[order.subject] += parts[order.id][1]
            send_humans(turn, landing, order, *parts[order.id])
            turn.outcome(order)
    for ident, count in departed.items():
        if count:
            faith, present = turn.converts.pop(ident)
            if present > count:
                turn.converts[ident] = (faith, present - count)
    for ident, cost in turn.expenses.items():
        world = turn.worlds[ident]
        turn.worlds[ident] = replace(world, population=world.population - cost, mp=world.mp - cost)


def send_humans(turn, landing, order, nonconverted, converted) -> None:
    """Les convertis arrivent au compte de leur Foi, pas de l'auteur de l'ordre."""
    if turn.worlds[order.target].kind == "trou_noir":
        turn.event("5", "emigration_perdue", order.subject, order.player, order.target, order.amount)
        return
    if nonconverted:
        landing.humans[order.target][order.player] += nonconverted
    turn.event("5", "emigration", order.subject, order.player, order.target, order.amount)
    if converted:
        faith = turn.converts[order.subject][0]
        landing.humans[order.target][faith] += converted
        landing.converts[order.target][faith] += converted
        turn.event("5", "emigration_convertis", order.subject, faith, order.target, converted)


def refuse_mixed_senders(turn, landing) -> None:
    """Un joueur ne peut pas envoyer à la fois des robots et des humains sur le même monde.

    Les humains se comptent à qui les envoie, pas à leur Foi (NBL-D334).
    """
    senders = defaultdict(set)
    for order in turn.orders:
        if order.action in EMIGRATIONS:
            senders[order.target].add(order.player)
    for event in turn.events:
        if event.phase == "5" and event.kind in ("dechargement_populations", "dechargement_convertis"):
            senders[event.target].add(event.player)
    for ident in landing.robots:
        if ident in landing.humans and senders[ident] & set(landing.robots_by_player[ident]):
            raise UnsupportedScenario("emigration_robots_et_populations_hors_tranche")


def settle_humans(turn, landing) -> None:
    """Un monde neutre va au joueur qui y envoie le plus d'habitants ; à égalité, il reste neutre (R02 § IV.2 p. 14)."""
    for ident, by_player in sorted(landing.humans.items()):
        world = turn.worlds[ident]
        if ident in turn.robotized:
            landing.humans_on_robots[ident] = sum(by_player.values())
            continue
        world = replace(world, population=world.population + sum(by_player.values()))
        largest = max(by_player.values())
        leaders = [player for player, count in by_player.items() if count == largest]
        if world.owner is None and len(leaders) == 1:
            world = with_owner(replace(world, owner=leaders[0]), leaders[0])
            turn.captured.add(ident)
            turn.event("5", "capture_emigration", ident, leaders[0])
        turn.worlds[ident] = world


def settle_converts(turn, landing) -> None:
    """Les convertis arrivés rejoignent ceux de leur Foi.

    Plusieurs Foi se départagent avant de compter les morts si les humains doivent l'emporter sur les robots, sinon
    après les combats, comme dans le programme d'origine (NBL-D474).
    """
    for ident, faiths in sorted(landing.converts.items()):
        present = Counter(faiths)
        if ident in turn.converts:
            faith, count = turn.converts.pop(ident)
            present[faith] += count
        if len(present) == 1:
            turn.converts[ident] = next(iter(present.items()))
        elif humans_outnumber_robots(turn, landing, ident):
            settle_contested_arrival(turn, ident, present)
        else:
            landing.contested[ident] = present


def humans_outnumber_robots(turn, landing, ident) -> bool:
    humans, robots = turn.worlds[ident].population, landing.robots[ident] + turn.built_robots[ident]
    if ident in turn.robotized:
        humans, robots = landing.humans_on_robots[ident], robots + humans
    return 4 * robots < humans


def fight_robots(turn, landing) -> None:
    """Combats du poids 5 : les humains arrivés chez des robots, puis les robots arrivés.

    Les robots construits au poids 3 sont comptés comme des émigrés (R02 § VIII.1 p. 46) : ils attaquent les habitants
    de leur propre monde (NBL-D389) ou renforcent ses robots.
    """
    landing.built = Counter(turn.built_robots)
    start = len(turn.events)
    landing.exposed = {ident: landing.humans_on_robots.get(ident, 0) if ident in turn.robotized else world.population
                       for ident, world in turn.worlds.items()}
    landing.garrisons = {ident: Counter({turn.worlds[ident].owner:
                                         turn.worlds[ident].population + turn.built_robots[ident]})
                         for ident in turn.robotized}
    for ident, humans in sorted(landing.humans_on_robots.items()):
        humans_against_robots(turn, landing, ident, humans)
    apply_faith_deaths(turn, start, landing.humans_on_robots, landing.contested)
    launch_built_robots(turn, landing)
    if landing.robots:
        robots_start = len(turn.events)
        landing.before_robots = {ident: turn.worlds[ident].population for ident in landing.robots
                                 if ident not in turn.robotized}
        settle_robots(turn, landing)
        apply_faith_deaths(turn, robots_start, landing.before_robots, landing.contested)
    for ident in sorted(landing.contested):
        settle_contested_arrival(turn, ident, landing.contested[ident])
    credit_kills(turn, landing, start)
    for ident in sorted(landing.built):
        welcome_built_robots(turn, landing, ident)


def humans_against_robots(turn, landing, ident, humans) -> None:
    """Un robot tue quatre humains, quatre humains tuent un robot (R02 § VI.5.1 p. 31).

    Le monde reste à son propriétaire quel que soit le vainqueur ; sans survivant, il devient neutre (NBL-D236).
    """
    welcome_built_robots(turn, landing, ident)
    world = turn.worlds[ident]
    robots = world.population
    killed, lost = min(humans, 4 * robots), robots_lost(humans, robots)
    if killed:
        turn.event("5", "populations_tuees", ident, world.owner, None, killed)
    if lost:
        turn.event("5", "robots_detruits", ident, world.owner, None, lost)
    if robots > lost:
        turn.worlds[ident] = replace(world, population=robots - lost)
        return
    left = humans - killed
    turn.worlds[ident] = replace(world, owner=world.owner if left else None, population=left)
    turn.robotized.discard(ident)


def welcome_built_robots(turn, landing, ident) -> None:
    """Ajoute à un monde robotisé les robots que son propriétaire y a construits, s'ils ne sont pas encore arrivés."""
    count = landing.built.pop(ident, 0)
    if count:
        world = turn.worlds[ident]
        turn.worlds[ident] = replace(world, population=world.population + count)
        turn.event("5", "arrivee_robots_construits", ident, world.owner, amount=count)


def launch_built_robots(turn, landing) -> None:
    """Sur un monde humain, les robots construits attaquent les habitants, avec ceux qui arrivent (NBL-D389)."""
    human = set(landing.built) - turn.robotized
    landing.home_built = frozenset(human - set(landing.robots))
    for ident in sorted(human):
        landing.add_robots(ident, turn.robot_builders[ident], landing.built.pop(ident))


def settle_robots(turn, landing) -> None:
    """Les robots arrivés sont traités comme une attaque de robots (R02 § IV.2 p. 15, § VII.4 p. 44).

    Ceux de plusieurs joueurs s'affrontent d'abord entre eux ; sur un monde robotisé, ses robots se battent aussi, avec
    ceux qui viennent d'y être construits.
    """
    for ident, robots in sorted(landing.robots.items()):
        player, forces = landing.robot_sender[ident], landing.robots_by_player[ident]
        from_fleet = ident in landing.robot_landings and ident not in landing.neutral_before
        emptied = ("monde_vide_apres_dechargement_de_robots" if from_fleet
                   else "monde_vide_apres_emigration_de_robots")
        if ident in turn.robotized and (len(forces) > 1 or turn.worlds[ident].owner != player):
            welcome_built_robots(turn, landing, ident)
        if len(forces) > 1:
            concurrent_robot_attacks(turn, ident, forces, "5", emptied)
        else:
            robot_assault(turn, ident, (player, robots), ("5", emptied), home=ident in landing.home_built)


def credit_kills(turn, landing, start) -> None:
    """Populations tuées qui comptent pour les points, réparties entre les robots de chaque joueur (NBL-D465).

    Comme dans le programme d'origine, quand les robots l'emportent, ceux que les habitants ont détruits ne comptent
    plus, sauf sur leur propre monde.
    """
    killed = Counter()
    for event in turn.events[start:]:
        if event.kind == "populations_tuees":
            killed[event.subject] += event.amount
    for ident, dead in sorted(killed.items()):
        robots = landing.garrisons.get(ident, Counter()) + landing.robots_by_player.get(ident, Counter())
        total = sum(robots.values())
        fallen = (landing.exposed[ident] + 3) // 4
        for player, count in sorted(robots.items(), key=lambda item: item[0] or ""):
            if total > fallen and ident not in landing.home_built:
                count -= (2 * count * fallen + total) // (2 * total)
            share = dead * count // total
            if player is not None and share:
                turn.event("5", "populations_comptees", ident, player, amount=share)


def neutralize_deserted_worlds(turn) -> None:
    """Un monde sans population est toujours neutre, même vidé par son propriétaire (NBL-D351)."""
    for ident, world in turn.worlds.items():
        if world.owner is not None and not world.population:
            turn.worlds[ident] = replace(world, owner=None)
            turn.robotized.discard(ident)
            turn.event("5", "monde_vide_apres_emigration", ident, world.owner)


def count_crews(turn, landing) -> None:
    """Main-d'œuvre de chaque monde pour l'extraction du tour (NBL-D444).

    Qui a travaillé avant de partir, de mourir ou de se transformer compte comme présent : ses travaux se retrancheront
    de ce total.
    """
    for ident in landing.home_built - turn.robotized:
        turn.transformed[ident] += landing.before_robots[ident] - turn.worlds[ident].population
    for ident, world in turn.worlds.items():
        if ident not in turn.robotized or ident not in landing.robots:
            turn.crews[ident] = world.population + turn.transformed[ident]
        elif ident in landing.home_built:
            turn.crews[ident] = landing.before_robots[ident] + turn.built_robots[ident]
        elif ident in turn.opening_robots and ident in landing.garrisons:
            turn.crews[ident] = reinforced_crew(turn, landing, ident)
        elif ident in turn.opening_robots:
            turn.crews[ident] = world.population + turn.transformed[ident]
        else:
            turn.crews[ident] = 0  # Robots qui viennent de prendre un monde humain.


def reinforced_crew(turn, landing, ident) -> int:
    """Robots d'un monde robotisé qui reçoit des renforts, comptés comme dans le programme d'origine (NBL-D487).

    Aucun si les renforts sont au moins aussi nombreux que ses robots libres ; sinon, les libres plus les renforts.
    """
    owner = turn.worlds[ident].owner
    spent = turn.construction_workers[ident] + turn.built_robots[ident]
    garrison = landing.garrisons[ident][owner]
    if not garrison:
        return spent
    free = garrison - turn.built_robots[ident] + turn.transformed[ident] - turn.construction_workers[ident]
    gain = landing.robots_by_player[ident][owner] - (landing.humans_on_robots.get(ident, 0) + 3) // 4
    return spent + (0 if gain >= free else free + gain)
