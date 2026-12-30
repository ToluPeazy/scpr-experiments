"""The thesis text format: |U|, |R| and |E| on the first lines, then four lines for each pair:
a count, the members of A_i, a count, the members of R_i."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .core import Instance


def read_instance(path: str | Path) -> Instance:
    path = Path(path)
    # A pair with no reasons has a blank line where its members would stand, so blank lines inside the file count.
    lines = [ln.split() for ln in path.read_text().rstrip().splitlines()]
    while (len(lines) - 3) % 4:         # a last pair with no reasons loses its blank line to rstrip
        lines.append([])
    n_pairs = int(lines[2][0])
    pairs = []
    for k in range(3, len(lines), 4):
        a, r = [int(x) for x in lines[k + 1]], [int(x) for x in lines[k + 3]]
        if len(a) != int(lines[k][0]) or len(r) != int(lines[k + 2][0]):
            raise ValueError(f"{path.name}: a count does not match its list near data line {k + 1}")
        pairs.append((a, r))
    if len(pairs) != n_pairs:
        raise ValueError(f"{path.name}: header promises {n_pairs} pairs, file holds {len(pairs)}")
    return Instance.build(pairs, name=path.stem)


def read_header(path: str | Path) -> tuple[int, int, int]:
    """|U|, |R| and |E| as the file states them. U can include elements that no pair covers."""
    with open(path) as fh:
        u, r, e = (int(next(fh).split()[0]) for _ in range(3))
    return u, r, e


def write_instance(instance: Instance, path: str | Path) -> None:
    out = [str(n) for n in instance.sizes]
    for p in instance.pairs:
        for part in (p.covers, p.reasons):
            out += [str(len(part)), " ".join(map(str, sorted(part)))]
    Path(path).write_text("\n".join(out) + "\n")


def sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
