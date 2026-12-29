"""Entraîne le joueur virtuel en lui faisant jouer des parties contre lui-même. Demande `pip install numpy`.

    PYTHONPATH=src python3 outils/entrainement_ia.py entrainer --minutes 60    # améliore les réglages
    PYTHONPATH=src python3 outils/entrainement_ia.py entrainer --zero          # repart de réglages tirés au hasard
    PYTHONPATH=src python3 outils/entrainement_ia.py comparer AUTRE.json       # contre une autre version

Les réglages sont dans src/nebula/ia/reglages.json. Méthode : une stratégie d'évolution. À chaque génération, des
variantes tirées au hasard autour des réglages actuels jouent des parties, chacune face à la variante opposée, à places
échangées. Les réglages avancent vers celles qui marquent le plus. Une partie sur deux est en CRUEL, l'autre en
standard, avec les sept classes. Les cartes, leur taille, le nombre de joueurs et la durée varient.

Les goûts de chaque classe ne changent pas ici : ils ont été appris sur de vraies parties, hors du dépôt (NBL-D515).
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
from pathlib import Path
import pickle
from random import Random
from tempfile import gettempdir
from time import monotonic

import numpy as np

from nebula.creation.first_turn import pilot_reports, pilot_snapshot
from nebula.creation.launch import (
    CRUEL_PLAYERS, CRUEL_ROLE, MAX_PLAYERS, MAX_TURNS, MAX_WORLDS_PER_PLAYER, MIN_PLAYERS, MIN_TURNS,
    MIN_WORLDS_PER_PLAYER, Seat, prepare_start)
from nebula.creation.treasure_setup import place_treasures
from nebula.ia.judgement import SETTINGS
from nebula.ia.player import virtual_orders
from nebula.ia.seats import deposit
from nebula.partie.publication import seed_treasure_reports
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.orders import CRUEL_TURNS, game_profile
from nebula.regles.research import CLASSES
from nebula.regles.result import following_snapshot
from nebula.regles.turn_random import joint_seed_value

NEURONS = 32
MAPS = 200  # Cartes d'entraînement par mode ; celles de `comparer` sont au-delà.
H = datetime(2030, 1, 1, tzinfo=timezone.utc)


class Network:
    """Les réglages sous forme de tableau, pour noter vite et pour les faire varier d'un bloc."""

    def __init__(self, names: tuple[str, ...], values: np.ndarray, tastes: dict[str, np.ndarray]):
        """`tastes` : par classe, un nombre par trait. Un duel ne les change pas."""
        self.names, self.values, self.tastes = names, values.astype(np.float32), tastes
        self._rank = {name: rank for rank, name in enumerate(names)}
        self._votes = self.values[-NEURONS:]
        self._rows = self.values[:-NEURONS].reshape(len(names), NEURONS)

    @classmethod
    def read(cls, path: Path) -> "Network":
        stored = json.loads(path.read_text("utf-8"))
        names = tuple(sorted(stored["traits"]))
        tastes = {role: np.array([own.get(name, 0) for name in names], dtype=np.float32)
                  for role, own in stored["gouts"].items()}
        return cls(names, np.array([x for name in names for x in stored["traits"][name]] + stored["votes"]), tastes)

    def write(self, path: Path) -> None:
        """Un trait par ligne, pour que Git montre ce qui change."""
        rows = [f'  {json.dumps(name)}: {json.dumps([round(float(x), 4) for x in row])}'
                for name, row in zip(self.names, self._rows)]
        votes = json.dumps([round(float(x), 4) for x in self._votes])
        own = [f"  {json.dumps(role)}: " + json.dumps({name: round(float(x), 3) for name, x in zip(self.names, row)
                                                       if abs(x) >= .001}) for role, row in sorted(self.tastes.items())]
        path.write_text('{\n "traits": {\n' + ",\n".join(rows) + '\n },\n "gouts": {\n' + ",\n".join(own)
                        + f'\n }},\n "votes": {votes}\n}}\n', "utf-8")

    def marks(self, shared, choices) -> list[float]:
        """Même calcul que `Judgement.marks`."""
        table = np.zeros((len(choices), len(self.names)), dtype=np.float32)
        for row, traits in enumerate(choices):
            for name, value in traits.items():
                if name in self._rank:
                    table[row, self._rank[name]] = value
        common = np.zeros(len(self.names), dtype=np.float32)
        for name, value in shared.items():
            if name in self._rank:
                common[self._rank[name]] = value
        notes = np.tanh(table @ self._rows + common @ self._rows) @ self._votes
        role = next((role for role in self.tastes if shared.get(role)), None)
        return (notes if role is None else notes + table @ self.tastes[role]).tolist()


