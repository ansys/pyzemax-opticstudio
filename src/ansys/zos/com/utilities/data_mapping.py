from dataclasses import dataclass
import numpy as np

from ..enums.analyses import AnalysisType


@dataclass(frozen=True)
class DataColumnMeta:
    """Metadata on data series columns."""
    index: int
    label: str
    dtype: np.dtype = np.dtype(float)
    primary: bool = False # Is it the primary data column for the series
    autoplot_ignore: bool = False # Should auto-plot ignore this column
    autoplot_yaxis: int = 0 # Which y-axis to auto-plot to


_DATA_COLUMN_MAPPER = {
    AnalysisType.NSCSurfaceSag : {
        "z": DataColumnMeta(index=0, label="Sag", primary=True),
        "x": DataColumnMeta(index=1, label="X-Coordinates", autoplot_ignore=True),
        "y": DataColumnMeta(index=2, label="Y-Coordinates", autoplot_ignore=True),
    },
    AnalysisType.FftMtf : {
        "tan": DataColumnMeta(index=0, label="Tangential MTF"),
        "sag": DataColumnMeta(index=1, label="Sagittal MTF"),
    }
}

def get_result_column_mappings(analysis_type : AnalysisType):
    return _DATA_COLUMN_MAPPER.get(analysis_type, dict())
