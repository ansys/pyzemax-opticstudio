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

"""Actions to perform on parameters of a system."""

from collections.abc import Callable
import inspect
import logging
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Optional, cast, overload

import numpy as np
from pint.facets.plain import PlainQuantity
from rich.progress import Progress

from .. import Quantity
from .._typing import TypeVar
from ..env import _TY_LOG_LEVELS, temp_log_level
from ..parameter.base import NumericParameter, Parameter, T_NumericValueType
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import is_iterable, timed_op
from ..utilities.plotting import _GIF_DEFAULT_FRAME_TIME, _check_gif_frame_time
from ..utilities.reqs import requires_package
from ..utilities.units import to_quantity

if TYPE_CHECKING:
    from matplotlib.figure import Figure

    from ..analyses.analysis import Analysis, T_Out
    from ..analyses.detector import BaseDetectorViewerAnalysis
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
    """Cycle through an iterable of ``values``, setting ``param`` and calling ``func`` at each step.

    .. hint::

        If you want to scan over a range of values of a numeric parameter of a system, with
        linearly-spaced steps, then you should instead use :func:`.scan_param`.

        This function is more intended for parameters such as :class:`.MaterialParameter`,
        whereby you can then cycle through a sequence of materials and run ``func`` with the
        parameter set to each material in-turn.

    The given ``param`` is set to each value in ``values`` in-turn, with the unary function ``func``
    being called on each iteration. This must be a function which takes a single argument (see
    parameters block below for the type this should be) - this argument is the value of
    the parameter at each step.

    The initial value for ``param`` is restored on completion, including if an exception
    is thrown during the scan.

    Parameters
    ----------
    func : Callable[[float | int | :class:`pint.Quantity` | str], Any]
        A unary function to call at each step. The type of the argument must correspond to
        the type of the :attr:`.Parameter.value` of ``param``.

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
    """Cycle ``param`` through the given ``values``, calling :meth:`.Analysis.run` on ``analysis`` for each.

    .. hint::

        If you want to scan over a range of values of a numeric parameter of a system, with
        linearly-spaced steps, then you should instead use :func:`.scan_param_analysis`.

        This function is more intended for parameters such as :class:`.MaterialParameter`,
        whereby you can then cycle through a sequence of materials.

    At each step, the ``run`` method of the given ``analysis`` object is called (with optional
    keyword arguments forwarded to this method call).

    The initial value for ``param`` is restored on completion, including if an exception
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
    """Scan the specified parameter, calling ``func`` at each step.

    The given ``param`` is varied from ``[a, b]``, in ``num`` steps.

    At each step, the unary function ``func`` is called. This must be a function which takes a single
    :class:`pint.Quantity` as an argument - this quantity is the value of the parameter at each
    step.

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    func : Callable[[:class:`pint.Quantity`], Any]
        A unary function to call at each step, taking the value of the parameter as its sole argument.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Start value for ``param``.

    b : :class:`pint.Quantity` | float | int | str
        Final value for ``param`` (inclusive).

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
    """Scan the specified parameter, calling :meth:`.Analysis.run` on ``analysis`` at each step.

    The given ``param`` is varied from ``[a, b]``, in ``num`` steps.

    At each step, the ``run`` method of the given ``analysis`` object is called (with optional
    keyword arguments forwarded to this method call).

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Start value for ``param``.

    b : :class:`pint.Quantity` | float | int | str
        Final value for ``param`` (inclusive).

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
        Additional keyword arguments to forward to the ``run`` method of ``analysis``.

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
    """Scan the specified parameter, deviated from its current value, calling ``func`` at each step.

    The given ``param`` is varied from ``[x - a, x + b]``, in ``num`` steps, where ``x`` is the current
    value of ``param``. If ``b`` is not specified this is automatically set to ``a``, such that a
    symmetric scan around ``x`` is performed.

    At each step, the unary function ``func`` is called. This must be a function which takes a single
    :class:`pint.Quantity` as an argument - this quantity is the value of the parameter at each
    step.

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    func : Callable[[:class:`pint.Quantity`], Any]
        A unary function to call at each step, taking the value of the parameter as its sole argument.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Value subtracted from the initial ``param`` value to give the minimum scan value.

    b : :class:`pint.Quantity` | float | int | str | None
        Optional value added to the initial ``param`` value to give the maximum scan value. If not
        given this defaults to ``a``, such that a symmetric scan is performed.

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
    """Scan the specified parameter, deviated, calling :meth:`.Analysis.run` on ``analysis`` at each step.

    The given ``param`` is varied from ``[x - a, x + b]``, in ``num`` steps, where ``x`` is the current
    value of ``param``. If ``b`` is not specified this is automatically set to ``a``, such that a
    symmetric scan around ``x`` is performed.

    At each step, the ``run`` method of the given ``analysis`` object is called (with optional
    keyword arguments forwarded to this method call).

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Value subtracted from the initial ``param`` value to give the minimum scan value.

    b : :class:`pint.Quantity` | float | int | str | None
        Optional value added to the initial ``param`` value to give the maximum scan value. If not
        given this defaults to ``a``, such that a symmetric scan is performed.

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
        Additional keyword arguments to forward to the ``run`` method of ``analysis``.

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


