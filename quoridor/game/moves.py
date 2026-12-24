"""The two kinds of move a player can make, and their text notation.

Squares are (row, col) with row 0 at the top of the screen. In notation the
columns are letters and the rows are counted from the bottom, as on a chess
board, so the bottom-left square is "a1".

A wall is named by the top-left square of the 2x2 block it sits in:

    WallMove(r, c, HORIZONTAL)  lies between rows r and r+1, over columns c, c+1
    WallMove(r, c, VERTICAL)    lies between columns c and c+1, over rows r, r+1
"""

from typing import NamedTuple, Union

HORIZONTAL = "h"
VERTICAL = "v"


class PawnMove(NamedTuple):
    row: int
    col: int


class WallMove(NamedTuple):
    row: int
    col: int
    orientation: str


Move = Union[PawnMove, WallMove]


def to_text(move: Move, size: int) -> str:
    """Write a move as text: "e2" for a pawn move, "e3h" for a wall.

    Walls use the bottom-left square of their 2x2 block, so "e3h" is the
    horizontal wall on top of squares e3 and f3.
    """
    column = chr(ord("a") + move.col)
    if isinstance(move, PawnMove):
        return f"{column}{size - move.row}"
    return f"{column}{size - move.row - 1}{move.orientation}"


def from_text(text: str, size: int) -> Move:
    """Read a move written by to_text. Raises ValueError if it is malformed."""
    orientation = text[-1:] if text[-1:] in (HORIZONTAL, VERTICAL) else ""
    square = text[:-1] if orientation else text
    if len(square) < 2 or not square[0].isalpha():
        raise ValueError(f"Not a move: {text!r}")
    col = ord(square[0]) - ord("a")
    row = size - int(square[1:])
    if orientation:
        return WallMove(row - 1, col, orientation)
    return PawnMove(row, col)
