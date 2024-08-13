"""Result classes for ray database read operations."""

from dataclasses import dataclass, fields
import logging
from pathlib import Path
from typing import Literal
import warnings
import weakref

import numpy as np

from .. import Quantity, Unit
from ..utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.refs import get_owning_opsys
from ..utilities.units import lens_quantity, to_quantity

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ZRDRaySegment:
    """A segment of a ZRD file ray."""

    level: int
    parent: int
    hit_obj: int
    hit_face: int
    inside_of: int
    # TODO (sjr) Change this to a new RayStatus enum
    status: int
    x: Quantity
    y: Quantity
    z: Quantity
    l: float
    m: float
    n: float
    ex: complex
    ey: complex
    ez: complex
    # TODO (sjr) Change types of below to Quantity where appropriate
    intensity: float
    path_length: Quantity
    xy_bin: float
    lm_bin: float
    xnorm: float
    ynorm: float
    znorm: float
    nr: float
    phase_init: Quantity
    phase_of: Quantity
    phase_at: Quantity

    def __str__(self) -> str:
        """Make a string representation of the segment data."""
        return f"""ZRD Ray Segment, Status: {self.status}
    Level         : {self.level}
    Parent        : {self.parent}
    Hit Object    : {self.hit_obj}
    Hit Face      : {self.hit_face}
    Inside Of     : {self.inside_of}
    X             : {self.x:~P}
    Y             : {self.y:~P}
    Z             : {self.z:~P}
    L             : {self.l}
    M             : {self.m}
    N             : {self.n}
    Ex            : {self.ex}
    Ey            : {self.ey}
    Ez            : {self.ez}
    Intensity     : {self.intensity}
    Path Length   : {self.path_length:~P}
    XY Bin        : {self.xy_bin}
    LM Bin        : {self.lm_bin}
    X-Norm        : {self.xnorm}
    Y-Norm        : {self.ynorm}
    Z-Norm        : {self.znorm}
    Index         : {self.nr}
    Initial Phase : {self.phase_init:~P}
    Phase Of      : {self.phase_of:~P}
    Phase At      : {self.phase_at:~P}"""

    def asdict(self) -> dict[str, Quantity | float | complex | int]:
        """Construct a dict of all the members of this ray segment data-class.

        Returns
        -------
        d : dict[str, :class:`pint.Quantity` | float | complex | int]
            A dict mapping the names of each member to its current value.
        """
        d = {}
        for field in fields(self):
            d[field.name] = getattr(self, field.name)
        return d

    @classmethod
    def get_dtypes(cls) -> list[tuple[str, type]]:
        """Retrieve a list of data types for each field of this dataclass.

        This is generated in a format expected by the ``dtype`` argument of common
        :mod:`numpy` interfaces.

        Returns
        -------
        dtypes : list[tuple[str, type]]
            A list of the field names with their associated types.
        """
        return [(f.name, f.type) for f in fields(cls)]


