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

"""Coordinate break surface types and associated logic."""

from dataclasses import dataclass
import math
from typing import Literal, cast

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.coord import DecenterParameter, TiltParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
)
from ..utilities.strings import quoted
from ..utilities.units import lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class CoordinateBreakData(SurfaceData):
    """Data associated with a coordinate break surface."""

    xdec: RealQuantityTy = Quantity(0.0, "mm")
    ydec: RealQuantityTy = Quantity(0.0, "mm")
    xtilt: RealQuantityTy = Quantity(0.0, "degrees")
    ytilt: RealQuantityTy = Quantity(0.0, "degrees")
    ztilt: RealQuantityTy = Quantity(0.0, "degrees")
    order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt"

    _surf_type = SurfaceType.CoordinateBreak

    _name_formatter = {
        **SurfaceData._name_formatter,
        "xdec": "Decenter X",
        "ydec": "Decenter Y",
        "xtilt": "Tilt about X",
        "ytilt": "Tilt about Y",
        "ztilt": "Tilt about Z",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "order": lambda v: quoted(v),
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "clear_sdia",
        "coating",
        "conic",
        "curv",
        "material",
        "mech_sdia",
        "radius",
        "tce",
    )

    def __init__(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        xtilt: ConvertableToRealScalarQuantityTy = 0.0,
        ytilt: ConvertableToRealScalarQuantityTy = 0.0,
        ztilt: ConvertableToRealScalarQuantityTy = 0.0,
        order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt",
    ):
        """Construct the coordinate break surface data."""
        super().__init__(
            chip_zone=0,
            clear_sdia=0,
            coating="",
            conic=0,
            material="",
            mech_sdia=0,
            radius=math.inf,
            tce=0,
            thickness=thickness,
        )
        object.__setattr__(self, "xdec", lens_quantity(xdec))
        object.__setattr__(self, "ydec", lens_quantity(ydec))
        object.__setattr__(self, "xtilt", to_quantity(xtilt, "degrees"))
        object.__setattr__(self, "ytilt", to_quantity(ytilt, "degrees"))
        object.__setattr__(self, "ztilt", to_quantity(ztilt, "degrees"))
        object.__setattr__(self, "order", order)


class CoordinateBreak(Surface[CoordinateBreakData]):
    """A sequential coordinate break surface type."""

    data_class_type = CoordinateBreakData

    _api_data_name = "ISurfaceCoordinateBreak"

    _param_metadata = {
        **Surface._param_metadata,
        "xdec": _ParameterInfo(DecenterParameter, "TheData.Decenter_X_Cell", axis="x"),
        "ydec": _ParameterInfo(DecenterParameter, "TheData.Decenter_Y_Cell", axis="y"),
        "xtilt": _ParameterInfo(TiltParameter, "TheData.TiltAbout_X_Cell", axis="x"),
        "ytilt": _ParameterInfo(TiltParameter, "TheData.TiltAbout_Y_Cell", axis="y"),
        "ztilt": _ParameterInfo(TiltParameter, "TheData.TiltAbout_Z_Cell", axis="z"),
    }

    @property
    def order(self) -> Literal["decenter -> tilt", "tilt -> decenter"]:
        """Order of transformation."""
        order = int(self.TheData.Order)
        match order:
            case 0:
                return "decenter -> tilt"
            case _:
                return "tilt -> decenter"

    @order.setter
    def order(self, value: Literal["decenter -> tilt", "tilt -> decenter"]):
        match value.replace(" ", "").lower():
            case "decenter->tilt":
                self.TheData.Order = 0
            case "tilt->decenter":
                self.TheData.Order = 1
            case _:
                raise ValueError(
                    f"Expected order to be either 'decenter -> tilt' or 'tilt -> decenter', but got {value}"
                )

    @property
    def xdec(self) -> DecenterParameter:
        """Decenter in x-direction."""
        return self._xdec

    @xdec.setter
    def xdec(self, value: ConvertableToRealScalarQuantityTy):
        self._xdec.value = value

    @property
    def ydec(self) -> DecenterParameter:
        """Decenter in y-direction."""
        return self._ydec

    @ydec.setter
    def ydec(self, value: ConvertableToRealScalarQuantityTy):
        self._ydec.value = value

    @property
    def xtilt(self) -> TiltParameter:
        """Tilt angle about the x-axis."""
        return self._xtilt

    @xtilt.setter
    def xtilt(self, value: ConvertableToRealScalarQuantityTy):
        self._xtilt.value = value

    @property
    def ytilt(self) -> TiltParameter:
        """Tilt angle about the y-axis."""
        return self._ytilt

    @ytilt.setter
    def ytilt(self, value: ConvertableToRealScalarQuantityTy):
        self._ytilt.value = value

    @property
    def ztilt(self) -> TiltParameter:
        """Tilt angle about the z-axis."""
        return self._ztilt

    @ztilt.setter
    def ztilt(self, value: ConvertableToRealScalarQuantityTy):
        self._ztilt.value = value

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the coordinate break, will always return zero(es).

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        return cast(RealQuantityMaybeArrayTy, lens_quantity(0.0 * (x + y), opsys=opsys))
