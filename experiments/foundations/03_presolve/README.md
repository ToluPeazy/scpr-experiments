# The reduction against the presolve of a modern solver

**Used in:** Foundations, Stage 3 (Table 4, Figure 3)  
**Status:** Final

HiGHS simplifies every model before it solves it. Do Rules 1 and 2 still save time on top of that?

## What you need

- This repository, installed as the main README says.
- `no files`: the instances are generated from fixed seeds
- Time: about 3.5 hours; 720 runs, one at a time
- Machine behind the stored results: Intel Core Ultra 9 285H, Linux virtual machine on Windows with 4 processors and 8 GB of memory

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Generate 60 instances and solve each under four conditions with three solver seeds**

```
python run_presolve.py --out new
```

Makes [`runs.csv`](results/runs.csv).

**2. Print the summary quoted in the paper**

```
python run_presolve.py --summary --out new
```

**3. Draw the speed-up on each instance (Figure 3)**

```
python make_figure.py --out new
```

Makes [`figure.pdf`](results/figure.pdf).

Needs matplotlib. Draws from runs.csv.

All steps in one go, from the top folder: `python reproduce.py run foundations/03_presolve`, then `python reproduce.py compare foundations/03_presolve`.

## What you should see

- 720 runs on 60 instances, all solved to a proved optimum, and never two different optima for one instance.
- Rule 2 saves time in 180 of 180 comparisons, by a factor of 2.62 in the geometric mean (1.02 to 28.3).
- Rule 1 alone changes nothing here: factor 0.99. Both rules together: 2.62.

## Quick check

`python reproduce.py check foundations/03_presolve` makes four of the 720 runs again and tests the stored file. A few seconds.

## Limits

- The instances are generated so that Rule 2 has dominated pairs to remove. They say nothing about how common such pairs are in practice.
- One solver, HiGHS, on one thread.
- first_version.py is the script of the first version of the paper, kept for the record. Its instance generator is the same.

## Files

[`check.py`](check.py), [`first_version.py`](first_version.py), [`make_figure.py`](make_figure.py), [`run_presolve.py`](run_presolve.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
