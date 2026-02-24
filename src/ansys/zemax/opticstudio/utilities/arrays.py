"""Numerical array utility functions."""

from typing import TYPE_CHECKING, Any

import numpy as np
import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from .. import Quantity, Unit
from ._type_aliases import AnyArrayTy, RealArrayQuantityTy, RealArrayTy, StructArrayTy
from .units import value_magnitude

if TYPE_CHECKING:
    from rich.console import OverflowMethod as _rich_OverflowMethod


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
    title: str | None = None,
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

    table = _rich_Table(title=title, **kwargs)
    columns: list[RealArrayTy | RealArrayQuantityTy] = []
    for name in names:
        col = arr[name]
        columns.append(col)
        table.add_column(_format_rich_table_header(name, col), justify="right", overflow=overflow)

    for i in range(arr.shape[0]):
        row: list[_rich_Text] = []
        for col in columns:
            val = col[i]  # pyright: ignore[reportIndexIssue]
            vm = value_magnitude(val)
            row.append(_rich_Text(f"{vm:{double_fmt}}"))
        table.add_row(*row)

    if show:
        rich.print(table)

    return table
