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

"""Grating surface types and associated logic."""

from dataclasses import dataclass
import logging
import math

from .. import Quantity
from ..enums import SurfaceType
from ..parameter.base import _ParameterInfo
from ..parameter.diffraction import DiffractionOrderParameter, GratingFrequencyParameter, GratingSpacingAuxParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.units import to_quantity
from .surface import Surface, SurfaceData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class DiffractionGratingData(SurfaceData):
    """Data associated with a diffraction grating surface."""

    frequency: RealQuantityTy = Quantity(0.0, "1/um")
    """Grating frequency (groove density)."""
    spacing: RealQuantityTy = Quantity(math.inf, "um")
    """Grating spacing (reciprocal of grating frequency)."""
    diffraction_order: int = 1
    """Diffraction order of the grating."""

    _surf_type = SurfaceType.DiffractionGrating

    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    _auxiliary_properties = SurfaceData._auxiliary_properties + ("spacing",)

    def __init__(
        self,
        *,
        frequency: ConvertableToRealScalarQuantityTy = 0.0,
        spacing: ConvertableToRealScalarQuantityTy = math.inf,
        diffraction_order: int = 1,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the diffraction grating surface data.

        Parameters
        ----------
        frequency : :class:`pint.Quantity` | float | int | str
            Grating frequency (groove density).

            If a value is specified without units, it is assumed to be in 1/um.

            Default: 0.0.

        spacing : :class:`pint.Quantity` | float | int | str
            Grating spacing (reciprocal of grating frequency).

            If a value is specified without units, it is assumed to be in um.

            Default: infinity.

        diffraction_order : int
            Diffraction order of the grating.

            Default: 1.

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

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        d = to_quantity(spacing, "um")
        t = to_quantity(frequency, "1/um")
        if t.m != 0 and not math.isinf(d.m):
            raise ValueError("Cannot specify both groove density and grating spacing; they are reciprocals.")
        using_groove_density = t.m != 0

        super().__init__(
            clear_sdia=clear_sdia,
            coating=coating,
            conic=conic,
            material=material,
            radius=radius,
            tce=tce,
            thickness=thickness,
        )
        object.__setattr__(self, "frequency", t if using_groove_density else 1.0 / d)
        object.__setattr__(self, "spacing", d if not using_groove_density else 1.0 / t)
        object.__setattr__(self, "diffraction_order", int(diffraction_order))


class DiffractionGratingSurface(Surface[DiffractionGratingData]):
    """A diffraction grating surface."""

    data_class_type = DiffractionGratingData

    _api_data_name = "ISurfaceDiffractionGrating"

    _param_metadata = {
        **Surface._param_metadata,
        "frequency": _ParameterInfo(GratingFrequencyParameter, "TheData.LinesPerMicroMeterCell"),
        "spacing": _ParameterInfo(GratingSpacingAuxParameter, "TheData.LinesPerMicroMeterCell"),
        "diffraction_order": _ParameterInfo(DiffractionOrderParameter, "TheData.DiffractionOrderCell"),
    }

    @property
    def frequency(self) -> GratingFrequencyParameter:
        """Groove density parameter."""
        return self._frequency

    @frequency.setter
    def frequency(self, value: ConvertableToRealScalarQuantityTy):
        self._frequency.value = value

    @property
    def spacing(self) -> GratingSpacingAuxParameter:
        """Space between grating grooves parameter.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to grating spacing. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.DiffractionGratingSurface.frequency`
            (i.e., the lines per micron cell). The :attr:`.GratingSpacingAuxParameter.value` property will
            apply the reciprocal to the value of the underlying cell to get / set the spacing from
            the density.

            In short, this parameter exists as a convenient way for you to work with
            grating spacings instead of groove densities if you so desire.
        """
        return self._spacing

    @spacing.setter
    def spacing(self, value: ConvertableToRealScalarQuantityTy):
        self._spacing.value = value

    @property
    def diffraction_order(self) -> DiffractionOrderParameter:
        """Diffraction order parameter."""
        return self._diffraction_order

    @diffraction_order.setter
    def diffraction_order(self, value: int):
        self._diffraction_order.value = value
