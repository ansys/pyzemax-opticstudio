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
from typing import TYPE_CHECKING, Generator, Literal, Union
import warnings

import numpy as np

from ..enums.files import ZRDFormatType
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    IntArrayTy,
    RealArrayQuantityTy,
    RealArrayTy,
    RealFlexTy,
    RealMaybeArrayTy,
    RealQuantityTy,
)
from ..utilities.misc import has_path
from ..utilities.units import array_lens_quantity, lens_quantity, to_array_quantity

if TYPE_CHECKING:
    from ..nsc_objects.nscobj import NscObject


@dataclass(init=False)
class ZRDFileOption:
    """Dataclass representing a ZRD file output to be used with :class:`.NscRayTraceTool`."""

    filename: str | None
    """Name of the ZRD file (not including the path)."""
    format_type: ZRDFormatType
    """Format type of the ZRD file."""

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
        """Initialize from optional filename and format type of ZRD data.

        Parameters
        ----------
        filename : str | None
            Name of the ZRD file (not including the path).

        format_type : ZRDFormatType | {"UFD", "CBD", "CFD",
            "UncompressedFullData", "CompressedBasicData", "CompressedFullData"}

            Format type of the ZRD file.

            Default: ZRDFormatType.CompressedFullData
        """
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
    """Name of the source file (not including the path)."""
    object_num: int
    """Object number at which rays are saved."""

    _default_fmt = ".tm25ray"

    def __init__(self, filename: str | Path, object_num: Union["NscObject", str, int]):
        """Initialize from filename and object number to save rays at.

        Parameters
        ----------
        filename : str | pathlib.Path
            Name of the source file (not including the path).

        object_num : :class:`.NscObject` | str | int
            The object to analyse.

            This can be given as:
                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens"), this will be resolved
                  via :attr:`.ZOS.primary_system` lookup
                - an integer object number (1-based indexing)
        """
        from ..nsc_objects.nscobj import NscObject

        if has_path(filename):
            raise ValueError()

        if isinstance(object_num, NscObject):
            object_num = object_num.number
        elif isinstance(object_num, str):
            from ..launcher import get_zos

            object_num = get_zos().primary_system.infer_as("nsc")[object_num].number
        self.object_num = int(object_num)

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


