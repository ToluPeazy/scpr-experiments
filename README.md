# SCPR experiments

An instance of the Set Covering Problem with Reasons (SCPR) has a universe U, a set of reasons R, and pairs (A_i, R_i). Choosing every reason in R_i covers the elements in A_i. The task is to cover U with as few reasons as possible. The problem is equivalent to Red-Blue Set Cover (Carr, Doddi, Konjevod and Marathe, 2000).

This repository holds the data reduction, the solvers, the data and every experiment behind three papers: the foundations of the SCPR, its use in SMT solving, and its use in functional enrichment analysis. It does not hold the papers.

## Install

Python 3.11 or later, on Windows, macOS or Linux.

```
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate elsewhere
pip install -e ".[dev]"
```

`requirements.lock` lists the versions behind the stored results.

## Reproduce

```
python reproduce.py list                      # all experiments, with the paper and table each belongs to
python reproduce.py check                     # test the stored results; about two minutes
python reproduce.py show foundations/02       # the steps of one experiment
python reproduce.py run foundations/03        # do them all
python reproduce.py compare foundations/03    # your results against the stored ones
```

Start with [experiments/README.md](experiments/README.md). Each experiment has a page with its question, numbered steps, the result to expect and its limits. Steps that need a download say where it comes from. A rerun writes to `new/` and leaves the stored results alone; `new/log.txt` records each command, its date, duration and commit.

## Use the solvers

```
scpr reduce data/enrichment/direct_terms/colitis.txt
scpr solve data/enrichment/direct_terms/colitis.txt --solver compact_ip --reduce
```

```python
from scpr import Instance, run

if __name__ == "__main__":          # needed in scripts: each solver runs in its own process
    inst = Instance.build([({1}, {1}), ({2}, {1, 2}), ({2}, {3, 4})])
    print(run(inst, "compact_ip", reduce=True).selected)      # (1, 2)
```

## Contents

| Path | Contents |
|---|---|
| `experiments/foundations/` | Small instances, size grid, reduction against presolve, instances from CDCAC |
| `experiments/enrichment/` | Four published gene lists with GO annotations |
| `experiments/smt/` | Covering problems from CDCAC in Maple and cvc5, and four solvers on them |
| `src/scpr/` | Instance, reduction, solvers, test of covers, runner |
| `data/` | Instances and source files, with their [sources and terms](data/README.md) |
| `tests/` | The code against enumeration, and the rule for experiments |

[CONTRIBUTING.md](CONTRIBUTING.md) says how to add an experiment.

## Authorship and use of AI

The formalisation of the SCPR, the solver formulations, the generalised data reduction and the original code and instances come from Abiola Tolulope Babatunde's PhD research at Coventry University and the paper drafts that followed from it. The original code and data are on [Zenodo](https://doi.org/10.5281/zenodo.15326494). This repository updates and extends them.

At the author's direction, Claude (Anthropic) was used to look for gaps in that work, to update and extend the code accordingly, and to write the added experiments and these pages.

## Licence

Code: [Apache License 2.0](LICENSE). Data: CC BY 4.0 for the instances of this project; material from other sources keeps its own terms, listed in [data/README.md](data/README.md).
