"""Runs a computer player in the background so the window never freezes."""

import threading
from time import perf_counter
from typing import Optional

from ..ai.players import Player
from ..game.moves import Move
from ..game.state import GameState

MIN_THINKING_TIME = 0.5     # seconds; an instant reply is hard to follow


class ComputerTurn:
    """One turn of the computer. To cancel it, simply forget the object:
    its result is then never read."""

    def __init__(self, player: Player, state: GameState):
        self._started = perf_counter()
        self._move: Optional[Move] = None
        self.error: Optional[Exception] = None
        self._thread = threading.Thread(target=self._think, args=(player, state), daemon=True)
        self._thread.start()

    def _think(self, player: Player, state: GameState) -> None:
        try:
            self._move = player.choose_move(state)
        except Exception as error:      # shown in the window instead of being lost
            self.error = error

    def result(self) -> Optional[Move]:
        """Return the move once it is ready, or None while still thinking."""
        if self._thread.is_alive() or perf_counter() - self._started < MIN_THINKING_TIME:
            return None
        return self._move
