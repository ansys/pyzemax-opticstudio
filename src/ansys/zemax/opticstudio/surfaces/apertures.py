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

"""Sequential surface apertures."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generator, Literal, overload

from .. import Quantity
from .._typing import TypeVar
from ..enums.apertures import SurfaceApertureType
from ..env import logdetail
from ..model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
from ..parameter.apertures import (
    SurfaceApertureDecenterXParameter,
    SurfaceApertureDecenterYParameter,
    SurfaceCircularApertureMaxRadiusParameter,
    SurfaceCircularApertureMinRadiusParameter,
    SurfaceCircularObscurationMaxRadiusParameter,
    SurfaceCircularObscurationMinRadiusParameter,
    SurfaceEllipticalApertureHalfWidthXParameter,
    SurfaceEllipticalApertureHalfWidthYParameter,
    SurfaceEllipticalObscurationHalfWidthXParameter,
    SurfaceEllipticalObscurationHalfWidthYParameter,
    SurfaceRectangularApertureHalfWidthXParameter,
    SurfaceRectangularApertureHalfWidthYParameter,
    SurfaceRectangularObscurationHalfWidthXParameter,
    SurfaceRectangularObscurationHalfWidthYParameter,
    SurfaceSpiderApertureArmWidthParameter,
    SurfaceSpiderNumberOfArmsParameter,
    SurfaceUserDefinedApertureScaleParameter,
)
from ..parameter.base import _ParameterInfo
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy, RealValueOrQuantityTy
from ..utilities.misc import classproperty
from ..utilities.strings import quoted, suggest_matches
from ..utilities.units import dimensionless_quantity, lens_quantity

if TYPE_CHECKING:
    from .surface import Surface

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SurfaceApertureData(OpticalModelDependentData):
    """Data class representing the frozen aperture data for a surface."""

    _aper_type: ClassVar[SurfaceApertureType]

    @classproperty
    def aperture_type(cls) -> SurfaceApertureType:
        """Type of aperture."""
        return cls._aper_type

    @property
    def description(self) -> str:
        """A brief, one-liner description of the aperture data."""
        return f"{self.aperture_type.name} Data"


T_AperData = TypeVar("T_AperData", bound=SurfaceApertureData)


class BaseApertureSettings(OpticalModelDependentBase[T_AperData, "Surface"]):
    """Base class for aperture settings."""

    data_class_type = SurfaceApertureData

    @property
    def aperture_type(self) -> SurfaceApertureType | None:
        """The type of aperture."""
        at = int(self.TheSettings.Type)
        if at == 0:
            return None
        return SurfaceApertureType(at)

    @property
    def is_read_only(self) -> bool:
        """Whether the aperture settings are read-only."""
        return bool(self.TheSettings.IsReadOnly)

    @property
    def TheSettings(self):
        """The settings for the current aperture type."""
        return self.owner.TheLDERow.ApertureData.CurrentTypeSettings

    # fmt: off
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.FloatingAperture, "FloatingAperture"]) -> "FloatingApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.CircularAperture, "CircularAperture"]) -> "CircularApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.CircularObscuration, "CircularObscuration"]) -> "CircularObscurationSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.EllipticalAperture, "EllipticalAperture"]) -> "EllipticalApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.EllipticalObscuration, "EllipticalObscuration"]) -> "EllipticalObscurationSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.RectangularAperture, "RectangularAperture"]) -> "RectangularApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.RectangularObscuration, "RectangularObscuration"]) -> "RectangularObscurationSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.Spider, "Spider"]) -> "SpiderApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.UserAperture, "UserAperture"]) -> "UserDefinedApertureSettings": ... # noqa: E501
    @overload
    def infer_as(self, aper_type: Literal[SurfaceApertureType.UserObscuration, "UserObscuration"]) -> "UserDefinedObscurationSettings": ... # noqa: E501
    # fmt: on

    def infer_as(self, aper_type: SurfaceApertureType | str):  # pyright: ignore[reportInconsistentOverload]
        """Infer the aperture settings as a specific aperture type.

        This does not change the underlying aperture type or class of this settings object, it only returns
        the aperture settings object itself with no modifications or any other operations. It primarily exists
        as a convenience method for type hinting purposes.

        Parameters
        ----------
        aper_type : :class:`.SurfaceApertureType` | str
            The aperture type to infer as.

        Returns
        -------
        aper : :class:`.BaseApertureSettings`
            This aperture settings object (`self`), but with the type hint of the specific aperture
            settings class corresponding to the given aperture type.
        """
        return self


@dataclass(frozen=True)
class FloatingApertureData(SurfaceApertureData):
    """Data class representing the frozen aperture data for a floating aperture."""

    _aper_type = SurfaceApertureType.FloatingAperture


class FloatingApertureSettings(BaseApertureSettings[FloatingApertureData]):
    """Aperture settings for a floating aperture, which does not support decentering."""

    data_class_type = FloatingApertureData


@dataclass(init=False, frozen=True)
class DecenterableApertureData(SurfaceApertureData):
    """Data class representing the frozen aperture data for an aperture that supports decentering."""

    decenter_x: RealQuantityTy = Quantity(0.0, "mm")
    """Decenter in the x direction."""
    decenter_y: RealQuantityTy = Quantity(0.0, "mm")
    """Decenter in the y direction."""

    def __init__(
        self,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the decenterable aperture data.

        Parameters
        ----------
        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        object.__setattr__(self, "decenter_x", lens_quantity(decenter_x))
        object.__setattr__(self, "decenter_y", lens_quantity(decenter_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the decenterable aperture data."""
        dx = self.format_value("decenter_x", spec=".3f")
        dy = self.format_value("decenter_y", spec=".3f")
        return super().description + f": (dx, dy) = ({dx}, {dy})"


