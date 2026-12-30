"""The rule of this repository: every experiment has steps that anyone can follow, and every result has a step."""

import re
import shlex

import pytest

import reproduce

EVERY = reproduce.load()
IDS = list(EVERY)


@pytest.fixture(params=IDS)
def case(request):
    return reproduce.HOME / request.param, EVERY[request.param]


def test_every_folder_is_an_experiment():
    folders = {p.relative_to(reproduce.HOME).as_posix() for p in reproduce.HOME.glob("[!_.]*/[!_.]*") if p.is_dir()}
    assert folders - set(IDS) == set(), "these folders have no experiment.toml"


def test_every_question_is_answered(case):
    _, exp = case
    for key in (*reproduce.NEEDED, "checks", "data"):
        assert exp.get(key), f"'{key}' is missing or empty"
    for step in exp["steps"]:
        assert step.get("what") and (step.get("run") or step.get("note")), "a step says what it does and how"


def test_every_command_can_be_run(case):
    here, exp = case
    for step in exp["steps"]:
        for command in step.get("run", []):
            assert set(re.findall(r"{(\w+)}", command)) <= set(exp.get("places", {})), f"unexplained place in: {command}"
            words = shlex.split(command)
            if not step.get("by_hand"):
                assert words[0] == "python" and (here / words[1]).is_file(), command
                assert "--out" in words or "--check" in words or "new" in " ".join(words[2:]) or not step.get("makes"), \
                    f"writes over the stored results: {command}"


def test_every_result_has_a_step(case):
    here, exp = case
    claimed = {p for step in exp["steps"] for p in step.get("makes", [])}
    stored = {p.relative_to(here).as_posix() for p in here.glob("results/**/*") if p.is_file()}
    assert stored - claimed == set(), "no step makes these files"
    assert [p for p in claimed if not (here / p).is_file()] == [], "a step promises a file that is not stored"


def test_every_script_is_explained(case):
    here, _ = case
    text = (here / "experiment.toml").read_text(encoding="utf-8")
    assert [p.name for p in here.glob("*.py") if p.name not in text] == []
    assert [p.name for p in here.glob("*.py") if '"""' not in p.read_text(encoding="utf-8")[:40]] == []


def test_every_data_file_belongs_to_an_experiment():
    named = [k.rstrip("/") for e in EVERY.values() for k in e["data"]]
    named += [(reproduce.HOME / n / p).resolve().relative_to(reproduce.ROOT).as_posix()
              for n, e in EVERY.items() for s in e["steps"] for p in s.get("makes", [])]
    files = [p.relative_to(reproduce.ROOT).as_posix() for p in (reproduce.ROOT / "data").rglob("*") if p.is_file()]
    assert [f for f in files if f not in ("data/SHA256SUMS.csv", "data/README.md") and not any(f == n or f.startswith(n + "/") for n in named)] == []


def test_pages_and_checksums_are_up_to_date():
    stale = [str(p.relative_to(reproduce.ROOT)) for p, text in reproduce.pages().items()
             if not p.exists() or p.read_text(encoding="utf-8") != text]
    assert stale == [], "run: python reproduce.py docs"


def test_steps_by_hand_are_printed_and_not_run(case, capsys, monkeypatch):
    here, exp = case
    monkeypatch.setattr(reproduce, "call", lambda *a: pytest.fail("a step by hand was run"))
    monkeypatch.setattr(reproduce.Path, "mkdir", lambda *a, **k: None)
    for k, step in enumerate(exp["steps"], 1):
        if step.get("by_hand"):
            reproduce.run(here.relative_to(reproduce.HOME).as_posix(), exp, {}, k)
            out = capsys.readouterr().out
            assert "By hand" in out and all(c in out for c in step.get("run", []))


def test_a_rerun_is_compared_without_its_times(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_text("name,value,seconds\nx,1,0.5\ny,2,0.7\n")
    b.write_text("name,value,seconds\ny,2,9.9\nx,1,3.1\n")
    assert reproduce.values(a, ["seconds"]) == reproduce.values(b, ["seconds"])
    assert reproduce.values(a, []) != reproduce.values(b, [])
