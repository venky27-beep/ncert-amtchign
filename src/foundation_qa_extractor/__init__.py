"""Foundation Q+A extractor: pull Question + Solution pairs from Foundation .mmd."""
from .emitter import extract, Stats
from .parser import load, parse_region, find_solutions_split

__version__ = "1.0.0"
__all__ = ["extract", "Stats", "load", "parse_region", "find_solutions_split"]
