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
from typing import Generator

from ...enums import NscObjectType
from ...env import logdetail, tighten_log_level
from ...utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ...utilities.strings import quoted, suggest_matches
from ...utilities.units import to_quantity
from .base import SourceObject, SourceObjectData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class SourceFileObjectData(SourceObjectData):
    """Data associated with a non-sequential source file object."""

    filepath: Path | None = None

    _obj_type = NscObjectType.SourceFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "Source File",
    }

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "filepath": quoted,
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
    ):
        """Construct the source file data."""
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
class SourceDLLObjectData(SourceObjectData):
    """Data associated with a non-sequential source DLL object."""

    filepath: Path | None = None

    _obj_type = NscObjectType.SourceDLL

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "Source DLL",
    }

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "filepath": quoted,
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
    ):
        """Construct the source DLL data."""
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
class SourceEULUMDATFileObjectData(SourceObjectData):
    """Data associated with a non-sequential EULUMDAT source file object."""

    filepath: Path | None = None

    _obj_type = NscObjectType.SourceEULUMDATFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "EULUMDAT File",
    }

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "filepath": quoted,
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
    ):
        """Construct the EULUMDAT source file data."""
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
class SourceIESNAFileObjectData(SourceObjectData):
    """Data associated with a non-sequential IESNA source file object."""

    filepath: Path | None = None

    _obj_type = NscObjectType.SourceIESNAFile

    _name_formatter = {
        **SourceObjectData._name_formatter,
        "filepath": "IESNA File",
    }

    _value_formatter = {
        **SourceObjectData._value_formatter,
        "filepath": quoted,
    }

    def __init__(
        self,
        x: ConvertableToRealScalarQuantityTy = 0.0,
        y: ConvertableToRealScalarQuantityTy = 0.0,
        z: ConvertableToRealScalarQuantityTy = 0.0,
        tx: ConvertableToRealScalarQuantityTy = 0.0,
        ty: ConvertableToRealScalarQuantityTy = 0.0,
        tz: ConvertableToRealScalarQuantityTy = 0.0,
        num_analysis_rays: int = 0,
        num_layout_rays: int = 0,
        power: ConvertableToRealScalarQuantityTy = 1.0,
        wave_number: int = 0,
        filepath: Path | str | None = None,
    ):
        """Construct the IESNA source file data."""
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


class SourceFileObject(SourceObject[SourceFileObjectData]):
    """A source file non-sequential object type."""

    data_class_type = SourceFileObjectData

    _api_data_name = "IObjectSourceFile"

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def __get_source_file_directories(self) -> list[Path]:
        from ...launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(proj_dir / "Objects" / "Sources" / "Source Files")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Objects" / "Sources" / "Source Files")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"Source file filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable source files are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        self.comment = value
        logdetail(logger, "Set source file, on object '%s', to: %s", self.name, quoted(self.filepath))
        self.reload()
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the source file name."""
        name = self.comment
        return name if name and name.casefold() != "none" else None

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            value = next(self.get_available_filenames())
            logger.warning("No source file specified, defaulting to: '%s'", value)
        self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the source file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_source_file_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self.__set_filename(Path(value).name)

    @property
    def randomize(self) -> bool:
        """Whether rays generated by the source file are randomized."""
        return bool(self.TheData.Randomize)

    @randomize.setter
    def randomize(self, value: bool):
        self.TheData.Randomize = bool(value)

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
        filepath : Path
             The path to an available source file.
        """
        exts = (".sdf", ".tm25ray", ".dat", ".crs")
        for d in self.__get_source_file_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() in exts:
                    yield filepath

    def wavelength_range(self, num_rays: int | None = None) -> tuple[RealQuantityTy, RealQuantityTy]:
        """Get the wavelength range of the source file.

        Parameters
        ----------
        num_rays : int | None, optional
            The number of rays to read when determining the wavelength range.

            Default: None, which uses the current number of analysis rays specified for the object.

        Returns
        -------
        tuple[RealQuantityTy, RealQuantityTy]
            The minimum and maximum wavelengths of the source file.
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


class SourceDLLObject(SourceObject[SourceDLLObjectData]):
    """A source DLL non-sequential object type."""

    data_class_type = SourceDLLObjectData

    _api_data_name = "IObjectSourceDLL"

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available Source DLL names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available Source DLL names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def __get_source_dll_directories(self) -> list[Path]:
        from ...launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(proj_dir / "DLL" / "Sources")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "DLL" / "Sources")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"Source DLL filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable source DLLs are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        self.comment = value
        logdetail(logger, "Set source DLL, on object '%s', to: %s", self.name, quoted(self.filepath))
        self.reload()
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the source DLL file name."""
        name = self.comment
        return name if name and name.casefold() != "none" else None

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            value = next(self.get_available_filenames())
            logger.warning("No source DLL specified, defaulting to: '%s'", value)
        self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the source DLL file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_source_dll_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self.__set_filename(Path(value).name)

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get available source DLL file names in the current OpticStudio installation.

        Yields
        ------
        filename : str
             The name of an available source DLL file.
        """
        seen: set[str] = set()
        for p in self.get_available_filepaths():
            seen.add(p.name)

        for filename in seen:
            yield filename

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get available source DLL file paths in the current OpticStudio installation.

        Yields
        ------
        filepath : Path
             The path to an available source DLL file.
        """
        for d in self.__get_source_dll_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() == ".dll":
                    yield filepath


