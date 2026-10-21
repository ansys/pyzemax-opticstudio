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

"""Base parameter solver settings."""

from dataclasses import dataclass, fields
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generator, Literal, overload

from .... import Unit
from ...._typing import TypeVar
from ....enums.parameters import ParameterSolveType
from ....env import logdetail
from ....model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
from ....utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy, RealValueOrQuantityTy
from ....utilities.misc import classproperty
from ....utilities.net import get_zosapi_symbol
from ....utilities.refs import get_owning_opsys
from ....utilities.strings import quoted, suggest_matches
from ....utilities.units import to_quantity
from ...base import NumericParameter, Parameter

if TYPE_CHECKING:
    from .curvature import (
        AplanaticParameterSolveSettings,
        ChiefRayAngleParameterSolveSettings,
        ChiefRayNormalParameterSolveSettings,
        ConcentricRadiusParameterSolveSettings,
        ConcentricSurfaceParameterSolveSettings,
        ElementPowerParameterSolveSettings,
        FNumberParameterSolveSettings,
        MarginalRayAngleParameterSolveSettings,
        MarginalRayNormalParameterSolveSettings,
    )
    from .material import (
        MaterialModelParameterSolveSettings,
        MaterialOffsetParameterSolveSettings,
        MaterialSubstituteParameterSolveSettings,
    )
    from .sdia import (
        AutomaticSDIASolveSettings,
        MaximumSDIASolveSettings,
    )
    from .thickness import (
        CenterOfCurvatureParameterSolveSettings,
        ChiefRayHeightParameterSolveSettings,
        CompensatorParameterSolveSettings,
        EdgeThicknessParameterSolveSettings,
        MarginalRayHeightParameterSolveSettings,
        OPDParameterSolveSettings,
        PositionParameterSolveSettings,
        PupilPositionParameterSolveSettings,
    )

logger = logging.getLogger(__name__)


class _SolverParameterMixin:
    """Mixin providing shared solver parameter behaviour.

    This mixin supplies the ``_static_cell_proxy_setter`` implementation
    and a cooperative ``__init__`` that sets a default *cell* keyword
    argument.  It is designed to be combined with a concrete parameter
    base class (e.g. ``QuantityParameter``, ``DimensionlessFloatParameter``)
    via multiple inheritance::

        class MyParam(_SolverParameterMixin, QuantityParameter):
            ...

    Place the mixin **first** in the MRO so that its ``__init__`` can
    inject the ``cell`` kwarg before the parameter base's ``__init__``
    runs via ``super()``.
    """

    _static_cell_proxy_name = "owner.TheSolveData"

    # Subclasses should set this to the cell tag that matches the
    # parameter type (e.g. "<Double>", "<Integer>").
    _cell_type_tag: ClassVar[str] = "<Double>"

    def __init__(self, *args, **kwargs):
        """Initialize the solver parameter."""
        kwargs["cell"] = self._cell_type_tag
        super().__init__(*args, **kwargs)

    def _static_cell_proxy_setter(self, value):
        SolveData = self.owner.TheSolveData  # type: ignore
        setattr(SolveData, self._static_cell_proxy_attr, value)  # type: ignore
        if not self.owner._set_solve_data(SolveData):  # type: ignore
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying "  # type: ignore
                "SetSolveData call did not succeed."
            )


@dataclass(frozen=True)
class BaseParameterSolveSettingsData(OpticalModelDependentData):
    """Data class representing the frozen solve settings for a parameter solve operation."""

    _solve_type: ClassVar[ParameterSolveType] = ParameterSolveType.NoSolve

    @classproperty
    def solve_type(cls) -> ParameterSolveType:
        """Get the solve type associated with these solve settings."""
        return cls._solve_type

    @property
    def description(self) -> str:
        """A brief description of these solve settings data."""
        return f"Solve settings for solve type '{self._solve_type.name}'"


T_SolveSettingsData = TypeVar("T_SolveSettingsData", bound=BaseParameterSolveSettingsData)


