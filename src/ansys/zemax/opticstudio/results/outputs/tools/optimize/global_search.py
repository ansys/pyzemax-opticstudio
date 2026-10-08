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

"""Result classes for Global Search Optimization tool executions."""

from collections.abc import Callable
from dataclasses import dataclass, fields
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Generator, Literal, Union, overload

import numpy as np
from pint.facets.plain import PlainUnit
from rich.progress import Progress
from rich.table import Table as _rich_Table

from ..... import Quantity, Unit
from .....enums.tools import ToolType
from .....env import tighten_log_level
from .....utilities._type_aliases import (
    AnyArrayTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    Int32ArrayTy,
    ParameterValueTy,
    StructArrayTy,
)
from .....utilities.arrays import rich_tabulate_array
from .....utilities.data import BaseFrozenData
from .....utilities.misc import random_system_name
from .....utilities.strings import quoted
from .....utilities.units import to_quantity, value_magnitude
from ...base import BaseExecMetadata
from ..generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.figure import Figure
    from pyvista import Plotter

    from .....opsys import OpticalSystem
    from .....opsys.nsc import NscSystem
    from .....opsys.seq import SeqSystem
    from .....parameter import Parameter

logger = logging.getLogger(__name__)

_TY_FILTERING_LEVEL = Literal["off", "low", "medium", "high", "very high"]


@dataclass(frozen=True, eq=False)
class GlobalSearchDesignCandidate(BaseFrozenData):
    """A design candidate saved during a global search optimization execution."""

    design_number: np.int32
    """The design number of the candidate (starting from 1)."""
    merit: np.float64
    """The merit function value of the design candidate."""
    efl: DoubleQuantityTy
    """The effective focal length of the design candidate."""
    real_wfnum: np.float64
    """The real working f/# of the design candidate."""
    parax_im_height: DoubleQuantityTy
    """The paraxial image height of the design candidate."""
    weighted_rms_spot: DoubleQuantityTy
    """The weighted RMS spot size of the design candidate."""

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "efl": "Effective Focal Length",
        "real_wfnum": "Real Working f/#",
        "parax_im_height": "Paraxial Image Height",
        "weighted_rms_spot": "Weighted RMS Spot Size",
    }

    @classmethod
    def get_dtype(cls, quantity_as_float: bool = False) -> np.dtype:
        """Get the structured array dtype for the design candidate data.

        Parameters
        ----------
        quantity_as_float : bool
            Whether to represent quantities as floats instead of Quantity objects.

            Default: False

        Returns
        -------
        dtype : np.dtype
            The structured array dtype for the design candidate data.
        """
        return np.dtype(
            [(f.name, np.float64 if quantity_as_float and f.type is DoubleQuantityTy else f.type) for f in fields(cls)]
        )


