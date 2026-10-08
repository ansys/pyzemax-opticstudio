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

"""Seidel coefficients analysis results."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Literal, Optional, Union, overload

import numpy as np
from pint.facets.plain import PlainUnit
from rich.table import Table as _rich_Table

from .... import Quantity
from ....enums.analyses import AnalysisType
from ....env import tighten_log_level
from ....sysdata.wavelength import WavelengthData
from ....utilities._type_aliases import (
    AnyArrayTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    Int32ArrayTy,
    StructArrayTy,
)
from ....utilities.arrays import rich_tabulate_array
from ....utilities.data import BaseFrozenData
from ....utilities.plotting import auto_process_figure, get_fig_ax
from ....utilities.units import to_quantity
from ..base import BaseExecMetadata
from .generic import AnalysisOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure


@dataclass(frozen=True, eq=False)
class BaseSeidelCoefficients(BaseFrozenData):
    """Base class for Seidel coefficients data."""

    surf: np.int32
    """The surface number associated with the Seidel coefficients."""


@dataclass(frozen=True, eq=False)
class SeidelAberrationCoefficients(BaseSeidelCoefficients):
    """Seidel aberration coefficients for a single surface."""

    spherical: DoubleQuantityTy
    """The spherical aberration coefficient."""
    coma: DoubleQuantityTy
    """The coma aberration coefficient."""
    astigmatism: DoubleQuantityTy
    """The astigmatism aberration coefficient."""
    field_curvature: DoubleQuantityTy
    """The field curvature aberration coefficient."""
    distortion: DoubleQuantityTy
    """The distortion aberration coefficient."""
    longitudinal_color: DoubleQuantityTy
    """The longitudinal color aberration coefficient."""
    transverse_color: DoubleQuantityTy
    """The transverse color aberration coefficient."""


@dataclass(frozen=True, eq=False)
class SeidelAberrationWavesCoefficients(BaseSeidelCoefficients):
    """Seidel aberration coefficients in waves for a single surface."""

    spherical_w040: np.float64
    """The spherical aberration coefficient in waves."""
    coma_w131: np.float64
    """The coma aberration coefficient in waves."""
    astigmatism_w222: np.float64
    """The astigmatism aberration coefficient in waves."""
    field_curvature_w220: np.float64
    """The field curvature aberration coefficient in waves."""
    distortion_w311: np.float64
    """The distortion aberration coefficient in waves."""
    longitudinal_color_w020: np.float64
    """The longitudinal color aberration coefficient in waves."""
    transverse_color_w111: np.float64
    """The transverse color aberration coefficient in waves."""


@dataclass(frozen=True, eq=False)
class TransverseAberrationCoefficients(BaseSeidelCoefficients):
    """Transverse aberration coefficients for a single surface."""

    spherical: DoubleQuantityTy
    """The spherical aberration coefficient."""
    coma_sagittal: DoubleQuantityTy
    """The sagittal coma aberration coefficient."""
    coma_tangential: DoubleQuantityTy
    """The tangential coma aberration coefficient."""
    astigmatism: DoubleQuantityTy
    """The astigmatism aberration coefficient."""
    field_curvature_petzval: DoubleQuantityTy
    """The Petzval field curvature aberration coefficient."""
    field_curvature_sagittal: DoubleQuantityTy
    """The sagittal field curvature aberration coefficient."""
    field_curvature_tangential: DoubleQuantityTy
    """The tangential field curvature aberration coefficient."""
    distortion: DoubleQuantityTy
    """The distortion aberration coefficient."""
    axial_color: DoubleQuantityTy
    """The axial color aberration coefficient."""
    lateral_color: DoubleQuantityTy
    """The lateral color aberration coefficient."""


@dataclass(frozen=True, eq=False)
class LongitudinalAberrationCoefficients(BaseSeidelCoefficients):
    """Longitudinal aberration coefficients for a single surface."""

    spherical: DoubleQuantityTy
    """The spherical aberration coefficient."""
    coma_sagittal: DoubleQuantityTy
    """The sagittal coma aberration coefficient."""
    coma_tangential: DoubleQuantityTy
    """The tangential coma aberration coefficient."""
    astigmatism: DoubleQuantityTy
    """The astigmatism aberration coefficient."""
    field_curvature_petzval: DoubleQuantityTy
    """The Petzval field curvature aberration coefficient."""
    field_curvature_sagittal: DoubleQuantityTy
    """The sagittal field curvature aberration coefficient."""
    field_curvature_tangential: DoubleQuantityTy
    """The tangential field curvature aberration coefficient."""
    distortion: DoubleQuantityTy
    """The distortion aberration coefficient."""
    axial_color: DoubleQuantityTy
    """The axial color aberration coefficient."""
    lateral_color: DoubleQuantityTy
    """The lateral color aberration coefficient."""


class StructuredSeidelAberrationCoefficientsData(np.ndarray):
    """Structured array of Seidel aberration coefficients for multiple surfaces."""

    def __new__(cls, input_array: StructArrayTy, units_map: dict[str, PlainUnit]):
        """Create a new instance of StructuredSeidelAberrationCoefficientsData."""
        obj = np.asarray(input_array).view(cls)
        obj._units_map = units_map
        return obj

    def __array_finalize__(self, obj):
        """Finalize the array creation."""
        if obj is not None:
            self._units_map: dict[str, PlainUnit] = getattr(obj, "_units_map", {})

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> SeidelAberrationCoefficients: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredSeidelAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredSeidelAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: Literal["surf"]) -> Int32ArrayTy: ...
    @overload # noqa: E301
    def __getitem__(
        self,
        key: Literal[
            "spherical", "SPHA",
            "coma", "COMA",
            "astigmatism", "ASTI",
            "field_curvature", "FCUR",
            "distortion", "DIST",
            "longitudinal_color", "CLA",
            "transverse_color", "CTR",
        ],
    ) -> DoubleArrayQuantityTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get an item from the structured Seidel aberration coefficients array.

        Parameters
        ----------
        key : int | slice | array-like | {"surf", "spherical", "SPHA", "coma", "COMA", "astigmatism", "ASTI",
            "field_curvature", "FCUR", "distortion", "DIST", "longitudinal_color", "CLA", "transverse_color", "CTR"}
            The index or field name to access.

        Returns
        -------
        :class:`.SeidelAberrationCoefficients` | :class:`.StructuredSeidelAberrationCoefficientsData`
            | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The requested item from the structured array.
        """
        aliases = {
            "SPHA": "spherical",
            "COMA": "coma",
            "ASTI": "astigmatism",
            "FCUR": "field_curvature",
            "DIST": "distortion",
            "CLA": "longitudinal_color",
            "CTR": "transverse_color",
        }
        key = aliases.get(key, key)
        x = super().__getitem__(key)

        if isinstance(key, int):
            return SeidelAberrationCoefficients(
                *(
                    to_quantity(v, self._units_map[name]) if name in self._units_map else v
                    for v, name in zip(x, self.dtype.names)  # type: ignore
                )
            )
        if isinstance(key, str):
            x = np.asarray(x)
            if units := self._units_map.get(key):
                return Quantity(x, units)
        return x

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Create a rich table from the Seidel coefficients data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(self, title=title, show=show, double_fmt=double_fmt, **kwargs)


