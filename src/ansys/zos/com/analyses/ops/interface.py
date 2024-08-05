"""Generic interface for accessing any analysis."""

from .base import Analyses
from .nsc import NscAnalyses
from .seq import SeqAnalyses


class AnalysesInterface:
    """An interface through which to run both sequential and non-sequential analyses."""

    open = Analyses.open
    run = Analyses.run

    seq = SeqAnalyses
    nsc = NscAnalyses