class BaseParameterSolveSettings(OpticalModelDependentBase[T_SolveSettingsData, Parameter]):
    """Base parameter solve settings."""

    data_class_type = BaseParameterSolveSettingsData

    def __init__(self, owner, NewSolveData=None):
        """Initialize from the owning parameter, and possible new solve data for a pending solve."""
        super().__init__(owner)
        self.__new_solve_data = NewSolveData
        self.__is_new_solve_data = NewSolveData is not None

    @classproperty
    def has_settings(cls) -> bool:
        """Whether the solve settings class has any specific settings."""
        return len(fields(cls.data_class_type)) > 0

    @classproperty
    def solve_type(cls) -> ParameterSolveType:
        """Solve type associated with these solve settings."""
        return cls.data_class_type.solve_type  # pyright: ignore[reportAttributeAccessIssue]

    def __bool__(self) -> bool:
        """Whether these solve settings represent an actual solve setting, or the absence of one."""
        return self.solve_type not in (
            ParameterSolveType.NoSolve,
            ParameterSolveType.Fixed,
            ParameterSolveType.Variable,
            ParameterSolveType.Automatic,
        )

    @property
    def is_fixed(self) -> bool:
        """Whether these solve settings represent a fixed solve."""
        return self.solve_type == ParameterSolveType.Fixed

    @property
    def is_variable(self) -> bool:
        """Whether these solve settings represent a variable solve."""
        return self.solve_type == ParameterSolveType.Variable

    @property
    def is_new(self) -> bool:
        """Whether these solve settings are for a new solve, or represent the current solve settings."""
        return self.__is_new_solve_data

    @property
    def is_valid(self) -> bool:
        """Whether these solve settings are valid."""
        return bool(self.TheSolveData.IsValid)

    @property
    def TheSolveData(self):
        """The underlying ZOS-API solve settings data object."""
        return (self.__new_solve_data or self.owner.TheCell.GetSolveData()).__implementation__

    def _set_solve_data(self, solve_data) -> bool:
        return self.owner.TheCell.SetSolveData(solve_data) == get_zosapi_symbol("Editors.SolveStatus.Success")

    # fmt: off
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Fixed, "Fixed"]) -> "FixedParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Variable, "Variable"]) -> "VariableParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.SurfacePickup, "SurfacePickup"]) -> "SurfacePickupParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ObjectPickup, "ObjectPickup"]) -> "NscObjectPickupParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ZPLMacro, "ZPLMacro"]) -> "ZPLMacroParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MarginalRayAngle, "MarginalRayAngle"]) -> "MarginalRayAngleParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ChiefRayAngle, "ChiefRayAngle"]) -> "ChiefRayAngleParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MarginalRayNormal, "MarginalRayNormal"]) -> "MarginalRayNormalParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ChiefRayNormal, "ChiefRayNormal"]) -> "ChiefRayNormalParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Aplanatic, "Aplanatic"]) -> "AplanaticParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ElementPower, "ElementPower"]) -> "ElementPowerParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ConcentricRadius, "ConcentricRadius"]) -> "ConcentricRadiusParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ConcentricSurface, "ConcentricSurface"]) -> "ConcentricSurfaceParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.FNumber, "F/#", "f/#", "FNumber"]) -> "FNumberParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MarginalRayHeight, "MarginalRayHeight"]) -> "MarginalRayHeightParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.ChiefRayHeight, "ChiefRayHeight"]) -> "ChiefRayHeightParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.EdgeThickness, "EdgeThickness"]) -> "EdgeThicknessParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.CenterOfCurvature, "CenterOfCurvature"]) -> "CenterOfCurvatureParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.PupilPosition, "PupilPosition"]) -> "PupilPositionParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Position, "Position"]) -> "PositionParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.OpticalPathDifference, "OPD", "OpticalPathDifference"]) -> "OPDParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Compensator, "Compensator"]) -> "CompensatorParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Automatic, "Automatic"]) -> "AutomaticSDIASolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.Maximum, "Maximum"]) -> "MaximumSDIASolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MaterialModel, "MaterialModel"]) -> "MaterialModelParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MaterialOffset, "MaterialOffset"]) -> "MaterialOffsetParameterSolveSettings": ... # noqa: E501
    @overload
    def infer_as(self, stype: Literal[ParameterSolveType.MaterialSubstitute, "MaterialSubstitute"]) -> "MaterialSubstituteParameterSolveSettings": ... # noqa: E501
    # fmt: on

    def infer_as(self, stype: ParameterSolveType | str):  # pyright: ignore[reportInconsistentOverload]
        """Infer these settings as a more specific solve settings class for the given solve type string.

        This does not change the underlying solver type or class of this settings object, it only returns
        the solver settings object itself with no modifications or any other operations. It primarily exists
        as a convenience method for type hinting purposes.
        """
        return self


@dataclass(frozen=True)
class FixedParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a fixed solve."""

    _solve_type = ParameterSolveType.Fixed


class FixedParameterSolveSettings(BaseParameterSolveSettings[FixedParameterSolveSettingsData]):
    """Solve settings for a fixed solve."""

    data_class_type = FixedParameterSolveSettingsData


@dataclass(frozen=True)
class VariableParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a variable solve."""

    _solve_type = ParameterSolveType.Variable


