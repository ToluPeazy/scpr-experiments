# Four solvers on the Maple set, with and without the reduction

**Used in:** SMT, solver comparison  
**Status:** Times provisional: shared cloud machine. To be run again on one named machine

How much time does the reduction save HiGHS, cvc5, Yices 2 and Z3 on the 2,922 distinct instances of the Maple set?

## What you need

- This repository, installed as the main README says.
- `data/smt/maple_set.jsonl`: made by 01_maple_set
- Time: about 5 minutes
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Time the four solvers under four conditions: no reduction, Rule 1, Rule 2, both**

```
python run_cdcac.py --repeats 5 --out new
```

Makes [`times.json`](results/times.json).

**2. Make the tables**

```
python make_tables.py --out new
```

Makes [`cdcac.tex`](results/cdcac.tex), [`domains.tex`](results/domains.tex).

All steps in one go, from the top folder: `python reproduce.py run smt/03_solver_times`, then `python reproduce.py compare smt/03_solver_times`.

## What you should see

- All four solvers agree on every optimum. The script stops if one does not.
- The reduction leaves 174 of the 2,922 instances to solve.
- Seconds without and with the reduction: HiGHS 3.42 and 0.46, cvc5 4.33 and 0.47, Yices 0.22 and 0.04, Z3 1.09 and 0.14. Expect other times but a similar order.

## Quick check

`python reproduce.py check smt/03_solver_times` lets each SMT solver prove the optimum of 200 instances again and makes the tables again. A few seconds.

## Limits

- The solvers work here as engines for the SCPR. Nothing measures whether a solver for QF_NRA gets faster when its conflicts are made smaller.
- A solver process answers 50 instances and is then started again. cvc5 slows down as one process answers more of them, so one long script would overstate its time.
- Nearly all of the gain comes from Rule 1.

## Files

[`check.py`](check.py), [`make_tables.py`](make_tables.py), [`run_cdcac.py`](run_cdcac.py). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
