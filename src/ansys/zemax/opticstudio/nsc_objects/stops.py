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
    """Clear semi-diameter in X direction."""
    clear_sdia_y: RealQuantityTy = Quantity(0.0, "mm")
    """Clear semi-diameter in Y direction."""
    mech_sdia_x: RealQuantityTy = Quantity(1.0, "mm")
    """Mechanical semi-diameter in X direction."""
    mech_sdia_y: RealQuantityTy = Quantity(1.0, "mm")
    """Mechanical semi-diameter in Y direction."""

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
        *,
        clear_sdia_x: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia_y: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia_x: ConvertableToRealScalarQuantityTy = 1.0,
        mech_sdia_y: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "ABSORB",
    ):
        """Initialize the stop elliptical object data.

        Parameters
        ----------
        clear_sdia_x : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        clear_sdia_y : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter in the Y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia_x : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        mech_sdia_y : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter in the Y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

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

        material : str
            Material name applied to the object.

            Default: "ABSORB"
        """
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
    """Clear half-width in the X direction."""
    clear_half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """Clear half-width in the Y direction."""
    mech_half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    """Mechanical half-width in the X direction."""
    mech_half_width_y: RealQuantityTy = Quantity(1.0, "mm")
    """Mechanical half-width in the Y direction."""

    _obj_type = NscObjectType.StopRectangular

    def __init__(
        self,
        *,
        clear_half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        clear_half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        mech_half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        mech_half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "ABSORB",
    ):
        """Initialize the stop rectangular object data.

        Parameters
        ----------
        clear_half_width_x : :class:`pint.Quantity` | float | int | str
            Clear half-width in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        clear_half_width_y : :class:`pint.Quantity` | float | int | str
            Clear half-width in the Y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_half_width_x : :class:`pint.Quantity` | float | int | str
            Mechanical half-width in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        mech_half_width_y : :class:`pint.Quantity` | float | int | str
            Mechanical half-width in the Y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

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

        material : str
            Material name applied to the object.

            Default: "ABSORB"
        """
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
