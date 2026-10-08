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

"""Common results containers for ray tracing results."""

from dataclasses import dataclass, fields
import numbers
from typing import Callable, ClassVar, Generic, Literal, Optional, Sequence, Type, cast, overload

import numpy as np
from pint.facets.plain import PlainUnit

from .... import Quantity
from ...._typing import TypeVar
from ....enums.tracing import RayStatus
from ....utilities._type_aliases import (
    AnyArrayTy,
    BooleanArrayTy,
    ComplexArrayTy,
    ComplexFloatArrayTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    FloatArrayQuantityTy,
    FloatArrayTy,
    FloatPQuantityTy,
    FloatQuantityTy,
    Int32ArrayTy,
    Int64ArrayTy,
    StructArrayTy,
)
from ....utilities.arrays import rich_tabulate_array
from ....utilities.data import BaseFrozenData
from ....utilities.units import to_quantity


@dataclass(frozen=True, eq=False)
class RaySegmentCommon(BaseFrozenData):
    """Basic segment data held by all rays."""

    level: np.int32
    """The hierarchical level of the ray segment."""
    parent: np.int32
    """The parent segment index of the ray segment."""
    hit_obj: np.int32
    """The object number that the ray segment hit."""
    status: RayStatus
    """The status of the ray segment."""
    x: FloatPQuantityTy
    """The x-coordinate of the ray segment."""
    y: FloatPQuantityTy
    """The y-coordinate of the ray segment."""
    z: FloatPQuantityTy
    """The z-coordinate of the ray segment."""
    intensity: FloatPQuantityTy
    """The intensity of the ray segment."""

    # Whether the float values are single or double precision
    _has_dbl_prec: ClassVar[bool] = True

    @classmethod
    def get_dtype(cls, quantity_as_float: bool = False) -> np.dtype:
        """Make a :class:`numpy.dtype` object holding type information for each field.

        Parameters
        ----------
        quantity_as_float : bool
            If set to True then any fields which are of type :class:`.Quantity`
            will be interpreted as having type ``float`` instead of ``object``.

            Default: False

        Returns
        -------
        dtype : :class:`numpy.dtype`
            The dtype object representing field names with their types.
        """
        qtypes = (FloatPQuantityTy, FloatQuantityTy, DoubleQuantityTy)
        return np.dtype(
            [
                (
                    f.name,
                    (
                        (np.float64 if cls._has_dbl_prec else np.float32)
                        if quantity_as_float and f.type in qtypes
                        else f.type
                    ),
                )
                for f in fields(cls)
            ]
        )


T_Segment = TypeVar("T_Segment", bound=RaySegmentCommon)
T_ArrayQuantity = TypeVar("T_ArrayQuantity", FloatArrayQuantityTy, DoubleArrayQuantityTy)
T_Array = TypeVar("T_Array", FloatArrayTy, DoubleArrayTy)
T_ComplexArray = TypeVar("T_ComplexArray", ComplexFloatArrayTy, ComplexArrayTy)


