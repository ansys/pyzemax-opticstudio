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

"""Result classes for sequential batch ray tracing."""

from dataclasses import dataclass, fields
import logging
from typing import TYPE_CHECKING, Generic, Literal, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.tools import ToolType
from ....enums.tracing import BatchRayTraceMode, RayStatus
from ....sysdata.wavelength import Wavelength, WavelengthData
from ....utilities._type_aliases import (
    AnyArrayTy,
    ComplexArrayTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    Int32ArrayTy,
    StructArrayTy,
)
from ....utilities.data import BaseFrozenData
from ....utilities.units import to_quantity
from ..base import BaseExecMetadata
from .generic import ToolOutput
from .tracing import RaySegmentCommon, StructuredMultiRayCollection, StructuredRaySegmentArray

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from ....opsys.seq import SeqSystem


@dataclass(frozen=True, eq=False)
class BatchRayInterceptDataBasic(BaseFrozenData):
    """Basic data for a single ray intercept from a batch ray trace."""

    error_code: np.int32
    """The error code for the ray intercept."""
    vignette_code: np.int32
    """The vignette code for the ray intercept."""
    x: DoubleQuantityTy
    """The x-coordinate of the ray intercept."""
    y: DoubleQuantityTy
    """The y-coordinate of the ray intercept."""
    z: DoubleQuantityTy
    """The z-coordinate of the ray intercept."""
    l: np.float64
    """The direction cosine along the x-axis for the ray intercept."""
    m: np.float64
    """The direction cosine along the y-axis for the ray intercept."""
    n: np.float64
    """The direction cosine along the z-axis for the ray intercept."""
    l2: np.float64
    """The second direction cosine along the x-axis for the ray intercept."""
    m2: np.float64
    """The second direction cosine along the y-axis for the ray intercept."""
    n2: np.float64
    """The second direction cosine along the z-axis for the ray intercept."""
    intensity: DoubleQuantityTy
    """The intensity of the ray intercept."""

    @classmethod
    def get_dtype(cls, quantity_as_float: bool = False) -> np.dtype:
        """Make a :class:`numpy.dtype` object holding type information for each field.

        Parameters
        ----------
        quantity_as_float : bool
            If set to True then any fields which are of type :class:`.Quantity`
            will be interpreted as having type ``float`` instead of ``object``.

            Default: False

        Returns
        -------
        dtype : :class:`numpy.dtype`
            The dtype object representing field names with their types.
        """
        return np.dtype(
            [
                (
                    f.name,
                    (np.float64 if quantity_as_float and f.type == DoubleQuantityTy else f.type),
                )
                for f in fields(cls)
            ]
        )


@dataclass(frozen=True, eq=False)
class BatchRayInterceptDataPolarized(BatchRayInterceptDataBasic):
    """Data for a single ray intercept from a polarized batch ray trace."""

    ex: np.complex128
    """The x-component of the electric field for the ray intercept."""
    ey: np.complex128
    """The y-component of the electric field for the ray intercept."""
    ez: np.complex128
    """The z-component of the electric field for the ray intercept."""


T_Intercept = TypeVar("T_Intercept", BatchRayInterceptDataBasic, BatchRayInterceptDataPolarized)


