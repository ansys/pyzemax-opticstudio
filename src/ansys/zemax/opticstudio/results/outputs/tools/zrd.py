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

"""Result classes for ray database read operations."""

from collections import defaultdict
from dataclasses import dataclass
import logging
import math
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, overload
import weakref

import numpy as np
from pint.facets.plain import PlainUnit
from rich.progress import Progress

from .... import Quantity, Unit
from ...._typing import TypeVar
from ....enums.files import ZRDFormatType
from ....enums.tools import ToolType
from ....enums.tracing import RayStatus
from ....utilities._type_aliases import (
    AnyArrayTy,
    ComplexArrayTy,
    ComplexFloatArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    FloatArrayQuantityTy,
    FloatArrayTy,
    FloatQuantityTy,
    Int32ArrayTy,
    RealQuantityTy,
    StructArrayTy,
)
from ....utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ....utilities.refs import get_owning_opsys
from ....utilities.strings import quoted
from ....utilities.units import get_lens_units
from ..base import BaseExecMetadata
from .generic import ToolOutput
from .tracing import (
    RaySegmentCommon,
    StructuredMultiRayCollection,
    StructuredRaySegmentArray,
    T_Array,
    T_ArrayQuantity,
    T_ComplexArray,
)

if TYPE_CHECKING:
    from ....tools.zrd_reader import RayDatabaseReaderTool

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentBasic(RaySegmentCommon):
    """Basic segment data held by all ZRD formats."""

    xy_bin: np.int32
    """The xy bin of the ray segment."""
    lm_bin: np.int32
    """The lm bin of the ray segment."""

    _has_dbl_prec = False
    # Minimum number of bytes each segment can be in the ZRD file
    _min_nbytes_file: ClassVar[int] = 19


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentCompressed(ZRDRaySegmentBasic):
    """A segment of a ZRD file ray."""

    hit_face: np.int32
    """The face number of the object that the ray segment hit."""
    inside_of: np.int32
    """The object that the ray segment is inside of."""
    l: np.float32
    """The direction cosine along the x-axis of the ray segment."""
    m: np.float32
    """The direction cosine along the y-axis of the ray segment."""
    n: np.float32
    """The direction cosine along the z-axis of the ray segment."""
    ex: np.complex64
    """The x-component of the electric field of the ray segment."""
    ey: np.complex64
    """The y-component of the electric field of the ray segment."""
    ez: np.complex64
    """The z-component of the electric field of the ray segment."""
    path_length: FloatQuantityTy
    """The path length of the ray segment."""
    xnorm: np.float32
    """The x-component of the normal at the ray segment's intersection point."""
    ynorm: np.float32
    """The y-component of the normal at the ray segment's intersection point."""
    znorm: np.float32
    """The z-component of the normal at the ray segment's intersection point."""
    nr: np.float32
    """The refractive index at the ray segment's intersection point."""
    phase_init: FloatQuantityTy
    """The initial phase of the ray segment."""
    phase_of: FloatQuantityTy
    """The phase of the ray segment after propagation."""
    phase_at: FloatQuantityTy
    """The phase of the ray segment at the intersection point."""

    _has_dbl_prec = False
    _min_nbytes_file = 46


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentFull(ZRDRaySegmentBasic):
    """A segment of a ZRD file ray."""

    hit_face: np.int32
    """The face number of the object that the ray segment hit."""
    inside_of: np.int32
    """The object that the ray segment is inside of."""
    l: np.float64
    """The direction cosine along the x-axis of the ray segment."""
    m: np.float64
    """The direction cosine along the y-axis of the ray segment."""
    n: np.float64
    """The direction cosine along the z-axis of the ray segment."""
    ex: np.complex128
    """The x-component of the electric field of the ray segment."""
    ey: np.complex128
    """The y-component of the electric field of the ray segment."""
    ez: np.complex128
    """The z-component of the electric field of the ray segment."""
    path_length: DoubleQuantityTy
    """The path length of the ray segment."""
    xnorm: np.float64
    """The x-component of the normal at the ray segment's intersection point."""
    ynorm: np.float64
    """The y-component of the normal at the ray segment's intersection point."""
    znorm: np.float64
    """The z-component of the normal at the ray segment's intersection point."""
    nr: np.float64
    """The refractive index at the ray segment's intersection point."""
    phase_init: DoubleQuantityTy
    """The initial phase of the ray segment."""
    phase_of: DoubleQuantityTy
    """The phase of the ray segment after propagation."""
    phase_at: DoubleQuantityTy
    """The phase of the ray segment at the intersection point."""

    _has_dbl_prec = True
    _min_nbytes_file = 232


