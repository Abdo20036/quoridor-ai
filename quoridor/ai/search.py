"""Minimax and alpha-beta search.

MAX is the player choosing a move, MIN is the opponent. Both searches score a
position the same way, so at equal depth they find the same value. Alpha-beta
only skips branches that cannot change it.
"""

import math
import random
from time import perf_counter
from typing import List, Optional, Tuple

from ..game.moves import Move
from ..game.state import GameState
from .candidates import successors
from .evaluation import DEFAULT_WEIGHTS, Weights, evaluate

WIN_SCORE = 10_000


class OutOfTime(Exception):
    """Raised inside the search when the time limit is reached."""


class Minimax:
    """Plain minimax to a fixed depth: every candidate move is searched."""

    def __init__(self, player: int, weights: Weights = DEFAULT_WEIGHTS,
                 rng: Optional[random.Random] = None):
        self.player = player          # this is MAX
        self.weights = weights
        self.rng = rng or random.Random()
        self.nodes = 0                # positions visited, for the experiments

    def move_values(self, state: GameState, depth: int) -> List[Tuple[float, Move]]:
        """Return the minimax value of every candidate move."""
        return [(self._value(child, depth - 1, ply=1), move)
                for move, child in successors(state)]

    def best_move(self, state: GameState, depth: int) -> Tuple[Move, float]:
        """Return the best move for MAX and its value. Equal moves are chosen at random."""
        scored = self.move_values(state, depth)
        best = max(value for value, _ in scored)
        return self.rng.choice([move for value, move in scored if value == best]), best

    def _leaf_value(self, state: GameState, depth: int, ply: int) -> Optional[float]:
        """Return the value of a finished game or a depth-limit position, else None."""
        winner = state.winner
        if winner is not None:
            # Taking away the ply makes a quick win better than a slow one.
            return WIN_SCORE - ply if winner == self.player else ply - WIN_SCORE
        if depth == 0:
            return evaluate(state, self.player, self.weights)
        return None

    def _value(self, state: GameState, depth: int, ply: int) -> float:
        self.nodes += 1
        value = self._leaf_value(state, depth, ply)
        if value is not None:
            return value
        values = [self._value(child, depth - 1, ply + 1) for _, child in successors(state)]
        return max(values) if state.turn == self.player else min(values)


class AlphaBeta(Minimax):
    """Alpha-beta pruning, with optional move ordering, time limit and iterative deepening."""

    def __init__(self, player: int, weights: Weights = DEFAULT_WEIGHTS,
                 rng: Optional[random.Random] = None, ordering: bool = True):
        super().__init__(player, weights, rng)
        self.ordering = ordering
        self.deadline = math.inf

    def best_move(self, state: GameState, depth: int) -> Tuple[Move, float]:
        children = self._shuffled_children(state)
        move, value, _ = self._search_root(children, depth)
        return move, value

    def deepen(self, state: GameState, time_limit: float,
               max_depth: int = 60) -> Tuple[Move, float, int]:
        """Iterative deepening: search depth 1, 2, 3, ... until the time is up.

        Returns the move, its value and the last depth that was fully searched.
        The best move of each depth is tried first at the next depth. For that
        reason a depth that was cut short is still useful: if a different move
        beat it before the time ran out, that move is the better choice.
        """
        self.deadline = perf_counter() + time_limit
        children = self._shuffled_children(state)
        best, value, completed = children[0][0], 0.0, 0
        for depth in range(1, max_depth + 1):
            move, new_value, finished = self._search_root(children, depth)
            if move is not None:
                best, value = move, new_value
            if not finished:
                break
            completed = depth
            if abs(value) > WIN_SCORE / 2:
                break                  # the game is decided, so deeper cannot help
            children.sort(key=lambda child: child[0] != best)
        return best, value, completed

    def _shuffled_children(self, state: GameState):
        """The root moves in search order. Shuffling first picks randomly among equals."""
        children = successors(state)
        self.rng.shuffle(children)
        return self._order(children, maximizing=True) if self.ordering else children

    def _search_root(self, children, depth: int) -> Tuple[Optional[Move], float, bool]:
        """Search every root move. Returns (best move, value, finished in time)."""
        best, alpha = None, -math.inf
        try:
            for move, child in children:
                value = self._value(child, depth - 1, 1, alpha, math.inf)
                if value > alpha:
                    best, alpha = move, value
        except OutOfTime:
            return best, alpha, False
        return best, alpha, True

    def _order(self, children, maximizing: bool):
        """Put the moves that look best first, so that more branches are cut."""
        return sorted(children, reverse=maximizing,
                      key=lambda child: evaluate(child[1], self.player, self.weights))

    def _value(self, state: GameState, depth: int, ply: int,
               alpha: float = -math.inf, beta: float = math.inf) -> float:
        """alpha: what MAX can already get elsewhere. beta: the same for MIN."""
        if perf_counter() > self.deadline:
            raise OutOfTime
        self.nodes += 1
        value = self._leaf_value(state, depth, ply)
        if value is not None:
            return value

        maximizing = state.turn == self.player
        children = successors(state)
        if self.ordering and depth > 1:
            children = self._order(children, maximizing)

        if maximizing:
            for _, child in children:
                alpha = max(alpha, self._value(child, depth - 1, ply + 1, alpha, beta))
                if alpha >= beta:
                    break              # MIN already has something better elsewhere
            return alpha
        for _, child in children:
            beta = min(beta, self._value(child, depth - 1, ply + 1, alpha, beta))
            if beta <= alpha:
                break                  # MAX already has something better elsewhere
        return beta
