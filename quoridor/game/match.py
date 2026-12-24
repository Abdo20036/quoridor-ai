"""A match: the settings, the positions played so far, and undo/redo."""

from dataclasses import dataclass
from typing import List, Optional

from .moves import Move
from .state import DEFAULT_SIZE, DEFAULT_WALLS, GameState

LEVELS = ("easy", "medium", "hard")


class IllegalMove(Exception):
    """Raised when a move breaks the rules. The message can be shown to the player."""


@dataclass(frozen=True)
class MatchSettings:
    size: int = DEFAULT_SIZE
    walls: int = DEFAULT_WALLS
    ai_level: Optional[str] = None   # None means Human vs Human
    human_side: int = 0              # which player the human is against the computer

    @property
    def vs_computer(self) -> bool:
        return self.ai_level is not None


class Match:
    """The history is a list of positions, and `ply` points at the current one.

    Undo and redo only move the pointer. Playing a move after an undo drops the
    positions that were undone.
    """

    def __init__(self, settings: MatchSettings):
        self.settings = settings
        self._states: List[GameState] = [GameState.initial(settings.size, settings.walls)]
        self._moves: List[Move] = []
        self.ply = 0

    @property
    def state(self) -> GameState:
        return self._states[self.ply]

    @property
    def moves(self) -> List[Move]:
        """The moves that led to the current position."""
        return self._moves[:self.ply]

    @property
    def computer_to_move(self) -> bool:
        return self.state.winner is None and not self._is_human_turn(self.ply)

    def play(self, move: Move) -> None:
        reason = self.state.illegal_reason(move)
        if reason:
            raise IllegalMove(reason)
        next_state = self.state.after(move)
        del self._states[self.ply + 1:]
        del self._moves[self.ply:]
        self._states.append(next_state)
        self._moves.append(move)
        self.ply += 1

    # ----- Undo and redo -----

    def _is_human_turn(self, ply: int) -> bool:
        if not self.settings.vs_computer:
            return True
        return self._states[ply].turn == self.settings.human_side

    def _undo_target(self) -> Optional[int]:
        """The last earlier position where a human was to move.

        Against the computer this takes back the computer's reply as well.
        """
        for ply in range(self.ply - 1, -1, -1):
            if self._is_human_turn(ply):
                return ply
        return None

    def _redo_target(self) -> Optional[int]:
        last = len(self._states) - 1
        for ply in range(self.ply + 1, last + 1):
            if self._is_human_turn(ply) or ply == last:
                return ply
        return None

    @property
    def can_undo(self) -> bool:
        return self._undo_target() is not None

    @property
    def can_redo(self) -> bool:
        return self._redo_target() is not None

    def undo(self) -> bool:
        target = self._undo_target()
        if target is not None:
            self.ply = target
        return target is not None

    def redo(self) -> bool:
        target = self._redo_target()
        if target is not None:
            self.ply = target
        return target is not None
