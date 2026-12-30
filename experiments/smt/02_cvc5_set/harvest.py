"""Record covering problems from SMT-LIB files with the patched cvc5, and keep the distinct ones.

Usage: python harvest.py CVC5 QF_NRA_FOLDER LIST.json FOLDER [SECONDS] [WORKERS]       (Linux or macOS)

LIST.json holds file paths below QF_NRA_FOLDER. Each file gets SECONDS of wall-clock time (60 in the 2023 run).
Cells that lie in the same intervals are merged. Two problems from one file are the same if they agree after
numbering the reasons in order of first appearance. For each distinct problem the output holds how often it
occurred, its level, and the number of reasons that cvc5 itself went on to use. FOLDER gets instances.jsonl.gz and
files.jsonl, which has one line per benchmark file.
"""

from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def canonical(d: dict):
    """(number of cells, pairs) with twin cells merged; pairs keep their order along the line."""
    e = sorted((lo, hi, tuple(sorted(r))) for lo, hi, r in d["E"])
    cuts = sorted({lo for lo, _, _ in e} | {hi + 1 for _, hi, _ in e})
    at = {c: k for k, c in enumerate(cuts)}
    pairs = {(at[lo], at[hi + 1] - 1, r) for lo, hi, r in e}
    names: dict = {}
    out = []
    for lo, hi, r in sorted(pairs):
        for x in r:
            names.setdefault(x, len(names) + 1)
    for lo, hi, r in pairs:
        out.append((lo, hi, tuple(sorted(names[x] for x in r))))
    return len(cuts) - 1, tuple(sorted(out))


def one(cvc5: str, root: str, name: str, seconds: float):
    import resource                          # not on Windows, where only `canonical` can be used
    with tempfile.TemporaryDirectory() as tmp:
        dump = os.path.join(tmp, "dump")
        os.mkfifo(dump)
        t = time.time()
        p = subprocess.Popen([cvc5, f"--tlimit={int(seconds * 1000)}", os.path.join(root, name)],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True,
                             preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30)),
                             env={**os.environ, "SCPR_DUMP": dump})
        fd = os.open(dump, os.O_RDWR | os.O_NONBLOCK)
        seen: dict = {}
        total, buf = 0, b""

        def take() -> bool:
            nonlocal total, buf
            try:
                chunk = os.read(fd, 1 << 20)
            except BlockingIOError:
                return False
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for line in lines:
                d = json.loads(line)
                key = canonical(d)
                total += 1
                r = seen.setdefault(key, {"count": 0, "level": d["level"], "vars": d["vars"], "own": d["own"]})
                r["count"] += 1
                r["own"] = min(r["own"], d["own"])
            return True

        while p.poll() is None:
            if not take():
                time.sleep(0.01)
            if time.time() - t > seconds + 10:
                p.kill()
        while take():
            pass
        os.close(fd)
        answer = (p.stdout.read().split() or ["none"])[0]
    return {"file": name, "answer": answer, "seconds": round(time.time() - t, 2), "problems": total,
            "distinct": len(seen)}, seen


def main() -> None:
    cvc5, root, lst, folder = sys.argv[1:5]
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 60.0
    workers = int(sys.argv[6]) if len(sys.argv) > 6 else 2
    names = json.load(open(lst))
    with ThreadPoolExecutor(workers) as pool, gzip.open(folder / "instances.jsonl.gz", "wt") as f, open(folder / "files.jsonl", "w") as g:
        for info, seen in pool.map(lambda n: one(cvc5, root, n, seconds), names):
            g.write(json.dumps(info) + "\n")
            g.flush()
            for (cells, pairs), r in seen.items():
                f.write(json.dumps({"file": info["file"], **r, "cells": cells, "pairs": pairs}) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
