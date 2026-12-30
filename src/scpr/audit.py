"""Judge saved solver answers against their instances."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from .core import Instance
from .validate import is_cover

VERDICTS = ("optimal", "larger", "not_a_cover", "none")


def verdict(instance: Instance, answer, optimum: int) -> str:
    """`answer` is the saved (size, reasons) pair, or something empty if the solver returned nothing."""
    if not answer or answer[0] is None:
        return "none"
    chosen = set(answer[1])
    if not is_cover(instance, chosen):
        return "not_a_cover"
    return "optimal" if len(chosen) == optimum else "larger"


def tally(verdicts: Iterable[str]) -> dict[str, int]:
    count = Counter(verdicts)
    return {v: count[v] for v in VERDICTS}
