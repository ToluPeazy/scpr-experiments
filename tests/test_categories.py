"""The category names used for the Maple set must match the list of benchmark files."""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "smt" / "05_categories"))


def test_family_names_match_the_benchmark_list():
    import by_category
    rows = list(csv.DictReader(open(ROOT / "data" / "smt" / "benchmarks.csv")))
    assert {r["domain"]: r["smtlib_2024_file"].split("/")[0] for r in rows} == by_category.FAMILY


def test_extension_adds_only_new_files():
    folder = ROOT / "data" / "smt" / "cvc5_set"
    first, more = json.load(open(folder / "sample.json")), json.load(open(folder / "extension.json"))
    maple = {r["smtlib_2024_file"] for r in csv.DictReader(open(ROOT / "data" / "smt" / "benchmarks.csv"))}
    assert len(set(first) | set(more)) == len(first) + len(more) == 487
    assert not maple & (set(first) | set(more))
