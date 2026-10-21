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

"""Standard surface type and associated logic."""

from dataclasses import dataclass
import math
from typing import cast

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.radius import ConicParameter, SeqCurvatureAuxParameter, SeqRadiusOfCurvParameter
from ..utilities._type_aliases import (
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class StandardData(SurfaceData):
    """Data associated with a sequential standard lens surface."""

    _surf_type = SurfaceType.Standard


class Standard(Surface[StandardData]):
    """A sequential standard lens surface type."""

    data_class_type = StandardData

    _api_data_name = "Standard"

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the standard surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        return self._std_sag(x, y)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the standard surface aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)


@dataclass(init=False, frozen=True)
class BiconicData(SurfaceData):
    """Data associated with a sequential biconic lens surface."""

    radius_x: RealQuantityTy = Quantity(math.inf, "mm")
    """The radius of curvature along the x-axis."""
    radius_y: RealQuantityTy = Quantity(math.inf, "mm")
    """The radius of curvature along the y-axis."""
    curv_x: RealQuantityTy = Quantity(0.0, "1/mm")
    """The curvature (reciprocal of the radius of curvature) along the x-axis."""
    curv_y: RealQuantityTy = Quantity(0.0, "1/mm")
    """The curvature (reciprocal of the radius of curvature) along the y-axis."""
    conic_x: RealQuantityTy = Quantity(0.0)
    """The conic constant along the x-axis."""
    conic_y: RealQuantityTy = Quantity(0.0)
    """The conic constant along the y-axis."""

    _surf_type = SurfaceType.Biconic

    _exclude_from_auto_str = ("radius", "curv", "conic", "chip_zone", "mech_sdia")

    _auxiliary_properties = SurfaceData._auxiliary_properties + ("curv_x", "curv_y")

    def __init__(
        self,
        *,
        radius_x: ConvertableToRealScalarQuantityTy = math.inf,
        curv_x: ConvertableToRealScalarQuantityTy = 0.0,
        radius_y: ConvertableToRealScalarQuantityTy = math.inf,
        curv_y: ConvertableToRealScalarQuantityTy = 0.0,
        conic_x: RealValueOrQuantityTy = 0.0,
        conic_y: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the surface data.

        Parameters
        ----------
        radius_x : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface along the x-axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        curv_x : :class:`pint.Quantity` | float | int | str
            Curvature (reciprocal of radius of curvature) of the surface along the x-axis.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0, meaning a flat surface.

        radius_y : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface along the y-axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        curv_y : :class:`pint.Quantity` | float | int | str
            Curvature (reciprocal of radius of curvature) of the surface along the y-axis.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0, meaning a flat surface.

        conic_x : float
            Conic constant of the surface along the x-axis.

            Default: 0.0, meaning a spherical surface.

        conic_y : float
            Conic constant of the surface along the y-axis.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        super().__init__(
            thickness=thickness,
            material=material,
            coating=coating,
            clear_sdia=clear_sdia,
            tce=tce,
        )

        curv_x = cast(RealQuantityTy, to_quantity(curv_x, 1 / get_lens_units()))
        radius_x = cast(RealQuantityTy, lens_quantity(radius_x))
        if curv_x.m != 0 and not math.isinf(radius_x.m):
            raise ValueError("Cannot specify both curv_x and radius_x arguments!")
        using_curv_x = curv_x.m != 0

        curv_y = cast(RealQuantityTy, to_quantity(curv_y, 1 / get_lens_units()))
        radius_y = cast(RealQuantityTy, lens_quantity(radius_y))
        if curv_y.m != 0 and not math.isinf(radius_y.m):
            raise ValueError("Cannot specify both curv_y and radius_y arguments!")
        using_curv_y = curv_y.m != 0

        object.__setattr__(self, "curv_x", curv_x if using_curv_x else curv_from_radius(radius_x))
        object.__setattr__(self, "radius_x", radius_from_curv(curv_x) if using_curv_x else radius_x)
        object.__setattr__(self, "conic_x", dimensionless_quantity(conic_x))

        object.__setattr__(self, "curv_y", curv_y if using_curv_y else curv_from_radius(radius_y))
        object.__setattr__(self, "radius_y", radius_from_curv(curv_y) if using_curv_y else radius_y)
        object.__setattr__(self, "conic_y", dimensionless_quantity(conic_y))


class BiconicSurface(Surface[BiconicData]):
    """A sequential biconic lens surface type."""

    data_class_type = BiconicData

    _api_data_name = "ISurfaceBiconic"

    _param_metadata = {
        **Surface._param_metadata,
        "radius_x": _ParameterInfo(SeqRadiusOfCurvParameter, "TheData.XRadiusCell", axis="x"),
        "radius_y": _ParameterInfo(SeqRadiusOfCurvParameter, "RadiusCell", axis="y"),
        "curv_x": _ParameterInfo(SeqCurvatureAuxParameter, "TheData.XRadiusCell", axis="x"),
        "curv_y": _ParameterInfo(SeqCurvatureAuxParameter, "RadiusCell", axis="y"),
        "conic_x": _ParameterInfo(ConicParameter, "TheData.XConicCell", axis="x"),
        "conic_y": _ParameterInfo(ConicParameter, "ConicCell", axis="y"),
    }

    @property
    def conic_x(self) -> ConicParameter:
        """Conic constant value in x-direction."""
        return self._conic_x

    @conic_x.setter
    def conic_x(self, value: RealValueOrQuantityTy):
        self._conic_x.value = value

    @property
    def conic_y(self) -> ConicParameter:
        """Conic constant value in y-direction."""
        return self._conic_y

    @conic_y.setter
    def conic_y(self, value: RealValueOrQuantityTy):
        self._conic_y.value = value

    @property
    def radius_x(self) -> SeqRadiusOfCurvParameter:
        """Radius of curvature in x-direction."""
        return self._radius_x

    @radius_x.setter
    def radius_x(self, value: RealValueOrQuantityTy):
        self._radius_x.value = value

    @property
    def radius_y(self) -> SeqRadiusOfCurvParameter:
        """Radius of curvature in y-direction."""
        return self._radius_y

    @radius_y.setter
    def radius_y(self, value: RealValueOrQuantityTy):
        self._radius_y.value = value

    @property
    def curv_x(self) -> SeqCurvatureAuxParameter:
        """Curvature in x-direction."""
        return self._curv_x

    @curv_x.setter
    def curv_x(self, value: RealValueOrQuantityTy):
        self._curv_x.value = value

    @property
    def curv_y(self) -> SeqCurvatureAuxParameter:
        """Curvature in y-direction."""
        return self._curv_y

    @curv_y.setter
    def curv_y(self, value: RealValueOrQuantityTy):
        self._curv_y.value = value

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the biconic surface, as measured from the vertex along the local z-axis.

        See :meth:`.Surface.sag` for parameter and return object details.
        """
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m

        cx = self.curv_x.value.m
        cy = self.curv_y.value.m
        kx = self.conic_x.value.m
        ky = self.conic_y.value.m

        z = (cx * x**2 + cy * y**2) / (1 + np.sqrt(1 - (1 + kx) * cx**2 * x**2 - (1 + ky) * cy**2 * y**2))
        return lens_quantity(z, opsys=opsys)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the standard surface aperture.

        See :meth:`.Surface.sag_mask` for parameter and return object details.
        """
        return self._std_sag_mask(nx, ny)
