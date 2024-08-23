"""Result classes for ray database read operations."""

from dataclasses import dataclass, fields
import logging
import numbers
from pathlib import Path
import warnings
import weakref

import numpy as np

from .... import Quantity, Unit
from ....enums.tools import ToolType
from ....utilities.com import raise_if_disconnected, raise_if_owner_destroyed
from ....utilities.refs import get_owning_opsys
from ....utilities.units import get_lens_units, lens_quantity, to_quantity
from ....utilities.zrd import StructuredZRDRayData, StructuredZRDSegmentData
from .generic import ToolOutput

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
    xy_bin: int
    lm_bin: int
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
    def get_dtypes(cls, quantity_as_float: bool = False) -> list[tuple[str, type]]:
        """Retrieve a list of data types for each field of this dataclass.

        This is generated in a format expected by the ``dtype`` argument of common
        :mod:`numpy` interfaces.

        Parameters
        ----------
        quantity_as_float : bool
            If set to True then any fields which are of type :class:`.Quantity`
            will be interpreted as having type ``float`` instead of ``object``.

            Default: False

        Returns
        -------
        dtypes : list[tuple[str, type]]
            A list of the field names with their associated types.
        """
        return [
            (f.name, float if quantity_as_float and f.type == Quantity else f.type)
            for f in fields(cls)
        ]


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

    def _read_into_structured_array(
        self, cached_dtypes: list[tuple[str, type]] = None
    ) -> np.ndarray:
        # TODO (sjr) Check that self.num_segments_read is zero, raise BugError if not

        if cached_dtypes:
            dtypes = cached_dtypes
        else:
            dtypes = ZRDRaySegment.get_dtypes(quantity_as_float=True)
        arr = np.zeros(self.num_segments, dtype=dtypes)

        for i, seg in enumerate(self):
            for name, _ in dtypes:
                value = getattr(seg, name)
                if isinstance(value, Quantity):
                    arr[i][name] = value.m
                else:
                    arr[i][name] = value

        return arr

    def as_structured_data(self):
        """Make a :class:`.StructuredZRDSegmentData` instance of the ray segment data.

        Returns
        -------
        data : :class:`.StructuredZRDSegmentData`
            A structured array of the segment data. Columns of the array correspond
            to the names of the dataclass :class:`.ZRDRaySegment`.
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

        return StructuredZRDSegmentData(
            self._read_into_structured_array(),
            self.owner._units_map,
            np.array(
                [
                    [0, self.num_segments],
                ]
            ),
        )


class ZRDResultsReader(ToolOutput):
    """A results object from execution of :meth:`.RayDatabaseReaderTool.run`."""

    def __init__(self, TheResults, owner, zrd_file: Path, key: str = None, label: str = None):
        """Construct from the underlying results object."""
        super().__init__(ToolType.RayDatabaseReader, key=key, label=label)
        self.__TheResults = TheResults
        self.__zrd_file = zrd_file
        self.__num_rays_read: int = 0

        self.__owner = weakref.ref(owner)

        opsys = get_owning_opsys(self)
        lens_units = get_lens_units(opsys)
        self._units_map = {
            # TODO (sjr) Update this with other missing entries when handled
            "x": lens_units,
            "y": lens_units,
            "z": lens_units,
            "path_length": lens_units,
            "phase_init": Unit("deg"),
            "phase_of": Unit("deg"),
            "phase_at": Unit("deg"),
        }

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

    def read(self, block_size: int | Quantity | str):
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

            An example of this follows:

            .. code:: python

                # Run a NSC Ray Trace, producing a ZRD file with default name
                with opsys.tools.run_nsc_ray_trace_zrd().open_zrd() as zrd_file:
                    # Read the ZRD file 10000 rays at a time
                    while ray_data := zrd_file.read(block_size=10000):
                        # Process the ray_data block, how you do this depends on
                        # your use case but you may want to process each ray
                        # individually, e.g.:
                        for ray in ray_data:
                            # Here ray will be a StructuredZRDSegmentData object
                            # holding all the segment data for that ray
                            some_user_defined_function_to_process_ray(ray)

                        # or you may want to process all the segment data as
                        # a single chunk, e.g.:
                        another_function_to_process_all_segments(ray_data.all_data)
                        # where ray_data.all_data returns a StructuredZRDSegmentData
                        # object holding all the segment data for all rays in the
                        # ray_data instance

        .. note::

            In maximum bytes mode (see above), the approximate maximum number of
            segments to read is determined by dividing `block_size` by the size,
            in bytes, of each ray segment. The latter value (bytes per segment)
            can be computed via:

            .. code:: python

                import ansys.zos.com as pyzos
                import numpy as np

                np.dtype(pyzos.ZRDRaySegment.get_dtypes(quantity_as_float=True)).itemsize

            This value is technically system dependent, but will typically be 232 bytes.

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

            with opsys.tools.run_nsc_ray_trace_zrd().open_zrd() as zrd:
                while ray_data := zrd.read(block_size="10 MB"):
                    # process ray_data
        """
        rays = []
        dtypes = ZRDRaySegment.get_dtypes(quantity_as_float=True)

        if isinstance(block_size, str):
            block_size = Quantity(block_size)
        if isinstance(block_size, Quantity):
            if block_size.to_base_units().u != Unit("bit"):
                raise ValueError(
                    f"block_size argument must be an integer (number of rays mode) or a "
                    "Quantity, or str converting to Quantity, with memory size units."
                )

            block_size_bytes = block_size.to("byte")
            bytes_per_seg = np.dtype(ZRDRaySegment.get_dtypes(quantity_as_float=True)).itemsize
            max_segs_to_read = int(block_size_bytes.m / bytes_per_seg)

            num_segs_read = 0
            for ray in self:
                if num_segs_read >= max_segs_to_read:
                    break

                num_segs_read += ray.num_segments
                rays.append(ray._read_into_structured_array(cached_dtypes=dtypes))
        else:
            if not isinstance(block_size, numbers.Integral):
                raise TypeError()

            for i, ray in enumerate(self):
                if i == block_size:
                    break

                rays.append(ray._read_into_structured_array(cached_dtypes=dtypes))

        return StructuredZRDRayData(rays, self._units_map)

    def read_all(self):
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
        dtypes = ZRDRaySegment.get_dtypes(quantity_as_float=True)
        return StructuredZRDRayData(
            [ray._read_into_structured_array(cached_dtypes=dtypes) for ray in self],
            self._units_map,
        )
