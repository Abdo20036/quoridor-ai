"""Plays computer players against each other, several games at a time."""

import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
from typing import List, NamedTuple, Optional, Tuple

from quoridor.game.moves import Move, to_text
from quoridor.game.state import GameState

RESULTS = Path(__file__).resolve().parent / "results"

# Real games finish in well under 150 moves. Stopping at 200 and counting a draw
# only protects the experiments from two players that move back and forth forever.
MAX_PLIES = 200

OPENING_PLIES = 4      # two random moves for each player


class Entrant(NamedTuple):
    """A player that can be sent to another process: its class and its options."""
    label: str
    player_class: type
    options: dict = {}

    def create(self, seed: int):
        return self.player_class(seed=seed, **self.options)


class GameRecord(NamedTuple):
    first: str                 # label of the player who moved first
    second: str
    winner: Optional[str]      # None is a draw (MAX_PLIES reached)
    plies: int
    moves: str
    searches: dict             # label -> [(depth, nodes, seconds, value), ...]
    slowest: dict              # label -> longest time for one move, in seconds


def random_opening(plies: int, seed: int) -> Tuple[GameState, List[Move]]:
    """Play a few random moves, about a third of them walls. Returns (position, moves)."""
    rng = random.Random(seed)
    state, moves = GameState.initial(), []
    for _ in range(plies):
        walls = state.wall_moves() if rng.random() < 1 / 3 else []
        moves.append(rng.choice(walls or state.pawn_moves()))
        state = state.after(moves[-1])
    return state, moves


def play_game(first: Entrant, second: Entrant, seed: int) -> GameRecord:
    """Play one full game from a random opening. Every move is checked against the rules.

    The players are nearly deterministic, so from the normal start they would repeat
    the same few games. Games 0 and 1 share an opening, as do games 2 and 3, and so
    on, so each player gets every opening from both sides.
    """
    labels = (first.label, second.label)
    players = (first.create(2 * seed), second.create(2 * seed + 1))
    state, opening = random_opening(OPENING_PLIES, seed // 2)
    moves = [to_text(move, state.size) for move in opening]
    searches, slowest = {l: [] for l in labels}, {l: 0.0 for l in labels}
    while state.winner is None and len(moves) < MAX_PLIES:
        player, label = players[state.turn], labels[state.turn]
        start = perf_counter()
        move = player.choose_move(state)
        slowest[label] = max(slowest[label], perf_counter() - start)
        reason = state.illegal_reason(move)
        if reason:
            raise AssertionError(f"{label} played an illegal move: {reason}")
        if player.last_search:
            info = player.last_search
            searches[label].append((info.depth, info.nodes, info.seconds, info.value))
        moves.append(to_text(move, state.size))
        state = state.after(move)
    winner = None if state.winner is None else labels[state.winner]
    return GameRecord(*labels, winner, len(moves), " ".join(moves), searches, slowest)


def alternating_games(a: Entrant, b: Entrant, games: int) -> list:
    """The jobs for one match-up: a moves first in even games, b in odd games."""
    return [(a, b, game) if game % 2 == 0 else (b, a, game) for game in range(games)]


def run_games(jobs: list, workers: int) -> list:
    """Play all jobs in parallel and return the records in the same order.

    For players with a time limit, use fewer workers than there are CPU cores.
    Otherwise the games slow each other down and the search gets less deep.
    """
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(play_game, *zip(*jobs)))


def score(records: list, label: str) -> float:
    """Share of games won, with a draw as half a win."""
    return sum(1.0 if r.winner == label else 0.5 if r.winner is None else 0.0
               for r in records) / len(records)


def physical_cores() -> int:
    """Half of the logical cores, as most CPUs report two for each physical core."""
    return max(1, (os.cpu_count() or 2) // 2)


def save_results(name: str, data) -> Path:
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}.json"
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path


def load_results(name: str):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))
