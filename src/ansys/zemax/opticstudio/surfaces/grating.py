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
    spacing: RealQuantityTy = Quantity(math.inf, "um")
    diffraction_order: int = 1

    _surf_type = SurfaceType.DiffractionGrating

    _exclude_from_auto_str = ("chip_zone", "mech_sdia")

    _auxiliary_properties = SurfaceData._auxiliary_properties + ("spacing",)

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        coating: str = "",
        conic: RealValueOrQuantityTy = 0.0,
        material: str = "",
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        frequency: ConvertableToRealScalarQuantityTy = 0.0,
        spacing: ConvertableToRealScalarQuantityTy = math.inf,
        diffraction_order: int = 1,
    ):
        """Construct the diffraction grating surface data."""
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
