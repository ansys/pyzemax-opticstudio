# pyright: reportAttributeAccessIssue=false

"""Semi-diameter parameter solver settings."""

from dataclasses import dataclass

from ....enums.parameters import ParameterSolveType
from .base import (
    BaseParameterSolveSettings,
    BaseParameterSolveSettingsData,
)


@dataclass(frozen=True)
class AutomaticSDIASolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for automatic SDIA solve settings."""

    _solve_type = ParameterSolveType.Automatic


class AutomaticSDIASolveSettings(BaseParameterSolveSettings[AutomaticSDIASolveSettingsData]):
    """Settings for automatically solving for a surface's semi-diameter."""

    data_class_type = AutomaticSDIASolveSettingsData


@dataclass(frozen=True)
class MaximumSDIASolveSettingsData(BaseParameterSolveSettingsData):
    """Data class for maximum SDIA solve settings."""

    _solve_type = ParameterSolveType.Maximum


class MaximumSDIASolveSettings(BaseParameterSolveSettings[MaximumSDIASolveSettingsData]):
    """Settings for solving for a surface's semi-diameter by maximizing it."""

    data_class_type = MaximumSDIASolveSettingsData
