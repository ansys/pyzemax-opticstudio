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

"""Non-sequential 2D geometry objects."""

from dataclasses import dataclass
from math import isclose, sqrt
from typing import cast

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import _ParameterInfo
from ..parameter.coord import PositionParameter
from ..parameter.sdia import (
    HalfWidthParameter,
    MaxHalfWidthParameter,
    MinHalfWidthParameter,
)
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.units import lens_quantity
from .nscobj import NscObject, NscObjectData


@dataclass(init=False, frozen=True)
class AnnulusObjectData(NscObjectData):
    """Data for an annulus geometry object."""

    min_half_width_x: RealQuantityTy = Quantity(0.0, "mm")
    """Minimum half-width in the X direction."""
    min_half_width_y: RealQuantityTy = Quantity(0.0, "mm")
    """Minimum half-width in the Y direction."""
    max_half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    """Maximum half-width in the X direction."""
    max_half_width_y: RealQuantityTy = Quantity(1.0, "mm")
    """Maximum half-width in the Y direction."""

    _obj_type = NscObjectType.Annulus

    def __init__(
        self,
        *,
        min_half_width_x: ConvertableToRealScalarQuantityTy = 0.0,
        min_half_width_y: ConvertableToRealScalarQuantityTy = 0.0,
        max_half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        max_half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
    ):
        """Initialize the annulus geometry object data.

        Parameters
        ----------
        min_half_width_x : :class:`pint.Quantity` | float | int | str
            Minimum half-width in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        min_half_width_y : :class:`pint.Quantity` | float | int | str
            Minimum half-width in the Y direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        max_half_width_x : :class:`pint.Quantity` | float | int | str
            Maximum half-width in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        max_half_width_y : :class:`pint.Quantity` | float | int | str
            Maximum half-width in the Y direction.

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

            Default: "", meaning no material is applied.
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
        object.__setattr__(self, "min_half_width_x", lens_quantity(min_half_width_x))
        object.__setattr__(self, "min_half_width_y", lens_quantity(min_half_width_y))
        object.__setattr__(self, "max_half_width_x", lens_quantity(max_half_width_x))
        object.__setattr__(self, "max_half_width_y", lens_quantity(max_half_width_y))


class AnnulusObject(NscObject[AnnulusObjectData]):
    """Non-sequential annulus geometry object."""

    data_class_type = AnnulusObjectData

    _api_data_name = "IObjectAnnulus"

    _param_metadata = {
        **NscObject._param_metadata,
        "min_half_width_x": _ParameterInfo(MinHalfWidthParameter, "TheData.MinXHalfWidthCell", axis="x"),
        "min_half_width_y": _ParameterInfo(MinHalfWidthParameter, "TheData.MinYHalfWidthCell", axis="y"),
        "max_half_width_x": _ParameterInfo(MaxHalfWidthParameter, "TheData.MaxXHalfWidthCell", axis="x"),
        "max_half_width_y": _ParameterInfo(MaxHalfWidthParameter, "TheData.MaxYHalfWidthCell", axis="y"),
    }

    @property
    def min_half_width_x(self) -> MinHalfWidthParameter:
        """The minimum half-width in the x direction."""
        return self._min_half_width_x

    @min_half_width_x.setter
    def min_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._min_half_width_x.value = value

    @property
    def min_half_width_y(self) -> MinHalfWidthParameter:
        """The minimum half-width in the y direction."""
        return self._min_half_width_y

    @min_half_width_y.setter
    def min_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._min_half_width_y.value = value

    @property
    def max_half_width_x(self) -> MaxHalfWidthParameter:
        """The maximum half-width in the x direction."""
        return self._max_half_width_x

    @max_half_width_x.setter
    def max_half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._max_half_width_x.value = value

    @property
    def max_half_width_y(self) -> MaxHalfWidthParameter:
        """The maximum half-width in the y direction."""
        return self._max_half_width_y

    @max_half_width_y.setter
    def max_half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._max_half_width_y.value = value


@dataclass(init=False, frozen=True)
class EllipseObjectData(NscObjectData):
    """Data for an ellipse geometry object."""

    half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    """Half-width in the X direction."""
    half_width_y: RealQuantityTy = Quantity(1.0, "mm")
    """Half-width in the Y direction."""

    _obj_type = NscObjectType.Ellipse

    def __init__(
        self,
        *,
        half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
    ):
        """Initialize the ellipse geometry object data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            Half-width in the X direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        half_width_y : :class:`pint.Quantity` | float | int | str
            Half-width in the Y direction.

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

            Default: "", meaning no material is applied.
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
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))


