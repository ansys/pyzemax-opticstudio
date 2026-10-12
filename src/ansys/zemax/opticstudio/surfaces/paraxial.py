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
    """Focal length of the paraxial surface as measured in air (unity index)."""
    opd_mode: OPDMode = OPDMode.PhaseIntegration
    """OPD calculation mode.

    This can be any of the following:
        - :attr:`.ParaxialSurfaceOPDMode.RealParabasalRayConjugates` or "real parabasal ray conjugates"
        - :attr:`.ParaxialSurfaceOPDMode.PhaseIntegration` or "phase integration"
        - :attr:`.ParaxialSurfaceOPDMode.AssumeInfiniteConjugates` or "assume infinite conjugates"
        - :attr:`.ParaxialSurfaceOPDMode.ParaxialParabasalRayConjugates` or "paraxial parabasal ray conjugates"
    """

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
        *,
        focal_length: ConvertableToRealScalarQuantityTy = 100.0,
        opd_mode: OPDMode | _TY_PARAXIAL_OPD_MODE = OPDMode.PhaseIntegration,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the paraxial surface data.

        Parameters
        ----------
        focal_length : :class:`pint.Quantity` | float | int | str
            Focal length of the paraxial surface as measured in air (unity index).

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 100.0.

        opd_mode : :class:`OPDMode` | {"real parabasal ray conjugates", "phase integration",
            "assume infinite conjugates", "paraxial parabasal ray conjugates"}

            OPD calculation mode for the paraxial surface.

            Default: "phase integration".

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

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
        """OPD calculation mode.

        This can be any of the following:
            - :attr:`.ParaxialSurfaceOPDMode.RealParabasalRayConjugates` or "real parabasal ray conjugates"
            - :attr:`.ParaxialSurfaceOPDMode.PhaseIntegration` or "phase integration"
            - :attr:`.ParaxialSurfaceOPDMode.AssumeInfiniteConjugates` or "assume infinite conjugates"
            - :attr:`.ParaxialSurfaceOPDMode.ParaxialParabasalRayConjugates` or "paraxial parabasal ray conjugates"
        """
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
    """Optical power in the X direction."""
    power_y: RealQuantityTy = Quantity(0.0, "1/mm")
    """Optical power in the Y direction."""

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
        *,
        power_x: ConvertableToRealScalarQuantityTy = 0.0,
        power_y: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the paraxial surface data.

        Parameters
        ----------
        power_x : :class:`pint.Quantity` | float | int | str
            Optical power in the X direction.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        power_y : :class:`pint.Quantity` | float | int | str
            Optical power in the Y direction.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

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
