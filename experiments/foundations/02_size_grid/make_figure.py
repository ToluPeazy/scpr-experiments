"""Which grid instances the integer program solves in 60 seconds, by size. Usage: python make_figure.py [--out FOLDER]"""

from __future__ import annotations

from make_table import RESULTS, load
from matplotlib.patches import Patch

from scpr import plots

SOLVER = "Integer program"
SIZES = {"U": [10, 50, 100, 500, 1000, 5000, 10000], "R": [5, 10, 50, 100, 500, 1000, 5000],
         "E": [10, 50, 100, 500, 1000, 5000, 10000, 20000]}
STATES = {"both": (plots.BLUE, "Solved with and\nwithout the reduction"), "only with": (plots.ORANGE, "Solved only with\nthe reduction"),
          "neither": (plots.PALE, "Not solved in 60 s"), "only without": ("black", "Solved only without")}


def states() -> dict[tuple[int, int, int], str]:
    solved: dict = {}
    for r in load():
        if r["solver"] == SOLVER:
            solved.setdefault((int(r["U"]), int(r["R"]), int(r["E"])), {})[r["reduced"]] = r["status"] == "solved"
    return {k: "both" if v["True"] and v["False"] else "only with" if v["True"] else "only without" if v["False"] else "neither"
            for k, v in solved.items()}


def short(n: int) -> str:
    return f"{n // 1000}k" if n >= 1000 else str(n)


def draw():
    plots.style()
    cells = states()
    fig, axes = plots.plt.subplots(2, 4, figsize=(6.14, 3.75), sharey=True, layout="constrained")
    flat = axes.ravel()
    for ax, u in zip(flat, SIZES["U"]):
        for y, r in enumerate(SIZES["R"]):
            for x, e in enumerate(SIZES["E"]):
                if (u, r, e) in cells:
                    state = cells[u, r, e]
                    ax.add_patch(plots.plt.Rectangle((x - .46, y - .46), .92, .92, color=STATES[state][0], lw=0))
                    if state == "only with":
                        ax.plot(x, y, "o", ms=2.6, color="black")
        ax.set(xlim=(-.6, 7.6), ylim=(-.6, 6.6), title=f"|U| = {short(u)}")
        ax.set_xticks(range(8), [short(e) for e in SIZES["E"]], rotation=90)
        ax.set_yticks(range(7), [short(r) for r in SIZES["R"]])
        ax.tick_params(length=2)
    for ax in flat[:3]:
        ax.tick_params(labelbottom=False)
    flat[7].axis("off")
    used = [s for s in STATES if s in cells.values()]
    flat[7].legend([Patch(color=STATES[s][0]) for s in used], [STATES[s][1] for s in used], loc="center left", bbox_to_anchor=(-.1, .5),
                   handlelength=1, handleheight=1, labelspacing=1)
    fig.supxlabel("Number of pairs |E|", fontsize=9)
    fig.supylabel("Number of reasons |R|", fontsize=9)
    return fig


if __name__ == "__main__":
    plots.save(draw(), RESULTS / "figure.pdf")
    print("wrote", RESULTS / "figure.pdf")
