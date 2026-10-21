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

"""Curvature related parameter solver settings."""

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Union

from .... import Unit
from ....enums.parameters import ParameterSolveType
from ....env import logdetail
from ....utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ....utilities.refs import get_owning_opsys
from ....utilities.units import get_lens_units, to_quantity
from ...base import DimensionlessFloatParameter, QuantityParameter, _ParameterInfo
from .base import (
    BaseParameterSolveSettings,
    BaseParameterSolveSettingsData,
    _SolverParameterMixin,
)

if TYPE_CHECKING:
    from ....surfaces.surface import Surface

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class MarginalRayAngleParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for marginal ray angle solve settings."""

    _solve_type = ParameterSolveType.MarginalRayAngle

    angle: RealQuantityTy
    """The target value for the marginal ray angle solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "angle": "Marginal Ray Angle",
    }

    def __init__(self, angle: ConvertableToRealScalarQuantityTy):
        """Initialize the frozen solve settings for a marginal ray angle solve.

        Parameters
        ----------
        angle : :class:`pint.Quantity` | float | int | str
            The target value for the marginal ray angle solve.

            If a value is specified without units, it is assumed to be in degrees.
        """
        object.__setattr__(self, "angle", to_quantity(angle, "deg"))


class MarginalRayAngleSolveParameter(_SolverParameterMixin, QuantityParameter):
    """A parameter representing the target value for a marginal ray angle solve."""

    _name = "Marginal Ray Angle Target"

    _static_cell_proxy_attr = "Angle"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)


class MarginalRayAngleParameterSolveSettings(BaseParameterSolveSettings[MarginalRayAngleParameterSolveSettingsData]):
    """Marginal ray angle parameter solve settings."""

    data_class_type = MarginalRayAngleParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "angle": _ParameterInfo(MarginalRayAngleSolveParameter),
    }

    @property
    def angle(self) -> MarginalRayAngleSolveParameter:
        """The marginal ray angle target parameter."""
        return self._angle

    @angle.setter
    def angle(self, value: ConvertableToRealScalarQuantityTy):
        """Set the marginal ray angle target value."""
        self._angle.value = value


@dataclass(init=False, frozen=True)
class ChiefRayAngleParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for chief ray angle solve settings."""

    _solve_type = ParameterSolveType.ChiefRayAngle

    angle: RealQuantityTy
    """The target value for the chief ray angle solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "angle": "Chief Ray Angle",
    }

    def __init__(self, angle: ConvertableToRealScalarQuantityTy):
        """Initialize the frozen solve settings for a chief ray angle solve.

        Parameters
        ----------
        angle : :class:`pint.Quantity` | float | int | str
            The target value for the chief ray angle solve.

            If a value is specified without units, it is assumed to be in degrees.
        """
        object.__setattr__(self, "angle", to_quantity(angle, "deg"))


class ChiefRayAngleSolveParameter(_SolverParameterMixin, QuantityParameter):
    """A parameter representing the target value for a chief ray angle solve."""

    _name = "Chief Ray Angle Target"

    _static_cell_proxy_attr = "Angle"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(Unit("degrees"), *args, **kwargs)


class ChiefRayAngleParameterSolveSettings(BaseParameterSolveSettings[ChiefRayAngleParameterSolveSettingsData]):
    """Chief ray angle parameter solve settings."""

    data_class_type = ChiefRayAngleParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "angle": _ParameterInfo(ChiefRayAngleSolveParameter),
    }

    @property
    def angle(self) -> ChiefRayAngleSolveParameter:
        """The chief ray angle target parameter."""
        return self._angle

    @angle.setter
    def angle(self, value: ConvertableToRealScalarQuantityTy):
        """Set the chief ray angle target value."""
        self._angle.value = value


@dataclass(frozen=True)
class MarginalRayNormalParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a marginal ray normal solve."""

    _solve_type = ParameterSolveType.MarginalRayNormal


class MarginalRayNormalParameterSolveSettings(BaseParameterSolveSettings[MarginalRayNormalParameterSolveSettingsData]):
    """Solve settings for a marginal ray normal solve."""

    data_class_type = MarginalRayNormalParameterSolveSettingsData


@dataclass(frozen=True)
class ChiefRayNormalParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a chief ray normal solve."""

    _solve_type = ParameterSolveType.ChiefRayNormal


class ChiefRayNormalParameterSolveSettings(BaseParameterSolveSettings[ChiefRayNormalParameterSolveSettingsData]):
    """Solve settings for a chief ray normal solve."""

    data_class_type = ChiefRayNormalParameterSolveSettingsData


