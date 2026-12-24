"""The rules of two-player Quoridor.

A GameState is one position. It is never changed after it is created: after()
returns a new position. This keeps the AI search simple (nothing to undo) and
makes undo/redo a plain list of positions.
"""

from typing import List, Optional, Tuple

from .moves import HORIZONTAL, VERTICAL, Move, PawnMove, WallMove
from .pathfinding import Layers, distance_from, distance_layers

DEFAULT_SIZE = 9
DEFAULT_WALLS = 10

Square = Tuple[int, int]

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
DIRECTIONS = (UP, DOWN, LEFT, RIGHT)
SIDEWAYS = {UP: (LEFT, RIGHT), DOWN: (LEFT, RIGHT),
            LEFT: (UP, DOWN), RIGHT: (UP, DOWN)}


class GameState:
    """One position: the pawns, the walls, the walls left and whose turn it is.

    Player 0 starts at the bottom and moves up to row 0. Player 1 starts at the
    top and moves down to the last row.
    """

    __slots__ = ("size", "pawns", "walls_left", "turn", "h_walls", "v_walls",
                 "blocked_down", "blocked_right")

    def __init__(self, size, pawns, walls_left, turn, h_walls=0, v_walls=0):
        self.size = size
        self.pawns = pawns            # (square of player 0, square of player 1)
        self.walls_left = walls_left  # (walls of player 0, walls of player 1)
        self.turn = turn
        # Walls are bit sets indexed by the wall's (row, col).
        self.h_walls = h_walls
        self.v_walls = v_walls
        # A wall is two squares long, so it blocks the edge of two squares.
        self.blocked_down = h_walls | (h_walls << 1)
        self.blocked_right = v_walls | (v_walls << size)

    @classmethod
    def initial(cls, size: int = DEFAULT_SIZE, walls: int = DEFAULT_WALLS) -> "GameState":
        """Return the starting position. The size must be odd to have a centre column."""
        if size < 3 or size % 2 == 0:
            raise ValueError("The board size must be an odd number of at least 3")
        if walls < 0:
            raise ValueError("The number of walls cannot be negative")
        middle = size // 2
        return cls(size, ((size - 1, middle), (0, middle)), (walls, walls), turn=0)

    # ----- Basic questions about the position -----

    def goal_row(self, player: int) -> int:
        return 0 if player == 0 else self.size - 1

    @property
    def winner(self) -> Optional[int]:
        """The player who has reached the goal row, or None."""
        if self.pawns[0][0] == 0:
            return 0
        if self.pawns[1][0] == self.size - 1:
            return 1
        return None

    def _bit(self, square: Square) -> int:
        return 1 << (square[0] * self.size + square[1])

    def can_step(self, square: Square, direction: Square) -> bool:
        """True if no wall and no board edge blocks one step from square."""
        row, col = square
        if direction == DOWN:
            return row < self.size - 1 and not self.blocked_down & self._bit(square)
        if direction == RIGHT:
            return col < self.size - 1 and not self.blocked_right & self._bit(square)
        if direction == UP:
            return row > 0 and not self.blocked_down & self._bit((row - 1, col))
        return col > 0 and not self.blocked_right & self._bit((row, col - 1))

    # ----- Path-finding -----

    def goal_layers(self, player: int) -> Layers:
        """BFS layers from the player's goal row (see pathfinding.py)."""
        return distance_layers(self.size, self.blocked_down, self.blocked_right,
                               self.goal_row(player))

    def distance_to_goal(self, player: int, square: Optional[Square] = None) -> Optional[int]:
        """Steps from square (default: the pawn) to the player's goal, or None."""
        if square is None:
            square = self.pawns[player]
        return distance_from(self.goal_layers(player), self._bit(square))

    def shortest_path(self, player: int) -> List[Square]:
        """Return one shortest path, from the pawn's square to the goal row."""
        layers = self.goal_layers(player)
        square = self.pawns[player]
        path = [square]
        for distance in range(distance_from(layers, self._bit(square)) - 1, -1, -1):
            for direction in DIRECTIONS:
                if self.can_step(square, direction):
                    neighbour = (square[0] + direction[0], square[1] + direction[1])
                    if layers[distance] & self._bit(neighbour):
                        square = neighbour
                        path.append(square)
                        break
        return path

    # ----- Legal moves -----

    def pawn_moves(self, player: Optional[int] = None) -> List[PawnMove]:
        """Every legal pawn move, including jumps, for player (default: to move)."""
        if player is None:
            player = self.turn
        pawn, opponent = self.pawns[player], self.pawns[1 - player]
        moves = []
        for direction in DIRECTIONS:
            if not self.can_step(pawn, direction):
                continue
            target = (pawn[0] + direction[0], pawn[1] + direction[1])
            if target != opponent:
                moves.append(PawnMove(*target))
            elif self.can_step(opponent, direction):
                # Jump straight over the opponent.
                moves.append(PawnMove(target[0] + direction[0], target[1] + direction[1]))
            else:
                # The straight jump is blocked, so go diagonally around the opponent.
                for side in SIDEWAYS[direction]:
                    if self.can_step(opponent, side):
                        moves.append(PawnMove(target[0] + side[0], target[1] + side[1]))
        return moves

    def _wall_conflict(self, wall: WallMove) -> Optional[str]:
        """Explain why a wall does not fit on the board, or return None if it does."""
        row, col, orientation = wall
        last = self.size - 2
        if not (0 <= row <= last and 0 <= col <= last):
            return "A wall must be completely on the board."
        bit = self._bit((row, col))
        if orientation == HORIZONTAL:
            same, crossing, neighbour_step = self.h_walls, self.v_walls, 1
            has_before, has_after = col > 0, col < last
        else:
            same, crossing, neighbour_step = self.v_walls, self.h_walls, self.size
            has_before, has_after = row > 0, row < last
        if crossing & bit:
            return "Walls cannot cross."
        if (same & bit
                or (has_before and same & (bit >> neighbour_step))
                or (has_after and same & (bit << neighbour_step))):
            return "Walls cannot overlap."
        return None

    def illegal_reason(self, move: Move) -> Optional[str]:
        """Return None if the move is legal, or a message that says why it is not."""
        if self.winner is not None:
            return "The game is over."
        if isinstance(move, PawnMove):
            return None if move in self.pawn_moves() else "Your pawn cannot move there."
        if self.walls_left[self.turn] == 0:
            return "You have no walls left."
        conflict = self._wall_conflict(move)
        if conflict:
            return conflict
        if not self.after(move).both_have_a_path():
            return "That wall would close the last path to the goal."
        return None

    def is_legal(self, move: Move) -> bool:
        return self.illegal_reason(move) is None

    def both_have_a_path(self) -> bool:
        """The path rule: each player can still reach their goal row."""
        return (self.distance_to_goal(0) is not None
                and self.distance_to_goal(1) is not None)

    def wall_moves(self) -> List[WallMove]:
        """Every legal wall placement for the player to move."""
        if self.walls_left[self.turn] == 0:
            return []
        walls = (WallMove(row, col, orientation)
                 for row in range(self.size - 1)
                 for col in range(self.size - 1)
                 for orientation in (HORIZONTAL, VERTICAL))
        return [wall for wall in walls if self.is_legal(wall)]

    # ----- Playing a move -----

    def after(self, move: Move) -> "GameState":
        """Return the position after a move. The caller must check it is legal."""
        player = self.turn
        if isinstance(move, PawnMove):
            square = (move.row, move.col)
            pawns = (square, self.pawns[1]) if player == 0 else (self.pawns[0], square)
            return GameState(self.size, pawns, self.walls_left, 1 - player,
                             self.h_walls, self.v_walls)
        left = self.walls_left
        left = (left[0] - 1, left[1]) if player == 0 else (left[0], left[1] - 1)
        h_walls, v_walls = self.h_walls, self.v_walls
        bit = self._bit((move.row, move.col))
        if move.orientation == HORIZONTAL:
            h_walls |= bit
        else:
            v_walls |= bit
        return GameState(self.size, self.pawns, left, 1 - player, h_walls, v_walls)

    def placed_walls(self) -> List[WallMove]:
        """Every wall on the board, for drawing."""
        return [WallMove(row, col, orientation)
                for orientation, walls in ((HORIZONTAL, self.h_walls), (VERTICAL, self.v_walls))
                for row in range(self.size - 1)
                for col in range(self.size - 1)
                if walls & self._bit((row, col))]