class StructuredBatchRayTraceData(  # pyright: ignore[reportGeneralTypeIssues]
    Generic[T_Intercept],
    np.ndarray,
):
    """A sub-class of a structured :class:`numpy.ndarray` holding ray intercept data for each traced ray."""

    def __new__(cls, input_array: StructArrayTy, intercept_type: type[T_Intercept], units_map: dict[str, PlainUnit]):
        """Construct the structured data."""
        obj = np.asarray(input_array, copy=False).view(cls)
        obj.__units_map = units_map
        obj.__intercept_dataclass = intercept_type
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            self.__units_map: dict[str, PlainUnit] = getattr(obj, f"_StructuredBatchRayTraceData__units_map", dict())
            self.__intercept_dataclass: type[T_Intercept] = getattr(
                obj, f"_StructuredBatchRayTraceData__intercept_dataclass", BatchRayInterceptDataBasic
            )  # pyright: ignore[reportAttributeAccessIssue]

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> np.void: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredBatchRayTraceData[T_Intercept]": ...
    @overload
    def __getitem__(self, key: Literal["error_code", "vignette_code"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["x", "y", "z", "intensity"]) -> DoubleArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: Literal["l", "m", "n", "l2", "m2", "n2"]) -> DoubleArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["ex", "ey", "ez"]) -> ComplexArrayTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get the data for a given field name or index.

        Parameters
        ----------
        key : int | slice | {"error_code", "vignette_code", "x", "y", "z", "intensity",
            "l", "m", "n", "l2", "m2", "n2", "ex", "ey", "ez"}
            The index, slice, or field name of the data to retrieve.

        Returns
        -------
        :class:`.StructuredBatchRayTraceData` | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The data corresponding to the given key.
        """
        x = super().__getitem__(key)

        if isinstance(key, str):
            x = np.asarray(x)
            if units := self.__units_map.get(key):
                return Quantity(x, units)
        return x

    @property
    def error_code(self) -> Int32ArrayTy:
        """The error code for each ray."""
        return self["error_code"]

    @property
    def vignette_code(self) -> Int32ArrayTy:
        """The vignette code for each ray."""
        return self["vignette_code"]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The x position for each ray."""
        return self["x"]

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The y position for each ray."""
        return self["y"]

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """The z position for each ray."""
        return self["z"]

    @property
    def l(self) -> DoubleArrayTy:
        """The l direction cosine for each ray."""
        return self["l"]

    @property
    def m(self) -> DoubleArrayTy:
        """The m direction cosine for each ray."""
        return self["m"]

    @property
    def n(self) -> DoubleArrayTy:
        """The n direction cosine for each ray."""
        return self["n"]

    @property
    def l2(self) -> DoubleArrayTy:
        """The l2 direction cosine for each ray."""
        return self["l2"]

    @property
    def m2(self) -> DoubleArrayTy:
        """The m2 direction cosine for each ray."""
        return self["m2"]

    @property
    def n2(self) -> DoubleArrayTy:
        """The n2 direction cosine for each ray."""
        return self["n2"]

    @property
    def intensity(self) -> DoubleArrayQuantityTy:
        """The intensity for each ray."""
        return self["intensity"]

    @property
    def ex(self) -> ComplexArrayTy:
        """The ex component of the electric field for each ray (only available for polarized ray trace results)."""
        if not self.has_polarization_data:
            raise AttributeError("Electric field components are only available for polarized ray trace results!")
        return self["ex"]

    @property
    def ey(self) -> ComplexArrayTy:
        """The ey component of the electric field for each ray (only available for polarized ray trace results)."""
        if not self.has_polarization_data:
            raise AttributeError("Electric field components are only available for polarized ray trace results!")
        return self["ey"]

    @property
    def ez(self) -> ComplexArrayTy:
        """The ez component of the electric field for each ray (only available for polarized ray trace results)."""
        if not self.has_polarization_data:
            raise AttributeError("Electric field components are only available for polarized ray trace results!")
        return self["ez"]

    @property
    def num_rays(self) -> int:
        """The number of rays in the data."""
        return self.size

    @property
    def intercept_type(self) -> type[T_Intercept]:
        """The type of ray intercept data held in the array."""
        return self.__intercept_dataclass

    @property
    def has_polarization_data(self) -> bool:
        """Whether the data includes polarization information."""
        return issubclass(self.intercept_type, BatchRayInterceptDataPolarized)

    def get_ray(self, index: int) -> T_Intercept:
        """Get the ray intercept data for a given ray as a dataclass instance.

        Parameters
        ----------
        index : int
            The index of the ray to retrieve.

        Returns
        -------
        :class:`.BatchRayInterceptDataBasic` | :class:`.BatchRayInterceptDataPolarized`
            The ray intercept data for the specified ray as a dataclass instance.
        """
        ray_data = self[index]
        return self.intercept_type(
            *(
                to_quantity(v, self.__units_map[name]) if name in self.__units_map else v
                for v, name in zip(ray_data, ray_data.dtype.names)  # pyright: ignore[reportArgumentType]
            )
        )


@dataclass(frozen=True, eq=False)
class BatchRayTraceExecMetadata(BaseExecMetadata):
    """Execution metadata for sequential batch ray trace tool runs."""

    mode: BatchRayTraceMode
    """The mode of the batch ray trace tool run."""
    num_rays: int
    """The number of rays traced in the batch ray trace tool run."""
    waves: dict[str, WavelengthData]
    """The wavelengths used in the batch ray trace tool run."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the ray trace was executed on."""

    _exclude_from_auto_str = ("lens_units",)

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_rays": "Number of Rays Traced",
    }


