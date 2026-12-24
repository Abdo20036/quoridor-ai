"""Choosing which moves the search looks at.

A position has up to 128 legal walls, so searching all of them three moves deep
would mean about two million positions. The search therefore looks at every pawn
move, but only at the walls that cut the opponent's current shortest path.

These are the walls that matter most. A wall can only make the opponent's shortest
distance longer if it cuts every shortest path, so it must also cut the one checked
here. The search therefore never misses a wall that slows the opponent down
immediately. It can only miss a wall that prepares a later one.
"""

from typing import List, Tuple

from ..game.moves import HORIZONTAL, VERTICAL, Move, WallMove
from ..game.state import GameState


def walls_across_path(state: GameState, player: int) -> List[WallMove]:
    """Return the walls that cut the player's shortest path (two for each step)."""
    path = state.shortest_path(player)
    walls = []
    for (row, col), (next_row, next_col) in zip(path, path[1:]):
        if row != next_row:
            upper = min(row, next_row)
            walls += [WallMove(upper, col, HORIZONTAL), WallMove(upper, col - 1, HORIZONTAL)]
        else:
            left = min(col, next_col)
            walls += [WallMove(row, left, VERTICAL), WallMove(row - 1, left, VERTICAL)]
    return walls


def successors(state: GameState) -> List[Tuple[Move, GameState]]:
    """Return (move, position after it) for every move the search considers."""
    moves = list(state.pawn_moves())
    if state.walls_left[state.turn] > 0:
        moves += [wall for wall in walls_across_path(state, 1 - state.turn)
                  if state.is_legal(wall)]
    return [(move, state.after(move)) for move in moves]
