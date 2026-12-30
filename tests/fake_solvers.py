"""Solvers that misbehave, for testing the runner."""

import os
import time

from scpr import Answer


def fails(instance, seed=None):
    raise MemoryError("Unable to allocate 11.2 GiB")


def sleeps(instance, seed=None):
    time.sleep(60)


def dies(instance, seed=None):
    os._exit(1)


def returns_nothing_useful(instance, seed=None):
    return Answer(frozenset(), proved_optimal=True)
