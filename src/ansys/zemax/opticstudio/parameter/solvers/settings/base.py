# pyright: reportAttributeAccessIssue=false

"""Base parameter solver settings."""

from dataclasses import dataclass, fields
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generator, Literal, overload

from ...._typing import TypeVar
from ....env import logdetail
from ....model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
from ....utilities.misc import classproperty
from ....utilities.net import get_zosapi_symbol
from ....utilities.refs import get_owning_opsys
from ....utilities.strings import quoted, suggest_matches
from ...base import Parameter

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
        SolveData = self.owner.TheSolveData
        setattr(SolveData, self._static_cell_proxy_attr, value)  # pyright: ignore[reportArgumentType]
        if not self.owner._set_solve_data(SolveData):
            raise RuntimeError(
                f"Failed to set '{self.name}' to {value}. The underlying SetSolveData call did not succeed."
            )


@dataclass(frozen=True)
class BaseParameterSolveSettingsData(OpticalModelDependentData):
    """Data class representing the frozen solve settings for a parameter solve operation."""

    _solve_type: ClassVar[str] = "None"

    @property
    def description(self) -> str:
        """A brief description of these solve settings data."""
        return f"Solve settings for solve type '{self._solve_type}'"


T_SolveSettingsData = TypeVar("T_SolveSettingsData", bound=BaseParameterSolveSettingsData)


class BaseParameterSolveSettings(OpticalModelDependentBase[T_SolveSettingsData, Parameter]):
    """Base parameter solve settings."""

    data_class_type = BaseParameterSolveSettingsData

    def __init__(self, owner, NewSolveData=None):
        """Construct from the owning parameter, and possible new solve data for a pending solve."""
        super().__init__(owner)
        self.__new_solve_data = NewSolveData
        self.__is_new_solve_data = NewSolveData is not None

    @classproperty
    def has_settings(cls) -> bool:
        """Whether the solve settings class has any specific settings."""
        return len(fields(cls.data_class_type)) > 0

    @classproperty
    def solve_type(cls) -> str:
        """Solve type associated with these solve settings."""
        return cls.data_class_type._solve_type

    def __bool__(self) -> bool:
        """Whether these solve settings represent an actual solve setting, or the absence of one."""
        return str(self.TheSolveData.Type).casefold() not in ("none", "fixed", "variable", "automatic")

    @property
    def is_fixed(self) -> bool:
        """Whether these solve settings represent a fixed solve."""
        return str(self.TheSolveData.Type).casefold() == "fixed"

    @property
    def is_variable(self) -> bool:
        """Whether these solve settings represent a variable solve."""
        return str(self.TheSolveData.Type).casefold() == "variable"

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
    def infer_as(self, stype: Literal["fixed"]) -> "FixedParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["variable"]) -> "VariableParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["surface pickup"]) -> "SurfacePickupParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["object pickup"]) -> "NscObjectPickupParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["zplmacro", "zpl", "macro"]) -> "ZPLMacroParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["marginal ray angle"]) -> "MarginalRayAngleParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["chief ray angle"]) -> "ChiefRayAngleParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["marginal ray normal"]) -> "MarginalRayNormalParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["chief ray normal"]) -> "ChiefRayNormalParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["aplanatic"]) -> "AplanaticParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["element power"]) -> "ElementPowerParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["concentric radius"]) -> "ConcentricRadiusParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["concentric surface"]) -> "ConcentricSurfaceParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["f-number", "f/#"]) -> "FNumberParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["marginal ray height"]) -> "MarginalRayHeightParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["chief ray height"]) -> "ChiefRayHeightParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["edge thickness"]) -> "EdgeThicknessParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["center of curvature"]) -> "CenterOfCurvatureParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["pupil position"]) -> "PupilPositionParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["position"]) -> "PositionParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["opd", "optical path difference"]) -> "OPDParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["compensator"]) -> "CompensatorParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["automatic"]) -> "AutomaticSDIASolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["maximum"]) -> "MaximumSDIASolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["material model"]) -> "MaterialModelParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["material offset"]) -> "MaterialOffsetParameterSolveSettings": ...
    @overload
    def infer_as(self, stype: Literal["material substitute"]) -> "MaterialSubstituteParameterSolveSettings": ...
    # fmt: on

    def infer_as(self, stype: str):  # pyright: ignore[reportInconsistentOverload]
        """Infer these settings as a more specific solve settings class for the given solve type string.

        This does not change the underlying solver type or class of this settings object, it only returns
        the solver settings object itself with no modifications or any other operations. It primarily exists
        as a convenience method for type hinting purposes.
        """
        return self


@dataclass(frozen=True)
class FixedParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a fixed solve."""

    _solve_type = "Fixed"


class FixedParameterSolveSettings(BaseParameterSolveSettings[FixedParameterSolveSettingsData]):
    """Solve settings for a fixed solve."""

    data_class_type = FixedParameterSolveSettingsData


@dataclass(frozen=True)
class VariableParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a variable solve."""

    _solve_type = "Variable"


