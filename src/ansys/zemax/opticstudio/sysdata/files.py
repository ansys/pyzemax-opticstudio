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

"""System explorer notes data wrapper."""

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Generator
import weakref

from ..env import logdetail
from ..utilities.misc import PrintableBase, has_path
from ..utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.strings import quoted

if TYPE_CHECKING:
    from .base import SystemData

logger = logging.getLogger(__name__)


class SystemFiles(PrintableBase):
    """Wrapper for system explorer files data."""

    def __init__(self, TheFiles, owner: "SystemData"):
        """Construct from the underlying `SystemFiles`."""
        self.__TheFiles = TheFiles
        self.__owner = weakref.ref(owner)
        self.reload_on_set = True

    def __str__(self) -> str:
        """Make a string representation of the system files data."""
        return f"""Files
    ABg Data File        : {quoted(self.abg_data_file)}
    Coating File         : {quoted(self.coating_file)}
    Gradium Profile File : {quoted(self.gradium_profile_file)}
    Scatter Profile File : {quoted(self.scatter_profile_file)}"""

    def __get_abg_data_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.owner.opsys.project_directory:
            directories.append(proj_dir / "ABG_DATA")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "ABg_Data")

        return [d for d in directories if d.exists() and d.is_dir()]

    def __get_coating_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.owner.opsys.project_directory:
            directories.append(proj_dir / "COATINGS")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Coatings")

        return [d for d in directories if d.exists() and d.is_dir()]

    def __get_gradium_profile_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.owner.opsys.project_directory:
            directories.append(proj_dir / "GLASSCAT")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Glasscat")

        return [d for d in directories if d.exists() and d.is_dir()]

    def __get_scatter_profile_directories(self) -> list[Path]:
        from ..launcher import get_zos

        directories: list[Path] = []
        if proj_dir := self.owner.opsys.project_directory:
            directories.append(proj_dir / "PROFILES")

        zos = get_zos()
        directories.append(zos.metadata.data_dir / "Profiles")

        return [d for d in directories if d.exists() and d.is_dir()]

    @property
    def abg_data_file(self) -> Path | None:
        """Get or set the ABg data file for the current system."""
        if filename := str(self.TheFiles.ABgDataFile):
            poss_paths = [d / filename for d in self.__get_abg_data_directories()]
            return next((p for p in poss_paths if p.is_file()), None)
        return None

    @abg_data_file.setter
    def abg_data_file(self, value: Path | str | None):
        if value is None:
            self.TheFiles.ABgDataFile = ""
        else:
            dirs = self.__get_abg_data_directories()
            if not has_path(value):
                value = dirs[0] / value

            value = Path(value)
            if not value.parent in dirs:
                raise ValueError(
                    f"ABg data file '{value}' is not in a valid directory. Valid directories are: "
                    + ", ".join(str(d) for d in dirs)
                )
            if not value.is_file():
                raise ValueError(f"ABg data file '{value}' does not exist.")
            self.TheFiles.ABgDataFile = str(value.name)
            logdetail(logger, "Set ABg data file to: %s", quoted(value))
            if self.reload_on_set:
                self.reload()

    @property
    def coating_file(self) -> Path | None:
        """Get or set the coating file for the current system."""
        if filename := str(self.TheFiles.CoatingFile):
            poss_paths = [d / filename for d in self.__get_coating_directories()]
            return next((p for p in poss_paths if p.is_file()), None)
        return None

    @coating_file.setter
    def coating_file(self, value: Path | str | None):
        if value is None:
            self.TheFiles.CoatingFile = ""
        else:
            dirs = self.__get_coating_directories()
            if not has_path(value):
                value = dirs[0] / value

            value = Path(value)
            if not value.parent in dirs:
                raise ValueError(
                    f"Coating file '{value}' is not in a valid directory. Valid directories are: "
                    + ", ".join(str(d) for d in dirs)
                )
            if not value.is_file():
                raise ValueError(f"Coating file '{value}' does not exist.")
            self.TheFiles.CoatingFile = str(value.name)
            logdetail(logger, "Set coating file to: %s", quoted(value))
            if self.reload_on_set:
                self.reload()

    @property
    def gradium_profile_file(self) -> Path | None:
        """Get or set the gradium profile file for the current system."""
        if filename := str(self.TheFiles.GradiumProfile):
            poss_paths = [d / filename for d in self.__get_gradium_profile_directories()]
            return next((p for p in poss_paths if p.is_file()), None)
        return None

    @gradium_profile_file.setter
    def gradium_profile_file(self, value: Path | str | None):
        if value is None:
            self.TheFiles.GradiumProfile = ""
        else:
            dirs = self.__get_gradium_profile_directories()
            if not has_path(value):
                value = dirs[0] / value

            value = Path(value)
            if not value.parent in dirs:
                raise ValueError(
                    f"Gradium profile file '{value}' is not in a valid directory. Valid directories are: "
                    + ", ".join(str(d) for d in dirs)
                )
            if not value.is_file():
                raise ValueError(f"Gradium profile file '{value}' does not exist.")
            self.TheFiles.GradiumProfile = str(value.name)
            logdetail(logger, "Set gradium profile file to: %s", quoted(value))
            if self.reload_on_set:
                self.reload()

    @property
    def scatter_profile_file(self) -> Path | None:
        """Get or set the scatter profile file for the current system."""
        if filename := str(self.TheFiles.ScatterProfile):
            poss_paths = [d / filename for d in self.__get_scatter_profile_directories()]
            return next((p for p in poss_paths if p.is_file()), None)
        return None

    @scatter_profile_file.setter
    def scatter_profile_file(self, value: Path | str | None):
        if value is None:
            self.TheFiles.ScatterProfile = ""
        else:
            dirs = self.__get_scatter_profile_directories()
            if not has_path(value):
                value = dirs[0] / value

            value = Path(value)
            if not value.parent in dirs:
                raise ValueError(
                    f"Scatter profile file '{value}' is not in a valid directory. Valid directories are: "
                    + ", ".join(str(d) for d in dirs)
                )
            if not value.is_file():
                raise ValueError(f"Scatter profile file '{value}' does not exist.")
            self.TheFiles.ScatterProfile = str(value.name)
            logdetail(logger, "Set scatter profile file to: %s", quoted(value))
            if self.reload_on_set:
                self.reload()

    @property
    @raise_if_owner_destroyed("system", "files")
    def owner(self) -> "SystemData":
        """The :class:`.SystemData` which owns this system files object."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheFiles(self):
        """Get the underlying `SystemFiles`.

        Type: ``ZOSAPI.SystemData.ISDFiles``
        """
        return self.__TheFiles

    def get_available_abg_data_filepaths(self) -> Generator[Path, None, None]:
        """Get the available ABg data files for the current system.

        Yields
        ------
        filepath : Path
             The path of an available ABg data file.
        """
        for d in self.__get_abg_data_directories():
            for f in d.glob("*.dat"):
                yield f

    def get_available_coating_filepaths(self) -> Generator[Path, None, None]:
        """Get the available coating files for the current system.

        Yields
        ------
        filepath : Path
             The path of an available coating file.
        """
        for d in self.__get_coating_directories():
            for f in d.glob("*.dat"):
                yield f

    def get_available_gradium_profile_filepaths(self) -> Generator[Path, None, None]:
        """Get the available gradium profile files for the current system.

        Yields
        ------
        filepath : Path
             The path of an available gradium profile file.
        """
        for d in self.__get_gradium_profile_directories():
            for f in d.glob("*.grd"):
                yield f

    def get_available_scatter_profile_filepaths(self) -> Generator[Path, None, None]:
        """Get the available scatter profile files for the current system.

        Yields
        ------
        filepath : Path
             The path of an available scatter profile file.
        """
        for d in self.__get_scatter_profile_directories():
            for f in d.glob("*.dat"):
                yield f

    def reload(self):
        """Reload the system files from disk."""
        self.TheFiles.ReloadFiles()
        logdetail(logger, "Reloaded system data files from disk.")
        self.owner.opsys._auto_check_status("MajorValueChanges")
