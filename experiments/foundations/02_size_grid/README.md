# The size grid: exact solvers with and without the reduction

**Used in:** Foundations, Stage 2 (Table 3, Figure 2)  
**Status:** Final

How many instances of the thesis size grid can three exact solvers settle in 60 seconds, and how many more after the reduction? The instances have up to several thousand elements, reasons and pairs.

## What you need

- This repository, installed as the main README says.
- `{ARCHIVE_ZIP}`: `SCPR_Supplementary_Materials.zip` from https://doi.org/10.5281/zenodo.15326494
- `data/foundations/published_grid.json`: the names of the 113 instances that the first version of the paper used
- Time: about 8 hours on 4 processors; 1,932 runs of at most 60 seconds
- Machine behind the stored results: Intel Core Ultra 9 285H, Linux virtual machine on Windows with 4 processors and 8 GB of memory

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Pack the archived instances into bit matrices**

```
python pack_grid.py {ARCHIVE_ZIP} new/grid
```

Prints 333 instances, 11 without a solution. The packed files stay out of the repository.

**2. Run each solver on each instance, whole and reduced**

```
python run_grid.py new/grid --out new
```

Makes [`runs.csv`](results/runs.csv).

Safe to stop and start again: finished runs are skipped.

**3. Repeat, one at a time, the runs that were killed for lack of memory**

```
python run_grid.py new/grid --repeat-killed --out new
```

Makes [`repeats.csv`](results/repeats.csv).

**4. Make the table**

```
python make_table.py --out new
```

Makes [`table.tex`](results/table.tex).

**5. Draw which instances the integer program solves (Figure 2)**

```
python make_figure.py --out new
```

Makes [`figure.pdf`](results/figure.pdf).

Needs matplotlib. Draws from runs.csv and repeats.csv.

All steps in one go, from the top folder: `python reproduce.py run foundations/02_size_grid --set ARCHIVE_ZIP=...`, then `python reproduce.py compare foundations/02_size_grid`.

## What you should see

- 333 archived instances. In 11 of them some element lies in no covering set, so they have no solution and are not run.
- Solved out of 322, without and with the reduction: integer program 185 and 209, SAT 278 and 284, partial MaxSAT 293 and 300.
- Solved out of the 113 instances of the first version: 69 and 77, 105 and 105, 110 and 111.
- No two solvers prove different optima, and every answer is a cover.

## Quick check

`python reproduce.py check foundations/02_size_grid` tests the stored runs for contradictions and makes the table again. A few seconds; it solves nothing, because the instances are too large for this repository.

## Limits

- Counts at a time limit depend on the machine. A faster one solves more.
- In the main pass 25 runs were killed for lack of memory while several ran at once. repeats.csv holds their repeats, one at a time, and those of 7 runs that were under way when the computer paused. All 32 timed out.

## Files

[`check.py`](check.py), [`make_figure.py`](make_figure.py), [`make_table.py`](make_table.py), [`pack_grid.py`](pack_grid.py), [`run_grid.py`](run_grid.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