class BatchRayTraceResults(Generic[T_Intercept], ToolOutput[BatchRayTraceExecMetadata]):
    """Results from a sequential batch ray trace tool run."""

    def __init__(self, TheData, metadata: BatchRayTraceExecMetadata, *args, **kwargs):
        """Initialize the results from the raw data returned by the tool and the execution metadata."""
        super().__init__(ToolType.BatchRayTrace, metadata, *args, **kwargs)

        if TheData is None or not TheData.HasResultData:
            raise RuntimeError("No ray trace data was returned from the tool run!")
        assert int(TheData.NumberOfRays) == metadata.num_rays

        self.__units_map: dict[str, PlainUnit] = {
            "x": self.metadata.lens_units,
            "y": self.metadata.lens_units,
            "z": self.metadata.lens_units,
            "intensity": Unit("W"),
        }

        if not TheData.StartReadingResults():
            raise RuntimeError("Failed to start reading ray trace results from the tool!")

        dclass = self.__get_ray_dataclass()
        dtype = dclass.get_dtype(quantity_as_float=True)

        self.__data: dict[str, StructuredBatchRayTraceData[T_Intercept]] = {}
        num_rays_per_wave = self.metadata.num_rays // len(self.metadata.waves)
        for wave_name in self.metadata.waves:
            arr = np.zeros(num_rays_per_wave, dtype=dtype)
            for i in range(num_rays_per_wave):
                if self.metadata.mode.is_polarized:
                    ray_data = TheData.ReadNextResultFull()
                else:
                    ray_data = TheData.ReadNextResult()
                if ray_data is None or not ray_data[0]:  # ray_data[0] is the 'success' flag
                    raise RuntimeError(
                        f"Expected {num_rays_per_wave} rays for wave '{wave_name}', "
                        f"but got {i} rays before running out of data!"
                    )

                match self.metadata.mode:
                    case BatchRayTraceMode.NormalizedPupilUnpolarized:
                        (
                            success,
                            ray_num,
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            l2,
                            m2,
                            n2,
                            opd,
                            intensity,
                            *_,
                        ) = ray_data

                        arr[i] = (
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            l2,
                            m2,
                            n2,
                            intensity,
                        )
                    case BatchRayTraceMode.NormalizedPupilPolarized:
                        (
                            success,
                            ray_num,
                            error_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            exr,
                            exi,
                            eyr,
                            eyi,
                            ezr,
                            ezi,
                            intensity,
                            *_,
                        ) = ray_data

                        arr[i] = (
                            error_code,
                            0,  # vignette code is not returned for polarized ray trace results
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            # For polarized ray trace results the l2, m2, n2 fields are not returned and are set to 0
                            0.0,
                            0.0,
                            0.0,
                            intensity,
                            exr + 1j * exi,
                            eyr + 1j * eyi,
                            ezr + 1j * ezi,
                        )
                    case BatchRayTraceMode.DirectUnpolarized:
                        (
                            success,
                            ray_num,
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            l2,
                            m2,
                            n2,
                            intensity,
                            *_,
                        ) = ray_data

                        arr[i] = (
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            l2,
                            m2,
                            n2,
                            intensity,
                        )
                    case BatchRayTraceMode.DirectPolarized:
                        (
                            success,
                            ray_num,
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            exr,
                            exi,
                            eyr,
                            eyi,
                            ezr,
                            ezi,
                            intensity,
                            *_,
                        ) = ray_data

                        arr[i] = (
                            error_code,
                            vignette_code,
                            x,
                            y,
                            z,
                            l,
                            m,
                            n,
                            # For polarized ray trace results the l2, m2, n2 fields are not returned and are set to 0
                            0.0,
                            0.0,
                            0.0,
                            intensity,
                            exr + 1j * exi,
                            eyr + 1j * eyi,
                            ezr + 1j * ezi,
                        )

            self.__data[wave_name] = StructuredBatchRayTraceData[T_Intercept](arr, dclass, self.__units_map)

        TheData.ClearData()  # clear the data from the tool to free up memory in Zemax

    def __get_ray_dataclass(self) -> type[T_Intercept]:
        if self.metadata.mode.is_polarized:
            return BatchRayInterceptDataPolarized  # pyright: ignore[reportReturnType]
        return BatchRayInterceptDataBasic  # pyright: ignore[reportReturnType]

    def __getitem__(self, key: Wavelength | str) -> StructuredBatchRayTraceData[T_Intercept]:
        """Get the ray intercept data for a given wavelength.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength to get the ray trace data for. Can be specified as a :class:`.Wavelength` object
            or as a string matching one of the wavelength names. If the key is "*", then the data for the
            first wavelength in the results will be returned.

        Returns
        -------
        data : :class:`.StructuredBatchRayTraceData`
            The ray intercept data for the specified wavelength.

        Raises
        ------
        KeyError
            If the specified wavelength is not found in the results.
        """
        if isinstance(key, Wavelength):
            key = key.name
        else:
            if key == "*":
                return next(iter(self.__data.values()))
            if key not in self.__data:
                raise KeyError(
                    f"Wavelength '{key}' not found in ray trace results! Available wavelengths: "
                    f"{', '.join(self.__data.keys())}"
                )

        return self.__data[key]

    @property
    def data(self) -> dict[str, StructuredBatchRayTraceData[T_Intercept]]:
        """The ray intercept data for each wave, organized in a dictionary keyed by wavelength names."""
        return self.__data

    def get(self, key: Wavelength | str) -> StructuredBatchRayTraceData[T_Intercept] | None:
        """Get the ray intercept data for a given wavelength, returning None if the wavelength is not found.

        Parameters
        ----------
        key : :class:`.Wavelength` | str
            The wavelength to get the ray trace data for. Can be specified as a :class:`.Wavelength` object
            or as a string matching one of the wavelength names. If the key is "*", then the data for the
            first wavelength in the results will be returned.

        Returns
        -------
        data : :class:`.StructuredBatchRayTraceData`
            The ray intercept data for the specified wavelength. If the specified wavelength is not found in
            the results then None is returned.
        """
        try:
            return self[key]
        except KeyError:
            return None