class EllipseObject(NscObject[EllipseObjectData]):
    """Non-sequential ellipse geometry object."""

    data_class_type = EllipseObjectData

    _api_data_name = "IObjectEllipse"

    _param_metadata = {
        **NscObject._param_metadata,
        "half_width_x": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "half_width_y": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
    }

    @property
    def half_width_x(self) -> HalfWidthParameter:
        """The half-width in the x direction."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> HalfWidthParameter:
        """The half-width in the y direction."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value

    @property
    def is_circle(self) -> bool:
        """Whether the ellipse is a circle (i.e., half-widths are equal)."""
        return cast(bool, self.half_width_x.value == self.half_width_y.value)


@dataclass(init=False, frozen=True)
class RectangleObjectData(NscObjectData):
    """Data for a rectangle geometry object."""

    half_width_x: RealQuantityTy = Quantity(1.0, "mm")
    """The half-width in the X direction."""
    half_width_y: RealQuantityTy = Quantity(1.0, "mm")
    """The half-width in the Y direction."""

    _obj_type = NscObjectType.Rectangle

    def __init__(
        self,
        *,
        half_width_x: ConvertableToRealScalarQuantityTy = 1.0,
        half_width_y: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
    ):
        """Initialize the rectangle geometry object data.

        Parameters
        ----------
        half_width_x : :class:`pint.Quantity` | float | int | str
            Half-width of the rectangle in the x direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        half_width_y : :class:`pint.Quantity` | float | int | str
            Half-width of the rectangle in the y direction.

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

            Default: "", meaning no material is applied.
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
        object.__setattr__(self, "half_width_x", lens_quantity(half_width_x))
        object.__setattr__(self, "half_width_y", lens_quantity(half_width_y))


class RectangleObject(NscObject[RectangleObjectData]):
    """Non-sequential rectangle geometry object."""

    data_class_type = RectangleObjectData

    _api_data_name = "IObjectRectangle"

    _param_metadata = {
        **NscObject._param_metadata,
        "half_width_x": _ParameterInfo(HalfWidthParameter, "TheData.XHalfWidthCell", axis="x"),
        "half_width_y": _ParameterInfo(HalfWidthParameter, "TheData.YHalfWidthCell", axis="y"),
    }

    @property
    def half_width_x(self) -> HalfWidthParameter:
        """The half-width in the x direction."""
        return self._half_width_x

    @half_width_x.setter
    def half_width_x(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_x.value = value

    @property
    def half_width_y(self) -> HalfWidthParameter:
        """The half-width in the y direction."""
        return self._half_width_y

    @half_width_y.setter
    def half_width_y(self, value: ConvertableToRealScalarQuantityTy):
        self._half_width_y.value = value

    @property
    def is_square(self) -> bool:
        """Whether the rectangle is a square (i.e., half-widths are equal)."""
        return cast(bool, self.half_width_x.value == self.half_width_y.value)


@dataclass(init=False, frozen=True)
class TriangleObjectData(NscObjectData):
    """Data for a triangle geometry object."""

    x1: RealQuantityTy = Quantity(1.0, "mm")
    """The X coordinate of the first vertex of the triangle."""
    y1: RealQuantityTy = Quantity(1.0, "mm")
    """The Y coordinate of the first vertex of the triangle."""
    x2: RealQuantityTy = Quantity(1.0, "mm")
    """The X coordinate of the second vertex of the triangle."""
    y2: RealQuantityTy = Quantity(1.0, "mm")
    """The Y coordinate of the second vertex of the triangle."""
    x3: RealQuantityTy = Quantity(1.0, "mm")
    """The X coordinate of the third vertex of the triangle."""
    y3: RealQuantityTy = Quantity(1.0, "mm")
    """The Y coordinate of the third vertex of the triangle."""

    _obj_type = NscObjectType.Triangle

    def __init__(
        self,
        *,
        x1: ConvertableToRealScalarQuantityTy = 0.0,
        y1: ConvertableToRealScalarQuantityTy = 0.0,
        x2: ConvertableToRealScalarQuantityTy = 1.0,
        y2: ConvertableToRealScalarQuantityTy = 0.0,
        x3: ConvertableToRealScalarQuantityTy = 0.0,
        y3: ConvertableToRealScalarQuantityTy = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
    ):
        """Initialize the triangle geometry object data.

        Parameters
        ----------
        x1 : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the first vertex of the triangle.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y1 : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the first vertex of the triangle.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x2 : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the second vertex of the triangle.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 1.0.

        y2 : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the second vertex of the triangle.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x3 : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the third vertex of the triangle.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y3 : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the third vertex of the triangle.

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

            Default: "", meaning no material is applied.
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
        object.__setattr__(self, "x1", lens_quantity(x1))
        object.__setattr__(self, "y1", lens_quantity(y1))
        object.__setattr__(self, "x2", lens_quantity(x2))
        object.__setattr__(self, "y2", lens_quantity(y2))
        object.__setattr__(self, "x3", lens_quantity(x3))
        object.__setattr__(self, "y3", lens_quantity(y3))