def _resolve_gif_target(save_gif: Path | str | bool | None) -> Path | bool:
    """Validate the ``save_gif`` argument, returning the GIF file path, or True if it is to be auto-generated."""
    if save_gif is None or save_gif is False:
        return False
    if save_gif is True:
        return True
    if not isinstance(save_gif, (str, Path)):
        raise TypeError("save_gif must be a path, a string, or a boolean")

    filepath = Path(save_gif).expanduser().resolve()
    if filepath.is_dir():
        raise ValueError(f"save_gif must be the path of a file, but '{filepath}' is a directory")
    if not filepath.suffix:
        filepath = filepath.with_suffix(".gif")
    elif filepath.suffix.casefold() != ".gif":
        raise ValueError(f"save_gif must have the extension '.gif', but got '{filepath.suffix}'")
    if not filepath.parent.is_dir():
        raise FileNotFoundError(f"The directory '{filepath.parent}' to save the animation GIF to does not exist")
    return filepath


def _check_ray_trace_kwargs(opsys, ray_trace_kwargs: dict[str, Any]) -> dict[str, Any]:
    """Validate the arguments to forward to the NSC ray trace of each step of an animated scan."""
    # The progress bar of the ray trace would otherwise conflict with that of the scan, and with the animation
    kwargs = {"show_progress": False, **ray_trace_kwargs}
    try:
        inspect.signature(opsys.tools.run_nsc_ray_trace).bind(**kwargs)
    except TypeError as ex:
        raise TypeError(f"Invalid ray_trace_kwargs for the NSC ray trace: {ex}") from ex
    return kwargs


