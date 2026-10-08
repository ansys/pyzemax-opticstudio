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

"""Result classes for NSC ray tracing tool executions."""

from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Generator, Optional
import weakref

from ...._typing import TypeVar
from ....enums.files import ZRDFormatType
from ....enums.tools import ToolType
from ....utilities._type_aliases import RealQuantityTy
from ....utilities.strings import quoted
from ..base import BaseExecMetadata
from .generic import ToolOutput

if TYPE_CHECKING:
    from ....results.outputs.tools.zrd import StructuredZRDFullRayData, ZRDResultsReader, _Ty_StructuredZRDRayData

logger = logging.getLogger(__name__)


@dataclass(frozen=True, eq=False)
class NscRayTraceExecMetadata(BaseExecMetadata):
    """Non-sequential ray trace execution metadata."""

    total_energy: RealQuantityTy
    """Total energy of rays in the non-sequential ray trace execution."""
    lost_energy: RealQuantityTy
    """Energy of rays lost in the non-sequential ray trace execution."""
    lost_thresh: RealQuantityTy
    """Threshold for lost energy in the non-sequential ray trace execution."""

    _name_formatter = {
        **BaseExecMetadata._name_formatter,
        "lost_thresh": "Lost Energy Threshold",
    }


T_NscRayTraceExecMetaData = TypeVar(
    "T_NscRayTraceExecMetaData",
    bound=NscRayTraceExecMetadata,
    default=NscRayTraceExecMetadata,
)


class NscRayTraceOutput(ToolOutput[T_NscRayTraceExecMetaData]):
    """Results from the execution of :meth:`.NscRayTraceTool.run`."""

    def __init__(self, metadata: T_NscRayTraceExecMetaData, *args, **kwargs):
        """Initialize the output."""
        super().__init__(ToolType.NSCRayTrace, metadata, *args, **kwargs)

    @property
    def description(self) -> str:
        """Brief description of the output."""
        return "NSC Ray Trace Execution"


@dataclass(frozen=True, eq=False)
class NscRayTraceGenZRDExecMetadata(NscRayTraceExecMetadata):
    """Non-sequential ray trace, with ZRD generation, execution metadata."""

    zrd_file: Path
    """Path to the ZRD file generated during the non-sequential ray trace execution."""
    zrd_file_size: RealQuantityTy
    """Size of the ZRD file generated during the non-sequential ray trace execution."""
    zrd_format: ZRDFormatType
    """Format of the ZRD file generated during the non-sequential ray trace execution."""

    _name_formatter = {
        **NscRayTraceExecMetadata._name_formatter,
        "zrd_file": "ZRD File",
        "zrd_file_size": "ZRD File Size",
        "zrd_format": "ZRD Format",
    }

    _value_formatter = {
        **NscRayTraceExecMetadata._value_formatter,
        "zrd_file": quoted,
        "zrd_file_size": "~#P",
    }


class NscRayTraceZRDOutput(NscRayTraceOutput[NscRayTraceGenZRDExecMetadata]):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a ZRD file."""

    def __init__(self, metadata: NscRayTraceGenZRDExecMetadata, opsys, *args, **kwargs):
        """Initialize the output."""
        super().__init__(metadata, *args, **kwargs)

        self._opsys = weakref.ref(opsys)

    @property
    def zrd_file(self) -> Path:
        """Path to the ZRD file on disk."""
        return self.metadata.zrd_file

    def delete_zrd(self) -> bool:
        """Delete the :attr:`.NscRayTraceZRDOutput.zrd_file` from disk.

        Returns
        -------
        success : bool
            Whether the file existed and was successfully deleted.
        """
        if not self.zrd_file.is_file():
            logger.error("The ZRD file '%s' does not exist, so cannot be deleted.", self.zrd_file)
            return False

        self.zrd_file.unlink()
        return not self.zrd_file.is_file()

    @contextmanager
    def open_zrd(self, show_progress: bool = False) -> Generator["ZRDResultsReader", None, None]:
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
            with opsys.tools.run_nsc_ray_trace(rayfile=True).open_zrd() as zrd_handler:
                rays_at_det = [] # we may want to collect all the rays which hit a detector

                # Read the ZRD file in blocks, e.g. 1E4 rays at a time in this case
                while ray_block := zrd_handler.read(block_size=10000):
                    segs = ray_block.data # get segment data for all 1E4 rays as one block

                    # Create a filtered block of segment data, e.g.:
                    segs_at_det = segs[segs.hit_obj = detector.number]

                    # Find the rays in the block which contain segments that hit the detector
                    rays_at_det.extend(ray_block.each_ray_where(lambda d: d.hit_obj == detector.number))
        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the ray database reader tool progress.

            Default: False

        Yields
        ------
        reader : :class:`.ZRDResultsReader`
            A context-managed ZRD results reader for the associated ZRD file.
        """
        from ....launcher import get_zos

        with get_zos().tools.nsc.open_zrd_reader(self._opsys()) as zrd_reader:
            zrd_reader.zrd_file = self.metadata.zrd_file
            zrd_reader._zrd_format = self.metadata.zrd_format

            yield zrd_reader.run(show_progress=show_progress)

    def read_all_rays(self, show_progress: bool = False) -> "_Ty_StructuredZRDRayData":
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
        data : :class:`.StructuredMultiRayCollection`
            An object containing all of the ray data.

        Examples
        --------
        Run a NSC Ray Trace, generating a default ZRD file, then read this file and get all
        the rays which hit a detector with x, y values greater than zero:

        .. code:: python

            # Get the first detector object in the system
            det = opsys.find(lambda obj: obj.is_detector)

            # Execute a NSC Ray Trace, auto-generating a ZRD file with the default name
            rays = opsys.tools.run_nsc_ray_trace(rayfile=True).read_all_rays()

            # Retrieve a block of the full segment data for each ray which satisfies the
            # condition (applied to all segments) given to rays_where...
            filtered_rays = rays.rays_where(
                # ... which, in this case, is: hits detector, and has (x,y) values above zero
                lambda d: (d.hit_obj == det.number) & (d.x > 0) & (d.y > 0)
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
            rays = opsys.tools.run_nsc_ray_trace(
                # and specify format_type as "UFD" for Uncompressed Full Data ZRD format
                rayfile=zmx.ZRDFileOption("my_zrd_file", format_type="UFD"))
            ).read_all_rays()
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
        with self.open_zrd() as zrd_handler:
            return zrd_handler.read_all(show_progress=show_progress)


