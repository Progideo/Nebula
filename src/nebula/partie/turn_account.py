"""Compte rendu détaillé d'un tour publié, pour un seul joueur (NBL-D409 à NBL-D411).

Le tour n'est jamais recalculé : tout se lit dans le résultat officiel déjà conservé, donc aussi pour les anciens tours.
R02 pp. 52–53 montre à chacun, sur les mondes que son rapport décrit, les tirs, les embuscades, les morts et les prises.
Le reste n'est dit qu'à celui que cela concerne.
"""

from dataclasses import dataclass, replace
from typing import Optional

from nebula.regles.black_hole_turn import BlackHolePassage
from nebula.regles.fallback import UNFORESEEN, unforeseen_code
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, EMIGRATIONS, FLEET_BUILD_TYPES, VESSEL_TRANSFERS, WORLD_BUILD_TYPES, Action,
)
from nebula.regles.report_mentions import report_scope
from nebula.regles.result import BlackHoleOutcome, MpLoadOutcome, Resolution

# Quantité réellement exécutée : les évènements qui la portent, par action.
_DONE = {
    Action.LOAD_MP: ("chargement_mp",), Action.UNLOAD_MP: ("dechargement_mp",), Action.UNLOAD_PC: ("dechargement_pc",),
    Action.LOAD_POPULATION: ("chargement_populations",), Action.UNLOAD_POPULATION: ("dechargement_populations",),
    Action.LOAD_CONVERTS: ("chargement_convertis",), Action.UNLOAD_CONVERTS: ("dechargement_convertis",),
    Action.LOAD_POPULATIONS: ("chargement_populations", "chargement_convertis"),
    Action.UNLOAD_POPULATIONS: ("dechargement_populations", "dechargement_convertis"),
    Action.LOAD_ROBOTS: ("chargement_robots",), Action.UNLOAD_ROBOTS: ("dechargement_robots",),
    Action.ROBOT_ATTACK: ("attaque_robots",),
}
# NBL-D443 : ordres exécutés au maximum possible.
_DONE.update({action: (action.value,) for action in (
    Action.BUILD_ROBOTS, Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP, Action.ROBOTS_TO_INDUSTRY,
    Action.RAISE_POPULATION_CAP, Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY)})
_DONE.update({action: (f"construction_{ship}",) for action, ship in (*FLEET_BUILD_TYPES.items(), *WORLD_BUILD_TYPES.items())})
_DONE.update({action: (f"recherche_{technology.value.lower()}",) for action, technology in ALL_RESEARCH_ACTIONS.items()})
_DONE.update({action: (rule.event,) for action, rule in VESSEL_TRANSFERS.items()})
_DONE.update({action: ("emigration", "emigration_perdue") for action in EMIGRATIONS})
_DONE.update({Action.EMIGRATE_ROBOTS: ("emigration_robots",), Action.SPY: ("espionnage",)})
_STEPS = ("saut_trajet", "deplacement", "sortie_trou_noir")

# Visible de tous ceux dont le rapport décrit le monde.
ON_WORLD = frozenset((
    "tir_protections", "tir_populations", "tir_industries", "tir_vp_non_convertis", "tir_vp_convertis",
    "tir_conditionnel_vp_convertis",
    "populations_tuees_par_tir", "convertis_tues_par_tir", "robots_detruits_par_tir", "industries_detruites_par_tir",
    "attaque_robots", "populations_tuees", "robots_detruits", "convertis_tues_par_robots", "largage_bombe", "monde_bombe",
    "populations_tuees_par_bombe", "convertis_tues_par_bombe", "robots_detruits_par_bombe", "industries_detruites_par_bombe",
    "mp_detruites_par_bombe", "protections_detruites_par_bombe", "capture_ordinaire", "capture_emigration",
    "capture_robots", "capture_conversion", "robotisation_par_dechargement", "neutralisation_monde_dispute",
    "monde_vide_apres_emigration", "monde_vide_apres_emigration_de_robots", "monde_vide_apres_transformation",
    "monde_vide_apres_attaque", "monde_vide_apres_tir", "monde_vide_apres_dechargement_de_robots", "pillage_monde",
    "cadeau_monde",
))
ON_FLEET = frozenset(("tir_flotte", "tir_concentre", "embuscade", "capture_flotte_vide", "neutralisation_flotte_vide",
                       "piratage_flotte", "cadeau_flotte"))
