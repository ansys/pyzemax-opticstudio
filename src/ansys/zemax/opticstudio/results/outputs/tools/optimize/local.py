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

"""Result classes for Local Optimization tool executions."""

from dataclasses import dataclass
import logging
import math
from typing import TYPE_CHECKING, Literal, Optional, Union

import rich
from rich import box as _rich_Box
from rich.table import Table as _rich_Table
from rich.text import Text as _rich_Text

from ..... import Unit
from ....._typing import TypeVar
from .....enums.parameters import ParameterCategory
from .....enums.tools import ToolType
from .....env import get_current_theme
from .....utilities._type_aliases import ParameterValueTy
from .....utilities.plotting import _init_graphics_for_rich_tabulation
from .....utilities.strings import quoted
from .....utilities.units import value_magnitude
from ...base import BaseExecMetadata
from ..generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.colors import Colormap
    from rich.console import OverflowMethod as _rich_OverflowMethod

    from .....parameter import Parameter

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class BaseLocalOptimizationExecMetadata(BaseExecMetadata):
    """Local type optimization execution metadata."""

    initial_merit_function: float
    """Value of the merit function before the local optimization."""
    final_merit_function: float
    """Value of the merit function after the local optimization."""
    algorithm: str
    """Name of the local optimization algorithm used."""
    num_targets: int
    """Number of targets considered during the local optimization."""
    num_variables: int
    """Number of variables considered during the local optimization."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_targets": "Number of Targets",
        "num_variables": "Number of Variables",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "algorithm": lambda v: quoted(v.title()),
    }


T_LocalOptExecMetadata = TypeVar("T_LocalOptExecMetadata", bound=BaseLocalOptimizationExecMetadata)


class BaseLocalOptimizationOutput(ToolOutput[T_LocalOptExecMetadata]):
    """Results from the execution of :meth:`.LocalOptimizationTool.run`."""

    def __init__(
        self,
        tool_type: Literal[ToolType.LocalOptimization, ToolType.HammerOptimization],
        metadata: T_LocalOptExecMetadata,
        variables: dict["Parameter", tuple[ParameterValueTy, ParameterValueTy]],
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(tool_type, metadata, *args, **kwargs)
        self.__variables = variables

    @property
    def improvement_factor(self) -> float:
        """Get the improvement factor of the merit function."""
        return self.metadata.initial_merit_function / self.metadata.final_merit_function

    @property
    def variables(self) -> dict["Parameter", tuple[ParameterValueTy, ParameterValueTy]]:
        """Get the variables and their initial and final values."""
        return self.__variables

    def tabulate(
        self,
        apply_cmap: Optional[Union[str, "Colormap"]] = "auto",
        overflow: "_rich_OverflowMethod" = "fold",
        show: bool = True,
        double_fmt: str = ".5g",
        **kwargs,
    ) -> dict[ParameterCategory, _rich_Table]:
        """Create rich tables showing changes in variable values due to local optimization.

        Parameters
        ----------
        apply_cmap : str | :class:`matplotlib.colors.Colormap` | "auto"
            Colormap to apply for showing percentage change in variable values. Set to
            None to disable colormap application.

            Default: "auto", such that the colormap is automatically chosen based on the current theme.

        overflow : {"fold", "crop", "ellipsis", "ignore"}
            The overflow handling method for each table column.

            Default: "fold"

        show : bool
            Whether to display the table(s) immediately.

            Default: True

        double_fmt : str
            Format string for floating-point values.

            Default: ".5g"

        **kwargs : Keyword Arguments
            Additional keyword arguments passed to the table constructor.

        Returns
        -------
        tables : dict[:class:`.ParameterCategory`, :class:`rich.table.Table`]
            The rich table objects, grouped by parameter category.
        """
        if apply_cmap is not None:
            if not _init_graphics_for_rich_tabulation():
                apply_cmap = None
        default_cmap = "cet_bkr" if get_current_theme(default="dark") == "dark" else "cet_cwr"
        if apply_cmap == "auto":
            apply_cmap = default_cmap

        def _get_parameter_unit(parameter: "Parameter"):
            get_units = getattr(parameter, "_get_units", None)
            if get_units is None:
                return Unit("")
            return get_units()

        def _format_parameter_name(parameter: "Parameter", unit) -> str:
            if unit == Unit(""):
                return parameter.name
            return f"{parameter.name} [{unit:~P}]"

        def _format_value_cell(value: ParameterValueTy) -> str:
            vm = value_magnitude(value)
            if isinstance(vm, str):
                return vm
            return f"{vm:{double_fmt}}"

        variables = [(parameter, values) for parameter, values in self.variables.items()]

        rows: list[tuple[ParameterCategory, "Parameter", ParameterValueTy, ParameterValueTy, Unit, float | None]] = []
        for parameter, (initial_value, final_value) in variables:
            initial_vm = value_magnitude(initial_value)
            final_vm = value_magnitude(final_value)
            pct_change = None
            if not isinstance(initial_vm, str) and not isinstance(final_vm, str) and initial_vm != 0:
                candidate_pct_change = 100 * (final_vm - initial_vm) / initial_vm
                if math.isfinite(candidate_pct_change):
                    pct_change = candidate_pct_change

            rows.append(
                (parameter.category, parameter, initial_value, final_value, _get_parameter_unit(parameter), pct_change)
            )

        max_abs_pct_change: dict[ParameterCategory, float] = {}
        for category, *_, pct_change in rows:
            if pct_change:
                max_abs_pct_change[category] = max(max_abs_pct_change.get(category, 0), abs(pct_change))

        cmap = None
        if apply_cmap is not None and any(max_abs_pct_change.values()):
            import matplotlib.pyplot as plt

            try:
                cmap = plt.get_cmap(apply_cmap) if isinstance(apply_cmap, str) else apply_cmap
            except ValueError:
                cmap = plt.get_cmap()
                logger.warning(
                    "Colormap '%s' is not recognized by matplotlib, falling back to default colormap instead.",
                    apply_cmap,
                )

        def _row_style(category: ParameterCategory, pct_change: float | None) -> str:
            category_max_abs_pct_change = max_abs_pct_change.get(category, 0)
            if cmap is None or pct_change is None or pct_change == 0 or category_max_abs_pct_change == 0:
                return ""

            norm_change = pct_change / category_max_abs_pct_change
            r, g, b = cmap(0.5 + 0.4 * norm_change, bytes=True)[:3]
            return f"on rgb({r},{g},{b})"

        kwargs.setdefault("box", _rich_Box.SIMPLE)

        tables: dict[ParameterCategory, _rich_Table] = {}
        for category, parameter, initial_value, final_value, unit, pct_change in rows:
            if category not in tables:
                table = _rich_Table(title=f"Changes in {category.name} variables", **kwargs)
                table.add_column("Parameter name", overflow=overflow)
                table.add_column("Initial value", justify="right", overflow=overflow)
                table.add_column("Final value", justify="right", overflow=overflow)
                table.add_column("Change (%)", justify="right", overflow=overflow)
                tables[category] = table

            tables[category].add_row(
                _rich_Text(_format_parameter_name(parameter, unit)),
                _rich_Text(_format_value_cell(initial_value)),
                _rich_Text(_format_value_cell(final_value)),
                _rich_Text("" if pct_change is None else f"{pct_change:{double_fmt}}"),
                style=_row_style(category, pct_change),
            )

        if show:
            for table in tables.values():
                rich.print(table)

        return tables


@dataclass(frozen=True, eq=False)
class LocalOptimizationExecMetadata(BaseLocalOptimizationExecMetadata):
    """Local optimization execution metadata."""

    cycles: str
    """Number / type of optimization cycles performed during the local optimization."""

    _value_formatter = {
        **BaseLocalOptimizationExecMetadata._value_formatter,
        "cycles": quoted,
    }


class LocalOptimizationOutput(BaseLocalOptimizationOutput[LocalOptimizationExecMetadata]):
    """Results from the execution of :meth:`.LocalOptimizationTool.run`."""

    def __init__(
        self,
        metadata: LocalOptimizationExecMetadata,
        variables: dict["Parameter", tuple[ParameterValueTy, ParameterValueTy]],
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(ToolType.LocalOptimization, metadata, variables=variables, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Local Optimization Execution"


@dataclass(frozen=True, eq=False)
class HammerOptimizationExecMetadata(BaseLocalOptimizationExecMetadata):
    """Hammer optimization execution metadata."""

    num_systems_evaluated: int
    """Number of optical systems evaluated during the hammer optimization."""

    _name_formatter = {
        **BaseLocalOptimizationExecMetadata._name_formatter,
        "num_systems_evaluated": "Systems Evaluated",
    }


class HammerOptimizationOutput(BaseLocalOptimizationOutput[HammerOptimizationExecMetadata]):
    """Results from the execution of :meth:`.HammerOptimizationTool.run`."""

    def __init__(
        self,
        metadata: HammerOptimizationExecMetadata,
        variables: dict["Parameter", tuple[ParameterValueTy, ParameterValueTy]],
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        super().__init__(ToolType.HammerOptimization, metadata, variables=variables, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Hammer Optimization Execution"
