# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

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
