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

"""Source file object type and associated logic."""

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import ClassVar, Generator

from ..._typing import TypeVar
from ...enums import NscObjectType
from ...env import logdetail, tighten_log_level
from ...parameter.base import _ParameterInfo
from ...parameter.sources import CosineExponentParameter, SourceImportedScaleParameter
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.strings import quoted, suggest_matches
from ...utilities.units import to_quantity
from .base import SourceObject, SourceObjectData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class _FileBackedSourceObjectData(SourceObjectData):
    """Base data associated with a file-backed non-sequential source object."""

    filepath: Path | None = None
    """Path to the file backing the source object."""

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "filepath": quoted,
    }

    def __init__(
        self,
        *,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the file-backed source object data.

        Parameters
        ----------
        num_analysis_rays : int
            Number of analysis rays for the source.

            Default: 0.

        num_layout_rays : int
            Number of layout rays for the source.

            Default: 0.

        power : :class:`pint.Quantity` | float | int | str
            Optical power of the source.

            If a value is specified without units, it is assumed to be in watts.

            Default: 1.0.

        wave_number : int
            Wavelength number of the source.

            This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
            indicates randomized wavelength selection for each ray.

            Default: 0.

        filepath : pathlib.Path | str | None
            Path to the source file.

            If a value is specified as a string, it will be converted to a :class:`pathlib.Path` object.

            Default: None.

                x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.
        """
        super().__init__(
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
        )

        object.__setattr__(self, "filepath", Path(filepath) if filepath else None)


@dataclass(init=False, frozen=True)
class SourceFileObjectData(_FileBackedSourceObjectData):
    """Data associated with a non-sequential source file object."""

    _obj_type = NscObjectType.SourceFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "Source File",
    }


@dataclass(init=False, frozen=True)
class SourceDLLObjectData(_FileBackedSourceObjectData):
    """Data associated with a non-sequential source DLL object."""

    _obj_type = NscObjectType.SourceDLL

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "Source DLL",
    }


@dataclass(init=False, frozen=True)
class SourceEULUMDATFileObjectData(_FileBackedSourceObjectData):
    """Data associated with a non-sequential EULUMDAT source file object."""

    _obj_type = NscObjectType.SourceEULUMDATFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "EULUMDAT File",
    }


@dataclass(init=False, frozen=True)
class SourceIESNAFileObjectData(_FileBackedSourceObjectData):
    """Data associated with a non-sequential IESNA source file object."""

    _obj_type = NscObjectType.SourceIESNAFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "IESNA File",
    }


@dataclass(init=False, frozen=True)
class SourceImportedObjectData(_FileBackedSourceObjectData):
    """Data associated with a non-sequential imported source object."""

    scale: float = 1.0
    """Dimensionless scale factor for the full imported source geometry."""
    cos_factor: float = 1.0
    """Cosine factor for the imported source distribution."""

    _obj_type = NscObjectType.SourceImported

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "CAD File",
        "scale": "Scale",
        "cos_factor": "Cosine Factor",
    }

    def __init__(
        self,
        *,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
        scale: float = 1.0,
        cos_factor: float = 1.0,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the imported source object data.

        Parameters
        ----------
        num_analysis_rays : int
            Number of analysis rays for the source.

            Default: 0.

        num_layout_rays : int
            Number of layout rays for the source.

            Default: 0.

        power : :class:`pint.Quantity` | float | int | str
            Optical power of the source.

            If a value is specified without units, it is assumed to be in watts.

            Default: 1.0.

        wave_number : int
            Wavelength number of the source.

            This corresponds to the number (1-based indexing) of the system wavelength. A value of 0
            indicates randomized wavelength selection for each ray.

            Default: 0.

        filepath : pathlib.Path | str | None
            Path to the source file.

            If a value is specified as a string, it will be converted to a :class:`pathlib.Path` object.

            Default: None.

        scale : float
            Scale factor for the source file.

            Default: 1.0.

        cos_factor : float
            Cosine factor for the source file.

            Default: 1.0.

        x : :class:`pint.Quantity` | float | int | str
            Local x coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        y : :class:`pint.Quantity` | float | int | str
            Local y coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        z : :class:`pint.Quantity` | float | int | str
            Local z coordinate of the object vertex.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tx : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local x axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        ty : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local y axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.

        tz : :class:`pint.Quantity` | float | int | str
            Tilt angle about the local z axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0.0.
        """
        super().__init__(
            x=x,
            y=y,
            z=z,
            tx=tx,
            ty=ty,
            tz=tz,
            num_analysis_rays=num_analysis_rays,
            num_layout_rays=num_layout_rays,
            power=power,
            wave_number=wave_number,
            filepath=filepath,
        )

        object.__setattr__(self, "scale", scale)
        object.__setattr__(self, "cos_factor", cos_factor)


T_FileBackedSourceObjectData = TypeVar("T_FileBackedSourceObjectData", bound=_FileBackedSourceObjectData)


class _FileBackedSourceObject(SourceObject[T_FileBackedSourceObjectData]):
    """Base class for source objects whose file name is stored in the comment cell."""

    _directory_parts: ClassVar[tuple[str, ...]] = ()
    _extensions: ClassVar[tuple[str, ...]] = ()
    _availability_log_label: ClassVar[str]
    _default_warning_label: ClassVar[str]
    _error_label: ClassVar[str]
    _available_label: ClassVar[str]
    _set_log_label: ClassVar[str]
    _match_filename_case_insensitive: ClassVar[bool] = False

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available %s names for '%s': %s",
            self._availability_log_label,
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available %s names for '%s': %s",
            self._availability_log_label,
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _get_default_file_directories(self) -> list[Path]:
        from ...launcher import get_zos

        def file_directory(base: Path) -> Path:
            directory = base
            for part in self._directory_parts:
                directory /= part
            return directory

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(file_directory(proj_dir))

        zos = get_zos()
        directories.append(file_directory(zos.metadata.data_dir))

        return [d for d in directories if d.is_dir()]

    def _get_file_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"{self._error_label} filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += f"\n\nAvailable {self._available_label} are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        self.comment = value
        logdetail(logger, "Set %s, on object '%s', to: %s", self._set_log_label, self.name, quoted(self.filepath))
        self.reload()
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the source file name."""
        name = self.comment
        if not name or name.casefold() == "none":
            return None

        if self._match_filename_case_insensitive:
            return next(
                (filename for filename in self.get_available_filenames() if filename.casefold() == name.casefold()),
                name,
            )

        return name

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            value = next(self.get_available_filenames())
            logger.warning("No %s specified, defaulting to: '%s'", self._default_warning_label, value)
        self._set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the source file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self._get_file_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self._set_filename(Path(value).name)

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get available source file names in the current OpticStudio installation.

        Yields
        ------
        filename : str
             The name of an available source file.
        """
        seen: set[str] = set()
        for p in self.get_available_filepaths():
            seen.add(p.name)

        for filename in seen:
            yield filename

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get available source file paths in the current OpticStudio installation.

        Yields
        ------
        filepath : pathlib.Path
             The path to an available source file.
        """
        for d in self._get_file_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() in self._extensions:
                    yield filepath


class _LumensFileBackedSourceObject(_FileBackedSourceObject[T_FileBackedSourceObjectData]):
    """Base class for file-backed source objects that report lumens from the file."""

    @property
    def lumens_in_file(self) -> RealQuantityTy:
        """Total lumens specified in the source file."""
        return to_quantity(float(self.TheData.LumensInFile), "lm")


class SourceFileObject(_FileBackedSourceObject[SourceFileObjectData]):
    """A source file non-sequential object type."""

    data_class_type = SourceFileObjectData

    _api_data_name = "IObjectSourceFile"
    _availability_log_label = "Source File"
    _default_warning_label = "source file"
    _error_label = "Source file"
    _available_label = "source files"
    _set_log_label = "source file"
    _directory_parts = ("Objects", "Sources", "Source Files")
    _extensions = (".sdf", ".tm25ray", ".dat", ".crs")

    def __get_source_file_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _get_file_directories(self) -> list[Path]:
        return self.__get_source_file_directories()

    @property
    def randomize(self) -> bool:
        """Whether rays generated by the source file are randomized."""
        return bool(self.TheData.Randomize)

    @randomize.setter
    def randomize(self, value: bool):
        self.TheData.Randomize = bool(value)

    def wavelength_range(self, num_rays: int | None = None) -> tuple[RealQuantityTy, RealQuantityTy]:
        """Get the wavelength range of the source file.

        Parameters
        ----------
        num_rays : int | None
            The number of rays to read when determining the wavelength range.

            Default: None, which uses the current number of analysis rays specified for the object.

        Returns
        -------
        tuple[:class:`pint.Quantity`[float], :class:`pint.Quantity`[float]]
            The minimum and maximum wavelengths of the source file, respectively.
        """
        with tighten_log_level("WARNING"):
            initial_num_rays = self.num_analysis_rays.value
            try:
                self.num_analysis_rays = num_rays or initial_num_rays

                min_wavelength = to_quantity(float(self.TheData.MinWave), "um")
                max_wavelength = to_quantity(float(self.TheData.MaxWave), "um")

                return min_wavelength, max_wavelength
            finally:
                self.num_analysis_rays = initial_num_rays


class SourceDLLObject(_FileBackedSourceObject[SourceDLLObjectData]):
    """A source DLL non-sequential object type."""

    data_class_type = SourceDLLObjectData

    _api_data_name = "IObjectSourceDLL"
    _availability_log_label = "Source DLL"
    _default_warning_label = "source DLL"
    _error_label = "Source DLL"
    _available_label = "source DLLs"
    _set_log_label = "source DLL"
    _directory_parts = ("DLL", "Sources")
    _extensions = (".dll",)

    def __get_source_dll_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _get_file_directories(self) -> list[Path]:
        return self.__get_source_dll_directories()


class SourceEULUMDATFileObject(_LumensFileBackedSourceObject[SourceEULUMDATFileObjectData]):
    """A EULUMDAT source file non-sequential object type."""

    data_class_type = SourceEULUMDATFileObjectData

    _api_data_name = "IObjectSourceEULUMDATFile"
    _availability_log_label = "EULUMDAT Source File"
    _default_warning_label = "EULUMDAT source file"
    _error_label = "EULUMDAT source file"
    _available_label = "EULUMDAT source files"
    _set_log_label = "EULUMDAT source file"
    _directory_parts = ("Objects", "Sources", "EULUMDAT")
    _extensions = (".ldt",)
    _match_filename_case_insensitive = True

    def __get_eulumdat_file_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _get_file_directories(self) -> list[Path]:
        return self.__get_eulumdat_file_directories()


class SourceIESNAFileObject(_LumensFileBackedSourceObject[SourceIESNAFileObjectData]):
    """An IESNA source file non-sequential object type."""

    data_class_type = SourceIESNAFileObjectData

    _api_data_name = "IObjectSourceIESNAFile"
    _availability_log_label = "IESNA Source File"
    _default_warning_label = "IESNA source file"
    _error_label = "IESNA source file"
    _available_label = "IESNA source files"
    _set_log_label = "IESNA source file"
    _directory_parts = ("Objects", "Sources", "IESNA")
    _extensions = (".ies",)
    _match_filename_case_insensitive = True

    def __get_iesna_file_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _get_file_directories(self) -> list[Path]:
        return self.__get_iesna_file_directories()


class SourceImportedObject(_FileBackedSourceObject[SourceImportedObjectData]):
    """An imported source non-sequential object type."""

    data_class_type = SourceImportedObjectData

    _api_data_name = "IObjectSourceImported"
    _availability_log_label = "Imported Source CAD File"
    _default_warning_label = "imported source CAD file"
    _error_label = "Imported source CAD file"
    _available_label = "imported source CAD files"
    _set_log_label = "imported source CAD file"
    _directory_parts = ("Objects", "CAD Files")
    _extensions = (".iges", ".stp", ".sat")

    _param_metadata = {
        **_FileBackedSourceObject._param_metadata,
        "scale": _ParameterInfo(SourceImportedScaleParameter, "TheData.ScaleCell"),
        "cos_factor": _ParameterInfo(CosineExponentParameter, "TheData.CosFactorCell"),
    }

    def __get_source_imported_directories(self) -> list[Path]:
        return self._get_default_file_directories()

    def _get_file_directories(self) -> list[Path]:
        return self.__get_source_imported_directories()

    @property
    def scale(self) -> SourceImportedScaleParameter:
        """Dimensionless scale factor for the full imported source geometry."""
        return self._scale

    @scale.setter
    def scale(self, value: float):
        self._scale.value = value

    @property
    def cos_factor(self) -> CosineExponentParameter:
        """Cosine factor for the imported source distribution."""
        return self._cos_factor

    @cos_factor.setter
    def cos_factor(self, value: float):
        self._cos_factor.value = value
