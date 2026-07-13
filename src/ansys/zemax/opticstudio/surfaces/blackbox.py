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

"""Black box lens surface types and associated logic."""

from dataclasses import dataclass
import logging
import math
from pathlib import Path
from typing import Generator

from ..enums import SurfaceType
from ..env import logdetail
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy
from ..utilities.strings import quoted, suggest_matches
from .surface import Surface, SurfaceData

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class BlackBoxSurfaceData(SurfaceData):
    """Data associated with a black box lens surface."""

    filepath: Path | None = None

    _surf_type = SurfaceType.BlackBoxLens

    _name_formatter = {
        **SurfaceData._name_formatter,
        "filepath": "File Path",
    }

    _value_formatter = {
        **SurfaceData._value_formatter,
        "filepath": quoted,
    }

    _exclude_from_auto_str = (
        "chip_zone",
        "coating",
        "conic",
        "curv",
        "material",
        "mech_sdia",
        "radius",
        "tce",
    )

    def __init__(
        self,
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = math.inf,
        filepath: Path | str | None = None,
    ):
        """Construct the black box lens surface data."""
        super().__init__(clear_sdia=clear_sdia, thickness=thickness)
        object.__setattr__(self, "filepath", Path(filepath) if filepath else None)


class BlackBoxSurface(Surface[BlackBoxSurfaceData]):
    """A black box lens surface."""

    data_class_type = BlackBoxSurfaceData

    _api_data_name = "ISurfaceBlackBoxLens"

    def _on_add(self):
        super()._on_add()
        logdetail(
            logger,
            "Available Black Box file names for '%s': %s",
            self.name,
            ", ".join(quoted(name) for name in self.get_available_filenames()),
        )

    def _on_type_change(self):
        super()._on_type_change()
        logdetail(
            logger,
            "Available Black Box file names for '%s': %s",
            self.name,
            ", ".join(quoted(name) for name in self.get_available_filenames()),
        )

    def __get_blackbox_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.opsys.project_directory:
            directories.append(proj_dir / "BlackBoxes")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "BlackBoxes")

        return [d for d in directories if d.is_dir()]

    def __set_filename(self, value: str):
        value = str(value)
        available = list(self.get_available_filenames())
        if value not in available:
            msg = f"Black box lens filename '{value}' is invalid."
            if close_matches := suggest_matches(value, available):
                msg += " " + close_matches
            msg += "\n\nAvailable black box lens files are: " + ", ".join(quoted(f) for f in available)
            raise ValueError(msg)
        self.TheData.BlackBoxLensFilename = value
        logdetail(logger, "Set black box file, on surface '%s', to: %s", self.name, quoted(self.filepath))
        self.opsys._auto_check_status("MajorValueChanges")

    @property
    def filename(self) -> str | None:
        """Get and set the black box lens file name."""
        name = str(self.TheData.BlackBoxLensFilename)
        return name if name else None

    @filename.setter
    def filename(self, value: str | None):
        if not value:
            self.TheData.BlackBoxLensFilename = ""
        else:
            self.__set_filename(value)

    @property
    def filepath(self) -> Path | None:
        """Get and set the black box lens file path."""
        if name := self.filename:
            poss_paths = [d / name for d in self.__get_blackbox_directories()]
            return next((p for p in poss_paths if p.is_file()), None)

        return None

    @filepath.setter
    def filepath(self, value: Path | str | None):
        if value is None:
            self.TheData.BlackBoxLensFilename = ""
        else:
            self.__set_filename(Path(value).name)

    def get_available_filenames(self) -> Generator[str, None, None]:
        """Get the available black box lens files in the current OpticStudio installation.

        Yields
        ------
        filename : str
             The name of an available black box lens file.
        """
        num = int(self.TheData.NumberOfAvailableBlackBoxLensFilenames)
        if num != 0:
            for i in range(num):
                yield str(self.TheData.GetBlackBoxLensFilenameAt(i))
        else:
            # Note that, as of at least OpticStudio 26R1, the ZOS-API does not yet
            # implement the above functionality, so we manually look for .zbb files.
            seen: set[str] = set()
            for p in self.get_available_filepaths():
                seen.add(p.name)

            for filename in seen:
                yield filename

    def get_available_filepaths(self) -> Generator[Path, None, None]:
        """Get the available black box lens file paths in the current OpticStudio installation.

        Yields
        ------
        filepath : Path
             The path to an available black box lens file.
        """
        for d in self.__get_blackbox_directories():
            for filepath in d.iterdir():
                if filepath.is_file() and filepath.suffix.lower() == ".zbb":
                    yield filepath
