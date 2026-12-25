"""Win rates between the levels, and the depth the Hard AI reaches.

    python -m experiments.tournament hard-medium
    python -m experiments.tournament hard-easy hard-random medium-easy

Each match-up is 50 games: 25 random openings of two moves for each player, played
twice with the sides swapped. The Hard AI gets its real limit of 2 seconds per move.
"""

import sys
from statistics import mean

from quoridor.ai.players import AlphaBetaPlayer, GreedyPlayer, MinimaxPlayer, RandomPlayer

from .arena import Entrant, alternating_games, run_games, save_results, score

ENTRANTS = {
    "random": Entrant("Random", RandomPlayer),
    "easy": Entrant("Easy", GreedyPlayer),
    "medium": Entrant("Medium", MinimaxPlayer),
    "hard": Entrant("Hard", AlphaBetaPlayer),
}
GAMES = 50
WORKERS = 4


def summarise(records, stronger: str, weaker: str) -> dict:
    """Collect the numbers the report needs from one match-up."""
    as_first = [r for r in records if r.first == stronger]
    as_second = [r for r in records if r.second == stronger]
    return {
        "stronger": stronger,
        "weaker": weaker,
        "games": len(records),
        "wins": sum(r.winner == stronger for r in records),
        "losses": sum(r.winner == weaker for r in records),
        "draws": sum(r.winner is None for r in records),
        "win_rate_moving_first": score(as_first, stronger),
        "win_rate_moving_second": score(as_second, stronger),
        "average_plies": mean(r.plies for r in records),
        "different_games": len({r.moves for r in records}),
        "slowest_move": max(r.slowest[stronger] for r in records),
        # Every search of the stronger player: (depth, nodes, seconds, value).
        "searches": [search for r in records for search in r.searches[stronger]],
        "moves": [[r.first, r.winner, r.moves] for r in records],
    }


def main(match_ups) -> None:
    for match_up in match_ups:
        stronger, weaker = (ENTRANTS[name] for name in match_up.split("-"))
        records = run_games(alternating_games(stronger, weaker, GAMES), WORKERS)
        result = summarise(records, stronger.label, weaker.label)
        save_results(f"match_{match_up}", result)
        print({key: value for key, value in result.items() if key not in ("searches", "moves")},
              flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