T_DecAperData = TypeVar("T_DecAperData", bound=DecenterableApertureData, default=DecenterableApertureData)


class DecenterableApertureSettings(BaseApertureSettings[T_DecAperData]):
    """Aperture settings for aperture types that support decentering."""

    data_class_type = DecenterableApertureData

    _param_metadata = {
        **BaseApertureSettings._param_metadata,
        "decenter_x": _ParameterInfo(SurfaceApertureDecenterXParameter),
        "decenter_y": _ParameterInfo(SurfaceApertureDecenterYParameter),
    }

    @property
    def decenter_x(self) -> SurfaceApertureDecenterXParameter:
        """The x decenter value for the aperture."""
        return self._decenter_x

    @decenter_x.setter
    def decenter_x(self, value: ConvertableToRealScalarQuantityTy):
        self._decenter_x.value = value

    @property
    def decenter_y(self) -> SurfaceApertureDecenterYParameter:
        """The y decenter value for the aperture."""
        return self._decenter_y

    @decenter_y.setter
    def decenter_y(self, value: ConvertableToRealScalarQuantityTy):
        self._decenter_y.value = value


@dataclass(init=False, frozen=True)
class CircularApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a circular aperture."""

    _aper_type = SurfaceApertureType.CircularAperture

    min_radius: RealQuantityTy = Quantity(0.0, "mm")
    """The minimum radius for the circular aperture."""
    max_radius: RealQuantityTy = Quantity(0.0, "mm")
    """The maximum radius for the circular aperture."""

    def __init__(
        self,
        *,
        min_radius: ConvertableToRealScalarQuantityTy = 0.0,
        max_radius: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the circular aperture data.

        Parameters
        ----------
        min_radius : :class:`pint.Quantity` | float | int | str
            The minimum radius for the circular aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        max_radius : :class:`pint.Quantity` | float | int | str
            The maximum radius for the circular aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "min_radius", lens_quantity(min_radius))
        object.__setattr__(self, "max_radius", lens_quantity(max_radius))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the circular aperture data."""
        min_r = self.format_value("min_radius", spec=".3f")
        max_r = self.format_value("max_radius", spec=".3f")
        return super().description + f", (rmin, rmax) = ({min_r}, {max_r})"