class VariableParameterSolveSettings(BaseParameterSolveSettings[VariableParameterSolveSettingsData]):
    """Solve settings for a variable solve."""

    data_class_type = VariableParameterSolveSettingsData


@dataclass(init=False, frozen=True)
class SurfacePickupParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a surface pickup solve."""

    _solve_type = ParameterSolveType.SurfacePickup

    pickup_param: Parameter
    """The parameter from which to pick up the value for this surface pickup solve."""
    scale_factor: float | None = None
    """The scale factor to apply to the picked-up value for this surface pickup solve."""
    offset: RealValueOrQuantityTy | None = None
    """The offset to apply to the picked-up value for this surface pickup solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "pickup_param": "From Parameter",
    }

    def __init__(
        self,
        pickup_param: Parameter,
        scale_factor: float | None = None,
        offset: RealValueOrQuantityTy | None = None,
    ):
        """Initialize the frozen solve settings for a surface pickup solve.

        Parameters
        ----------
        pickup_param : :class:`.Parameter`
            The parameter from which to pick up the value for this surface pickup solve.

        scale_factor : float | None
            The scale factor to apply to the picked-up value for this surface pickup solve.

            Default: None

        offset : :class:`pint.Quantity` | float | int | None
            The offset to apply to the picked-up value for this surface pickup solve.

            Default: None
        """
        object.__setattr__(self, "pickup_param", pickup_param)
        object.__setattr__(self, "scale_factor", float(scale_factor) if scale_factor is not None else None)
        object.__setattr__(self, "offset", offset)


class SurfacePickupParameterSolveSettings(BaseParameterSolveSettings[SurfacePickupParameterSolveSettingsData]):
    """Solve settings for a surface pickup solve."""

    data_class_type = SurfacePickupParameterSolveSettingsData

    @property
    def supports_scale(self) -> bool:
        """Whether this surface pickup solve supports a scale factor."""
        return bool(self.TheSolveData.SupportsScale)

    @property
    def supports_offset(self) -> bool:
        """Whether this surface pickup solve supports an offset."""
        return bool(self.TheSolveData.SupportsOffset)

    @property
    def pickup_param(self) -> Parameter:
        """The parameter from which to pick up the value for this surface pickup solve."""
        opsys = get_owning_opsys(self).infer_as("seq")
        surf_num = int(self.TheSolveData.Surface)
        if surf_num < 0 or surf_num >= len(opsys):
            return opsys.front_surface.get_params()[0]  # default to first parameter of front surface
        surf = opsys[surf_num]
        return next(p for p in surf.iter_params() if p.editor_column_number == int(self.TheSolveData.Column))

    @pickup_param.setter
    def pickup_param(self, value: Parameter):
        vnumber = getattr(value.owner, "number", None)
        if vnumber is None:
            raise ValueError(
                f"Parameter '{value.name}' does not have an associated surface number, and cannot "
                "be used for this surface pickup solve."
            )
        self_number = getattr(self.owner.owner, "number", None)
        assert self_number is not None

        if vnumber > self_number:
            raise ValueError(f"Parameter '{value.name}' is on a later surface than the current surface.")
        value_col_idx = value.editor_column_number
        assert value_col_idx is not None
        if vnumber == self_number:
            self_col_idx = self.owner.editor_column_number
            assert self_col_idx is not None
            if value_col_idx > self_col_idx:
                raise ValueError(
                    f"Parameter '{value.name}' is on a later column of the same surface than the current parameter."
                )

        if (value.is_numeric and not self.owner.is_numeric) or (not value.is_numeric and self.owner.is_numeric):
            raise ValueError("Pickup parameters must be of the same data type as the current parameter.")

        SolveData = self.TheSolveData
        SolveData.Surface = vnumber
        SolveData.Column = get_zosapi_symbol(f"Editors.LDE.SurfaceColumn")(value_col_idx)
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set surface pickup parameter, on '%s', to: %s", self.name, quoted(value.name))
            else:
                raise RuntimeError(
                    f"Failed to set surface pickup parameter on parameter solve '{self.name}' to '{value.name}'."
                )

    @property
    def scale_factor(self) -> float:
        """The scale factor for this surface pickup solve."""
        return float(self.TheSolveData.ScaleFactor)

    @scale_factor.setter
    def scale_factor(self, value: float):
        if not self.supports_scale:
            raise ValueError("This surface pickup solve does not support a scale factor.")
        SolveData = self.TheSolveData
        SolveData.ScaleFactor = float(value)
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set surface pickup scale factor, on '%s', to: %s", self.name, value)
            else:
                raise RuntimeError(
                    f"Failed to set surface pickup scale factor on parameter solve '{self.name}' to '{value}'."
                )

    @property
    def offset(self) -> RealQuantityTy:
        """The offset for this surface pickup solve."""
        pp = self.pickup_param
        units = pp._get_units() if isinstance(pp, NumericParameter) else Unit("")
        return to_quantity(float(self.TheSolveData.Offset), units=units)

    @offset.setter
    def offset(self, value: ConvertableToRealScalarQuantityTy):
        if not self.supports_offset:
            raise ValueError("This surface pickup solve does not support an offset.")
        SolveData = self.TheSolveData
        pp = self.pickup_param
        units = pp._get_units() if isinstance(pp, NumericParameter) else Unit("")
        SolveData.Offset = to_quantity(value, units=units).m
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set surface pickup offset, on '%s', to: %s", self.name, value)
            else:
                raise RuntimeError(
                    f"Failed to set surface pickup offset on parameter solve '{self.name}' to '{value}'."
                )


