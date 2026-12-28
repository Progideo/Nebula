"""La fiche d’un joueur : ce qu’il sait de lui-même hors de son rapport."""

from dataclasses import dataclass
from typing import Optional

from nebula.regles.exploration import ExplorerLedgerEntry
from nebula.regles.jihad_turn import Jihad
from nebula.regles.research import ResearchCredit, ResearchTerms, Technology, standard_terms
from nebula.regles.state import Player, Snapshot


def own_research(me) -> tuple[tuple[Technology, ResearchTerms, ResearchCredit], ...]:
    """Niveau et crédit de chaque technologie que porte la fiche du joueur."""
    fields = {Technology.DEP: "dep", Technology.CAR: "car", Technology.ATT: "att", Technology.DEF: "def",
              Technology.RAD: "rad", Technology.ALI: "ali"}
    levels = {name: me.defence if name == "def" else getattr(me, name) for name in fields.values()
              if hasattr(me, f"{name}_credit")}
    return tuple((category, standard_terms(me.role, category),
                  ResearchCredit(levels[name], getattr(me, f"{name}_credit")))
                 for category, name in fields.items() if name in levels)


@dataclass(frozen=True)
class OwnFiche:
    """Ce que le joueur sait de lui-même hors de son rapport : niveaux, crédits et déclarations toujours en vigueur."""

    player: Player
    plunder: tuple[str, ...] = ()
    mp_loading: tuple[str, ...] = ()
    population_loading: tuple[str, ...] = ()
    population_unloading: tuple[str, ...] = ()
    alliances: tuple[str, ...] = ()
    jihad: Optional[Jihad] = None
    memory: Optional[ExplorerLedgerEntry] = None


def own_fiche(state: Snapshot, player: str) -> OwnFiche:
    """La fiche d'un joueur, tirée de l'instantané par le service : rien de ce qu'un autre a déclaré ou possède."""
    given = lambda grants: tuple(other for giver, other in grants if giver == player)
    return OwnFiche(
        next(p for p in state.players if p.id == player), given(state.plunder_grants), given(state.mp_loading_grants),
        given(state.population_loading_grants), given(state.population_unloading_grants), given(state.alliance_grants),
        next((j for j in state.jihad.jihads if j.missionary == player), None),
        next((e for e in state.exploration.explorers if e.player == player), None))
