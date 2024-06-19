"""Mappings of ZOS-API meta-data for convenience."""

from dataclasses import dataclass

import numpy as np

from ..enums.analyses import AnalysisType


@dataclass(frozen=True)
class DataColumnMeta:
    """Metadata on data series columns."""

    index: int
    label: str
    dtype: np.dtype = np.dtype(float)
    primary: bool = False  # Is it the primary data column for the series
    autoplot_ignore: bool = False  # Should auto-plot ignore this column
    autoplot_yaxis: int = 0  # Which y-axis to auto-plot to


_DATA_COLUMN_MAPPER = {
    AnalysisType.NSCSurfaceSag: {
        "z": DataColumnMeta(index=0, label="Sag", primary=True),
        "x": DataColumnMeta(index=1, label="X-Coordinates", autoplot_ignore=True),
        "y": DataColumnMeta(index=2, label="Y-Coordinates", autoplot_ignore=True),
    },
    AnalysisType.FftMtf: {
        "tan": DataColumnMeta(index=0, label="Tangential MTF"),
        "sag": DataColumnMeta(index=1, label="Sagittal MTF"),
    },
}


def get_result_column_mappings(analysis_type: AnalysisType):
    """Get the mapping of data column names to their :class:`.DataColumnMeta` data.

    Parameters
    ----------
    analysis_type : :class:`.AnalysisType`
        The analysis on which to retrieve column meta-data.

    Returns
    -------
    out : dict[str, :class:`.DataColumnMeta`]
        Dict mapping column names to the associated meta-data.
    """
    return _DATA_COLUMN_MAPPER.get(analysis_type, dict())
