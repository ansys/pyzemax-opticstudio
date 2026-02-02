"""Actions to perform on parameters of a system."""

from collections.abc import Callable
import logging
import numbers
from typing import Any, Optional, Sequence, cast

import numpy as np
from rich.progress import Progress

from .. import Quantity
from ..env import _TY_LOG_LEVELS, temp_log_level
from ..parameter.base import NumericParameter, Parameter, T_NumericValueType, T_ValueType
from ..results.solution import OutputParamScanSolution, ParamScanSolution
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import to_quantity

logger = logging.getLogger(__name__)


# TODO (sjr) Update this in-line with functions below. This should now return a
#            new Solution object (OutputParamCycleSolution?).
def cycle_param(
    func: Callable[[T_ValueType], Any],
    param: Parameter[T_ValueType],
    values: Sequence[T_ValueType],
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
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
    func : Callable[[T_ValueType], Any]
        A unary function to call at each step. The type of the argument must correspond to
        the type of the :attr:`.Parameter.value` of `param`.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    values : Sequence[T_ValueType]
        The values to cycle through.

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: None, meaning the log level is not changed.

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

    logger.info("Parameter '%s' to be cycled through values: %s", param, values)

    def _run_scanning_loop(pbar: Progress | None = None):
        if pbar:
            ptask = pbar.add_task(f"Cycling {param.name}", total=len(values))

        results = []
        for x in values:
            param.value = x
            results.append(func(param.value))
            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    return _exec_scanning_block(param, _run_scanning_loop, show_progress, temp_log_lvl)


def _scan_param_delegate(
    func: Callable[[Quantity], Any],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    delta_mode: bool,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
):
    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    logger.info(f"Parameter '{param.name}' to be scanned across range [{a:~P}, {b:~P}] in {num} steps")
    x_arr = Quantity(np.linspace(a.m, b.m, num), units)

    def _run_scanning_loop(pbar: Progress | None = None):
        if pbar:
            ptask = pbar.add_task(f"Scanning {param.name}", total=num)

        results = []
        for x in x_arr:
            param.value = x
            results.append(func(x))
            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    results = _exec_scanning_block(param, _run_scanning_loop, show_progress, temp_log_lvl)
    return ParamScanSolution(f"Scan of {param.name}", param, x_arr, results, delta_mode=delta_mode)


def scan_param(
    func: Callable[[Quantity], Any],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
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

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Start value for `param`.

    b : float | :class:`pint.Quantity` | str
        Final value for `param` (inclusive).

    num : int
        Number of steps.

        Default: 50

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: None, meaning the log level is not changed.

    Returns
    -------
    solution : :class:`.ParamScanSolution`
        A solution object storing the results.
    """
    return _scan_param_delegate(
        func,
        param,
        a,
        b,
        delta_mode=False,
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )


def _scan_param_analysis_delegate(
    analysis,
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    delta_mode: bool,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    **kwargs,
):
    from ..analyses.analysis import Analysis

    if not isinstance(analysis, Analysis) or not analysis.is_open:
        raise TypeError("analysis must be an open Analysis object")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    logger.info(f"Parameter '{param.name}' to be scanned across range [{a:~P}, {b:~P}] in {num} steps")
    x_arr = Quantity(np.linspace(a.m, b.m, num), units)

    def _run_scanning_loop(pbar: Progress | None = None):
        if pbar:
            ptask = pbar.add_task(f"Scanning {param.name}", total=num)

        results = []
        for x in x_arr:
            param.value = x
            results.append(analysis.run(**kwargs))
            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    results = _exec_scanning_block(param, _run_scanning_loop, show_progress, temp_log_lvl)
    return OutputParamScanSolution(param, x_arr, results, delta_mode=delta_mode)


def scan_param_analysis(
    analysis,
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    **kwargs,
):
    """Scan the specified parameter, calling :meth:`.Analysis.run` on `analysis` at each step.

    The given `param` is varied from ``[a, b]``, in `num` steps.

    At each step, the ``run`` method of the given `analysis` object will be called (with optional
    keyword arguments forwarded to this method call).

    The initial value for `param` will be restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Start value for `param`.

    b : float | :class:`pint.Quantity` | str
        Final value for `param` (inclusive).

    num : int
        Number of steps.

        Default: 50

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: "WARNING", to reduce log noise of analysis executions during the scan.

    kwargs : Any
        Additional keyword arguments to forward to the ``run`` method of `analysis`.

    Returns
    -------
    solution : :class:`.OutputParamScanSolution`
        A solution object storing the results.
    """
    return _scan_param_analysis_delegate(
        analysis,
        param,
        a,
        b,
        delta_mode=False,
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
        **kwargs,
    )


def scan_param_delta(
    func: Callable[[Quantity], Any],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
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

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Value subtracted from the initial `param` value to give the minimum scan value.

    b : float | :class:`pint.Quantity` | str, optional
        Optional value added tp the initial `param` value to give the minimum scan value. If not
        given this will default to `a`, such that a symmetric scan is performed.

        Default: None, such that a symmetric scan (``[x - a, x + a]``) is performed.

    num : int
        Number of steps.

        Default: 51; an odd number such that the mid-point of the parameter scan
        array equals the current parameter value.

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: None, meaning the log level is not changed.

    Returns
    -------
    solution : :class:`.ParamScanSolution`
        A solution object storing the results.
    """
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    if b is None:  # do a symmetric scan
        b = a

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    return _scan_param_delegate(
        func,
        param,
        cast(RealQuantityTy, param.value - a),
        cast(RealQuantityTy, param.value + b),
        delta_mode=True,
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )


def scan_param_delta_analysis(
    analysis,
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    **kwargs,
):
    """Scan the specified parameter, deviated, calling :meth:`.Analysis.run` on `analysis` at each step.

    The given `param` is varied from ``[x - a, x + b]``, in `num` steps, where ``x`` is the current
    value of `param`. If `b` is not specified this will be automatically set to `a`, such that a
    symmetric scan around ``x`` is performed.

    At each step, the ``run`` method of the given `analysis` object will be called (with optional
    keyword arguments forwarded to this method call).

    The initial value for `param` will be restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Value subtracted from the initial `param` value to give the minimum scan value.

    b : float | :class:`pint.Quantity` | str, optional
        Optional value added tp the initial `param` value to give the minimum scan value. If not
        given this will default to `a`, such that a symmetric scan is performed.

        Default: None, such that a symmetric scan (``[x - a, x + a]``) is performed.

    num : int
        Number of steps.

        Default: 51; an odd number such that the mid-point of the parameter scan
        array equals the current parameter value.

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: "WARNING", to reduce log noise of analysis executions during the scan.

    kwargs : Any
        Additional keyword arguments to forward to the ``run`` method of `analysis`.

    Returns
    -------
    solution : :class:`.OutputParamScanSolution`
        A solution object storing the results.
    """
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    if b is None:  # do a symmetric scan
        b = a

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    return _scan_param_analysis_delegate(
        analysis,
        param,
        cast(RealQuantityTy, param.value - a),
        cast(RealQuantityTy, param.value + b),
        delta_mode=True,
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
        **kwargs,
    )


def _exec_scanning_block(
    param: Parameter[T_ValueType],
    scan_loop_func: Callable[[Optional[Progress]], list],
    show_progress: bool,
    temp_log_lvl: _TY_LOG_LEVELS | int | None,
):
    with param.temp_value():
        if temp_log_lvl:
            with temp_log_level(temp_log_lvl):
                if show_progress:
                    with Progress(transient=True) as bar:
                        return scan_loop_func(bar)
                else:
                    return scan_loop_func(None)
        else:
            if show_progress:
                with Progress(transient=True) as bar:
                    return scan_loop_func(bar)
            else:
                return scan_loop_func(None)
