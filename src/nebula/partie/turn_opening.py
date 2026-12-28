"""Contrôles à l’ouverture d’un tour : l’univers reçu est exactement la suite du tour publié."""

from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.order_shape import valid_grants
from nebula.regles.result import following_snapshot
from nebula.regles.state import Snapshot
from nebula.regles.state_checks import _check_snapshot
from nebula.regles.treasure_inventory import holder_fingerprints
from .publication import treasure_report_matches
from .report_matches import (
    bombs_report_matches, convert_cargo_report_matches, converts_report_matches, population_cargo_report_matches,
    robot_cargo_report_matches, robots_report_matches,
)
from .turn_records import TurnFlowError


# Déclarations en vigueur, portées d'un tour au suivant : registres, code si l'un est mal formé, code s'il diffère du
# résultat officiel du tour précédent.
DECLARATION_REGISTERS = (
    (("plunder_grants",), "declarations_pilleurs_invalides", "declarations_pilleurs_differentes_du_resultat"),
    (("mp_loading_grants",), "declarations_chargeurs_mp_invalides",
     "declarations_chargeurs_mp_differentes_du_resultat"),
    (("alliance_grants",), "declarations_allies_invalides", "declarations_allies_differentes_du_resultat"),
    (("population_loading_grants", "population_unloading_grants"), "declarations_chargeurs_populations_invalides",
     "declarations_chargeurs_populations_differentes_du_resultat"),
)

# Registres du moteur qui passent d'un tour au suivant sans être touchés. Pour chacun : le code d'erreur s'il manque ou
# s'il diffère du résultat officiel du tour précédent ; puis, s'il figure dans les rapports (le dépôt et l'aperçu l'y
# lisent), le contrôle qui le compare à chaque rapport publié et le code d'erreur s'ils se contredisent.
FOLLOWED_REGISTERS = (
    ("exploration", "registre_exploration_absent_ou_hors_tranche", "registre_exploration_different_du_resultat",
     None, None),
    ("converts", "convertis_absents_ou_hors_tranche", "convertis_differents_du_resultat",
     lambda report, register: converts_report_matches(report.knowledge, register),
     "convertis_publies_differents_de_l_instantane"),
    ("jihad", "registre_jihad_absent_ou_hors_tranche", "registre_jihad_different_du_resultat", None, None),
    ("robots", "robots_absents_ou_hors_tranche", "robots_differents_du_resultat",
     lambda report, register: robots_report_matches(report.knowledge, register),
     "robots_publies_differents_de_l_instantane"),
    ("bombs", "bombes_absentes_ou_hors_tranche", "bombes_differentes_du_resultat",
     bombs_report_matches, "bombes_publiees_differentes_de_l_instantane"),
    ("population_cargo", "cargaison_populations_absente_ou_hors_tranche",
     "cargaison_populations_differente_du_resultat",
     lambda report, register: population_cargo_report_matches(report.knowledge, register),
     "cargaison_populations_publiee_differente_de_l_instantane"),
    ("convert_cargo", "cargaison_convertis_absente_ou_hors_tranche", "cargaison_convertis_differente_du_resultat",
     lambda report, register: convert_cargo_report_matches(report.knowledge, register),
     "cargaison_convertis_publiee_differente_de_l_instantane"),
    ("robot_cargo", "cargaison_robots_absente_ou_hors_tranche", "cargaison_robots_differente_du_resultat",
     lambda report, register: robot_cargo_report_matches(report.knowledge, register),
     "cargaison_robots_publiee_differente_de_l_instantane"),
)


def check_opening(initial: Snapshot, players: tuple[str, ...], reports, prior) -> None:
    """Refuse un tour qui ne prolonge pas exactement la partie. `reports` : les rapports publiés au tour précédent ;
    `prior` : son résultat officiel, `None` au premier tour."""
    if prior is not None and initial.profile != prior.initial.profile:
        raise TurnFlowError("profil_de_partie_inchangeable")
    if prior is not None and initial.final_turn != prior.initial.final_turn:
        raise TurnFlowError("tour_final_inchangeable")
    if initial.turn > initial.final_turn:
        raise TurnFlowError("partie_terminee")
    if sorted(player.id for player in initial.players) != list(players):
        raise TurnFlowError("participants_differents")
    _check_declarations(initial, players, prior)
    _check_registers(initial, reports, prior)
    try:
        _, worlds, fleets = _check_snapshot(initial)
    except (InvalidTurn, UnsupportedScenario) as error:
        raise TurnFlowError(str(error)) from error
    if prior is not None:
        _check_treasures(initial, worlds, fleets, prior.result)
    elif any(not treasure_report_matches(reports[player.id], player, initial.worlds, initial.fleets, initial.treasures)
             for player in initial.players):
        raise TurnFlowError("amorce_tresors_non_rattachee")


def check_continuity(initial: Snapshot, prior) -> None:
    """Tout le reste suit aussi exactement le résultat officiel, ordre des listes compris (NBL-D330). La reprise d'une
    partie passe par ici : elle recopie ce résultat, sans refaire aucun calcul du moteur."""
    try:
        follows = initial == following_snapshot(prior.initial, prior.result, initial.revision)
    except KeyError:  # Résultat sans le score d'un joueur.
        follows = False
    if not follows:
        raise TurnFlowError("instantane_different_du_resultat")


def _check_declarations(initial, players, prior):
    for names, malformed, different in DECLARATION_REGISTERS:
        if not all(valid_grants(players, getattr(initial, name)) for name in names):
            raise TurnFlowError(malformed)
        if prior is not None and any(getattr(initial, name) != getattr(prior.result, name) for name in names):
            raise TurnFlowError(different)


def _check_registers(initial, reports, prior):
    for name, absent, different, matches, misreported in FOLLOWED_REGISTERS:
        register = getattr(initial, name)
        if register is None:
            raise TurnFlowError(absent)
        if prior is not None and register != getattr(prior.result, name):
            raise TurnFlowError(different)
        if matches is not None and not all(matches(report, register) for report in reports.values()):
            raise TurnFlowError(misreported)


def _check_treasures(initial, worlds, fleets, result):
    if initial.treasures != result.treasures:
        raise TurnFlowError("inventaire_de_tresors_different_du_resultat")
    old_worlds, old_fleets = {w.id: w for w in result.final.worlds}, {f.id: f for f in result.final.fleets}
    if (holder_fingerprints(initial.treasures, worlds, fleets)
            != holder_fingerprints(initial.treasures, old_worlds, old_fleets)):
        raise TurnFlowError("contenants_de_tresors_differents_du_resultat")
