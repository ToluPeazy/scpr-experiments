"""Set Covering Problem with Reasons (SCPR): instances, data reduction, solvers and checked runs."""

from .core import Answer, Instance, Pair
from .reduction import Reduction, reduce_instance
from .runner import Record, run
from .validate import covered, is_cover, prune

__version__ = "0.1.0"
__all__ = ["Answer", "Instance", "Pair", "Record", "Reduction", "covered", "is_cover", "prune",
           "reduce_instance", "run"]
