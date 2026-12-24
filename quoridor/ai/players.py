"""The computer players.

Every player has the same interface, choose_move(state), so the game window and
the experiments can use any of them.
"""

import random
from dataclasses import dataclass
from time import perf_counter
from typing import Optional

from ..game.moves import Move
from ..game.state import GameState
from .evaluation import DEFAULT_WEIGHTS, Weights
from .search import AlphaBeta, Minimax

MEDIUM_DEPTH = 3
HARD_TIME_LIMIT = 2.0      # seconds per move, from the project requirements
SAFETY_MARGIN = 0.1        # stop early so the move is always back in time


@dataclass(frozen=True)
class SearchInfo:
    """What the last search did, for the side panel and the experiments."""
    depth: int
    nodes: int
    seconds: float
    value: float


class Player:
    """Base class for the computer players."""

    name = "Player"

    def __init__(self, seed: Optional[int] = None):
        self.rng = random.Random(seed)
        self.last_search: Optional[SearchInfo] = None

    def choose_move(self, state: GameState) -> Move:
        raise NotImplementedError


class RandomPlayer(Player):
    """Plays any legal move. Only used as a baseline in the experiments.

    It first picks a pawn move or a wall with equal chance. Picking from all legal
    moves at once would nearly always give a wall, since there are far more of them.
    """

    name = "Random"

    def choose_move(self, state: GameState) -> Move:
        walls = state.wall_moves() if self.rng.random() < 0.5 else []
        return self.rng.choice(walls or state.pawn_moves())


class GreedyPlayer(Player):
    """Easy level: always steps along the shortest path and never places a wall."""

    name = "Easy"

    def choose_move(self, state: GameState) -> Move:
        player = state.turn
        moves = state.pawn_moves()
        distances = [state.distance_to_goal(player, move) for move in moves]
        shortest = min(distances)
        return self.rng.choice([move for move, distance in zip(moves, distances)
                                if distance == shortest])


class MinimaxPlayer(Player):
    """Medium level: plain minimax with a fixed depth."""

    name = "Medium"

    def __init__(self, seed: Optional[int] = None, depth: int = MEDIUM_DEPTH,
                 weights: Weights = DEFAULT_WEIGHTS):
        super().__init__(seed)
        self.depth = depth
        self.weights = weights

    def choose_move(self, state: GameState) -> Move:
        start = perf_counter()
        search = Minimax(state.turn, self.weights, self.rng)
        move, value = search.best_move(state, self.depth)
        self.last_search = SearchInfo(self.depth, search.nodes, perf_counter() - start, value)
        return move


class AlphaBetaPlayer(Player):
    """Hard level: alpha-beta with move ordering and iterative deepening."""

    name = "Hard"

    def __init__(self, seed: Optional[int] = None, time_limit: float = HARD_TIME_LIMIT,
                 weights: Weights = DEFAULT_WEIGHTS):
        super().__init__(seed)
        self.time_limit = time_limit
        self.weights = weights

    def choose_move(self, state: GameState) -> Move:
        start = perf_counter()
        search = AlphaBeta(state.turn, self.weights, self.rng)
        move, value, depth = search.deepen(state, self.time_limit - SAFETY_MARGIN)
        self.last_search = SearchInfo(depth, search.nodes, perf_counter() - start, value)
        return move


PLAYERS_BY_LEVEL = {"easy": GreedyPlayer, "medium": MinimaxPlayer, "hard": AlphaBetaPlayer}


def create_player(level: str, seed: Optional[int] = None) -> Player:
    """Return the computer player for a level: "easy", "medium" or "hard"."""
    return PLAYERS_BY_LEVEL[level](seed)
