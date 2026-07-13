# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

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

    units_map = getattr(arrays[0], "_units_map")
    seg_type = getattr(arrays[0], "_segment_dataclass")
    return cls_type(np.concatenate(arrays), seg_type, units_map.copy())
