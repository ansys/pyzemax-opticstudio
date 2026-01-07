"""Helper functions for dealing with ZRD data objects."""

from typing import Sequence

import numpy as np

from ..results.outputs.tools.zrd import (
    StructuredZRDSegmentData,
    _ZRDSegmentDataBasic,
    _ZRDSegmentDataCompressed,
    _ZRDSegmentDataFull,
)
from .misc import is_iterable


def concatenate(
    arrays: Sequence[_ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull],
) -> _ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull:
    """Join a sequence of structured ZRD data objects.

    Use this instead of :meth:`numpy.concatenate` to ensure that the returned object is of the same
    type as the inner type of the sequence of data objects.

    Parameters
    ----------
    arrays : Sequence[:class:`.StructuredZRDSegmentBasicData` | :class:`.StructuredZRDSegmentData`]
        A sequence of ZRD data objects. Note that these *must* all be of the same type, you
        cannot combine ZRD data objects of different formats.

    Returns
    -------
    out : :class:`.StructuredZRDSegmentBasicData` | :class:`.StructuredZRDSegmentData`
        The combined data.
    """
    if not is_iterable(arrays) or not arrays:
        raise TypeError("arrays must be a non-empty sequence of structured ZRD data")

    cls_type = type(arrays[0])
    if not issubclass(cls_type, StructuredZRDSegmentData):
        raise TypeError(f"Expected arrays to consist of ZRD data objects (with base type: StructuredZRDSegmentData)")
    if not all(type(obj) == cls_type for obj in arrays):
        raise TypeError(
            "Different types detected in arrays. Expected all objects in this sequence "
            f"to be the same type as the first entry which is: {cls_type}"
        )

    units_map = getattr(arrays[0], "_StructuredZRDSegmentData__units_map")
    seg_type = getattr(arrays[0], "_StructuredZRDSegmentData__segment_dataclass")
    return cls_type(np.concatenate(arrays), seg_type, units_map.copy())
