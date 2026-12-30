# How an experiment gets into this repository

One rule: **a reader can follow every step from the source data to the number in the paper, and run it.** `tests/test_experiments.py` enforces it, so an experiment without steps, or a result that no step makes, fails the tests.

1. Copy `experiments/_template` to `experiments/<paper>/<number>_<short_name>`.
2. Write the scripts. Each one
   - starts with a docstring that says what it does, how to call it and what it reads and writes;
   - takes `--out FOLDER` through `scpr.experiment.out_folder`, so that a rerun never replaces a stored result;
   - uses fixed seeds, and gets every setting from the command line or a config file;
   - tests each answer with `scpr.validate` before it records a value. A run without a valid answer is recorded as such, with no value.
3. Fill in `experiment.toml`: the question, the steps in order, what a reader should see, and the limits. Include the steps done by hand, such as a download or a query, with the exact filters and the release.
4. Write `check.py`: a check of a minute at most that computes something again. Take each expected number from the stored results or the paper, not from memory.
5. Store in `results/` the raw runs as well as the tables. A script makes each table; nobody edits a table or a result by hand.
6. Run

   ```
   python reproduce.py docs
   python reproduce.py check <paper>/<number>
   pytest -q
   ```

7. If something cannot be repeated (a lost script, a closed package, a database that has moved on), say so under `limits`.

Large files belong on Zenodo. Give their DOI under `[places]`.