@dataclass(init=False, frozen=True)
class NscObjectPickupParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a NSC object pickup solve."""

    _solve_type = ParameterSolveType.ObjectPickup

    pickup_param: Parameter
    """The parameter from which to pick up the value for this NSC object pickup solve."""
    scale_factor: float | None = None
    """The scale factor to apply to the picked-up value for this NSC object pickup solve."""
    offset: RealValueOrQuantityTy | None = None
    """The offset to apply to the picked-up value for this NSC object pickup solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "pickup_param": "From Parameter",
    }

    def __init__(
        self,
        pickup_param: Parameter,
        scale_factor: float | None = None,
        offset: RealValueOrQuantityTy | None = None,
    ):
        """Initialize the frozen solve settings for an NSC object pickup solve.

        Parameters
        ----------
        pickup_param : :class:`.Parameter`
            The parameter from which to pick up the value for this NSC object pickup solve.

        scale_factor : float | None
            The scale factor to apply to the picked-up value for this NSC object pickup solve.

            Default: None.

        offset : :class:`pint.Quantity` | float | int | None
            The offset to apply to the picked-up value for this NSC object pickup solve.
            Default: None.
        """
        object.__setattr__(self, "pickup_param", pickup_param)
        object.__setattr__(self, "scale_factor", float(scale_factor) if scale_factor is not None else None)
        object.__setattr__(self, "offset", offset)


class NscObjectPickupParameterSolveSettings(BaseParameterSolveSettings[NscObjectPickupParameterSolveSettingsData]):
    """Solve settings for a NSC object pickup solve."""

    data_class_type = NscObjectPickupParameterSolveSettingsData

    @property
    def supports_scale(self) -> bool:
        """Whether this NSC object pickup solve supports a scale factor."""
        return bool(self.TheSolveData.SupportsScale)

    @property
    def supports_offset(self) -> bool:
        """Whether this NSC object pickup solve supports an offset."""
        return bool(self.TheSolveData.SupportsOffset)

    @property
    def pickup_param(self) -> Parameter:
        """The parameter from which to pick up the value for this NSC object pickup solve."""
        opsys = get_owning_opsys(self).infer_as("nsc")
        obj_num = int(self.TheSolveData.Object)
        if obj_num < 1 or obj_num > len(opsys):
            return opsys[1].get_params()[0]  # default to first parameter of first object
        obj = opsys[int(self.TheSolveData.Object)]
        return next(p for p in obj.iter_params() if p.editor_column_number == int(self.TheSolveData.Column))

    @pickup_param.setter
    def pickup_param(self, value: Parameter):
        vnumber = getattr(value.owner, "number", None)
        if vnumber is None:
            raise ValueError(
                f"Parameter '{value.name}' does not have an associated object number, and cannot "
                "be used for this NSC object pickup solve."
            )
        self_number = getattr(self.owner.owner, "number", None)
        assert self_number is not None

        if vnumber > self_number:
            raise ValueError(f"Parameter '{value.name}' is on a later object than the current object.")
        value_col_idx = value.editor_column_number
        assert value_col_idx is not None
        if vnumber == self_number:
            self_col_idx = self.owner.editor_column_number
            assert self_col_idx is not None
            if value_col_idx > self_col_idx:
                raise ValueError(
                    f"Parameter '{value.name}' is on a later column of the same object than the current parameter."
                )

        if (value.is_numeric and not self.owner.is_numeric) or (not value.is_numeric and self.owner.is_numeric):
            raise ValueError("Pickup parameters must be of the same data type as the current parameter.")

        SolveData = self.TheSolveData
        SolveData.Object = vnumber
        SolveData.Column = get_zosapi_symbol(f"Editors.NCE.ObjectColumn")(value_col_idx)
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set NSC object pickup parameter, on '%s', to: %s", self.name, quoted(value.name))
            else:
                raise RuntimeError(
                    f"Failed to set NSC object pickup parameter on parameter solve '{self.name}' to '{value.name}'."
                )

    @property
    def scale_factor(self) -> float:
        """The scale factor for this NSC object pickup solve."""
        return float(self.TheSolveData.ScaleFactor)

    @scale_factor.setter
    def scale_factor(self, value: float):
        if not self.supports_scale:
            raise ValueError("This NSC object pickup solve does not support a scale factor.")
        SolveData = self.TheSolveData
        SolveData.ScaleFactor = float(value)
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set NSC object pickup scale factor, on '%s', to: %s", self.name, value)
            else:
                raise RuntimeError(
                    f"Failed to set NSC object pickup scale factor on parameter solve '{self.name}' to '{value}'."
                )

    @property
    def offset(self) -> RealQuantityTy:
        """The offset for this NSC object pickup solve."""
        pp = self.pickup_param
        units = pp._get_units() if isinstance(pp, NumericParameter) else Unit("")
        return to_quantity(float(self.TheSolveData.Offset), units=units)

    @offset.setter
    def offset(self, value: ConvertableToRealScalarQuantityTy):
        if not self.supports_offset:
            raise ValueError("This NSC object pickup solve does not support an offset.")
        SolveData = self.TheSolveData
        pp = self.pickup_param
        units = pp._get_units() if isinstance(pp, NumericParameter) else Unit("")
        SolveData.Offset = to_quantity(value, units=units).m
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set NSC object pickup offset, on '%s', to: %s", self.name, value)
            else:
                raise RuntimeError(
                    f"Failed to set NSC object pickup offset on parameter solve '{self.name}' to '{value}'."
                )


