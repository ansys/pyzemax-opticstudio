"""Result classes for NSC ray tracing tool executions."""

from contextlib import contextmanager
from pathlib import Path
import weakref

from ....enums.files import ZRDFormatType
from ....enums.tools import ToolType
from .generic import ToolOutput


class NscRayTraceOutput(ToolOutput):
    """Results from the execution of :meth:`.NscRayTraceTool.run`."""

    def __init__(
        self,
        opsys,
        total_ray_energy,
        dead_ray_errors,
        dead_ray_thresh,
        key: str = None,
        label: str = None,
    ):
        """Construct the output."""
        super().__init__(ToolType.NSCRayTrace, key=key, label=label)
        # TODO (sjr) Change these to Quantity in units of the system Source Units
        self.__total_ray_energy = float(total_ray_energy)
        self.__dead_ray_errors = float(dead_ray_errors)
        self.__dead_ray_thresh = float(dead_ray_thresh)

        self._opsys = weakref.ref(opsys)

    @property
    def lost_energy(self):
        """Lost energy from terminated rays."""
        return self.__dead_ray_errors

    @property
    def lost_thresh(self):
        """Threshold for terminated ray energy."""
        return self.__dead_ray_thresh

    @property
    def total_energy(self):
        """Total energy of all traced rays."""
        return self.__total_ray_energy