@dataclass(frozen=True, eq=False)
class FullSeqRaySegmentBasic(RaySegmentCommon):
    """Basic segment data held by all sequential ray formats."""

    l: np.float64
    """The segments' direction cosine along the x-axis."""
    m: np.float64
    """The segments' direction cosine along the y-axis."""
    n: np.float64
    """The segments' direction cosine along the z-axis."""


@dataclass(frozen=True, eq=False)
class FullSeqRaySegmentPolarized(RaySegmentCommon):
    """Polarized segment data held by sequential ray formats."""

    ex: np.complex128
    """The segments' electric field component along the x-axis."""
    ey: np.complex128
    """The segments' electric field component along the y-axis."""
    ez: np.complex128
    """The segments' electric field component along the z-axis."""


T_Segment = TypeVar("T_Segment", FullSeqRaySegmentBasic, FullSeqRaySegmentPolarized)


class StructuredSeqSegmentData(
    StructuredRaySegmentArray[T_Segment, DoubleArrayQuantityTy, DoubleArrayTy, ComplexArrayTy]
):
    """A sub-class of a structured :class:`numpy.ndarray` representing ZRD basic segment data."""

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> np.void: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredSeqSegmentData[T_Segment]": ... # noqa: E501
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredSeqSegmentData[T_Segment]": ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["level", "parent", "hit_obj"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["x", "y", "z", "intensity"]) -> DoubleArrayQuantityTy: ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["status"]) -> AnyArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["l", "m", "n"]) -> DoubleArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["ex", "ey", "ez"]) -> ComplexArrayTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get the specific data in a named column, or all segment data at a given row / slice.

        Parameters
        ----------
        key : int | slice | array-like | {"level", "parent", "hit_obj", "x", "y", "z", "intensity",
            "status", "l", "m", "n", "ex", "ey", "ez"}
            The index, slice, array of indices, or column name to access.

        Returns
        -------
        :class:`.StructuredSeqSegmentData` | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The data corresponding to the specified key.
        """
        return super().__getitem__(key)

    @property
    def level(self) -> Int32ArrayTy:
        """The segments' level data."""
        return self["level"]

    @property
    def parent(self) -> Int32ArrayTy:
        """The segments' parent data."""
        return self["parent"]

    @property
    def hit_obj(self) -> Int32ArrayTy:
        """The segments' hit object number data."""
        return self["hit_obj"]

    @property
    def status(self) -> AnyArrayTy:
        """The segments' ray status data."""
        return self["status"]

    @property
    def x(self) -> DoubleArrayQuantityTy:
        """The segments' x coordinate data."""
        return self["x"]

    @property
    def y(self) -> DoubleArrayQuantityTy:
        """The segments' y coordinate data."""
        return self["y"]

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """The segments' z coordinate data."""
        return self["z"]

    @property
    def intensity(self) -> DoubleArrayQuantityTy:
        """The segments' intensity data."""
        return self["intensity"]

    @property
    def l(self) -> DoubleArrayTy:
        """The segments' l direction cosine data."""
        return self["l"]

    @property
    def m(self) -> DoubleArrayTy:
        """The segments' m direction cosine data."""
        return self["m"]

    @property
    def n(self) -> DoubleArrayTy:
        """The segments' n direction cosine data."""
        return self["n"]

    @property
    def ex(self) -> ComplexArrayTy:
        """The segments' electric field data in x-direction."""
        if not self.is_polarized:
            raise AttributeError("ex is not available in unpolarized segment data")
        return self["ex"]

    @property
    def ey(self) -> ComplexArrayTy:
        """The segments' electric field data in y-direction."""
        if not self.is_polarized:
            raise AttributeError("ey is not available in unpolarized segment data")
        return self["ey"]

    @property
    def ez(self) -> ComplexArrayTy:
        """The segments' electric field data in z-direction."""
        if not self.is_polarized:
            raise AttributeError("ez is not available in unpolarized segment data")
        return self["ez"]

    @property
    def is_polarized(self) -> bool:
        """Whether this segment data is polarized."""
        return self._segment_dataclass is FullSeqRaySegmentPolarized


