# Four solvers on larger generated instances

**Used in:** SMT, solver comparison  
**Status:** Times provisional: shared cloud machine. To be run again on one named machine

The CDCAC instances are small. On larger instances, does the reduction still help, and does it help an SMT solver as much as an integer programming solver?

## What you need

- This repository, installed as the main README says.
- `no files`: the instances are generated from fixed seeds
- Time: about 40 minutes
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Generate the instances and solve each one, whole and reduced**

```
python run_scaling.py --reps 5 --limit 60 --out new
```

Makes [`scaling.jsonl`](results/scaling.jsonl).

Safe to stop and start again: finished instances are skipped.

**2. Make the table**

```
python make_table.py --out new
```

Makes [`scaling.tex`](results/scaling.tex).

All steps in one go, from the top folder: `python reproduce.py run smt/04_generated`, then `python reproduce.py compare smt/04_generated`.

## What you should see

- No two solvers prove different optima.
- The reduction helps HiGHS and does little for Yices and Z3, which are faster than HiGHS here even without it.

## Quick check

`python reproduce.py check smt/04_generated` generates and solves the five smallest instances again and makes the table again. A few seconds.

## Limits

- These instances are generated with a planted cover and a fixed share of dominated pairs. They are not CDCAC data.
- Five instances for each size, and a limit of 60 seconds for each run.

## Files

[`check.py`](check.py), [`make_table.py`](make_table.py), [`run_scaling.py`](run_scaling.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
