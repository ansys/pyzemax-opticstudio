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

"""Standard lens non-sequential object types."""

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING

from .. import Quantity
from ..enums import NscObjectType
from ..parameter.base import _ParameterInfo
from ..parameter.radius import ConicParameter, NscCurvatureAuxParameter, NscRadiusOfCurvParameter
from ..parameter.sdia import (
    ClearSDIAParameter,
    MaxApertureParameter,
    MechSDIAParameter,
    MinApertureParameter,
)
from ..parameter.thickness import ThicknessParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .nscobj import NscObject, NscObjectData

if TYPE_CHECKING:
    from .faces import NscObjectFace


@dataclass(init=False, frozen=True)
class StandardSurfaceObjectData(NscObjectData):
    """Data associated with a standard surface non-sequential object."""

    radius: RealQuantityTy = Quantity(math.inf, "mm")
    curv: RealQuantityTy = Quantity(0.0, "1/mm")
    conic: RealQuantityTy = Quantity(0.0)
    min_aper: RealQuantityTy = Quantity(0.0, "mm")
    max_aper: RealQuantityTy = Quantity(0.0, "mm")

    _obj_type = NscObjectType.StandardSurface

    _name_formatter = {
        **NscObjectData._name_formatter,
        "curv": "Curvature",
        "min_aper": "Min. Aperture",
        "max_aper": "Max. Aperture",
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        curv: ConvertableToRealScalarQuantityTy = 0.0,
        conic: RealValueOrQuantityTy = 0.0,
        min_aper: ConvertableToRealScalarQuantityTy = 0.0,
        max_aper: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the surface data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        curv = to_quantity(curv, 1 / get_lens_units())
        radius = lens_quantity(radius)

        if curv.m != 0 and not math.isinf(radius.m):
            raise ValueError("Cannot specify both curv and radius arguments!")
        using_curv = curv.m != 0

        object.__setattr__(self, "radius", radius if not using_curv else radius_from_curv(curv))
        object.__setattr__(self, "curv", curv if using_curv else curv_from_radius(radius))
        object.__setattr__(self, "conic", dimensionless_quantity(conic))
        object.__setattr__(self, "min_aper", lens_quantity(min_aper))
        object.__setattr__(self, "max_aper", lens_quantity(max_aper))


class StandardSurfaceObject(NscObject[StandardSurfaceObjectData]):
    """A standard surface non-sequential object type."""

    data_class_type = StandardSurfaceObjectData

    _api_data_name = "IObjectStandardSurface"

    _param_metadata = {
        **NscObject._param_metadata,
        "radius": _ParameterInfo(NscRadiusOfCurvParameter, "TheData.RadiusCell"),
        "curv": _ParameterInfo(NscCurvatureAuxParameter, "TheData.RadiusCell"),
        "conic": _ParameterInfo(ConicParameter, "TheData.ConicCell"),
        "max_aper": _ParameterInfo(MaxApertureParameter, "TheData.MaxApertureCell"),
        "min_aper": _ParameterInfo(MinApertureParameter, "TheData.MinApertureCell"),
    }

    @property
    def face(self) -> "NscObjectFace":
        """The face of the standard surface."""
        return self.faces[0]

    @property
    def conic(self) -> ConicParameter:
        """Conic constant value."""
        return self._conic

    @conic.setter
    def conic(self, value: RealValueOrQuantityTy):
        self._conic.value = value

    @property
    def curv(self) -> NscCurvatureAuxParameter:
        """Curvature (reciprocal of radius of curvature) of the standard surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.radius`
            (i.e., the radius cell). The :attr:`.NscCurvatureAuxParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self._curv

    @curv.setter
    def curv(self, value: ConvertableToRealScalarQuantityTy):
        self._curv.value = value

    @property
    def has_hole(self):
        """Whether the surface has a hole (i.e., min aperture > 0)."""
        return self.min_aper.value.m > 0

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., has infinite-valued radius)."""
        return not self.radius.is_enabled or math.isinf(self.radius)

    @property
    def min_aper(self) -> MinApertureParameter:
        """Minimum aperture of the surface."""
        return self._min_aper

    @min_aper.setter
    def min_aper(self, value: ConvertableToRealScalarQuantityTy):
        self._min_aper.value = value

    @property
    def max_aper(self) -> MaxApertureParameter:
        """Maximum aperture of the surface."""
        return self._max_aper

    @max_aper.setter
    def max_aper(self, value: ConvertableToRealScalarQuantityTy):
        self._max_aper.value = value

    @property
    def radius(self) -> NscRadiusOfCurvParameter:
        """Radius of curvature of the surface."""
        return self._radius

    @radius.setter
    def radius(self, value: ConvertableToRealScalarQuantityTy):
        self._radius.value = value

    def flatten(self):
        """Flatten the surface, setting the :attr:`.StandardSurfaceObject.radius` to infinite."""
        self.radius = math.inf


@dataclass(init=False, frozen=True)
class StandardLensObjectData(NscObjectData):
    """Data associated with a standard lens non-sequential object."""

    front_radius: RealQuantityTy = Quantity(math.inf, "mm")
    front_curv: RealQuantityTy = Quantity(0.0, "1/mm")
    front_conic: RealQuantityTy = Quantity(0.0)
    front_clear_sdia: RealQuantityTy = Quantity(0.0, "mm")
    front_mech_sdia: RealQuantityTy = Quantity(0.0, "mm")
    back_radius: RealQuantityTy = Quantity(math.inf, "mm")
    back_curv: RealQuantityTy = Quantity(0.0, "1/mm")
    back_conic: RealQuantityTy = Quantity(0.0)
    back_clear_sdia: RealQuantityTy = Quantity(0.0, "mm")
    back_mech_sdia: RealQuantityTy = Quantity(0.0, "mm")
    thickness: RealQuantityTy = Quantity(0.0, "mm")

    _obj_type = NscObjectType.StandardLens

    _name_formatter = {
        **NscObjectData._name_formatter,
        "front_curv": "Front Curvature",
        "front_clear_sdia": "Front Clear SDIA",
        "front_mech_sdia": "Front Mech SDIA",
        "back_curv": "Back Curvature",
        "back_clear_sdia": "Back Clear SDIA",
        "back_mech_sdia": "Back Mech SDIA",
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0,
        y: ConvertableToRealScalarQuantityTy = 0,
        z: ConvertableToRealScalarQuantityTy = 0,
        tx: ConvertableToRealScalarQuantityTy = 0,
        ty: ConvertableToRealScalarQuantityTy = 0,
        tz: ConvertableToRealScalarQuantityTy = 0,
        material: str = "",
        front_radius: ConvertableToRealScalarQuantityTy = math.inf,
        front_curv: ConvertableToRealScalarQuantityTy = 0.0,
        front_conic: RealValueOrQuantityTy = 0.0,
        front_clear_sdia: ConvertableToRealScalarQuantityTy = 1.0,
        front_mech_sdia: ConvertableToRealScalarQuantityTy = 1.0,
        back_radius: ConvertableToRealScalarQuantityTy = math.inf,
        back_curv: ConvertableToRealScalarQuantityTy = 0.0,
        back_conic: RealValueOrQuantityTy = 0.0,
        back_clear_sdia: ConvertableToRealScalarQuantityTy = 1.0,
        back_mech_sdia: ConvertableToRealScalarQuantityTy = 1.0,
        thickness: ConvertableToRealScalarQuantityTy = 1.0,
    ):
        """Construct the standard lens data."""
        super().__init__(
            material=material,
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
        )
        front_curv = to_quantity(front_curv, 1 / get_lens_units())
        front_radius = lens_quantity(front_radius)

        if front_curv.m != 0 and not math.isinf(front_radius.m):
            raise ValueError("Cannot specify both curv1 and radius1 arguments!")
        using_curv1 = front_curv.m != 0

        back_curv = to_quantity(back_curv, 1 / get_lens_units())
        back_radius = lens_quantity(back_radius)

        if back_curv.m != 0 and not math.isinf(back_radius.m):
            raise ValueError("Cannot specify both curv2 and radius2 arguments!")
        using_curv2 = back_curv.m != 0

        object.__setattr__(self, "front_clear_sdia", lens_quantity(front_clear_sdia))
        object.__setattr__(self, "front_conic", dimensionless_quantity(front_conic))
        object.__setattr__(self, "front_curv", front_curv if using_curv1 else curv_from_radius(front_radius))
        object.__setattr__(self, "front_radius", front_radius if not using_curv1 else radius_from_curv(front_curv))
        object.__setattr__(self, "front_mech_sdia", lens_quantity(front_mech_sdia))
        object.__setattr__(self, "back_clear_sdia", lens_quantity(back_clear_sdia))
        object.__setattr__(self, "back_conic", dimensionless_quantity(back_conic))
        object.__setattr__(self, "back_curv", back_curv if using_curv2 else curv_from_radius(back_radius))
        object.__setattr__(self, "back_radius", back_radius if not using_curv2 else radius_from_curv(back_curv))
        object.__setattr__(self, "back_mech_sdia", lens_quantity(back_mech_sdia))
        object.__setattr__(self, "thickness", lens_quantity(thickness))


class StandardLensObject(NscObject[StandardLensObjectData]):
    """A standard lens non-sequential object type."""

    data_class_type = StandardLensObjectData

    _api_data_name = "IObjectStandardLens"

    _param_metadata = {
        **NscObject._param_metadata,
        "front_radius": _ParameterInfo(NscRadiusOfCurvParameter, "TheData.Radius1Cell"),
        "front_curv": _ParameterInfo(NscCurvatureAuxParameter, "TheData.Radius1Cell"),
        "front_conic": _ParameterInfo(ConicParameter, "TheData.Conic1Cell"),
        "front_clear_sdia": _ParameterInfo(ClearSDIAParameter, "TheData.Clear1Cell"),
        "front_mech_sdia": _ParameterInfo(MechSDIAParameter, "TheData.Edge1Cell"),
        "thickness": _ParameterInfo(ThicknessParameter, "TheData.ThicknessCell"),
        "back_radius": _ParameterInfo(NscRadiusOfCurvParameter, "TheData.Radius2Cell"),
        "back_curv": _ParameterInfo(NscCurvatureAuxParameter, "TheData.Radius2Cell"),
        "back_conic": _ParameterInfo(ConicParameter, "TheData.Conic2Cell"),
        "back_clear_sdia": _ParameterInfo(ClearSDIAParameter, "TheData.Clear2Cell"),
        "back_mech_sdia": _ParameterInfo(MechSDIAParameter, "TheData.Edge2Cell"),
    }

    @property
    def front_face(self) -> "NscObjectFace":
        """The front face of the standard lens."""
        return self.faces[1]

    @property
    def back_face(self) -> "NscObjectFace":
        """The back face of the standard lens."""
        return self.faces[2]

    @property
    def side_face(self) -> "NscObjectFace":
        """The side face of the standard lens."""
        return self.faces[0]

    @property
    def front_clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the front surface."""
        return self._front_clear_sdia

    @front_clear_sdia.setter
    def front_clear_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._front_clear_sdia.value = value

    @property
    def back_clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the back surface."""
        return self._back_clear_sdia

    @back_clear_sdia.setter
    def back_clear_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._back_clear_sdia.value = value

    @property
    def front_mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the front surface."""
        return self._front_mech_sdia

    @front_mech_sdia.setter
    def front_mech_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._front_mech_sdia.value = value

    @property
    def back_mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the back surface."""
        return self._back_mech_sdia

    @back_mech_sdia.setter
    def back_mech_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._back_mech_sdia.value = value

    @property
    def front_conic(self) -> ConicParameter:
        """Conic constant value for the front surface."""
        return self._front_conic

    @front_conic.setter
    def front_conic(self, value: RealValueOrQuantityTy):
        self._front_conic.value = value

    @property
    def back_conic(self) -> ConicParameter:
        """Conic constant value for the back surface."""
        return self._back_conic

    @back_conic.setter
    def back_conic(self, value: RealValueOrQuantityTy):
        self._back_conic.value = value

    @property
    def front_curv(self) -> NscCurvatureAuxParameter:
        """Curvature (reciprocal of radius of curvature) of the front surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.front_radius`
            (i.e., the radius cell). The :attr:`.NscCurvatureAuxParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self._front_curv

    @front_curv.setter
    def front_curv(self, value: ConvertableToRealScalarQuantityTy):
        self._front_curv.value = value

    @property
    def back_curv(self) -> NscCurvatureAuxParameter:
        """Curvature (reciprocal of radius of curvature) of the back surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            NCE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.StandardSurfaceObject.back_radius`
            (i.e., the radius cell). The :attr:`.NscCurvatureAuxParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the radius
            from the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self._back_curv

    @back_curv.setter
    def back_curv(self, value: ConvertableToRealScalarQuantityTy):
        self._back_curv.value = value

    @property
    def is_front_flat(self):
        """Whether the front surface is flat."""
        return not self.front_radius.is_enabled or math.isinf(self.front_radius)

    @property
    def is_back_flat(self):
        """Whether the back surface is flat."""
        return not self.back_radius.is_enabled or math.isinf(self.back_radius)

    @property
    def is_flat(self):
        """Whether the surface is flat (i.e., both sides have infinite-valued radius)."""
        return self.is_front_flat and self.is_back_flat

    @property
    def front_radius(self) -> NscRadiusOfCurvParameter:
        """Radius of curvature of the front surface."""
        return self._front_radius

    @front_radius.setter
    def front_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._front_radius.value = value

    @property
    def back_radius(self) -> NscRadiusOfCurvParameter:
        """Radius of curvature of the back surface."""
        return self._back_radius

    @back_radius.setter
    def back_radius(self, value: ConvertableToRealScalarQuantityTy):
        self._back_radius.value = value

    @property
    def thickness(self) -> ThicknessParameter:
        """Thickness of the surface."""
        return self._thickness

    @thickness.setter
    def thickness(self, value: ConvertableToRealScalarQuantityTy):
        self._thickness.value = value

    def flatten_front(self):
        """Flatten the front surface."""
        self.front_radius = math.inf

    def flatten_back(self):
        """Flatten the back surface."""
        self.back_radius = math.inf

    def flatten(self):
        """Flatten both sides of the surface."""
        self.flatten_front()
        self.flatten_back()
