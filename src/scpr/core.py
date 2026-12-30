"""The problem itself. This module imports nothing from the rest of the package."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pair:
    """(A_i, R_i): choosing every reason in `reasons` covers every element in `covers`."""

    covers: frozenset
    reasons: frozenset


@dataclass(frozen=True)
class Instance:
    """(U, R, E). Choose C, a subset of R of least total cost, so that the pairs with R_i inside C cover U.

    `costs` is optional; reasons missing from it cost 1.
    """

    universe: frozenset
    reasons: frozenset
    pairs: tuple[Pair, ...]
    costs: Mapping[Hashable, float] = field(default_factory=dict)
    name: str = ""

    def __post_init__(self) -> None:
        for i, p in enumerate(self.pairs):
            if not p.covers <= self.universe:
                raise ValueError(f"pair {i} covers elements outside the universe")
            if not p.reasons <= self.reasons:
                raise ValueError(f"pair {i} uses reasons outside R")
        if any(c < 0 for c in self.costs.values()):
            raise ValueError("costs must not be negative")

    @classmethod
    def build(cls, pairs: Iterable[tuple[Iterable, Iterable]], universe: Iterable | None = None,
              reasons: Iterable | None = None, costs: Mapping | None = None, name: str = "") -> Instance:
        """Make an instance from plain collections. U and R default to what the pairs mention."""
        ps = tuple(Pair(frozenset(a), frozenset(r)) for a, r in pairs)
        u = frozenset(universe) if universe is not None else frozenset().union(*(p.covers for p in ps))
        rs = frozenset(reasons) if reasons is not None else frozenset().union(*(p.reasons for p in ps))
        return cls(u, rs, ps, dict(costs or {}), name)

    def cost(self, selected: Iterable) -> float:
        return sum(self.costs.get(r, 1) for r in selected)

    @property
    def sizes(self) -> tuple[int, int, int]:
        return len(self.universe), len(self.reasons), len(self.pairs)

    @property
    def coverable(self) -> frozenset:
        return frozenset().union(*(p.covers for p in self.pairs))

    def restricted_to_coverable(self) -> Instance:
        """Drop elements that no pair covers. Say so in any paper that uses this."""
        return Instance(self.coverable, self.reasons, self.pairs, self.costs, self.name)


@dataclass(frozen=True)
class Answer:
    """What a solver returns: the reasons it chose, and whether it proved them optimal."""

    selected: frozenset
    proved_optimal: bool = False
