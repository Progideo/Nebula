"""Noter des choix avec les réglages appris pendant l’entraînement.

C’est un petit réseau de neurones à une couche. Chaque neurone fait la somme pondérée des traits et la ramène entre −1
et 1 ; la note d’un choix est la somme pondérée des neurones. S’y ajoutent les goûts de la classe : ce que vaut pour
elle chaque trait du choix, en plus ou en moins. Aucun service extérieur n’est appelé.
"""

from dataclasses import dataclass, field
from functools import cache
import json
from math import tanh
from pathlib import Path
from typing import Mapping, Sequence

SETTINGS = Path(__file__).with_name("reglages.json")


@dataclass(frozen=True)
class Judgement:
    weights: Mapping[str, tuple[float, ...]]  # Par trait, son poids dans chaque neurone.
    votes: tuple[float, ...]  # Poids de chaque neurone dans la note.
    tastes: Mapping[str, Mapping[str, float]] = field(default_factory=dict)  # Par classe, la valeur propre d'un trait.

    def marks(self, shared: Mapping[str, float], choices: Sequence[Mapping[str, float]]) -> list[float]:
        """La note de chaque choix. `shared` : les traits que tous ces choix ont en commun."""
        base = self._sums(shared, [0.0] * len(self.votes))
        taste = next((self.tastes[name] for name in self.tastes if shared.get(name)), {})
        return [sum(vote * tanh(value) for vote, value in zip(self.votes, self._sums(traits, base)))
                + sum(value * taste.get(name, 0) for name, value in traits.items()) for traits in choices]

    def _sums(self, traits: Mapping[str, float], base: list[float]) -> list[float]:
        sums = base
        for name, value in traits.items():
            if value and name in self.weights:
                sums = [total + value * weight for total, weight in zip(sums, self.weights[name])]
        return sums


@cache
def learned_judgement() -> Judgement:
    stored = json.loads(SETTINGS.read_text("utf-8"))
    return Judgement({name: tuple(row) for name, row in stored["traits"].items()}, tuple(stored["votes"]),
                     stored["gouts"])