@dataclass(frozen=True, eq=False)
class NscRayTraceExplicitRaysExecMetadata(NscRayTraceExecMetadata):
    """Non-sequential ray trace, with explicit rays, execution metadata."""

    num_rays: int
    """Number of explicit rays used in the non-sequential ray trace execution."""

    _name_formatter = {
        **NscRayTraceExecMetadata._name_formatter,
        "num_rays": "Number of Explicit Rays",
    }


class NscRayTraceExplicitRaysOutput(NscRayTraceOutput[NscRayTraceExplicitRaysExecMetadata]):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace used explicit rays."""

    def __init__(self, metadata: NscRayTraceExplicitRaysExecMetadata, opsys, tmp_zrd: Path, *args, **kwargs):
        """Initialize the output."""
        super().__init__(metadata, *args, **kwargs)

        self._opsys = weakref.ref(opsys)
        self._tmp_zrd = tmp_zrd

        self.__rays: Optional["StructuredZRDFullRayData"] = None

    @property
    def rays(self) -> "StructuredZRDFullRayData":
        """The rays which were traced, as a :class:`.StructuredZRDFullRayData` object.

        This is lazily loaded from the temporary ZRD file generated during the ray trace execution.
        """
        self._read_rays()
        return self.__rays  # pyright: ignore[reportReturnType]

    def _read_rays(self):
        from ....launcher import get_zos

        if self.__rays is None:
            with get_zos().tools.nsc.open_zrd_reader(self._opsys()) as zrd_reader:
                zrd_reader.zrd_file = self._tmp_zrd
                zrd_reader._zrd_format = ZRDFormatType.UncompressedFullData

                self.__rays = zrd_reader.run().read_all(show_progress=False)  # type: ignore


@dataclass(frozen=True, eq=False)
class NscRayTraceGenSourceExecMetadata(NscRayTraceExecMetadata):
    """Non-sequential ray trace, with source file generation, execution metadata."""

    source_file: Path
    """Path to the generated source file."""

    _name_formatter = {
        **NscRayTraceExecMetadata._name_formatter,
        "source_file": "Generated Source File",
    }

    _value_formatter = {
        **NscRayTraceExecMetadata._value_formatter,
        "source_file": quoted,
    }


class NscRayTraceSourceOutput(NscRayTraceOutput[NscRayTraceGenSourceExecMetadata]):
    """Specialization of :class:`.NscRayTraceOutput` when the ray trace produced a "source" file."""

    def __init__(self, metadata: NscRayTraceGenSourceExecMetadata, *args, **kwargs):
        """Initialize the output."""
        super().__init__(metadata, *args, **kwargs)

    @property
    def source_file(self) -> Path:
        """Path to the source file on disk."""
        return self.metadata.source_file

    def delete_source_file(self) -> bool:
        """Delete the source file from disk.

        Returns
        -------
        success : bool
            Whether the file existed and was successfully deleted.
        """
        if not self.source_file.is_file():
            logger.error("The source file '%s' does not exist, so cannot be deleted.", self.source_file)
            return False

        self.source_file.unlink()
        return not self.source_file.is_file()
