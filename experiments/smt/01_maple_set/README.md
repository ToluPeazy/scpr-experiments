# The Maple set: instances from CDCAC in Maple

**Used in:** SMT, Data; Foundations, Stage 4  
**Status:** Final

Which SCPR instances did the Maple implementation of CDCAC produce, how many are distinct, and are the answers that the thesis saved for them correct?

## What you need

- This repository, installed as the main README says.
- `{ARCHIVE}`: the unpacked folder `SCPR_Supplementary_Materials` of https://doi.org/10.5281/zenodo.15326494
- `data/smt/benchmarks.csv`: the 16 files of the 2024 SMT-LIB release that were tried, and the family of each
- `data/smt/maple_set.jsonl`: the 2,922 distinct instances, made by step 1
- Time: about 5 minutes
- Machine behind the stored results: any; nothing is timed

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Collect the archived instances and keep one copy of each**

```
python prepare.py {ARCHIVE} --out new
```

Makes [`maple_set.jsonl`](../../../data/smt/maple_set.jsonl).

**2. Test the saved answers of the eight solvers**

```
python recheck.py {ARCHIVE} --out new
```

Makes [`checked.json`](results/checked.json), [`checked.tex`](results/checked.tex).

All steps in one go, from the top folder: `python reproduce.py run smt/01_maple_set --set ARCHIVE=...`, then `python reproduce.py compare smt/01_maple_set`.

## What you should see

- 10,855 instances from 12 benchmark files. 2,922 are distinct within their file, counting equal U, R and E once.
- Rules 1 and 2 settle 2,748 of the 2,922.
- The saved answers of the integer program and SAT are optimal. checked.tex gives the share for the other solvers.

## Quick check

`python reproduce.py check smt/01_maple_set` counts the stored instances and reduces each one. A second.

## Limits

- The steps start from the archived instances. Recording them again needs the Maple package `SMTSolvers`, which is not public.
- One benchmark file for each family. How these 16 were chosen is not recorded. Four gave no instances: Pine, hycomp, Sturm-MBO and ezsmt.
- Distinct means that U, R and E are not all equal. Another definition gives another count.

## Files

[`check.py`](check.py), [`prepare.py`](prepare.py), [`recheck.py`](recheck.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
