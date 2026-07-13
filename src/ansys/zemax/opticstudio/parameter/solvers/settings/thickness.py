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

# pyright: reportAttributeAccessIssue=false

"""Thickness parameter solver settings."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Union

from .... import Quantity
from ....enums.parameters import ParameterSolveType
from ....env import logdetail
from ....utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy, RealValueOrQuantityTy
from ....utilities.refs import get_owning_opsys
from ....utilities.units import dimensionless_quantity, lens_quantity
from ...base import DimensionlessFloatParameter, LensQuantityParameter, _ParameterInfo
from .base import (
    BaseParameterSolveSettings,
    BaseParameterSolveSettingsData,
    _SolverParameterMixin,
)

if TYPE_CHECKING:
    from ....surfaces.surface import Surface

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class MarginalRayHeightParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for marginal ray height solve settings."""

    _solve_type = ParameterSolveType.MarginalRayHeight

    height: RealQuantityTy = Quantity(0.0, "mm")
    pupil_zone: float = 0.0

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "height": "Marginal Ray Height",
    }

    def __init__(self, height: ConvertableToRealScalarQuantityTy = 0.0, pupil_zone: float = 0.0):
        """Construct the frozen solve settings for a marginal ray height solve."""
        object.__setattr__(self, "height", lens_quantity(height))
        object.__setattr__(self, "pupil_zone", float(pupil_zone))


class MarginalRayHeightSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the target value for a marginal ray height solve."""

    _name = "Marginal Ray Height Target"

    _static_cell_proxy_attr = "Height"


class PupilZoneSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the target value for a solver's pupil zone attribute."""

    _name = "Pupil Zone Target"

    _static_cell_proxy_attr = "PupilZone"


class MarginalRayHeightParameterSolveSettings(BaseParameterSolveSettings[MarginalRayHeightParameterSolveSettingsData]):
    """Marginal ray height parameter solve settings."""

    data_class_type = MarginalRayHeightParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "height": _ParameterInfo(MarginalRayHeightSolveParameter),
        "pupil_zone": _ParameterInfo(PupilZoneSolveParameter),
    }

    @property
    def height(self) -> MarginalRayHeightSolveParameter:
        """The marginal ray height target parameter."""
        return self._height

    @height.setter
    def height(self, value: ConvertableToRealScalarQuantityTy):
        self._height.value = value

    @property
    def pupil_zone(self) -> PupilZoneSolveParameter:
        """The marginal ray height pupil zone target parameter."""
        return self._pupil_zone

    @pupil_zone.setter
    def pupil_zone(self, value: float):
        self._pupil_zone.value = value


@dataclass(init=False, frozen=True)
class ChiefRayHeightParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for chief ray height solve settings."""

    _solve_type = ParameterSolveType.ChiefRayHeight

    height: RealQuantityTy = Quantity(0.0, "mm")

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "height": "Chief Ray Height",
    }

    def __init__(self, height: ConvertableToRealScalarQuantityTy = 0.0):
        """Construct the frozen solve settings for a chief ray height solve."""
        object.__setattr__(self, "height", lens_quantity(height))


class ChiefRayHeightSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the target value for a chief ray height solve."""

    _name = "Chief Ray Height Target"

    _static_cell_proxy_attr = "Height"


class ChiefRayHeightParameterSolveSettings(BaseParameterSolveSettings[ChiefRayHeightParameterSolveSettingsData]):
    """Chief ray height parameter solve settings."""

    data_class_type = ChiefRayHeightParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "height": _ParameterInfo(ChiefRayHeightSolveParameter),
    }

    @property
    def height(self) -> ChiefRayHeightSolveParameter:
        """The chief ray height target parameter."""
        return self._height

    @height.setter
    def height(self, value: ConvertableToRealScalarQuantityTy):
        self._height.value = value


@dataclass(init=False, frozen=True)
class EdgeThicknessParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for edge thickness solve settings."""

    _solve_type = ParameterSolveType.EdgeThickness

    thickness: RealQuantityTy = Quantity(0.0, "mm")
    radial_height: RealQuantityTy = Quantity(0.0, "mm")

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "thickness": "Edge Thickness",
    }

    def __init__(
        self,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        radial_height: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the frozen solve settings for an edge thickness solve."""
        object.__setattr__(self, "thickness", lens_quantity(thickness))
        object.__setattr__(self, "radial_height", lens_quantity(radial_height))


class EdgeThicknessSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the target value for an edge thickness solve."""

    _name = "Edge Thickness Target"

    _static_cell_proxy_attr = "Thickness"


class RadialHeightSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the radial height target value for an edge thickness solve."""

    _name = "Edge Thickness Radial Height Target"

    _static_cell_proxy_attr = "RadialHeight"


class EdgeThicknessParameterSolveSettings(BaseParameterSolveSettings[EdgeThicknessParameterSolveSettingsData]):
    """Edge thickness parameter solve settings."""

    data_class_type = EdgeThicknessParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "thickness": _ParameterInfo(EdgeThicknessSolveParameter),
        "radial_height": _ParameterInfo(RadialHeightSolveParameter),
    }

    @property
    def thickness(self) -> EdgeThicknessSolveParameter:
        """The edge thickness target parameter."""
        return self._thickness

    @thickness.setter
    def thickness(self, value: ConvertableToRealScalarQuantityTy):
        self._thickness.value = value

    @property
    def radial_height(self) -> RadialHeightSolveParameter:
        """The radial height target parameter for an edge thickness solve."""
        return self._radial_height

    @radial_height.setter
    def radial_height(self, value: ConvertableToRealScalarQuantityTy):
        self._radial_height.value = value


@dataclass(init=False, frozen=True)
class OPDParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for optical path difference solve settings."""

    _solve_type = ParameterSolveType.OpticalPathDifference

    opd: RealQuantityTy = Quantity(0.0, "")
    pupil_zone: float = 0.0

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "opd": "Optical Path Difference",
    }

    def __init__(self, opd: RealValueOrQuantityTy = 0.0, pupil_zone: float = 0.0):
        """Construct the frozen solve settings for an optical path difference solve."""
        object.__setattr__(self, "opd", dimensionless_quantity(opd))
        object.__setattr__(self, "pupil_zone", float(pupil_zone))


class OPDSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the target value for an optical path difference solve."""

    _name = "Optical Path Difference Target"

    _static_cell_proxy_attr = "OPD"


class OPDParameterSolveSettings(BaseParameterSolveSettings[OPDParameterSolveSettingsData]):
    """Optical path difference parameter solve settings."""

    data_class_type = OPDParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "opd": _ParameterInfo(OPDSolveParameter),
        "pupil_zone": _ParameterInfo(PupilZoneSolveParameter),
    }

    @property
    def opd(self) -> OPDSolveParameter:
        """The optical path difference target parameter."""
        return self._opd

    @opd.setter
    def opd(self, value: RealValueOrQuantityTy):
        self._opd.value = value

    @property
    def pupil_zone(self) -> PupilZoneSolveParameter:
        """The OPD solve pupil zone target parameter."""
        return self._pupil_zone

    @pupil_zone.setter
    def pupil_zone(self, value: float):
        self._pupil_zone.value = value


@dataclass(init=False, frozen=True)
class PositionParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for position solve settings."""

    _solve_type = ParameterSolveType.Position

    from_surf: "Surface"
    distance: RealQuantityTy = Quantity(0.0, "mm")

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "from_surf": "From Surface",
    }

    def __init__(
        self,
        from_surf: "Surface",
        distance: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the frozen solve settings for a position solve."""
        object.__setattr__(self, "from_surf", from_surf)
        object.__setattr__(self, "distance", lens_quantity(distance))


class PositionSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the target value for a position solve."""

    _name = "Position Target"

    _static_cell_proxy_attr = "Length"


class PositionParameterSolveSettings(BaseParameterSolveSettings[PositionParameterSolveSettingsData]):
    """Position parameter solve settings."""

    data_class_type = PositionParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "distance": _ParameterInfo(PositionSolveParameter),
    }

    @property
    def from_surf(self) -> "Surface":
        """The reference surface for maintaining the position solve."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.FromSurface)
        if surf_num < 0 or surf_num >= len(opsys):
            surf_num = 1  # default to the first surface if the current number is out of bounds
        return opsys[surf_num]

    @from_surf.setter
    def from_surf(self, value: Union["Surface", str, int]):
        from ....surfaces.surface import Surface

        if isinstance(value, Surface):
            surf = value
        else:
            opsys = get_owning_opsys(self).infer_as("seq")
            surf = opsys[value]

        SolveData = self.TheSolveData
        SolveData.FromSurface = surf.number
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(
                    logger,
                    "Set position solve surface reference, on '%s', to: %s",
                    self.name,
                    surf.description,
                )
            else:
                raise RuntimeError(
                    f"Failed to set position solve surface reference on parameter solve '{self.owner.name}' "
                    f"to surface '{surf.description}'."
                )

    @property
    def distance(self) -> PositionSolveParameter:
        """The position solve distance target parameter."""
        return self._distance

    @distance.setter
    def distance(self, value: ConvertableToRealScalarQuantityTy):
        self._distance.value = value


