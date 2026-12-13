"""Adaptation du domaine ordinaire à un état privé de fin de tour."""

from collections import defaultdict

from .ordinary_capture import CaptureOutsideSlice, CaptureSite, OrbitFleet, classify_ordinary_capture


def posture_conflicts(orders, actions):
    groups = defaultdict(list)
    for order in orders:
        if order.action in actions:
            groups[order.subject].append(order)
    return tuple(sorted(tuple(sorted(o.id for o in group)) for group in groups.values()
                        if len({o.action for o in group}) > 1))


def guard_industrial_blockade(worlds, fleets):
    """Ne calcule pas IV.7. Refuse quand des VC hostiles pourraient agir."""
    for fleet in fleets.values():
        if fleet.peaceful or not fleet.vc:
            continue
        world = worlds[fleet.world]
        if world.industries and world.owner is not None and world.owner != fleet.owner:
            raise CaptureOutsideSlice("blocage_production_hors_tranche")


def plan_ordinary_capture(worlds, fleets, *, capture_mines=False, complete_envelopes=False,
                          neutralize_mines=False, neutral_protected_envelopes=False, armed_neutrals=False,
                          converted_worlds=frozenset(), faith_worlds=frozenset()):
    """Valide la totalité de la phase avant d'appliquer une attribution.

    NBL-D48 : un monde de `converted_worlds` (entièrement converti) n'est ni pris
    ni neutralisé par la capture ordinaire ; ses gardes minières ne s'appliquent pas.
    Ses enveloppes vides suivent D15 (attribution et posture), même sans
    `complete_envelopes` : R02 § VII.4 capture le monde « ainsi que toutes les
    flottes vides ».

    NBL-D52 : un monde de `faith_worlds` (convertis présents après l'étape de
    conversion, ou conflit de Foi au tour) suit aussi D15 pour ses enveloppes,
    et une mine disputée y est neutralisée comme dans `neutralisation-mines/1`.
    """
    by_world = defaultdict(list)
    for fleet in fleets.values():
        by_world[fleet.world].append(OrbitFleet(fleet.id, fleet.owner, fleet.vc, fleet.vt, fleet.peaceful))
    planned = []
    for world in worlds.values():
        if world.kind != "ordinaire":
            continue
        converted = world.id in converted_worlds
        touched = converted or world.id in faith_worlds
        envelopes = complete_envelopes or touched
        site = CaptureSite(world.owner, world.population, world.vi, world.vp)
        decision = classify_ordinary_capture(site, tuple(by_world.get(world.id, ())),
                                             complete_envelopes=envelopes,
                                             neutral_protected_envelopes=neutral_protected_envelopes,
                                             armed_neutrals=armed_neutrals)
        if decision.world_owner != world.owner and world.mining_capacity and not converted:
            if not capture_mines:
                raise CaptureOutsideSlice("capture_ordinaire_de_mine_hors_tranche")
            if decision.world_owner is None and not (neutralize_mines or touched):
                raise CaptureOutsideSlice("neutralisation_miniere_hors_tranche")
        if not envelopes and any(envelope.owner is not None and envelope.owner != fleets[envelope.id].owner
                                          for envelope in decision.empty_fleets):
            raise CaptureOutsideSlice("posture_enveloppe_capturee_hors_tranche")
        planned.append((world, decision))
    return tuple(planned)