# ---------------------------------------------------------------------------------------------- jouer


def _shape(rng: Random, number: int, cruel: bool) -> tuple[list[str], int, int]:
    """Classes, dernier tour et nombre de mondes. Tout ce qu'un administrateur peut choisir varie : entraînée sur des
    cartes d'une seule taille, l'IA perdait presque tout son progrès sur les autres."""
    if cruel:
        roles, turns = [CRUEL_ROLE] * CRUEL_PLAYERS, CRUEL_TURNS
    else:  # Deux cartes sur trois à sept joueurs, le nombre des parties où une IA tient une place.
        players = rng.randint(MIN_PLAYERS + 1, MAX_PLAYERS) if number % 3 == 0 else MIN_PLAYERS
        ordered = sorted(CLASSES)
        roles, turns = [ordered[rank % len(ordered)] for rank in range(players)], rng.randint(MIN_TURNS, MAX_TURNS)
    return roles, turns, len(roles) * rng.randint(MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER)


def starting_position(number: int, cruel: bool):
    """La carte `number`, créée une fois puis gardée : la créer prend plus de temps que d'y jouer."""
    kept = Path(gettempdir()) / "nebula-entrainement" / f"{'cruel' if cruel else 'standard'}-{number}.pickle"
    if not kept.exists():
        roles, turns, worlds = _shape(Random(number), number, cruel)
        seats = tuple(Seat(f"absent-{rank:02}", f"IA {rank:02}", role, turns) for rank, role in enumerate(roles, 1))
        start, treasures = prepare_start(f"entrainement-{number}", seats, seed=number, worlds=worlds, cruel=cruel)
        initial = pilot_snapshot(start, game_profile(cruel=cruel), "tour-1", place_treasures(treasures, start))
        reports = seed_treasure_reports(initial, pilot_reports(start, initial))
        kept.parent.mkdir(exist_ok=True)
        partial = kept.with_suffix(f".{monotonic()}")
        partial.write_bytes(pickle.dumps((dict(start.bindings), reports, initial)))
        partial.replace(kept)
    return pickle.loads(kept.read_bytes())


def play(number: int, cruel: bool, players: list, seed: int) -> list[tuple[str, int]]:
    """Joue une partie entière. `players` : une façon de noter les choix par place. Rend la classe et les points."""
    members, reports, state = starting_position(number, cruel)
    app = GameTurns(members, reports, clock=lambda: now[0], mode=Mode.AUTOMATED)
    accounts, digest, now = {player: account for account, player in members.items()}, f"{seed:064x}", [H]
    while True:
        turn = state.turn
        app.open(state, H + timedelta(days=turn))
        for player, marks in zip(state.players, players):
            account = accounts[player.id]
            deposit(app, account, turn, virtual_orders(
                app.report(account, turn - 1), state.profile, app.own_fiche(account), marks))
        now[0] = H + timedelta(days=turn)
        app.close(turn)
        app.resolve(turn, lambda key, bound: joint_seed_value(digest, f"{turn:064x}", key, bound))
        app.publish(turn)
        result = app._publication._resolved[turn].result
        if turn == state.final_turn:
            points = {score.player: score.total for score in result.scores}
            return [(player.role, points[player.id]) for player in state.players]
        state = following_snapshot(state, result, f"tour-{turn + 1}")


def duel(first: Network, second: Network, number: int, cruel: bool, seed: int):
    """Deux parties sur la même carte, places échangées. Rend, par place, la classe et les points de chacun."""
    seats = range(len(starting_position(number, cruel)[0]))
    sides = [play(number, cruel, [(first if (rank + turned) % 2 else second).marks for rank in seats], seed)
             for turned in (0, 1)]
    return [(role, sides[(rank + 1) % 2][rank][1], sides[rank % 2][rank][1])
            for rank, (role, _) in enumerate(sides[0])]


# ----------------------------------------------------------------------------------------- entraîner


