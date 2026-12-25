"""Finds positions where changing one weight changes the Medium AI's move.

    python -m experiments.weight_example

It compares the chosen wall weight (15) with a low one (2) on the pruning test
positions, and keeps those where each version has a single best move.
"""

from quoridor.ai.evaluation import DEFAULT_WEIGHTS
from quoridor.ai.players import MEDIUM_DEPTH
from quoridor.ai.search import Minimax
from quoridor.game.moves import to_text

from .arena import save_results
from .pruning import POSITIONS, test_position

LOW_WALLS = DEFAULT_WEIGHTS._replace(walls=2)


def move_values(state, weights) -> dict:
    """The minimax value of every candidate move, best first."""
    scored = Minimax(state.turn, weights).move_values(state, MEDIUM_DEPTH)
    values = {to_text(move, state.size): value for value, move in scored}
    return dict(sorted(values.items(), key=lambda item: -item[1]))


def main() -> None:
    examples = []
    for index in range(POSITIONS):
        state = test_position(index)
        real, low = move_values(state, DEFAULT_WEIGHTS), move_values(state, LOW_WALLS)
        best_real, best_low = list(real.values())[:2], list(low.values())[:2]
        if (next(iter(real)) != next(iter(low))
                and best_real[0] > best_real[1] and best_low[0] > best_low[1]):
            examples.append({
                "position": index, "turn": state.turn, "pawns": state.pawns,
                "walls_left": state.walls_left,
                "walls": [to_text(wall, state.size) for wall in state.placed_walls()],
                "distances": [state.distance_to_goal(0), state.distance_to_goal(1)],
                "real": real, "low": low,
            })
            print(f"position {index}: walls=15 plays {next(iter(real))}, "
                  f"walls=2 plays {next(iter(low))}")
    save_results("weight_example", {"positions": POSITIONS, "examples": examples})


if __name__ == "__main__":
    main()