# Pertes d'un combat : la victime et l'auteur du tir seulement.
_SHIPS = ("vc", "vt", "mp", "n", "c", "r")
LOSSES = frozenset(f"perte_{ship}_{how}" for how in ("combat", "embuscade") for ship in (*_SHIPS, "vi", "vp"))
# Ce qui n'est dit qu'au joueur nommé par l'évènement.
OWN = frozenset((
    "mortalite_surpopulation", "mortalite_convertis", "extraction_mp", "augmentation_capacite_miniere", "conversion",
    "convertis_perdus", "deconversion", "martyrs_tir_populations", "martyrs_robots", "martyrs_bombe",
    *(f"perte_{ship}_{how}" for ship in _SHIPS
      for how in ("sondage", "transfert", "meva", "transformation", "trou_noir", "changement_proprietaire", "la_chose")),
    "perte_populations_changement_proprietaire", "perte_robots_changement_proprietaire",
))  # Pas `emigration_perdue` : elle dirait qu'un monde seulement signalé est un trou noir (docs/archives/emigration-trou-noir.md).
_AIMS_WORLD = frozenset(("tir_protections", "tir_populations", "tir_industries", "largage_bombe"))
_BY_FLEET = _AIMS_WORLD | {"attaque_robots"}  # Le sujet est une flotte ; mondes et flottes peuvent porter le même numéro.


@dataclass(frozen=True)
class Fact:
    """Un fait du tour que ce joueur a le droit de connaître. `other` : le joueur d'en face, quand il est connu."""
    world: Optional[str]
    kind: str
    subject: str
    player: Optional[str]
    target: Optional[str]
    amount: Optional[int]
    other: Optional[str] = None


@dataclass(frozen=True)
class OrderAccount:
    """Un ordre tel qu'il a été envoyé, et ce qu'il est devenu."""
    order: object
    phase: str
    applied: bool
    reason: Optional[str] = None
    done: Optional[int] = None  # Quantité exécutée, pour les seuls ordres qui peuvent l'être en partie.
    reached: Optional[str] = None  # Dernier monde atteint par un déplacement.
    passage: Optional[BlackHolePassage] = None


@dataclass(frozen=True)
class TurnAccount:
    turn: int
    receipt: Optional[object]  # Accusé du dernier envoi, absent si le joueur n'a rien envoyé.
    orders: tuple[OrderAccount, ...] = ()
    facts: tuple[Fact, ...] = ()


def _orders(result: Resolution, player: str, sent: dict) -> tuple[OrderAccount, ...]:
    own = [e for e in result.events if e.player == player]
    used, found = set(), []

    def take(kinds, subject, target):
        total = None
        for kind in kinds:
            for rank, event in enumerate(own):
                if (rank not in used and (event.kind, event.subject) == (kind, subject)
                        and (target is None or event.target in (None, target))):
                    used.add(rank)
                    total = (total or 0) + event.amount
                    break
        return total

    for outcome in result.outcomes:
        order = sent.get(outcome.id)
        if outcome.player != player or order is None:
            continue
        done = None
        if isinstance(outcome, MpLoadOutcome):
            done = outcome.amount
        elif outcome.applied and order.action in _DONE:
            done = take(_DONE[order.action], order.subject, order.target)
        reached = None
        if order.action in (Action.MOVE, Action.ROUTE):
            reached = next((e.target for e in reversed(own) if e.kind in _STEPS and e.subject == order.subject), None)
        # NBL-D339 : le code d'un cas non prévu pourrait révéler un élément caché ; il ne sort pas d'ici.
        reason = UNFORESEEN if unforeseen_code(outcome) else outcome.reason
        found.append(OrderAccount(
            order, outcome.phase, outcome.applied, reason, done, reached,
            outcome.passage if isinstance(outcome, BlackHoleOutcome) else None))
    rank = {order.id: index for index, order in enumerate(sent.values())}
    return tuple(sorted(found, key=lambda item: rank[item.order.id]))


