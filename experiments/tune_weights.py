"""Chooses the evaluation weights by self-play.

    python -m experiments.tune_weights walls      (or mobility, or race)

Copies of the same search with different values of one weight play a round robin.
The path weight stays at 10, because only the ratios between weights matter.
The depth is fixed, so the weights are the only difference between the players.
"""

import sys
from itertools import combinations

from quoridor.ai.evaluation import DEFAULT_WEIGHTS
from quoridor.ai.players import MEDIUM_DEPTH, Player
from quoridor.ai.search import AlphaBeta

from .arena import Entrant, alternating_games, run_games, save_results, score

VALUES = {
    "walls": (0, 2, 5, 10, 15, 20, 30),
    "mobility": (0, 1, 2, 4, 8),
    "race": (0, 10, 30, 100, 300),
}
GAMES_PER_PAIR = {"walls": 40, "mobility": 60, "race": 60}
WORKERS = 4


class FixedDepthPlayer(Player):
    """Alpha-beta to a fixed depth: the same choices as Medium, but faster."""

    def __init__(self, seed, weights):
        super().__init__(seed)
        self.weights = weights

    def choose_move(self, state):
        return AlphaBeta(state.turn, self.weights, self.rng).best_move(state, MEDIUM_DEPTH)[0]


def main(feature: str) -> None:
    entrants = [Entrant(str(value), FixedDepthPlayer,
                        {"weights": DEFAULT_WEIGHTS._replace(**{feature: value})})
                for value in VALUES[feature]]
    jobs = [job for a, b in combinations(entrants, 2)
            for job in alternating_games(a, b, GAMES_PER_PAIR[feature])]
    records = run_games(jobs, WORKERS)

    rows = []
    print(f"{feature:>10}  win rate  games")
    for entrant in entrants:
        played = [r for r in records if entrant.label in (r.first, r.second)]
        rows.append({"value": float(entrant.label), "win_rate": score(played, entrant.label),
                     "games": len(played)})
        print(f"{entrant.label:>10}  {rows[-1]['win_rate']:8.1%}  {len(played):5}")
    save_results(f"weights_{feature}", rows)


if __name__ == "__main__":
    main(sys.argv[1])