class StructuredGlobalSearchDesignCandidateArray(np.ndarray):
    """Structured array of design candidate design data."""

    def __new__(cls, input_array: StructArrayTy, units_map: dict[str, PlainUnit]):
        """Create a new structured array of design candidate design data."""
        obj = np.asarray(input_array).view(cls)
        obj._units_map = units_map
        return obj

    def __array_finalize__(self, obj):
        """Finalize the structured array of design candidate design data."""
        if obj is None:
            return
        self._units_map = getattr(obj, "_units_map", {})

    # fmt: off
    @overload
    def __getitem__(self, index: int) -> GlobalSearchDesignCandidate: ...
    @overload
    def __getitem__(self, index: slice) -> "StructuredGlobalSearchDesignCandidateArray": ...
    @overload
    def __getitem__(self, index: AnyArrayTy) -> "StructuredGlobalSearchDesignCandidateArray": ...
    @overload
    def __getitem__(self, index: Literal["design_number"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, index: Literal["merit", "real_wfnum"]) -> DoubleArrayTy: ...
    @overload
    def __getitem__(self, index: Literal["efl", "parax_im_height", "weighted_rms_spot"]) -> DoubleArrayQuantityTy: ...
    # fmt: on

    def __getitem__(self, index):  # type: ignore
        """Get an item from the structured array, with appropriate type conversion.

        Parameters
        ----------
        index : int | slice | array-like | {"design_number", "merit", "real_wfnum",
            "efl", "parax_im_height", "weighted_rms_spot"}
            The index of the item to retrieve. Can be an integer, slice, array-like of indices, or the name of a field.

        Returns
        -------
        :class:`.GlobalSearchDesignCandidate` | :class:`.StructuredGlobalSearchDesignCandidateArray`
            | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The retrieved item, with appropriate type conversion based on the index.
        """
        x = super().__getitem__(index)
        if isinstance(index, int):
            return GlobalSearchDesignCandidate(
                *(
                    to_quantity(v, self._units_map[name]) if name in self._units_map else v
                    for v, name in zip(x, self.dtype.names)  # pyright: ignore[reportArgumentType]
                )
            )
        if isinstance(index, str):
            x = np.asarray(x)
            if units := self._units_map.get(index):
                x = Quantity(x, units)
        return x

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Tabulate the structured array of design candidate design data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(
            self,
            title=title or "Global Search Design Candidates",
            column_name_overrides=GlobalSearchDesignCandidate._name_formatter,
            show=show,
            double_fmt=double_fmt,
            **kwargs,
        )


class GlobalSearchDesignCandidatesViewer:
    """A viewer for designs saved during a global search optimization execution.

    This class provides a lazy-loading iteration pattern for accessing designs on-demand, enabling efficient
    memory usage and convenient access to each design candidate. It also provides methods for automatically
    comparing design images and models.
    """

    def __init__(
        self,
        folder: Path,
        instance_id: int,
        filtering_level: _TY_FILTERING_LEVEL | None = None,
        min_design: int = 1,
        max_design: int | None = None,
    ):
        """Initialize the viewer."""
        self._folder = folder
        self._instance_id = instance_id

        if filtering_level is not None:
            from .....tools.optimize.global_search import GlobalSearchOptimizationTool

            if not GlobalSearchOptimizationTool._setting_metadata["filtering"].is_supported:
                logger.warning(
                    "Filtering level is not supported in this version of OpticStudio. Ignoring "
                    "the provided filtering level."
                )
                filtering_level = None
        self._filtering_level: _TY_FILTERING_LEVEL | None = filtering_level

        if self.filtering_level is None:
            self._pattern = f"GLOPT_{self._instance_id:0>4d}_*.zmx"
        else:
            levels = ["off", "low", "medium", "high", "very high"]
            self._pattern = f"GLOPT_L{levels.index(self.filtering_level)}_{self._instance_id:0>4d}_*.zmx"

        files = sorted(self._folder.glob(self._pattern))
        self._design_files = files[min_design - 1 : max_design if max_design is not None else len(files)]

    def __iter__(self) -> Generator[Union["SeqSystem", "NscSystem"], None, None]:
        """Iterate over the designs saved during the global search optimization."""
        from .....launcher import get_zos

        zos = get_zos()
        with zos.make_new_system("seq", name=random_system_name()) as opsys:
            for n in range(1, len(self._design_files) + 1):
                yield self.load_design(n, opsys=opsys)

    def __len__(self) -> int:
        """Get the number of designs saved during the global search optimization."""
        return len(self._design_files)

    @property
    def design_paths(self) -> list[Path]:
        """Get the paths of the designs saved during the global search optimization."""
        return self._design_files

    @property
    def filtering_level(self) -> _TY_FILTERING_LEVEL | None:
        """Get the filtering level used during the global search optimization."""
        return self._filtering_level

    @property
    def num_designs(self) -> int:
        """Get the number of designs saved during the global search optimization."""
        return len(self._design_files)

    def merit_of_design(self, n: int) -> float:
        """Get the merit function value of a design saved during the global search optimization.

        Parameters
        ----------
        n : int
            The index of the design to retrieve. Must be between 1 and the number of designs saved.

        Returns
        -------
        merit : float
            The merit function value of the design.
        """
        with tighten_log_level("WARNING"):
            with self.load_new_design(n) as opsys:
                return opsys.calculate_merit_function()

    def path_of_design(self, n: int) -> Path:
        """Get the path of a design saved during the global search optimization.

        Parameters
        ----------
        n : int
            The index of the design to retrieve. Must be between 1 and the number of designs saved.

        Returns
        -------
        path : pathlib.Path
            The path of the design file.
        """
        if n < 1 or n > len(self._design_files):
            raise ValueError(f"Design index must be between 1 and {len(self._design_files)}, but got {n}.")
        return self._design_files[n - 1]

    def process(
        self,
        num: int | None = None,
        show_progress: bool = True,
    ) -> StructuredGlobalSearchDesignCandidateArray:
        """Process the designs saved during the global search optimization into a structured array.

        Parameters
        ----------
        num : int | None
            The number of designs to process. If None, all designs are processed.

            Default: None

        show_progress : bool
            Whether to show a progress bar while processing the designs.

            Default: True

        Returns
        -------
        designs : :class:`.StructuredGlobalSearchDesignCandidateArray`
            A structured array of design candidate design data.
        """
        from .....opsys.seq import SeqSystem

        units_map = {}
        with tighten_log_level("WARNING"):
            num_designs = num if num is not None else self.num_designs
            arr: StructArrayTy = np.zeros(
                num_designs, dtype=GlobalSearchDesignCandidate.get_dtype(quantity_as_float=True)
            )

            with Progress(transient=True, disable=not show_progress) as bar:
                prog_task = bar.add_task("Processing designs...", total=num_designs)

                for i, opsys in enumerate(self):
                    if i >= num_designs:
                        break

                    if isinstance(opsys, SeqSystem):
                        first_order_data = opsys.first_order_data
                        efl = first_order_data.efl
                        real_wfnum = first_order_data.real_wfnum
                        pih = first_order_data.parax_im_height

                        try:
                            rms_spot = opsys.analyses.run_standard_spot(ray_density=24).weighted_rms_spot_size
                        except Exception:
                            rms_spot = None
                    else:
                        efl = real_wfnum = pih = None
                        rms_spot = None

                    if i == 0:
                        lens_units = opsys.lens_units
                        units_map["efl"] = efl.units if efl is not None else lens_units
                        units_map["parax_im_height"] = pih.units if pih is not None else lens_units
                        units_map["weighted_rms_spot"] = rms_spot.units if rms_spot is not None else Unit("um")

                    arr[i] = (
                        i + 1,
                        self.merit_of_design(i + 1),
                        to_quantity(efl if efl is not None else np.nan, units=units_map["efl"]).m,
                        value_magnitude(real_wfnum) if real_wfnum is not None else np.nan,
                        to_quantity(pih if pih is not None else np.nan, units=units_map["parax_im_height"]).m,
                        to_quantity(
                            rms_spot if rms_spot is not None else np.nan, units=units_map["weighted_rms_spot"]
                        ).m,
                    )

                    if show_progress:
                        bar.update(prog_task, advance=1)

        return StructuredGlobalSearchDesignCandidateArray(arr, units_map=units_map)

    def load_design(self, n: int, opsys: Union["SeqSystem", "NscSystem"]) -> Union["SeqSystem", "NscSystem"]:
        """Load a design saved during the global search optimization into an existing system.

        Parameters
        ----------
        n : int
            The index of the design to load. Must be between 1 and the number of designs saved.

        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The system to load the design into.

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The system with the design loaded.
        """
        from .....launcher import get_zos

        path = self.path_of_design(n)
        zos = get_zos()
        return zos.load(path, opsys=opsys)

    def load_new_design(self, n: int, name: str | None = None) -> Union["SeqSystem", "NscSystem"]:
        """Load a design saved during the global search optimization as a new system.

        Parameters
        ----------
        n : int
            The index of the design to load. Must be between 1 and the number of designs saved.

        name : str | None
            The name of the new system. If not provided, a default name will be generated.

            Default: None

        Returns
        -------
        opsys : :class:`.SeqSystem` | :class:`.NscSystem`
            The loaded design as a new system.
        """
        from .....launcher import get_zos

        path = self.path_of_design(n)
        zos = get_zos()
        return zos.load_new_system(path, name=name or f"Global Search Design {n:0>3d}")

    def compare_design_images(
        self,
        mode: Literal["cross-section", "3d layout", "shaded model"],
        max_designs: int = 10,
        nrows: int = 2,
        custom_titler: Callable[[int, "OpticalSystem"], str] | None = None,
        show: bool = True,
        show_progress: bool = True,
    ) -> "Figure":
        """Compare the images of designs saved during the global search optimization.

        Parameters
        ----------
        mode : {"cross-section", "3d layout", "shaded model"}
            The mode in which to export the design file images.

            Note that if "cross-section" is specified, and any design files are non-sequential, the function will
            automatically switch to "3d layout" mode for those designs, as cross-section images are not supported for
            non-sequential systems.

        max_designs : int
            The maximum number of designs to display.

            Default: 10

        nrows : int
            The number of rows in the display grid.

            Default: 2

        custom_titler : Callable[[int, :class:`.OpticalSystem`], str] | None
            A function that takes the design index and the optical system and returns a custom title
            string for the subplot.

            Default: None, which uses the default titler that includes the design number, merit and first-order data.

        show : bool
            Whether to immediately display the images.

            Default: True

        Returns
        -------
        :class:`matplotlib.figure.Figure`
            The matplotlib figure object containing the drawn designs.
        """
        from .....visualize import _default_titler, static_draw_design_files

        if custom_titler is None:

            def _titler(n: int, opsys: "OpticalSystem") -> str:
                default_title = _default_titler(n, opsys)
                if first_order_data := getattr(opsys, "first_order_data", None):
                    first_order_data.toggle_compact_str(True)
                    return f"{default_title}\n{first_order_data}"
                return default_title

            custom_titler = _titler

        return static_draw_design_files(
            self._folder,
            mode=mode,
            file_pattern=self._pattern,
            max_designs=min(max_designs, self.num_designs),
            nrows=nrows,
            titler=custom_titler,
            header="Global Search Optimization Designs",
            show=show,
            show_progress=show_progress,
        )

    def compare_design_models(
        self,
        max_designs: int = 6,
        nrows: int = 2,
        custom_titler: Callable[[int, "OpticalSystem"], str] | None = None,
        link_views: bool = True,
        show: bool = True,
        show_progress: bool = True,
        **kwargs,
    ) -> "Plotter":
        """Compare the 3D models of designs saved during the global search optimization.

        .. note::

            This function will typically be much slower than :meth:`.compare_design_images`, as it will render
            the full 3D layout of each design using PyVista - providing fully interactive 3D visualizations at the
            cost of performance. If you only need quick static images of the designs, consider using
            :meth:`.compare_design_images` instead.

        Parameters
        ----------
        max_designs : int
            The maximum number of designs to draw.

            Default: 6

        nrows : int
            The number of rows in the grid layout.

            Default: 2

        custom_titler : Callable[[int, :class:`.OpticalSystem`], str] | None
            A function that takes the index of the design and the system object, and returns a title
            string for the subplot.

            Default: None, which uses the default titler that includes the design number, merit and first-order data.

        link_views : bool
            Whether to link the views of the subplots, so that they rotate and zoom together.

            Default: True

        show : bool
            Whether to show the plotter after drawing the designs.

            Default: True

        **kwargs
            Additional keyword arguments to pass to the :meth:`.SeqSystem.draw` or
            :meth:`.NscSystem.draw` method calls.

        Returns
        -------
        :class:`pyvista.Plotter`
            The PyVista plotter object containing the drawn designs.
        """
        from .....visualize import _default_titler, draw_design_files

        if custom_titler is None:

            def _titler(n: int, opsys: "OpticalSystem") -> str:
                default_title = _default_titler(n, opsys)
                if first_order_data := getattr(opsys, "first_order_data", None):
                    first_order_data.toggle_compact_str(True)
                    return f"{default_title}\n{first_order_data}"
                return default_title

            custom_titler = _titler

        return draw_design_files(
            self._folder,
            max_designs=min(max_designs, self.num_designs),
            nrows=nrows,
            titler=custom_titler,
            link_views=link_views,
            file_pattern=self._pattern,
            show=show,
            show_progress=show_progress,
            **kwargs,
        )


@dataclass(frozen=True, eq=False)
class GlobalSearchOptimizationExecMetadata(BaseExecMetadata):
    """Global search optimization execution metadata."""

    num_designs_saved: int
    """Number of designs saved during the global search optimization."""
    designs_path: Path
    """Path to the folder containing the saved designs."""
    filtering_level: _TY_FILTERING_LEVEL | None
    """Filtering level applied during the global search optimization."""
    initial_merit_function: float
    """Initial merit function value before the global search optimization."""
    local_algorithm: str
    """Local optimization algorithm used during the global search optimization."""
    num_targets: int
    """Number of targets considered during the global search optimization."""
    num_variables: int
    """Number of variables considered during the global search optimization."""
    num_systems_evaluated: int
    """Number of optical systems evaluated during the global search optimization."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_targets": "Number of Targets",
        "num_variables": "Number of Variables",
        "num_designs_saved": "Designs Saved",
        "num_systems_evaluated": "Systems Evaluated",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "designs_path": quoted,
        "filtering_level": lambda v: quoted(v.title()) if v is not None else None,
        "local_algorithm": lambda v: quoted(v.title()),
    }


class GlobalSearchOptimizationOutput(
    ToolOutput[GlobalSearchOptimizationExecMetadata],
    GlobalSearchDesignCandidatesViewer,
):
    """Results from the execution of :meth:`.GlobalSearchOptimizationTool.run`."""

    def __init__(
        self,
        metadata: GlobalSearchOptimizationExecMetadata,
        variables: dict["Parameter", ParameterValueTy],
        design_merits: DoubleArrayTy,
        *args,
        **kwargs,
    ):
        """Initialize the output."""
        from .....launcher import get_zos

        ToolOutput.__init__(self, ToolType.GlobalOptimization, metadata, *args, **kwargs)
        GlobalSearchDesignCandidatesViewer.__init__(
            self,
            metadata.designs_path,
            instance_id=get_zos().metadata.instance_id,
            filtering_level=metadata.filtering_level,
            max_design=metadata.num_designs_saved,
        )
        self.__variables = variables
        self.__design_merits: DoubleArrayTy = np.asarray(design_merits, dtype=float)

    @property
    def design_merits(self) -> DoubleArrayTy:
        """Get the merit function values of the designs saved during the global search optimization."""
        return self.__design_merits

    @property
    def variables(self) -> dict["Parameter", ParameterValueTy]:
        """Get the variables and their initial values."""
        return self.__variables

    def merit_of_design(self, n: int) -> float:
        """Get the merit function value of a design saved during the global search optimization.

        Parameters
        ----------
        n : int
            The index of the design to retrieve. Must be between 1 and the number of designs saved.

        Returns
        -------
        merit : float
            The merit function value of the design.
        """
        if n < 1 or n > self.metadata.num_designs_saved:
            raise ValueError(f"Design index must be between 1 and {self.metadata.num_designs_saved}, but got {n}.")
        return self.__design_merits[n - 1]
