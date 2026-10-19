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
    """Decenter along the X axis."""
    ydec: RealQuantityTy = Quantity(0.0, "mm")
    """Decenter along the Y axis."""
    xtilt: RealQuantityTy = Quantity(0.0, "degrees")
    """Tilt about the X axis."""
    ytilt: RealQuantityTy = Quantity(0.0, "degrees")
    """Tilt about the Y axis."""
    ztilt: RealQuantityTy = Quantity(0.0, "degrees")
    """Tilt about the Z axis."""
    order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt"
    """Order of transformations for the coordinate break."""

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
        *,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        xtilt: ConvertableToRealScalarQuantityTy = 0.0,
        ytilt: ConvertableToRealScalarQuantityTy = 0.0,
        ztilt: ConvertableToRealScalarQuantityTy = 0.0,
        order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt",
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the coordinate break surface data.

        Parameters
        ----------
        xdec : :class:`pint.Quantity` | float | int | str
            Decenter along the X axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter along the Y axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        xtilt : :class:`pint.Quantity` | float | int | str
            Tilt about the X axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ytilt : :class:`pint.Quantity` | float | int | str
            Tilt about the Y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ztilt : :class:`pint.Quantity` | float | int | str
            Tilt about the Z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        order : {"decenter -> tilt", "tilt -> decenter"}
            Order of transformations for the coordinate break.

            Default: "decenter -> tilt", such that the decenter is applied before the tilt.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.
        """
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
        """Order of transformation.

        This can be either "decenter -> tilt" or "tilt -> decenter".
        """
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
        """Sag of the coordinate break.

        This method always returns zero, as the coordinate break does not introduce any sag.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        return cast(RealQuantityMaybeArrayTy, lens_quantity(0.0 * (x + y), opsys=opsys))
