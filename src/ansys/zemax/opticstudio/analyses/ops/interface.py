"""Generic interface for accessing any analysis."""

from .base import Analyses
from .nsc import NscAnalyses
from .seq import SeqAnalyses


class AnalysesInterface:
    """An interface through which to run both sequential and non-sequential analyses."""

    open = Analyses.open
    run = Analyses.run

    count_open = Analyses.count_open
    close_all = Analyses.close_all

    seq = SeqAnalyses
    nsc = NscAnalyses
