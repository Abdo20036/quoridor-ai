"""Breadth-first search (BFS) on the board.

One BFS answers every path question in the project: the path rule for walls,
the Greedy AI, the evaluation function and the choice of candidate walls.

The search starts from a player's goal row and spreads outwards one step at a
time, so layer d is the set of squares exactly d steps from the goal. Pawns are
ignored: the path rule is only about walls.

A set of squares is stored as one integer, where bit (row * size + col) is 1 if
the square is in the set. Moving a whole set one step is then a single shift,
which makes this BFS several times faster than a queue of squares. The AI calls
it thousands of times per move, so the speed matters.
"""

from functools import lru_cache
from typing import Optional, Tuple

Layers = Tuple[int, ...]


@lru_cache(maxsize=None)
def _board_masks(size: int) -> Tuple[int, int]:
    """Return (all squares, squares not in the last column) as bit sets."""
    row = (1 << size) - 1
    all_squares = 0
    not_last_column = 0
    for r in range(size):
        all_squares |= row << (r * size)
        not_last_column |= (row >> 1) << (r * size)
    return all_squares, not_last_column


@lru_cache(maxsize=40_000)
def distance_layers(size: int, blocked_down: int, blocked_right: int,
                    goal_row: int) -> Layers:
    """Return the BFS layers from goal_row: element d holds the squares at distance d.

    blocked_down has a 1 for each square with a wall on its bottom edge, and
    blocked_right for each square with a wall on its right edge. The result is
    cached, because a pawn move does not change any distance.
    """
    all_squares, not_last_column = _board_masks(size)
    open_down = all_squares & ~blocked_down
    open_right = not_last_column & ~blocked_right

    frontier = ((1 << size) - 1) << (goal_row * size)
    unvisited = all_squares & ~frontier
    layers = []
    while frontier:
        layers.append(frontier)
        frontier = (
            ((frontier & open_down) << size)      # step down
            | ((frontier >> size) & open_down)    # step up
            | ((frontier & open_right) << 1)      # step right
            | ((frontier >> 1) & open_right)      # step left
        ) & unvisited
        unvisited &= ~frontier
    return tuple(layers)


def distance_from(layers: Layers, square_bit: int) -> Optional[int]:
    """Return how far a square is from the goal, or None if it is cut off."""
    for distance, layer in enumerate(layers):
        if layer & square_bit:
            return distance
    return None