T_Segment = TypeVar("T_Segment", ZRDRaySegmentBasic, ZRDRaySegmentFull, ZRDRaySegmentCompressed)
T_ArrayQuantity = TypeVar("T_ArrayQuantity", FloatArrayQuantityTy, DoubleArrayQuantityTy)
T_Array = TypeVar("T_Array", FloatArrayTy, DoubleArrayTy)
T_ComplexArray = TypeVar("T_ComplexArray", ComplexFloatArrayTy, ComplexArrayTy)


class StructuredZRDSegmentData(StructuredRaySegmentArray[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray]):
    """A sub-class of a structured :class:`numpy.ndarray` representing ZRD basic segment data."""

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> np.void: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredZRDSegmentData[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray]": ... # noqa: E501
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredZRDSegmentData[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray]": ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["level", "parent", "hit_obj", "xy_bin", "lm_bin"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["x", "y", "z", "intensity", "path_length", "phase_init", "phase_of", "phase_at"]) -> T_ArrayQuantity: ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["status"]) -> AnyArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["hit_face", "inside_of"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["l", "m", "n", "xnorm", "ynorm", "znorm", "nr"]) -> T_Array: ...
    @overload
    def __getitem__(self, key: Literal["ex", "ey", "ez"]) -> T_ComplexArray: ...
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get the specific data in a named column, or all segment data at a given row / slice.

        Parameters
        ----------
        key : int | slice | array-like | {"level", "parent", "hit_obj", "status", "x", "y", "z",
            "intensity", "xy_bin", "lm_bin", "hit_face", "inside_of", "l", "m", "n",
            "xnorm", "ynorm", "znorm", "nr", "ex", "ey", "ez"}
            The index, slice, array of indices, or column name to access.

        Returns
        -------
        :class:`.StructuredZRDSegmentData` | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The data corresponding to the specified key.
        """
        return super().__getitem__(key)

    @property
    def level(self) -> Int32ArrayTy:
        """The segments' level data."""
        return self["level"]

    @property
    def parent(self) -> Int32ArrayTy:
        """The segments' parent data."""
        return self["parent"]

    @property
    def hit_obj(self) -> Int32ArrayTy:
        """The segments' hit object number data."""
        return self["hit_obj"]

    @property
    def status(self) -> AnyArrayTy:
        """The segments' ray status data."""
        return self["status"]

    @property
    def x(self) -> T_ArrayQuantity:
        """The segments' x coordinate data."""
        return self["x"]

    @property
    def y(self) -> T_ArrayQuantity:
        """The segments' y coordinate data."""
        return self["y"]

    @property
    def z(self) -> T_ArrayQuantity:
        """The segments' z coordinate data."""
        return self["z"]

    @property
    def intensity(self) -> T_ArrayQuantity:
        """The segments' intensity data."""
        return self["intensity"]

    @property
    def xy_bin(self) -> Int32ArrayTy:
        """The segments' x,y bin data."""
        return self["xy_bin"]

    @property
    def lm_bin(self) -> Int32ArrayTy:
        """The segments' l,m bin data."""
        return self["lm_bin"]

    @property
    def hit_face(self) -> Int32ArrayTy:
        """The segments' hit face number data."""
        if self.only_basic:
            raise AttributeError("hit_face is not available in basic segment data")
        return self["hit_face"]

    @property
    def inside_of(self) -> Int32ArrayTy:
        """The segments' inside of object number data."""
        if self.only_basic:
            raise AttributeError("inside_of is not available in basic segment data")
        return self["inside_of"]

    @property
    def l(self) -> T_Array:
        """The segments' l direction cosine data."""
        if self.only_basic:
            raise AttributeError("l is not available in basic segment data")
        return self["l"]

    @property
    def m(self) -> T_Array:
        """The segments' m direction cosine data."""
        if self.only_basic:
            raise AttributeError("m is not available in basic segment data")
        return self["m"]

    @property
    def n(self) -> T_Array:
        """The segments' n direction cosine data."""
        if self.only_basic:
            raise AttributeError("n is not available in basic segment data")
        return self["n"]

    @property
    def ex(self) -> T_ComplexArray:
        """The segments' electric field data in x-direction."""
        if self.only_basic:
            raise AttributeError("ex is not available in basic segment data")
        return self["ex"]

    @property
    def ey(self) -> T_ComplexArray:
        """The segments' electric field data in y-direction."""
        if self.only_basic:
            raise AttributeError("ey is not available in basic segment data")
        return self["ey"]

    @property
    def ez(self) -> T_ComplexArray:
        """The segments' electric field data in z-direction."""
        if self.only_basic:
            raise AttributeError("ez is not available in basic segment data")
        return self["ez"]

    @property
    def path_length(self) -> T_ArrayQuantity:
        """The segments' path length length data."""
        if self.only_basic:
            raise AttributeError("path_length is not available in basic segment data")
        return self["path_length"]

    @property
    def xnorm(self) -> T_Array:
        """The segments' x-norm data."""
        if self.only_basic:
            raise AttributeError("xnorm is not available in basic segment data")
        return self["xnorm"]

    @property
    def ynorm(self) -> T_Array:
        """The segments' y-norm data."""
        if self.only_basic:
            raise AttributeError("ynorm is not available in basic segment data")
        return self["ynorm"]

    @property
    def znorm(self) -> T_Array:
        """The segments' z-norm data."""
        if self.only_basic:
            raise AttributeError("znorm is not available in basic segment data")
        return self["znorm"]

    @property
    def nr(self) -> T_Array:
        """The segments refractive index data."""
        if self.only_basic:
            raise AttributeError("nr is not available in basic segment data")
        return self["nr"]

    @property
    def phase_init(self) -> T_ArrayQuantity:
        """The segments' initial phase data."""
        if self.only_basic:
            raise AttributeError("phase_init is not available in basic segment data")
        return self["phase_init"]

    @property
    def phase_of(self) -> T_ArrayQuantity:
        """The segments' phase of data."""
        if self.only_basic:
            raise AttributeError("phase_of is not available in basic segment data")
        return self["phase_of"]

    @property
    def phase_at(self) -> T_ArrayQuantity:
        """The segments' phase at data."""
        if self.only_basic:
            raise AttributeError("phase_at is not available in basic segment data")
        return self["phase_at"]

    @property
    def only_basic(self) -> bool:
        """Whether this segment data only holds basic segment data."""
        return self._segment_dataclass is ZRDRaySegmentBasic


