"""Vérification explicite d'une partie par rejeu, hors reprise (NBL-D329, `docs/archives/partie-complete.md` § 5.9).

Opération interne de l'exploitation, lancée à la demande. Aucune lecture, reprise, transition ni route web ne
l'appelle : la réouverture d'une partie n'exécute jamais le moteur sur un tour déjà commité (`docs/archives/reprise-durable.md`).
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from nebula.regles.fallback import replay_without, unforeseen_code
from . import publication
from .checkpoint import DrawPlan
from .durable import DurableGame


class TurnStatus(str, Enum):
    CONFORMING = "conforme"
    DIVERGENT = "divergent"
    UNRESOLVED = "non_resolu"


class Divergence(str, Enum):
    DIFFERENT_RESULT = "resultat_different"
    ENGINE_REFUSAL = "levee_du_moteur"


@dataclass(frozen=True)
class TurnVerification:
    """Verdict d'un tour, sans graine, ni ordre, ni état : lisible par l'exploitation sans ouvrir la partie."""

    turn: int
    status: TurnStatus
    divergence: Optional[Divergence] = None


@dataclass(frozen=True)
class GameVerification:
    turns: tuple[TurnVerification, ...]

    @property
    def divergent(self) -> tuple[int, ...]:
        return tuple(t.turn for t in self.turns if t.status is TurnStatus.DIVERGENT)


def verify_game(game: DurableGame) -> GameVerification:
    """Refait chaque tour résolu, publié ou non, et compare le résultat entier au résultat stocké.

    Lecture seule : un seul `SELECT` du dernier état commité, aucun verrou d'écriture, aucune publication. Un état que
    la reprise refuse lève `DurabilityError` avant tout rejeu, comme à la réouverture.
    """
    app, plans, _ = game._state()
    return GameVerification(tuple(_verify_turn(app, plans, number) for number in sorted(app._turns)))


def _verify_turn(app, plans, number: int) -> TurnVerification:
    stored = app._publication._resolved.get(number)
    if stored is None:
        return TurnVerification(number, TurnStatus.UNRESOLVED)
    try:
        # Par le module `publication`, comme la résolution officielle : les tests qui interdisent tout recalcul
        # remplacent ce nom et voient donc aussi un rejeu lancé d'ici.
        plan = plans[number]
        idle = tuple(outcome for outcome in stored.result.outcomes if unforeseen_code(outcome))
        if idle and type(plan) is DrawPlan:
            result = replay_without(stored.initial, stored.batch, plan.draw, idle)
        else:
            result = publication.resolve_turn(stored.initial, stored.batch, plan.draw)
    except Exception:  # Le motif peut nommer un ordre ou un objet caché : seule la famille de l'écart est rendue.
        return TurnVerification(number, TurnStatus.DIVERGENT, Divergence.ENGINE_REFUSAL)
    # Égalité des dataclasses : même classe et mêmes champs, tuples comparés dans l'ordre.
    if result != stored.result:
        return TurnVerification(number, TurnStatus.DIVERGENT, Divergence.DIFFERENT_RESULT)
    return TurnVerification(number, TurnStatus.CONFORMING)
