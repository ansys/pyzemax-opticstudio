"""Actions to perform on parameters of a system."""

from collections.abc import Callable
import numbers
from typing import Any

import numpy as np

from .. import Quantity
from ..parameter.base import Parameter
from ..utilities.units import to_quantity


def scan_param(
    func: Callable[[Quantity], Any],
    param: Parameter,
    a: float | Quantity | str,
    b: float | Quantity | str,
    num: int = 50,
):
    """Scan the specified parameter, calling `func` at each step.

    The given `param` is varied from ``[a, b]``, in `num` steps.

    At each step, the unary function `func` is called. This must be a function which takes a single
    :class:`pint.Quantity` as an argument - this quantity will be the value of the parameter at each
    step.

    The initial value for `param` will be restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    func : Callable[[Quantity], Any]
        A unary function to call at each step, taking the value of the parameter as its sole argument.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Start value for `param`.

    b : float | :class:`pint.Quantity` | str
        Final value for `param` (inclusive).

    num : int
        Number of steps.

        Default: 50

    Returns
    -------
    results : list
        A list of all the return values from the `func` calls.
    """
    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, Parameter):
        raise TypeError("param must be a Parameter object")

    initial = param.value
    a = to_quantity(a, param.value.u)
    b = to_quantity(b, param.value.u)
    results = []
    try:
        for x in np.linspace(a, b, num):
            param.value = x
            results.append(func(x))
    finally:
        # Reset once we're done with the scan
        param.value = initial

    return results


def scan_param_delta(
    func: Callable[[Quantity], Any],
    param: Parameter,
    a: float | Quantity | str,
    b: float | Quantity | str = None,
    num: int = 51,
):
    """Scan the specified parameter, deviated from its current value, calling `func` at each step.

    The given `param` is varied from ``[x - a, x + b]``, in `num` steps, where ``x`` is the current
    value of `param`. If `b` is not specified this will be automatically set to `a`, such that a
    symmetric scan around ``x`` is performed.

    At each step, the unary function `func` is called. This must be a function which takes a single
    :class:`pint.Quantity` as an argument - this quantity will be the value of the parameter at each
    step.

    The initial value for `param` will be restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    func : Callable[[Quantity], Any]
        A unary function to call at each step, taking the value of the parameter as its sole argument.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Value subtracted from the initial `param` value to give the minimum scan value.

    b : float | :class:`pint.Quantity` | str, optional
        Optional value added tp the initial `param` value to give the minimum scan value. If not
        given this will default to `a`, such that a symmetric scan is performed.

    num : int
        Number of steps.

        Default: 51, (an odd number such that the scan will include the current parameter value).

    Returns
    -------
    results : list
        A list of all the return values from the `func` calls.
    """
    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, Parameter):
        raise TypeError("param must be a Parameter object")

    if b is None:  # do a symmetric scan
        b = a

    initial = param.value
    a = to_quantity(a, param.value.u)
    b = to_quantity(b, param.value.u)
    results = []
    try:
        for x in np.linspace(param.value - a, param.value + b, num):
            param.value = x
            results.append(func(x))
    finally:
        # Reset once we're done with the scan
        param.value = initial

    return results
