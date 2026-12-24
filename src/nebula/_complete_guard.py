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

from collections import Counter, defaultdict

from .coloniser import POPULATION_UNLOADS, VESSEL_TRANSFERS, Action

CARGO_LOSS = "cargaison_excedentaire_perdue"
UNLOADS = frozenset((Action.UNLOAD_MP, Action.UNLOAD_PC)) | POPULATION_UNLOADS


def cargo_loss_diagnostics(fleets, orders, car, cargo_of):
    """NBL-D376 : sondages (poids 2), cessions (11) et MEVA (12) d'une flotte dont la cargaison ne tiendrait plus.

    La résolution perd l'excédent ; le dépôt accepte et prévient le joueur, par une condition. Place : VC et VT publiés,
    moins ceux que le lot retire, VT transformés sur place compris, à la CAR de la fiche (1 si elle est inconnue).
    Cargaison : celle de l'ouverture, moins ce que le lot décharge.
    """
    vc, vt, unloaded, cited = Counter(), Counter(), Counter(), defaultdict(set)
    for o in orders:
        if o.subject not in fleets:
            continue
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        rule = VESSEL_TRANSFERS.get(o.action)
        if o.action in (Action.PROBE_VC, Action.MEVA):
            vc[o.subject] += 1 if o.action is Action.PROBE_VC else amount
        elif rule is not None and not rule.source_world:
            (vc if rule.source_ship == "vc" else vt)[o.subject] += amount
            if rule.same_fleet:
                vt[o.subject] -= amount
        else:
            if o.action in UNLOADS:
                unloaded[o.subject] += cargo_of(fleets[o.subject]) if o.amount is None else amount
            continue
        cited[o.subject].add(o.id)
    found = []
    for ident, ids in sorted(cited.items()):
        fleet = fleets[ident]
        room = max(0, fleet.vc - vc[ident]) + max(0, fleet.vt - vt[ident]) * (car or 1)
        if cargo_of(fleet) - unloaded[ident] > room:
            found.append(("condition", CARGO_LOSS, tuple(sorted(ids))))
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
    from .knowledge import BlackHoleIntel, carried_people, robotized
    fleets = {f.id: f for f in view.own_fleets}
    worlds = {w.id: w for w in view.worlds}

    def fresh(ident):
        w = worlds.get(ident)
        if w is None or isinstance(w, BlackHoleIntel) or w.seen_turn != view.turn:
            return None
        return w.details

    found = []
    found += cargo_loss_diagnostics(fleets, orders, own_car,
                                    lambda f: getattr(f, "cargo_mp", 0) + carried_people(f))
    found += robotized_unload_diagnostics(fleets, fresh, orders, robotized)
    return found
