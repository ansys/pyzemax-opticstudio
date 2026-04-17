"""Result classes for ray database read operations."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields
import logging
import math
import numbers
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, Optional, Union, overload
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
    BooleanArrayTy,
    ComplexArrayTy,
    ComplexFloatArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    DoubleQuantityTy,
    FloatArrayQuantityTy,
    FloatArrayTy,
    FloatPQuantityTy,
    FloatQuantityTy,
    Int32ArrayTy,
    Int64ArrayTy,
    RealQuantityTy,
    StructArrayTy,
)
from ....utilities.data import BaseFrozenData
from ....utilities.misc import is_iterable
from ....utilities.net import raise_if_disconnected, raise_if_owner_destroyed
from ....utilities.plotting import auto_process_figure, get_fig_ax3d
from ....utilities.refs import get_owning_opsys
from ....utilities.strings import quoted
from ....utilities.units import get_lens_units, to_quantity
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentBasic(BaseFrozenData):
    """Basic segment data held by all ZRD formats."""

    level: np.int32
    parent: np.int32
    hit_obj: np.int32
    status: RayStatus
    x: FloatPQuantityTy
    y: FloatPQuantityTy
    z: FloatPQuantityTy
    intensity: FloatPQuantityTy
    xy_bin: np.int32
    lm_bin: np.int32

    # Whether the float values are single or double precision
    _has_dbl_prec: ClassVar[bool] = False
    # Minimum number of bytes each segment can be in the ZRD file
    _min_nbytes_file: ClassVar[int] = 19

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


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentCompressed(ZRDRaySegmentBasic):
    """A segment of a ZRD file ray."""

    hit_face: np.int32
    inside_of: np.int32
    l: np.float32
    m: np.float32
    n: np.float32
    ex: np.complex64
    ey: np.complex64
    ez: np.complex64
    path_length: FloatQuantityTy
    xnorm: np.float32
    ynorm: np.float32
    znorm: np.float32
    nr: np.float32
    phase_init: FloatQuantityTy
    phase_of: FloatQuantityTy
    phase_at: FloatQuantityTy

    _min_nbytes_file = 46


@dataclass(frozen=True, eq=False)
class ZRDRaySegmentFull(ZRDRaySegmentBasic):
    """A segment of a ZRD file ray."""

    hit_face: np.int32
    inside_of: np.int32
    l: np.float64
    m: np.float64
    n: np.float64
    ex: np.complex128
    ey: np.complex128
    ez: np.complex128
    path_length: DoubleQuantityTy
    xnorm: np.float64
    ynorm: np.float64
    znorm: np.float64
    nr: np.float64
    phase_init: DoubleQuantityTy
    phase_of: DoubleQuantityTy
    phase_at: DoubleQuantityTy

    _has_dbl_prec = True
    _min_nbytes_file = 232


T_Segment = TypeVar("T_Segment", ZRDRaySegmentBasic, ZRDRaySegmentFull, ZRDRaySegmentCompressed)
T_ArrayQuantity = TypeVar("T_ArrayQuantity", FloatArrayQuantityTy, DoubleArrayQuantityTy)
T_Array = TypeVar("T_Array", FloatArrayTy, DoubleArrayTy)
T_ComplexArray = TypeVar("T_ComplexArray", ComplexFloatArrayTy, ComplexArrayTy)


class StructuredZRDSegmentData(  # pyright: ignore[reportGeneralTypeIssues]
    Generic[T_Segment, T_ArrayQuantity, T_Array, T_ComplexArray],
    np.ndarray,
):
    """A sub-class of a structured :class:`numpy.ndarray` representing ZRD basic segment data."""

    def __new__(cls, input_array: StructArrayTy, segment_type: type[T_Segment], units_map: dict[str, PlainUnit]):
        """Construct the structured data."""
        obj = np.asarray(input_array, copy=False).view(cls)
        obj.__units_map = units_map
        obj.__segment_dataclass = segment_type
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            self.__units_map: dict[str, PlainUnit] = getattr(obj, f"_StructuredZRDSegmentData__units_map", dict())
            self.__segment_dataclass: type[T_Segment] = getattr(
                obj, f"_StructuredZRDSegmentData__segment_dataclass", ZRDRaySegmentCompressed
            )  # pyright: ignore[reportAttributeAccessIssue]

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
        """Get the specific data in a named column, or all segment data at a given row / slice."""
        x = super().__getitem__(key)

        if isinstance(key, str):
            x = np.asarray(x)  # make sure it just becomes a standard numpy array object now
            # If the column is a physical quantity with units, construct
            # a Quantity around the array-view that we retrieved...
            if units := self.__units_map.get(key):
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
    def num_segments(self) -> int:
        """Number of segments held, equivalent to `size` attribute."""
        return self.size

    @property
    def segment_type(self) -> type[T_Segment]:
        """The dataclass type representing each segment."""
        return self.__segment_dataclass

    @property
    def only_basic(self) -> bool:
        """Whether this segment data only holds basic segment data."""
        return self.__segment_dataclass is ZRDRaySegmentBasic

    def get_segment(self, index: int) -> T_Segment:
        """Retrieve data for a single segment by index.

        Parameters
        ----------
        index : int
            The index of the segment to get.

        Returns
        -------
        seg : :class:`.ZRDRaySegmentBasic`
            The segment data as a dataclass object.
        """
        x = self[index]
        return self.segment_type(
            *(
                to_quantity(v, self.__units_map[name]) if name in self.__units_map else v
                for v, name in zip(x, x.dtype.names)  # pyright: ignore[reportArgumentType]
            )
        )

    def get_units(self, key: Literal["x", "y", "z", "path_length", "phase_init", "phase_of", "phase_at"]):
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
        return self.__units_map.get(key)

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        show: bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        **kwargs,
    ) -> tuple["Figure", "Axes3D"]:
        """Plot the line segments on a 3D axis.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        cmap : cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual line segments.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object.
        """
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Line3DCollection

        fig, ax = get_fig_ax3d(fig)

        x = self.x
        y = self.y
        z = self.z

        points = np.array([z.m, x.m, y.m]).T.reshape(-1, 1, 3)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)

        lc = Line3DCollection(segments, colors=plt.get_cmap(cmap)(np.linspace(0, 1, len(segments))))
        ax.add_collection(lc)

        zb_l, zb_u = ax.get_xlim()
        xb_l, xb_u = ax.get_ylim()
        yb_l, yb_u = ax.get_zlim()
        ax.set_xlim(min(zb_l, z.m.min()), max(zb_u, z.m.max()))
        ax.set_ylim(min(xb_l, x.m.min()), max(xb_u, x.m.max()))
        ax.set_zlim(min(yb_l, y.m.min()), max(yb_u, y.m.max()))

        ax.set_xlabel(f"Z [{z.u:~P}]")
        ax.set_ylabel(f"X [{x.u:~P}]")
        ax.set_zlabel(f"Y [{y.u:~P}]")

        return fig, ax


_ZRDSegmentDataBasic = StructuredZRDSegmentData[
    ZRDRaySegmentBasic, FloatArrayQuantityTy, FloatArrayTy, ComplexFloatArrayTy
]
_ZRDSegmentDataCompressed = StructuredZRDSegmentData[
    ZRDRaySegmentCompressed, FloatArrayQuantityTy, FloatArrayTy, ComplexFloatArrayTy
]
_ZRDSegmentDataFull = StructuredZRDSegmentData[ZRDRaySegmentFull, DoubleArrayQuantityTy, DoubleArrayTy, ComplexArrayTy]

_Ty_SegmentPredicate = Callable[
    [_ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull], BooleanArrayTy
]


class StructuredZRDRayData:
    """A wrapper around a structured :class:`numpy.ndarray` holding ZRD ray data."""

    def __init__(
        self,
        zrd_format: ZRDFormatType,
        data: StructArrayTy,
        segs_per_ray: Int32ArrayTy,
        wavelengths: FloatArrayQuantityTy,
        units_map: dict[str, PlainUnit],
    ):
        """Construct the ray data object from the segment data array."""
        assert segs_per_ray.size == wavelengths.m.size

        self.__zrd_format: ZRDFormatType = zrd_format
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

    def __getitem__(
        self, ray_index: int | slice
    ) -> _ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull:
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
        match self.__zrd_format:
            case ZRDFormatType.UncompressedFullData:
                return _ZRDSegmentDataFull(arr, ZRDRaySegmentFull, umap)
            case ZRDFormatType.CompressedFullData:
                return _ZRDSegmentDataCompressed(arr, ZRDRaySegmentCompressed, umap)
            case ZRDFormatType.CompressedBasicData:
                return _ZRDSegmentDataBasic(arr, ZRDRaySegmentBasic, umap)

    @property
    def data(self) -> _ZRDSegmentDataBasic | _ZRDSegmentDataCompressed | _ZRDSegmentDataFull:
        """All of the segment data for all rays as one :class:`.StructuredZRDSegmentData` block."""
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
        self, func: _Ty_SegmentPredicate | Sequence[_Ty_SegmentPredicate], unique: bool = True
    ) -> Int64ArrayTy:
        """Retrieve unique indices of the rays for which `func` applied to the segments is true.

        Parameters
        ----------
        func : Callable[[:class:`.StructuredZRDSegmentData`], :class:`numpy.ndarray`]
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
        if not is_iterable(func):
            funcs.append(func)  # pyright: ignore[reportArgumentType]
        else:
            funcs.extend(func)  # pyright: ignore[reportArgumentType]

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

    def count_where(self, func: _Ty_SegmentPredicate | Sequence[_Ty_SegmentPredicate]) -> int:
        """Count the number of rays for which `func` applied to the segments is true.

        .. note::

            This is exactly equivalent to calling ``indices_where(func).size``.

        Parameters
        ----------
        func : Callable[[:class:`.StructuredZRDSegmentData`], :class:`numpy.ndarray`]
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

    def rays_where(self, func: _Ty_SegmentPredicate | Sequence[_Ty_SegmentPredicate]) -> "StructuredZRDRayData":
        """Construct a new block consisting of rays for which `func` applied to the segments is true.

        .. note::

            This method will *copy* the underlying segment data to the new data block. If memory constraints
            are a concern, then you can instead use :meth:`.StructuredZRDRayData.each_ray_where` to yield
            each ray via a generator expression; each yielded ray object will then be a view of the underlying
            data in this block, instead of a copy.

        Parameters
        ----------
        func : Callable[[:class:`.StructuredZRDSegmentData`], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.

        Returns
        -------
        data : :class:`.StructuredZRDRayData`
            The block of ray data satisfying the supplied predicate(s).
        """
        indices = self.indices_where(func)
        return StructuredZRDRayData(
            zrd_format=self.__zrd_format,
            data=np.concatenate([self[idx] for idx in indices]),
            segs_per_ray=self.__num_segs_per_ray[indices],
            wavelengths=self.__wavelengths[indices],  # pyright: ignore[reportIndexIssue]
            units_map=self.__units_map.copy(),
        )

    def each_ray_where(self, func: _Ty_SegmentPredicate | Sequence[_Ty_SegmentPredicate]):
        """Yield the unique ray segment blocks for which `func` applied to the segments is true.

        Parameters
        ----------
        func : Callable[[:class:`.StructuredZRDSegmentData`], :class:`numpy.ndarray`]
            A function, or sequence of functions, to call on the segment data, each returning
            an array of boolean values.

            Multiple functions can be given as a sequence, resulting in segment data filtering
            being applied procedurally - i.e., chaining the results from each call.
        """
        for idx in self.indices_where(func):
            yield self[idx]

    @auto_process_figure()
    def plot(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        show: bool = True,
        num: int | None = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
    ) -> tuple["Figure", "Axes3D"]:
        """Plot the line segments of all the rays in this block on a 3D axis.

        Parameters
        ----------
        fig : :class:`matplotlib.Figure`
            A pre-existing figure to plot the results onto. The current axis of this figure will
            be used.

            Default: None, such that a new figure is created.

        show : bool
            Whether to display the resulting figure. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots will automatically
            be shown anyway after the execution of a cell.

            Default: True

        num : int
            Optional number of randomly selected rays to plot.

            Default: None, such that all rays will be plotted.

        cmap : cmap : str | :class:`matplotlib.colors.Colormap`
            Name of a colormap, or a colormap object itself. This will be sampled from
            to plot the individual line segments.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        Returns
        -------
        fig : :class:`matplotlib.Figure`
            The figure object.

        ax : :class:`matplotlib.Axes`
            The corresponding axes object.
        """
        fig, ax = get_fig_ax3d(fig)

        if num is None or int(num) >= self.num_rays:
            for ray in self:
                ray.plot(fig=fig, header=False, show=False, cmap=cmap)
        else:
            for idx in np.random.randint(self.num_rays, size=int(num)):
                self[idx].plot(fig=fig, header=False, show=False, cmap=cmap)

        return fig, ax


@dataclass(frozen=True, eq=False)
class ZRDReaderExecMetadata(BaseExecMetadata):
    """ZRD Results Reader tool execution metadata."""

    zrd_file: Path
    zrd_file_size: RealQuantityTy
    zrd_format: ZRDFormatType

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
        """Construct from the underlying results object."""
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
    def owner(self):
        """The :class:`.RayDatabaseReaderTool` which owns this ray."""
        return self.__owner()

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
                    RayStatus.from_value(int(status)),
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
                    RayStatus.from_value(int(status)),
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

        Returns
        -------
        group : str
            Name of the group to concatenate.

            Default: "*"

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

        This should be used to collect segment data that you are interested in, e.g. after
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

    def read(self, block_size: ConvertableToRealScalarQuantityTy) -> StructuredZRDRayData:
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

        Returns
        -------
        data : :class:`.StructuredZRDRayData`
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
            with Progress(transient=True) as bar:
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
            with Progress(transient=True) as bar:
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

        return StructuredZRDRayData(
            self.metadata.zrd_format, arr, num_segs_per_ray, wavelengths, self.__units_map.copy()
        )

    def read_all(self) -> StructuredZRDRayData:
        """Read all the rays from the ZRD file into a :class:`.StructuredZRDRayData` instance.

        .. warning::

            This will attempt to read *all* the rays into memory at once. If the ZRD file is very
            large then this may fail or result in a degradation in system performance.

            Consider using :meth:`.ZRDResultsReader.read` instead for very large files, where you
            can specify the number of rays or amount of memory to read per call to this method.

        Returns
        -------
        data : :class:`.StructuredZRDRayData`
            An object containing all the ray data.
        """
        return self.read(Quantity(self.metadata.zrd_file.stat().st_size, "byte"))