class StructuredSeidelAberrationWavesCoefficientsData(np.ndarray):
    """Structured array of Seidel aberration coefficients, in waves, for multiple surfaces."""

    def __new__(cls, input_array: StructArrayTy):
        """Create a new instance of StructuredSeidelAberrationWavesCoefficientsData."""
        obj = np.asarray(input_array).view(cls)
        return obj

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> SeidelAberrationWavesCoefficients: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredSeidelAberrationWavesCoefficientsData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredSeidelAberrationWavesCoefficientsData": ...
    @overload
    def __getitem__(self, key: Literal["surf"]) -> Int32ArrayTy: ...
    @overload # noqa: E301
    def __getitem__(
        self,
        key: Literal[
            "spherical", "W040",
            "coma", "W131",
            "astigmatism", "W222",
            "field_curvature", "W220",
            "distortion", "W311",
            "longitudinal_color", "W020",
            "transverse_color", "W111",
        ],
    ) -> DoubleArrayTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get an item from the structured Seidel aberration waves coefficients array.

        Parameters
        ----------
        key : int | slice | array-like | {"surf", "spherical", "W040", "coma", "W131", "astigmatism", "W222",
            "field_curvature", "W220", "distortion", "W311", "longitudinal_color", "W020", "transverse_color", "W111"}
            The index or field name to access.

        Returns
        -------
        :class:`.SeidelAberrationWavesCoefficients` | :class:`.StructuredSeidelAberrationWavesCoefficientsData`
            | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The requested item from the structured array.
        """
        aliases = {
            "W040": "spherical_w040",
            "spherical": "spherical_w040",
            "W131": "coma_w131",
            "coma": "coma_w131",
            "W222": "astigmatism_w222",
            "astigmatism": "astigmatism_w222",
            "W220": "field_curvature_w220",
            "field_curvature": "field_curvature_w220",
            "W311": "distortion_w311",
            "distortion": "distortion_w311",
            "W020": "longitudinal_color_w020",
            "longitudinal_color": "longitudinal_color_w020",
            "W111": "transverse_color_w111",
            "transverse_color": "transverse_color_w111",
        }
        key = aliases.get(key, key)
        x = super().__getitem__(key)

        if isinstance(key, int):
            return SeidelAberrationWavesCoefficients(*(v for v in x))
        if isinstance(key, str):
            x = np.asarray(x)
        return x

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Create a rich table from the Seidel coefficients data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(self, title=title, show=show, double_fmt=double_fmt, **kwargs)


class StructuredTransverseAberrationCoefficientsData(np.ndarray):
    """Structured array of transverse aberration coefficients for multiple surfaces."""

    def __new__(cls, input_array: StructArrayTy, units_map: dict[str, PlainUnit]):
        """Create a new instance of StructuredTransverseAberrationCoefficientsData."""
        obj = np.asarray(input_array).view(cls)
        obj._units_map = units_map
        return obj

    def __array_finalize__(self, obj):
        """Finalize the array creation."""
        if obj is not None:
            self._units_map: dict[str, PlainUnit] = getattr(obj, "_units_map", {})

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> TransverseAberrationCoefficients: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredTransverseAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredTransverseAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: Literal["surf"]) -> Int32ArrayTy: ...
    @overload # noqa: E301
    def __getitem__(
        self,
        key: Literal[
            "spherical", "TSPH",
            "coma_sagittal", "TSCO",
            "coma_tangential", "TTCO",
            "astigmatism", "TAST",
            "field_curvature_petzval", "TPFC",
            "field_curvature_sagittal", "TSFC",
            "field_curvature_tangential", "TTFC",
            "distortion", "TDIS",
            "axial_color", "TAXC",
            "lateral_color", "TLAC",
        ],
    ) -> DoubleArrayQuantityTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get an item from the structured transverse aberration coefficients array.

        Parameters
        ----------
        key : int | slice | array-like | {"surf", "spherical", "TSPH", "coma_sagittal", "TSCO",
            "coma_tangential", "TTCO", "astigmatism", "TAST", "field_curvature_petzval", "TPFC",
            "field_curvature_sagittal", "TSFC", "field_curvature_tangential", "TTFC", "distortion", "TDIS",
            "axial_color", "TAXC", "lateral_color", "TLAC"}
            The index or field name to access.

        Returns
        -------
        :class:`.TransverseAberrationCoefficients` | :class:`.StructuredTransverseAberrationCoefficientsData`
            | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The requested item from the structured array.
        """
        aliases = {
            "TSPH": "spherical",
            "TSCO": "coma_sagittal",
            "TTCO": "coma_tangential",
            "TAST": "astigmatism",
            "TPFC": "field_curvature_petzval",
            "TSFC": "field_curvature_sagittal",
            "TTFC": "field_curvature_tangential",
            "TDIS": "distortion",
            "TAXC": "axial_color",
            "TLAC": "lateral_color",
        }
        key = aliases.get(key, key)
        x = super().__getitem__(key)

        if isinstance(key, int):
            return TransverseAberrationCoefficients(
                *(
                    to_quantity(v, self._units_map[name]) if name in self._units_map else v
                    for v, name in zip(x, self.dtype.names)  # type: ignore
                )
            )
        if isinstance(key, str):
            x = np.asarray(x)
            if units := self._units_map.get(key):
                return Quantity(x, units)
        return x

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Create a rich table from the transverse aberration coefficients data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(self, title=title, show=show, double_fmt=double_fmt, **kwargs)