class SourceEULUMDATFileObject(SourceObject[SourceEULUMDATFileObjectData]):
    """A EULUMDAT source file non-sequential object type."""

    data_class_type = SourceEULUMDATFileObjectData

    _api_data_name = "IObjectSourceEULUMDATFile"

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available EULUMDAT Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available EULUMDAT Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def __get_eulumdat_file_directories(self) -> list[Path]:
        from ...launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(proj_dir / "Objects" / "Sources" / "EULUMDAT")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Objects" / "Sources" / "EULUMDAT")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"EULUMDAT source file filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable EULUMDAT source files are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        self.comment = value
        logdetail(logger, "Set EULUMDAT source file, on object '%s', to: %s", self.name, quoted(self.filepath))
        self.reload()
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the EULUMDAT source file name."""
        name = self.comment
        if not name or name.casefold() == "none":
            return None

        return next(
            (filename for filename in self.get_available_filenames() if filename.casefold() == name.casefold()), name
        )

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            value = next(self.get_available_filenames())
            logger.warning("No EULUMDAT source file specified, defaulting to: '%s'", value)
        self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the EULUMDAT source file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_eulumdat_file_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self.__set_filename(Path(value).name)

    @property
    def lumens_in_file(self) -> RealQuantityTy:
        """Total lumens specified in the EULUMDAT source file."""
        return to_quantity(float(self.TheData.LumensInFile), "lm")

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get available EULUMDAT source file names in the current OpticStudio installation.

        Yields
        ------
        filename : str
             The name of an available EULUMDAT source file.
        """
        seen: set[str] = set()
        for p in self.get_available_filepaths():
            seen.add(p.name)

        for filename in seen:
            yield filename

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get available EULUMDAT source file paths in the current OpticStudio installation.

        Yields
        ------
        filepath : Path
             The path to an available EULUMDAT source file.
        """
        for d in self.__get_eulumdat_file_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() == ".ldt":
                    yield filepath


class SourceIESNAFileObject(SourceObject[SourceIESNAFileObjectData]):
    """An IESNA source file non-sequential object type."""

    data_class_type = SourceIESNAFileObjectData

    _api_data_name = "IObjectSourceIESNAFile"

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available IESNA Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available IESNA Source File names for '%s': %s",
            self.name,
            ", ".join(quoted(f) for f in self.get_available_filenames()),
        )

    def __get_iesna_file_directories(self) -> list[Path]:
        from ...launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(proj_dir / "Objects" / "Sources" / "IESNA")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Objects" / "Sources" / "IESNA")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"IESNA source file filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable IESNA source files are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)

        self.comment = value
        logdetail(logger, "Set IESNA source file, on object '%s', to: %s", self.name, quoted(self.filepath))
        self.reload()
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the IESNA source file name."""
        name = self.comment
        if not name or name.casefold() == "none":
            return None

        return next(
            (filename for filename in self.get_available_filenames() if filename.casefold() == name.casefold()), name
        )

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            value = next(self.get_available_filenames())
            logger.warning("No IESNA source file specified, defaulting to: '%s'", value)
        self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the IESNA source file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_iesna_file_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.filename = None
        else:
            self.__set_filename(Path(value).name)

    @property
    def lumens_in_file(self) -> RealQuantityTy:
        """Total lumens specified in the IESNA source file."""
        return to_quantity(float(self.TheData.LumensInFile), "lm")

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get available IESNA source file names in the current OpticStudio installation.

        Yields
        ------
        filename : str
             The name of an available IESNA source file.
        """
        seen: set[str] = set()
        for p in self.get_available_filepaths():
            seen.add(p.name)

        for filename in seen:
            yield filename

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get available IESNA source file paths in the current OpticStudio installation.

        Yields
        ------
        filepath : Path
             The path to an available IESNA source file.
        """
        for d in self.__get_iesna_file_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() == ".ies":
                    yield filepath
