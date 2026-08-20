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

"""Numerical array utility functions."""

from enum import Enum
import logging
from typing import TYPE_CHECKING, Any, Optional

import numpy as np
import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity, Unit
from ..env import get_current_theme
from ._type_aliases import AnyArrayTy, RealArrayQuantityTy, RealArrayTy, StructArrayTy
from .plotting import _init_graphics_for_rich_tabulation
from .units import value_magnitude

if TYPE_CHECKING:
    from rich.console import OverflowMethod as _rich_OverflowMethod

logger = logging.getLogger(__name__)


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


def rich_tabulate_array(
    arr: StructArrayTy,
    title: Optional[str] = None,
    column_name_overrides: Optional[dict[str, str]] = None,
    apply_cmap: Optional[str | dict[str, str]] = "auto",
    overflow: "_rich_OverflowMethod" = "fold",
    show: bool = True,
    double_fmt: str = ".5g",
    **kwargs,
) -> _rich_Table:
    """Create a rich table from a structured array.

    Parameters
    ----------
    arr : :class:`numpy.ndarray`
        Structured array to tabulate.

    title : str, optional
        Title for the table.

        Default: None

    apply_cmap : str or dict, optional
        Colormap to apply to numeric columns. Can be a single colormap name or a dictionary
        mapping column names to colormap names.

        Default: "auto", which uses a default colormap based on the current theme.

    overflow : str, optional
        The overflow handling method for each table column.

        Default: "fold"

    show : bool, optional
        Whether to immediately display the table using :func:`rich.print`.

        Default: True

    double_fmt : str, optional
        Format specifier for floating point values in the table.

        Default: ".5g"

    kwargs
        Additional keyword arguments to pass to the :class:`rich.table.Table` constructor.

    Returns
    -------
    table : :class:`rich.table.Table`
        The generated rich table object.
    """
    if apply_cmap is not None:
        if not _init_graphics_for_rich_tabulation():
            apply_cmap = None
    default_cmap = "cet_cwr" if get_current_theme(default="dark") == "dark" else "cet_bkr"
    if apply_cmap == "auto":
        apply_cmap = default_cmap

    def _format_rich_table_header(header: str, value: Any) -> str:
        from .data import _default_name_format

        header = _default_name_format(header)
        if isinstance(value, Quantity) and value.units != Unit(""):
            return rf"{header} \[{value.units:~P}]"
        return header

    names = arr.dtype.names
    if names is None:
        raise ValueError("Input array must be a structured array with named fields.")

    kwargs.setdefault("box", _rich_Box.SIMPLE)

    if column_name_overrides is None:
        column_name_overrides = {}

    table = _rich_Table(title=title, **kwargs)
    columns: dict[str, RealArrayTy | RealArrayQuantityTy] = {}
    var_limits: dict[str, tuple[float, float]] = {}
    for name in names:
        col = arr[name]
        columns[name] = col
        table.add_column(
            _format_rich_table_header(column_name_overrides.get(name, name), col),
            justify="right",
            overflow=overflow,
        )

        if apply_cmap is not None:
            col = value_magnitude(col)
            if col.dtype.kind not in ("i", "u", "f", "c"):
                continue
            if col.dtype.kind == "c":
                col = np.abs(col)

            finite_col = col[np.isfinite(col)]
            if finite_col.size > 0:
                var_limits[name] = (finite_col.min(), finite_col.max())

    for i in range(arr.shape[0]):
        row: list[_rich_Text] = []
        for name, col in columns.items():
            val = col[i]  # pyright: ignore[reportIndexIssue]
            vm = value_magnitude(val)

            style = ""
            if apply_cmap is not None and name in var_limits:
                from matplotlib.colors import LinearSegmentedColormap
                import matplotlib.pyplot as plt

                if isinstance(vm, complex):
                    vm_ = np.abs(vm)
                else:
                    vm_ = vm

                vmin, vmax = var_limits[name]
                if np.isfinite(vm_) and vmin < vmax:
                    if isinstance(apply_cmap, str):
                        cmap_name = apply_cmap
                    else:
                        cmap_name = apply_cmap.get(name, "cet_CET_CBD1")

                    try:
                        full_cmap = plt.get_cmap(cmap_name)
                    except ValueError:
                        full_cmap = plt.get_cmap()
                        logger.warning(
                            "Colormap '%s' is not recognized by matplotlib, falling "
                            "back to default colormap instead.",
                            cmap_name,
                        )

                    cmap = LinearSegmentedColormap.from_list(
                        f"{full_cmap.name}_trunc",
                        full_cmap(np.linspace(0.1, 0.9, full_cmap.N)),
                    )
                    norm_vm = (vm_ - vmin) / (vmax - vmin)
                    r, g, b = cmap(norm_vm, bytes=True)[:3]
                    style = f"rgb({r},{g},{b})"

            if isinstance(val, Enum):
                row.append(_rich_Text(f"{val.name}", style=style))
            elif isinstance(val, complex):
                row.append(_rich_Text(f"{vm:{double_fmt}} + {val.imag:{double_fmt}}j", style=style))
            else:
                row.append(_rich_Text(f"{vm:{double_fmt}}", style=style))
        table.add_row(*row)

    if show:
        rich.print(table)

    return table