class StructuredFullSequentialUnpolarizedRayData(
    StructuredMultiRayCollection[StructuredSeqSegmentData[FullSeqRaySegmentBasic], FullSeqRaySegmentBasic]
):
    """A wrapper around a structured :class:`numpy.ndarray` holding unpolarized sequential ray data."""

    segment_array_type = StructuredSeqSegmentData[FullSeqRaySegmentBasic]
    segment_type = FullSeqRaySegmentBasic


class StructuredFullSequentialPolarizedRayData(
    StructuredMultiRayCollection[StructuredSeqSegmentData[FullSeqRaySegmentPolarized], FullSeqRaySegmentPolarized]
):
    """A wrapper around a structured :class:`numpy.ndarray` holding polarized sequential ray data."""

    segment_array_type = StructuredSeqSegmentData[FullSeqRaySegmentPolarized]
    segment_type = FullSeqRaySegmentPolarized


_Ty_StructuredFullSequentialRayData = (
    StructuredFullSequentialUnpolarizedRayData | StructuredFullSequentialPolarizedRayData
)


@dataclass(frozen=True, eq=False)
class FullSequentialRayPathExecMetadata(BaseExecMetadata):
    """Execution metadata for stitched full sequential ray path construction."""

    mode: BatchRayTraceMode
    """The mode used for the batch ray trace."""
    num_rays: int
    """The number of rays in the batch ray trace."""
    num_segments: int
    """The number of segments in the batch ray trace."""
    surfaces: tuple[int, ...]
    """The surfaces involved in the batch ray trace."""
    waves: dict[str, WavelengthData]
    """The wavelength data for the batch ray trace."""
    lens_units: PlainUnit
    """The lens units of the underlying system that the analysis was executed on."""

    _exclude_from_auto_str = ("lens_units",)

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "num_rays": "Number of Rays",
        "num_segments": "Number of Segments",
        "surfaces": "Surface Path",
    }


