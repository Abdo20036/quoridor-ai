"""Draws the report's charts from the saved experiment results.

    python -m experiments.charts
"""

from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from quoridor.ai.evaluation import DEFAULT_WEIGHTS

from .arena import RESULTS, load_results

BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
INK, INK_LIGHT, GRID = "#191919", "#666666", "#e4e4e4"

MATCHES = ("medium-easy", "hard-easy", "hard-medium", "hard-random")
WEIGHT_TITLES = {"walls": "Walls weight", "mobility": "Mobility weight", "race": "Race weight"}

plt.rcParams.update({
    "font.family": ["Calibri", "DejaVu Sans"], "font.size": 11, "text.color": INK,
    "axes.edgecolor": INK_LIGHT, "axes.labelcolor": INK_LIGHT, "axes.spines.top": False,
    "axes.spines.right": False, "axes.axisbelow": True, "xtick.color": INK_LIGHT,
    "ytick.color": INK_LIGHT, "grid.color": GRID, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def save(figure, name: str) -> None:
    figure.savefig(RESULTS / f"{name}.png")
    plt.close(figure)


def win_rates() -> None:
    """One bar for each match-up, with the project's two targets marked."""
    matches = [load_results(f"match_{name}") for name in MATCHES]
    targets = {"hard-random": 90, "hard-easy": 70}
    figure, axes = plt.subplots(figsize=(6.3, 2.3))
    for i, (name, match) in enumerate(zip(MATCHES, matches)):
        rate = 100 * (match["wins"] + match["draws"] / 2) / match["games"]
        axes.barh(i, rate, height=0.5, color=BLUE)
        axes.text(rate + 1.5, i, f"{rate:.0f}%", va="center", color=INK, fontweight="bold")
        if name in targets:
            axes.plot([targets[name]] * 2, [i - 0.36, i + 0.36], color=INK, linewidth=1.5,
                      linestyle=(0, (3, 2)))
            axes.text(targets[name], i + 0.39, f"target {targets[name]}%", ha="center", va="top",
                      fontsize=8.5, color=INK_LIGHT)
    axes.set_yticks(range(len(matches)), [f"{m['stronger']} vs {m['weaker']}" for m in matches],
                    color=INK)
    axes.set_xlim(0, 109)
    axes.set_xticks(range(0, 101, 25), [f"{x}%" for x in range(0, 101, 25)])
    axes.set_ylim(len(matches) - 0.3, -0.5)
    axes.set_xlabel("Games won by the first-named player")
    axes.grid(axis="x")
    axes.tick_params(length=0)
    save(figure, "chart_win_rates")


def pruning() -> None:
    """Positions searched against depth, on a log scale."""
    summary = load_results("pruning")["summary"]
    figure, axes = plt.subplots(figsize=(6.3, 2.7))
    for method, label, colour, marker in (
            ("minimax", "Minimax", ORANGE, "o"),
            ("alpha_beta", "Alpha-beta", GREEN, "s"),
            ("alpha_beta_ordered", "Alpha-beta with move ordering", BLUE, "D")):
        rows = [row for row in summary if row["method"] == method]
        depths, nodes = [row["depth"] for row in rows], [row["nodes"] for row in rows]
        axes.plot(depths, nodes, color=colour, linewidth=2, marker=marker, markersize=6)
        axes.text(depths[-1] + 0.08, nodes[-1], f"{label}: {nodes[-1]:,.0f}", va="center",
                  fontsize=10)
    axes.set_yscale("log")
    axes.set_xticks(depths)
    axes.set_xlim(0.9, 5.6)
    axes.set_yticks([10, 100, 1_000, 10_000, 100_000], ["10", "100", "1,000", "10,000", "100,000"])
    axes.set_xlabel("Search depth (moves ahead)", loc="left")
    axes.set_ylabel("Positions searched")
    axes.grid(axis="y")
    axes.minorticks_off()
    axes.tick_params(length=0)
    save(figure, "chart_pruning")


def depth_reached() -> None:
    """How often the Hard AI completed each depth, without the decided positions."""
    depths = Counter(undecided_depths())
    total = sum(depths.values())
    figure, axes = plt.subplots(figsize=(6.3, 2.2))
    lowest, highest = min(depths), max(depths)
    for depth in range(lowest, highest + 1):
        share = 100 * depths[depth] / total
        axes.bar(depth, share, width=0.6, color=BLUE)
        if share >= 1:
            axes.text(depth, share + 1, f"{share:.0f}%", ha="center", fontsize=9.5)
    axes.set_xticks(range(lowest, highest + 1))
    axes.set_yticks([])
    axes.spines["left"].set_visible(False)
    axes.set_xlabel("Last depth completed within the time limit")
    axes.set_ylabel("Share of moves")
    axes.tick_params(length=0)
    save(figure, "chart_depth")


def undecided_depths() -> list:
    """Depths from all Hard games, except searches that stopped early on a certain result."""
    return [depth for name in ("hard-easy", "hard-medium", "hard-random")
            for depth, _, _, value in load_results(f"match_{name}")["searches"]
            if abs(value) < 5_000]


def weights() -> None:
    """Win rate of each value tried for each weight. The chosen value is filled in."""
    figure, panels = plt.subplots(1, 3, figsize=(6.8, 2.2), sharey=True)
    for axes, (name, title) in zip(panels, WEIGHT_TITLES.items()):
        rows = load_results(f"weights_{name}")
        rates = [100 * row["win_rate"] for row in rows]
        axes.axhline(50, color=INK_LIGHT, linewidth=1, linestyle=(0, (6, 4)))
        axes.plot(range(len(rows)), rates, color=BLUE, linewidth=2)
        for i, (row, rate) in enumerate(zip(rows, rates)):
            chosen = row["value"] == getattr(DEFAULT_WEIGHTS, name)
            axes.plot(i, rate, marker="o", markersize=8, markeredgewidth=2, color=BLUE,
                      markerfacecolor=BLUE if chosen else "white")
            if chosen:
                axes.text(i, rate + 3.5, f"{rate:.0f}%", ha="center", fontweight="bold",
                          fontsize=10)
        axes.set_xticks(range(len(rows)), [f"{row['value']:g}" for row in rows])
        axes.set_title(title, fontsize=11, color=INK)
        axes.set_ylim(18, 72)
        axes.set_yticks([20, 30, 40, 50, 60, 70], ["20%", "30%", "40%", "50%", "60%", "70%"])
        axes.grid(axis="y")
        axes.tick_params(length=0)
    panels[0].set_ylabel("Games won")
    save(figure, "chart_weights")


if __name__ == "__main__":
    win_rates()
    pruning()
    depth_reached()
    weights()
