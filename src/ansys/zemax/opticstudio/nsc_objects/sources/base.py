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

"""Base NSC source object type and associated logic."""

import abc
from dataclasses import dataclass
import logging
import math
import numbers
from typing import TYPE_CHECKING, ClassVar, Literal, overload
import warnings

from ... import Quantity
from ..._typing import TypeVar
from ...enums.nscobjects import SourceArrayType
from ...env import logdetail
from ...model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
from ...parameter.base import _ParameterInfo
from ...parameter.sources import (
    NumRaysParameter,
    PowerParameter,
    SourceArrayCircleRadiusParameter,
    SourceArrayNumSourceRingsParameter,
    SourceArrayNumSourcesParameter,
    SourceArrayRectNumXSourcesParameter,
    SourceArrayRectNumYSourcesParameter,
    SourceArrayRectSpacingXParameter,
    SourceArrayRectSpacingYParameter,
    SourceArrayRingSpacingParameter,
    WavenumberParameter,
)
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.misc import classproperty
from ...utilities.net import get_zosapi_symbol
from ...utilities.strings import indent
from ...utilities.units import lens_quantity, to_quantity
from ..nscobj import NscObject, NscObjectData

if TYPE_CHECKING:
    from ...opsys.nsc import NscSystem

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class SourceObjectData(NscObjectData, abc.ABC):
    """Data common to non-sequential source objects."""

    num_analysis_rays: int = 0
    """Number of analysis rays for the source."""
    num_layout_rays: int = 0
    """Number of layout rays for the source."""
    power: RealQuantityTy = Quantity(0.0, "W")
    """Power of the source."""
    wave_number: int = 0
    """Wavelength number of the source.

    This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
    indicates randomized wavelength selection for each ray.
    """

    _value_formatter = {
        **NscObjectData._value_formatter,
        "num_analysis_rays": lambda v: f"{Quantity(v):~#P}",
        "num_layout_rays": lambda v: f"{Quantity(v):~#P}",
    }

    _exclude_from_auto_str = ("material",)

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the source data.

        Parameters
        ----------
        num_analysis_rays : int
            Number of analysis rays for the source.

            Default: 1000.

        num_layout_rays : int
            Number of layout rays for the source.

            Default: 11.

        power : :class:`pint.Quantity` | float | int | str
            Optical power of the source.

            If a value is specified without units, it is assumed to be in watts.

            Default: 1.0.

        wave_number : int
            Wavelength number of the source.

            This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
            indicates randomized wavelength selection for each ray.

            Default: 0.

        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.
        """
        super().__init__(material="", x=x, y=y, z=z, tx=tx, ty=ty, tz=tz)

        if not isinstance(num_analysis_rays, numbers.Integral) or num_analysis_rays < 0:
            raise ValueError("num_analysis_rays must be a non-negative integer")
        if not isinstance(num_layout_rays, numbers.Integral) or num_layout_rays < 0:
            raise ValueError("num_layout_rays must be a non-negative integer")

        power = to_quantity(power, "W")
        if power.m < 0.0:
            raise ValueError("power must be a non-negative value")

        object.__setattr__(self, "num_analysis_rays", num_analysis_rays)
        object.__setattr__(self, "num_layout_rays", num_layout_rays)
        object.__setattr__(self, "power", power)
        object.__setattr__(self, "wave_number", wave_number)


T_SourceObjData = TypeVar("T_SourceObjData", bound=SourceObjectData, covariant=True, default=SourceObjectData)


@dataclass(frozen=True)
class SourceArrayData(OpticalModelDependentData):
    """Data class for source array settings."""

    _array_type: ClassVar[SourceArrayType]

    @classproperty
    def array_type(cls) -> SourceArrayType:
        """Return the array type of the source array."""
        return cls._array_type

    @property
    def description(self) -> str:
        """Return a description of the source array data."""
        return f"{self.array_type.name} Source Array Data"

    @property
    @abc.abstractmethod
    def num_sources(self) -> int:
        """Return the number of sources in the array."""
        ...


T_ArrayData = TypeVar("T_ArrayData", bound=SourceArrayData)


class BaseSourceArraySettings(OpticalModelDependentBase[T_ArrayData, "SourceObject"]):
    """Base class for source array settings."""

    data_class_type = SourceArrayData

    @property
    def array_type(self) -> SourceArrayType | None:
        """The type of the source array."""
        at = int(self.TheSettings.ArrayType)
        if at == 0:
            return None
        return SourceArrayType(at)

    @property
    def num_sources(self) -> int:
        """Return the number of sources in the array."""
        return self.getdata().num_sources

    @property
    def TheSettings(self):
        """The settings for the current array type."""
        return self.owner.TheRow.SourcesData

    # fmt: off
    @overload
    def infer_as(self, arr_type: Literal[SourceArrayType.Rectangular, "Rectangular"]) -> "RectangularSourceArraySettings": ... # noqa: E501
    @overload
    def infer_as(self, arr_type: Literal[SourceArrayType.Circular, "Circular"]) -> "CircularSourceArraySettings": ... # noqa: E501
    @overload
    def infer_as(self, arr_type: Literal[SourceArrayType.Hexapolar, "Hexapolar"]) -> "HexapolarSourceArraySettings": ... # noqa: E501
    @overload
    def infer_as(self, arr_type: Literal[SourceArrayType.Hexagonal, "Hexagonal"]) -> "HexagonalSourceArraySettings": ... # noqa: E501
    # fmt: on

    def infer_as(self, arr_type: SourceArrayType | str):  # pyright: ignore[reportInconsistentOverload]
        """Infer the source array settings as a specific source array type.

        This does not change the underlying source array type or class of this settings object, it only returns
        the source array settings object itself with no modifications or any other operations. It primarily exists
        as a convenience method for type hinting purposes.

        Parameters
        ----------
        arr_type : :class:`.SourceArrayType` | str
            The source array type to infer as.

        Returns
        -------
        arr : :class:`.BaseSourceArraySettings`
            This source array settings object (``self``), but with the type hint of the specific source array
            settings class corresponding to the given source array type.
        """
        return self


@dataclass(init=False, frozen=True)
class RectangularSourceArrayData(SourceArrayData):
    """Data class for rectangular source array settings."""

    _array_type = SourceArrayType.Rectangular

    nx: int
    """Number of sources in the x-direction of the rectangular source array."""
    ny: int
    """Number of sources in the y-direction of the rectangular source array."""
    dx: RealQuantityTy
    """Spacing between sources in the x-direction of the rectangular source array."""
    dy: RealQuantityTy
    """Spacing between sources in the y-direction of the rectangular source array."""

    def __init__(
        self,
        *,
        nx: int = 0,
        ny: int = 0,
        dx: ConvertableToRealScalarQuantityTy = 0.0,
        dy: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the rectangular source array data.

        Parameters
        ----------
        nx : int
            Number of sources in the x-direction of the rectangular source array.

            Default: 0.

        ny : int
            Number of sources in the y-direction of the rectangular source array.

            Default: 0.

        dx : :class:`pint.Quantity` | float | int | str
            Spacing between sources in the x-direction of the rectangular source array.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        dy : :class:`pint.Quantity` | float | int | str
            Spacing between sources in the y-direction of the rectangular source array.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        object.__setattr__(self, "nx", nx)
        if nx < 0:
            raise ValueError("nx must be non-negative")
        if nx > 2000:
            raise ValueError("nx must be less than or equal to 2000")
        object.__setattr__(self, "ny", ny)
        if ny < 0:
            raise ValueError("ny must be non-negative")
        if ny > 2000:
            raise ValueError("ny must be less than or equal to 2000")
        object.__setattr__(self, "dx", lens_quantity(dx))
        object.__setattr__(self, "dy", lens_quantity(dy))

    @property
    def description(self) -> str:
        """A description of the rectangular source array data."""
        dx = self.format_value("dx", spec=".3f")
        dy = self.format_value("dy", spec=".3f")
        return super().description + f": (nx, ny) = ({self.nx}, {self.ny}), (dx, dy) = ({dx}, {dy})"

    @property
    def num_sources(self) -> int:
        """The total number of sources in the rectangular source array."""
        return self.nx * self.ny


class RectangularSourceArraySettings(BaseSourceArraySettings[RectangularSourceArrayData]):
    """Settings class for rectangular source arrays."""

    data_class_type = RectangularSourceArrayData

    _param_metadata = {
        **BaseSourceArraySettings._param_metadata,
        "nx": _ParameterInfo(SourceArrayRectNumXSourcesParameter),
        "ny": _ParameterInfo(SourceArrayRectNumYSourcesParameter),
        "dx": _ParameterInfo(SourceArrayRectSpacingXParameter),
        "dy": _ParameterInfo(SourceArrayRectSpacingYParameter),
    }

    @property
    def nx(self) -> SourceArrayRectNumXSourcesParameter:
        """The number of sources in the x-direction of the rectangular source array."""
        return self._nx

    @nx.setter
    def nx(self, value: int):
        self._nx.value = value

    @property
    def ny(self) -> SourceArrayRectNumYSourcesParameter:
        """The number of sources in the y-direction of the rectangular source array."""
        return self._ny

    @ny.setter
    def ny(self, value: int):
        self._ny.value = value

    @property
    def dx(self) -> SourceArrayRectSpacingXParameter:
        """The spacing between sources in the x-direction of the rectangular source array."""
        return self._dx

    @dx.setter
    def dx(self, value: ConvertableToRealScalarQuantityTy):
        self._dx.value = value

    @property
    def dy(self) -> SourceArrayRectSpacingYParameter:
        """The spacing between sources in the y-direction of the rectangular source array."""
        return self._dy

    @dy.setter
    def dy(self, value: ConvertableToRealScalarQuantityTy):
        self._dy.value = value


@dataclass(init=False, frozen=True)
class CircularSourceArrayData(SourceArrayData):
    """Data class for circular source array settings."""

    _array_type = SourceArrayType.Circular

    n: int
    """The number of sources in the circular source array."""
    radius: RealQuantityTy
    """The radius of the circular source array."""

    def __init__(self, *, n: int = 0, radius: ConvertableToRealScalarQuantityTy = 0):
        """Initialize the circular source array data.

        Parameters
        ----------
        n : int
            The number of sources in the circular source array.

            Default: 0.

        radius : :class:`pint.Quantity` | float | int | str
            The radius of the circular source array.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        object.__setattr__(self, "n", n)
        if self.n < 0:
            raise ValueError("The number of sources 'n' must be a non-negative integer.")
        object.__setattr__(self, "radius", lens_quantity(radius))
        if self.radius.m < 0:
            raise ValueError("The radius must be a non-negative value.")

    @property
    def description(self) -> str:
        """A description of the circular source array data."""
        radius = self.format_value("radius", spec=".3f")
        return super().description + f": n = {self.n}, radius = {radius}"

    @property
    def num_sources(self) -> int:
        """The total number of sources in the circular source array."""
        return self.n


