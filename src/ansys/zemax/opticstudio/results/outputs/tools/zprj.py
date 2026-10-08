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

"""Result classes for Zemax Project Archive (ZPRJ) tool executions."""

from dataclasses import dataclass
import logging
from pathlib import Path

from ....enums.tools import ToolType
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .file_manager import FileWithOverwrite, _format_files_meta_overwrite
from .generic import ToolOutput

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class CreateProjectArchiveExecMetadata(BaseExecMetadata):
    """Create Zemax Project Archive execution metadata."""

    zprj_file: Path
    """The path to the generated Zemax Project Archive file."""
    use_data_compression: bool
    """Whether data compression was used for the archive."""
    overwrite: bool
    """Whether an existing project archive file was overwritten."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zprj_file": "The Zemax Project File",
        "use_data_compression": "Use Data Compression",
        "overwrite": "Overwrite Existing File",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zprj_file": quoted,
        "overwrite": lambda v: "Yes" if v else "No",
    }


class CreateProjectArchiveOutput(ToolOutput[CreateProjectArchiveExecMetadata]):
    """Results from the execution of :meth:`.CreateZPRJTool.run`."""

    def __init__(self, metadata: CreateProjectArchiveExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.CreateProject, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Create the Zemax Project Archive Execution"

    @property
    def zprj_file(self) -> Path:
        """The created Zemax Project Archive file."""
        return self.metadata.zprj_file


@dataclass(frozen=True, eq=False)
class RestoreProjectArchiveExecMetadata(BaseExecMetadata):
    """Restore Zemax Project Archive execution metadata."""

    zprj_file: Path
    """The Zemax Project Archive file which is being restored."""
    output_folder: Path
    """The folder where the restored files will be placed."""
    files_in_use: list[FileWithOverwrite]
    """The list of files in the project archive that are currently in use along with their overwrite status."""
    additional_files: list[FileWithOverwrite]
    """The list of additional files in the project archive along with their overwrite status."""
    all_to: str
    """The destination folder for all restored files."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zprj_file": "The Zemax Project Archive File",
        "output_folder": "The Output Folder for Restored Files",
        "files_in_use": "Statuses of Files in Use",
        "additional_files": "Statuses of Additional Files",
        "all_to": "All To",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zprj_file": quoted,
        "output_folder": quoted,
        "files_in_use": _format_files_meta_overwrite,
        "additional_files": _format_files_meta_overwrite,
        "all_to": quoted,
    }


class RestoreProjectArchiveOutput(ToolOutput[RestoreProjectArchiveExecMetadata]):
    """Results from the execution of :meth:`.RestoreZPRJTool.run`."""

    def __init__(self, metadata: RestoreProjectArchiveExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.RestoreProject, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "Restore the Zemax Project Archive Execution"

    @property
    def zprj_file(self) -> Path:
        """The Zemax Project Archive file that was restored."""
        return self.metadata.zprj_file

    @property
    def output_folder(self) -> Path:
        """The output folder where the files were restored."""
        return self.metadata.output_folder

    @property
    def files_in_use(self) -> list[FileWithOverwrite]:
        """The list of file statuses for files in use."""
        return self.metadata.files_in_use

    @property
    def additional_files(self) -> list[FileWithOverwrite]:
        """The list of file statuses for additional files."""
        return self.metadata.additional_files

    @property
    def all_to(self) -> str:
        """The destination for all files."""
        return self.metadata.all_to
