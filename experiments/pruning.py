"""Positions searched per move with and without alpha-beta, at the same depth.

    python -m experiments.pruning

The test positions come from Medium against Medium games that start from random
openings, stopped at different points between move 4 and move 41.
"""

from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from time import perf_counter

from quoridor.ai.players import MinimaxPlayer
from quoridor.ai.search import AlphaBeta, Minimax

from .arena import OPENING_PLIES, physical_cores, random_opening, save_results

POSITIONS = 30
MAX_DEPTH = 4


def test_position(index: int):
    """Play a short game from a random opening and return the position reached."""
    target_ply = 4 + index * 37 // (POSITIONS - 1)
    seed = index
    while True:
        state, _ = random_opening(OPENING_PLIES, seed)
        player = MinimaxPlayer(seed=seed)
        for _ in range(target_ply - OPENING_PLIES):
            if state.winner is not None:
                break
            state = state.after(player.choose_move(state))
        if state.winner is None:
            return state
        seed += POSITIONS          # that game ended too early, so try another one


def measure(index: int) -> list:
    """Search one position with the three methods, at every depth."""
    state = test_position(index)
    rows = []
    for depth in range(1, MAX_DEPTH + 1):
        values = set()
        for method, search in (
                ("minimax", Minimax(state.turn)),
                ("alpha_beta", AlphaBeta(state.turn, ordering=False)),
                ("alpha_beta_ordered", AlphaBeta(state.turn, ordering=True))):
            start = perf_counter()
            values.add(search.best_move(state, depth)[1])
            rows.append({"position": index, "depth": depth, "method": method,
                         "nodes": search.nodes, "seconds": perf_counter() - start})
        assert len(values) == 1, "all three methods must agree on the value"
    return rows


def main() -> None:
    with ProcessPoolExecutor(max_workers=physical_cores()) as pool:
        rows = [row for result in pool.map(measure, range(POSITIONS)) for row in result]
    summary = []
    print("depth  method                 nodes    seconds")
    for depth in range(1, MAX_DEPTH + 1):
        for method in ("minimax", "alpha_beta", "alpha_beta_ordered"):
            chosen = [r for r in rows if r["depth"] == depth and r["method"] == method]
            summary.append({"depth": depth, "method": method, "positions": len(chosen),
                            "nodes": mean(r["nodes"] for r in chosen),
                            "seconds": mean(r["seconds"] for r in chosen)})
            print(f"{depth:5}  {method:18} {summary[-1]['nodes']:9.0f} {summary[-1]['seconds']:10.4f}")
    save_results("pruning", {"summary": summary, "rows": rows})


if __name__ == "__main__":
    main()