@lru_cache(maxsize=1)
def _noise(seed: int, size: int) -> np.ndarray:
    return np.random.default_rng(seed).normal(size=size).astype(np.float32)


def _trial(task):
    network, spread, seed, number, cruel = task
    shift = spread * _noise(seed, len(network.values))
    first, second = (Network(network.names, network.values + side * shift, network.tastes) for side in (1, -1))
    return duel(first, second, number, cruel, seed)


def train(network: Network, options) -> Network:
    rng, scale, best = np.random.default_rng(options.graine), {}, network.values.copy()
    speed, energy, generation = np.zeros_like(best), np.zeros_like(best), 0
    end = monotonic() + 60 * options.minutes
    with ProcessPoolExecutor(options.processus) as pool:
        while monotonic() < end:
            generation += 1
            network = Network(network.names, best, network.tastes)
            tasks = [(network, options.ecart, int(rng.integers(1 << 31)), int(rng.integers(1, MAPS + 1)),
                      rank % 2 == 0) for rank in range(options.variantes)]
            trials = list(pool.map(_trial, tasks))
            gains = np.array([_gain(trial, task[-1], scale) for trial, task in zip(trials, tasks)])
            gains /= np.abs(gains).mean() + 1e-9
            slope = sum(gain * _noise(task[2], len(best)) for gain, task in zip(gains, tasks)) / len(tasks)
            speed, energy = .9 * speed + .1 * slope, .99 * energy + .01 * slope ** 2
            step = speed / (1 - .9 ** generation) / (np.sqrt(energy / (1 - .99 ** generation)) + 1e-8)
            best = (best + options.pas * step).astype(np.float32)
            if generation % 10 == 0:
                Network(network.names, best, network.tastes).write(options.sortie)
                print(generation, {key: round(value) for key, value in sorted(scale.items())}, flush=True)
    return Network(network.names, best, network.tastes)


def _gain(trial, cruel: bool, scale: dict) -> float:
    """Écart moyen entre les deux camps. Chaque classe pèse autant, qu'elle marque peu ou beaucoup de points."""
    gains = []
    for role, first, second in trial:
        key = f"{'cruel' if cruel else 'standard'} {role}"
        level = abs(first + second) / 2
        scale[key] = .98 * scale.get(key, level) + .02 * level
        gains.append((first - second) / max(300, scale[key]))
    return sum(gains) / len(gains)


def compare(first: Network, second: Network, options) -> None:
    """Sur des cartes que l'entraînement n'a pas vues."""
    for cruel in (True, False):
        tasks = [(first, second, MAPS + number, cruel, number) for number in range(1, options.cartes + 1)]
        with ProcessPoolExecutor(options.processus) as pool:
            duels = list(pool.map(duel, *zip(*tasks)))
        won = sum(sum(a for _, a, _ in seats) > sum(b for _, _, b in seats) for seats in duels)
        print("CRUEL" if cruel else "standard", f": {won} cartes gagnées sur {len(duels)}")
        for role in sorted({role for seats in duels for role, _, _ in seats}):
            points = [(a, b) for seats in duels for name, a, b in seats if name == role]
            print("  ", role, *(round(sum(side) / len(points)) for side in zip(*points)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("entrainer", "comparer"))
    parser.add_argument("autre", nargs="?", type=Path)
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--processus", type=int, default=4)
    parser.add_argument("--variantes", type=int, default=24)
    parser.add_argument("--ecart", type=float, default=.05, help="ampleur des variations essayées")
    parser.add_argument("--pas", type=float, default=.01, help="ampleur de chaque progrès")
    parser.add_argument("--graine", type=int, default=1)
    parser.add_argument("--cartes", type=int, default=16)
    parser.add_argument("--zero", action="store_true", help="repartir de réglages tirés au hasard")
    parser.add_argument("--sortie", type=Path, default=SETTINGS)
    options = parser.parse_args()
    network = Network.read(SETTINGS)
    if options.action == "comparer":
        return compare(network, Network.read(options.autre), options)
    if options.zero:
        network.values = np.random.default_rng(options.graine).normal(size=len(network.values)).astype(np.float32) * .1
        network = Network(network.names, network.values, {})
    train(network, options).write(options.sortie)


if __name__ == "__main__":
    main()
