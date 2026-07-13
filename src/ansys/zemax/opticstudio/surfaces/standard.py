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
    radius_y: RealQuantityTy = Quantity(math.inf, "mm")
    curv_x: RealQuantityTy = Quantity(0.0, "1/mm")
    curv_y: RealQuantityTy = Quantity(0.0, "1/mm")
    conic_x: RealQuantityTy = Quantity(0.0)
    conic_y: RealQuantityTy = Quantity(0.0)

    _surf_type = SurfaceType.Biconic

    _exclude_from_auto_str = ("radius", "curv", "conic", "chip_zone", "mech_sdia")

    _auxiliary_properties = SurfaceData._auxiliary_properties + ("curv_x", "curv_y")

    def __init__(
        self,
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
        """Construct the surface data."""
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