class FullSequentialRayPathResults(Generic[T_Intercept], ToolOutput[FullSequentialRayPathExecMetadata]):
    """Stitched full sequential ray paths assembled from per-surface batch traces."""

    def __init__(
        self,
        ray_data: _Ty_StructuredFullSequentialRayData,
        per_surface_results: dict[int, BatchRayTraceResults[T_Intercept]],
        metadata: FullSequentialRayPathExecMetadata,
        *args,
        **kwargs,
    ):
        """Initialize stitched path results from pre-assembled per-surface ray data."""
        super().__init__(ToolType.BatchRayTrace, metadata, *args, **kwargs)

        self.__ray_data = ray_data
        self.__per_surface_results = dict(per_surface_results)

    @classmethod
    def from_batch_results(
        cls,
        *,
        surfaces: tuple[int, ...],
        per_surface_results: dict[int, BatchRayTraceResults[T_Intercept]],
        opsys: "SeqSystem",
        name: str | None = None,
    ) -> "FullSequentialRayPathResults[T_Intercept]":
        """Construct stitched ray paths from per-surface batch ray trace results."""
        if len(surfaces) < 2:
            raise ValueError("Expected at least two surfaces to build a full sequential path.")

        target_surfaces = surfaces[1:]
        if not target_surfaces:
            raise ValueError("Expected at least one target surface to stitch ray paths.")

        missing = [s for s in target_surfaces if s not in per_surface_results]
        if missing:
            raise ValueError(f"Missing per-surface batch results for surfaces: {missing}.")

        first_result = per_surface_results[target_surfaces[0]]
        mode = first_result.metadata.mode

        for surf in target_surfaces[1:]:
            m = per_surface_results[surf].metadata
            if m.mode != mode:
                raise ValueError(
                    "All per-surface batch ray trace results must use the same tracing mode "
                    f"for stitching, but got {mode} and {m.mode}."
                )

        wave_names = tuple(first_result.data.keys())
        if not wave_names:
            raise RuntimeError("No wavelength data found while stitching full sequential ray paths.")

        lens_units = first_result.metadata.lens_units
        if mode.is_polarized:
            seg_dtype = FullSeqRaySegmentPolarized.get_dtype(quantity_as_float=True)
        else:
            seg_dtype = FullSeqRaySegmentBasic.get_dtype(quantity_as_float=True)

        source_surface = int(surfaces[0])
        wave_units = first_result.metadata.waves[wave_names[0]].wavelength.units

        transforms = [opsys[surf].global_transform for surf in target_surfaces]

        wave_ray_counts: dict[str, int] = {}
        total_rays = 0
        for wave_name in wave_names:
            num_rays_per_wave = first_result[wave_name].num_rays
            for surf in target_surfaces[1:]:
                other = per_surface_results[surf][wave_name]
                if other.num_rays != num_rays_per_wave:
                    raise ValueError(
                        "All per-surface batch results must contain the same number of rays per wavelength "
                        f"for stitching. Got {num_rays_per_wave} and {other.num_rays} for wave '{wave_name}'."
                    )

            wave_ray_counts[wave_name] = num_rays_per_wave
            total_rays += num_rays_per_wave

        # Two-pass construction: count segments first, then allocate once and fill in place.
        segs_per_ray_arr = np.zeros(total_rays, dtype=np.int32)
        wavelengths_arr = np.empty(total_rays, dtype=np.float32)

        ray_global_idx = 0
        total_segments = 0
        for wave_name in wave_names:
            wave_value = first_result.metadata.waves[wave_name].wavelength
            wave_blocks = [np.asarray(per_surface_results[surf][wave_name]) for surf in target_surfaces]

            for ray_idx in range(wave_ray_counts[wave_name]):
                seg_count = 0
                for level in range(len(target_surfaces)):
                    hit = wave_blocks[level][ray_idx]
                    if int(hit["error_code"]) != 0 or int(hit["vignette_code"]) != 0:
                        break
                    seg_count += 1

                segs_per_ray_arr[ray_global_idx] = seg_count
                wavelengths_arr[ray_global_idx] = float(wave_value.m)
                total_segments += seg_count
                ray_global_idx += 1

        segments_arr = np.empty(total_segments, dtype=seg_dtype)

        seg_global_idx = 0
        ray_global_idx = 0
        for wave_name in wave_names:
            wave_blocks = [np.asarray(per_surface_results[surf][wave_name]) for surf in target_surfaces]

            for ray_idx in range(wave_ray_counts[wave_name]):
                seg_count = int(segs_per_ray_arr[ray_global_idx])
                for level in range(seg_count):
                    hit = wave_blocks[level][ray_idx]
                    hit_obj = source_surface if level == 0 else int(target_surfaces[level])
                    status_val = RayStatus.Terminated if level == (seg_count - 1) else RayStatus.Parent

                    R_mat, offset = transforms[level]
                    global_pos = R_mat @ np.array([hit["x"], hit["y"], hit["z"]]) + offset.m
                    gx = global_pos[0]
                    gy = global_pos[1]
                    gz = global_pos[2]
                    global_dir = R_mat @ np.array([hit["l"], hit["m"], hit["n"]])
                    gl = global_dir[0]
                    gm = global_dir[1]
                    gn = global_dir[2]

                    intensity = float(hit["intensity"])

                    if mode.is_polarized:
                        ex = hit["ex"]
                        ey = hit["ey"]
                        ez = hit["ez"]

                        segments_arr[seg_global_idx] = (
                            np.int32(level),
                            np.int32(0),  # parent
                            np.int32(hit_obj),
                            status_val,
                            gx,
                            gy,
                            gz,
                            intensity,
                            gl,
                            gm,
                            gn,
                            ex,
                            ey,
                            ez,
                        )
                    else:
                        segments_arr[seg_global_idx] = (
                            np.int32(level),
                            np.int32(0),  # parent
                            np.int32(hit_obj),
                            status_val,
                            gx,
                            gy,
                            gz,
                            intensity,
                            gl,
                            gm,
                            gn,
                        )

                    seg_global_idx += 1

                ray_global_idx += 1

        wavelengths_q = Quantity(wavelengths_arr, wave_units)

        units_map: dict[str, PlainUnit] = {
            "x": lens_units,
            "y": lens_units,
            "z": lens_units,
            "intensity": Unit("W"),
        }

        if mode.is_polarized:
            arrcls = StructuredFullSequentialPolarizedRayData
        else:
            arrcls = StructuredFullSequentialUnpolarizedRayData

        ray_data = arrcls(
            segments_arr,
            segs_per_ray_arr,
            wavelengths_q,
            units_map.copy(),
        )

        base_meta = first_result.metadata.asdict()
        for key in ("mode", "num_rays", "waves", "lens_units"):
            base_meta.pop(key, None)

        meta = FullSequentialRayPathExecMetadata(
            **base_meta,
            mode=mode,
            num_rays=int(segs_per_ray_arr.size),
            num_segments=int(segments_arr.size),
            surfaces=tuple(int(s) for s in surfaces),
            waves=first_result.metadata.waves,
            lens_units=lens_units,
        )

        return cls(ray_data, per_surface_results, meta, name=name)

    def __getitem__(
        self, ray_index: int | slice
    ) -> StructuredSeqSegmentData[FullSeqRaySegmentBasic] | StructuredSeqSegmentData[FullSeqRaySegmentPolarized]:
        """Get stitched segment data for a single ray or a slice of rays.

        Parameters
        ----------
        ray_index : int | slice
            Index or slice of rays to retrieve.

        Returns
        -------
        :class:`.StructuredSeqSegmentData`
            Stitched segment data for the specified ray(s).
        """
        return self.__ray_data[ray_index]

    @property
    def ray_data(self) -> _Ty_StructuredFullSequentialRayData:
        """Underlying stitched ray container."""
        return self.__ray_data

    @property
    def data(self):
        """All stitched segment data for all rays."""
        return self.__ray_data.data

    @property
    def num_rays(self) -> int:
        """Number of stitched rays in this result."""
        return self.__ray_data.num_rays

    @property
    def num_segs_per_ray(self) -> Int32ArrayTy:
        """Number of stitched points per ray."""
        return self.__ray_data.num_segs_per_ray

    @property
    def wavelengths(self):
        """Wavelength value for each stitched ray."""
        return self.__ray_data.wavelengths

    @property
    def per_surface_results(self) -> dict[int, BatchRayTraceResults[T_Intercept]]:
        """Intermediate per-surface batch results used to build stitched ray paths."""
        return self.__per_surface_results.copy()
