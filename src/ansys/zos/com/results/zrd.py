"""Result classes for ray database read operations."""

from dataclasses import dataclass, fields
import warnings
import weakref

import numpy as np

from .. import Quantity
from ..utilities.com import raise_if_disconnected


@dataclass
class ZRDRaySegment:
    """A segment of a ZRD file ray."""

    level: int
    parent: int
    hit_obj: int
    hit_face: int
    inside_of: int
    # TODO (sjr) Change this to a new RayStatus enum
    status: int
    # TODO (sjr) Change types of below to Quantity where appropriate
    x: float
    y: float
    z: float
    l: float
    m: float
    n: float
    ex: complex
    ey: complex
    ez: complex
    intensity: float
    path_length: float
    xy_bin: float
    lm_bin: float
    xnorm: float
    ynorm: float
    znorm: float
    nr: float
    phase_init: float
    phase_of: float
    phase_at: float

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
        while self.__owner().TheResults.ReadNextRaySegment():
            self.__num_segs_read += 1
            owner = self.__owner().TheResults
            yield ZRDRaySegment(
                level=owner.SegmentLevel,
                parent=owner.SegmentParent,
                hit_obj=owner.HitObject,
                hit_face=owner.HitFace,
                inside_of=owner.InsideOf,
                status=0,
                x=owner.X,
                y=owner.Y,
                z=owner.Z,
                l=owner.L,
                m=owner.M,
                n=owner.N,
                ex=owner.EXR + 1j * owner.EXI,
                ey=owner.EYR + 1j * owner.EYI,
                ez=owner.EZR + 1j * owner.EZI,
                intensity=owner.Intensity,
                path_length=owner.PathLength,
                xy_bin=owner.XYBin,
                lm_bin=owner.LMBin,
                xnorm=owner.XNorm,
                ynorm=owner.YNorm,
                znorm=owner.ZNorm,
                nr=owner.Index,
                phase_init=owner.StartingPhase,
                phase_of=owner.PhaseOf,
                phase_at=owner.PhaseAt,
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

    def as_structured_array(self) -> np.ndarray:
        """Make a structured :class:`numpy.ndarray` of the ray segment data.

        Returns
        -------
        arr : :class:`numpy.ndarray`
            A structured array of the segment data. Columns of the array correspond
            to the names of the dataclass :class:`.ZRDRaySegment`.
        """
        if self.__num_segs_read:
            warnings.warn(
                f"{self.__num_segs_read} segments have already been read from this ray. The returned "
                f"array will have {self.num_segments - self.__num_segs_read} entries."
            )

        arr = np.zeros(self.num_segments - self.__num_segs_read, dtype=ZRDRaySegment.get_dtypes())

        for i, seg in enumerate(self):
            for f in fields(ZRDRaySegment):
                arr[i][f.name] = getattr(seg, f.name)

        return arr


class ZRDResultsReader:
    """A results object from execution of :meth:`.RayDatabaseReaderTool.run`."""

    def __init__(self, TheResults):
        """Construct from the underlying results object."""
        self.__TheResults = TheResults
        self.__num_rays_read: int = 0

    def __iter__(self):
        """Enable iterator support via a generator over the rays."""
        while self.TheResults.ReadNextRay():
            self.__num_rays_read += 1
            yield ZRDRay(
                self,
                self.TheResults.RayNumber,
                self.TheResults.WaveIndex,
                self.TheResults.WlUM,
                self.TheResults.NumSegments,
            )

    @property
    @raise_if_disconnected
    def TheResults(self):
        """The underlying ZRD reader results object.

        Type: ``ZOSAPI.Tools.RayTrace.IZRDReaderResults``
        """
        return self.__TheResults
