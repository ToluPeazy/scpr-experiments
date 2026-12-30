"""Independent checks on an answer. Solvers never call these; the runner always does."""

from __future__ import annotations

from collections.abc import Iterable

from .core import Instance


def covered(instance: Instance, selected: Iterable) -> frozenset:
    """Elements covered by the pairs whose reasons are all selected."""
    chosen = frozenset(selected)
    return frozenset().union(*(p.covers for p in instance.pairs if p.reasons <= chosen))


def is_cover(instance: Instance, selected: Iterable) -> bool:
    chosen = frozenset(selected)
    return chosen <= instance.reasons and covered(instance, chosen) >= instance.universe


def prune(instance: Instance, selected: Iterable) -> frozenset:
    """Drop chosen reasons that belong to no active pair. Coverage does not change."""
    chosen = frozenset(selected)
    return frozenset().union(*(p.reasons for p in instance.pairs if p.reasons <= chosen))