class TriangleObject(NscObject[TriangleObjectData]):
    """Non-sequential triangle geometry object."""

    data_class_type = TriangleObjectData

    _api_data_name = "IObjectTriangle"

    _param_metadata = {
        **NscObject._param_metadata,
        "x1": _ParameterInfo(PositionParameter, "TheData.X1Cell", axis="x", number=1),
        "y1": _ParameterInfo(PositionParameter, "TheData.Y1Cell", axis="y", number=1),
        "x2": _ParameterInfo(PositionParameter, "TheData.X2Cell", axis="x", number=2),
        "y2": _ParameterInfo(PositionParameter, "TheData.Y2Cell", axis="y", number=2),
        "x3": _ParameterInfo(PositionParameter, "TheData.X3Cell", axis="x", number=3),
        "y3": _ParameterInfo(PositionParameter, "TheData.Y3Cell", axis="y", number=3),
    }

    @property
    def is_equilateral(self) -> bool:
        """Whether the triangle is equilateral."""
        x1, x2, x3 = self.x1.value.m, self.x2.value.m, self.x3.value.m
        y1, y2, y3 = self.y1.value.m, self.y2.value.m, self.y3.value.m
        a = sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        b = sqrt((x3 - x2) ** 2 + (y3 - y2) ** 2)
        c = sqrt((x1 - x3) ** 2 + (y1 - y3) ** 2)
        return isclose(a, b) and isclose(b, c)

    @property
    def is_right_angled(self) -> bool:
        """Whether the triangle is right-angled."""
        x1, x2, x3 = self.x1.value.m, self.x2.value.m, self.x3.value.m
        y1, y2, y3 = self.y1.value.m, self.y2.value.m, self.y3.value.m
        a2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
        b2 = (x3 - x2) ** 2 + (y3 - y2) ** 2
        c2 = (x1 - x3) ** 2 + (y1 - y3) ** 2
        u, v, w = sorted([a2, b2, c2])
        return isclose(u + v, w)

    @property
    def x1(self) -> PositionParameter:
        """The x coordinate of vertex 1."""
        return self._x1

    @x1.setter
    def x1(self, value: ConvertableToRealScalarQuantityTy):
        self._x1.value = value

    @property
    def y1(self) -> PositionParameter:
        """The y coordinate of vertex 1."""
        return self._y1

    @y1.setter
    def y1(self, value: ConvertableToRealScalarQuantityTy):
        self._y1.value = value

    @property
    def x2(self) -> PositionParameter:
        """The x coordinate of vertex 2."""
        return self._x2

    @x2.setter
    def x2(self, value: ConvertableToRealScalarQuantityTy):
        self._x2.value = value

    @property
    def y2(self) -> PositionParameter:
        """The y coordinate of vertex 2."""
        return self._y2

    @y2.setter
    def y2(self, value: ConvertableToRealScalarQuantityTy):
        self._y2.value = value

    @property
    def x3(self) -> PositionParameter:
        """The x coordinate of vertex 3."""
        return self._x3

    @x3.setter
    def x3(self, value: ConvertableToRealScalarQuantityTy):
        self._x3.value = value

    @property
    def y3(self) -> PositionParameter:
        """The y coordinate of vertex 3."""
        return self._y3

    @y3.setter
    def y3(self, value: ConvertableToRealScalarQuantityTy):
        self._y3.value = value

    def length_between_vertices(self, vertex_a: int, vertex_b: int) -> RealQuantityTy:
        """Calculate the length between two vertices.

        Parameters
        ----------
        vertex_a : int
            The first vertex (1, 2, or 3).

        vertex_b : int
            The second vertex (1, 2, or 3).

        Returns
        -------
        length : :class:`pint.Quantity`
            The length between the two vertices.
        """
        if vertex_a not in (1, 2, 3) or vertex_b not in (1, 2, 3):
            raise ValueError("Vertices must be 1, 2, or 3.")

        coords: dict[int, tuple[float, float]] = {
            1: (self.x1.value.m, self.y1.value.m),
            2: (self.x2.value.m, self.y2.value.m),
            3: (self.x3.value.m, self.y3.value.m),
        }

        x_a, y_a = coords[vertex_a]
        x_b, y_b = coords[vertex_b]

        length = sqrt((x_b - x_a) ** 2 + (y_b - y_a) ** 2)
        return Quantity(length, self.x1.value.units)
