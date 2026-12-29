"""Un joueur virtuel : ses ordres pour un tour, d’après ce que saurait un joueur humain à sa place.

Il décide monde par monde, puis flotte par flotte : il dresse la liste des choix, les note et prend le meilleur. Il ne
tire rien au sort : même rapport, mêmes ordres.
"""

from dataclasses import replace
from typing import Callable, Iterator, Union

from nebula.partie.own_fiche import OwnFiche
from nebula.partie.publication import PublishedReport
from nebula.regles.orders import Order, Profile
from nebula.regles.state import Fleet, World
from .fleet_choices import fleet_choices
from .judgement import learned_judgement
from .situation import Situation, read_situation
from .traits import Describer, Traits, fleet_traits, shared_traits, world_traits
from .world_choices import Choice, world_choices

Marks = Callable[[Traits, list[Traits]], list[float]]


def virtual_orders(report: PublishedReport, profile: Profile, fiche: OwnFiche,
                   marks: Marks | None = None) -> tuple[Order, ...]:
    """`marks` : une autre façon de noter les choix, pour l'entraînement."""
    marks, situation = marks or learned_judgement().marks, read_situation(report, profile, fiche)
    describer, shared, chosen = Describer(situation), shared_traits(situation), []
    for own, choices, describe in _decisions(situation, describer):
        notes = marks(shared | own, [describe(choice) for choice in choices])
        best = choices[max(range(len(choices)), key=notes.__getitem__)]
        describer.commit(best)
        chosen += best
        situation.launch(best)
    return tuple(replace(order, id=f"o{rank:03d}") for rank, order in enumerate(chosen, 1))


def _decisions(situation: Situation, describer: Describer) -> Iterator[tuple[Traits, list[Choice], Callable]]:
    """Les mondes les plus industriels d'abord, puis les plus grosses flottes. Rend les traits communs aux choix, les
    choix, et la façon de les décrire."""
    size: Callable[[Union[World, Fleet]], tuple] = lambda item: (
        (-item.industries if isinstance(item, World) else -item.vc - item.vt), item.id)
    for world in sorted(situation.mine, key=size):
        choices = world_choices(situation, world)
        if len(choices) > 1:
            yield world_traits(situation, world), choices, lambda choice, world=world: describer.world(world, choice)
    waiting = {fleet.id for fleet in situation.fleets}
    while waiting:  # Relues à chaque fois : les choix déjà faits ont pu les garnir.
        fleet = min((f for f in situation.fleets if f.id in waiting), key=size)
        waiting.remove(fleet.id)
        choices = fleet_choices(situation, fleet)
        if len(choices) > 1:
            yield fleet_traits(situation, fleet), choices, lambda choice, fleet=fleet: describer.fleet(fleet, choice)