@dataclass(init=False)
class ExplicitNscRays:
    """Ray starting global coordinates and direction cosines for NSC tracing."""

    x0: RealArrayQuantityTy
    """Starting x global coordinates of rays."""
    y0: RealArrayQuantityTy
    """Starting y global coordinates of rays."""
    z0: RealArrayQuantityTy
    """Starting z global coordinates of rays."""
    l0: RealArrayTy
    """Starting l direction cosines of rays."""
    m0: RealArrayTy
    """Starting m direction cosines of rays."""
    n0: RealArrayTy
    """Starting n direction cosines of rays."""
    wavenumber: IntArrayTy
    """Wavelength number (corresponding to the :class:`.SystemWavelengths`) of each ray.

    Values of zero result in randomized wavelength selection from the system wavelengths. Any negative
    values will translate to the :attr:`.SystemWavelengths.primary` wavelength of the system.
    """
    power: RealArrayQuantityTy
    """Power of each ray."""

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
        self.x0 = array_lens_quantity(x0)
        self.y0 = array_lens_quantity(y0)
        self.z0 = array_lens_quantity(z0)
        self.l0 = np.atleast_1d(l0)
        self.m0 = np.atleast_1d(m0)
        self.n0 = np.atleast_1d(n0)

        nrays = self.x0.m.size

        if isinstance(wavenumber, int):
            wavenumber = np.full(nrays, wavenumber, dtype=int)
        else:
            wavenumber = np.atleast_1d(wavenumber).astype(int)
        self.wavenumber = wavenumber

        self.power = to_array_quantity(power, "W")
        if self.power.m.size == 1:
            self.power = to_array_quantity(np.full(nrays, self.power.m.item()), self.power.u)

        self._check_shapes()

    def _check_shapes(self) -> int:
        """Check that all arrays have the same shape."""
        # fmt: off
        shapes = [
            self.x0.m.shape, self.y0.m.shape, self.z0.m.shape,
            self.l0.shape, self.m0.shape, self.n0.shape,
            self.wavenumber.shape, self.power.m.shape,
        ]
        # fmt: on
        if any(len(s) != 1 for s in shapes):
            raise ValueError("All arrays must be 1D, but got shapes: " + str(shapes))

        if len(set(shapes)) > 1:
            raise ValueError("All arrays must have the same shape, but got shapes: " + str(shapes))

        return len(self)

    def __iter__(self) -> Generator[
        tuple[RealQuantityTy, RealQuantityTy, RealQuantityTy, float, float, float, int, RealQuantityTy],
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
    def from_array(arr: RealArrayTy) -> "ExplicitNscRays":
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
            wavenumber=arr[:, 6].astype(int) if ncols > 6 else 0,
            power=arr[:, 7] if ncols > 7 else 1.0,
        )

    @classmethod
    def make(cls, nrays: int) -> "ExplicitNscRays":
        """Construct a rays object with all zeros and default values.

        Parameters
        ----------
        nrays : int
            The number of rays to create.

        Returns
        -------
        rays : :class:`.ExplicitNscRays`
            A rays object with all zeros for positions and direction cosines, zeros for
            wavenumber (resulting in randomized wavelength selection), and ones for power.
        """
        return cls(
            x0=np.zeros(nrays),
            y0=np.zeros(nrays),
            z0=np.zeros(nrays),
            l0=np.zeros(nrays),
            m0=np.zeros(nrays),
            n0=np.zeros(nrays),
            wavenumber=np.zeros(nrays, dtype=int),
            power=np.ones(nrays),
        )

    def with_primary_wavelength(self, copy: bool = False) -> "ExplicitNscRays":
        """Return the rays object with all wavenumbers set to the primary wavelength.

        Parameters
        ----------
        copy : bool
            Whether to return a copy of the rays object.

            Default: False

        Returns
        -------
        rays : :class:`.ExplicitNscRays`
            The rays object with all wavenumbers set to the primary wavelength.
        """
        if copy:
            return ExplicitNscRays(
                x0=self.x0,  # type: ignore
                y0=self.y0,  # type: ignore
                z0=self.z0,  # type: ignore
                l0=self.l0,
                m0=self.m0,
                n0=self.n0,
                wavenumber=-1 * np.ones_like(self.wavenumber),
                power=self.power,  # type: ignore
            )
        self.wavenumber = -1 * np.ones_like(self.wavenumber)
        return self

    def with_randomized_positions(
        self,
        x_lim: tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy] | None = None,
        y_lim: tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy] | None = None,
        z_lim: tuple[ConvertableToRealScalarQuantityTy, ConvertableToRealScalarQuantityTy] | None = None,
        copy: bool = False,
    ) -> "ExplicitNscRays":
        """Return a copy of the rays with all positions randomized in the given limits.

        Parameters
        ----------
        x_lim : tuple | None
            The lower and upper limits for the x positions. If None, no randomization is done for x.

            Default: None

        y_lim : tuple | None
            The lower and upper limits for the y positions. If None, no randomization is done for y.

            Default: None

        z_lim : tuple | None
            The lower and upper limits for the z positions. If None, no randomization is done for z.

            Default: None

        copy : bool
            Whether to return a copy of the rays object.

            Default: False

        Returns
        -------
        rays : :class:`.ExplicitNscRays`
            The rays object with all positions randomized.
        """
        nrays = len(self)
        x0 = self.x0.m.copy()
        y0 = self.y0.m.copy()
        z0 = self.z0.m.copy()

        if x_lim is not None:
            xmin = lens_quantity(x_lim[0])
            xmax = lens_quantity(x_lim[1])
            x0 = np.random.uniform(xmin.m, xmax.m, size=nrays)
        if y_lim is not None:
            ymin = lens_quantity(y_lim[0])
            ymax = lens_quantity(y_lim[1])
            y0 = np.random.uniform(ymin.m, ymax.m, size=nrays)
        if z_lim is not None:
            zmin = lens_quantity(z_lim[0])
            zmax = lens_quantity(z_lim[1])
            z0 = np.random.uniform(zmin.m, zmax.m, size=nrays)

        if copy:
            return ExplicitNscRays(
                x0=x0,
                y0=y0,
                z0=z0,
                l0=self.l0,
                m0=self.m0,
                n0=self.n0,
                wavenumber=self.wavenumber,
                power=self.power,  # type: ignore
            )
        self.x0 = to_array_quantity(x0, self.x0.u)
        self.y0 = to_array_quantity(y0, self.y0.u)
        self.z0 = to_array_quantity(z0, self.z0.u)
        return self

    def with_randomized_directions(
        self,
        which: Literal["lmn", "lm", "ln", "mn", "l", "m", "n"] = "lmn",
        copy: bool = False,
    ) -> "ExplicitNscRays":
        """Return a copy of the rays with all direction cosines randomized in the interval [-1, 1].

        Parameters
        ----------
        which : str
            Which direction cosines to randomize. Options are:
            - "lmn": randomize all direction cosines (default)
            - "lm": randomize l and m direction cosines
            - "ln": randomize l and n direction cosines
            - "mn": randomize m and n direction cosines
            - "l": randomize l direction cosines only
            - "m": randomize m direction cosines only
            - "n": randomize n direction cosines only

            Default: "lmn"

        copy : bool
            Whether to return a copy of the rays object.

            Default: False

        Returns
        -------
        rays : :class:`.ExplicitNscRays`
            The rays object with all direction cosines randomized.
        """
        nrays = len(self)
        lmn = np.random.normal(size=(nrays, 3))
        lmn /= np.linalg.norm(lmn, axis=1)[:, np.newaxis]

        l0 = self.l0
        m0 = self.m0
        n0 = self.n0
        if "l" in which:
            l0 = lmn[:, 0]
        if "m" in which:
            m0 = lmn[:, 1]
        if "n" in which:
            n0 = lmn[:, 2]

        if copy:
            return ExplicitNscRays(
                x0=self.x0,  # type: ignore
                y0=self.y0,  # type: ignore
                z0=self.z0,  # type: ignore
                l0=l0,
                m0=m0,
                n0=n0,
                wavenumber=self.wavenumber,
                power=self.power,  # type: ignore
            )
        self.l0 = l0
        self.m0 = m0
        self.n0 = n0
        return self
