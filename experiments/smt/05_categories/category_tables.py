"""LaTeX tables and a CSV that compare the solvers family by family. Run by_category.py first (all three modes)."""

from __future__ import annotations

import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from by_category import ROOT, maple

from scpr.experiment import out_folder

HERE = Path(__file__).resolve().parent
RES = OUT = out_folder(__file__)
SIZES = HERE.parent / "02_cvc5_set" / "results"
SUITE = {"meti-tarski": 7006, "hycomp": 2752, "LassoRanker": 821, "20161105-Sturm-MBO": 405, "20200911-Pine": 245,
         "20220314-Uncu": 225, "zankl": 166, "20180501-Economics-Mulligan": 135, "20211101-Geogebra": 112,
         "20170501-Heizmann-UltimateInvariantSynthesis": 69, "2019-ezsmt": 63, "UltimateAutomizer": 61, "kissing": 45,
         "hong": 20, "20240407-pPDA-Chiari-Pontiggia-Winkler": 20, "20161105-Sturm-MGC": 9}
GROUPS = [("Program and system verification", ["20170501-Heizmann-UltimateInvariantSynthesis", "UltimateAutomizer",
                                               "20200911-Pine", "hycomp"]),
          ("Termination", ["LassoRanker", "zankl", "20240407-pPDA-Chiari-Pontiggia-Winkler"]),
          ("Proving inequalities", ["meti-tarski", "20220314-Uncu", "20211101-Geogebra", "20180501-Economics-Mulligan"]),
          ("Dynamical systems", ["20161105-Sturm-MBO", "20161105-Sturm-MGC"]),
          ("Constraint solving", ["2019-ezsmt"]),
          ("Crafted problems", ["kissing", "hong"])]
SHORT = {"20170501-Heizmann-UltimateInvariantSynthesis": "Heizmann", "20240407-pPDA-Chiari-Pontiggia-Winkler": "pPDA",
         "20180501-Economics-Mulligan": "Economics-Mulligan", "20211101-Geogebra": "Geogebra", "20220314-Uncu": "Uncu",
         "20200911-Pine": "Pine", "20161105-Sturm-MBO": "Sturm-MBO", "20161105-Sturm-MGC": "Sturm-MGC",
         "2019-ezsmt": "ezsmt"}
ORDER = [f for _, fs in GROUPS for f in fs]
ENGINES = [("highs", "HiGHS"), ("cvc5", "cvc5"), ("yices2", "Yices 2"), ("z3", "Z3")]


def n(x) -> str:
    return f"{x:,}".replace(",", "{,}")


def us(seconds: float, count: int) -> str:
    """Mean time per instance in microseconds."""
    v = 1e6 * max(seconds, 0) / count
    return n(round(v)) if v >= 10 else f"{v:.1f}"


def short(f: str) -> str:
    return SHORT.get(f, f)


def shapes() -> dict[str, dict[str, dict]]:
    out: dict = {"maple": {}, "cvc5": {}}
    for f, xs in maple().items():
        out["maple"][f] = {"distinct": len(xs), "pairs": sum(len(i.pairs) for i in xs) / len(xs),
                           "reasons": sum(len(i.reasons) for i in xs) / len(xs)}
    tried, gave, got = Counter(), Counter(), defaultdict(list)
    for name in ("first", "extension"):
        folder = ROOT / "data" / "smt" / "cvc5_set" / name
        if not (folder / "files.jsonl").exists():
            continue
        for line in open(folder / "files.jsonl"):
            r = json.loads(line)
            tried[r["file"].split("/")[0]] += 1
            gave[r["file"].split("/")[0]] += r["problems"] > 0
        with gzip.open(folder / "instances.jsonl.gz", "rt") as fh:
            for line in fh:
                r = json.loads(line)
                got[r["file"].split("/")[0]].append((len(r["pairs"]), len({q for _, _, s in r["pairs"] for q in s}),
                                                     any(len(s) > 1 for _, _, s in r["pairs"])))
    for f in tried:
        xs = got[f]
        out["cvc5"][f] = {"tried": tried[f], "gave": gave[f], "distinct": len(xs),
                          **({"pairs": sum(x[0] for x in xs) / len(xs), "reasons": sum(x[1] for x in xs) / len(xs),
                              "composite": sum(x[2] for x in xs) / len(xs)} if xs else {})}
    return out