class StructuredRaySegmentArray(  # pyright: ignore[reportGeneralTypeIssues]
    Generic[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray],
    np.ndarray,
):
    """A sub-class of a structured :class:`numpy.ndarray` representing collections of ray segment data."""

    def __new__(cls, input_array: StructArrayTy, segment_type: type[T_Segment], units_map: dict[str, PlainUnit]):
        """Construct the structured data."""
        obj = np.asarray(input_array, copy=False).view(cls)
        obj._units_map = units_map
        obj._segment_dataclass = segment_type
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            self._units_map: dict[str, PlainUnit] = getattr(obj, "_units_map", dict())
            self._segment_dataclass: type[T_Segment] = getattr(
                obj, "_segment_dataclass", RaySegmentCommon
            )  # pyright: ignore[reportAttributeAccessIssue]

    # fmt: off
    @overload
    def __getitem__(self, key: int) -> np.void: ...
    @overload
    def __getitem__(self, key: slice) -> "StructuredRaySegmentArray[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray]": ... # noqa: E501
    @overload
    def __getitem__(self, key: AnyArrayTy) -> "StructuredRaySegmentArray[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray]": ... # noqa: E501
    @overload
    def __getitem__(self, key: Literal["level", "parent", "hit_obj"]) -> Int32ArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["status"]) -> AnyArrayTy: ...
    @overload
    def __getitem__(self, key: Literal["x", "y", "z", "intensity"]) -> T_ArrayQuantity: ... # noqa: E501
    # fmt: on

    def __getitem__(self, key):  # type: ignore
        """Get the specific data in a named column, or all segment data at a given row / slice.

        Parameters
        ----------
        key : int | slice | array-like | {"level", "parent", "hit_obj", "status", "x", "y", "z", "intensity"}
            The index, slice, array of indices, or column name to access.

        Returns
        -------
        :class:`.StructuredRaySegmentArray` | :class:`pint.Quantity`[:class:`numpy.ndarray`] | :class:`numpy.ndarray`
            The data corresponding to the specified key.
        """
        x = super().__getitem__(key)

        if isinstance(key, str):
            x = np.asarray(x)  # make sure it just becomes a standard numpy array object now
            # If the column is a physical quantity with units, construct
            # a Quantity around the array-view that we retrieved...
            if units := self._units_map.get(key):
                return Quantity(x, units)
        # ... otherwise just return the array-view directly
        return x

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
    def num_segments(self) -> int:
        """Number of segments held, equivalent to `size` attribute."""
        return self.size

    @property
    def segment_type(self) -> type[T_Segment]:
        """The dataclass type representing each segment."""
        return self._segment_dataclass

    def get_segment(self, index: int) -> T_Segment:
        """Retrieve data for a single segment by index.

        Parameters
        ----------
        index : int
            The index of the segment to get.

        Returns
        -------
        seg : T_Segment
            The segment data as a dataclass object.
        """
        x = self[index]
        return self.segment_type(
            *(
                to_quantity(v, self._units_map[name]) if name in self._units_map else v
                for v, name in zip(x, x.dtype.names)  # pyright: ignore[reportArgumentType]
            )
        )

    def get_units(self, key: str) -> Optional[PlainUnit]:
        """Retrieve the units for the specified entry.

        Parameters
        ----------
        key : str
            The entry to look-up units for.

        Returns
        -------
        units : :class:`pint.Unit` | None
            Units of the entry, or None if it has no units.
        """
        return self._units_map.get(key)

    def tabulate(self, title: Optional[str] = None, **kwargs):
        """Create a rich table from the structured array.

        Parameters
        ----------
        title : str | None
            Title for the table.

            Default: None

        kwargs
            Additional keyword arguments to pass to :func:`rich_tabulate_array`.

        Returns
        -------
        table : :class:`rich.table.Table`
            The generated rich table object.
        """
        return rich_tabulate_array(self, title=title, **kwargs)


T_SegmentArray = TypeVar("T_SegmentArray", bound=StructuredRaySegmentArray)

_Ty_SegmentPredicate = Callable[[T_SegmentArray], BooleanArrayTy]


