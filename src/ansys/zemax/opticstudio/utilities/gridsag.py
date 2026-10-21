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

"""Utilities for working with grid sag data in OpticStudio."""

import math
from pathlib import Path
from typing import Literal, Optional, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .. import Quantity, Unit
from ._type_aliases import AnyArrayTy, DoubleArrayQuantityTy, DoubleArrayTy, Int64ArrayTy, StructArrayTy

_GRID_FILE_UNIT_MAP = {
    0: Unit("mm"),
    1: Unit("cm"),
    2: Unit("inch"),
    3: Unit("m"),
}

_GRID_DATA_DTYPE = np.dtype(
    [
        ("z", np.float64),
        ("dzdx", np.float64),
        ("dzdy", np.float64),
        ("d2zdxdy", np.float64),
        ("nodata", np.int64),
    ]
)


class StructuredGridSagData(np.ndarray):  # pyright: ignore[reportGeneralTypeIssues]
    """Structured grid sag data with file-header metadata and unit-aware field access."""

    def __new__(
        cls,
        input_array: StructArrayTy,
        *,
        units_map: dict[str, PlainUnit],
        delta_x: float,
        delta_y: float,
        unitflag: int,
        xdec: float,
        ydec: float,
    ):
        """Construct the structured grid sag data wrapper."""
        obj = np.asarray(input_array, copy=False).view(cls)
        obj.__units_map = units_map
        obj.__delx = float(delta_x)
        obj.__dely = float(delta_y)
        obj.__unitflag = int(unitflag)
        obj.__xdec = float(xdec)
        obj.__ydec = float(ydec)
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            self.__units_map: dict[str, PlainUnit] = getattr(obj, "_StructuredGridSagData__units_map", {})
            self.__delx: float = getattr(obj, "_StructuredGridSagData__delx", math.nan)
            self.__dely: float = getattr(obj, "_StructuredGridSagData__dely", math.nan)
            self.__unitflag: int = getattr(obj, "_StructuredGridSagData__unitflag", 0)
            self.__xdec: float = getattr(obj, "_StructuredGridSagData__xdec", 0.0)
            self.__ydec: float = getattr(obj, "_StructuredGridSagData__ydec", 0.0)

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> np.void: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredGridSagData": ...
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredGridSagData": ...
    @overload
    def __getitem__(self, key: Literal["z", "d2zdxdy"]) -> DoubleArrayQuantityTy: ...
    @overload
    def __getitem__(self, key: Literal["dzdx", "dzdy"]) -> DoubleArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["nodata"]) -> Int64ArrayTy: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get the specific data in a named column, or all data at a given row / slice.

        Parameters
        ----------
        key : int | slice | array-like | {"z", "dzdx", "dzdy", "d2zdxdy", "nodata"}
            The index, slice, array of indices, or column name to access.

        Returns
        -------
        :class:`.StructuredGridSagData` | pint.Quantity | :class:`numpy.ndarray`
            The data corresponding to the specified key.
        """
        x = super().__getitem__(key)

        if isinstance(key, str):
            x = np.asarray(x)
            if units := self.__units_map.get(key):
                return Quantity(x, units)
        return x

    @property
    def nx(self) -> int:
        """Number of grid points in the x-direction."""
        return self.shape[1]

    @property
    def ny(self) -> int:
        """Number of grid points in the y-direction."""
        return self.shape[0]

    @property
    def unitflag(self) -> int:
        """Unit flag stored in the file header."""
        return self.__unitflag

    @property
    def data_unit(self) -> PlainUnit:
        """Physical unit used for dimensional grid values in the file."""
        return _GRID_FILE_UNIT_MAP[self.unitflag]

    @property
    def delta_x(self):
        """Grid spacing in the x-direction."""
        return Quantity(self.__delx, self.data_unit)

    @property
    def delta_y(self):
        """Grid spacing in the y-direction."""
        return Quantity(self.__dely, self.data_unit)

    @property
    def xdec(self):
        """Grid decenter in the x-direction."""
        return Quantity(self.__xdec, self.data_unit)

    @property
    def ydec(self):
        """Grid decenter in the y-direction."""
        return Quantity(self.__ydec, self.data_unit)

    @property
    def z(self) -> DoubleArrayQuantityTy:
        """Sag values."""
        return self["z"]

    @property
    def dzdx(self) -> DoubleArrayTy:
        """First derivative in x."""
        return self["dzdx"]

    @property
    def dzdy(self) -> DoubleArrayTy:
        """First derivative in y."""
        return self["dzdy"]

    @property
    def d2zdxdy(self) -> DoubleArrayQuantityTy:
        """Cross derivative values."""
        return self["d2zdxdy"]

    @property
    def nodata(self) -> Int64ArrayTy:
        """Nodata flags."""
        return self["nodata"]

    def get_units(self, key: Literal["z", "d2zdxdy"]) -> Optional[PlainUnit]:
        """Get the units for a given dimensional field."""
        return self.__units_map.get(key)


def parse_grid_data_file(filename: str | Path) -> StructuredGridSagData:
    """Parse a Grid Sag `.DAT` file into a structured array wrapper of shape ``(ny, nx)``.

    Comment lines starting with ``!`` and blank lines are ignored.

    Parameters
    ----------
    filename : str | pathlib.Path
        Path to the Grid Sag `.DAT` file.

    Returns
    -------
    data : :class:`.StructuredGridSagData`
        The parsed grid sag data.
    """
    path = Path(filename)
    if not path.is_file():
        raise FileNotFoundError(f"Grid data file does not exist: {path}")

    raw_lines = path.read_text(encoding="ascii").splitlines()
    lines = [line.strip() for line in raw_lines if line.strip() and not line.lstrip().startswith("!")]
    if not lines:
        raise ValueError(f"Grid data file '{path}' does not contain any grid data.")

    header = lines[0].split()
    if len(header) != 7:
        raise ValueError(f"Grid data file header must contain 7 values, but '{path}' has {len(header)}: {lines[0]!r}")

    nx = int(header[0])
    ny = int(header[1])
    if nx <= 0 or ny <= 0:
        raise ValueError(f"Grid data file '{path}' must specify positive nx and ny, but got nx={nx}, ny={ny}.")

    delx = float(header[2])
    dely = float(header[3])
    unitflag = int(header[4])
    if unitflag not in _GRID_FILE_UNIT_MAP:
        raise ValueError(f"Grid data file '{path}' has invalid unitflag={unitflag}; expected 0, 1, 2, or 3.")
    xdec = float(header[5])
    ydec = float(header[6])

    expected_rows = nx * ny
    data_lines = lines[1:]
    if len(data_lines) != expected_rows:
        raise ValueError(
            f"Grid data file '{path}' must contain {expected_rows} data rows for nx={nx}, ny={ny}, "
            f"but found {len(data_lines)}."
        )

    grid_data = np.zeros((ny, nx), dtype=_GRID_DATA_DTYPE)
    for index, line in enumerate(data_lines):
        values = line.split()
        if len(values) not in (4, 5):
            raise ValueError(
                f"Grid data row {index + 1} in '{path}' must contain 4 or 5 values, but got {len(values)}: {line!r}"
            )

        row, col = divmod(index, nx)
        grid_data[row, col] = (
            float(values[0]),
            float(values[1]),
            float(values[2]),
            float(values[3]),
            int(values[4]) if len(values) == 5 else 0,
        )

    file_unit = _GRID_FILE_UNIT_MAP[unitflag]
    return StructuredGridSagData(
        grid_data,
        units_map={"z": file_unit, "d2zdxdy": file_unit**-1},
        delta_x=delx,
        delta_y=dely,
        unitflag=unitflag,
        xdec=xdec,
        ydec=ydec,
    )
