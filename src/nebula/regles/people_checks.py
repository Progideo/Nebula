"""Cohérence des registres d'êtres vivants : convertis, robots et passagers des flottes."""

from types import MappingProxyType

from .errors import InvalidTurn, UnsupportedScenario
from .order_shape import _natural
from .state import ConvertCargo, Converts, PopulationCargo, RobotCargo
from .world_phase import PLUNDER_RECOVERY

ANY_OWNED = "tout_monde_possede"


def check_converts(converts, players, worlds, *, released=frozenset()) -> dict[str, tuple[str, int]]:
    """Contrôle les convertis des mondes et rend `{monde: (Foi, convertis)}`.

    Un monde n'a que des convertis d'une seule Foi. Entièrement converti, il appartient à cette Foi (R02 § VI.4.2
    p. 30), sauf jusqu'à la capture suivante s'il vient d'être pillé (NBL-D320) ou offert (NBL-D377). `released` : les
    mondes offerts ce tour ; à l'ouverture, où on ne les connaît plus, `ANY_OWNED` admet tout monde possédé.
    """
    if type(converts) is not tuple or any(type(entry) is not Converts for entry in converts):
        raise InvalidTurn("convertis_invalides")
    idents = [entry.world for entry in converts]
    if any(type(ident) is not str for ident in idents) or idents != sorted(set(idents)):
        raise InvalidTurn("convertis_non_tries_ou_plusieurs_fois")
    for entry in converts:
        world = worlds.get(entry.world)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("convertis_monde_invalide")
        faith = players.get(entry.faith) if type(entry.faith) is str else None
        if faith is None or faith.role != "missionnaire":
            raise InvalidTurn("convertis_foi_invalide")
        if type(entry.count) is not int or not 0 < entry.count <= world.population:
            raise InvalidTurn("convertis_nombre_invalide")
        if entry.count == world.population and world.owner != entry.faith and not may_wait_for_capture(world, released):
            raise InvalidTurn("monde_entierement_converti_non_capture")
    return {entry.world: (entry.faith, entry.count) for entry in converts}


def may_wait_for_capture(world, released) -> bool:
    just_plundered = getattr(world, "plunder_countdown", 0) == PLUNDER_RECOVERY
    given = world.owner is not None and (released is ANY_OWNED or world.id in released)
    return just_plundered or given


def check_robots(robots, worlds) -> frozenset[str]:
    """Contrôle les mondes robotisés et rend leur ensemble. Robots et humains n'y coexistent pas (R02 § III.1.5)."""
    if type(robots) is not tuple or any(type(ident) is not str for ident in robots):
        raise InvalidTurn("robots_invalides")
    if list(robots) != sorted(set(robots)):
        raise InvalidTurn("robots_non_tries_ou_plusieurs_fois")
    for ident in robots:
        world = worlds.get(ident)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("robots_monde_invalide")
        if not _natural(world.population) or not world.population:
            raise InvalidTurn("robots_monde_sans_population")
        if world.owner is None:
            raise UnsupportedScenario("monde_robotise_neutre_hors_tranche")
    return frozenset(robots)


def check_population_cargo(cargo, players, fleets) -> dict[str, int]:
    """Non-convertis à bord, `{flotte: nombre}`."""
    counts = cargo_counts(cargo, PopulationCargo, "cargaison_populations")
    for ident in counts:
        check_cargo(ident, players, fleets, counts[ident], "cargaison_populations")
    return counts


def check_convert_cargo(cargo, players, fleets, population=MappingProxyType({})) -> dict[str, int]:
    """Convertis à bord. Seul un Missionnaire en transporte, et de sa propre Foi (R02 § V.3 p. 23)."""
    counts = cargo_counts(cargo, ConvertCargo, "cargaison_convertis")
    if any(type(entry.faith) is not str for entry in cargo):
        raise InvalidTurn("cargaison_convertis_invalide")
    for entry in cargo:
        aboard = entry.count + population.get(entry.fleet, 0)
        fleet = check_cargo(entry.fleet, players, fleets, aboard, "cargaison_convertis")
        if players[fleet.owner].role != "missionnaire" or entry.faith != fleet.owner:
            raise InvalidTurn("cargaison_convertis_invalide")
    return counts


def check_robot_cargo(cargo, players, fleets, population=MappingProxyType({})) -> dict[str, int]:
    """Robots à bord."""
    counts = cargo_counts(cargo, RobotCargo, "cargaison_robots")
    for ident in counts:
        check_cargo(ident, players, fleets, counts[ident] + population.get(ident, 0), "cargaison_robots")
    return counts


def cargo_counts(cargo, kind, code) -> dict[str, int]:
    if type(cargo) is not tuple or any(type(entry) is not kind or type(entry.fleet) is not str
                                       or type(entry.count) is not int or entry.count < 1 for entry in cargo):
        raise InvalidTurn(f"{code}_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn(f"{code}_non_triee_ou_plusieurs_fois")
    return {entry.fleet: entry.count for entry in cargo}


def check_cargo(ident, players, fleets, aboard, code):
    """MP et êtres vivants partagent la place de la flotte : 1 par VC, CAR par VT (R02 § V.3 p. 23). Rend la flotte."""
    fleet = fleets.get(ident)
    if fleet is None:
        raise InvalidTurn(f"{code}_flotte_inconnue")
    if fleet.owner not in players:
        raise InvalidTurn(f"{code}_invalide")
    if fleet.cargo_mp + aboard > fleet.vc + fleet.vt * players[fleet.owner].car:
        raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
    return fleet