class CircularSourceArraySettings(BaseSourceArraySettings[CircularSourceArrayData]):
    """Settings class for circular source arrays."""

    data_class_type = CircularSourceArrayData

    _param_metadata = {
        **BaseSourceArraySettings._param_metadata,
        "n": _ParameterInfo(SourceArrayNumSourcesParameter),
        "radius": _ParameterInfo(SourceArrayCircleRadiusParameter),
    }

    @property
    def n(self) -> SourceArrayNumSourcesParameter:
        """The number of sources in the circular source array."""
        return self._n

    @n.setter
    def n(self, value: int):
        self._n.value = value

    @property
    def radius(self) -> SourceArrayCircleRadiusParameter:
        """The radius of the circular source array."""
        return self._radius

    @radius.setter
    def radius(self, value: ConvertableToRealScalarQuantityTy):
        self._radius.value = value


@dataclass(init=False, frozen=True)
class HexapolarSourceArrayData(SourceArrayData):
    """Data class for hexapolar source array settings."""

    _array_type = SourceArrayType.Hexapolar

    n_rings: int
    """The number of rings in the hexapolar source array."""
    spacing: RealQuantityTy
    """The spacing between rings in the hexapolar source array."""

    def __init__(self, *, n_rings: int = 0, spacing: ConvertableToRealScalarQuantityTy = 0):
        """Initialize the hexapolar source array data.

        Parameters
        ----------
        n_rings : int
            The number of rings in the hexapolar source array.

            Default: 0.

        spacing : :class:`pint.Quantity` | float | int | str
            The spacing between rings in the hexapolar source array.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        object.__setattr__(self, "n_rings", n_rings)
        if self.n_rings < 0:
            raise ValueError("The number of rings 'n_rings' must be a non-negative integer.")
        if self.n_rings > 20:
            raise ValueError("The number of rings 'n_rings' must not exceed 20.")
        object.__setattr__(self, "spacing", lens_quantity(spacing))

    @property
    def description(self) -> str:
        """A description of the hexapolar source array data."""
        spacing = self.format_value("spacing", spec=".3f")
        return super().description + f": n_rings = {self.n_rings}, spacing = {spacing}"

    @property
    def num_sources(self) -> int:
        """Calculate the total number of sources in the hexapolar array."""
        nr = self.n_rings - 1
        return 1 + 6 * nr * (nr + 1) // 2


class HexapolarSourceArraySettings(BaseSourceArraySettings[HexapolarSourceArrayData]):
    """Settings class for hexapolar source arrays."""

    data_class_type = HexapolarSourceArrayData

    _param_metadata = {
        **BaseSourceArraySettings._param_metadata,
        "n_rings": _ParameterInfo(SourceArrayNumSourceRingsParameter),
        "spacing": _ParameterInfo(SourceArrayRingSpacingParameter),
    }

    @property
    def n_rings(self) -> SourceArrayNumSourceRingsParameter:
        """The number of rings in the hexapolar source array."""
        return self._n_rings

    @n_rings.setter
    def n_rings(self, value: int):
        self._n_rings.value = value

    @property
    def spacing(self) -> SourceArrayRingSpacingParameter:
        """The spacing between rings in the hexapolar source array."""
        return self._spacing

    @spacing.setter
    def spacing(self, value: ConvertableToRealScalarQuantityTy):
        self._spacing.value = value


@dataclass(init=False, frozen=True)
class HexagonalSourceArrayData(SourceArrayData):
    """Data class for hexagonal source array settings."""

    _array_type = SourceArrayType.Hexagonal

    n_rings: int
    """The number of rings in the hexagonal source array."""
    spacing: RealQuantityTy
    """The spacing between rings in the hexagonal source array."""

    def __init__(self, *, n_rings: int = 0, spacing: ConvertableToRealScalarQuantityTy = 0):
        """Initialize the hexagonal source array data.

        Parameters
        ----------
        n_rings : int
            The number of rings in the hexagonal source array.

            Default: 0.

        spacing : :class:`pint.Quantity` | float | int | str
            The spacing between rings in the hexagonal source array.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
        object.__setattr__(self, "n_rings", n_rings)
        if self.n_rings < 0:
            raise ValueError("The number of rings 'n_rings' must be a non-negative integer.")
        if self.n_rings > 20:
            raise ValueError("The number of rings 'n_rings' must not exceed 20.")
        object.__setattr__(self, "spacing", lens_quantity(spacing))

    @property
    def description(self) -> str:
        """A description of the hexagonal source array data."""
        spacing = self.format_value("spacing", spec=".3f")
        return super().description + f": n_rings = {self.n_rings}, spacing = {spacing}"

    @property
    def num_sources(self) -> int:
        """Calculate the total number of sources in the hexagonal array."""
        nr = self.n_rings - 1
        return 1 + 6 * nr * (nr + 1) // 2