def _animate_analysis_scan_delegate(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = None,
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool | None = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    delta_mode: bool = False,
    ray_trace_kwargs: dict[str, Any] | None = None,
    plot_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None:
    from ..analyses.analysis import Analysis
    from ..analyses.detector import BaseDetectorViewerAnalysis
    from ..utilities.plotting import LiveFigure

    if not isinstance(analysis, Analysis) or not analysis.is_open:
        raise TypeError("analysis must be an open Analysis object")
    if not isinstance(num, numbers.Integral) or num < 1:
        raise ValueError("num must be a positive integer")
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")
    gif_target = _resolve_gif_target(save_gif)
    gif_frame_time = _check_gif_frame_time(gif_frame_time)

    # Not None means that an NSC ray trace, with these arguments, is run before the analysis at each step
    trace_kwargs: dict[str, Any] | None = None
    nsc_opsys = None
    if isinstance(analysis, BaseDetectorViewerAnalysis):
        # The data of a detector viewer comes from the last ray trace, so one is needed at each step
        nsc_opsys = analysis.opsys.infer_as("nsc")
        trace_kwargs = _check_ray_trace_kwargs(nsc_opsys, ray_trace_kwargs or {})
    elif ray_trace_kwargs is not None:
        raise TypeError(
            f"ray_trace_kwargs is only supported for detector viewer analyses, not for {type(analysis).__name__}."
        )

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    logger.info(
        f"Parameter '{param.name}' to be scanned across range [{a:~P}, {b:~P}] in {num} steps "
        f"(step size = {(b - a) / (num - 1):.3g~#P}), animating the results of analysis '{analysis.name}' at each step",
    )
    x_arr = Quantity(np.linspace(a.m, b.m, num), units)

    live: LiveFigure | None = None
    draw_kwargs = dict(plot_kwargs or {})

    initial_pvalue = param.value

    # The results of each step are only referenced within this function, so are freed as soon as it returns.
    def _run_step(x: Quantity):
        nonlocal live

        if trace_kwargs is not None:
            try:
                from ..results.outputs.tools.nsc_ray_trace import NscRayTraceZRDOutput

                trace_out = nsc_opsys.tools.run_nsc_ray_trace(**trace_kwargs)  # type: ignore
                if isinstance(trace_out, NscRayTraceZRDOutput):
                    kwargs["zrd_file"] = trace_out.zrd_file

            except Exception as ex:
                logger.error("Error occurred while running the NSC ray trace at '%s' = %s: %s", param.name, x, ex)
                return

        try:
            out = analysis.run(**kwargs)
        except Exception as ex:
            logger.error(
                "Error occurred while running analysis '%s' at '%s' = %s: %s",
                analysis.name,
                param.name,
                x,
                ex,
            )
            return

        if live is None:
            gif = gif_target
            if gif is True:
                gif = _make_gif_filepath(out.name or analysis.name, param.name)
            live = LiveFigure(
                fig,
                pause=pause,
                gif=gif if isinstance(gif, Path) else None,
                gif_frame_time=gif_frame_time,
            )

        delta_label = f"\nΔ{param.name} = {(x - initial_pvalue):.5g~#P}" if delta_mode else ""
        live.draw_frame(
            lambda f: out._animate_scan_hook(f, **draw_kwargs),
            label=f"{param.name} = {x:.5g~P}" + delta_label,
            header=out.header,
        )

    ended_early = False

    def _run_scanning_loop(pbar: Progress | None = None) -> None:
        nonlocal ended_early

        if pbar:
            ptask = pbar.add_task(f"Scanning {param.name}", total=num)

        for x in x_arr:
            if live is not None and not live.is_active:
                logger.info("The figure was closed, so the scan of parameter '%s' is ended early.", param.name)
                ended_early = True
                break

            if use_unsafe_param_setter:
                param.unsafe_set_value(x)
            else:
                param.value = x
            _run_step(x)

            if pbar:
                pbar.advance(ptask)  # pyright: ignore[reportPossiblyUnboundVariable]

    try:
        dur, _ = timed_op(
            _exec_scanning_block,
            param=param,
            scan_loop_func=_run_scanning_loop,
            show_progress=show_progress,
            temp_log_lvl=temp_log_lvl,
        )
    except BaseException:
        if live is not None:
            try:
                live.finish(block=False)
            except Exception as ex:
                logger.error("Could not finish the animation of parameter '%s': %s", param.name, ex)
        raise

    logger.info(f"{'Ended' if ended_early else 'Completed'} animated scan of parameter '{param.name}' in {dur:.3f~#P}")
    if live is not None:
        live.finish(block=block)


def _make_gif_filepath(description: str, param_name: str) -> Path:
    """Auto-generate the path of a GIF, in the working directory, animating the results with ``description``."""
    name = "".join(c if c.isalnum() or c in " _-" else "_" for c in f"{description} across {param_name}").rstrip()
    return Path(f"{name}.gif").resolve()


@overload
def animate_analysis_scan(
    analysis: "BaseDetectorViewerAnalysis",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    ray_trace_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None: ...


@overload
def animate_analysis_scan(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None: ...


@requires_package("matplotlib", opt_group="graphics", feature_name="live scan animation")
def animate_analysis_scan(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy,
    num: int = 50,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    ray_trace_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None:
    """Scan the specified parameter, showing a live animation of the results of ``analysis`` at each step.

    This is an on-demand view of how the results of ``analysis`` vary over a scan of ``param``. The
    given ``param`` is varied from ``[a, b]``, in ``num`` steps, with :meth:`.Analysis.run` called on
    ``analysis`` at each step. The results of each run are drawn on a figure as soon as they are
    available, such that the figure is animated during the scan. The current value of ``param`` is
    shown in the top-left corner of the figure.

    Unlike :func:`.scan_param_analysis`, the results are not stored, and nothing is returned. At each
    step, the results from the previous step are discarded, so that the memory used does not grow with
    the number of steps. If you need the results of the scan, then use :func:`.scan_param_analysis`
    instead. You can also record the animation as a GIF, using the ``save_gif`` argument.

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    .. note::

        The animation is drawn using the same functionality as the :meth:`.Output.plot` method
        of the results. An analysis whose results have no plotting functionality cannot be animated.
        If drawing the results of a step fails, then the error is raised, ending the scan. Closing
        the figure window also ends the scan, early, and is not an error.

    .. note::

        The data that a detector viewer analysis displays comes from the last NSC ray trace executed. So, if
        ``analysis`` is a detector viewer, then an NSC ray trace is run at each step, after setting the value of
        ``param`` and before running ``analysis``. The arguments of this ray trace are given by
        ``ray_trace_kwargs``, which is accepted only for detector viewer analyses. If the ray trace, or the analysis,
        fails at a step, then an error is logged and nothing is drawn for that step, but the scan continues. The
        ray trace is not re-run once the scan completes, so the detectors keep the data from its final step.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Start value for ``param``.

    b : :class:`pint.Quantity` | float | int | str
        Final value for ``param`` (inclusive).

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

    fig : :class:`matplotlib.figure.Figure` | None
        A pre-existing figure to animate the results on. All the axes already present in this figure are
        removed at each step of the scan. In a Jupyter notebook with an inline plotting backend, this
        figure is closed on completion of the scan, to avoid it being displayed a second time.

        Default: None, such that a new figure is created.

    pause : float
        Time, in seconds, to allow the figure window to process events after each frame is drawn.
        This is ignored when using an inline plotting backend in a Jupyter notebook.

        Default: 0.001

    block : bool
        Whether to keep the final frame displayed, and wait for the figure window to be closed by the user,
        on completion of the scan. This is ignored when in a Jupyter notebook.

        Default: True

    save_gif : pathlib.Path | str | bool
        Whether to save the animation as a looping GIF, written on completion of the scan. If a path, then
        this is the file to save to; a missing extension is replaced with ".gif", and any existing file is
        overwritten. If True, then the file is saved to the current working directory with an automatically
        generated name. This is the ``name`` of the results (which you can set through the keyword arguments
        forwarded to the ``run`` method of ``analysis``), or if they have none, the name of ``analysis``; followed
        by "across" and the name of ``param``. Characters other than letters, digits, spaces, hyphens and
        underscores are replaced with underscores.

        If you close the figure window during the scan, then the scan ends early and the frames recorded
        up until then are saved. The frames are rendered with the dpi of the figure, but at lower resolution
        if they would otherwise be more than 1280 pixels along their longest side, to keep the file size
        and memory use reasonable.

        Default: False, such that no GIF is saved.

    gif_frame_time : float
        Time, in seconds, that each frame is shown for in the saved GIF, so smaller values give a faster
        animation. This is rounded to the nearest 0.01 s, the resolution of the GIF format, and many GIF
        viewers play frames shorter than 0.02 s at a slower speed than requested. Ignored if ``save_gif``
        is not given.

        Default: 0.1

    plot_kwargs : dict[str, Any] | None
        Additional keyword arguments to forward to the function which draws the results at each step,
        e.g. the arguments of the :meth:`.Output.plot` method of the results.

        Default: None

    ray_trace_kwargs : dict[str, Any] | None
        Only applicable if ``analysis`` is a detector viewer. Keyword arguments to forward to
        :meth:`.NscSystemTools.run_nsc_ray_trace`, which is called at each step of the scan, for example
        ``{"num_rays_per_source": 100000}``. Unless this specifies otherwise, the ray trace is run with
        ``show_progress=False``, so that its progress bar does not clash with the progress bar of the scan.

        The ray trace should clear the detectors, as it does by default, so that the data from the previous
        step of the scan is not included in the results of the next.

        If the ray trace saves its rays to a ZRD file (via its ``rayfile`` argument), then ``analysis`` is run at
        each step with this file as its ``zrd_file``, so that it reads the data from the ray database, rather than
        from the detectors. This makes it possible to pass a ``ray_filter`` keyword argument.

        Default: None, such that the ray trace uses its default arguments.

    kwargs : Keyword Arguments
        Additional keyword arguments to forward to the ``run`` method of ``analysis``.

    Raises
    ------
    NotImplementedError
        If the results of ``analysis`` have no functionality for being drawn.

    TypeError
        If ``ray_trace_kwargs`` is given but ``analysis`` is not a detector viewer, or if it contains an
        argument which the NSC ray trace does not accept.

    ValueError
        If ``gif_frame_time`` is not positive.
    """
    _animate_analysis_scan_delegate(
        analysis,
        param,
        a,
        b,
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
        use_unsafe_param_setter=use_unsafe_param_setter,
        fig=fig,
        pause=pause,
        block=block,
        save_gif=save_gif,
        gif_frame_time=gif_frame_time,
        delta_mode=False,
        plot_kwargs=plot_kwargs,
        ray_trace_kwargs=ray_trace_kwargs,
        **kwargs,
    )


@overload
def animate_analysis_scan_delta(
    analysis: "BaseDetectorViewerAnalysis",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    ray_trace_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None: ...


@overload
def animate_analysis_scan_delta(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None: ...


@requires_package("matplotlib", opt_group="graphics", feature_name="live scan animation")
def animate_analysis_scan_delta(
    analysis: "Analysis[T_Out]",
    param: NumericParameter[T_NumericValueType],
    a: ConvertableToRealScalarQuantityTy,
    b: ConvertableToRealScalarQuantityTy | None = None,
    num: int = 51,
    show_progress: bool = False,
    temp_log_lvl: _TY_LOG_LEVELS | int | None = "WARNING",
    use_unsafe_param_setter: bool = False,
    fig: Optional["Figure"] = None,
    pause: float = 0.001,
    block: bool = True,
    save_gif: Path | str | bool = False,
    gif_frame_time: float = _GIF_DEFAULT_FRAME_TIME,
    plot_kwargs: dict[str, Any] | None = None,
    ray_trace_kwargs: dict[str, Any] | None = None,
    **kwargs,
) -> None:
    """Scan the specified parameter, deviated from its current value, showing a live animation of the results.

    This is the same as :func:`.animate_analysis_scan`, except that the range of the scan is specified
    relative to the current value of ``param``. The given ``param`` is varied from ``[x - a, x + b]``,
    in ``num`` steps, where ``x`` is the current value of ``param``. If ``b`` is not specified this is
    automatically set to ``a``, such that a symmetric scan around ``x`` is performed. The absolute value
    of ``param`` at each step, and its offset from ``x``, are shown in the top-left corner of the figure.

    Like :func:`.animate_analysis_scan`, the results are not stored and nothing is returned. Also like that
    function, if ``analysis`` is a detector viewer then an NSC ray trace is run at each step, before running
    ``analysis``, with the arguments given by ``ray_trace_kwargs``.

    The initial value for ``param`` is restored on completion, including if an exception is thrown
    during the scan.

    Parameters
    ----------
    analysis : :class:`.Analysis`
        An open analysis object to run at each step of the parameter scan.

    param : :class:`.NumericParameter`
        A parameter of the system to vary.

    a : :class:`pint.Quantity` | float | int | str
        Value subtracted from the initial ``param`` value to give the minimum scan value.

    b : :class:`pint.Quantity` | float | int | str | None
        Optional value added to the initial ``param`` value to give the maximum scan value. If not
        given this defaults to ``a``, such that a symmetric scan is performed.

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

    fig : :class:`matplotlib.figure.Figure` | None
        A pre-existing figure to animate the results on. All the axes already present in this figure are
        removed at each step of the scan. In a Jupyter notebook with an inline plotting backend, this
        figure is closed on completion of the scan, to avoid it being displayed a second time.

        Default: None, such that a new figure is created.

    pause : float
        Time, in seconds, to allow the figure window to process events after each frame is drawn.
        This is ignored when using an inline plotting backend in a Jupyter notebook.

        Default: 0.001

    block : bool
        Whether to keep the final frame displayed, and wait for the figure window to be closed by the user,
        on completion of the scan. This is ignored when in a Jupyter notebook.

        Default: True

    save_gif : pathlib.Path | str | bool
        Whether to save the animation as a looping GIF, written on completion of the scan. If a path, then
        this is the file to save to; a missing extension is replaced with ".gif", and any existing file is
        overwritten. If True, then the file is saved to the current working directory with an automatically
        generated name. This is the ``name`` of the results (which you can set through the keyword arguments
        forwarded to the ``run`` method of ``analysis``), or if they have none, the name of ``analysis``; followed
        by "across" and the name of ``param``. Characters other than letters, digits, spaces, hyphens and
        underscores are replaced with underscores.

        If you close the figure window during the scan, then the scan ends early and the frames recorded
        up until then are saved. The frames are rendered with the dpi of the figure, but at lower resolution
        if they would otherwise be more than 1280 pixels along their longest side, to keep the file size
        and memory use reasonable.

        Default: False, such that no GIF is saved.

    gif_frame_time : float
        Time, in seconds, that each frame is shown for in the saved GIF, so smaller values give a faster
        animation. This is rounded to the nearest 0.01 s, the resolution of the GIF format, and many GIF
        viewers play frames shorter than 0.02 s at a slower speed than requested. Ignored if ``save_gif``
        is not given.

        Default: 0.1

    plot_kwargs : dict[str, Any] | None
        Additional keyword arguments to forward to the function which draws the results at each step,
        e.g. the arguments of the :meth:`.Output.plot` method of the results.

        Default: None

    ray_trace_kwargs : dict[str, Any] | None
        Only applicable if ``analysis`` is a detector viewer. Keyword arguments to forward to
        :meth:`.NscSystemTools.run_nsc_ray_trace`, which is called at each step of the scan, for example
        ``{"num_rays_per_source": 100000}``. Unless this specifies otherwise, the ray trace is run with
        ``show_progress=False``, so that its progress bar does not clash with the progress bar of the scan.

        The ray trace should clear the detectors, as it does by default, so that the data from the previous
        step of the scan is not included in the results of the next.

        If the ray trace saves its rays to a ZRD file (via its ``rayfile`` argument), then ``analysis`` is run at
        each step with this file as its ``zrd_file``, so that it reads the data from the ray database, rather than
        from the detectors. This makes it possible to pass a ``ray_filter`` keyword argument.

        Default: None, such that the ray trace uses its default arguments.

    kwargs : Keyword Arguments
        Additional keyword arguments to forward to the ``run`` method of ``analysis``.

    Raises
    ------
    NotImplementedError
        If the results of ``analysis`` have no functionality for being drawn.

    TypeError
        If ``ray_trace_kwargs`` is given but ``analysis`` is not a detector viewer, or if it contains an
        argument which the NSC ray trace does not accept.

    ValueError
        If ``gif_frame_time`` is not positive.
    """
    if not isinstance(param, NumericParameter):
        raise TypeError("param must be a NumericParameter object")

    if b is None:  # do a symmetric scan
        b = a

    units = param._get_units()
    a = to_quantity(a, units)
    b = to_quantity(b, units)
    _animate_analysis_scan_delegate(
        analysis,
        param,
        cast(RealQuantityTy, param.value - a),
        cast(RealQuantityTy, param.value + b),
        num=num,
        show_progress=show_progress,
        temp_log_lvl=temp_log_lvl,
        use_unsafe_param_setter=use_unsafe_param_setter,
        fig=fig,
        pause=pause,
        block=block,
        save_gif=save_gif,
        gif_frame_time=gif_frame_time,
        delta_mode=True,
        plot_kwargs=plot_kwargs,
        ray_trace_kwargs=ray_trace_kwargs,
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
