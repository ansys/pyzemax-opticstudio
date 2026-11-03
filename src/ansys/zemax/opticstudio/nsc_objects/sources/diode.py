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

"""Diode source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.sources import (
    DiodeAstigmatismParameter,
    DiodeDeltaParameter,
    DiodeDivergenceParameter,
    DiodeNumberParameter,
    DiodeSigmaParameter,
    DiodeSuperGaussParameter,
    DiodeWidthParameter,
    DiodeWidthSuperGaussParameter,
)
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity, to_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceDiodeObjectData(SourceObjectData):
    """Data associated with a non-sequential source diode object."""

    astigmatism: RealQuantityTy = Quantity(0.0, "mm")
    """Astigmatism of the diode source."""
    x_divergence: RealQuantityTy = Quantity(0.0, "degrees")
    """X-axis divergence of the diode source."""
    y_divergence: RealQuantityTy = Quantity(0.0, "degrees")
    """Y-axis divergence of the diode source."""
    x_super_gauss: float = 0.01
    """X-axis super-Gauss parameter of the diode source."""
    y_super_gauss: float = 0.01
    """Y-axis super-Gauss parameter of the diode source."""
    number_x: int = 1
    """Number of emitters along the X-axis of the diode source."""
    number_y: int = 1
    """Number of emitters along the Y-axis of the diode source."""
    delta_x: RealQuantityTy = Quantity(0.0, "mm")
    """X-axis spacing between emitters of the diode source."""
    delta_y: RealQuantityTy = Quantity(0.0, "mm")
    """Y-axis spacing between emitters of the diode source."""
    x_sigma: RealQuantityTy = Quantity(0.0, "mm")
    """X-axis standard deviation of the diode source."""
    y_sigma: RealQuantityTy = Quantity(0.0, "mm")
    """Y-axis standard deviation of the diode source."""
    x_width: RealQuantityTy = Quantity(0.0, "mm")
    """X-axis width of the diode source."""
    y_width: RealQuantityTy = Quantity(0.0, "mm")
    """Y-axis width of the diode source."""
    x_width_hx: float = 0.01
    """X-axis spatial super-Gaussian parameter of the diode source."""
    y_width_hy: float = 0.01
    """Y-axis spatial super-Gaussian parameter of the diode source."""

    _obj_type = NscObjectType.SourceDiode

    def __init__(
        self,
        *,
        num_analysis_rays: int = 1000,
        num_layout_rays: int = 11,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        astigmatism: ConvertableToRealScalarQuantityTy = 0.0,
        x_divergence: ConvertableToRealScalarQuantityTy = 0.0,
        y_divergence: ConvertableToRealScalarQuantityTy = 0.0,
        x_super_gauss: float = 0.01,
        y_super_gauss: float = 0.01,
        number_x: int = 1,
        number_y: int = 1,
        delta_x: ConvertableToRealScalarQuantityTy = 0.0,
        delta_y: ConvertableToRealScalarQuantityTy = 0.0,
        x_sigma: ConvertableToRealScalarQuantityTy = 0.0,
        y_sigma: ConvertableToRealScalarQuantityTy = 0.0,
        x_width: ConvertableToRealScalarQuantityTy = 0.0,
        y_width: ConvertableToRealScalarQuantityTy = 0.0,
        x_width_hx: float = 0.01,
        y_width_hy: float = 0.01,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the source diode data.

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

        astigmatism : :class:`pint.Quantity` | float | int | str
            Astigmatism of the diode source.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x_divergence : :class:`pint.Quantity` | float | int | str
            Divergence angle in the x direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        y_divergence : :class:`pint.Quantity` | float | int | str
            Divergence angle in the y direction.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        x_super_gauss : float
            X-axis spatial super-Gaussian parameter of the diode source.

            Default: 0.01.

        y_super_gauss : float
            Y-axis spatial super-Gaussian parameter of the diode source.

            Default: 0.01.

        number_x : int
            Number of emitters in the x direction.

            Default: 1.

        number_y : int
            Number of emitters in the y direction.

            Default: 1.

        delta_x : :class:`pint.Quantity` | float | int | str
            X-axis emitter pitch.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        delta_y : :class:`pint.Quantity` | float | int | str
            Y-axis emitter pitch.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x_sigma : :class:`pint.Quantity` | float | int | str
            X-axis standard deviation of the emitter distribution.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y_sigma : :class:`pint.Quantity` | float | int | str
            Y-axis standard deviation of the emitter distribution.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x_width : :class:`pint.Quantity` | float | int | str
            X-axis width of the emitter distribution.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y_width : :class:`pint.Quantity` | float | int | str
            Y-axis width of the emitter distribution.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x_width_hx : float
            X-axis spatial super-Gaussian width half-maximum of the diode source.

            Default: 0.01.

        y_width_hy : float
            Y-axis spatial super-Gaussian width half-maximum of the diode source.

            Default: 0.01.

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
        super().__init__(
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
        )

        object.__setattr__(self, "astigmatism", lens_quantity(astigmatism))
        object.__setattr__(self, "x_divergence", to_quantity(x_divergence, "degrees"))
        object.__setattr__(self, "y_divergence", to_quantity(y_divergence, "degrees"))
        object.__setattr__(self, "x_super_gauss", x_super_gauss)
        object.__setattr__(self, "y_super_gauss", y_super_gauss)
        object.__setattr__(self, "number_x", number_x)
        object.__setattr__(self, "number_y", number_y)
        object.__setattr__(self, "delta_x", lens_quantity(delta_x))
        object.__setattr__(self, "delta_y", lens_quantity(delta_y))
        object.__setattr__(self, "x_sigma", lens_quantity(x_sigma))
        object.__setattr__(self, "y_sigma", lens_quantity(y_sigma))
        object.__setattr__(self, "x_width", lens_quantity(x_width))
        object.__setattr__(self, "y_width", lens_quantity(y_width))
        object.__setattr__(self, "x_width_hx", x_width_hx)
        object.__setattr__(self, "y_width_hy", y_width_hy)


class SourceDiodeObject(SourceObject[SourceDiodeObjectData]):
    """A source diode non-sequential object type."""

    data_class_type = SourceDiodeObjectData

    _api_data_name = "IObjectSourceDiode"

    _param_metadata = {
        **SourceObject._param_metadata,
        "astigmatism": _ParameterInfo(DiodeAstigmatismParameter, "TheData.AstigmatismCell"),
        "x_divergence": _ParameterInfo(DiodeDivergenceParameter, "TheData.XMinusDivergenceCell", axis="x"),
        "y_divergence": _ParameterInfo(DiodeDivergenceParameter, "TheData.YMinusDivergenceCell", axis="y"),
        "x_super_gauss": _ParameterInfo(DiodeSuperGaussParameter, "TheData.XMinusSuperGaussCell", axis="x"),
        "y_super_gauss": _ParameterInfo(DiodeSuperGaussParameter, "TheData.YMinusSuperGaussCell", axis="y"),
        "number_x": _ParameterInfo(DiodeNumberParameter, "TheData.NumberXCell", axis="x"),
        "number_y": _ParameterInfo(DiodeNumberParameter, "TheData.NumberYCell", axis="y"),
        "delta_x": _ParameterInfo(DiodeDeltaParameter, "TheData.DeltaXCell", axis="x"),
        "delta_y": _ParameterInfo(DiodeDeltaParameter, "TheData.DeltaYCell", axis="y"),
        "x_sigma": _ParameterInfo(DiodeSigmaParameter, "TheData.XMinusSigmaCell", axis="x"),
        "y_sigma": _ParameterInfo(DiodeSigmaParameter, "TheData.YMinusSigmaCell", axis="y"),
        "x_width": _ParameterInfo(DiodeWidthParameter, "TheData.XMinusWidthCell", axis="x"),
        "y_width": _ParameterInfo(DiodeWidthParameter, "TheData.YMinusWidthCell", axis="y"),
        "x_width_hx": _ParameterInfo(DiodeWidthSuperGaussParameter, "TheData.XMinusWidthHXCell", axis="x"),
        "y_width_hy": _ParameterInfo(DiodeWidthSuperGaussParameter, "TheData.YMinusWidthHYCell", axis="y"),
    }

    @property
    def astigmatism(self) -> DiodeAstigmatismParameter:
        """Astigmatism offset of the source diode."""
        return self._astigmatism

    @astigmatism.setter
    def astigmatism(self, value: ConvertableToRealScalarQuantityTy):
        self._astigmatism.value = value

    @property
    def x_divergence(self) -> DiodeDivergenceParameter:
        """X-direction diode divergence."""
        return self._x_divergence

    @x_divergence.setter
    def x_divergence(self, value: ConvertableToRealScalarQuantityTy):
        self._x_divergence.value = value

    @property
    def y_divergence(self) -> DiodeDivergenceParameter:
        """Y-direction diode divergence."""
        return self._y_divergence

    @y_divergence.setter
    def y_divergence(self, value: ConvertableToRealScalarQuantityTy):
        self._y_divergence.value = value

    @property
    def x_super_gauss(self) -> DiodeSuperGaussParameter:
        """X-direction angular super-Gaussian factor."""
        return self._x_super_gauss

    @x_super_gauss.setter
    def x_super_gauss(self, value: float):
        self._x_super_gauss.value = value

    @property
    def y_super_gauss(self) -> DiodeSuperGaussParameter:
        """Y-direction angular super-Gaussian factor."""
        return self._y_super_gauss

    @y_super_gauss.setter
    def y_super_gauss(self, value: float):
        self._y_super_gauss.value = value

    @property
    def number_x(self) -> DiodeNumberParameter:
        """Number of diodes in the x direction."""
        return self._number_x

    @number_x.setter
    def number_x(self, value: int):
        self._number_x.value = value

    @property
    def number_y(self) -> DiodeNumberParameter:
        """Number of diodes in the y direction."""
        return self._number_y

    @number_y.setter
    def number_y(self, value: int):
        self._number_y.value = value

    @property
    def delta_x(self) -> DiodeDeltaParameter:
        """Spacing between diodes in the x direction."""
        return self._delta_x

    @delta_x.setter
    def delta_x(self, value: ConvertableToRealScalarQuantityTy):
        self._delta_x.value = value

    @property
    def delta_y(self) -> DiodeDeltaParameter:
        """Spacing between diodes in the y direction."""
        return self._delta_y

    @delta_y.setter
    def delta_y(self, value: ConvertableToRealScalarQuantityTy):
        self._delta_y.value = value

    @property
    def x_sigma(self) -> DiodeSigmaParameter:
        """Gaussian width of the x-direction spatial distribution."""
        return self._x_sigma

    @x_sigma.setter
    def x_sigma(self, value: ConvertableToRealScalarQuantityTy):
        self._x_sigma.value = value

    @property
    def y_sigma(self) -> DiodeSigmaParameter:
        """Gaussian width of the y-direction spatial distribution."""
        return self._y_sigma

    @y_sigma.setter
    def y_sigma(self, value: ConvertableToRealScalarQuantityTy):
        self._y_sigma.value = value

    @property
    def x_width(self) -> DiodeWidthParameter:
        """Half-width of the x-direction rectangular emitting region."""
        return self._x_width

    @x_width.setter
    def x_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_width.value = value

    @property
    def y_width(self) -> DiodeWidthParameter:
        """Half-width of the y-direction rectangular emitting region."""
        return self._y_width

    @y_width.setter
    def y_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_width.value = value

    @property
    def x_width_hx(self) -> DiodeWidthSuperGaussParameter:
        """X-direction spatial super-Gaussian factor."""
        return self._x_width_hx

    @x_width_hx.setter
    def x_width_hx(self, value: float):
        self._x_width_hx.value = value

    @property
    def y_width_hy(self) -> DiodeWidthSuperGaussParameter:
        """Y-direction spatial super-Gaussian factor."""
        return self._y_width_hy

    @y_width_hy.setter
    def y_width_hy(self, value: float):
        self._y_width_hy.value = value