@dataclass(init=False, frozen=True)
class CompensatorParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for compensator solve settings."""

    _solve_type = ParameterSolveType.Compensator

    ref_surf: "Surface"
    distance_sum: RealQuantityTy = Quantity(0.0, "mm")

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "ref_surf": "Reference Surface",
    }

    def __init__(
        self,
        ref_surf: "Surface",
        distance_sum: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Construct the frozen solve settings for a compensator solve."""
        object.__setattr__(self, "ref_surf", ref_surf)
        object.__setattr__(self, "distance_sum", lens_quantity(distance_sum))


class CompensatorSolveParameter(_SolverParameterMixin, LensQuantityParameter):
    """A parameter representing the target value for a compensator solve."""

    _name = "Compensator Distance Sum Target"

    _static_cell_proxy_attr = "Sum"


class CompensatorParameterSolveSettings(BaseParameterSolveSettings[CompensatorParameterSolveSettingsData]):
    """Compensator parameter solve settings."""

    data_class_type = CompensatorParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "distance_sum": _ParameterInfo(CompensatorSolveParameter),
    }

    @property
    def ref_surf(self) -> "Surface":
        """The reference surface for maintaining the compensator solve."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.RefSurface)
        if surf_num < 0 or surf_num >= len(opsys):
            surf_num = 1  # default to the first surface if the current number is out of bounds
        return opsys[surf_num]

    @ref_surf.setter
    def ref_surf(self, value: Union["Surface", str, int]):
        from ....surfaces.surface import Surface

        if isinstance(value, Surface):
            surf = value
        else:
            opsys = get_owning_opsys(self).infer_as("seq")
            surf = opsys[value]

        SolveData = self.TheSolveData
        SolveData.RefSurface = surf.number
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(
                    logger,
                    "Set compensator solve surface reference, on '%s', to: %s",
                    self.name,
                    surf.description,
                )
            else:
                raise RuntimeError(
                    f"Failed to set compensator solve surface reference on parameter solve '{self.owner.name}' "
                    f"to surface '{surf.description}'."
                )

    @property
    def distance_sum(self) -> CompensatorSolveParameter:
        """The compensator solve distance sum target parameter."""
        return self._distance_sum

    @distance_sum.setter
    def distance_sum(self, value: ConvertableToRealScalarQuantityTy):
        self._distance_sum.value = value


@dataclass(init=False, frozen=True)
class CenterOfCurvatureParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for center of curvature solve settings."""

    _solve_type = ParameterSolveType.CenterOfCurvature

    ref_surf: "Surface"

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "ref_surf": "Reference Surface",
    }

    def __init__(self, ref_surf: "Surface"):
        """Construct the frozen solve settings for a center of curvature solve."""
        object.__setattr__(self, "ref_surf", ref_surf)


class CenterOfCurvatureParameterSolveSettings(BaseParameterSolveSettings[CenterOfCurvatureParameterSolveSettingsData]):
    """Center of curvature parameter solve settings."""

    data_class_type = CenterOfCurvatureParameterSolveSettingsData

    @property
    def ref_surf(self) -> "Surface":
        """The reference surface for maintaining the center of curvature solve."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.RefSurface)
        if surf_num < 0 or surf_num >= len(opsys):
            surf_num = 1  # default to the first surface if the current number is out of bounds
        return opsys[surf_num]

    @ref_surf.setter
    def ref_surf(self, value: Union["Surface", str, int]):
        from ....surfaces.surface import Surface

        if isinstance(value, Surface):
            surf = value
        else:
            opsys = get_owning_opsys(self).infer_as("seq")
            surf = opsys[value]

        SolveData = self.TheSolveData
        SolveData.RefSurface = surf.number
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(
                    logger,
                    "Set center of curvature solve surface reference, on '%s', to: %s",
                    self.name,
                    surf.description,
                )
            else:
                raise RuntimeError(
                    f"Failed to set center of curvature solve surface reference on parameter solve '{self.owner.name}' "
                    f"to surface '{surf.description}'."
                )


@dataclass(frozen=True)
class PupilPositionParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for pupil position solve settings."""

    _solve_type = ParameterSolveType.PupilPosition


class PupilPositionParameterSolveSettings(BaseParameterSolveSettings[PupilPositionParameterSolveSettingsData]):
    """Pupil position parameter solve settings."""

    data_class_type = PupilPositionParameterSolveSettingsData