class VariableParameterSolveSettings(BaseParameterSolveSettings[VariableParameterSolveSettingsData]):
    """Solve settings for a variable solve."""

    data_class_type = VariableParameterSolveSettingsData


@dataclass(init=False, frozen=True)
class SurfacePickupParameterSolveSettingsData(BaseParameterSolveSettingsData):
    """Frozen solve settings for a surface pickup solve."""

    _solve_type = "SurfacePickup"

    pickup_param: Parameter
    scale_factor: float | None = None
    offset: float | None = None

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "pickup_param": "From Parameter",
    }

    def __init__(self, pickup_param: Parameter, scale_factor: float | None = None, offset: float | None = None):
        """Construct the frozen solve settings for a surface pickup solve."""
        object.__setattr__(self, "pickup_param", pickup_param)
        object.__setattr__(self, "scale_factor", float(scale_factor) if scale_factor is not None else None)
        object.__setattr__(self, "offset", float(offset) if offset is not None else None)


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
            return opsys.front_surface.radius

        surf = opsys[surf_num]
        col_num = int(self.TheSolveData.Column)
        if col_num == 1:  # Comment column, not a parameter
            raise NotImplementedError(
                "The currently set pickup parameter column corresponds to the Comment "
                "column, which is not currently a valid parameter in PyZemax."
            )
        # TODO (sjr) This may be a bit unstable for certain surface types, probably need some
        #            more robust way to map SurfaceColumn values to Parameters.
        if col_num >= 2:
            col_num -= 1  # adjust for extra curvature parameter in PyZemax, not present in SurfaceColumn enum
        return surf.get_params()[col_num - 1]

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
        value_param_idx = value.owner.get_params().index(value)
        if vnumber == self_number:
            if value_param_idx > self.owner.owner.get_params().index(self.owner):
                raise ValueError(
                    f"Parameter '{value.name}' is on a later column of the same surface than the current parameter."
                )

        SolveData = self.TheSolveData
        SolveData.Surface = vnumber
        if value._name in ("Radius", "Curvature"):
            col_num = 2
        else:
            col_num = value_param_idx + 1  # adjust for extra curvature parameter in PyZemax

        SolveData.Column = get_zosapi_symbol(f"Editors.LDE.SurfaceColumn")(col_num)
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
    def offset(self) -> float:
        """The offset for this surface pickup solve."""
        return float(self.TheSolveData.Offset)

    @offset.setter
    def offset(self, value: float):
        if not self.supports_offset:
            raise ValueError("This surface pickup solve does not support an offset.")
        SolveData = self.TheSolveData
        SolveData.Offset = float(value)
        if not self.is_new:
            if self._set_solve_data(SolveData):
                logdetail(logger, "Set surface pickup offset, on '%s', to: %s", self.name, value)
            else:
                raise RuntimeError(
                    f"Failed to set surface pickup offset on parameter solve '{self.name}' to '{value}'."
                )


class NscObjectPickupParameterSolveSettings(BaseParameterSolveSettings[SurfacePickupParameterSolveSettingsData]):
    """Solve settings for a NSC object pickup solve."""

    data_class_type = SurfacePickupParameterSolveSettingsData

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
        obj = opsys[int(self.TheSolveData.Object)]
        # TODO (sjr) This may be a bit unstable for certain surface types, probably need some
        #            more robust way to map SurfaceColumn values to Parameters.
        offset = -4  # Comment, Ref, InsideOf are not Parameters; and ObjectColumn enum starts at 1, not 0
        return obj.get_params()[int(self.TheSolveData.Column) + offset]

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
        value_param_idx = value.owner.get_params().index(value)
        if vnumber == self_number:
            if value_param_idx > self.owner.owner.get_params().index(self.owner):
                raise ValueError(
                    f"Parameter '{value.name}' is on a later column of the same object than the current parameter."
                )

        SolveData = self.TheSolveData
        SolveData.Surface = vnumber
        col_num = value_param_idx + 4
        SolveData.Column = get_zosapi_symbol(f"Editors.NCE.ObjectColumn")(col_num)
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
    def offset(self) -> float:
        """The offset for this NSC object pickup solve."""
        return float(self.TheSolveData.Offset)

    @offset.setter
    def offset(self, value: float):
        if not self.supports_offset:
            raise ValueError("This NSC object pickup solve does not support an offset.")
        SolveData = self.TheSolveData
        SolveData.Offset = float(value)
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

    _solve_type = "ZPLMacro"

    filepath: Path

    _name_formatter = {
        **BaseParameterSolveSettingsData._name_formatter,
        "filepath": "ZPL Macro File",
    }

    _value_formatter = {
        **BaseParameterSolveSettingsData._value_formatter,
        "filepath": quoted,
    }

    def __init__(self, filepath: Path | str):
        """Construct the frozen solve settings for a ZPL macro solve."""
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
        """Get a generator of available ZPL macro file names for this parameter's owning model."""
        for filepath in self.get_available_filepaths():
            yield filepath.name

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get a generator of available ZPL macro file paths for this parameter's owning model."""
        for directory in self.__get_macro_directories():
            for file in directory.glob("*.zpl"):
                yield file
