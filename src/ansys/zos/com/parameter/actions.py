"""Actions to perform on parameters of a system."""

from collections.abc import Callable, Iterable
import numbers
from typing import Any

import numpy as np

from .. import Quantity
from ..parameter.base import NumericParameter, Parameter
from ..utilities.units import to_quantity


def cycle_param(
    func: Callable[[str | Quantity], Any],
    param: Parameter,
    values: Iterable[str | Quantity],
):
    """Cycle through an iterable of `values`, setting `param` and calling `func` at each step.

    .. hint::

        If you want to scan over a range of values of a numeric parameter of a system, with
        linearly-spaced steps, then you should instead use :func:`.scan_param`.

        This function is more intended for parameters such as :class:`.MaterialParameter`,
        whereby you can then cycle through a sequence of materials and run `func` with the
        parameter set to each material in-turn.

    The given `param` is set to each value in `values` in-turn, with the unary function `func`
    being called on each iteration. This must be a function which takes a single argument (see
    parameters block below for the type this should be) - this argument will be the value of
    the parameter at each step.

    The initial value for `param` will be restored on completion, including if an exception
    is thrown during the scan.

    Parameters
    ----------
    func : Callable[[str | Quantity], Any]
        A unary function to call at each step. The type of the argument must correspond to
        the type of the :attr:`.Parameter.value` of `param`.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    values : Iterable[str | Quantity]
        The values to cycle through.

    Returns
    -------
    results : list
        A list of all the return values from the `func` calls.
    """
    if not isinstance(param, Parameter):
        raise TypeError("param must be a Parameter object")
    if not callable(func):
        type_str = "Quantity" if isinstance(param, NumericParameter) else "str"
        raise TypeError(f"func must be a unary function taking a {type_str} as an argument")

    initial = param.value
    results = []
    try:
        for x in values:
            param.value = x
            results.append(func(param.value))
    finally:
        param.value = initial

    return results


def scan_param(
    func: Callable[[Quantity], Any],
    param: NumericParameter,
    a: float | Quantity | str,
    b: float | Quantity | str,
    num: int = 50,
) -> tuple[Quantity, list]:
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

    param : :class:`.NumericParameter`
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
    results : tuple[:class:`pint.Quantity`, list]
        The array of scan values as a :class:`pint.Quantity` and a list of all the return values from
        the `func` calls, respectively.
    """
    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    initial = param.value
    a = to_quantity(a, param.value.u)
    b = to_quantity(b, param.value.u)
    x_arr = Quantity(np.linspace(a.m, b.m, num), param.value.u)
    results = []
    try:
        for x in x_arr:
            param.value = x
            results.append(func(x))
    finally:
        # Reset once we're done with the scan
        param.value = initial

    return x_arr, results


def scan_param_delta(
    func: Callable[[Quantity], Any],
    param: NumericParameter,
    a: float | Quantity | str,
    b: float | Quantity | str = None,
    num: int = 51,
) -> tuple[Quantity, list]:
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

    param : :class:`.NumericParameter`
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
    results : tuple[:class:`pint.Quantity`, list]
        The array of scan values as a :class:`pint.Quantity` and a list of all the return values from
        the `func` calls, respectively.
    """
    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    if b is None:  # do a symmetric scan
        b = a

    initial = param.value
    a = to_quantity(a, param.value.u)
    b = to_quantity(b, param.value.u)
    x_arr = Quantity(np.linspace(param.value.m - a.m, param.value.m + b.m, num), param.value.u)
    results = []
    try:
        for x in x_arr:
            param.value = x
            results.append(func(x))
    finally:
        # Reset once we're done with the scan
        param.value = initial

    return x_arr, results