class NscRayTraceZRDOutput(NscRayTraceOutput):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a ZRD file."""

    def __init__(
        self,
        opsys,
        total_ray_energy,
        dead_ray_errors,
        dead_ray_thresh,
        zrd_file: Path,
        zrd_format: ZRDFormatType,
        key: str = None,
        label: str = None,
    ):
        """Construct the output."""
        super().__init__(
            opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh, key=key, label=label
        )
        self.__zrd_file = zrd_file
        self.__zrd_format = zrd_format

    @property
    def zrd_file(self) -> Path:
        """The path of the generated ZRD file."""
        return self.__zrd_file

    @property
    def zrd_format(self) -> ZRDFormatType:
        """The format of the generated ZRD file."""
        return self.__zrd_format

    @contextmanager
    def open_zrd(self, show_progress: bool = False):
        """Read the :attr:`.NscRayTraceZRDOutput.zrd_file` in a context-managed block.

        This is a convenience method which will automatically open, and manage, a new
        :class:`.RayDatabaseReaderTool`, set its :attr:`.RayDatabaseReaderTool.zrd_file`
        setting to the ZRD file associated with this object, then yield the return of
        :meth:`RayDatabaseReaderTool.run`.

        As such, one can then read the rays from a generated ZRD file with this simple
        pattern:

        .. code:: python

            # Run a NSC Ray Trace, producing a ZRD file with default name, then
            # read rays from this file using the open_zrd method of this class
            with opsys.tools.run_nsc_ray_trace_zrd().open_zrd() as zrd_handler:
                rays_at_det = [] # we may want to collect all the rays which hit a detector

                # Read the ZRD file in blocks, e.g. 1E4 rays at a time in this case
                while ray_block := zrd_handler.read(block_size=10000):
                    segs = ray_block.data # get segment data for all 1E4 rays as one block

                    # Create a filtered block of segment data, e.g.:
                    segs_at_det = segs[segs.hit_obj = detector.number]

                    # Find the rays in the block which contain segments that hit the detector
                    rays_at_det.extend(ray_block.rays_where(lambda d: d.hit_obj == detector.number))
        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False
        """
        from .... import _SESSION

        with _SESSION.zos.tools.nsc.open_zrd_reader(self._opsys()) as zrd_reader:
            zrd_reader.zrd_file = self.zrd_file
            zrd_reader._zrd_format = self.zrd_format

            yield zrd_reader.run(show_progress=show_progress)

    def read_all_rays(self, show_progress: bool = False):
        """Read all the rays from the :attr:`.NscRayTraceZRDOutput.zrd_file`.

        .. warning::

            This will attempt to read *all* the rays into memory at once. If the ZRD file is very
            large then this may fail or result in a degradation in system performance.

            Consider using :meth:`.ZRDResultsReader.read` instead for very large files, where you
            can specify the number of rays or amount of memory to read per call to this method.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False

        Returns
        -------
        data : :class:`.StructuredZRDRayData`
            An object containing all of the ray data.

        Examples
        --------
        Run a NSC Ray Trace, generating a default ZRD file, then read this file and get all
        the rays which hit a detector with x, y values greater than zero:

        .. code:: python

            # Get the first detector object in the system
            det = opsys.find(lambda obj: obj.is_detector)

            # Execute a NSC Ray Trace, auto-generating a ZRD file with the default name
            rays = opsys.tools.run_nsc_ray_trace_zrd().read_all_rays()

            # Retrieve a list of the full segment data for each ray which satisfies...
            filtered_rays = list(
                # ... the condition (applied to all segments) given to rays_where...
                rays.rays_where(
                    # ... which, in this case, is: hits detector, and has (x,y) values above zero
                    lambda d: (d.hit_obj == det.number) & (d.x > 0) & (d.y > 0)
                )
            )

        Execute a NSC Ray Trace, generating a ZRD file, then read this file and obtain
        the segments which hit the detector in order to plot a quiver-spot diagram:

        .. code:: python

            import numpy as np
            import matplotlib.cm as cm
            import matplotlib.colors as colors
            import matplotlib.pyplot as plt

            # ...

            # Get the first detector object in the system
            det = opsys.find(lambda obj: obj.is_detector)

            # Execute a NSC Ray Trace, generating a ZRD file named "my_zrd_file.ZRD"
            rays = opsys.tools.run_nsc_ray_trace_zrd(
                # and specify format_type as "UFD" for Uncompressed Full Data ZRD format
                rayfile=pyzos.ZRDFileOption("my_zrd_file", format_type="UFD"))
            )
            segs = rays.data # get all the segment data as one block

            # Obtain only the segments which hit the detector
            segs_at_det = segments[segments.hit_obj == det.number]

            # To plot a quiver-spot diagram we need (x,y) and (l,m) data:
            x_det = segs_at_det.x
            y_det = segs_at_det.y
            l_det = segs_at_det.l
            m_det = segs_at_det.m

            M = np.hypot(l_det, m_det) # compute magnitude of (l,m) vector to use as color data

            # Now plot the results. Note we use the .m property of x_det and y_det as these
            # are Quantity objects, so .m gets us the magnitude as a numpy array...
            plt.quiver(x_det.m, y_det.m, l_det, m_det, M, angles="xy", scale_units="xy", scale=1)

            plt.gca().set_aspect("equal")
            # ... and the .u property gets us the units of these quantities
            plt.xlabel(f"x [{x_det.u:~P}]")
            plt.ylabel(f"y [{y_det.u:~P}]")
            plt.grid(alpha=0.5)

            # Make a colorbar using the (l,m) magnitude values
            sm = cm.ScalarMappable(cmap=cm.viridis, norm=colors.Normalize(np.min(M), np.max(M)))
            cbar = plt.colorbar(sm, ax=plt.gca())
            cbar.set_label(r"$|(l,m)|$")

            plt.show()

        """
        with self.open_zrd(show_progress) as zrd_handler:
            return zrd_handler.read_all()


class NscRayTraceSourceOutput(NscRayTraceOutput):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a "source" file."""

    def __init__(
        self,
        opsys,
        total_ray_energy,
        dead_ray_errors,
        dead_ray_thresh,
        source_file: Path,
        key: str = None,
        label: str = None,
    ):
        """Construct the output."""
        super().__init__(
            opsys, total_ray_energy, dead_ray_errors, dead_ray_thresh, key=key, label=label
        )
        self.__source_file = source_file

    @property
    def source_file(self) -> Path:
        """The path of the generated source file."""
        return self.__source_file
