"""Base parameter solver settings."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generator, Literal, overload

from ...._typing import TypeVar
from ....env import logdetail
from ....model_dep_base import OpticalModelDependentBase, OpticalModelDependentData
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

logger = logging.getLogger(__name__)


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

    def __bool__(self) -> bool:
        """Whether these solve settings represent an actual solve setting, or the absence of one."""
        return str(self.TheSolveData.Type).casefold() != "none"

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

    _value_formatter = {
        **BaseParameterSolveSettingsData._value_formatter,
        "scale_factor": "~#P",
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
        surf = opsys[int(self.TheSolveData.Surface)]
        # FIXME (sjr) This won't work currently! I need to ensure that the ordering of _param_metadata for
        #             all Surfaces is consistent with the ordering of the parameter columns of the LDE.
        return surf.get_params()[int(self.TheSolveData.Column) - 1]  # -1 as Comment column is not a Parameter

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

        SolveData = self.TheSolveData
        SolveData.Surface = vnumber
        SolveData.Column = get_zosapi_symbol(f"Editors.LDE.SurfaceColumn.{value._name}")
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
        # FIXME (sjr) This won't work currently! I need to ensure that the ordering of _param_metadata for
        #             all Nsc Objects is consistent with the ordering of the parameter columns of the NCE.
        return obj.get_params()[int(self.TheSolveData.Column) - 3]  # -3 as Comment, Ref, InsideOf are not Parameters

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

        SolveData = self.TheSolveData
        SolveData.Surface = vnumber
        SolveData.Column = get_zosapi_symbol(f"Editors.NCE.ObjectColumn.{value._name}")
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
