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

"""Point source type and associated logic."""

from dataclasses import dataclass

from ... import Quantity
from ...enums import NscObjectType
from ...parameter.base import _ParameterInfo
from ...parameter.coord import PositionParameter
from ...parameter.sdia import HalfWidthParameter, MinHalfWidthParameter
from ...parameter.sources import (
    CosineExponentParameter,
    GaussDistributionParameter,
    SourceDistanceParameter,
)
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.units import lens_quantity
from .base import SourceObject, SourceObjectData


@dataclass(init=False, frozen=True)
class SourceEllipseObjectData(SourceObjectData):
    """Data associated with a non-sequential source ellipse object."""

    x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    y_half_width: RealQuantityTy = Quantity(0.0, "mm")
    distance: RealQuantityTy = Quantity(0.0, "mm")
    cosine_exp: float = 0.0
    gauss_x: float = 0.0
    gauss_y: float = 0.0
    source_x: RealQuantityTy = Quantity(0.0, "mm")
    source_y: RealQuantityTy = Quantity(0.0, "mm")
    min_x_half_width: RealQuantityTy = Quantity(0.0, "mm")
    min_y_half_width: RealQuantityTy = Quantity(0.0, "mm")

    _obj_type = NscObjectType.SourceEllipse

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "distance": "Source Distance",
        "cosine_exp": "Cosine Exponent",
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        x_half_width: ConvertableToRealScalarQuantityTy = 0.0,
        y_half_width: ConvertableToRealScalarQuantityTy = 0.0,
        distance: ConvertableToRealScalarQuantityTy = 0.0,
        cosine_exp: float = 0.0,
        gauss_x: float = 0.0,
        gauss_y: float = 0.0,
        source_x: ConvertableToRealScalarQuantityTy = 0.0,
        source_y: ConvertableToRealScalarQuantityTy = 0.0,
        min_x_half_width: ConvertableToRealScalarQuantityTy = 0.0,
        min_y_half_width: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the source ellipse data."""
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

        object.__setattr__(self, "x_half_width", lens_quantity(x_half_width))
        object.__setattr__(self, "y_half_width", lens_quantity(y_half_width))
        object.__setattr__(self, "distance", lens_quantity(distance))
        object.__setattr__(self, "cosine_exp", cosine_exp)
        object.__setattr__(self, "gauss_x", gauss_x)
        object.__setattr__(self, "gauss_y", gauss_y)
        object.__setattr__(self, "source_x", source_x)
        object.__setattr__(self, "source_y", source_y)
        object.__setattr__(self, "min_x_half_width", lens_quantity(min_x_half_width))
        object.__setattr__(self, "min_y_half_width", lens_quantity(min_y_half_width))


class SourceEllipseObject(SourceObject[SourceEllipseObjectData]):
    """A source ellipse non-sequential object type."""

    data_class_type = SourceEllipseObjectData

    _api_data_name = "IObjectSourceEllipse"

    _param_metadata = {
        **SourceObject._param_metadata,
        "x_half_width": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "y_half_width": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
        "min_x_half_width": _ParameterInfo(MinHalfWidthParameter, "TheData.MinXHalfWidthCell", axis="x"),
        "min_y_half_width": _ParameterInfo(MinHalfWidthParameter, "TheData.MinYHalfWidthCell", axis="y"),
        "distance": _ParameterInfo(SourceDistanceParameter, "TheData.SourceDistanceCell"),
        "cosine_exp": _ParameterInfo(CosineExponentParameter, "TheData.CosineExponentCell"),
        "gauss_x": _ParameterInfo(GaussDistributionParameter, "TheData.GaussGXCell", axis="x"),
        "gauss_y": _ParameterInfo(GaussDistributionParameter, "TheData.GaussGYCell", axis="y"),
        "source_x": _ParameterInfo(PositionParameter, "TheData.SourceXCell", axis="x"),
        "source_y": _ParameterInfo(PositionParameter, "TheData.SourceYCell", axis="y"),
    }

    # TODO (sjr) Add some useful methods / warnings for below depending on what "mode" the source
    #            ellipse is in (e.g., of cosine_exp non-zero then gauss_x, gauss_y ignored, etc.)

    @property
    def cosine_exp(self) -> CosineExponentParameter:
        """Power on the cosine term of the source distribution."""
        return self._cosine_exp

    @cosine_exp.setter
    def cosine_exp(self, value: float):
        self._cosine_exp.value = value

    @property
    def distance(self) -> SourceDistanceParameter:
        """Distance along local z-axis from apparent source point to source object."""
        return self._distance

    @distance.setter
    def distance(self, value: ConvertableToRealScalarQuantityTy):
        self._distance.value = value

    @property
    def gauss_x(self) -> GaussDistributionParameter:
        """The x term in the source Gaussian distribution."""
        return self._gauss_x

    @gauss_x.setter
    def gauss_x(self, value: float):
        self._gauss_x.value = value

    @property
    def gauss_y(self) -> GaussDistributionParameter:
        """The y term in the source Gaussian distribution."""
        return self._gauss_y

    @gauss_y.setter
    def gauss_y(self, value: float):
        self._gauss_y.value = value

    @property
    def source_x(self) -> PositionParameter:
        """X coordinate of the point that emits the rays."""
        return self._source_x

    @source_x.setter
    def source_x(self, value: ConvertableToRealScalarQuantityTy):
        self._source_x.value = value

    @property
    def source_y(self) -> PositionParameter:
        """Y coordinate of the point that emits the rays."""
        return self._source_y

    @source_y.setter
    def source_y(self, value: ConvertableToRealScalarQuantityTy):
        self._source_y.value = value

    @property
    def x_half_width(self) -> HalfWidthParameter:
        """Half width in the x direction."""
        return self._x_half_width

    @x_half_width.setter
    def x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._x_half_width.value = value

    @property
    def y_half_width(self) -> HalfWidthParameter:
        """Half width in the y direction."""
        return self._y_half_width

    @y_half_width.setter
    def y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._y_half_width.value = value

    @property
    def min_x_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the x direction."""
        return self._min_x_half_width

    @min_x_half_width.setter
    def min_x_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._min_x_half_width.value = value

    @property
    def min_y_half_width(self) -> MinHalfWidthParameter:
        """Minimum half width in the y direction."""
        return self._min_y_half_width

    @min_y_half_width.setter
    def min_y_half_width(self, value: ConvertableToRealScalarQuantityTy):
        self._min_y_half_width.value = value