class ZRDRay:
    """A representation of a ray from a ZRD file."""

    def __init__(self, owner, raynum: int, wave_index: int, wlum: float, num_segs: int):
        """Construct the ray from reading the file."""
        self.__owner = weakref.ref(owner)

        self.__raynum = int(raynum)
        self.__wave_index = int(wave_index)
        self.__wavelength = Quantity(float(wlum), "um")
        self.__num_segs = int(num_segs)

        self.__num_segs_read: int = 0

    def __iter__(self):
        """Enable iterator support via a generator over the ray segments."""
        while self.owner.TheResults.ReadNextRaySegment():
            owner = self.owner

            self.__num_segs_read += 1
            logger.debug(
                "Read segment %d of ray number %d from file: %s",
                self.num_segments_read,
                self.ray_number,
                owner.zrd_file,
            )

            opsys = get_owning_opsys(owner)
            owner = owner.TheResults
            yield ZRDRaySegment(
                level=owner.SegmentLevel,
                parent=owner.SegmentParent,
                hit_obj=owner.HitObject,
                hit_face=owner.HitFace,
                inside_of=owner.InsideOf,
                status=0,
                x=lens_quantity(owner.X, opsys),
                y=lens_quantity(owner.Y, opsys),
                z=lens_quantity(owner.Z, opsys),
                l=owner.L,
                m=owner.M,
                n=owner.N,
                ex=owner.EXR + 1j * owner.EXI,
                ey=owner.EYR + 1j * owner.EYI,
                ez=owner.EZR + 1j * owner.EZI,
                intensity=owner.Intensity,
                path_length=lens_quantity(owner.PathLength, opsys),
                xy_bin=owner.XYBin,
                lm_bin=owner.LMBin,
                xnorm=owner.XNorm,
                ynorm=owner.YNorm,
                znorm=owner.ZNorm,
                nr=owner.Index,
                phase_init=to_quantity(owner.StartingPhase, "deg"),
                phase_of=to_quantity(owner.PhaseOf, "deg"),
                phase_at=to_quantity(owner.PhaseAt, "deg"),
            )

        logger.info(
            "Read %d segments of ray number %d from file: %s",
            self.num_segments_read,
            self.ray_number,
            self.__owner().zrd_file,
        )

    @property
    def ray_number(self) -> int:
        """Number of the ray."""
        return self.__raynum

    @property
    def wave_index(self) -> int:
        """Wave index, if applicable, of the ray."""
        return self.__wave_index

    @property
    def wavelength(self) -> Quantity:
        """Wavelength of the ray, as a :class:`pint.Quantity` in microns."""
        return self.__wavelength

    @property
    def num_segments(self) -> int:
        """Number of segments that this ray contains."""
        return self.__num_segs

    @property
    def num_segments_read(self) -> int:
        """Number of segments read from this ray so far."""
        return self.__num_segs_read

    @property
    @raise_if_owner_destroyed("reader", "ray")
    def owner(self):
        """The :class:`.ZRDResultsReader` which owns this ray."""
        return self.__owner()

    def as_structured_array(self) -> tuple[np.ndarray, dict[str, Unit]]:
        """Make a structured :class:`numpy.ndarray` of the ray segment data.

        The ``dtype`` of the structured array will be equal to :meth:`.ZRDRaySegment.get_dtypes`,
        meaning that the array has columns which correspond to the names of each field in the
        dataclasss :class:`.ZRDRaySegment`. For example, ``arr["x"]`` will give you an array
        view of the x coordinate data of each segment of a ray.

        .. note::

            For speed and convenience purposes, physical values are not stored as :class:`pint.Quantity`
            objects in the returned array. These are instead stored as floats, and a separate units dict
            is returned alongside the array. This dict contains mappings of column names in the array to
            the units in which they are stored.

            A convenience method for constructing a :class:`pint.Quantity` array from the column data is
            provided as :meth:`.ZRDRay.data_as_quantity`. An example of this follows:

            .. code:: python

                with opsys.tools.run_nsc_ray_trace_zrd().read() as zrd_rays:
                    for ray in rays:
                        segdata, units = ray.as_structured_array()
                        # Get the z, y columns as Quantity objects
                        z = pyzos.ZRDRay.data_as_quantity("z", segdata, units)
                        y = pyzos.ZRDRay.data_as_quantity("y", segdata, units)

        Returns
        -------
        arr, units_map : :class:`numpy.ndarray`, dict[str, :class:`pint.Unit`]
            A structured array of the segment data. Columns of the array correspond
            to the names of the dataclass :class:`.ZRDRaySegment`.

            Also returns a "units map", which is a dict of relevant column names mapping
            to the units that these are stored in within the segment data array.
        """
        if self.num_segments_read:
            if self.num_segments_read == self.num_segments:
                raise RuntimeError(
                    "All segments have already been read from this ray. Unable to "
                    "construct a numpy array of any segment data for the ray."
                )

            warnings.warn(
                f"{self.num_segments_read} segments have already been read from this ray. The returned "
                f"array will have {self.num_segments - self.num_segments_read} entries."
            )

        dtypes = ZRDRaySegment.get_dtypes()
        arr = np.zeros(self.num_segments - self.num_segments_read, dtype=dtypes)
        units_map = {}

        for i, seg in enumerate(self):
            for name, _ in dtypes:
                value = getattr(seg, name)
                if isinstance(value, Quantity):
                    arr[i][name] = value.m
                    units_map[name] = value.u
                else:
                    arr[i][name] = value

        return arr, units_map

    @staticmethod
    def data_as_quantity(
        key: Literal["x", "y", "z", "path_length", "phase_init", "phase_of", "phase_at"],
        segdata: np.ndarray,
        units_map: dict[str, Unit],
    ) -> Quantity:
        """Construct a :class:`pint.Quantity` holding the ``segdata[key]`` array with units ``units_map[key]``."""
        if key not in segdata.dtype.names:
            raise KeyError()

        units = units_map.get(key)
        if units is None:
            raise ValueError()

        return Quantity(segdata[key], units)


class ZRDResultsReader:
    """A results object from execution of :meth:`.RayDatabaseReaderTool.run`."""

    # TODO (sjr) Add a method here to read all the rays from the file into some new class. This
    #            class should essentially hold a list (?) of each segment data structured array
    #            for each ray in the file. May want to wrap the structured array in something
    #            like SegmentsData class with __getitem__ defined with Literal["x", etc.] so
    #            that one gets auto-complete when looking up the segment data columns.

    def __init__(self, TheResults, owner, zrd_file: Path):
        """Construct from the underlying results object."""
        self.__TheResults = TheResults
        self.__zrd_file = zrd_file
        self.__num_rays_read: int = 0

        self.__owner = weakref.ref(owner)

    def __iter__(self):
        """Enable iterator support via a generator over the rays."""
        while self.TheResults.ReadNextRay():
            self.__num_rays_read += 1
            logger.debug("Read ray number %d from file: %s", self.num_rays_read, self.zrd_file)
            yield ZRDRay(
                self,
                self.TheResults.RayNumber,
                self.TheResults.WaveIndex,
                self.TheResults.WlUM,
                self.TheResults.NumSegments,
            )

        logger.info("Read %d rays from file: %s", self.num_rays_read, self.zrd_file)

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
    def zrd_file(self) -> Path:
        """The ZRD file which is being read from."""
        return self.__zrd_file

    @property
    @raise_if_disconnected
    def TheResults(self):
        """The underlying ZRD reader results object.

        Type: ``ZOSAPI.Tools.RayTrace.IZRDReaderResults``
        """
        return self.__TheResults