class StructuredLongitudinalAberrationCoefficientsData(np.ndarray):
    """Structured array of longitudinal aberration coefficients for multiple surfaces."""

    def __new__(cls, input_array: StructArrayTy, units_map: dict[str, PlainUnit]):
        """Create a new instance of StructuredLongitudinalAberrationCoefficientsData."""
        obj = np.asarray(input_array).view(cls)
        obj._units_map = units_map
        return obj

    def __array_finalize__(self, obj):
        """Finalize the array creation."""
        if obj is not None:
            self._units_map: dict[str, PlainUnit] = getattr(obj, "_units_map", {})

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> LongitudinalAberrationCoefficients: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredLongitudinalAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredLongitudinalAberrationCoefficientsData": ...
    @overload
    def __getitem__(self, key: Literal["surf"]) -> Int32ArrayTy: ...
    @overload # noqa: E301
    def __getitem__(
        self,
        key: Literal[
            "spherical", "LSPH",
            "coma_sagittal", "LSCO",
            "coma_tangential", "LTCO",
            "astigmatism", "LAST",
            "field_curvature_petzval", "LPFC",
            "field_curvature_sagittal", "LSFC",
            "field_curvature_tangential", "LTFC",
            "distortion", "LDIS",
            "axial_color", "LAXC",
            "lateral_color", "LLAC",
        ],
    ) -> DoubleArrayQuantityTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get an item from the structured longitudinal aberration coefficients array.

        Parameters
        ----------
        key : int | slice | array-like | {"surf", "spherical", "LSPH", "coma_sagittal", "LSCO",
            "coma_tangential", "LTCO", "astigmatism", "LAST", "field_curvature_petzval", "LPFC",
            "field_curvature_sagittal", "LSFC", "field_curvature_tangential", "LTFC", "distortion", "LDIS",
            "axial_color", "LAXC", "lateral_color", "LLAC"}
            The index or field name to access.

        Returns
        -------
        :class:`.LongitudinalAberrationCoefficients` | :class:`.StructuredLongitudinalAberrationCoefficientsData`
            | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The requested item from the structured array.
        """
        aliases = {
            "LSPH": "spherical",
            "LSCO": "coma_sagittal",
            "LTCO": "coma_tangential",
            "LAST": "astigmatism",
            "LPFC": "field_curvature_petzval",
            "LSFC": "field_curvature_sagittal",
            "LTFC": "field_curvature_tangential",
            "LDIS": "distortion",
            "LAXC": "axial_color",
            "LLAC": "lateral_color",
        }
        key = aliases.get(key, key)
        x = super().__getitem__(key)

        if isinstance(key, int):
            return LongitudinalAberrationCoefficients(
                *(
                    to_quantity(v, self._units_map[name]) if name in self._units_map else v
                    for v, name in zip(x, self.dtype.names)  # type: ignore
                )
            )
        if isinstance(key, str):
            x = np.asarray(x)
            if units := self._units_map.get(key):
                return Quantity(x, units)
        return x

    def tabulate(self, title: str | None = None, show: bool = True, double_fmt: str = ".5g", **kwargs) -> _rich_Table:
        """Create a rich table from the longitudinal aberration coefficients data.

        See :func:`.rich_tabulate_array` for details on parameters and return value.
        """
        return rich_tabulate_array(self, title=title, show=show, double_fmt=double_fmt, **kwargs)


@dataclass(frozen=True, eq=False)
class SeidelCoefficientsExecMetadata(BaseExecMetadata):
    """Execution metadata for a Seidel coefficients analysis."""

    wavelength: WavelengthData
    """The wavelength used for the analysis."""
    stop_surf_number: int
    """The surface number of the STOP surface."""
    imag_surf_number: int
    """The surface number of the IMAGE surface."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""

    _exclude_from_auto_str = ("stop_surf_number", "imag_surf_number", "lens_units")
    _exclude_from_title: ClassVar[tuple[str, ...]] = ("stop_surf_number", "imag_surf_number", "lens_units")