class CircularApertureSettings(DecenterableApertureSettings[CircularApertureData]):
    """Aperture settings for a circular aperture."""

    data_class_type = CircularApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "min_radius": _ParameterInfo(SurfaceCircularApertureMinRadiusParameter),
        "max_radius": _ParameterInfo(SurfaceCircularApertureMaxRadiusParameter),
    }

    @property
    def min_radius(self) -> SurfaceCircularApertureMinRadiusParameter:
        """The minimum radius for the circular aperture."""
        return self._min_radius

    @min_radius.setter
    def min_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._min_radius.value = value

    @property
    def max_radius(self) -> SurfaceCircularApertureMaxRadiusParameter:
        """The maximum radius for the circular aperture."""
        return self._max_radius

    @max_radius.setter
    def max_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._max_radius.value = value


@dataclass(init=False, frozen=True)
class CircularObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a circular obscuration."""

    _aper_type = SurfaceApertureType.CircularObscuration

    min_radius: RealQuantityTy = Quantity(0.0, "mm")
    """The minimum radius for the circular obscuration."""
    max_radius: RealQuantityTy = Quantity(0.0, "mm")
    """The maximum radius for the circular obscuration."""

    def __init__(
        self,
        *,
        min_radius: ConvertableToRealScalarQuantityTy = 0.0,
        max_radius: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the circular obscuration data.

        Parameters
        ----------
        min_radius : :class:`pint.Quantity` | float | int | str
            The minimum radius for the circular obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        max_radius : :class:`pint.Quantity` | float | int | str
            The maximum radius for the circular obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "min_radius", lens_quantity(min_radius))
        object.__setattr__(self, "max_radius", lens_quantity(max_radius))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the circular obscuration data."""
        min_r = self.format_value("min_radius", spec=".3f")
        max_r = self.format_value("max_radius", spec=".3f")
        return super().description + f", (rmin, rmax) = ({min_r}, {max_r})"


class CircularObscurationSettings(DecenterableApertureSettings[CircularObscurationData]):
    """Aperture settings for a circular obscuration."""

    data_class_type = CircularObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "min_radius": _ParameterInfo(SurfaceCircularObscurationMinRadiusParameter),
        "max_radius": _ParameterInfo(SurfaceCircularObscurationMaxRadiusParameter),
    }

    @property
    def min_radius(self) -> SurfaceCircularObscurationMinRadiusParameter:
        """The minimum radius for the circular obscuration."""
        return self._min_radius

    @min_radius.setter
    def min_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._min_radius.value = value

    @property
    def max_radius(self) -> SurfaceCircularObscurationMaxRadiusParameter:
        """The maximum radius for the circular obscuration."""
        return self._max_radius

    @max_radius.setter
    def max_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._max_radius.value = value


