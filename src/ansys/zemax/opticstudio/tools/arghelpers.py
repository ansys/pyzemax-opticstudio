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

"""Classes and functions which can be used with making arguments to specific tools."""

from dataclasses import asdict, dataclass
from pathlib import Path
import re
from typing import Generator, Literal
import warnings

import numpy as np

from ..enums.files import ZRDFormatType
from ..utilities._type_aliases import (
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    IntArrayTy,
    RealFlexTy,
    RealMaybeArrayTy,
)
from ..utilities.data import BaseFrozenData
from ..utilities.misc import has_path
from ..utilities.units import array_lens_quantity, to_array_quantity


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


@dataclass(frozen=True, init=False)
class ExplicitNscRays(BaseFrozenData):
    """Ray starting global coordinates and direction cosines for NSC tracing."""

    x0: DoubleArrayQuantityTy
    y0: DoubleArrayQuantityTy
    z0: DoubleArrayQuantityTy
    l0: DoubleArrayTy
    m0: DoubleArrayTy
    n0: DoubleArrayTy
    wavenumber: IntArrayTy
    power: DoubleArrayQuantityTy

    def __init__(
        self,
        *,
        x0: RealFlexTy,
        y0: RealFlexTy,
        z0: RealFlexTy,
        l0: RealMaybeArrayTy,
        m0: RealMaybeArrayTy,
        n0: RealMaybeArrayTy,
        wavenumber: int | IntArrayTy = 0,
        power: RealFlexTy = 1.0,
    ):
        """Initialize the list ray trace options, converting inputs to the appropriate array and quantity types."""
        object.__setattr__(self, "x0", array_lens_quantity(x0))
        object.__setattr__(self, "y0", array_lens_quantity(y0))
        object.__setattr__(self, "z0", array_lens_quantity(z0))
        object.__setattr__(self, "l0", np.atleast_1d(l0))
        object.__setattr__(self, "m0", np.atleast_1d(m0))
        object.__setattr__(self, "n0", np.atleast_1d(n0))

        if (
            self.x0.m.shape != self.y0.m.shape
            or self.x0.m.shape != self.z0.m.shape
            or self.x0.m.shape != self.l0.shape
            or self.x0.m.shape != self.m0.shape
            or self.x0.m.shape != self.n0.shape
        ):
            raise ValueError("All of x0, y0, z0, l0, m0, n0 must have the same shape when specified as arrays.")

        nrays = self.x0.m.size

        if isinstance(wavenumber, int):
            wavenumber = np.full(nrays, wavenumber, dtype=int)
        else:
            wavenumber = np.atleast_1d(wavenumber).astype(int)
            if wavenumber.size != nrays:
                raise ValueError("wavenumber must be a scalar or an array of the same length as x0, y0, z0, l0, m0, n0")
        object.__setattr__(self, "wavenumber", wavenumber)

        object.__setattr__(self, "power", to_array_quantity(power, "W"))
        if self.power.m.size == 1:
            object.__setattr__(self, "power", to_array_quantity(np.full(nrays, self.power.m.item()), self.power.u))
        if self.power.m.size != nrays:
            raise ValueError("power must be a scalar or an array of the same length as x0, y0, z0, l0, m0, n0")

    def __iter__(self) -> Generator[
        tuple[DoubleQuantityTy, DoubleQuantityTy, DoubleQuantityTy, float, float, float, int, DoubleQuantityTy],
        None,
        None,
    ]:
        """Iterate over the rays, yielding a tuple of (x, y, z, l, m, n, wavenumber, power) for each ray."""
        for x, y, z, l, m, n, w, p in zip(
            self.x0, self.y0, self.z0, self.l0, self.m0, self.n0, self.wavenumber, self.power
        ):
            yield x, y, z, l, m, n, w, p

    def __len__(self) -> int:
        """Return the number of rays in the object."""
        return self.x0.m.size

    @staticmethod
    def from_array(arr: DoubleArrayTy) -> "ExplicitNscRays":
        """Construct from a NxM :class:`numpy.ndarray`.

        Parameters
        ----------
        arr : :class:`numpy.ndarray`
            A NxM array with columns as: x, y, z, l, m, n, and
            optionally wavenumber and power columns.

        Returns
        -------
        rays : :class:`.ExplicitNscRays`
            The rays object constructed from the array.
        """
        _, ncols = arr.shape
        if ncols < 6 or ncols > 8:
            raise ValueError(
                "Expected arr to be of shape Nx6, Nx7, or Nx8, with columns as"
                ": x,y,z,l,m,n, and optionally wavenumber and power"
            )

        return ExplicitNscRays(
            x0=arr[:, 0],
            y0=arr[:, 1],
            z0=arr[:, 2],
            l0=arr[:, 3],
            m0=arr[:, 4],
            n0=arr[:, 5],
            wavenumber=arr[:, 6] if ncols > 6 else 0,  # type: ignore
            power=arr[:, 7] if ncols > 7 else 1.0,
        )
