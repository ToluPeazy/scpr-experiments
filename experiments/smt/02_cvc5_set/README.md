# The cvc5 set: instances recorded from cvc5

**Used in:** SMT, Data; Foundations, Stage 4  
**Status:** Final

The Maple set is small and comes from one file for each family. What do the covering problems look like that cvc5 meets inside its own CDCAC procedure, and how far is the choice of cvc5 from the optimum?

## What you need

- This repository, installed as the main README says.
- `{QF_NRA}`: the `QF_NRA` folder of the 2024 SMT-LIB release, https://doi.org/10.5281/zenodo.11061097
- `{CVC5}`: the program built in step 3, `cvc5/build-scpr/bin/cvc5`
- `data/smt/cvc5_set/`: the two lists of files, the recorded problems and a line about each file
- Time: half an hour to an hour to build cvc5, about 3 hours to record, 5 minutes to analyse
- Machine behind the stored results: shared two-core cloud machine

## Steps

Run these in this folder. New results go to `new/`, so the stored ones in `results/` stay as they are.

**1. Draw the benchmark files**

```
python draw_sample.py {QF_NRA} --out new
```

Makes [`sample.json`](../../../data/smt/cvc5_set/sample.json), [`extension.json`](../../../data/smt/cvc5_set/extension.json).

**2. Get cvc5 and apply the patch that writes out each covering problem** (by hand)

```
git clone https://github.com/cvc5/cvc5
cd cvc5
git checkout 68ebcc2c1706e2b963ef0ef5c12bac7d330b4542
git apply ../scpr_dump.patch
```

**3. Build cvc5** (by hand)

```
./configure.sh unrestricted --auto-download --poly --name=build-scpr
make -C build-scpr -j4 cvc5-bin
```

**4. Give each file 60 seconds and keep the distinct problems**

```
python harvest.py {CVC5} {QF_NRA} new/sample.json new/first 60 2
python harvest.py {CVC5} {QF_NRA} new/extension.json new/extension 60 1
```

Makes [`instances.jsonl.gz`](../../../data/smt/cvc5_set/first/instances.jsonl.gz), [`files.jsonl`](../../../data/smt/cvc5_set/first/files.jsonl), [`instances.jsonl.gz`](../../../data/smt/cvc5_set/extension/instances.jsonl.gz), [`files.jsonl`](../../../data/smt/cvc5_set/extension/files.jsonl).

The last two numbers are the seconds for each file and the number of files at a time.

**5. Compare all reasons, the choice of cvc5, simple pruning and the optimum on the stored problems**

```
python analyse.py ../../../data/smt/cvc5_set/first/instances.jsonl.gz sizes_first.csv --out new
python analyse.py ../../../data/smt/cvc5_set/extension/instances.jsonl.gz sizes_extension.csv --out new
```

Makes [`sizes_first.csv`](results/sizes_first.csv), [`sizes_extension.csv`](results/sizes_extension.csv).

All steps in one go, from the top folder: `python reproduce.py run smt/02_cvc5_set --set QF_NRA=... --set CVC5=...`, then `python reproduce.py compare smt/02_cvc5_set`.

## What you should see

- Step 1 gives exactly the stored lists: 158 files, then 329 more.
- 209 of the 487 files give at least one problem. One copy for each file leaves 28,829 problems; the largest has 178 pairs and 176 reasons.
- Rules 1 and 2 settle 17,752 of them (62%).
- Step 5 gives exactly the stored sizes when it reads the stored problems.

## Quick check

`python reproduce.py check smt/02_cvc5_set` counts the stored problems and analyses 300 of them again. A few seconds.

## Limits

- What a file gives in 60 seconds depends on the speed of the machine, so step 4 will not record exactly the stored problems. Use the stored set to repeat any table.
- Problems are compared within a file. Some occur in more than one: 23,904 of the 28,829 differ from one another.
- The patch records problems and changes no decision of cvc5. The optimum is not used inside the solver, so nothing here says that cvc5 gets faster.
- Steps 2 to 4 need Linux or macOS. On Windows use WSL.

## Files

[`analyse.py`](analyse.py), [`check.py`](check.py), [`draw_sample.py`](draw_sample.py), [`harvest.py`](harvest.py), [`scpr_dump.patch`](scpr_dump.patch). `reproduce.py docs` writes this page from [`experiment.toml`](experiment.toml); change that file, not this one.