@dataclass(init=False, frozen=True)
class ZPLMacroParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a ZPL macro solve."""

    _solve_type = ParameterSolveType.ZPLMacro

    filepath: Path
    """The file path to the ZPL macro for this solve."""

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "filepath": "ZPL Macro File",
    }

    _value_formatter = {
        **BaseParameterSolveSettingsData._value_formatter,
        "filepath": quoted,
    }

    def __init__(self, filepath: Path | str):
        """Initialize the frozen solve settings for a ZPL macro solve.

        Parameters
        ----------
        filepath : pathlib.Path | str
            The file path to the ZPL macro for this solve.
        """
        object.__setattr__(self, "filepath", Path(filepath))


class ZPLMacroParameterSolveSettings(BaseParameterSolveSettings[ZPLMacroParameterSolveSettingsData]):
    """Solve settings for a ZPL macro solve."""

    data_class_type = ZPLMacroParameterSolveSettingsData

    def __get_macro_directories(self) -> list[Path]:
        from ....launcher import get_zos

        directories: list[Path] = []
        if proj_dir := get_owning_opsys(self).project_directory:
            directories.append(proj_dir / "Macros")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Macros")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"ZPL macro file '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable ZPL macro files are:" + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        SolveData = self.TheSolveData
        SolveData.Macro = value
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set ZPL macro file, on '%s', to: %s", self.name, quoted(self.filepath))
            else:
                raise RuntimeError(f"Failed to set ZPL macro file on parameter solve '{self.name}' to '{value}'.")

    @property
    def filename(self) -> str:
        """The name of the ZPL macro file currently set for this parameter solve."""
        return str(self.TheSolveData.Macro)

    @filename.setter
    def filename(self, value: str):
        self.__set_filename(value)

    @property
    def filepath(self) -> Path:
        """The path of the ZPL macro file currently set for this parameter solve."""
        name = self.filename
        poss_paths = [d / name for d in self.__get_macro_directories()]
        return poss_paths[0] if poss_paths else Path(name)

    @filepath.setter
    def filepath(self, value: Path):
        self.__set_filename(Path(value).name)

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get a generator of available ZPL macro file names for this parameter's owning model.

        Yields
        ------
        str
            The name of an available ZPL macro file.
        """
        for filepath in self.get_available_filepaths():
            yield filepath.name

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get a generator of available ZPL macro file paths for this parameter's owning model.

        Yields
        ------
        pathlib.Path
            The path to an available ZPL macro file.
        """
        for directory in self.__get_macro_directories():
            for file in directory.glob("*.zpl"):
                yield file
