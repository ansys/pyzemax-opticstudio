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

"""Paraxial surface types and associated logic."""

from dataclasses import dataclass
import logging

from .. import Quantity
from ..enums import SurfaceType
from ..enums.surfaces import ParaxialSurfaceOPDMode as OPDMode
from ..enums.surfaces import _TY_PARAXIAL_OPD_MODE
from ..env import logdetail
from ..parameter.base import _ParameterInfo
from ..parameter.radius import OpticalPowerParameter
from ..parameter.thickness import FocalLengthParameter
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    RealQuantityTy,
)
from ..utilities.strings import quoted
from ..utilities.units import get_lens_units, lens_quantity, to_quantity
from .surface import Surface, SurfaceData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class ParaxialData(SurfaceData):
    """Data associated with a paraxial surface."""

    focal_length: RealQuantityTy = Quantity(0.0, "mm")
    opd_mode: OPDMode = OPDMode.PhaseIntegration

    _surf_type = SurfaceType.Paraxial

    _name_formatter = {
        **SurfaceData._name_formatter,
        "opd_mode": "OPD Calculation Mode",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "opd_mode": lambda v: quoted(v.name) + f" ({v.value})",
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "coating",
        "conic",
        "material",
        "mech_sdia",
        "radius",
        "curv",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        focal_length: ConvertableToRealScalarQuantityTy = 100.0,
        opd_mode: OPDMode | _TY_PARAXIAL_OPD_MODE = OPDMode.PhaseIntegration,
    ):
        """Construct the paraxial surface data."""
        super().__init__(clear_sdia=clear_sdia, tce=tce, thickness=thickness)
        object.__setattr__(self, "focal_length", lens_quantity(focal_length))
        object.__setattr__(self, "opd_mode", OPDMode.from_string(opd_mode) if isinstance(opd_mode, str) else opd_mode)


class ParaxialSurface(Surface[ParaxialData]):
    """A paraxial surface."""

    data_class_type = ParaxialData

    _api_data_name = "ISurfaceParaxial"

    _param_metadata = {
        **Surface._param_metadata,
        "focal_length": _ParameterInfo(FocalLengthParameter, "TheData.FocalLengthCell"),
    }

    @property
    def focal_length(self) -> FocalLengthParameter:
        """Focal length as measured in air (unity index)."""
        return self._focal_length

    @focal_length.setter
    def focal_length(self, value: ConvertableToRealScalarQuantityTy) -> None:
        self._focal_length.value = value

    @property
    def opd_mode(self) -> OPDMode:
        """OPD calculation mode."""
        mode = int(self.TheData.OPDMode)
        return OPDMode(mode)

    @opd_mode.setter
    def opd_mode(self, value: OPDMode | _TY_PARAXIAL_OPD_MODE) -> None:
        if isinstance(value, str):
            value = OPDMode.from_string(value)
        if not isinstance(value, OPDMode):
            raise TypeError(f"Expected a ParaxialSurfaceOPDMode or string, but got {type(value)}")
        self.TheData.OPDMode = int(value.value)

        match value:
            case OPDMode.RealParabasalRayConjugates:
                logdetail(
                    logger,
                    "Set OPD Mode of %s to %d: computation will be based upon the conjugate positions "
                    "calculated by tracing real parabasal rays. This is the preferred option for axial "
                    "system with modest aberrations.",
                    self.name,
                    value.value,
                )
            case OPDMode.PhaseIntegration:
                logdetail(
                    logger,
                    "Set OPD Mode of %s to %d: computation will involve integrating the actual phase introduced "
                    "by the surface for each ray traced. This is the preferred option for systems with significant "
                    "aberrations; or non-axial systems. It will be the most accurate option, but also the slowest.",
                    self.name,
                    value.value,
                )
            case OPDMode.AssumeInfiniteConjugates:
                logdetail(
                    logger,
                    "Set OPD Mode of %s to %d: computation will assume that the lens is used at infinite conjugates "
                    "regardless of the actual conjugates. This option will return incorrect results if the incoming "
                    "beam is not reasonably collimated.",
                    self.name,
                    value.value,
                )
            case OPDMode.ParaxialParabasalRayConjugates:
                logdetail(
                    logger,
                    "Set OPD Mode of %s to %d: computation will be based upon the conjugate positions calculated "
                    "using paraxial parabasal ray tracing. This option is faster than tracing real rays, but may "
                    "be less accurate for systems with significant aberrations.",
                    self.name,
                    value.value,
                )


@dataclass(init=False, frozen=True)
class ParaxialXYData(SurfaceData):
    """Data associated with a paraxial XY surface."""

    power_x: RealQuantityTy = Quantity(0.0, "1/mm")
    power_y: RealQuantityTy = Quantity(0.0, "1/mm")

    _surf_type = SurfaceType.ParaxialXY

    _exclude_from_auto_str = (
        "chip_zone",
        "coating",
        "conic",
        "material",
        "mech_sdia",
        "radius",
        "curv",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        power_x: ConvertableToRealScalarQuantityTy = 0.0,
        power_y: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the paraxial surface data."""
        super().__init__(clear_sdia=clear_sdia, tce=tce, thickness=thickness)
        object.__setattr__(self, "power_x", to_quantity(power_x, get_lens_units() ** -1))
        object.__setattr__(self, "power_y", to_quantity(power_y, get_lens_units() ** -1))


class ParaxialXYSurface(Surface[ParaxialXYData]):
    """A paraxial XY surface."""

    data_class_type = ParaxialXYData

    _api_data_name = "ISurfaceParaxialXY"

    _param_metadata = {
        **Surface._param_metadata,
        "power_x": _ParameterInfo(OpticalPowerParameter, "TheData.X_PowerCell", axis="x"),
        "power_y": _ParameterInfo(OpticalPowerParameter, "TheData.Y_PowerCell", axis="y"),
    }

    @property
    def power_x(self) -> OpticalPowerParameter:
        """Optical power in the X direction."""
        return self._power_x

    @power_x.setter
    def power_x(self, value: ConvertableToRealScalarQuantityTy):
        self._power_x.value = value

    @property
    def power_y(self) -> OpticalPowerParameter:
        """Optical power in the Y direction."""
        return self._power_y

    @power_y.setter
    def power_y(self, value: ConvertableToRealScalarQuantityTy):
        self._power_y.value = value
