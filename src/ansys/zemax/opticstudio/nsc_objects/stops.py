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

"""Non-sequential stop object types."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import _ParameterInfo
from ..parameter.sdia import (
    ClearHalfWidthParameter,
    ClearSDIAParameter,
    MechHalfWidthParameter,
    MechSDIAParameter,
)
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import lens_quantity
from .nscobj import NscObject, NscObjectData

if TYPE_CHECKING:
    from .faces import NscObjectFace


@dataclass(init=False, frozen=True)
class StopEllipticalObjectData(NscObjectData):
    """Data for an elliptical stop object."""

    clear_sdia_x: RealQuantityTy = Quantity(0.0, "mm")
    clear_sdia_y: RealQuantityTy = Quantity(0.0, "mm")
    mech_sdia_x: RealQuantityTy = Quantity(1.0, "mm")
    mech_sdia_y: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.StopElliptical

    _name_formatter = {
        **NscObjectData._name_formatter,
        "clear_sdia_x": "Clear SDIA X",
        "clear_sdia_y": "Clear SDIA Y",
        "mech_sdia_x": "Mechanical SDIA X",
        "mech_sdia_y": "Mechanical SDIA Y",
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "ABSORB",
        clear_sdia_x: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia_y: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia_x: ConvertableToRealScalarQuantityTy = 1.0,
        mech_sdia_y: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the stop elliptical object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "clear_sdia_x", lens_quantity(clear_sdia_x))
        object.__setattr__(self, "clear_sdia_y", lens_quantity(clear_sdia_y))
        object.__setattr__(self, "mech_sdia_x", lens_quantity(mech_sdia_x))
        object.__setattr__(self, "mech_sdia_y", lens_quantity(mech_sdia_y))


class StopEllipticalObject(NscObject[StopEllipticalObjectData]):
    """Non-sequential elliptical stop object."""

    data_class_type = StopEllipticalObjectData

    _api_data_name = "IObjectStopElliptical"

    _param_metadata = {
        **NscObject._param_metadata,
        "clear_sdia_x": _ParameterInfo(ClearSDIAParameter, "TheData.ClearSemiDiameterXCell", axis="x"),
        "clear_sdia_y": _ParameterInfo(ClearSDIAParameter, "TheData.ClearSemiDiameterYCell", axis="y"),
        "mech_sdia_x": _ParameterInfo(MechSDIAParameter, "TheData.MechanicalSemiDiameterXCell", axis="x"),
        "mech_sdia_y": _ParameterInfo(MechSDIAParameter, "TheData.MechanicalSemiDiameterYCell", axis="y"),
    }

    @property
    def clear_face(self) -> "NscObjectFace":
        """The clear aperture face of the stop."""
        return self.faces[0]

    @property
    def mech_face(self) -> "NscObjectFace":
        """The mechanical face of the stop."""
        return self.faces[1]

    @property
    def clear_sdia_x(self) -> ClearSDIAParameter:
        """Clear semi-diameter in X direction."""
        return self._clear_sdia_x

    @clear_sdia_x.setter
    def clear_sdia_x(self, value: ConvertableToRealScalarQuantityTy):
        self._clear_sdia_x.value = value

    @property
    def clear_sdia_y(self) -> ClearSDIAParameter:
        """Clear semi-diameter in Y direction."""
        return self._clear_sdia_y

    @clear_sdia_y.setter
    def clear_sdia_y(self, value: ConvertableToRealScalarQuantityTy):
        self._clear_sdia_y.value = value

    @property
    def mech_sdia_x(self) -> MechSDIAParameter:
        """Mechanical semi-diameter in X direction."""
        return self._mech_sdia_x

    @mech_sdia_x.setter
    def mech_sdia_x(self, value: ConvertableToRealScalarQuantityTy):
        self._mech_sdia_x.value = value

    @property
    def mech_sdia_y(self) -> MechSDIAParameter:
        """Mechanical semi-diameter in Y direction."""
        return self._mech_sdia_y

    @mech_sdia_y.setter
    def mech_sdia_y(self, value: ConvertableToRealScalarQuantityTy):
        self._mech_sdia_y.value = value


@dataclass(init=False, frozen=True)
class StopRectangularObjectData(NscObjectData):
    """Data for a rectangular stop object."""

    clear_half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    clear_half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    mech_half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    mech_half_width_y: RealQuantityTy = Quantity(1.0, "mm")

    _obj_type = NscObjectType.StopRectangular

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "ABSORB",
        clear_half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        clear_half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        mech_half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        mech_half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the stop rectangular object data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        object.__setattr__(self, "clear_half_width_x", lens_quantity(clear_half_width_x))
        object.__setattr__(self, "clear_half_width_y", lens_quantity(clear_half_width_y))
        object.__setattr__(self, "mech_half_width_x", lens_quantity(mech_half_width_x))
        object.__setattr__(self, "mech_half_width_y", lens_quantity(mech_half_width_y))


class StopRectangularObject(NscObject[StopRectangularObjectData]):
    """Non-sequential rectangular stop object."""

    data_class_type = StopRectangularObjectData

    _api_data_name = "IObjectStopRectangular"

    _param_metadata = {
        **NscObject._param_metadata,
        "clear_half_width_x": _ParameterInfo(ClearHalfWidthParameter, "TheData.ClearHalfWidthXCell", axis="x"),
        "clear_half_width_y": _ParameterInfo(ClearHalfWidthParameter, "TheData.ClearHalfWidthYCell", axis="y"),
        "mech_half_width_x": _ParameterInfo(MechHalfWidthParameter, "TheData.MechanicalHalfWidthXCell", axis="x"),
        "mech_half_width_y": _ParameterInfo(MechHalfWidthParameter, "TheData.MechanicalHalfWidthYCell", axis="y"),
    }

    @property
    def clear_face(self) -> "NscObjectFace":
        """The clear aperture face of the stop."""
        return self.faces[0]

    @property
    def mech_face(self) -> "NscObjectFace":
        """The mechanical face of the stop."""
        return self.faces[1]

    @property
    def clear_half_width_x(self) -> ClearHalfWidthParameter:
        """Clear half-width in X direction."""
        return self._clear_half_width_x

    @clear_half_width_x.setter
    def clear_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._clear_half_width_x.value = value

    @property
    def clear_half_width_y(self) -> ClearHalfWidthParameter:
        """Clear half-width in Y direction."""
        return self._clear_half_width_y

    @clear_half_width_y.setter
    def clear_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._clear_half_width_y.value = value

    @property
    def mech_half_width_x(self) -> MechHalfWidthParameter:
        """Mechanical half-width in X direction."""
        return self._mech_half_width_x

    @mech_half_width_x.setter
    def mech_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._mech_half_width_x.value = value

    @property
    def mech_half_width_y(self) -> MechHalfWidthParameter:
        """Mechanical half-width in Y direction."""
        return self._mech_half_width_y

    @mech_half_width_y.setter
    def mech_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._mech_half_width_y.value = value
