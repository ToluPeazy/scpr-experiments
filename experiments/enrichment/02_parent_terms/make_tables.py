"""Tables of the enrichment paper. Usage: python make_tables.py [--out FOLDER]

Reads optimum.jsonl and, if it is there, charges.jsonl. Writes the .tex files beside them.
"""

from __future__ import annotations

import json

from scpr import go
from scpr.experiment import out_folder

RESULTS = out_folder(__file__)
LISTS = {"lung": "Lung", "cervical": "Cervical", "colitis": "Colitis", "kidney": "Renal"}


def n(x: int) -> str:
    return f"{x:,}".replace(",", "{,}")


def rows(name: str) -> list[dict]:
    path = RESULTS / name
    return [json.loads(ln) for ln in path.read_text().splitlines()] if path.exists() else []


def table(name: str, spec: str, lines: list[str]) -> None:
    (RESULTS / name).write_text("\n".join([rf"\begin{{tabular}}{{{spec}}}", r"\toprule", *lines, r"\bottomrule",
                                           r"\end{tabular}", ""]))


def main() -> None:
    best = {r["list"]: r for r in rows("optimum.jsonl") if r["charge"] == 0}
    listed = {k: len(v) for k, v in go.gene_lists().items()}
    head = " & " + " & ".join(LISTS.values()) + r" \\"

    def line(label, value):
        return label + " & " + " & ".join(n(value(best[k], k)) for k in LISTS) + r" \\"
    table("instances.tex", "lrrrr", [
        head, r"\midrule",
        line("Genes in the published list", lambda r, k: listed[k]),
        line("Listed genes with an annotation", lambda r, k: r["listed"]),
        line("Other genes", lambda r, k: r["other_genes"]),
        line("Terms that annotate a listed gene", lambda r, k: r["terms"]), r"\midrule",
        line("Terms after Rules 1 and 2", lambda r, k: r["after_rules"]),
        line("Terms after the bound", lambda r, k: r["after_bound"]),
        line("Groups of other genes after merging", lambda r, k: r["groups"])])
    table("optima.tex", "lrrrr", [
        r"List & Greedy, other genes & Optimum, other genes & Terms & Terms for one gene \\", r"\midrule",
        *(" & ".join([LISTS[k], n(best[k]["greedy_other_genes"]),
                      n(best[k]["optimum_other_genes"]) + (r"$^{*}$" if best[k]["status"] == "optimal" else ""),
                      str(best[k]["chosen_terms"]), str(best[k]["single_gene_terms"])]) + r" \\" for k in LISTS)])

    graph = go.read_obo(go.GRAPH)
    full = go.propagate(go.update_ids(go.go_terms(), graph)[0], graph)
    genes = go.gene_lists()
    lines = [r"List & GO term & Listed & Other \\"]
    for k, label in LISTS.items():
        inst, used = go.build(set(genes[k]), full)
        pair = dict(zip(used, inst.pairs))
        big = sorted((t for t in best[k]["go_ids"] if len(pair[t].covers) >= 4),
                     key=lambda t: (-len(pair[t].covers), -len(pair[t].reasons)))
        lines.append(r"\midrule")
        lines += [" & ".join([label if i == 0 else "", full[t][0], str(len(pair[t].covers)), n(len(pair[t].reasons))]) + r" \\"
                  for i, t in enumerate(big)]
    table("terms.tex", r"lp{0.6\linewidth}rr", lines)

    charged = {(r["list"], r["charge"]): r for r in rows("charges.jsonl")}
    if charged:
        charged |= {(k, 0): r for k, r in best.items()}
        lines = ["Charge & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{{v}}}" for v in LISTS.values()) + r" \\",
                 " & " + " & ".join(["Terms & Other"] * 4) + r" \\", r"\midrule"]
        for c in sorted({c for _, c in charged}):
            cells = []
            for k in LISTS:
                r = charged[k, c]
                cells += [str(r["chosen_terms"]), n(r["optimum_other_genes"]) + (r"$^{*}$" if r["status"] == "optimal" else "")]
            lines.append(f"{c} & " + " & ".join(cells) + r" \\")
        table("charges.tex", "rrrrrrrrr", lines)
    print("wrote", ", ".join(sorted(p.name for p in RESULTS.glob("*.tex"))))


if __name__ == "__main__":
    main()
