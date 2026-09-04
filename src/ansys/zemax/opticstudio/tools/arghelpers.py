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

"""Classes and functions which can be used with making arguments to specific tools."""

from dataclasses import asdict, dataclass
from pathlib import Path
import re
from typing import Literal
import warnings

from ..enums.files import ZRDFormatType
from ..utilities.misc import has_path


@dataclass(init=False)
class ZRDFileOption:
    """Dataclass representing a ZRD file output to be used with :class:`.NscRayTraceTool`."""

    filename: str | None
    format_type: ZRDFormatType

    def __init__(
        self,
        filename: str | None = None,
        format_type: (
            ZRDFormatType
            | Literal[
                "UFD",
                "CBD",
                "CFD",
                "UncompressedFullData",
                "CompressedBasicData",
                "CompressedFullData",
            ]
        ) = ZRDFormatType.CompressedFullData,
    ):
        """Construct from optional filename and format type of ZRD data."""
        if filename:
            if has_path(filename):
                raise ValueError()

            filename = Path(filename).with_suffix(".ZRD").name

        self.filename = filename
        if isinstance(format_type, str):
            format_type = ZRDFormatType.from_str(format_type)
        self.format_type = format_type

    def asdict(self):
        """Construct a dict representation of the dataclass."""
        return asdict(self)


@dataclass(init=False)
class SourceFileOption:
    """Dataclass representing a source file output to be used with :class:`.NscRayTraceTool`."""

    filename: str
    # TODO (sjr) Probably change this to type NscObject base wrapper once implemented?
    object_num: int

    _default_fmt = ".tm25ray"

    def __init__(self, filename: str | Path, object_num: int):
        """Construct from filename and object number to save rays at."""
        if has_path(filename):
            raise ValueError()

        self.object_num = object_num
        if ext := Path(filename).suffix:
            expect = (".dat", ".sdf", ".tm25ray")
            if ext.casefold() not in expect:
                if ext.casefold() == ".zrd":
                    msg = "Invalid type for file, use ZRDFileOption for ZRD file arguments"
                else:
                    msg = f"Invalid file extension '{ext}', expected one of {expect}"
                raise ValueError(msg)
        else:
            filename = Path(filename).with_suffix(self._default_fmt)

        file_obj_num = self.extract_object_num(filename)
        if file_obj_num is None:
            filename = f"{self.object_num}-{filename}"
        else:
            if file_obj_num != self.object_num:
                warnings.warn(
                    f"Filename is in source file format with object number {file_obj_num}, "
                    f"which is different to object_num arg ({self.object_num}). The latter "
                    "will be ignored, and filename kept as original name."
                )

        self.filename = str(filename)

    @staticmethod
    def extract_object_num(filename: str | Path) -> int | None:
        """Extract the object number, at which rays are saved, from the filename string."""
        if m := re.match(r"^(\d+)-", str(filename)):
            return int(m.group(1))
        return None

    def asdict(self):
        """Construct a dict representation of the dataclass."""
        return asdict(self)
