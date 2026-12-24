"""The evaluation function: how good is a position for a player?

The score is a weighted sum of four features. Each feature is a difference
between the two players, so what is good for one is equally bad for the other
(zero-sum), as minimax needs.

    path      steps the opponent still needs minus steps the player needs
    walls     walls the player has left minus walls the opponent has left
    mobility  legal pawn moves of the player minus those of the opponent
    race      once nobody has walls left: +1 if the player reaches the goal first, else -1

The report explains why each feature is there and how the weights were chosen.
"""

from typing import NamedTuple

from ..game.state import GameState


class Weights(NamedTuple):
    path: float = 10.0
    walls: float = 15.0
    mobility: float = 2.0
    race: float = 100.0


DEFAULT_WEIGHTS = Weights()


def features(state: GameState, player: int) -> Weights:
    """Return the value of each feature from the player's point of view."""
    opponent = 1 - player
    steps, opponent_steps = state.distance_to_goal(player), state.distance_to_goal(opponent)
    race = 0
    if state.walls_left == (0, 0):
        # Only running is left. The player to move wins a tie, as they step first.
        lead = opponent_steps - steps
        race = 1 if lead > 0 or (lead == 0 and state.turn == player) else -1
    return Weights(
        path=opponent_steps - steps,
        walls=state.walls_left[player] - state.walls_left[opponent],
        mobility=len(state.pawn_moves(player)) - len(state.pawn_moves(opponent)),
        race=race,
    )


def evaluate(state: GameState, player: int, weights: Weights = DEFAULT_WEIGHTS) -> float:
    """Return the score of a position for the player. Higher is better."""
    return sum(weight * value for weight, value in zip(weights, features(state, player)))
