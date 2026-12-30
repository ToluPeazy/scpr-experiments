"""Pack the archived grid instances for run_grid.py.

Usage: python pack_grid.py ARCHIVE.zip OUT_FOLDER       (ARCHIVE = the file of Zenodo 10.5281/zenodo.15326494)

Writes one .npz per instance, with bit-packed cover and reason matrices, into part_NN.zip, and info.json with the
sizes, a checksum of the original text and `uncovered`, the number of elements in no covering set. An instance with
uncovered elements has no solution and is not run.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

PUBLISHED = Path(__file__).resolve().parents[3] / "data" / "foundations" / "published_grid.json"
PART = 22_000_000


def matrices(raw: bytes):
    """Text form: U R E, then for each pair the size and members of its cover and of its reason set, from 1."""
    v = np.array(raw.split(), dtype=np.int64)
    u, r, e = map(int, v[:3])
    a, b, p = np.zeros((e, u), bool), np.zeros((e, r), bool), 3
    for i in range(e):
        for m in (a, b):
            c = int(v[p])
            m[i, v[p + 1:p + 1 + c] - 1] = True
            p += 1 + c
    assert p == len(v), "text left over"
    return a, b


def main(archive: str, folder: str) -> None:
    out, z = Path(folder), zipfile.ZipFile(archive)
    out.mkdir(parents=True, exist_ok=True)
    files = {Path(i.filename).stem: i for i in z.infolist()
             if re.fullmatch(r"SCPR_Data_U\d+_R\d+_E\d+", Path(i.filename).stem) and i.filename.endswith(".txt")}
    published = set(json.loads(PUBLISHED.read_text()))
    info, part, size, target = {}, 0, PART, None
    for n in sorted(files, key=lambda n: (n not in published, files[n].file_size, n)):
        raw = z.read(files[n])
        a, b = matrices(raw)
        info[n] = {"header": [a.shape[1], b.shape[1], len(a)], "uncovered": int((~a.any(0)).sum()),
                   "sha256": hashlib.sha256(raw).hexdigest(), "published": n in published}
        buf = io.BytesIO()
        np.savez_compressed(buf, A=np.packbits(a, axis=1), B=np.packbits(b, axis=1),
                            shape=np.array([a.shape[1], b.shape[1], len(a)]))
        if size + buf.tell() > PART:
            if target:
                target.close()
            part, size = part + 1, 0
            target = zipfile.ZipFile(out / f"part_{part:02d}.zip", "w")
        target.writestr(n + ".npz", buf.getvalue())
        size += buf.tell()
    target.close()
    (out / "info.json").write_text(json.dumps(info, indent=0))
    print(len(info), "instances,", sum(v["uncovered"] > 0 for v in info.values()), "infeasible,", part, "parts")


if __name__ == "__main__":
    main(*sys.argv[1:3])