def _facts(result: Resolution, player: Optional[str]) -> tuple[Fact, ...]:
    """Les faits que `player` a le droit de connaître. Sans joueur : ceux de tous, pour une partie terminée seulement."""
    whole = player is None
    described = {w.id for w in result.final.worlds} if whole else report_scope(result, player).mentions.described
    before = result.phase("13")
    worlds, fleets = {w.id: w for w in before.worlds}, {f.id: f for f in before.fleets}
    final_fleets = {f.id: f.world for f in result.final.fleets}
    final_owner = {w.id: w.owner for w in result.final.worlds}
    own_targets = {e.target for e in result.events if e.kind == "tir_flotte" and e.player == player}
    ambushed, found = {}, []

    def battery(ident):
        kind, _, world = (ident or "").partition(" ")
        return world if kind in ("VI", "VP") else None

    def ambusher(ident, world, victim):
        """(tireur, joueur) d'une embuscade. L'évènement donne un numéro de flotte ou celui du monde, pour ses VI et VP."""
        fleet = fleets.get(ident)
        if ident != world:
            return (ident, fleet.owner) if fleet is not None and fleet.world == world else (None, None)
        site = worlds[world]
        owner = site.owner  # Même vidé par un tir du même poids (NBL-D436).
        by_fleet = (fleet is not None and fleet.world == world and not fleet.peaceful and bool(fleet.vc + fleet.vt)
                    and fleet.owner != victim)
        if not by_fleet:
            return f"monde {world}", owner
        if site.vi + site.vp and owner != victim:
            # Même numéro, et les deux ont pu tirer : l'arme reste inconnue, le joueur aussi s'il y en a deux possibles.
            return None, owner if fleet.owner == owner else None
        return ident, fleet.owner

    for e in result.events:
        world, other, seen, target = None, None, False, e.target
        if e.kind in ON_WORLD:
            if e.kind == "attaque_robots":
                world = fleets[e.subject].world
            else:
                world = e.target if e.kind in _AIMS_WORLD else e.subject
            other = worlds[world].owner if e.kind in _AIMS_WORLD or e.kind == "attaque_robots" else e.target
        elif e.kind in ("tir_flotte", "tir_concentre"):
            aim = e.target if e.kind == "tir_flotte" else e.subject
            world, other = fleets[aim].world, fleets[aim].owner
        elif e.kind == "embuscade":
            world = ambushed[e.subject] = e.target
        elif e.kind in ("capture_flotte_vide", "neutralisation_flotte_vide"):
            world, other = e.target, fleets[e.subject].owner
        elif e.kind in ("piratage_flotte", "cadeau_flotte"):
            world, other = final_fleets[e.subject], e.target
        elif e.kind in LOSSES:
            if e.kind.endswith("_embuscade"):
                world = ambushed[e.subject]
                target, other = ambusher(e.target, world, e.player)
            else:
                world = e.subject if e.kind in ("perte_vi_combat", "perte_vp_combat") else fleets[e.subject].world
                shooter = battery(e.target)
                other = None if e.target is None else worlds[shooter].owner if shooter else fleets[e.target].owner
            seen = whole or player in (e.player, other) or e.target is None and e.subject in own_targets
        elif e.kind in OWN:
            world = e.subject if e.subject in worlds and not e.kind.startswith("perte_") else None
            seen = not whole and e.player == player
        elif e.kind == "croissance":  # L'évènement ne nomme personne : il est dit au propriétaire du monde.
            world, seen = e.subject, not whole and final_owner[e.subject] == player
        fact = Fact(world, e.kind, e.subject, e.player, target, e.amount, other)
        if e.kind in LOSSES and world not in described:
            if e.player == player:
                fact = replace(fact, target=None, other=None)
            elif e.kind.endswith("_embuscade"):  # Un tir, lui, vise une flotte que son ordre nomme.
                fact = replace(fact, player="", subject="")  # Vide : ce qui est tu, à distinguer d'un neutre.
        if e.kind in ON_WORLD or e.kind in ON_FLEET:
            seen = world in described or e.player == player
            if not seen and other == player and e.kind != "tir_flotte":
                # Ce qui lui arrive là où il ne voit plus rien : le fait, sans l'auteur ni sa flotte.
                foreign = e.kind in _BY_FLEET or e.kind in ON_FLEET and fleets[e.subject].owner != player
                seen, fact = True, replace(fact, player=None, target=None, subject="" if foreign else e.subject)
        if seen:
            found.append(fact)
    return tuple(found)


def whole_facts(result: Resolution) -> tuple[Fact, ...]:
    """Combats, captures et cadeaux de tous les joueurs. Réservé à une partie terminée (NBL-D426)."""
    return _facts(result, None)


def fleet_paths(result: Resolution) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Mondes atteints ce tour par chaque flotte qui a bougé, dans l'ordre. Réservé à une partie terminée (NBL-D426)."""
    found: dict[str, list[str]] = {}
    for event in result.events:
        if event.kind in (*_STEPS, "traversee_trou_noir"):
            steps = found.setdefault(event.subject, [])
            if steps[-1:] != [event.target]:
                steps.append(event.target)
    return tuple((fleet, tuple(steps)) for fleet, steps in found.items())


def turn_account(result: Resolution, player: str, submission, *, facts: bool = True) -> TurnAccount:
    """`submission` : le dernier dépôt accepté du joueur, ou rien. Ses ordres gardent leurs identifiants de saisie."""
    told = _facts(result, player) if facts else ()
    if submission is None:
        return TurnAccount(result.turn, None, (), told)
    sent = {f"{len(player)}:{player}{order.id}": order for order in submission.orders}  # Comme `turns._close`.
    return TurnAccount(result.turn, submission.receipt, _orders(result, player, sent), told)
