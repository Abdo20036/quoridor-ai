"""Shared test helpers."""

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quoridor.game.state import GameState


@pytest.fixture
def random_positions():
    """A function that plays random legal games and returns every position reached."""
    def build(games=5, size=9, walls=10, max_plies=60, seed=1):
        rng = random.Random(seed)
        positions = []
        for _ in range(games):
            state = GameState.initial(size, walls)
            for _ in range(max_plies):
                positions.append(state)
                if state.winner is not None:
                    break
                walls_available = state.wall_moves() if rng.random() < 0.5 else []
                state = state.after(rng.choice(walls_available or state.pawn_moves()))
        return positions
    return build