class SeidelCoefficientsOutput(AnalysisOutput[SeidelCoefficientsExecMetadata]):
    """Output from a Seidel coefficients analysis."""

    def __init__(self, TheResults, metadata: SeidelCoefficientsExecMetadata, *args, **kwargs):
        """Initialize the Seidel coefficients analysis output."""
        super().__init__(TheResults, AnalysisType.SeidelCoefficients, metadata, *args, **kwargs)

        with tighten_log_level("WARNING"):
            text = self.retrieve_results_text()

        def _surf_colcvt(s: str) -> int:
            match s.strip().lower():
                case "sto":
                    return metadata.stop_surf_number
                case "ima":
                    return metadata.imag_surf_number
                case _:
                    return int(s)

        lines = text.splitlines()

        self._sa_data, idx1 = self.__parse_seidel_aberrations(lines, surf_converter=_surf_colcvt)
        self._sa_waves_data, idx2 = self.__parse_seidel_aberrations_waves(lines[idx1:], surf_converter=_surf_colcvt)
        self._ta_data, idx3 = self.__parse_transverse_aberrations(lines[(idx1 + idx2) :], surf_converter=_surf_colcvt)
        self._la_data, _ = self.__parse_longitudinal_aberrations(
            lines[(idx1 + idx2 + idx3) :], surf_converter=_surf_colcvt
        )

    def __setstate__(self, state):
        """Restore the state of the object from a pickled state."""
        super().__setstate__(state)

        lens_units = self.metadata.lens_units

        if not isinstance(self._sa_data, StructuredSeidelAberrationCoefficientsData):
            units_map = {
                "spherical": lens_units,
                "coma": lens_units,
                "astigmatism": lens_units,
                "field_curvature": lens_units,
                "distortion": lens_units,
                "longitudinal_color": lens_units,
                "transverse_color": lens_units,
            }
            self._sa_data = StructuredSeidelAberrationCoefficientsData(
                self._sa_data,
                units_map,
            )
            if not hasattr(self._sa_data, "_units_map"):
                self._sa_data._units_map = units_map
        if not isinstance(self._sa_waves_data, StructuredSeidelAberrationWavesCoefficientsData):
            self._sa_waves_data = StructuredSeidelAberrationWavesCoefficientsData(self._sa_waves_data)

        tl_units_map = {
            "spherical": lens_units,
            "coma_sagittal": lens_units,
            "coma_tangential": lens_units,
            "astigmatism": lens_units,
            "field_curvature_petzval": lens_units,
            "field_curvature_sagittal": lens_units,
            "field_curvature_tangential": lens_units,
            "distortion": lens_units,
            "axial_color": lens_units,
            "lateral_color": lens_units,
        }
        if not isinstance(self._ta_data, StructuredTransverseAberrationCoefficientsData):
            self._ta_data = StructuredTransverseAberrationCoefficientsData(
                self._ta_data,
                tl_units_map,
            )
            if not hasattr(self._ta_data, "_units_map"):
                self._ta_data._units_map = tl_units_map
        if not isinstance(self._la_data, StructuredLongitudinalAberrationCoefficientsData):
            self._la_data = StructuredLongitudinalAberrationCoefficientsData(
                self._la_data,
                tl_units_map,
            )
            if not hasattr(self._la_data, "_units_map"):
                self._la_data._units_map = tl_units_map

    def __parse_seidel_aberrations(
        self,
        lines: list[str],
        surf_converter: Optional[Callable[[str], int]] = None,
    ) -> tuple[StructuredSeidelAberrationCoefficientsData, int]:
        si = 1 + next(
            i for i, line in enumerate(lines) if line.strip().startswith("Surf") and not line.startswith("File :")
        )
        sf = si + next((i for i, line in enumerate(lines[si:]) if line.startswith("TOT")), len(lines[si:]))

        sa_dtypes = [
            ("surf", int),
            ("spherical", float),
            ("coma", float),
            ("astigmatism", float),
            ("field_curvature", float),
            ("distortion", float),
            ("longitudinal_color", float),
            ("transverse_color", float),
        ]
        sa_data: StructArrayTy = np.genfromtxt(
            lines[si:sf], dtype=sa_dtypes, converters={0: surf_converter} if surf_converter else None
        )

        lens_units = self.metadata.lens_units
        sa_data_units_map = {
            "spherical": lens_units,
            "coma": lens_units,
            "astigmatism": lens_units,
            "field_curvature": lens_units,
            "distortion": lens_units,
            "longitudinal_color": lens_units,
            "transverse_color": lens_units,
        }
        return StructuredSeidelAberrationCoefficientsData(sa_data, sa_data_units_map), sf

    def __parse_seidel_aberrations_waves(
        self,
        lines: list[str],
        surf_converter: Optional[Callable[[str], int]] = None,
    ) -> tuple[StructuredSeidelAberrationWavesCoefficientsData, int]:
        si = 1 + next(
            i for i, line in enumerate(lines) if line.strip().startswith("Surf") and not line.startswith("File :")
        )
        sf = si + next((i for i, line in enumerate(lines[si:]) if line.startswith("TOT")), len(lines[si:]))

        sa_dtypes = [
            ("surf", int),
            ("spherical_w040", float),
            ("coma_w131", float),
            ("astigmatism_w222", float),
            ("field_curvature_w220", float),
            ("distortion_w311", float),
            ("longitudinal_color_w020", float),
            ("transverse_color_w111", float),
        ]
        sa_data: StructArrayTy = np.genfromtxt(
            lines[si:sf], dtype=sa_dtypes, converters={0: surf_converter} if surf_converter else None
        )
        return StructuredSeidelAberrationWavesCoefficientsData(sa_data), sf

    def __parse_transverse_aberrations(
        self,
        lines: list[str],
        surf_converter: Optional[Callable[[str], int]] = None,
    ) -> tuple[StructuredTransverseAberrationCoefficientsData, int]:
        si = 1 + next(
            i for i, line in enumerate(lines) if line.strip().startswith("Surf") and not line.startswith("File :")
        )
        sf = si + next((i for i, line in enumerate(lines[si:]) if line.startswith("TOT")), len(lines[si:]))

        sa_dtypes = [
            ("surf", int),
            ("spherical", float),
            ("coma_sagittal", float),
            ("coma_tangential", float),
            ("astigmatism", float),
            ("field_curvature_petzval", float),
            ("field_curvature_sagittal", float),
            ("field_curvature_tangential", float),
            ("distortion", float),
            ("axial_color", float),
            ("lateral_color", float),
        ]
        sa_data: StructArrayTy = np.genfromtxt(
            lines[si:sf], dtype=sa_dtypes, converters={0: surf_converter} if surf_converter else None
        )

        lens_units = self.metadata.lens_units
        sa_data_units_map = {
            "spherical": lens_units,
            "coma_sagittal": lens_units,
            "coma_tangential": lens_units,
            "astigmatism": lens_units,
            "field_curvature_petzval": lens_units,
            "field_curvature_sagittal": lens_units,
            "field_curvature_tangential": lens_units,
            "distortion": lens_units,
            "axial_color": lens_units,
            "lateral_color": lens_units,
        }
        return StructuredTransverseAberrationCoefficientsData(sa_data, sa_data_units_map), sf

    def __parse_longitudinal_aberrations(
        self,
        lines: list[str],
        surf_converter: Optional[Callable[[str], int]] = None,
    ) -> tuple[StructuredLongitudinalAberrationCoefficientsData, int]:
        si = 1 + next(
            i for i, line in enumerate(lines) if line.strip().startswith("Surf") and not line.startswith("File :")
        )
        sf = si + next((i for i, line in enumerate(lines[si:]) if line.startswith("TOT")), len(lines[si:]))

        sa_dtypes = [
            ("surf", int),
            ("spherical", float),
            ("coma_sagittal", float),
            ("coma_tangential", float),
            ("astigmatism", float),
            ("field_curvature_petzval", float),
            ("field_curvature_sagittal", float),
            ("field_curvature_tangential", float),
            ("distortion", float),
            ("axial_color", float),
            ("lateral_color", float),
        ]
        sa_data: StructArrayTy = np.genfromtxt(
            lines[si:sf], dtype=sa_dtypes, converters={0: surf_converter} if surf_converter else None
        )

        lens_units = self.metadata.lens_units
        sa_data_units_map = {
            "spherical": lens_units,
            "coma_sagittal": lens_units,
            "coma_tangential": lens_units,
            "astigmatism": lens_units,
            "field_curvature_petzval": lens_units,
            "field_curvature_sagittal": lens_units,
            "field_curvature_tangential": lens_units,
            "distortion": lens_units,
            "axial_color": lens_units,
            "lateral_color": lens_units,
        }
        return StructuredLongitudinalAberrationCoefficientsData(sa_data, sa_data_units_map), sf

    @property
    def description(self) -> str:
        """Description of the analysis output."""
        return "Seidel coefficients"

    @property
    def seidel_coefficients(self) -> StructuredSeidelAberrationCoefficientsData:
        """Structured array of Seidel aberration coefficients for each surface."""
        return self._sa_data

    @property
    def seidel_coefficients_waves(self) -> StructuredSeidelAberrationWavesCoefficientsData:
        """Structured array of Seidel aberration coefficients in waves for each surface."""
        return self._sa_waves_data

    @property
    def transverse_coefficients(self) -> StructuredTransverseAberrationCoefficientsData:
        """Structured array of transverse aberration coefficients for each surface."""
        return self._ta_data

    @property
    def longitudinal_coefficients(self) -> StructuredLongitudinalAberrationCoefficientsData:
        """Structured array of longitudinal aberration coefficients for each surface."""
        return self._la_data

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        plot_type: Literal["seidel", "seidel-waves", "transverse", "longitudinal"] = "seidel",
        **_,
    ) -> tuple["Figure", "Axes"]:
        """Plot the selected Seidel coefficient data as grouped bars by surface.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure` | None
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        header : str | bool
            A custom Figure super-title, or flag indicating whether to use default header.

            Default: True, such that the default header is used.

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual wavelength data traces.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        plot_type : {"seidel", "seidel-waves", "transverse", "longitudinal"}
            The type of Seidel coefficient data to plot.

            Default: "seidel", such that the unconverted Seidel aberration coefficients are plotted.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object.
        """
        from matplotlib.axes import Axes
        import matplotlib.pyplot as plt

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        match plot_type:
            case "seidel":
                data = self.seidel_coefficients
                plot_label = ""
                y_label = f"Coefficient [{self.metadata.lens_units:~P}]"
            case "seidel-waves":
                data = self.seidel_coefficients_waves
                plot_label = ""
                y_label = "Coefficient [waves]"
            case "transverse":
                data = self.transverse_coefficients
                plot_label = "Transverse "
                y_label = f"Coefficient [{self.metadata.lens_units:~P}]"
            case "longitudinal":
                data = self.longitudinal_coefficients
                plot_label = "Longitudinal "
                y_label = f"Coefficient [{self.metadata.lens_units:~P}]"
            case _:
                raise ValueError(f"Unsupported plot_type: {plot_type}")

        coeff_names = tuple(name for name in (data.dtype.names or ()) if name != "surf")
        surf = np.asarray(data["surf"], dtype=float)
        cmap_ = plt.get_cmap(cmap, len(coeff_names))
        sum_position = surf[-1] + 1 if len(surf) else 0.0
        x_positions = np.append(surf, sum_position)

        bar_width = 0.8 / max(len(coeff_names), 1)
        offsets = (np.arange(len(coeff_names)) - (len(coeff_names) - 1) / 2) * bar_width

        for index, (name, offset) in enumerate(zip(coeff_names, offsets)):
            label = name.replace("_", " ").title()
            series = data[name]  # type: ignore
            if isinstance(series, Quantity):
                values = np.asarray(series.m, dtype=float)
            else:
                values = np.asarray(series, dtype=float)
            values = np.append(values, np.sum(values))
            ax.bar(x_positions + offset, values, width=bar_width, color=cmap_(index), label=label, align="center")

        ax.grid(False)
        ax.axhline(0, color="0.4", linewidth=0.8)
        for separator in x_positions[:-1] + np.diff(x_positions) / 2:
            ax.axvline(separator, color="0.75", linewidth=0.8, zorder=0)
        ax.set_xticks(x_positions)

        def _format_surf_label(x):
            if x == self.metadata.stop_surf_number:
                return "Stop"
            if x == self.metadata.imag_surf_number:
                return "Image"
            return f"{int(x)}"

        ax.set_xticklabels([_format_surf_label(x) for x in np.asarray(data["surf"], dtype=int)] + ["Sum"])
        ax.set_xlabel("Surface")
        ax.set_ylabel(y_label)
        ax.legend()

        if title == True:
            title = plot_label + self.title
        if title:
            ax.set_title(title)

        ax.autoscale(enable=True, axis="x", tight=True)

        return fig, ax
