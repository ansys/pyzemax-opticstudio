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
            with opsys.tools.run_nsc_ray_trace_zrd().open_zrd() as zrd_file:
                for ray in zrd_file: # iterate over generator of all rays
                    for seg in ray:  # iterate over generator of each segment
                        print(seg)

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
        """
        with self.open_zrd(show_progress) as zrd_file:
            return zrd_file.read_all()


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