@dataclass(frozen=True)
class AplanaticParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for an aplanatic solve."""

    _solve_type = ParameterSolveType.Aplanatic


class AplanaticParameterSolveSettings(BaseParameterSolveSettings[AplanaticParameterSolveSettingsData]):
    """Solve settings for an aplanatic solve."""

    data_class_type = AplanaticParameterSolveSettingsData


@dataclass(init=False, frozen=True)
class ElementPowerParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for element power solve settings."""

    _solve_type = ParameterSolveType.ElementPower

    power: RealQuantityTy
    """The target value for the element power solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "power": "Element Power",
    }

    def __init__(self, power: ConvertableToRealScalarQuantityTy):
        """Initialize the frozen solve settings for an element power solve.

        Parameters
        ----------
        power : :class:`pint.Quantity` | float | int | str
            The desired element power.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the optical system associated with this parameter.
        """
        object.__setattr__(self, "power", to_quantity(power, get_lens_units() ** -1))


class ElementPowerSolveParameter(_SolverParameterMixin, QuantityParameter):
    """A parameter representing the target value for an element power solve."""

    _name = "Element Power Target"

    _static_cell_proxy_attr = "Power"

    def __init__(self, *args, **kwargs):
        """Construct from the underlying editor cell object."""
        super().__init__(get_lens_units(get_owning_opsys(self)) ** -1, *args, **kwargs)


class ElementPowerParameterSolveSettings(BaseParameterSolveSettings[ElementPowerParameterSolveSettingsData]):
    """Element power parameter solve settings."""

    data_class_type = ElementPowerParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "power": _ParameterInfo(ElementPowerSolveParameter),
    }

    @property
    def power(self) -> ElementPowerSolveParameter:
        """The element power target parameter."""
        return self._power

    @power.setter
    def power(self, value: ConvertableToRealScalarQuantityTy):
        """Set the element power target value."""
        self._power.value = value


@dataclass(frozen=True)
class ConcentricSurfaceParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a concentric surface solve."""

    _solve_type = ParameterSolveType.ConcentricSurface

    surf: "Surface"
    """The surface about which the concentric surface solve is applied."""


class ConcentricSurfaceParameterSolveSettings(BaseParameterSolveSettings[ConcentricSurfaceParameterSolveSettingsData]):
    """Solve settings for a concentric surface solve."""

    data_class_type = ConcentricSurfaceParameterSolveSettingsData

    @property
    def surf(self) -> "Surface":
        """The surface about which the concentric surface solve is applied."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.AboutSurface)
        if surf_num < 0 or surf_num >= len(opsys):
            surf_num = 1  # default to the first surface if the current number is out of bounds
        return opsys[surf_num]

    @surf.setter
    def surf(self, value: Union["Surface", str, int]):
        """Set the surface about which the concentric surface solve is applied."""
        from ....surfaces.surface import Surface

        opsys = get_owning_opsys(self).infer_as("seq")

        if isinstance(value, Surface):
            surf = value
        elif isinstance(value, (str, int)):
            surf = opsys[value]
        else:
            raise TypeError(
                "Expected a surface, surface name, or surface index for concentric surface "
                f"solve 'surf' parameter, got '{value}' of type '{type(value)}'."
            )

        SolveData = self.TheSolveData
        SolveData.AboutSurface = surf.number
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(
                    logger,
                    "Set concentric surface reference, on '%s', to: %s",
                    self.name,
                    surf.description,
                )
            else:
                raise RuntimeError(
                    f"Failed to set concentric surface reference on parameter solve '{self.owner.name}' "
                    f"to surface '{surf.description}'."
                )


@dataclass(frozen=True)
class ConcentricRadiusParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a concentric radius solve."""

    _solve_type = ParameterSolveType.ConcentricRadius

    surf: "Surface"
    """The surface about which the concentric radius solve is applied."""


class ConcentricRadiusParameterSolveSettings(BaseParameterSolveSettings[ConcentricRadiusParameterSolveSettingsData]):
    """Solve settings for a concentric radius solve."""

    data_class_type = ConcentricRadiusParameterSolveSettingsData

    @property
    def surf(self) -> "Surface":
        """The surface about which the concentric radius solve is applied."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.WithSurface)
        if surf_num < 0 or surf_num >= len(opsys):
            surf_num = 1  # default to the first surface if the current number is out of bounds
        return opsys[surf_num]

    @surf.setter
    def surf(self, value: Union["Surface", str, int]):
        """Set the surface about which the concentric radius solve is applied."""
        from ....surfaces.surface import Surface

        opsys = get_owning_opsys(self).infer_as("seq")

        if isinstance(value, Surface):
            surf = value
        elif isinstance(value, (str, int)):
            surf = opsys[value]
        else:
            raise TypeError(
                "Expected a surface, surface name, or surface index for concentric radius "
                f"solve 'surf' parameter, got '{value}' of type '{type(value)}'."
            )

        SolveData = self.TheSolveData
        SolveData.WithSurface = surf.number
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(
                    logger,
                    "Set concentric radius surface reference, on '%s', to: %s",
                    self.name,
                    surf.description,
                )
            else:
                raise RuntimeError(
                    f"Failed to set concentric radius surface reference on parameter solve '{self.owner.name}' "
                    f"to surface '{surf.description}'."
                )


@dataclass(init=False, frozen=True)
class FNumberParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen data class for F-number solve settings."""

    _solve_type = ParameterSolveType.FNumber

    f_number: float
    """The target F-number for the F-number solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "f_number": "F/#",
    }

    def __init__(self, f_number: float):
        """Initialize the frozen solve settings for an F-number solve.

        Parameters
        ----------
        f_number : float
            The desired f/#.
        """
        object.__setattr__(self, "f_number", float(f_number))


class FNumberSolveParameter(_SolverParameterMixin, DimensionlessFloatParameter):
    """A parameter representing the target value for an F-number solve."""

    _name = "F/# Target"

    _static_cell_proxy_attr = "FNumber"


class FNumberParameterSolveSettings(BaseParameterSolveSettings[FNumberParameterSolveSettingsData]):
    """F-number parameter solve settings."""

    data_class_type = FNumberParameterSolveSettingsData

    _param_metadata = {
        **BaseParameterSolveSettings._param_metadata,
        "f_number": _ParameterInfo(FNumberSolveParameter),
    }

    @property
    def f_number(self) -> FNumberSolveParameter:
        """The F-number target parameter."""
        return self._f_number

    @f_number.setter
    def f_number(self, value: float):
        """Set the F-number target value."""
        self._f_number.value = value
