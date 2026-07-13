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

"""Actions to perform on parameters of a system."""

from collections.abc import Callable
import logging
import numbers
from typing import TYPE_CHECKING, Any, Iterable, Optional, cast

import numpy as np
from pint.facets.plain import PlainQuantity
from rich.progress import Progress

from .. import Quantity
from .._typing import TypeVar
from ..env import _TY_LOG_LEVELS, temp_log_level
from ..parameter.base import NumericParameter, Parameter, T_NumericValueType
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import is_iterable, timed_op
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from ..analyses.analysis import Analysis, T_Out
    from ..results.solution import (
        AnalysisParamCycleSolution,
        AnalysisParamScanSolution,
        ParamCycleSolution,
        ParamScanSolution,
    )

logger = logging.getLogger(__name__)

T_CycleParamValueType = TypeVar(
    "T_CycleParamValueType", float, int, PlainQuantity[float], PlainQuantity[int], str, default=str
)
T_FuncReturn = TypeVar("T_FuncReturn", default=Any)


def cycle_param(
    func: Callable[[T_CycleParamValueType], T_FuncReturn],
    param: Parameter[T_CycleParamValueType],
    values: Iterable[T_CycleParamValueType],
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
) -> "ParamCycleSolution[T_CycleParamValueType, T_FuncReturn]":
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
    func : Callable[[float | int | :class:`pint.Quantity` | str], Any]
        A unary function to call at each step. The type of the argument must correspond to
        the type of the :attr:`.Parameter.value` of `param`.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    values : Sequence[float | int | :class:`pint.Quantity` | str]
        The values to cycle through.

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: None, meaning the log level is not changed.

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

    Returns
    -------
    solution : :class:`.ParamCycleSolution`
        A solution object storing the results.
    """
    from ..results.solution import ParamCycleSolution

    if not isinstance(param, Parameter):
        raise TypeError("param must be a Parameter object")
    if not callable(func):
        type_str = "Quantity" if isinstance(param, NumericParameter) else "str"
        raise TypeError(f"func must be a unary function taking a {type_str} as an argument")
    if not is_iterable(values):
        raise TypeError("values must be an iterable collection")
    values = list(values)

    logger.info("Parameter '%s' to be cycled through values: %s", param.name, values)

    def _run_scanning_loop(pbar: Progress | None = None) -> list[T_FuncReturn]:
        if pbar:
            ptask = pbar.add_task(f"Cycling {param.name}", total=len(values))

        results: list[T_FuncReturn] = []
        for x in values:
            if use_unsafe_param_setter:
                param.unsafe_set_value(x)
            else:
                param.value = x
            results.append(func(param.value))
            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    dur, results = timed_op(
        _exec_scanning_block,
        param=param,
        scan_loop_func=_run_scanning_loop,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )
    logger.info(f"Completed cycle of parameter '{param.name}' in {dur:.3f~#P}")
    return ParamCycleSolution(f"Cycle of {param.name}", param, values, results)


def cycle_param_analysis(
    analysis: "Analysis[T_Out]",
    param: Parameter[T_CycleParamValueType],
    values: Iterable[T_CycleParamValueType],
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    **kwargs,
) -> "AnalysisParamCycleSolution[T_CycleParamValueType, T_Out]":
    """Cycle `param` through the given `values`, calling :meth:`.Analysis.run` on `analysis` for each.

    .. hint::

        If you want to scan over a range of values of a numeric parameter of a system, with
        linearly-spaced steps, then you should instead use :func:`.scan_param_analysis`.

        This function is more intended for parameters such as :class:`.MaterialParameter`,
        whereby you can then cycle through a sequence of materials.

    At each step, the ``run`` method of the given `analysis` object will be called (with optional
    keyword arguments forwarded to this method call).

    The initial value for `param` will be restored on completion, including if an exception
    is thrown during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.Parameter`
        A parameter of the system to vary.

    values : Iterable[float | int | :class:`pint.Quantity` | str]
        The values to cycle through.

    show_progress : bool
        Whether to show a progress bar during the scan.

        Default: False

    temp_log_lvl : int | {"TRACE", "DEBUG", "DETAIL", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"}
        Temporary log level to set during the scan.

        Default: None, meaning the log level is not changed.

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

    Returns
    -------
    solution : :class:`.AnalysisParamCycleSolution`
        A solution object storing the results.
    """
    from ..analyses.analysis import Analysis
    from ..results.solution import AnalysisParamCycleSolution

    if not isinstance(analysis, Analysis) or not analysis.is_open:
        raise TypeError("analysis must be an open Analysis object")
    if not isinstance(param, Parameter):
        raise TypeError("param must be a Parameter object")
    if not is_iterable(values):
        raise TypeError("values must be an iterable collection")
    values = list(values)

    logger.info(
        "Parameter '%s' to be cycled through values: %s, running analysis '%s' for each value",
        param.name,
        values,
        analysis.name,
    )

    def _run_scanning_loop(pbar: Progress | None = None) -> list["T_Out"]:
        if pbar:
            ptask = pbar.add_task(f"Cycling {param.name}", total=len(values))

        results: list["T_Out"] = []
        for x in values:
            if use_unsafe_param_setter:
                param.unsafe_set_value(x)
            else:
                param.value = x
            try:
                results.append(analysis.run(**kwargs))
            except Exception as ex:
                logger.error(
                    "Error occurred while running analysis '%s' at '%s' = %s: %s",
                    analysis.name,
                    param.name,
                    x,
                    ex,
                )
                results.append(None)  # pyright: ignore[reportArgumentType]

            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    dur, results = timed_op(
        _exec_scanning_block,
        param=param,
        scan_loop_func=_run_scanning_loop,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )
    logger.info(f"Completed cycle of parameter '{param.name}' in {dur:.3f~#P}")
    return AnalysisParamCycleSolution(param, values, results)


def _scan_param_delegate(
    func: Callable[[Quantity], T_FuncReturn],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    delta_mode: bool,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
):
    from ..results.solution import ParamScanSolution

    if not callable(func):
        raise TypeError("func must be a unary function taking a single Quantity as an argument")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    logger.info(
        f"Parameter '{param.name}' to be scanned across range [{a:~P}, {b:~P}] in {num} steps "
        f"(step size = {((b - a) / (num - 1)):.3g~#P}), calling {func.__name__} at each step",
    )
    x_arr = Quantity(np.linspace(a.m, b.m, num), units)

    def _run_scanning_loop(pbar: Progress | None = None) -> list[T_FuncReturn]:
        if pbar:
            ptask = pbar.add_task(f"Scanning {param.name}", total=num)

        results: list[T_FuncReturn] = []
        for x in x_arr:
            if use_unsafe_param_setter:
                param.unsafe_set_value(x)
            else:
                param.value = x
            results.append(func(x))
            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    dur, results = timed_op(
        _exec_scanning_block,
        param=param,
        scan_loop_func=_run_scanning_loop,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )
    logger.info(f"Completed scan of parameter '{param.name}' in {dur:.3f~#P}")
    return ParamScanSolution(f"Scan of {param.name}", param, x_arr, results, delta_mode=delta_mode)


def scan_param(
    func: Callable[[Quantity], T_FuncReturn],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
) -> "ParamScanSolution[T_NumericValueType, T_FuncReturn]":
    """Scan the specified parameter, calling `func` at each step.

    The given `param` is varied from ``[a, b]``, in `num` steps.

    At each step, the unary function `func` is called. This must be a function which takes a single
    :class:`pint.Quantity` as an argument - this quantity will be the value of the parameter at each
    step.

    The initial value for `param` will be restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    func : Callable[[:class:`pint.Quantity`], Any]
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

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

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
        use_unsafe_param_setter=use_unsafe_param_setter,
    )


def _scan_param_analysis_delegate(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    delta_mode: bool,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
    **kwargs,
):
    from ..analyses.analysis import Analysis
    from ..results.solution import AnalysisParamScanSolution

    if not isinstance(analysis, Analysis) or not analysis.is_open:
        raise TypeError("analysis must be an open Analysis object")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    logger.info(
        f"Parameter '{param.name}' to be scanned across range [{a:~P}, {b:~P}] in {num} steps "
        f"(step size = {(b - a) / (num - 1):.3g~#P}), running analysis '{analysis.name}' at each step",
    )
    x_arr = Quantity(np.linspace(a.m, b.m, num), units)

    def _run_scanning_loop(pbar: Progress | None = None) -> list["T_Out"]:
        if pbar:
            ptask = pbar.add_task(f"Scanning {param.name}", total=num)

        results: list["T_Out"] = []
        for x in x_arr:
            if use_unsafe_param_setter:
                param.unsafe_set_value(x)
            else:
                param.value = x
            try:
                results.append(analysis.run(**kwargs))
            except Exception as ex:
                logger.error(
                    "Error occurred while running analysis '%s' at '%s' = %s: %s",
                    analysis.name,
                    param.name,
                    x,
                    ex,
                )
                results.append(None)  # pyright: ignore[reportArgumentType]

            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

        return results

    dur, results = timed_op(
        _exec_scanning_block,
        param=param,
        scan_loop_func=_run_scanning_loop,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
    )
    logger.info(f"Completed scan of parameter '{param.name}' in {dur:.3f~#P}")
    return AnalysisParamScanSolution(param, x_arr, results, delta_mode=delta_mode)


def scan_param_analysis(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    **kwargs,
) -> "AnalysisParamScanSolution[T_NumericValueType, T_Out]":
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

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

    kwargs : Keyword Arguments
        Additional keyword arguments to forward to the ``run`` method of `analysis`.

    Returns
    -------
    solution : :class:`.AnalysisParamScanSolution`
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
        use_unsafe_param_setter=use_unsafe_param_setter,
        **kwargs,
    )


def scan_param_delta(
    func: Callable[[Quantity], T_FuncReturn],
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
) -> "ParamScanSolution[T_NumericValueType, T_FuncReturn]":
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
    func : Callable[[:class:`pint.Quantity`], Any]
        A unary function to call at each step, taking the value of the parameter as its sole argument.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : float | :class:`pint.Quantity` | str
        Value subtracted from the initial `param` value to give the minimum scan value.

    b : float | :class:`pint.Quantity` | str, optional
        Optional value added to the initial `param` value to give the minimum scan value. If not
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

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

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
        use_unsafe_param_setter=use_unsafe_param_setter,
    )


def scan_param_delta_analysis(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    **kwargs,
) -> "AnalysisParamScanSolution[T_NumericValueType, T_Out]":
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
        Optional value added to the initial `param` value to give the minimum scan value. If not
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

    use_unsafe_param_setter : bool
        Whether to use the unsafe parameter setter method (:meth:`.Parameter.unsafe_set_value`) when setting
        the parameter value at each step, instead of the normal :attr:`.Parameter.value` setter.

        This can provide a performance boost for large scans, at the cost of bypassing validation and other
        logic in the normal setter. It should only be used if the caller can guarantee that the values being
        set are valid for the parameter.

        Default: False

    kwargs : Keyword Arguments
        Additional keyword arguments to forward to the ``run`` method of `analysis`.

    Returns
    -------
    solution : :class:`.AnalysisParamScanSolution`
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
        use_unsafe_param_setter=use_unsafe_param_setter,
        **kwargs,
    )


def _exec_scanning_block(
    param: Parameter[T_CycleParamValueType],
    scan_loop_func: Callable[[Optional[Progress]], list[T_FuncReturn]],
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