def rows(make) -> list[str]:
    out = []
    for title, fs in GROUPS:
        body = [r for r in (make(f) for f in fs) if r]
        if body:
            width = body[0].count("&") + 1
            out += [r"\addlinespace[3pt]"] if out else []
            out += [rf"\multicolumn{{{width}}}{{l}}{{\emph{{{title}}}}} \\", *body]
    return out


def table(name: str, spec: str, head: list[str], body: list[str], foot: list[str] = ()) -> None:
    lines = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", *head, r"\midrule", *body]
    lines += [r"\midrule", *foot] if foot else []
    (OUT / f"{name}.tex").write_text("\n".join([*lines, r"\bottomrule", r"\end{tabular}", ""]))


def main() -> None:
    shape = shapes()
    times = json.loads((RES / "by_category_time.json").read_text())["sets"]
    quality = json.loads((RES / "by_category_quality.json").read_text())
    stored = json.loads((RES / "by_category_archive.json").read_text())

    def data(f):
        m, c = shape["maple"].get(f), shape["cvc5"].get(f)
        sm, sc = times["maple"].get(f), times["cvc5"].get(f)
        a = [n(m["distinct"]), f"{m['pairs']:.1f}", f"{100 * sm['settled'] / m['distinct']:.0f}"] if m else ["--"] * 3
        b = ([f"{c['gave']}/{c['tried']}", n(c["distinct"])] +
             ([f"{c['pairs']:.1f}", f"{100 * sc['settled'] / c['distinct']:.0f}"] if c["distinct"] else ["--"] * 2))
        return " & ".join([short(f), n(SUITE[f]), *a, *b]) + r" \\"

    ms, cs = shape["maple"].values(), shape["cvc5"].values()
    md, cd = sum(x["distinct"] for x in ms), sum(x["distinct"] for x in cs)
    foot = " & ".join(["All", n(sum(SUITE.values())), n(md), f"{sum(x['pairs'] * x['distinct'] for x in ms) / md:.1f}",
                       f"{100 * sum(x['settled'] for x in times['maple'].values()) / md:.0f}",
                       f"{sum(x['gave'] for x in cs)}/{sum(x['tried'] for x in cs)}", n(cd),
                       f"{sum(x['pairs'] * x['distinct'] for x in cs if x['distinct']) / cd:.1f}",
                       f"{100 * sum(x['settled'] for x in times['cvc5'].values()) / cd:.0f}"]) + r" \\"
    table("category_data", "lrrrrrrrr",
          [r" & & \multicolumn{3}{c}{Maple set} & \multicolumn{4}{c}{cvc5 set} \\",
           r"\cmidrule(lr){3-5}\cmidrule(lr){6-9}",
           r"Family & Files & Distinct & Pairs & Settled & Files & Distinct & Pairs & Settled \\"], rows(data), [foot])

    summary = {}
    for name in ("maple", "cvc5"):
        t = times[name]

        def line(f, t=t):
            if f not in t:
                return None
            x, c = t[f], t[f]["instances"]
            cells = []
            for k, _ in ENGINES:
                cells += [us(x["none"][k], c), us(x["both"][k] + x["reduction_s"], c)]
            return " & ".join([short(f), n(c), *cells]) + r" \\"

        c = sum(x["instances"] for x in t.values())
        total = {k: [sum(x["none"][k] for x in t.values()), sum(x["both"][k] + x["reduction_s"] for x in t.values())]
                 for k, _ in ENGINES}
        summary[name] = total
        table(f"category_time_{name}", "lr" + "rr" * len(ENGINES),
              [" & & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{{v}}}" for _, v in ENGINES) + r" \\",
               "".join(rf"\cmidrule(lr){{{3 + 2 * i}-{4 + 2 * i}}}" for i in range(len(ENGINES))),
               "Family & Instances & " + " & ".join(["whole & reduced"] * len(ENGINES)) + r" \\"], rows(line),
              [" & ".join(["All", n(c)] + [us(v, c) for k, _ in ENGINES for v in total[k]]) + r" \\"])

    heur = [("Greedy Algorithm", "Greedy"), ("MLSES_CC Algorithm", "MLSES-CC"), ("Genetic Algorithm", "GA"),
            ("Simulated Annealing", "SA"), ("Particle Swarm Optimisation", "PSO")]

    def pct(ok, all_):
        return "100" if ok == all_ else f"{min(100 * ok / all_, 99.9):.1f}"

    def right(f):
        q, s = quality["cvc5"].get(f), stored.get(f)
        a = [n(s["instances"])] + [pct(s["solvers"][k].get("optimal", 0), s["instances"]) for k, _ in heur] if s else ["--"] * 6
        b = [n(q["instances"])] + [pct(q[k].get("optimal", 0), q["instances"]) for k in ("greedy", "greedy_repaired")] if q else ["--"] * 3
        return " & ".join([short(f), *a, *b]) + r" \\" if s or q else None

    sa, qa = sum(s["instances"] for s in stored.values()), sum(q["instances"] for q in quality["cvc5"].values())
    foot = ["All", n(sa)] + [pct(sum(s["solvers"][k].get("optimal", 0) for s in stored.values()), sa) for k, _ in heur]
    foot += [n(qa)] + [pct(sum(q[k].get("optimal", 0) for q in quality["cvc5"].values()), qa) for k in ("greedy", "greedy_repaired")]
    table("category_quality", "lrrrrrrrrr",
          [r" & \multicolumn{6}{c}{Maple set, stored answers} & \multicolumn{3}{c}{cvc5 set} \\",
           r"\cmidrule(lr){2-7}\cmidrule(lr){8-10}",
           "Family & Instances & " + " & ".join(v for _, v in heur) + r" & Instances & Greedy & By pairs \\"],
          rows(right), [" & ".join(foot) + r" \\"])

    found = defaultdict(list)
    for name in ("sizes_first.csv", "sizes_extension.csv"):
        if (SIZES / name).exists():
            for r in csv.DictReader(open(SIZES / name)):
                found[r["file"].split("/")[0]].append([int(r[k]) for k in ("all", "own", "pruned", "optimum")])

    def reasons(f, label=None):
        xs = found.get(f) if label is None else [x for v in found.values() for x in v]
        if not xs:
            return None
        c = len(xs)
        cells = [f"{sum(x[k] for x in xs) / c:.{1 if k == 0 else 2}f}" for k in range(4)]
        cells += [f"{100 * sum(x[k] > x[3] for x in xs) / c:.1f}" for k in (1, 2)]
        return " & ".join([label or short(f), n(c), *cells]) + r" \\"

    table("category_reasons", "lrrrrrrr",
          [r" & & \multicolumn{4}{c}{Mean number of reasons} & \multicolumn{2}{c}{Above optimum (\%)} \\",
           r"\cmidrule(lr){3-6}\cmidrule(lr){7-8}",
           r"Family & Instances & given & cvc5 & pruned & optimum & cvc5 & pruned \\"],
          rows(reasons), [reasons("", "All")])

    with open(RES / "by_category.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow("set family instances settled solver seconds_whole seconds_reduced_with_reduction".split())
        for name in ("maple", "cvc5"):
            for f in ORDER:
                if f in times[name]:
                    x = times[name][f]
                    for k, _ in ENGINES:
                        w.writerow([name, f, x["instances"], x["settled"], k, f"{x['none'][k]:.6f}",
                                    f"{x['both'][k] + x['reduction_s']:.6f}"])
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
