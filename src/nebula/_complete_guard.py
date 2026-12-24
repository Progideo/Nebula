"""Lot S1-c : garde du dépôt NBL-D70 étendue à tout `complet/1` (NBL-D269, NBL-D287 et suivantes).

`combat_guard` (`_combat_guard.py`) a été écrit pour les trois classes de `robotron-combat/1` (Robotron, Empereur,
Antiquaire). Dans `complet/1`, les sept classes déposent par le même `GameTurns.submit` ; ce module ajoute les refus
que les ordres des quatre autres classes (Marchand, Pirate, Explorateur, Missionnaire) et les cargaisons réunies
rendent nécessaires : un lot accepté ne doit jamais lever seul, ni au tour même ni pendant les trois tours suivants
sans ordre ; seule l'information cachée au dépôt (ordres d'autrui, mondes non observés, cargaisons d'autrui) reste
une limite connue.

Les contrôles lisent seulement ce que le joueur sait : son rapport publié (vue, flottes étrangères publiées) et sa
fiche (classe, CAR), au pire cas pour ce qu'il ignore. Ils sont appelés par `knowledge.validate` dans `complet/1`
seulement (donc aussi par l'aperçu, `knowledge.preview`, et le brouillon) : aucun autre profil ne change.
"""

from ._combat_turn import split_mixed_loss
from .coloniser import FLEET_BUILD_TYPES, VESSEL_TRANSFERS, Action

CARGO_LOSS = "cargaison_excedentaire_perdue"
# Déchargement : cargaisons prises, par rang dans (MP, non-convertis, convertis, robots).
UNLOADS = {Action.UNLOAD_POPULATION: (1,), Action.UNLOAD_CONVERTS: (2,), Action.UNLOAD_POPULATIONS: (1, 2),
           Action.UNLOAD_ROBOTS: (3,), Action.UNLOAD_MP: (0,), Action.UNLOAD_PC: (0,)}


def _trimmed(cargo, room):
    """(cargaison gardée, vrai si une part est perdue) : MP d'abord, puis le reste au prorata, comme `_trim_cargo`."""
    mp, living = cargo[0], cargo[1:]
    excess = sum(living) - room
    if excess > 0:
        living = [n - lost for n, lost in zip(living, split_mixed_loss(excess, tuple(living)))]
    kept = [min(mp, room - sum(living)), *living]
    return kept, kept != list(cargo)


def cargo_loss_diagnostics(fleets, orders, car, cargo_of):
    """NBL-D376 : sondages (poids 2), cessions (11) et MEVA (12) d'une flotte dont la cargaison ne tiendrait plus.

    La résolution perd l'excédent ; le dépôt accepte et prévient le joueur par une condition sur ces ordres.
    Suit les poids : sondages, déchargements (5 à 9) de ce qui reste à bord, transferts simultanés avec les apports du
    lot (constructions comprises), MEVA. Place à la CAR de la fiche (1 si elle est inconnue). `cargo_of` : (MP,
    non-convertis, convertis, robots) à l'ouverture.
    """
    def size(order):
        return order.amount if type(order.amount) is int and order.amount > 0 else 0

    found = []
    for ident, fleet in sorted(fleets.items()):
        cargo = list(cargo_of(fleet))
        ships = {"vc": fleet.vc, "vt": fleet.vt}
        mine = [o for o in orders if o.subject == ident]

        def settle(ids, cargo):
            kept, lost = _trimmed(cargo, max(0, ships["vc"]) + max(0, ships["vt"]) * (car or 1))
            if ids and lost:
                found.append(("condition", CARGO_LOSS, tuple(sorted(ids))))
            return kept if ids else cargo

        probes = [o.id for o in mine if o.action is Action.PROBE_VC]
        ships["vc"] -= len(probes)
        cargo = settle(probes, cargo)
        for action, kinds in UNLOADS.items():
            for o in mine:
                if o.action is action:
                    left = sum(cargo[k] for k in kinds) if o.amount is None else size(o)
                    for k in kinds:
                        taken = min(cargo[k], left)
                        cargo[k], left = cargo[k] - taken, left - taken
        given = []
        for o in orders:
            if o.action in FLEET_BUILD_TYPES and o.target == ident:
                ships[FLEET_BUILD_TYPES[o.action]] += size(o)
            rule = VESSEL_TRANSFERS.get(o.action)
            if rule is None:
                continue
            if not rule.source_world and o.subject == ident:
                ships[rule.source_ship] -= size(o)
                given.append(o.id)
            if not rule.destination_world and (o.subject if rule.same_fleet else o.target) == ident:
                ships[rule.destination_ship] += size(o)
        cargo = settle(given, cargo)
        meva = [o for o in mine if o.action is Action.MEVA]
        ships["vc"] -= sum(size(o) for o in meva)
        settle([o.id for o in meva], cargo)
    return found


HUMAN_UNLOADS = (Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)
ROBOTIZED_UNLOAD = "dechargement_sur_monde_robotise_hors_tranche"


def robotized_unload_diagnostics(fleets, fresh, orders, robotized):
    """NBL-D288 : « D x N », « D x C », « D x P » sur un monde robotisé (I29, lot S2, PC22).

    La résolution lève `dechargement_sur_monde_robotise_hors_tranche` au poids 5 ; un monde est robotisé au poids 5
    exactement s'il l'est à l'ouverture (aucune règle ne robotise ni ne libère un monde avant les déchargements
    humains), donc s'il est publié robotisé : refus exact.
    """
    ids = []
    for o in orders:
        if o.action in HUMAN_UNLOADS and o.subject in fleets:
            details = fresh(fleets[o.subject].world)
            if details is not None and robotized(details):
                ids.append(o.id)
    return [("erreur", ROBOTIZED_UNLOAD, tuple(sorted(ids)))] if ids else []


def complete_diagnostics(view, orders, *, own_role=None, own_car=None):
    """Refus et conditions du dépôt propres à `complet/1` (lot S1-c), sur la vue publiée et la fiche.

    Rend une liste de (gravité, code, ordres) ; `knowledge.validate` les convertit en diagnostics.
    """
    from .knowledge import BlackHoleIntel, carried_converts, carried_population, carried_robots, robotized
    fleets = {f.id: f for f in view.own_fleets}
    worlds = {w.id: w for w in view.worlds}

    def fresh(ident):
        w = worlds.get(ident)
        if w is None or isinstance(w, BlackHoleIntel) or w.seen_turn != view.turn:
            return None
        return w.details

    found = []
    found += cargo_loss_diagnostics(fleets, orders, own_car,
                                    lambda f: (getattr(f, "cargo_mp", 0), carried_population(f), carried_converts(f),
                                               carried_robots(f)))
    found += robotized_unload_diagnostics(fleets, fresh, orders, robotized)
    return found
