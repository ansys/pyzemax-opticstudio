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

"""Irregular surface type and associated logic."""

from dataclasses import dataclass
import math
from typing import cast

import numpy as np

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.coord import DecenterParameter, TiltParameter
from ..parameter.irregular import (
    IrregularAngleParameter,
    IrregularAstigmatismParameter,
    IrregularComaParameter,
    IrregularSphericalParameter,
)
from ..utilities._type_aliases import (
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    RealFlexTy,
    RealMaybeArrayTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import lens_quantity, to_quantity
from .surface import Surface, SurfaceData


@dataclass(init=False, frozen=True)
class IrregularData(SurfaceData):
    """Data associated with an Irregular surface."""

    xdec: RealQuantityTy = Quantity(0.0, "mm")
    """Decenter in the X direction."""
    ydec: RealQuantityTy = Quantity(0.0, "mm")
    """Decenter in the Y direction."""
    xtilt: RealQuantityTy = Quantity(0.0, "degrees")
    """Tilt about the X axis."""
    ytilt: RealQuantityTy = Quantity(0.0, "degrees")
    """Tilt about the Y axis."""
    spherical: RealQuantityTy = Quantity(0.0, "mm")
    """Spherical aberration coefficient."""
    astigmatism: RealQuantityTy = Quantity(0.0, "mm")
    """Astigmatism coefficient."""
    coma: RealQuantityTy = Quantity(0.0, "mm")
    """Coma coefficient."""
    angle: RealQuantityTy = Quantity(0.0, "degrees")
    """Orientation angle for the astigmatism and coma terms."""

    _surf_type = SurfaceType.Irregular

    _name_formatter = {
        **SurfaceData._name_formatter,
        "xdec": "Decenter X",
        "ydec": "Decenter Y",
        "xtilt": "Tilt about X",
        "ytilt": "Tilt about Y",
        "spherical": "Z_s",
        "astigmatism": "Z_a",
        "coma": "Z_c",
        "angle": "Angle",
    }

    def __init__(
        self,
        *,
        xdec: ConvertableToRealScalarQuantityTy = 0.0,
        ydec: ConvertableToRealScalarQuantityTy = 0.0,
        xtilt: ConvertableToRealScalarQuantityTy = 0.0,
        ytilt: ConvertableToRealScalarQuantityTy = 0.0,
        spherical: ConvertableToRealScalarQuantityTy = 0.0,
        astigmatism: ConvertableToRealScalarQuantityTy = 0.0,
        coma: ConvertableToRealScalarQuantityTy = 0.0,
        angle: ConvertableToRealScalarQuantityTy = 0.0,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the irregular surface data.

        Parameters
        ----------
        xdec : :class:`pint.Quantity` | float | int | str
            Decenter along the X-axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        ydec : :class:`pint.Quantity` | float | int | str
            Decenter along the Y-axis.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        xtilt : :class:`pint.Quantity` | float | int | str
            Tilt about the X-axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ytilt : :class:`pint.Quantity` | float | int | str
            Tilt about the Y-axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        spherical : :class:`pint.Quantity` | float | int | str
            Spherical aberration coefficient.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        astigmatism : :class:`pint.Quantity` | float | int | str
            Astigmatism coefficient.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        coma : :class:`pint.Quantity` | float | int | str
            Coma coefficient.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        angle : :class:`pint.Quantity` | float | int | str
            Orientation angle for the astigmatism and coma terms.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        conic : float
            Conic constant of the surface.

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
            radius=radius,
            thickness=thickness,
            material=material,
            coating=coating,
            chip_zone=chip_zone,
            clear_sdia=clear_sdia,
            mech_sdia=mech_sdia,
            tce=tce,
            conic=conic,
        )
        object.__setattr__(self, "xdec", lens_quantity(xdec))
        object.__setattr__(self, "ydec", lens_quantity(ydec))
        object.__setattr__(self, "xtilt", to_quantity(xtilt, "degrees"))
        object.__setattr__(self, "ytilt", to_quantity(ytilt, "degrees"))
        object.__setattr__(self, "spherical", lens_quantity(spherical))
        object.__setattr__(self, "astigmatism", lens_quantity(astigmatism))
        object.__setattr__(self, "coma", lens_quantity(coma))
        object.__setattr__(self, "angle", to_quantity(angle, "degrees"))


class IrregularSurface(Surface[IrregularData]):
    """An Irregular sequential surface."""

    data_class_type = IrregularData

    _api_data_name = "ISurfaceIrregular"

    _param_metadata = {
        **Surface._param_metadata,
        "xdec": _ParameterInfo(DecenterParameter, "TheData.Decenter_X_Cell", axis="x"),
        "ydec": _ParameterInfo(DecenterParameter, "TheData.Decenter_Y_Cell", axis="y"),
        "xtilt": _ParameterInfo(TiltParameter, "TheData.TiltAbout_X_Cell", axis="x"),
        "ytilt": _ParameterInfo(TiltParameter, "TheData.TiltAbout_Y_Cell", axis="y"),
        "spherical": _ParameterInfo(IrregularSphericalParameter, "TheData.SphericalCell"),
        "astigmatism": _ParameterInfo(IrregularAstigmatismParameter, "TheData.AstigmatismCell"),
        "coma": _ParameterInfo(IrregularComaParameter, "TheData.ComaCell"),
        "angle": _ParameterInfo(IrregularAngleParameter, "TheData.AngleCell"),
    }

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
    def spherical(self) -> IrregularSphericalParameter:
        """Spherical aberration coefficient."""
        return self._spherical

    @spherical.setter
    def spherical(self, value: ConvertableToRealScalarQuantityTy):
        self._spherical.value = value

    @property
    def astigmatism(self) -> IrregularAstigmatismParameter:
        """Astigmatism coefficient."""
        return self._astigmatism

    @astigmatism.setter
    def astigmatism(self, value: ConvertableToRealScalarQuantityTy):
        self._astigmatism.value = value

    @property
    def coma(self) -> IrregularComaParameter:
        """Coma coefficient."""
        return self._coma

    @coma.setter
    def coma(self, value: ConvertableToRealScalarQuantityTy):
        self._coma.value = value

    @property
    def angle(self) -> IrregularAngleParameter:
        """Orientation angle for the astigmatism and coma terms."""
        return self._angle

    @angle.setter
    def angle(self, value: ConvertableToRealScalarQuantityTy):
        self._angle.value = value

    def _surface_local_xy(self, x: RealFlexTy, y: RealFlexTy) -> tuple[RealMaybeArrayTy, RealMaybeArrayTy]:
        """Transform coordinates into the Irregular surface's local decentered and tilted frame."""
        x_local = np.asarray(x - self.xdec.value.m, dtype=float)
        y_local = np.asarray(y - self.ydec.value.m, dtype=float)
        z_local = np.zeros_like(x_local + y_local, dtype=float)

        ytilt = math.radians(self.ytilt.value.m)
        x_after_y = np.cos(ytilt) * x_local - np.sin(ytilt) * z_local
        y_after_y = y_local
        z_after_y = np.sin(ytilt) * x_local + np.cos(ytilt) * z_local

        xtilt = math.radians(self.xtilt.value.m)
        x_after_x = x_after_y
        y_after_x = np.cos(xtilt) * y_after_y + np.sin(xtilt) * z_after_y

        return cast(RealMaybeArrayTy, x_after_x), cast(RealMaybeArrayTy, y_after_x)

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the irregular surface, as measured from the vertex along the local z-axis."""
        opsys = self.opsys
        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m

        x_, y_ = self._surface_local_xy(x_, y_)

        base = self._std_sag(x_, y_)

        rmax = float(self.clear_sdia)
        if rmax <= 0 or not math.isfinite(rmax):
            return base

        px = x_ / rmax
        py = y_ / rmax
        p2 = px**2 + py**2

        theta = np.radians(self.angle.value.m)
        py_prime = py * np.cos(theta) - px * np.sin(theta)

        deviation = (
            self.spherical.value.m * p2**2 + self.astigmatism.value.m * py_prime**2 + self.coma.value.m * p2 * py_prime
        )
        return base + to_quantity(deviation, base.units)

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        """Boolean mask indicating valid sag points within the irregular surface aperture."""
        return self._std_sag_mask(nx, ny)
