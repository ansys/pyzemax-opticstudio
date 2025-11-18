"""Numerical array utility functions."""

import numpy as np

from ._type_aliases import AnyArrayTy


def check_arrays_match(x: AnyArrayTy, y: AnyArrayTy) -> bool:
    """Check if two :class:`numpy.ndarray` objects match exactly."""
    if x is y:
        return True

    if x.dtype != y.dtype:
        return False

    if x.shape != y.shape:
        return False

    _masked = lambda arr: np.ma.masked_invalid(arr, copy=False)

    # Check for structured array
    if names := x.dtype.names:  # dtypes match here no can just get names from x
        arrs_equal = True
        for name in names:
            arrs_equal &= (_masked(x[name]) == _masked(y[name])).flatten().all()
    else:
        arrs_equal = (_masked(x) == _masked(y)).flatten().all()

    return arrs_equal