@dataclass(init=False, frozen=True)
class EllipticalApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for an elliptical aperture."""

    _aper_type = SurfaceApertureType.EllipticalAperture

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in x for the elliptical aperture."""
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in y for the elliptical aperture."""

    def __init__(
        self,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the elliptical aperture data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            The half-width in x for the elliptical aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        half_width_y : :class:`pint.Quantity` | float | int | str
            The half-width in y for the elliptical aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the elliptical aperture data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class EllipticalApertureSettings(DecenterableApertureSettings[EllipticalApertureData]):
    """Aperture settings for an elliptical aperture."""

    data_class_type = EllipticalApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceEllipticalApertureHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceEllipticalApertureHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceEllipticalApertureHalfWidthXParameter:
        """The half-width in x for the elliptical aperture."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceEllipticalApertureHalfWidthYParameter:
        """The half-width in y for the elliptical aperture."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class EllipticalObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for an elliptical obscuration."""

    _aper_type = SurfaceApertureType.EllipticalObscuration

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in x for the elliptical obscuration."""
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in y for the elliptical obscuration."""

    def __init__(
        self,
        *,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the elliptical obscuration data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            The half-width in x for the elliptical obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        half_width_y : :class:`pint.Quantity` | float | int | str
            The half-width in y for the elliptical obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the elliptical obscuration data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class EllipticalObscurationSettings(DecenterableApertureSettings[EllipticalObscurationData]):
    """Aperture settings for an elliptical obscuration."""

    data_class_type = EllipticalObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceEllipticalObscurationHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceEllipticalObscurationHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceEllipticalObscurationHalfWidthXParameter:
        """The half-width in x for the elliptical obscuration."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceEllipticalObscurationHalfWidthYParameter:
        """The half-width in y for the elliptical obscuration."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class RectangularApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a rectangular aperture."""

    _aper_type = SurfaceApertureType.RectangularAperture

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in x for the rectangular aperture."""
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in y for the rectangular aperture."""

    def __init__(
        self,
        *,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the rectangular aperture data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            The half-width in x for the rectangular aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        half_width_y : :class:`pint.Quantity` | float | int | str
            The half-width in y for the rectangular aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the rectangular aperture data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class RectangularApertureSettings(DecenterableApertureSettings[RectangularApertureData]):
    """Aperture settings for a rectangular aperture."""

    data_class_type = RectangularApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceRectangularApertureHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceRectangularApertureHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceRectangularApertureHalfWidthXParameter:
        """The half-width in x for the rectangular aperture."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceRectangularApertureHalfWidthYParameter:
        """The half-width in y for the rectangular aperture."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class RectangularObscurationData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a rectangular obscuration."""

    _aper_type = SurfaceApertureType.RectangularObscuration

    half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in x for the rectangular obscuration."""
    half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """The half-width in y for the rectangular obscuration."""

    def __init__(
        self,
        *,
        half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the rectangular obscuration data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            The half-width in x for the rectangular obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        half_width_y : :class:`pint.Quantity` | float | int | str
            The half-width in y for the rectangular obscuration.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the rectangular obscuration data."""
        half_w_x = self.format_value("half_width_x", spec=".3f")
        half_w_y = self.format_value("half_width_y", spec=".3f")
        return super().description + f", (hw_x, hw_y) = ({half_w_x}, {half_w_y})"


class RectangularObscurationSettings(DecenterableApertureSettings[RectangularObscurationData]):
    """Aperture settings for a rectangular obscuration."""

    data_class_type = RectangularObscurationData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "half_width_x": _ParameterInfo(SurfaceRectangularObscurationHalfWidthXParameter),
        "half_width_y": _ParameterInfo(SurfaceRectangularObscurationHalfWidthYParameter),
    }

    @property
    def half_width_x(self) -> SurfaceRectangularObscurationHalfWidthXParameter:
        """The half-width in x for the rectangular obscuration."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> SurfaceRectangularObscurationHalfWidthYParameter:
        """The half-width in y for the rectangular obscuration."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value


@dataclass(init=False, frozen=True)
class SpiderApertureData(DecenterableApertureData):
    """Data class representing the frozen aperture data for a spider aperture."""

    _aper_type = SurfaceApertureType.Spider

    arm_width: RealQuantityTy = Quantity(0.0, "mm")
    """The width of each arm in the spider aperture."""
    num_arms: int = 0
    """The number of arms in the spider aperture."""

    def __init__(
        self,
        *,
        arm_width: ConvertableToRealScalarQuantityTy = 1.0,
        num_arms: int = 3,
        decenter_x: ConvertableToRealScalarQuantityTy = 0.0,
        decenter_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the spider aperture data.

        Parameters
        ----------
        arm_width : :class:`pint.Quantity` | float | int | str
            The width of each arm in the spider aperture.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        num_arms : int
            The number of arms in the spider aperture.

            Default: 3

        decenter_x : :class:`pint.Quantity` | float | int | str
            Decenter in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0

        decenter_y : :class:`pint.Quantity` | float | int | str
            Decenter in the y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0
        """
        super().__init__(decenter_x=decenter_x, decenter_y=decenter_y)
        object.__setattr__(self, "arm_width", lens_quantity(arm_width))
        object.__setattr__(self, "num_arms", int(num_arms))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the spider aperture data."""
        arm_w = self.format_value("arm_width", spec=".3f")
        return super().description + f", arm width = {arm_w}, number of arms = {self.num_arms}"


class SpiderApertureSettings(DecenterableApertureSettings[SpiderApertureData]):
    """Aperture settings for a spider aperture."""

    data_class_type = SpiderApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "arm_width": _ParameterInfo(SurfaceSpiderApertureArmWidthParameter),
        "num_arms": _ParameterInfo(SurfaceSpiderNumberOfArmsParameter),
    }

    @property
    def arm_width(self) -> SurfaceSpiderApertureArmWidthParameter:
        """The width of the spider aperture arms."""
        return self._arm_width

    @arm_width.setter
    def arm_width(self, value: ConvertableToRealScalarQuantityTy):
        self._arm_width.value = value

    @property
    def num_arms(self) -> SurfaceSpiderNumberOfArmsParameter:
        """The number of arms in the spider aperture."""
        return self._num_arms

    @num_arms.setter
    def num_arms(self, value: int):
        self._num_arms.value = value


@dataclass(init=False, frozen=True)
class BaseUserDefinedApertureData(DecenterableApertureData):
    """Data class representing the frozen data for a user-defined aperture or obscuration."""

    _aper_type = SurfaceApertureType.UserAperture

    filepath: Path | None = None
    """Path to the user-defined aperture file."""
    scale_factor: RealQuantityTy = Quantity(1.0)
    """Scale factor for the user-defined aperture."""

    _name_formatter = {
        **DecenterableApertureData._name_formatter,
        "filepath": "File Path",
    }

    _value_formatter = {
        **DecenterableApertureData._value_formatter,
        "filepath": quoted,
    }

    def __init__(self, filepath: Path | str | None = None, scale_factor: RealValueOrQuantityTy = 1.0):
        """Initialize the user-defined aperture data.

        Parameters
        ----------
        filepath : pathlib.Path | str | None
            Path to the user-defined aperture file.

            Default: None

        scale_factor : float
            Scale factor for the user-defined aperture.

            Default: 1.0
        """
        object.__setattr__(self, "filepath", Path(filepath) if filepath is not None else None)
        object.__setattr__(self, "scale_factor", dimensionless_quantity(scale_factor))

    @property
    def description(self) -> str:
        """A brief, one-liner description of the user-defined aperture data."""
        scale = self.format_value("scale_factor", spec=".3f")
        return super().description + f"file = {quoted(self.filepath)}, scale factor = {scale}"


T_UDAData = TypeVar("T_UDAData", bound=BaseUserDefinedApertureData, default=BaseUserDefinedApertureData)


class BaseUserDefinedApertureSettings(DecenterableApertureSettings[T_UDAData]):
    """Aperture settings for a user-defined aperture."""

    data_class_type = BaseUserDefinedApertureData

    _param_metadata = {
        **DecenterableApertureSettings._param_metadata,
        "scale_factor": _ParameterInfo(SurfaceUserDefinedApertureScaleParameter),
    }

    def __get_uda_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.owner.opsys.project_directory:
            directories.append(proj_dir / "Objects" / "Apertures")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Objects" / "Apertures")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"UDA filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable UDA files are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        AperData = self.owner.TheRow.ApertureData
        SettingsObj = AperData.CurrentTypeSettings.__implementation__
        SettingsObj.ApertureFile = value
        if AperData.ChangeApertureTypeSettings(SettingsObj):
            logdetail(logger, "Set UDA file, on surface '%s', to: %s", self.owner.name, quoted(self.filepath))
            self.owner.opsys._auto_check_status("MinorValueChanges")
        else:
            raise RuntimeError(
                f"Failed to set UDA file to '{value}' for surface '{self.owner.name}'. The underlying "
                "ChangeApertureTypeSettings call did not succeed."
            )

    @property
    def filename(self) -> str | None:
        """The file name of the user-defined aperture file."""
        name = str(self.TheSettings.__implementation__.ApertureFile)
        return name if name else None

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            self.TheSettings.__implementation__.ApertureFile = ""
        else:
            self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """The file path of the user-defined aperture file, if it can be found in the available UDA directories."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_uda_directories()]
            return next((p for p in poss_paths if p.is_file()), None)
        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self.__set_filename(Path(value).name)

    @property
    def scale_factor(self) -> SurfaceUserDefinedApertureScaleParameter:
        """The scale factor for the user-defined aperture."""
        return self._scale_factor

    @scale_factor.setter
    def scale_factor(self, value: RealValueOrQuantityTy):
        self._scale_factor.value = value

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get the available file names for user-defined aperture files.

        Yields
        ------
        filename : str
            The name of an available user-defined aperture file.
        """
        for filepath in self.get_available_filepaths():
            yield filepath.name

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get the available file paths for user-defined aperture files.

        Yields
        ------
        filepath : pathlib.Path
            The path to an available user-defined aperture file.
        """
        for d in self.__get_uda_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() == ".uda":
                    yield filepath

    def read_file(self, filepath: Path | str | None = None) -> str:
        """Read the contents of the user-defined aperture file.

        Parameters
        ----------
        filepath : pathlib.Path | str | None
            The path to the UDA file to read. If not provided, the current file path,
            as given by :attr:`.BaseUserDefinedApertureSettings.filepath`, will be used.

            Default: None

        Returns
        -------
        text : str
            The contents of the user-defined aperture file.

        Raises
        ------
        FileNotFoundError
            If the UDA file does not exist, or if `filepath` is not provided and there
            is no current UDA file set.
        """
        filepath = Path(filepath) if filepath is not None else self.filepath
        if not filepath:
            raise FileNotFoundError("No UDA file is currently set for '%s'", self.name)
        if not filepath.is_file():
            raise FileNotFoundError(f"The UDA file '{filepath}' does not exist.")

        # Try reading with UTF-16-LE first (standard Zemax encoding)
        try:
            return filepath.read_text(encoding="utf-16-le")
        except UnicodeDecodeError:
            # Fall back to UTF-8 if UTF-16-LE fails
            try:
                return filepath.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                # Last resort: try ASCII
                return filepath.read_text(encoding="ascii")


@dataclass(frozen=True)
class UserDefinedApertureData(BaseUserDefinedApertureData):
    """Data class representing the frozen data for a user-defined aperture."""

    _aper_type = SurfaceApertureType.UserAperture


class UserDefinedApertureSettings(BaseUserDefinedApertureSettings[UserDefinedApertureData]):
    """Aperture settings for a user-defined aperture."""

    data_class_type = UserDefinedApertureData


@dataclass(frozen=True)
class UserDefinedObscurationData(BaseUserDefinedApertureData):
    """Data class representing the frozen data for a user-defined obscuration."""

    _aper_type = SurfaceApertureType.UserObscuration


class UserDefinedObscurationSettings(BaseUserDefinedApertureSettings[UserDefinedObscurationData]):
    """Aperture settings for a user-defined obscuration."""

    data_class_type = UserDefinedObscurationData


def _wrap_aperture_settings(owner: "Surface"):
    match owner.aperture_type:
        case None:
            return None
        case SurfaceApertureType.FloatingAperture:
            return FloatingApertureSettings(owner)
        case SurfaceApertureType.CircularAperture:
            return CircularApertureSettings(owner)
        case SurfaceApertureType.CircularObscuration:
            return CircularObscurationSettings(owner)
        case SurfaceApertureType.EllipticalAperture:
            return EllipticalApertureSettings(owner)
        case SurfaceApertureType.EllipticalObscuration:
            return EllipticalObscurationSettings(owner)
        case SurfaceApertureType.RectangularAperture:
            return RectangularApertureSettings(owner)
        case SurfaceApertureType.RectangularObscuration:
            return RectangularObscurationSettings(owner)
        case SurfaceApertureType.Spider:
            return SpiderApertureSettings(owner)
        case SurfaceApertureType.UserAperture:
            return UserDefinedApertureSettings(owner)
        case SurfaceApertureType.UserObscuration:
            return UserDefinedObscurationSettings(owner)
        case _:
            raise NotImplementedError(f"Unsupported aperture type: {owner.aperture_type}")
