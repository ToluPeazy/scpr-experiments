"""Figures of the enrichment paper. Usage: python make_figures.py [--out FOLDER]

Reads optimum.jsonl. reduction.pdf shows the terms left after each step, selected.pdf the terms of the stored optimal sets.
"""

from __future__ import annotations

from make_tables import LISTS, RESULTS, rows
from matplotlib.ticker import FixedLocator, NullLocator

from scpr import go, plots

# Terms named in the figure: how the name is broken, where the text goes from the point (in points), and its alignment
NAMED = {
    "lung": {"positive regulation of DNA-templated transcription": ("positive regulation of\nDNA-templated transcription", (0, 17), "center"),
             "actin filament organization": ("actin filament\norganization", (9, -10), "left")},
    "cervical": {"DNA replication": ("DNA replication", (6, -13), "right"),
                 "regulation of transcription by RNA polymerase II": ("regulation of transcription\nby RNA polymerase II", (28, 15), "right")},
    "colitis": {"phosphate-containing compound metabolic process": ("phosphate-containing compound\nmetabolic process", (28, 17), "right"),
                "endocytosis": ("endocytosis", (4, -13), "center")},
    "kidney": {"brain development": ("brain development", (9, 7), "left"), "sex differentiation": ("sex differentiation", (9, 0), "left"),
               "glycolysis": ("glycolysis", (9, -3), "left")}}


def best() -> dict[str, dict]:
    return {r["list"]: r for r in rows("optimum.jsonl") if r["charge"] == 0}


def reduction():
    plots.style()
    fig, ax = plots.plt.subplots(figsize=(5.28, 2.1), layout="constrained")
    steps = [("terms", "Before", "o", "white"), ("after_rules", "After Rules 1 and 2", "s", plots.BLUE), ("after_bound", "After the greedy bound", "D", plots.ORANGE)]
    for y, (key, _) in enumerate(LISTS.items()):
        r = best()[key]
        ax.plot([r["after_bound"], r["terms"]], [y, y], color=plots.PALE, lw=2, zorder=0)
        for field, label, marker, fill in steps:
            ax.plot(r[field], y, marker, ms=6, mfc=fill, mec="black", mew=.7, label=label if y == 0 else None)
    ax.set(xlim=(0, 1950), ylim=(3.5, -.5), xlabel="Terms in the instance", xticks=range(0, 1801, 300))
    ax.set_yticks(range(4), LISTS.values())
    ax.tick_params(axis="y", length=0, labelsize=9)
    ax.grid(axis="x", color="#EEEEEE", lw=.6)
    ax.set_axisbelow(True)
    fig.legend(loc="outside upper center", ncols=3, handletextpad=.3)
    return fig


def selected_terms() -> dict[str, list[tuple[str, int, int]]]:
    """For each list, the terms of the stored optimal set: name, listed genes and other genes that the term annotates."""
    graph = go.read_obo(go.GRAPH)
    full = go.propagate(go.update_ids(go.go_terms(), graph)[0], graph)
    out = {}
    for key, genes in go.gene_lists().items():
        inst, used = go.build(set(genes), full)
        pair = dict(zip(used, inst.pairs))
        out[key] = [(full[t][0], len(pair[t].covers), len(pair[t].reasons)) for t in best()[key]["go_ids"]]
    return out


def selected():
    plots.style()
    fig, axes = plots.plt.subplots(2, 2, figsize=(5.28, 4.6), sharex=True, sharey=True, layout="constrained")
    for ax, (key, terms) in zip(axes.ravel(), selected_terms().items()):
        ax.set_yscale("symlog", linthresh=1, linscale=.5)
        single = sum(listed == 1 for _, listed, _ in terms)
        for x in sorted({listed for _, listed, _ in terms}):
            column = sorted((t for t in terms if t[1] == x), key=lambda t: t[2])
            offsets = plots.spread(len(column), min(.34, .06 * len(column)))
            ax.plot(x + offsets, [t[2] for t in column], "o", ms=3.2, mfc=plots.ORANGE if x == 1 else plots.BLUE, mec="white", mew=.3, clip_on=False)
            for (name, _, other), shift in zip(column, offsets):
                if name in NAMED[key]:
                    text, move, align = NAMED[key][name]
                    ax.annotate(text, (x + shift, other), xytext=move, textcoords="offset points", fontsize=7, va="center", ha=align,
                                arrowprops={"arrowstyle": "-", "lw": .5, "color": plots.GREY, "shrinkA": 1, "shrinkB": 2})
        ax.text(2.7, .9, f"{single} of {len(terms)} terms\nannotate one listed gene", color="#8A4B00", fontsize=8, va="center")
        ax.set_title(LISTS[key])
        ax.set(xlim=(.4, 13.6), ylim=(-.25, 25000))
        ax.xaxis.set_major_locator(FixedLocator(range(1, 14, 2)))
        ax.yaxis.set_major_locator(FixedLocator([0, 1, 10, 100, 1000]))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_yticklabels(["0", "1", "10", "100", "1k"])
    fig.supxlabel("Listed genes that the term annotates", fontsize=9)
    fig.supylabel("Other genes that the term annotates", fontsize=9)
    return fig


if __name__ == "__main__":
    for name, draw in (("reduction.pdf", reduction), ("selected.pdf", selected)):
        plots.save(draw(), RESULTS / name)
        print("wrote", RESULTS / name)