class StructuredMultiRayCollection(Generic[T_SegmentArray, T_Segment]):
    """A wrapper around a structured :class:`numpy.ndarray` holding ray data."""

    segment_array_type: ClassVar[Type[StructuredRaySegmentArray]] = StructuredRaySegmentArray
    segment_type: ClassVar[Type[RaySegmentCommon]] = RaySegmentCommon

    def __init__(
        self,
        data: StructArrayTy,
        segs_per_ray: Int32ArrayTy,
        wavelengths: FloatArrayQuantityTy,
        units_map: dict[str, PlainUnit],
    ):
        """Initialize the ray data object from the segment data array."""
        assert segs_per_ray.size == wavelengths.m.size

        self._data: StructArrayTy = data
        self.__num_segs_per_ray: Int32ArrayTy = segs_per_ray
        self.__num_rays: int = segs_per_ray.size
        self.__wavelengths: FloatArrayQuantityTy = wavelengths
        self.__units_map: dict[str, PlainUnit] = units_map

    def __bool__(self) -> bool:
        """Whether this object holds any data."""
        # Note: This method is important as it enables use of the pattern:
        #     while ray_data := zrd.read(block_size=10000):
        # for reading in and processing chunks of the ZRD files
        return self.num_rays > 0

    def __iter__(self):
        """Enable iterator support via a generator over each ray data block."""
        for i in range(self.num_rays):
            yield self[i]

    def __getitem__(self, ray_index: int | slice) -> T_SegmentArray:
        """Get the segment data block for the given ray index / slice of indices."""
        if self._data is None:
            raise RuntimeError("This StructuredZRDRayData object holds no ray data!")

        if isinstance(ray_index, numbers.Integral):
            if ray_index >= self.num_rays:
                raise ValueError(f"Index {ray_index} is not in ray range [0, {self.num_rays})")
            ray_index = slice(ray_index, ray_index + 1)

        if not isinstance(ray_index, slice):
            raise TypeError(f"Invalid type '{type(ray_index)}' for indexing.")
        start = ray_index.start or 0
        stop = ray_index.stop or self.num_rays

        if ray_index.step and ray_index.step != 1:
            raise ValueError("Slice step sizes other than 1 are not supported.")

        if start < 0 or stop < 0:
            raise NotImplementedError("Negative indices not yet supported.")

        if start >= self.num_rays:
            raise ValueError(f"Slice start {start} is not in ray range [0, {self.num_rays})")
        if stop > self.num_rays:
            raise ValueError(f"Slice stop {stop} is not in ray range [0, {self.num_rays}]")

        start_index = np.sum(self.__num_segs_per_ray[:start])
        num_segs = np.sum(self.__num_segs_per_ray[start:stop])
        arr = self._data[start_index : (start_index + num_segs)]
        umap = self.__units_map.copy()

        return cast(T_SegmentArray, self.segment_array_type(arr, self.segment_type, umap))

    @property
    def data(self) -> T_SegmentArray:
        """All of the segment data for all rays as one block."""
        return self[0 : self.num_rays]

    @property
    def num_rays(self) -> int:
        """Number of rays in the data block."""
        return self.__num_rays

    @property
    def num_segs_per_ray(self) -> Int32ArrayTy:
        """Number of segments per ray for each ray in the data block."""
        return self.__num_segs_per_ray.copy()

    @property
    def wavelengths(self) -> FloatArrayQuantityTy:
        """Wavelength of each ray in the data block."""
        return self.__wavelengths

    def indices_where(
        self,
        func: _Ty_SegmentPredicate[T_SegmentArray] | Sequence[_Ty_SegmentPredicate[T_SegmentArray]],
        unique: bool = True,
    ) -> Int64ArrayTy:
        """Retrieve unique indices of the rays for which `func` applied to the segments is true.

        Parameters
        ----------
        func : Callable[[T_SegmentArray], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.

        unique : bool
            Whether to return only unique ray indices, or all ray indices for which the segment
            data satisfies `func`.

            Default: True

        Returns
        -------
        indices : :class:`numpy.ndarray`
            The indices of the rays which contain the segment data for which `func` is true.
        """
        funcs: list[_Ty_SegmentPredicate] = []
        if not isinstance(func, Sequence):
            funcs.append(func)
        else:
            funcs.extend(func)

        if any(not callable(f) for f in funcs):
            raise TypeError(
                "func must be a callable, or sequence of callables, which each take StructuredZRDSegmentData "
                "and returns a numpy array of boolean values"
            )

        data = self.data
        final_condition = np.ones(data.shape, dtype=bool)
        for f in funcs:
            # Apply each condition function to subset of data where final_condition is true...
            result = f(data[final_condition])
            # ... and use resulting condition bool array to update final_condition,
            #     narrowing down the indices that remain true after each applied condition
            final_condition[final_condition] = result

        indices = np.searchsorted(  # find the corresponding ray index for each segment index
            np.cumsum(self.__num_segs_per_ray),
            np.flatnonzero(final_condition),  # indices of self.data for which chained conditions are true
            side="right",
        )
        if unique:
            return np.unique(indices)
        return indices

    def count_where(
        self, func: _Ty_SegmentPredicate[T_SegmentArray] | Sequence[_Ty_SegmentPredicate[T_SegmentArray]]
    ) -> int:
        """Count the number of rays for which `func` applied to the segments is true.

        .. note::

            This is exactly equivalent to calling ``indices_where(func).size``.

        Parameters
        ----------
        func : Callable[[T_SegmentArray], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.

        Returns
        -------
        size : int
            Number of rays which contain the segment data for which `func` is true.
        """
        return self.indices_where(func).size

    def rays_where(
        self, func: _Ty_SegmentPredicate[T_SegmentArray] | Sequence[_Ty_SegmentPredicate[T_SegmentArray]]
    ) -> "StructuredMultiRayCollection[T_SegmentArray, T_Segment]":
        """Construct a new block consisting of rays for which `func` applied to the segments is true.

        .. note::

            This method will *copy* the underlying segment data to the new data block. If memory constraints
            are a concern, then you can instead use :meth:`.StructuredMultiRayCollection.each_ray_where` to yield
            each ray via a generator expression; each yielded ray object will then be a view of the underlying
            data in this block, instead of a copy.

        Parameters
        ----------
        func : Callable[[T_SegmentArray], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.

        Returns
        -------
        data : :class:`.StructuredMultiRayCollection`
            The block of ray data satisfying the supplied predicate(s).
        """
        indices = self.indices_where(func)
        return type(self)(
            data=np.concatenate([self[idx] for idx in indices]),
            segs_per_ray=self.__num_segs_per_ray[indices],
            wavelengths=self.__wavelengths[indices],  # pyright: ignore[reportIndexIssue]
            units_map=self.__units_map.copy(),
        )

    def each_ray_where(
        self, func: _Ty_SegmentPredicate[T_SegmentArray] | Sequence[_Ty_SegmentPredicate[T_SegmentArray]]
    ):
        """Yield the unique ray segment blocks for which `func` applied to the segments is true.

        Parameters
        ----------
        func : Callable[[T_SegmentArray], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.
        """
        for idx in self.indices_where(func):
            yield self[idx]