_ZRDSegmentDataBasic = StructuredZRDSegmentData[
    ZRDRaySegmentBasic, FloatArrayQuantityTy, FloatArrayTy, ComplexFloatArrayTy
]
_ZRDSegmentDataCompressed = StructuredZRDSegmentData[
    ZRDRaySegmentCompressed, FloatArrayQuantityTy, FloatArrayTy, ComplexFloatArrayTy
]
_ZRDSegmentDataFull = StructuredZRDSegmentData[ZRDRaySegmentFull, DoubleArrayQuantityTy, DoubleArrayTy, ComplexArrayTy]


class StructuredZRDBasicRayData(StructuredMultiRayCollection[_ZRDSegmentDataBasic, ZRDRaySegmentBasic]):
    """A wrapper around a structured :class:`numpy.ndarray` holding basic ZRD ray data."""

    segment_array_type = _ZRDSegmentDataBasic
    segment_type = ZRDRaySegmentBasic


class StructuredZRDCompressedFullRayData(
    StructuredMultiRayCollection[_ZRDSegmentDataCompressed, ZRDRaySegmentCompressed]
):
    """A wrapper around a structured :class:`numpy.ndarray` holding compressed/full ZRD ray data."""

    segment_array_type = _ZRDSegmentDataCompressed
    segment_type = ZRDRaySegmentCompressed