class HexagonalSourceArraySettings(BaseSourceArraySettings[HexagonalSourceArrayData]):
    """Settings class for hexagonal source arrays."""

    data_class_type = HexagonalSourceArrayData

    _param_metadata = {
        **BaseSourceArraySettings._param_metadata,
        "n_rings": _ParameterInfo(SourceArrayNumSourceRingsParameter),
        "spacing": _ParameterInfo(SourceArrayRingSpacingParameter),
    }

    @property
    def n_rings(self) -> SourceArrayNumSourceRingsParameter:
        """The number of rings in the hexagonal source array."""
        return self._n_rings

    @n_rings.setter
    def n_rings(self, value: int):
        self._n_rings.value = value

    @property
    def spacing(self) -> SourceArrayRingSpacingParameter:
        """The spacing between rings in the hexagonal source array."""
        return self._spacing

    @spacing.setter
    def spacing(self, value: ConvertableToRealScalarQuantityTy):
        self._spacing.value = value


class SourceObject(NscObject[T_SourceObjData], abc.ABC):
    """Abstract base type for a non-sequential mode source object."""

    data_class_type = SourceObjectData

    _api_data_name = "IObjectSources"

    _param_metadata = {
        **NscObject._param_metadata,
        "num_analysis_rays": _ParameterInfo(NumRaysParameter, "TheData.NumberOfAnalysisRaysCell", rays_type="analysis"),
        "num_layout_rays": _ParameterInfo(NumRaysParameter, "TheData.NumberOfLayoutRaysCell", rays_type="layout"),
        "power": _ParameterInfo(PowerParameter, "TheData.PowerCell"),
        "wave_number": _ParameterInfo(WavenumberParameter, "TheData.WaveNumberCell"),
    }

    def __init__(self, Row, owner: "NscSystem"):
        """Initialize the source object.

        Parameters
        ----------
        Row : Any
            The row in the ZOS-API data structure corresponding to this source object.

        owner : :class:`NscSystem`
            The owner of this source object.
        """
        super().__init__(Row, owner)

        self._refresh_array_settings()

    def _refresh_array_settings(self):
        self.__array_settings = _wrap_array_settings(self)

    def _on_type_change(self):
        super()._on_type_change()
        self._refresh_array_settings()

    def __str__(self) -> str:
        """Make a string representation of the source object."""
        s = super().__str__()

        s += f"\n\n    Initial Phase    : {self.initial_phase:~P}"
        s += f"\n    Coherence Length : {self.coherence_length:~P}"

        if self.use_random_polarization:
            s += "\n\n    Ex : Random Polarization\n    Ey : Random Polarization"
        else:
            ex_mag = abs(self.ex)
            ex_phase = math.atan2(self.ex.imag, self.ex.real)
            ey_mag = abs(self.ey)
            ey_phase = math.atan2(self.ey.imag, self.ey.real)
            s += f"\n\n    Ex : {ex_mag} exp({ex_phase} i)\n    Ey : {ey_mag} exp({ey_phase} i)"

        s += f"\n\n    Reverse Rays             : {self.use_reverse_rays}"
        s += f"\n    Pre-Propagation Distance : {self.pre_propagation_distance:~P}"
        s += f"\n    Bulk Scatter Mode        : {self.bulk_scatter_mode.capitalize()}"
        s += f"\n    Sampling Method          : {self.sampling_method.capitalize()}"

        if self.array_settings is not None:
            s += f"\n\n{indent(self.array_settings)}"

        return s

    @property
    def is_detector(self) -> Literal[False]:
        """Return false as this NSC object is not of detector type."""
        return False

    @property
    def is_source(self) -> Literal[True]:
        """Return true as this NSC object is of source type."""
        return True

    @property
    def use_random_polarization(self) -> bool:
        """Return true if the source uses random polarization, false otherwise."""
        return bool(self.TheRow.SourcesData.RandomPolarization)

    @use_random_polarization.setter
    def use_random_polarization(self, value: bool):
        self.TheRow.SourcesData.RandomPolarization = bool(value)

    @property
    def ex(self) -> complex:
        """The x-component of the source's electric field."""
        mag = float(self.TheRow.SourcesData.Jx)
        phase = math.radians(float(self.TheRow.SourcesData.XPhase))
        return mag * complex(math.cos(phase), math.sin(phase))

    @ex.setter
    def ex(self, value: complex | float):
        value = complex(value)
        mag = abs(value)
        phase = math.atan2(value.imag, value.real)
        self.TheRow.SourcesData.Jx = mag
        self.TheRow.SourcesData.XPhase = math.degrees(phase)
        logger.info("Set '%s' Ex to: %f exp(%f i)", self.name, mag, phase)
        self.use_random_polarization = False

    @property
    def ey(self) -> complex:
        """The y-component of the source's electric field."""
        mag = float(self.TheRow.SourcesData.Jy)
        phase = math.radians(float(self.TheRow.SourcesData.YPhase))
        return mag * complex(math.cos(phase), math.sin(phase))

    @ey.setter
    def ey(self, value: complex | float):
        value = complex(value)
        mag = abs(value)
        phase = math.atan2(value.imag, value.real)
        self.TheRow.SourcesData.Jy = mag
        self.TheRow.SourcesData.YPhase = math.degrees(phase)
        logger.info("Set '%s' Ey to: %f exp(%f i)", self.name, mag, phase)
        self.use_random_polarization = False

    @property
    def initial_phase(self) -> RealQuantityTy:
        """The initial phase of the source."""
        return to_quantity(float(self.TheRow.SourcesData.InitialPhaseDeg), "deg")

    @initial_phase.setter
    def initial_phase(self, value: ConvertableToRealScalarQuantityTy):
        self.TheRow.SourcesData.InitialPhaseDeg = float(to_quantity(value, "deg").magnitude)

    @property
    def coherence_length(self) -> RealQuantityTy:
        """The coherence length of the source."""
        return lens_quantity(float(self.TheRow.SourcesData.CoherenceLength), opsys=self.opsys)

    @coherence_length.setter
    def coherence_length(self, value: ConvertableToRealScalarQuantityTy):
        self.TheRow.SourcesData.CoherenceLength = float(lens_quantity(value, opsys=self.opsys).magnitude)

    @property
    def pre_propagation_distance(self) -> RealQuantityTy:
        """The pre-propagation distance of the source."""
        return lens_quantity(float(self.TheRow.SourcesData.PrePropagation), opsys=self.opsys)

    @pre_propagation_distance.setter
    def pre_propagation_distance(self, value: ConvertableToRealScalarQuantityTy):
        self.TheRow.SourcesData.PrePropagation = float(lens_quantity(value, opsys=self.opsys).magnitude)

    @property
    def use_reverse_rays(self) -> bool:
        """Return true if the source uses reverse rays, false otherwise."""
        return bool(self.TheRow.SourcesData.ReverseRays)

    @use_reverse_rays.setter
    def use_reverse_rays(self, value: bool):
        self.TheRow.SourcesData.ReverseRays = bool(value)

    @property
    def array_settings(self) -> BaseSourceArraySettings | None:
        """The array settings of the source, or None if it is not an array source."""
        return self.__array_settings

    @property
    def array_type(self) -> SourceArrayType | None:
        """The array type of the source, or None if it is not an array source."""
        at = int(self.TheRow.SourcesData.ArrayType)
        if at == 0:
            return None
        return SourceArrayType(at)

    @property
    def is_array(self) -> bool:
        """Return true if the source is an array source, false otherwise."""
        return self.array_type is not None

    @property
    def sampling_method(self) -> Literal["random", "sobol"]:
        """The sampling method of the source."""
        sampling_method_symbol = self.TheRow.SourcesData.SamplingMethod
        if sampling_method_symbol == get_zosapi_symbol("Editors.NCE.SourceSamplingMethod.Random"):
            return "random"
        if sampling_method_symbol == get_zosapi_symbol("Editors.NCE.SourceSamplingMethod.Sobol"):
            return "sobol"
        return "random"  # Default to random if unknown

    @sampling_method.setter
    def sampling_method(self, value: Literal["random", "sobol"]):
        self.TheRow.SourcesData.SamplingMethod = get_zosapi_symbol(
            f"Editors.NCE.SourceSamplingMethod.{value.capitalize()}"
        )

    @property
    def bulk_scatter_mode(self) -> Literal["many", "once", "never"]:
        """The bulk scatter mode of the source."""
        bsm = self.TheRow.SourcesData.BulkScatter
        if bsm == get_zosapi_symbol("Editors.NCE.SourceBulkScatterMode.Many"):
            return "many"
        if bsm == get_zosapi_symbol("Editors.NCE.SourceBulkScatterMode.Once"):
            return "once"
        if bsm == get_zosapi_symbol("Editors.NCE.SourceBulkScatterMode.Never"):
            return "never"
        return "many"  # Default to many if unknown

    @bulk_scatter_mode.setter
    def bulk_scatter_mode(self, value: Literal["many", "once", "never"]):
        self.TheRow.SourcesData.BulkScatter = get_zosapi_symbol(
            f"Editors.NCE.SourceBulkScatterMode.{value.capitalize()}"
        )

    @property
    def num_analysis_rays(self) -> NumRaysParameter:
        """Number of analysis rays that the source produces."""
        return self._num_analysis_rays

    @num_analysis_rays.setter
    def num_analysis_rays(self, value: int):
        self._num_analysis_rays.value = value

    @property
    def num_layout_rays(self) -> NumRaysParameter:
        """Number of layout rays that the source produces."""
        return self._num_layout_rays

    @num_layout_rays.setter
    def num_layout_rays(self, value: int):
        self._num_layout_rays.value = value

    @property
    def total_num_analysis_rays(self) -> int:
        """Total number of analysis rays, accounting for array settings."""
        if arr_settings := self.array_settings:
            return self.num_analysis_rays.value * arr_settings.num_sources
        return self.num_analysis_rays.value

    @property
    def total_num_layout_rays(self) -> int:
        """Total number of layout rays, accounting for array settings."""
        if arr_settings := self.array_settings:
            return self.num_layout_rays.value * arr_settings.num_sources
        return self.num_layout_rays.value

    @property
    def power(self) -> PowerParameter:
        """Power of the source."""
        return self._power

    @power.setter
    def power(self, value: ConvertableToRealScalarQuantityTy):
        self._power.value = value

    @property
    def total_power(self) -> RealQuantityTy:
        """Total power of the source, accounting for array settings."""
        if arr_settings := self.array_settings:
            return self.power.value * arr_settings.num_sources
        return self.power.value

    @property
    def wave_number(self) -> WavenumberParameter:
        """Number of the wave source produces (or zero for randomized polychromatic)."""
        return self._wave_number

    @wave_number.setter
    def wave_number(self, value: int):
        self._wave_number.value = value

    # fmt: off
    @overload
    def change_array_settings(self, new_type: None) -> None: ...
    @overload # noqa: E301
    def change_array_settings(
        self, new_type: Literal[SourceArrayType.Rectangular, "Rectangular"],
        *,
        nx: int | None=..., ny: int | None=...,
        dx: ConvertableToRealScalarQuantityTy | None=..., dy: ConvertableToRealScalarQuantityTy | None=...,
    ) -> RectangularSourceArraySettings: ...
    @overload # noqa: E301
    def change_array_settings(
        self, new_type: Literal[SourceArrayType.Circular, "Circular"],
        *,
        n: int | None=...,
        radius: ConvertableToRealScalarQuantityTy | None=...,
    ) -> CircularSourceArraySettings: ...
    @overload # noqa: E301
    def change_array_settings(
        self, new_type: Literal[SourceArrayType.Hexapolar, "Hexapolar"],
        *,
        n_rings: int | None=...,
        spacing: ConvertableToRealScalarQuantityTy | None=...,
    ) -> HexapolarSourceArraySettings: ...
    @overload # noqa: E301
    def change_array_settings(
        self, new_type: Literal[SourceArrayType.Hexagonal, "Hexagonal"],
        *,
        n_rings: int | None=...,
        spacing: ConvertableToRealScalarQuantityTy | None=...,
    ) -> HexagonalSourceArraySettings: ...
    # fmt: on

    def change_array_settings(self, new_type: SourceArrayType | str | None, **kwargs):
        """Change the array settings of the source.

        Parameters
        ----------
        new_type : :class:`.SourceArrayType` | str | None
            The new array type to set. Can be a :class:`.SourceArrayType` enum member, a string
            representing the type, or None to remove the array settings.

        **kwargs
            Additional keyword arguments to update the array settings.

        Returns
        -------
        The updated array settings object, or None if the array was removed.
        """
        if isinstance(new_type, str):
            if new_type.casefold() == "none":
                new_type = None
            else:
                new_type = SourceArrayType[new_type.capitalize()]

        prev_arr_type = self.array_type
        if prev_arr_type == new_type:
            msg = f"Source '{self.name}' already has array type '{prev_arr_type}', "
            if kwargs:
                msg += "but the settings will be updated with the provided keyword arguments."
            else:
                msg += "and no new settings were provided, so doing nothing."
            warnings.warn(msg)
        else:
            self.TheRow.SourcesData.ArrayType = get_zosapi_symbol("Editors.NCE.ArrayMode")(
                new_type.value if new_type is not None else 0
            )
            logdetail(
                logger,
                "Changed array type of source '%s' from %s -> %s",
                self.name,
                prev_arr_type.name if prev_arr_type is not None else "None",
                new_type.name if new_type is not None else "None",
            )
            self._refresh_array_settings()

        for key, value in kwargs.items():
            if hasattr(self.array_settings, key):
                setattr(self.array_settings, key, value)
            else:
                warnings.warn(
                    f"Source '{self.name}' array settings has no attribute '{key}', ignoring this keyword argument."
                )

        return self.array_settings

    def make_rectangular_array(
        self,
        *,
        nx: int = 3,
        ny: int = 3,
        dx: ConvertableToRealScalarQuantityTy = 1.0,
        dy: ConvertableToRealScalarQuantityTy = 1.0,
    ) -> RectangularSourceArraySettings:
        """Create a rectangular array for the source.

        .. note::

            This is equivalent to calling :meth:`.change_array_settings` with :obj:`SourceArrayType.Rectangular`.

        Parameters
        ----------
        nx : int
            Number of elements in the x-direction.

            Default: 3

        ny : int
            Number of elements in the y-direction.

            Default: 3

        dx : :class:`pint.Quantity` | float | int | str
            Spacing between elements in the x-direction.

            Default: 1.0 (in lens units)

        dy : :class:`pint.Quantity` | float | int | str
            Spacing between elements in the y-direction.

            Default: 1.0 (in lens units)

        Returns
        -------
        arr_settings : :class:`RectangularSourceArraySettings`
            The settings of the created rectangular array.
        """
        return self.change_array_settings(SourceArrayType.Rectangular, nx=nx, ny=ny, dx=dx, dy=dy)

    def make_circular_array(
        self,
        *,
        n: int = 6,
        radius: ConvertableToRealScalarQuantityTy = 1.0,
    ) -> CircularSourceArraySettings:
        """Create a circular array for the source.

        .. note::

            This is equivalent to calling :meth:`.change_array_settings` with :obj:`SourceArrayType.Circular`.

        Parameters
        ----------
        n : int
            Number of elements in the circular array.

            Default: 6

        radius : :class:`pint.Quantity` | float | int | str
            Radius of the circular array.

            Default: 1.0 (in lens units)

        Returns
        -------
        arr_settings : :class:`CircularSourceArraySettings`
            The settings of the created circular array.
        """
        return self.change_array_settings(SourceArrayType.Circular, n=n, radius=radius)

    def make_hexapolar_array(
        self,
        *,
        n_rings: int = 6,
        spacing: ConvertableToRealScalarQuantityTy = 1.0,
    ) -> HexapolarSourceArraySettings:
        """Create a hexapolar array for the source.

        .. note::

            This is equivalent to calling :meth:`.change_array_settings` with :obj:`SourceArrayType.Hexapolar`.

        Parameters
        ----------
        n_rings : int
            Number of rings in the hexapolar array.

            Default: 6

        spacing : :class:`pint.Quantity` | float | int | str
            Spacing between rings in the hexapolar array.

            Default: 1.0 (in lens units)

        Returns
        -------
        arr_settings : :class:`HexapolarSourceArraySettings`
            The settings of the created hexapolar array.
        """
        return self.change_array_settings(SourceArrayType.Hexapolar, n_rings=n_rings, spacing=spacing)

    def make_hexagonal_array(
        self,
        *,
        n_rings: int = 6,
        spacing: ConvertableToRealScalarQuantityTy = 1.0,
    ) -> HexagonalSourceArraySettings:
        """Create a hexagonal array for the source.

        .. note::

            This is equivalent to calling :meth:`.change_array_settings` with :obj:`SourceArrayType.Hexagonal`.

        Parameters
        ----------
        n_rings : int
            Number of rings in the hexagonal array.

            Default: 6

        spacing : :class:`pint.Quantity` | float | int | str
            Spacing between rings in the hexagonal array.

            Default: 1.0 (in lens units)

        Returns
        -------
        arr_settings : :class:`HexagonalSourceArraySettings`
            The settings of the created hexagonal array.
        """
        return self.change_array_settings(SourceArrayType.Hexagonal, n_rings=n_rings, spacing=spacing)

    def remove_array(self) -> None:
        """Remove the array settings from the source."""
        self.change_array_settings(None)


def _wrap_array_settings(owner: "SourceObject"):
    match owner.array_type:
        case None:
            return None
        case SourceArrayType.Rectangular:
            return RectangularSourceArraySettings(owner)
        case SourceArrayType.Circular:
            return CircularSourceArraySettings(owner)
        case SourceArrayType.Hexapolar:
            return HexapolarSourceArraySettings(owner)
        case SourceArrayType.Hexagonal:
            return HexagonalSourceArraySettings(owner)
        case _:
            raise NotImplementedError(f"Unsupported array type: {owner.array_type}")
