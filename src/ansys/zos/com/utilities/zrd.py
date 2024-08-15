"""Data structures for wrapping ZRD file data."""

import numbers
from typing import Literal

import numpy as np

from .. import Quantity, Unit


class StructuredZRDSegmentData(np.ndarray):
    """A sub-class of a structured :class:`numpy.ndarray` representing ZRD segment data."""

    # TODO (sjr) Need to consider this ray_indices stuff more carefully. Currently these will be the
    #            indices from the "owning" StructuredZRDRayData object, but maybe we want to also
    #            store what ray numbers in the ZRD file itself these correspond to as well.
    def __new__(cls, input_array: np.ndarray, units_map: dict[str, Unit], ray_indices: np.ndarray):
        """Construct the structured data."""
        obj = np.asarray(input_array).view(cls)
        obj.__units_map = units_map
        obj.__ray_indices = ray_indices
        return obj

    def __array_finalize__(self, obj):
        """Finalize array creation."""
        if obj is not None:
            cls_name = type(self).__name__
            self.__units_map: dict[str, Unit] = getattr(obj, f"_{cls_name}__units_map", dict())
            self.__ray_indices: np.ndarray = getattr(obj, f"_{cls_name}__ray_indices", None)

    # TODO (sjr) Add method to split into multiple objects of this type if it holds
    #            segment data for multiple rays

    # TODO (sjr) Add as_dataframe method which will construct a pandas.DataFrame from this
    #            object. Will need to add pandas as either a core dependency or an extra.

    def __getitem__(
        self,
        key: int
        | slice
        | Literal[
            "level",
            "parent",
            "hit_obj",
            "hit_face",
            "inside_of",
            "status",
            "x",
            "y",
            "z",
            "l",
            "m",
            "n",
            "ex",
            "ey",
            "ez",
            "intensity",
            "path_length",
            "xy_bin",
            "lm_bin",
            "xnorm",
            "ynorm",
            "znorm",
            "nr",
            "phase_init",
            "phase_of",
            "phase_at",
        ],
    ):
        """Get the specific data in a named column, or all segment data at a given row / slice."""
        x = super().__getitem__(key)
        if not isinstance(x, np.void):
            x = np.asarray(x)

        if isinstance(key, str):
            # If the column is a physical quantity with units, construct
            # a Quantity around the array-view that we retrieved...
            if units := self.__units_map.get(key):
                return Quantity(x, units)
        # ... otherwise just return the array-view directly
        return x

    # TODO (sjr) Add properties for all the other data columns, tedious stuff but needs to be done...

    @property
    def x(self) -> Quantity:
        """The segments' x coordinate data."""
        return self["x"]

    @property
    def y(self) -> Quantity:
        """The segments' y coordinate data."""
        return self["y"]

    @property
    def z(self) -> Quantity:
        """The segments' z coordinate data."""
        return self["z"]

    @property
    def l(self) -> np.ndarray:
        """The segments' l direction cosine data."""
        return self["l"]

    @property
    def m(self) -> np.ndarray:
        """The segments' m direction cosine data."""
        return self["m"]

    @property
    def n(self) -> np.ndarray:
        """The segments' n direction cosine data."""
        return self["n"]

    @property
    def ray_indices(self):
        """The indices of the rays that this data object covers, with the number of segments each ray owns.

        If this object only covers one ray (as will typically be the case), then this will be
        a :class:`numpy.ndarray` of shape ``(1, 2)``. Otherwise, if this data object was generated via
        slicing a :class:`.StructuredZRDRayData` instance, then it will be a :class:`numpy.ndarray`
        if shape ``(n, 2)`` where ``n`` is the number of rays covered.
        """
        return self.__ray_indices.copy()


class StructuredZRDRayData:
    """A wrapper around a structured :class:`numpy.ndarray` holding ZRD ray data."""

    def __init__(self, segment_arrays: list[np.ndarray], units_map: dict[str, Unit]):
        """Construct from a list of segment data arrays."""
        self.__num_rays = len(segment_arrays)
        self.__num_segs_per_ray = np.array([segdata.size for segdata in segment_arrays])
        # Stack all the segment data, for all rays, together into one block
        self._data = np.concatenate(segment_arrays) if segment_arrays else None
        self.__units_map = units_map

    def __bool__(self):
        """Whether this object holds any data."""
        # Note: This method is important as it enables use of the pattern:
        #     while ray_data := zrd.read(block_size=10000):
        # for reading in and processing chunks of the ZRD files
        return self._data is not None

    def __iter__(self):
        """Enable iterator support via a generator over each ray data block."""
        for i in range(self.num_rays):
            yield self[i]

    def __getitem__(self, ray_index: int | slice) -> StructuredZRDSegmentData:
        """Get the segment data block for the given ray index / slice of indices."""
        if self._data is None:
            raise RuntimeError("This StructuredZRDRayData object holds no ray data!")

        if isinstance(ray_index, numbers.Integral):
            if ray_index >= self.num_rays:
                raise ValueError(f"Index {ray_index} is not in ray range [0, {self.num_rays})")
            ray_index = slice(ray_index, ray_index + 1)

        if not isinstance(ray_index, slice):
            raise TypeError(f"Invalid type '{type(ray_index)}' for indexing.")

        if ray_index.step and ray_index.step != 1:
            raise ValueError("Slice step sizes other than 1 are not supported.")

        if ray_index.start < 0 or ray_index.stop < 0:
            raise NotImplementedError("Negative indices not yet supported.")

        if ray_index.start >= self.num_rays:
            raise ValueError(f"Slice start {ray_index} is not in ray range [0, {self.num_rays})")
        if ray_index.stop > self.num_rays:
            raise ValueError(f"Slice stop {ray_index} is not in ray range [0, {self.num_rays}]")

        start_index = np.sum(self.__num_segs_per_ray[: ray_index.start])
        num_segs = np.sum(self.__num_segs_per_ray[ray_index.start : ray_index.stop])
        ray_indices = np.array(
            [[n, self.__num_segs_per_ray[n]] for n in range(ray_index.start, ray_index.stop)]
        )
        return StructuredZRDSegmentData(
            self._data[start_index : (start_index + num_segs)],
            self.__units_map,
            ray_indices,
        )

    @property
    def all_data(self):
        """All of the segment data for all rays as one :class:`.StructuredZRDSegmentData` block."""
        return self[0 : self.num_rays]

    @property
    def num_rays(self) -> int:
        """Number of rays in these data."""
        return self.__num_rays

    @property
    def num_segs_per_ray(self):
        """Number of segments per ray in these data."""
        return self.__num_segs_per_ray.copy()