class StructuredZRDFullRayData(StructuredMultiRayCollection[_ZRDSegmentDataFull, ZRDRaySegmentFull]):
    """A wrapper around a structured :class:`numpy.ndarray` holding full ZRD ray data."""

    segment_array_type = _ZRDSegmentDataFull
    segment_type = ZRDRaySegmentFull


_Ty_StructuredZRDRayData = StructuredZRDBasicRayData | StructuredZRDCompressedFullRayData | StructuredZRDFullRayData


@dataclass(frozen=True, eq=False)
class ZRDReaderExecMetadata(BaseExecMetadata):
    """ZRD Results Reader tool execution metadata."""

    zrd_file: Path
    """Path to the ZRD file from which rays are being read."""
    zrd_file_size: RealQuantityTy
    """Size of the ZRD file being read."""
    zrd_format: ZRDFormatType
    """Format of the ZRD file being read."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "zrd_file": "ZRD File",
        "zrd_file_size": "ZRD File Size",
        "zrd_format": "ZRD Format",
    }

    _value_formatter = {
        **BaseExecMetadata._value_formatter,
        "zrd_file": quoted,
        "zrd_file_size": "~#P",
    }


class ZRDResultsReader(ToolOutput[ZRDReaderExecMetadata]):
    """A results object from execution of :meth:`.RayDatabaseReaderTool.run`."""

    def __init__(
        self,
        TheResults,
        metadata: ZRDReaderExecMetadata,
        owner,
        *args,
        **kwargs,
    ):
        """Initialize the ZRD results reader from the underlying results object."""
        super().__init__(ToolType.RayDatabaseReader, metadata, *args, **kwargs)
        self.__owner = weakref.ref(owner)

        self.__TheResults = TheResults

        self.__num_rays_read: int = 0
        self.__median_segs_per_ray: int = 10

        opsys = get_owning_opsys(self)
        lens_units = get_lens_units(opsys)
        source_units = opsys.system_data.units.source_units
        self.__units_map: dict[str, PlainUnit] = {
            "x": lens_units,
            "y": lens_units,
            "z": lens_units,
            "intensity": source_units,
            "path_length": lens_units,
            "phase_init": Unit("deg"),
            "phase_of": Unit("deg"),
            "phase_at": Unit("deg"),
        }

        self.__gathered: defaultdict[
            str, list[_ZRDSegmentDataFull | _ZRDSegmentDataCompressed | _ZRDSegmentDataBasic]
        ] = defaultdict(list)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "ZRD Reader Tool Execution"

    @property
    def num_rays_read(self) -> int:
        """Number of rays read from the ZRD file so far."""
        return self.__num_rays_read

    @property
    @raise_if_owner_destroyed("ZRD reader tool", "results reader")
    def owner(self) -> "RayDatabaseReaderTool":
        """The :class:`.RayDatabaseReaderTool` which owns this ray."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    @raise_if_disconnected
    def TheResults(self):
        """The underlying ZRD reader results object.

        Type: ``ZOSAPI.Tools.RayTrace.IZRDReaderResults``
        """
        return self.__TheResults

    def __get_segment_dataclass(self):
        match self.metadata.zrd_format:
            case ZRDFormatType.UncompressedFullData:
                return ZRDRaySegmentFull
            case ZRDFormatType.CompressedFullData:
                return ZRDRaySegmentCompressed
            case ZRDFormatType.CompressedBasicData:
                return ZRDRaySegmentBasic

    def __read_ray_into_array_basic(self, Results, arr: StructArrayTy, idx: int):
        num_segs: int = Results.NumSegments
        if num_segs > 0:
            if idx + num_segs > arr.size:
                initial_size = arr.size
                arr.resize(arr.size + 10 * num_segs, refcheck=False)
                logger.debug("Resized reading array from %d to %d", initial_size, arr.size)

            seg_idx = 0
            while seg_data := Results.ReadNextSegmentFull():
                (
                    success,
                    level,
                    parent,
                    obj,
                    _,  # hit face not stored
                    _,  # inside of not stored
                    status,
                    x,
                    y,
                    z,
                    # l,m,n not stored
                    _,
                    _,
                    _,
                    # E-field data not stored
                    _,
                    _,
                    _,
                    _,
                    _,
                    _,
                    intensity,
                    _,  # path length not stored
                    xybin,
                    lmbin,
                    # {x,y,z}norm, nr, phases not stored
                    _,
                    _,
                    _,
                    _,
                    _,
                    _,
                    _,
                    # Unpack any extras into an unused list, allowing this reading code to still
                    # work if more data are added to the ZRD segment struct in the core application
                    *_,
                ) = seg_data
                if not success:
                    break

                arr[idx + seg_idx] = (
                    level,
                    parent,
                    obj,
                    RayStatus(int(status)),
                    x,
                    y,
                    z,
                    intensity,
                    xybin,
                    lmbin,
                )
                seg_idx += 1

        self.__num_rays_read += 1
        return num_segs

    def __read_ray_into_array_full(self, Results, arr: StructArrayTy, idx: int):
        num_segs: int = Results.NumSegments
        if num_segs > 0:
            if idx + num_segs > arr.size:
                initial_size = arr.size
                arr.resize(arr.size + 10 * num_segs, refcheck=False)
                logger.debug("Resized reading array from %d to %d", initial_size, arr.size)

            seg_idx = 0
            while seg_data := Results.ReadNextSegmentFull():
                (
                    success,
                    level,
                    parent,
                    obj,
                    face,
                    inside,
                    status,
                    x,
                    y,
                    z,
                    l,
                    m,
                    n,
                    exr,
                    exi,
                    eyr,
                    eyi,
                    ezr,
                    ezi,
                    intensity,
                    path_length,
                    xybin,
                    lmbin,
                    xnorm,
                    ynorm,
                    znorm,
                    nr,
                    start_phase,
                    phase_of,
                    phase_at,
                    # Unpack any extras into an unused list, allowing this reading code to still
                    # work if more data are added to the ZRD segment struct in the core application
                    *_,
                ) = seg_data
                if not success:
                    break

                arr[idx + seg_idx] = (
                    level,
                    parent,
                    obj,
                    RayStatus(int(status)),
                    x,
                    y,
                    z,
                    intensity,
                    xybin,
                    lmbin,
                    face,
                    inside,
                    l,
                    m,
                    n,
                    exr + 1j * exi,
                    eyr + 1j * eyi,
                    ezr + 1j * ezi,
                    path_length,
                    xnorm,
                    ynorm,
                    znorm,
                    nr,
                    start_phase,
                    phase_of,
                    phase_at,
                )
                seg_idx += 1

        self.__num_rays_read += 1
        return num_segs

    def combine_gathered(self, group: str = "*"):
        """Concatenate the gathered ZRD data in `group` into a single structured data container.

        .. note::

            The group list will be cleared after the data are concatenated.

        Parameters
        ----------
        group : str
            Name of the group to concatenate.

            Default: "*"

        Returns
        -------
        out : :class:`.StructuredZRDSegmentBasicData` | :class:`.StructuredZRDSegmentData`
            The combined data.
        """
        from ....utilities.zrd import concatenate

        grp = self.__gathered[group]
        data = concatenate(grp)
        grp.clear()
        return data

    def gather(
        self,
        arr: _ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull,
        group: str = "*",
        copy: bool = True,
    ) -> int:
        """Append the structured ZRD data block `arr` to an internal list of the given `group`.

        This should be used to collect segment data that you are interested in, for example after
        filtering and processing it, whilst reading a large ZRD file via the pattern described
        in :meth:`.ZRDResultsReader.read`. You can then concatenate these data into single
        structured container via :meth:`.ZRDResultsReader.retrieve_gathered` once done reading.

        Parameters
        ----------
        arr : :class:`.StructuredZRDSegmentBasicData` | :class:`.StructuredZRDSegmentData`
            A structured ZRD data object.

        group : str
            Name of the group to append these data to.

            Default: "*"

        copy : bool
            Whether to append a copy of `arr`. It is recommended to keep this set to ``True`` for
            technical reasons associated with the way Python handles garbage collection and the
            implications of this for ZRD reading loops.

            Default: True

        Returns
        -------
        num : int
            The number of gathered data blocks added so far to the group (including `arr`).
        """
        if copy:
            arr = arr.copy()
        grp = self.__gathered[group]
        grp.append(arr)
        return len(grp)

    def read(
        self, block_size: ConvertableToRealScalarQuantityTy, show_progress: bool = True
    ) -> _Ty_StructuredZRDRayData:
        """Read at most `block_size` rays / bytes from the ZRD file.

        There are two possible modes of this method:

        1. Maximum rays: when `block_size` is specified as an integer, this
           method will read at most `block_size` rays from the file. If there
           are less than `block_size` rays remaining then only those rays will
           be read, and a log message will notify of this.

        2. Approx. maximum bytes: when `block_size` is a :class:`pint.Quantity`
           with units of memory size, this method will read approximately at
           most `block_size` bytes from the file. This is approximate as there
           is currently no way of telling how many segments a ray has until we
           read it, so there may be a slight overflow of this limit.

        .. hint::

            This method can be extremely useful for reading and processing very
            large ZRD files in chunks, where :meth:`.ZRDResultsReader.read_all`
            would otherwise require too much memory.

            A typical example of this follows:

            .. code:: python

                # Run a NSC Ray Trace, producing a ZRD file with default name
                with opsys.tools.run_nsc_ray_trace(rayfile=True).open_zrd() as zrd_handler:
                    # Read the ZRD file 1E4 rays at a time
                    while ray_block := zrd_handler.read(block_size=10000):
                        segs = ray_block.data # get segment data for all 1E4 rays as one block

                        # Create a filtered block of segment data using conditional indexing, e.g.:
                        filtered_segs = segs[
                            (segs["intensity"] > 1e-8) &
                            (np.angle(seg["ex"], deg=True) > 90.0) &
                            (np.angle(segs["ey"], deg=True) > 90.0) &
                        ]

                        # Append this filtered block to an internal list...
                        zrd_handler.gather(filtered_segs)

                    # ... and combine these into one block with:
                    data = zrd_handler.combine_gathered()

            This is then exactly equivalent (in terms of the resulting data) to:

            .. code:: python

                segs = opsys.tools.run_nsc_ray_trace(rayfile=True).read_all_rays().data

                data = segs[
                    (segs["intensity"] > 1e-8) &
                    (np.angle(segs["ex"], deg=True) > 90.0) &
                    (np.angle(segs["ey"], deg=True) > 90.0) &
                ]

            But much more suitable for very large files as the latter requires loading all the
            ray data into memory at once, whilst the former only loads, in this case, 1E4 rays
            into memory at a time.

        Parameters
        ----------
        block_size : int | :class:`pint.Quantity` | str
            Either the number of rays (specified as an integer) to read, or
            a :class:`pint.Quantity` (or str that converts to a quantity)
            with units of memory size (kB, MB, bits, etc.).

        show_progress : bool
            Whether to show a progress bar during reading.

            Default: True

        Returns
        -------
        data : :class:`.StructuredMultiRayCollection`
            An object containing the ray data read in from this call.

        Examples
        --------
        Read a ZRD file in blocks of 1E5 rays:

        .. code:: python

            with opsys.tools.open_zrd_reader() as zrd_reader:
                zrd_reader.zrd_file = "big_file.ZRD"

                zrd = zrd_reader.run()
                while ray_data := zrd.read(block_size=int(1e5)):
                    # process ray_data

        Run a NSC Ray Trace then read the resulting ZRD file in blocks of 10 MB:

        .. code:: python

            with opsys.tools.run_nsc_ray_trace(rayfile=True).open_zrd() as zrd:
                while ray_data := zrd.read(block_size="10 MB"):
                    # process ray_data
        """
        Results = self.TheResults
        dclass = self.__get_segment_dataclass()
        num_segs_per_ray = []
        wavelengths = []

        if isinstance(block_size, str):
            block_size = Quantity(block_size)
        if isinstance(block_size, Quantity):
            if block_size.to_base_units().u != Unit("bit") or block_size.m <= 0:
                raise ValueError(
                    f"block_size argument must be a positive integer (number of rays mode) or a "
                    "Quantity, or str converting to Quantity, with positive memory size units."
                )

            file_size_bytes = Quantity(self.metadata.zrd_file.stat().st_size, "byte")
            block_size_bytes = block_size.to("byte")
            if block_size_bytes > file_size_bytes:
                block_size_bytes = file_size_bytes
                logger.warning(
                    f"Specified block_size ({block_size:~#P}) is larger than the size of the "
                    f"ZRD file ({file_size_bytes:~#P}). Automatically capping block_size to this."
                )

            bytes_per_seg = dclass._min_nbytes_file
            if block_size_bytes.m < bytes_per_seg:
                max_segs_to_read = 1
                logger.warning(
                    f"Specified block_size ({block_size:~#P}) is less than the size of one "
                    f"segment ({Quantity(bytes_per_seg, 'byte'):~#P}). Defaulting to reading "
                    "a single ray."
                )
            else:
                max_segs_to_read = int(math.ceil(block_size_bytes.m / bytes_per_seg))

            arr = np.zeros(max_segs_to_read, dtype=dclass.get_dtype(quantity_as_float=True))
            logger.debug(
                f"Allocated reading array with {arr.size} elements, given that "
                f"block_size = {block_size:~#P} and min. bytes per seg = {bytes_per_seg}"
            )

            num_segs_read = 0
            with Progress(transient=True, disable=not show_progress) as bar:
                if not self.num_rays_read and block_size_bytes >= file_size_bytes:
                    task_descr = f"Reading all rays from file: '{self.metadata.zrd_file}'"
                else:
                    task_descr = (
                        f"Reading ~{block_size:~#P} at ray {self.num_rays_read + 1} "
                        f"from file: '{self.metadata.zrd_file}'"
                    )
                task = bar.add_task(task_descr, total=max_segs_to_read)

                if self.metadata.zrd_format == ZRDFormatType.CompressedBasicData:
                    while Results.ReadNextRay():
                        if num_segs := self.__read_ray_into_array_basic(Results, arr, num_segs_read):
                            num_segs_read += num_segs
                            num_segs_per_ray.append(num_segs)
                            wavelengths.append(Results.WlUM)
                            bar.advance(task, advance=num_segs)

                        if num_segs_read >= max_segs_to_read:
                            break
                else:
                    while Results.ReadNextRay():
                        if num_segs := self.__read_ray_into_array_full(Results, arr, num_segs_read):
                            num_segs_read += num_segs
                            num_segs_per_ray.append(num_segs)
                            wavelengths.append(Results.WlUM)
                            bar.advance(task, advance=num_segs)

                        if num_segs_read >= max_segs_to_read:
                            break
        else:
            if not isinstance(block_size, numbers.Integral) or block_size <= 0:
                raise ValueError(
                    f"block_size argument must be a positive integer (number of rays mode) or a "
                    "Quantity, or str converting to Quantity, with positive memory size units."
                )
            block_size = int(block_size)
            initial_num_read = self.num_rays_read

            arr = np.zeros(
                block_size * self.__median_segs_per_ray,
                dtype=dclass.get_dtype(quantity_as_float=True),
            )
            logger.debug(
                "Allocated reading array with %d elements, given that " "block_size = %d rays and median segments = %d",
                arr.size,
                block_size,
                self.__median_segs_per_ray,
            )

            num_segs_read = 0
            with Progress(transient=True, disable=not show_progress) as bar:
                task = bar.add_task(
                    f"Reading rays [{initial_num_read + 1}, {initial_num_read + block_size}] "
                    f"from ZRD file: '{self.metadata.zrd_file}'",
                    total=block_size,
                )

                if self.metadata.zrd_format == ZRDFormatType.CompressedBasicData:
                    while Results.ReadNextRay():
                        if num_segs := self.__read_ray_into_array_basic(Results, arr, num_segs_read):
                            num_segs_read += num_segs
                            num_segs_per_ray.append(num_segs)
                            wavelengths.append(Results.WlUM)

                        bar.advance(task)
                        if self.__num_rays_read - initial_num_read == block_size:
                            break
                else:
                    while Results.ReadNextRay():
                        if num_segs := self.__read_ray_into_array_full(Results, arr, num_segs_read):
                            num_segs_read += num_segs
                            num_segs_per_ray.append(num_segs)
                            wavelengths.append(Results.WlUM)

                        bar.advance(task)
                        if self.__num_rays_read - initial_num_read == block_size:
                            break

                if num_read := self.__num_rays_read - initial_num_read:
                    if num_read < block_size:
                        logger.info(
                            "Read %d rays, instead of specified block_size %d, as reached end of file.",
                            self.__num_rays_read - initial_num_read,
                            block_size,
                        )

        if num_segs_read != arr.size:
            initial_size = arr.size
            arr.resize(num_segs_read, refcheck=False)
            logger.debug("Resized final reading array from %d to %d", initial_size, arr.size)
        if num_segs_read:  # compute median segments to help make future calls here more efficient
            self.__median_segs_per_ray = int(np.median(num_segs_per_ray))

        num_segs_per_ray = np.array(num_segs_per_ray)
        wavelengths = Quantity(np.array(wavelengths), "um")
        if num_segs_per_ray.size:
            logger.info(
                "Successfully read %d rays from file: '%s'",
                num_segs_per_ray.size,
                self.metadata.zrd_file,
            )

        match self.metadata.zrd_format:
            case ZRDFormatType.CompressedBasicData:
                arrcls = StructuredZRDBasicRayData
            case ZRDFormatType.CompressedFullData:
                arrcls = StructuredZRDCompressedFullRayData
            case ZRDFormatType.UncompressedFullData:
                arrcls = StructuredZRDFullRayData

        return arrcls(arr, num_segs_per_ray, wavelengths, self.__units_map.copy())

    def read_all(self, show_progress: bool = True) -> _Ty_StructuredZRDRayData:
        """Read all the rays from the ZRD file into a :class:`.StructuredMultiRayCollection` instance.

        .. warning::

            This will attempt to read *all* the rays into memory at once. If the ZRD file is very
            large then this may fail or result in a degradation in system performance.

            Consider using :meth:`.ZRDResultsReader.read` instead for very large files, where you
            can specify the number of rays or amount of memory to read per call to this method.

        Parameters
        ----------
        show_progress : bool
            Whether to show a progress bar during reading.

            Default: True

        Returns
        -------
        data : :class:`.StructuredMultiRayCollection`
            An object containing all the ray data.
        """
        return self.read(Quantity(self.metadata.zrd_file.stat().st_size, "byte"), show_progress=show_progress)
