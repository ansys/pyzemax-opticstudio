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

"""Basic geometric surface types and associated logic."""

from dataclasses import dataclass
from typing import cast

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.coord import AngleFromTangentAuxParameter, TangentAngleParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
)
from ..utilities.units import dimensionless_quantity, lens_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class TiltedSurfaceData(SurfaceData):
    """Data associated with a tilted surface."""

    x_tangent: RealQuantityTy = Quantity(0.0)
    y_tangent: RealQuantityTy = Quantity(0.0)

    _surf_type = SurfaceType.Tilted

    _name_formatter = {
        **SurfaceData._name_formatter,
        "x_tangent": "Tilt Tan \u03b8 (X)",
        "y_tangent": "Tilt Tan \u03b8 (Y)",
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "conic",
        "mech_sdia",
        "radius",
        "curv",
        "tce",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        x_tangent: ConvertableToRealScalarQuantityTy = 0.0,
        y_tangent: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the tilted surface data."""
        super().__init__(
            clear_sdia=clear_sdia,
            thickness=thickness,
            material=material,
            coating=coating,
        )
        object.__setattr__(self, "x_tangent", dimensionless_quantity(x_tangent))
        object.__setattr__(self, "y_tangent", dimensionless_quantity(y_tangent))


class TiltedSurface(Surface[TiltedSurfaceData]):
    """A tilted planar surface."""

    data_class_type = TiltedSurfaceData

    _api_data_name = "ISurfaceTilted"

    _param_metadata = {
        **Surface._param_metadata,
        "x_tangent": _ParameterInfo(TangentAngleParameter, "TheData.X_TangentCell", axis="x"),
        "y_tangent": _ParameterInfo(TangentAngleParameter, "TheData.Y_TangentCell", axis="y"),
        "x_angle": _ParameterInfo(AngleFromTangentAuxParameter, "TheData.X_TangentCell", axis="x"),
        "y_angle": _ParameterInfo(AngleFromTangentAuxParameter, "TheData.Y_TangentCell", axis="y"),
    }

    @property
    def x_angle(self) -> AngleFromTangentAuxParameter:
        """Tilt angle in the X direction.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to x angle. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.TiltedSurface.x_tangent` (i.e.,
            the tangent x angle cell). The :attr:`.AngleFromTangentAuxParameter.value` property
            will apply the tan operation to the value of the underlying cell to get / set the
            angle from the tangent.

            In short, this parameter exists as a convenient way for you to work with
            angles directly instead of the tangent of the angle if you so desire.
        """
        return self._x_angle

    @x_angle.setter
    def x_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._x_angle.value = value

    @property
    def y_angle(self) -> AngleFromTangentAuxParameter:
        """Tilt angle in the Y direction.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to y angle. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.TiltedSurface.y_tangent` (i.e.,
            the tangent y angle cell). The :attr:`.AngleFromTangentAuxParameter.value` property
            will apply the tan operation to the value of the underlying cell to get / set the
            angle from the tangent.

            In short, this parameter exists as a convenient way for you to work with
            angles directly instead of the tangent of the angle if you so desire.
        """
        return self._y_angle

    @y_angle.setter
    def y_angle(self, value: ConvertableToRealScalarQuantityTy):
        self._y_angle.value = value

    @property
    def x_tangent(self) -> TangentAngleParameter:
        """Tangent of the tilt angle in the X direction."""
        return self._x_tangent

    @x_tangent.setter
    def x_tangent(self, value: ConvertableToRealScalarQuantityTy):
        self._x_tangent.value = value

    @property
    def y_tangent(self) -> TangentAngleParameter:
        """Tangent of the tilt angle in the Y direction."""
        return self._y_tangent

    @y_tangent.setter
    def y_tangent(self, value: ConvertableToRealScalarQuantityTy):
        self._y_tangent.value = value

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Calculate the sag of the front of the tilted surface at the given coordinates."""
        opsys = self.opsys
        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m
        return cast(RealQuantityMaybeArrayTy, self.x_tangent.value * x_ + self.y_tangent.value * y_)
