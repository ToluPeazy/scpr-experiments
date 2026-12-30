"""What every experiment script shares: where results go, and the quick check that they can be trusted."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def out_folder(script: str, otherwise: Path | None = None) -> Path:
    """The folder named after `--out`. Without it, `otherwise`, or results/ beside the script. Takes both words off argv."""
    folder = otherwise or Path(script).resolve().parent / "results"
    if "--out" in sys.argv:
        k = sys.argv.index("--out")
        folder = Path(sys.argv[k + 1])
        del sys.argv[k:k + 2]
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def same_text(a: Path, b: Path) -> bool:
    """Equal apart from line endings, which git may change on Windows."""
    return a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")


class Check:
    """Prints one line per fact. `done()` ends the script with an error if any of them failed."""

    def __init__(self) -> None:
        self.failed = 0

    def equal(self, what: str, got, want) -> None:
        good = got == want
        self.failed += not good
        print(f"  {'ok  ' if good else 'FAIL'} {what}: {got}" + ("" if good else f", expected {want}"), flush=True)

    def tables(self, script: str, *commands: list[str], also: tuple = (".tex",)) -> None:
        """Make the tables again from the stored results and compare them with the stored tables."""
        here = Path(script).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "again"
            shutil.copytree(here / "results", copy)
            made = [p for p in sorted(copy.iterdir()) if p.suffix in also]
            for p in made:
                p.unlink()
            for command in commands:
                subprocess.run([sys.executable, *command, "--out", str(copy)], cwd=here, check=True,
                               stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"})
            same = [p.name for p in made if p.exists() and same_text(p, here / "results" / p.name)]
            self.equal("tables that come out the same", same, [p.name for p in made])

    def done(self) -> None:
        if self.failed:
            raise SystemExit(f"  {self.failed} fact(s) did not hold")
