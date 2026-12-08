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

"""Non-sequential optical system wrapper class and associated logic."""

from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Callable, Generator, Iterator, Literal, Optional, Sequence, Union, cast, overload
import weakref

from rich.table import Table as _rich_Table

from ..enums import NscObjectType
from ..enums.conn import LicenseType
from ..env import logtrace, temp_action_system_status_log_verbosity, tighten_log_level
from ..nsc_objects import NscObject, NscObjectData
from ..nsc_objects._mapper import wrap_nsc_object
from ..nsc_objects.detectors import DetectorObject
from ..nsc_objects.detectors.rectangle import BaseDetectorRectangleObjectData
from ..nsc_objects.sources import SourceObject, SourceObjectData
from ..sysdata import NscSystemData
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, DoubleArrayTy, RealQuantityTy
from ..utilities.data import BaseFrozenData
from ..utilities.net import get_zosapi_symbol, make_dotnet_list, raise_if_disconnected, raise_if_owner_destroyed
from ..utilities.reqs import requires_zos
from ..utilities.units import lens_quantity, to_quantity
from .base import OpticalSystem

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions
    from rich.console import OverflowMethod

    from ..analyses import NscSystemAnalyses
    from ..enums.nscobjects import _Ty_ProxyNscObjectTypes
    from ..nsc_objects.detectors.polar import DetectorPolarObject, DetectorPolarObjectData
    from ..nsc_objects.detectors.rectangle import (
        DetectorColorObject,
        DetectorColorObjectData,
        DetectorRectangleObject,
        DetectorRectangleObjectData,
    )
    from ..nsc_objects.nscobj import ProxyNscObject
    from ..nsc_objects.nullobj import NullObject, NullObjectData
    from ..nsc_objects.plane_geometries import (
        AnnulusObject,
        AnnulusObjectData,
        EllipseObject,
        EllipseObjectData,
        RectangleObject,
        RectangleObjectData,
        TriangleObject,
        TriangleObjectData,
    )
    from ..nsc_objects.sources.diffractive import SourceDiffractiveObject, SourceDiffractiveObjectData
    from ..nsc_objects.sources.diode import SourceDiodeObject, SourceDiodeObjectData
    from ..nsc_objects.sources.ellipse import SourceEllipseObject, SourceEllipseObjectData
    from ..nsc_objects.sources.filament import SourceFilamentObject, SourceFilamentObjectData
    from ..nsc_objects.sources.file import (
        SourceDLLObject,
        SourceDLLObjectData,
        SourceEULUMDATFileObject,
        SourceEULUMDATFileObjectData,
        SourceFileObject,
        SourceFileObjectData,
        SourceIESNAFileObject,
        SourceIESNAFileObjectData,
        SourceImportedObject,
        SourceImportedObjectData,
    )
    from ..nsc_objects.sources.gauss import SourceGaussianObject, SourceGaussianObjectData
    from ..nsc_objects.sources.point import SourcePointObject, SourcePointObjectData
    from ..nsc_objects.sources.radial import SourceRadialObject, SourceRadialObjectData
    from ..nsc_objects.sources.ray import SourceRayObject, SourceRayObjectData
    from ..nsc_objects.sources.rectangle import SourceRectangleObject, SourceRectangleObjectData
    from ..nsc_objects.sources.reference import SourceReferenceObject, SourceReferenceObjectData
    from ..nsc_objects.sources.tube import SourceTubeObject, SourceTubeObjectData
    from ..nsc_objects.sources.two_angle import SourceTwoAngleObject, SourceTwoAngleObjectData
    from ..nsc_objects.sources.volume import (
        SourceVolumeCylindricalObject,
        SourceVolumeCylindricalObjectData,
        SourceVolumeEllipseObject,
        SourceVolumeEllipseObjectData,
        SourceVolumeRectangularObject,
        SourceVolumeRectangularObjectData,
    )
    from ..nsc_objects.standard import (
        StandardLensObject,
        StandardLensObjectData,
        StandardSurfaceObject,
        StandardSurfaceObjectData,
    )
    from ..nsc_objects.stops import (
        StopEllipticalObject,
        StopEllipticalObjectData,
        StopRectangularObject,
        StopRectangularObjectData,
    )
    from ..results.outputs.tools.tracing import StructuredMultiRayCollection, StructuredRaySegmentArray
    from ..tools import NscSystemTools
    from ..tools.arghelpers import ExplicitNscRays

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NscDrawRayTraceOptions(BaseFrozenData):
    """Options for the automatic ray trace visualization in :meth:`.NscSystem.draw`."""

    num_rays_per_source: int | dict[str, int] | None = None
    """Number of rays to trace per source.

    If specified as an integer, all sources trace that number of rays.

    If specified as a dictionary, the keys should be source names and the values the number of rays for
    each source. Include a wildcard key, "*", to specify the number of rays for all other sources not
    explicitly listed in this dictionary. If the wildcard is not included, those excluded sources
    trace the number of rays given by their :attr:`.SourceObject.num_layout_rays` attribute.

    If set to ``None``, the default behavior is to use the :attr:`.SourceObject.num_layout_rays`
    attribute for each source.
    """
    use_polarization: bool = False
    """Whether to use polarization in the ray trace."""
    enable_splitting: bool = False
    """Whether to enable ray splitting in the ray trace."""
    enable_scattering: bool = False
    """Whether to enable ray scattering in the ray trace."""
    ray_filter: str | None = None
    """A filter to apply to the rays during the ray trace."""


@dataclass(frozen=True, init=False)
class NscDrawExplicitRayTraceOptions(NscDrawRayTraceOptions):
    """Options for the automatic ray trace visualization in :meth:`.NscSystem.draw` when using explicit rays."""

    explicit_rays: "ExplicitNscRays"
    """The explicit rays to use in the ray trace."""

    def __init__(
        self,
        explicit_rays: Union["ExplicitNscRays", DoubleArrayTy],
        *,
        use_polarization: bool = False,
        enable_splitting: bool = False,
        enable_scattering: bool = False,
        ray_filter: str | None = None,
    ):
        """Initialize the options for ray trace visualization with explicit rays.

        Parameters
        ----------
        explicit_rays : :class:`.ExplicitNscRays` | :class:`numpy.ndarray`
            The explicit rays to use in the ray trace.

            This can be given as either:
                - an instance of :class:`.ExplicitNscRays` directly
                - a :class:`~numpy.ndarray` of shape ``(N, M)``, where ``N`` is the number of rays and ``M`` is the
                  number of parameters per ray. The method :meth:`.ExplicitNscRays.from_array` is then used to
                  convert this array into an instance of :class:`.ExplicitNscRays`.

        use_polarization : bool
            Whether to use polarization in the ray trace.

            Default: False

        enable_splitting : bool
            Whether to enable ray splitting in the ray trace.

            Default: False

        enable_scattering : bool
            Whether to enable ray scattering in the ray trace.

            Default: False

        ray_filter : str | None
            A filter to apply to the rays during the ray trace.

            Default: None
        """
        from ..tools.arghelpers import ExplicitNscRays

        super().__init__(
            num_rays_per_source=0,  # switch off all other sources, since we are using explicit rays
            use_polarization=use_polarization,
            enable_splitting=enable_splitting,
            enable_scattering=enable_scattering,
            ray_filter=ray_filter,
        )

        if not isinstance(explicit_rays, ExplicitNscRays):
            explicit_rays = ExplicitNscRays.from_array(explicit_rays)
        object.__setattr__(self, "explicit_rays", explicit_rays)


class NscSystem(OpticalSystem[NscObject, NscObjectData, NscSystemData]):
    """A non-sequential optical system.

    See :ref:`working_with_nonseq_sys` for details and examples on using this class.
    """

    def _init_data(self):
        self._sysdata = NscSystemData(self.TheSystem.SystemData, self)
        self.__sequences: NscSequenceList | None = None
        self._refresh_all_containers()

    def _check_index(self, index: int) -> int:
        if index < 1 or index > self.num_objects:
            raise ValueError(f"Index {index} is not in object range [1, {self.num_objects}]")

        return index - 1

    def _refresh_container(self):
        super()._refresh_container()

        NCE = self.NCE
        with temp_action_system_status_log_verbosity("Off"):
            for i in range(NCE.NumberOfObjects):
                NCERow = NCE.GetObjectAt(i + 1)
                if NCERow is None:
                    raise RuntimeError(f"Could not retrieve NCE Row number: {i + 1}")

                self._append_component(wrap_nsc_object(NCERow, self))
        self._auto_check_status("StructuralChanges")

    @property
    def analyses(self) -> "NscSystemAnalyses":
        """An interface to open and run non-sequential analyses on the optical system."""
        from ..analyses import NscSystemAnalyses

        return NscSystemAnalyses(self)

    @property
    def is_seq(self) -> Literal[False]:
        """Whether the system is in sequential mode."""
        return False

    @property
    def num_objects(self) -> int:
        """Number of NSC objects in the system."""
        return len(self)

    @property
    def num_sources(self) -> int:
        """Number of source objects in the system."""
        return sum(1 for obj in self if obj.is_source)

    @property
    def num_detectors(self) -> int:
        """Number of detector objects in the system."""
        return sum(1 for obj in self if obj.is_detector)

    @property
    def stop_object(self) -> Optional[Union["StopEllipticalObject", "StopRectangularObject"]]:
        """The first stop object in the system, if any."""
        for obj in self:
            if obj.is_stop_object:
                return cast(Union["StopEllipticalObject", "StopRectangularObject"], obj)
        return None

    @property
    def system_data(self) -> NscSystemData:
        """Get the wrapped system explorer data."""
        return super().system_data

    @property
    def tools(self) -> "NscSystemTools":
        """An interface to open and run non-sequential tools on the optical system."""
        from ..tools import NscSystemTools

        return NscSystemTools(self)

    @property
    def sequences(self) -> "NscSequenceList":
        """A Pythonic mutable wrapper around the NSC sequence selector list.

        This property caches a single :class:`.NscSequenceList` instance per
        :class:`.NscSystem` instance to support efficient batch operations with
        :meth:`.NscSequenceList.open_session`.
        """
        if self.__sequences is None:
            self.__sequences = NscSequenceList(self)
        return self.__sequences

    @property
    @raise_if_disconnected
    def NCE(self):
        """The underlying Non-Sequential Component Editor object.

        Type: ``ZOSAPI.Editors.NCE.INonSeqEditor``
        """
        return self.TheSystem.NCE

    @staticmethod
    def _change_NCERow_type(NCERow, obj_type: NscObjectType):
        if obj_type.value != int(NCERow.Type):
            prev_type = NscObjectType(int(NCERow.Type))
            NCERow.ChangeType(NCERow.GetObjectTypeSettings(type(NCERow.Type)(obj_type.value)))
            logtrace(
                logger,
                "Changed nsc object type of NCERow number %d from %s -> %s",
                NCERow.ObjectNumber,
                prev_type.name,
                obj_type.name,
            )

    # fmt: off
    # Overloads keyed on specific NscObjectType enums
    @overload
    def append(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "NullObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardLensObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopEllipticalObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopRectangularObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDiffractiveObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceDiode, "SourceDiode"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDiodeObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceDLL, "SourceDLL"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDLLObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEULUMDATFileObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceFilament, "SourceFilament"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceFilamentObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceFile, "SourceFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceFileObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceGaussianObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceIESNAFileObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceImported, "SourceImported"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceImportedObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourcePointObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceRadial, "SourceRadial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRadialObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceRay, "SourceRay"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRayObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceObject, "SourceObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceReferenceObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRectangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceTube, "SourceTube"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceTubeObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceTwoAngleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeCylindricalObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeRectangularObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorColorObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorPolarObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AnnulusObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EllipseObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "RectangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TriangleObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: "_Ty_ProxyNscObjectTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def append(self, obj_type: NscObjectType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> NscObject: ... # noqa: E501
    # Overloads keyed on specific NscObjectData subclasses
    @overload
    def append(self, *, data: "NullObjectData", key: str | None = ..., **kwargs) -> "NullObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StandardLensObjectData", key: str | None = ..., **kwargs) -> "StandardLensObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StandardSurfaceObjectData", key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StopEllipticalObjectData", key: str | None = ..., **kwargs) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def append(self, *, data: "StopRectangularObjectData", key: str | None = ..., **kwargs) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceDiffractiveObjectData", key: str | None = ..., **kwargs) -> "SourceDiffractiveObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceDiodeObjectData", key: str | None = ..., **kwargs) -> "SourceDiodeObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceDLLObjectData", key: str | None = ..., **kwargs) -> "SourceDLLObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceEULUMDATFileObjectData", key: str | None = ..., **kwargs) -> "SourceEULUMDATFileObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceFilamentObjectData", key: str | None = ..., **kwargs) -> "SourceFilamentObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceFileObjectData", key: str | None = ..., **kwargs) -> "SourceFileObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceGaussianObjectData", key: str | None = ..., **kwargs) -> "SourceGaussianObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceIESNAFileObjectData", key: str | None = ..., **kwargs) -> "SourceIESNAFileObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceImportedObjectData", key: str | None = ..., **kwargs) -> "SourceImportedObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourcePointObjectData", key: str | None = ..., **kwargs) -> "SourcePointObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceRadialObjectData", key: str | None = ..., **kwargs) -> "SourceRadialObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceRayObjectData", key: str | None = ..., **kwargs) -> "SourceRayObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceReferenceObjectData", key: str | None = ..., **kwargs) -> "SourceReferenceObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceRectangleObjectData", key: str | None = ..., **kwargs) -> "SourceRectangleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceTubeObjectData", key: str | None = ..., **kwargs) -> "SourceTubeObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceTwoAngleObjectData", key: str | None = ..., **kwargs) -> "SourceTwoAngleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceVolumeCylindricalObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeCylindricalObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceVolumeEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "SourceVolumeRectangularObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeRectangularObject": ... # noqa: E501
    @overload
    def append(self, *, data: "DetectorRectangleObjectData", key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "DetectorColorObjectData", key: str | None = ..., **kwargs) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def append(self, *, data: "DetectorPolarObjectData", key: str | None = ..., **kwargs) -> "DetectorPolarObject": ... # noqa: E501
    @overload
    def append(self, *, data: "AnnulusObjectData", key: str | None = ..., **kwargs) -> "AnnulusObject": ... # noqa: E501
    @overload
    def append(self, *, data: "EllipseObjectData", key: str | None = ..., **kwargs) -> "EllipseObject": ... # noqa: E501
    @overload
    def append(self, *, data: "RectangleObjectData", key: str | None = ..., **kwargs) -> "RectangleObject": ... # noqa: E501
    @overload
    def append(self, *, data: "TriangleObjectData", key: str | None = ..., **kwargs) -> "TriangleObject": ... # noqa: E501
    # fmt: on

    def append(
        self,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
        """Append a new NSC object at the end of the optical system.

        If neither ``obj_type`` nor ``data`` are specified, then the object type of the added
        NSC object defaults to a :class:`.NullObject`.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str | None
            Optional type of object to add. Use this alongside the relevant ``kwargs`` to
            add a specific object type.

            Default: None, which results in a :class:`.NullObject` being added if ``data`` is also None.

        data : :class:`.NscObjectData` | None
            Optional object specific data. Specifying this changes the added object
            type to correspond to the type associated with the object data. This is an
            alternative to giving ``obj_type`` and ``kwargs``.

            Default: None

        key : str | None
            Optional alias / key to assign to the object.

            Default: None

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified ``obj_type`` for setting
            object specific data for the added object.

        Returns
        -------
        obj : :class:`.NscObject`
            The object which was added.

        Raises
        ------
        ValueError
            If both ``obj_type`` and ``data`` are given as not-None arguments.

        RuntimeError
            If the object could not be added via the underlying ZOS-API.

        Examples
        --------
        Add a :class:`.NullObject` with default values:
        >>> opsys.append()

        Add a :class:`.DetectorRectangle` object by specifying the object type and relevant parameters:
        >>> opsys.append("DetectorRectangle", x_half_width=5, y_half_width=8)
        or
        >>> opsys.append(data=zmx.nsc_objects.DetectorRectangleObjectData(x_half_width=5, y_half_width=8))

        Add an object with units explicitly given in the parameters:
        >>> opsys.append("StopElliptical", clear_sdia_x="3 cm", clear_sdia_y=zmx.Quantity(1.2, "inch"))

        Add an object with the same data (a copy) of an existing object:
        >>> opsys.append(data=opsys[1].getdata())

        Modify an object after appending it:
        >>> obj = opsys.append("StandardLens")
        >>> obj.front_curv = 0.1
        >>> obj.back_curv = -0.2
        """
        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.AddObject()
        if NCERow is None:
            raise RuntimeError(f"Failed to add {obj_type.name} object to system '{self.name}'")

        logtrace(logger, "Added NCERow object to system '%s'", self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Added a new %s object at the end of system '%s'", obj_type.name, self.name)
        return self._append_component(obj, key=key)

    def reset_detectors(self):
        """Clear all data from all detectors in the system."""
        with self.tools.open_nsc_ray_trace() as tool:
            tool.clear_detectors()

    def filter_detectors(self) -> Generator[DetectorObject, None, None]:
        """Retrieve an iterator yielding all NSC objects in the system which are detectors.

        Yields
        ------
        detector : :class:`.DetectorObject`
            Each detector object in the system is yielded one at a time.
        """
        for obj in self:
            if obj.is_detector:
                yield cast(DetectorObject, obj)

    def filter_sources(self) -> Generator[SourceObject, None, None]:
        """Retrieve an iterator yielding all NSC objects in the system which are sources.

        Yields
        ------
        source : :class:`.SourceObject`
            Each source object in the system is yielded one at a time.
        """
        for obj in self:
            if obj.is_source:
                yield cast(SourceObject, obj)

    # fmt: off
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"]) -> "NullObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> "StandardLensObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"]) -> "SourceDiffractiveObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceDiode, "SourceDiode"]) -> "SourceDiodeObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceDLL, "SourceDLL"]) -> "SourceDLLObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"]) -> "SourceEULUMDATFileObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceFilament, "SourceFilament"]) -> "SourceFilamentObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceFile, "SourceFile"]) -> "SourceFileObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"]) -> "SourceGaussianObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"]) -> "SourceIESNAFileObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceImported, "SourceImported"]) -> "SourceImportedObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> "SourcePointObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceRadial, "SourceRadial"]) -> "SourceRadialObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceRay, "SourceRay"]) -> "SourceRayObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceObject, "SourceObject"]) -> "SourceReferenceObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"]) -> "SourceRectangleObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceTube, "SourceTube"]) -> "SourceTubeObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"]) -> "SourceTwoAngleObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"]) -> "SourceVolumeCylindricalObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"]) -> "SourceVolumeRectangularObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"]) -> "DetectorPolarObject": ... # noqa: E501
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"]) -> "AnnulusObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> "EllipseObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> "RectangleObject": ...
    @overload
    def find_type(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"]) -> "TriangleObject": ...
    @overload
    def find_type(self, obj_type: "_Ty_ProxyNscObjectTypes") -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def find_type(self, obj_type: NscObjectType | str) -> NscObject: ...
    # fmt: on

    def find_type(self, obj_type: NscObjectType | str):
        """Find the first NSC object in the system of the specified type.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            The type of object to find.

        Returns
        -------
        object : :class:`.NscObject`
            The first object of the specified type.

        Raises
        ------
        StopIteration
            If no object of the specified type is found.

        Examples
        --------
        Find the first :class:`.AnnulusObject` in the system:
        >>> opsys.find_type(zmx.NscObjectType.Annulus)

        Find the first :class:`.StandardSurfaceObject` in the system by specifying the type as a string:
        >>> opsys.find_type("StandardSurface")
        """
        if isinstance(obj_type, str):
            obj_type = NscObjectType[obj_type]

        for obj in self:
            if obj.obj_type == obj_type:
                return obj

        raise StopIteration(f"No object of type '{obj_type.name}' found in system '{self.name}'")

    # fmt: off
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.NullObject, "NullObject"]) -> Generator["NullObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"]) -> Generator["StandardLensObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"]) -> Generator["StandardSurfaceObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"]) -> Generator["StopEllipticalObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"]) -> Generator["StopRectangularObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"]) -> Generator["SourceDiffractiveObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceDiode, "SourceDiode"]) -> Generator["SourceDiodeObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceDLL, "SourceDLL"]) -> Generator["SourceDLLObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"]) -> Generator["SourceEllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"]) -> Generator["SourceEULUMDATFileObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceFilament, "SourceFilament"]) -> Generator["SourceFilamentObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceFile, "SourceFile"]) -> Generator["SourceFileObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"]) -> Generator["SourceGaussianObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"]) -> Generator["SourceIESNAFileObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceImported, "SourceImported"]) -> Generator["SourceImportedObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"]) -> Generator["SourcePointObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceRadial, "SourceRadial"]) -> Generator["SourceRadialObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceRay, "SourceRay"]) -> Generator["SourceRayObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceObject, "SourceObject"]) -> Generator["SourceReferenceObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"]) -> Generator["SourceRectangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceTube, "SourceTube"]) -> Generator["SourceTubeObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"]) -> Generator["SourceTwoAngleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"]) -> Generator["SourceVolumeCylindricalObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"]) -> Generator["SourceVolumeEllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"]) -> Generator["SourceVolumeRectangularObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"]) -> Generator["DetectorRectangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"]) -> Generator["DetectorColorObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"]) -> Generator["DetectorPolarObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Annulus, "Annulus"]) -> Generator["AnnulusObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"]) -> Generator["EllipseObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"]) -> Generator["RectangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: Literal[NscObjectType.Triangle, "Triangle"]) -> Generator["TriangleObject", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, obj_type: "_Ty_ProxyNscObjectTypes") -> Generator["ProxyNscObject", None, None]: ...  # noqa: E501
    @overload
    def filter_type(self, obj_type: NscObjectType | str) -> Generator[NscObject, None, None]: ... # noqa: E501
    # fmt: on

    def filter_type(self, obj_type: NscObjectType | str):
        """Filter NSC objects in the system by the specified type.

        Parameters
        ----------
        obj_type : :class:`.NscObjectType` | str
            The type of object to filter by.

        Yields
        ------
        obj : :class:`.NscObject`
            Each object of the specified type in the system is yielded one at a time.

        Examples
        --------
        Filter all :class:`.SourceEllipseObject` objects in the system:
        >>> source_ellipses = list(opsys.filter_type(zmx.NscObjectType.SourceEllipse))

        Filter all objects of type :class:`.SourcePointObject` using a string:
        >>> source_points = list(opsys.filter_type("SourcePoint"))
        """
        if isinstance(obj_type, str):
            obj_type = NscObjectType[obj_type]

        for obj in self:
            if obj.obj_type == obj_type:
                yield obj

    # fmt: off
    # Overloads keyed on specific NscObjectType enums
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.NullObject, "NullObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "NullObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StandardLens, "StandardLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardLensObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StandardSurface, "StandardSurface"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StopElliptical, "StopElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopEllipticalObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.StopRectangular, "StopRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "StopRectangularObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceDiffractive, "SourceDiffractive"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDiffractiveObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceDiode, "SourceDiode"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDiodeObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceDLL, "SourceDLL"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceDLLObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceEllipse, "SourceEllipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceEULUMDATFile, "SourceEULUMDATFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceEULUMDATFileObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceFilament, "SourceFilament"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceFilamentObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceFile, "SourceFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceFileObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceGaussian, "SourceGaussian"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceGaussianObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceIESNAFile, "SourceIESNAFile"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceIESNAFileObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceImported, "SourceImported"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceImportedObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourcePoint, "SourcePoint"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourcePointObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceRadial, "SourceRadial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRadialObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceRay, "SourceRay"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRayObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceObject, "SourceObject"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceReferenceObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceRectangle, "SourceRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceRectangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceTube, "SourceTube"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceTubeObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceTwoAngle, "SourceTwoAngle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceTwoAngleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceVolumeCylindrical, "SourceVolumeCylindrical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeCylindricalObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceVolumeElliptical, "SourceVolumeElliptical"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.SourceVolumeRectangular, "SourceVolumeRectangular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "SourceVolumeRectangularObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.DetectorRectangle, "DetectorRectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.DetectorColor, "DetectorColor"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorColorObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.DetectorPolar, "DetectorPolar"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DetectorPolarObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Annulus, "Annulus"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AnnulusObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Ellipse, "Ellipse"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EllipseObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Rectangle, "Rectangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "RectangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: Literal[NscObjectType.Triangle, "Triangle"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TriangleObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: "_Ty_ProxyNscObjectTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxyNscObject": ...  # noqa: E501
    @overload
    def insert(self, index: int, obj_type: NscObjectType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> NscObject: ... # noqa: E501
    # Overloads keyed on specific NscObjectData subclasses
    @overload
    def insert(self, index: int, *, data: "NullObjectData", key: str | None = ..., **kwargs) -> "NullObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StandardLensObjectData", key: str | None = ..., **kwargs) -> "StandardLensObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StandardSurfaceObjectData", key: str | None = ..., **kwargs) -> "StandardSurfaceObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StopEllipticalObjectData", key: str | None = ..., **kwargs) -> "StopEllipticalObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StopRectangularObjectData", key: str | None = ..., **kwargs) -> "StopRectangularObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceDiffractiveObjectData", key: str | None = ..., **kwargs) -> "SourceDiffractiveObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceDiodeObjectData", key: str | None = ..., **kwargs) -> "SourceDiodeObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceDLLObjectData", key: str | None = ..., **kwargs) -> "SourceDLLObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceEllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceEULUMDATFileObjectData", key: str | None = ..., **kwargs) -> "SourceEULUMDATFileObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceFilamentObjectData", key: str | None = ..., **kwargs) -> "SourceFilamentObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceFileObjectData", key: str | None = ..., **kwargs) -> "SourceFileObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceGaussianObjectData", key: str | None = ..., **kwargs) -> "SourceGaussianObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceIESNAFileObjectData", key: str | None = ..., **kwargs) -> "SourceIESNAFileObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceImportedObjectData", key: str | None = ..., **kwargs) -> "SourceImportedObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourcePointObjectData", key: str | None = ..., **kwargs) -> "SourcePointObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceRadialObjectData", key: str | None = ..., **kwargs) -> "SourceRadialObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceRayObjectData", key: str | None = ..., **kwargs) -> "SourceRayObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceReferenceObjectData", key: str | None = ..., **kwargs) -> "SourceReferenceObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceRectangleObjectData", key: str | None = ..., **kwargs) -> "SourceRectangleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceTubeObjectData", key: str | None = ..., **kwargs) -> "SourceTubeObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceTwoAngleObjectData", key: str | None = ..., **kwargs) -> "SourceTwoAngleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceVolumeCylindricalObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeCylindricalObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceVolumeEllipseObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeEllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "SourceVolumeRectangularObjectData", key: str | None = ..., **kwargs) -> "SourceVolumeRectangularObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DetectorRectangleObjectData", key: str | None = ..., **kwargs) -> "DetectorRectangleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DetectorColorObjectData", key: str | None = ..., **kwargs) -> "DetectorColorObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DetectorPolarObjectData", key: str | None = ..., **kwargs) -> "DetectorPolarObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "AnnulusObjectData", key: str | None = ..., **kwargs) -> "AnnulusObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "EllipseObjectData", key: str | None = ..., **kwargs) -> "EllipseObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "RectangleObjectData", key: str | None = ..., **kwargs) -> "RectangleObject": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "TriangleObjectData", key: str | None = ..., **kwargs) -> "TriangleObject": ... # noqa: E501
    # fmt: on

    def insert(
        self,
        index: int,
        obj_type: NscObjectType | str | None = None,
        data: NscObjectData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> NscObject:
        """Insert a new NSC object at the specified index of the optical system.

        If neither ``obj_type`` nor ``data`` are specified, then the object type of the inserted
        object defaults to a :class:`.NullObject`.

        Parameters
        ----------
        index : int
            Object number at which to insert the new object.

        obj_type : :class:`.NscObjectType` | str | None
            Optional type of object to add. Use this alongside the relevant ``kwargs`` to
            add a specific object.

            Default: None, which results in a :class:`.NullObject` being added if ``data`` is also None.

        data : :class:`.NscObjectData` | None
            Optional object specific data. Specifying this changes the inserted object
            type to correspond to the type associated with the object data.

            Default: None

        key : str | None
            Optional alias / key to assign to the object.

            Default: None

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified ``obj_type`` for setting
            object specific data for the added object.

        Returns
        -------
        object : :class:`.NscObject`
            The object which was inserted.

        Raises
        ------
        ValueError
            If ``obj`` is a number which is not in the expected range.

            If both ``obj_type`` and ``data`` are given as not-None arguments.

        RuntimeError
            If the object could not be inserted via the underlying ZOS-API.
        """
        self._check_index(index)

        if obj_type and data:
            raise ValueError("Cannot specify both 'obj_type' and 'data'!")

        if obj_type:
            if isinstance(obj_type, str):
                obj_type = NscObjectType[obj_type]
        else:
            obj_type = data.obj_type if data else NscObjectType.NullObject
        obj_type.verify_version()

        NCERow = self.NCE.InsertNewObjectAt(index)
        if NCERow is None:
            raise RuntimeError(f"Failed to insert {obj_type.name} object at index {index} of system '{self.name}'")

        logtrace(logger, "Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        self._change_NCERow_type(NCERow, obj_type)

        obj = wrap_nsc_object(NCERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        logger.info("Inserted a new %s object at index %d of system '%s'", obj_type.name, index, self.name)
        return self._insert_component(obj, key=key)

    def modify_reference_objects(
        self,
        first: NscObject | str | int,
        last: NscObject | str | int,
        reference: NscObject | str | int = 0,
    ):
        """Modify the reference objects for a range of NSC objects in the system.

        This updates the :attr:`.NscObject.ref_object` attribute for all objects in the range from ``first`` to ``last``
        (inclusive) to point to the specified ``reference`` object. The position and rotation of each of these objects
        are modified to retain their current position and orientation relative to the new reference object.

        Parameters
        ----------
        first : :class:`.NscObject` | str | int
            The first object in the range to modify.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Front Lens")
                - an integer object number (1-based indexing)

        last : :class:`.NscObject` | str | int
            The last object in the range to modify.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Back Lens")
                - an integer object number (1-based indexing)

        reference : :class:`.NscObject` | str | int
            The reference object to set for the range of objects.

            This can be given as:

                - a :class:`.NscObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Coord Ref Obj")
                - an integer object number (1-based indexing)
                - 0, representing the global coordinate system

            Default: 0, such that the objects are referenced to the global coordinate system.

        Raises
        ------
        ValueError
            If ``first`` is greater than ``last``, or if ``reference`` is greater than or equal to ``first``.
        RuntimeError
            If the reference objects could not be modified via the underlying ZOS-API.
        """
        if isinstance(first, NscObject):
            first = first.number
        else:
            first = self[first].number
        if isinstance(last, NscObject):
            last = last.number
        else:
            last = self[last].number

        if first > last:
            raise ValueError(f"First object number ({first}) must be less than or equal to last object number ({last})")

        if isinstance(reference, NscObject):
            reference = reference.number
        else:
            if reference != 0:
                reference = self[reference].number
            reference = int(reference)

        if reference >= first:
            raise ValueError(f"Reference object number ({reference}) must be less than first object number ({first})")

        status = self.NCE.ModifyReferenceObjects(first, last, reference)
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of ModifyReferenceObjects tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(
            "Modified reference objects for system '%s' from object %d to %d with %s",
            self.name,
            first,
            last,
            f"reference object {reference}" if reference else "global coordinate reference",
        )

    def reload_all(self) -> int:
        """Reload all NSC objects in the system which depend on external data file(s).

        Returns
        -------
        num_reloaded : int
            The number of objects which were reloaded.
        """
        self.NCE.ReloadAllObjects()
        return sum(int(obj._supports_reloading) for obj in self)

    def remove(self, comp: NscObject | str | int) -> NscObjectData:
        """Remove a NSC object from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove an object. For
            example:

            .. code:: python

                del opsys[5]
                # is equivalent to
                opsys.remove(5)

                del opsys["rear"]
                # is equivalent to
                opsys.remove(opsys["rear"])

        Parameters
        ----------
        obj : :class:`.NscObject` | str | int
            The object, object name, or number of the object, to remove.

        Returns
        -------
        data : :class:`.NscObjectData`
            The data associated with the removed object.

        Raises
        ------
        ValueError
            If ``obj`` is a number which is not in the expected range.

        RuntimeError
            If the object could not be removed via the underlying ZOS-API.
        """
        obj = comp
        if isinstance(obj, NscObject):
            obj = obj.number
        else:
            obj = self[obj].number

        index = self._check_index(obj)
        data = self._comps[index].getdata()

        if not self.NCE.RemoveObjectAt(obj):
            raise RuntimeError(f"Failed to remove object number {obj} from system '{self.name}'")

        logger.info("Removed object number %d (%s) from system '%s'", obj, data.description, self.name)
        return self._remove_component(obj, data)

    def draw(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        color: str | None = "gray",
        color_by: Literal["object"] | None = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        surface_opacity: float | dict[int, float] | None = 0.85,
        rays: Optional[
            Union[
                "StructuredMultiRayCollection",
                "StructuredRaySegmentArray",
                Sequence[Union["StructuredRaySegmentArray", "StructuredMultiRayCollection"]],
                str,
                Path,
                bool,
                NscDrawRayTraceOptions,
            ]
        ] = True,
        ray_color: str = "gold",
        ray_color_by: Literal["segment", "wavelength", "source"] | None = "segment",
        ray_cmap: Optional[Union[str, "Colormap"]] = None,
        ray_opacity: float = 1.0,
        ray_line_width: float = 1.0,
        ray_render_lines_as_tubes: bool = True,
        ray_tube_radius: float | None = None,
        ray_split_on_level_reset: bool = True,
        ray_max: int | None = None,
        mark_ray_intercepts: bool | Literal["only"] = False,
        show_ray_read_progress: bool = True,
        show_edges: bool = False,
        smooth_shading: bool = True,
        show_scalar_bar: bool = False,
        lighting: bool = True,
        off_screen: bool | None = None,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Visualize the optical system using a mesh export of the shaded model triangles.

        .. hint::

            See :ref:`visualize_nsc_systems` for more details and examples on using this method.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            The plotter instance to use for visualization. If None, a new plotter is created.

            Default: None

        title : str | bool
            The title of the plot. If True, uses the system title or file name.

            Default: True

        color : str | None
            The color to use for the surface meshes. Ignored if ``color_by`` is specified.

            Default: "gray"

        color_by : {"object"} | None
            The attribute to color surface meshes by.

            Default: None, which colors all meshes the same color specified by ``color``.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for surface mesh coloring. Ignored if ``color_by`` is None. The default
            colormap is defined by the underlying plotting library.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        surface_opacity : float | dict[int, float] | None
            The opacity of the surfaces.

            - If a float, this opacity is applied to all objects.
            - If a dict, keys are object numbers and values are per-object opacity fractions.
                The key ``-1`` acts as a default for objects not explicitly listed.

            Default: 0.85

        rays : ray-like data or str or Path or ray trace options
            The rays to visualize. This can be any of the following:

            - A single :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray`.
            - A sequence of :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray` objects, for
              visualizing multiple ray sets in the same plot.
            - A string or Path to a ZRD file containing ray trace results.
            - A :class:`NscDrawRayTraceOptions` object, which specifies options for performing an automatic ray trace
              to obtain rays for visualization.
            - A boolean, where True means to perform an automatic ray trace with default options (equivalent to
              using a :class:`NscDrawRayTraceOptions` object with default values) and False means to not visualize
              any rays.

            .. hint::

                See section "Specify ray patterns" in :ref:`visualize_nsc_systems` for more details and examples.

            Default: True, which means to perform an automatic ray trace with default options.

        ray_color : str
            The color of the rays. Ignored if ``ray_color_by`` is specified.

            Default: "gold", though this is ignored if ``ray_color_by`` is not changed from the default "segment".

        ray_color_by : {"segment", "wavelength", "source"} | None
            The attribute to color rays by.

            Default: "segment", which colors rays by their individual segments, resulting in rays which change color
            at each surface interaction.

        ray_cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for rays. Ignored if ``ray_color_by`` is None. The default colormap is defined
            by the underlying plotting library.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        ray_opacity : float
            The opacity of the rays.

            Default: 1.0

        ray_line_width : float
            The line width of the rays.

            Default: 1.0

        ray_render_lines_as_tubes : bool
            Whether to render rays as tubes.

            Default: False

        ray_tube_radius : float | None
            The radius of the ray tubes.

            Default: None

        ray_split_on_level_reset : bool
            Whether to split rays on level reset.

            Default: False

        ray_max : int | None
            The maximum number of rays to visualize.

            Default: None

        mark_ray_intercepts : bool | "only" = False
            Whether to mark ray intercept points on the shaded model mesh. If there are no
            rays then this option is ignored.

            - ``False``: draw only the ray line segments.
            - ``True``: draw both ray line segments and intercept points.
            - ``"only"``: draw only intercept points.

            Default: False

        show_ray_read_progress : bool
            Whether to show a progress bar when reading rays from a ZRD file. This is only applicable when the
            ``rays`` parameter is a string or Path to a ZRD file, or when ``rays`` is a :class:`NscDrawRayTraceOptions`
            object or ``True`` which performs an automatic ray trace to obtain rays for visualization.

            Default: True

        show_edges : bool
            Whether to show edges.

            Default: False

        smooth_shading : bool
            Whether to use smooth shading.

            Default: True

        show_scalar_bar : bool
            Whether to show the scalar bar.

            Default: True

        lighting : bool
            Whether to use lighting.

            Default: True

        off_screen : bool | None
            Whether to render off-screen. If ``None``, uses PyVista's global off-screen
            setting (for example, set via the ``PYVISTA_OFF_SCREEN`` environment variable).

            Default: None

        show : bool
            Whether to show the plot.

            Default: True

        **kwargs
            Additional keyword arguments.

        Returns
        -------
        pl : :class:`pyvista.Plotter`
            The plotter instance used for visualization.
        """
        if title == True:
            title = self.title or f"Visualization of '{self.filepath.name}'"
        with tighten_log_level("WARNING"):
            if rays is True or isinstance(rays, NscDrawRayTraceOptions):
                if rays is True:
                    rays = NscDrawRayTraceOptions()

                if isinstance(rays, NscDrawExplicitRayTraceOptions):
                    trace_out = self.tools.run_nsc_ray_trace(
                        show_progress=False,
                        explicit_rays=rays.explicit_rays,
                        num_rays_per_source=rays.num_rays_per_source,
                        use_pol=rays.use_polarization,
                        split_rays=rays.enable_splitting,
                        scatter_rays=rays.enable_scattering,
                        ray_filter=rays.ray_filter,
                    )
                    rays = trace_out.rays
                else:
                    # If rays are not given, perform an automatic ray trace (using the number of layout rays
                    # for each source) to obtain rays for visualization.

                    sources = list(self.filter_sources())
                    # Note: we do this manually here instead of using self.temp_params() context as the
                    #       caller may already be using that context when this function is called and
                    #       the current implementation would interfere with that context.
                    initial_source_rays = {
                        source.num_analysis_rays: source.num_analysis_rays.value for source in sources
                    }

                    try:
                        for source in sources:
                            if rays.num_rays_per_source is not None:
                                if isinstance(rays.num_rays_per_source, dict):
                                    source.num_analysis_rays = rays.num_rays_per_source.get(
                                        source.name, rays.num_rays_per_source.get("*", source.num_layout_rays.value)
                                    )
                                else:
                                    source.num_analysis_rays = rays.num_rays_per_source
                            else:
                                source.num_analysis_rays = source.num_layout_rays.value

                        if sum(source.num_analysis_rays.value for source in sources) > 0:
                            from ..tools.arghelpers import ZRDFileOption

                            with tempfile.NamedTemporaryFile(suffix=".zrd") as tmp_f:
                                rayfile_name = Path(tmp_f.name).name

                            trace_out = self.tools.run_nsc_ray_trace(
                                show_progress=False,
                                rayfile=ZRDFileOption(rayfile_name),
                                use_pol=rays.use_polarization,
                                split_rays=rays.enable_splitting,
                                scatter_rays=rays.enable_scattering,
                                ray_filter=rays.ray_filter,
                            )
                            if ray_max is None:
                                rays = trace_out.read_all_rays(show_progress=show_ray_read_progress)
                            else:
                                with trace_out.open_zrd() as reader:
                                    rays = reader.read(ray_max, show_progress=show_ray_read_progress)
                            trace_out.delete_zrd()
                        else:
                            rays = None
                    finally:
                        for p, init_num_rays in initial_source_rays.items():
                            p.value = init_num_rays

            if isinstance(rays, (str, Path)):
                zrd_file = Path(rays)
                with self.tools.open_zrd_reader() as reader:
                    results = reader.run(zrd_file=zrd_file)
                    rays = (
                        results.read_all(show_progress=show_ray_read_progress)
                        if ray_max is None
                        else results.read(ray_max, show_progress=show_ray_read_progress)
                    )

            if rays is False:
                rays = None

            return self.tools.run_shaded_model_visualization_export().pvplot(
                plotter=plotter,
                title=title,
                color=color,
                color_by=color_by,
                cmap=cmap,
                surface_opacity=surface_opacity,
                rays=rays,
                ray_color=ray_color,
                ray_color_by=ray_color_by,
                ray_cmap=ray_cmap,
                ray_opacity=ray_opacity,
                ray_line_width=ray_line_width,
                ray_render_lines_as_tubes=ray_render_lines_as_tubes,
                ray_tube_radius=ray_tube_radius,
                ray_split_on_level_reset=ray_split_on_level_reset,
                ray_max=ray_max,
                mark_ray_intercepts=mark_ray_intercepts,
                show_edges=show_edges,
                smooth_shading=smooth_shading,
                show_scalar_bar=show_scalar_bar,
                lighting=lighting,
                off_screen=off_screen,
                show=show,
                jupyter_backend=jupyter_backend,
                **kwargs,
            )

    # fmt: off
    @overload
    def static_draw(
        self,
        mode: Literal["3d layout"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    @overload # noqa: E301
    def static_draw(
        self,
        mode: Literal["shaded model"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: Literal["ignore", "consider", "50%"] = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    # fmt: on

    def static_draw(
        self,
        mode: Literal["3d layout", "shaded model"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        zrd_file: Path | str | None = None,
        ray_filter: str | None = None,
        use_polarization: bool = False,
        fletch_rays: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["source", "wave number", "wavelength", "segment"] = "segment",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", "Axes"]:
        """Generate a layout image of the system in the specified mode (3D layout or shaded model).

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            The figure in which to plot the layout. If ``None``, a new figure is created.

            Default: None

        resolution : tuple[int, int]
            The resolution of the exported layout image, in pixels, as a tuple of (x_pixels, y_pixels).

            Default: (1280, 720)

        zrd_file : pathlib.Path | str | None
            The ZRD file to use for the export.

            Default: None

        ray_filter : str | None
            The setting for the ray filter in the export.

            Default: None

        use_polarization : bool
            Whether to use polarization in the export.

            Default: False

        fletch_rays : bool
            Whether to fletch rays in the export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the export.

            Default: "standard"

        color_rays_by : {"source", "wave number", "wavelength", "segment"}
            The setting for coloring rays by source, wave number, wavelength, or segment in the export.

            Default: "segment"

        split_nsc_rays : bool
            Whether to split non-sequential component rays in the export.

            Default: False

        scatter_nsc_rays : bool
            Whether to scatter non-sequential component rays in the export.

            Default: False

        camera_elev : :class:`pint.Quantity` | float | int | str
            The camera elevation angle in degrees for the export.

            Default: 45

        camera_azim : :class:`pint.Quantity` | float | int | str
            The camera azimuth angle in degrees for the export.

            Default: 35

        camera_roll : :class:`pint.Quantity` | float | int | str
            The camera roll angle in degrees for the export.

            Default: -30

        invert : bool | "auto"
            Whether to automatically invert the layout image colors. If "auto", the image is
            inverted if the plotting mode is set to "dark" in matplotlib.

            Default: "auto"

        save_path : Path | str, optional
            Optional path at which to save the generated layout image. If ``None``, the
            image is not saved to disk.

            Default: None

        show : bool
            Whether to display the generated plot immediately. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: True

        Returns
        -------
        fig, ax : tuple[:class:`matplotlib.figure.Figure`, :class:`matplotlib.axes.Axes`]
            The figure and axes containing the generated layout plot.
        """
        with tempfile.NamedTemporaryFile(suffix=".png") as tmp_f:
            out_file = tmp_f.name

        xpixels, ypixels = resolution
        with tighten_log_level("WARNING"):
            match mode:
                case "3d layout":
                    out = self.tools.run_3d_layout_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        zrd_file=zrd_file,
                        ray_filter=ray_filter,
                        use_polarization=use_polarization,
                        fletch_rays=fletch_rays,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=split_nsc_rays,
                        scatter_nsc_rays=scatter_nsc_rays,
                        camera_elev=camera_elev,
                        camera_azim=camera_azim,
                        camera_roll=camera_roll,
                    )
                case "shaded model":
                    out = self.tools.run_shaded_model_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        zrd_file=zrd_file,
                        ray_filter=ray_filter,
                        use_polarization=use_polarization,
                        fletch_rays=fletch_rays,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=split_nsc_rays,
                        scatter_nsc_rays=scatter_nsc_rays,
                        camera_elev=camera_elev,
                        camera_azim=camera_azim,
                        camera_roll=camera_roll,
                        opacity=kwargs.pop("opacity", "50%"),
                        brightness=kwargs.pop("brightness", "50%"),
                    )

            if title is True:
                title = self.title or f"Layout of '{self.filepath.name}'"
            fig, ax = out.plot(fig=fig, invert=invert, show=show, title=title)
            out.delete_image_file()

        if save_path is not None:
            fig.savefig(save_path)
            logger.info("Saved layout figure to: '%s'", Path(save_path).resolve())
        return fig, ax

    def tabulate(
        self,
        enable_cmaps: bool = True,
        strip_zero_columns: bool = False,
        overflow: "OverflowMethod" = "fold",
        row_styler: Optional[Callable[[NscObject], str]] = None,
        show: bool = True,
        double_fmt=".5g",
        **kwargs,
    ) -> dict[NscObjectType | str, _rich_Table]:
        """Construct tables of the object data.

        Parameters
        ----------
        enable_cmaps : bool
            Whether to enable colormap-based styling for numeric parameters in the tables.

            Default: True

        strip_zero_columns : bool
            Whether to remove columns which contain only zero values, across all rows, from the tables.

            Default: False

        overflow : {"fold", "crop", "ellipsis", "ignore"}
            The overflow handling method for each table column.

            Default: "fold"

        row_styler : Callable[[:class:`.NscObject`], str] | None
            An optional function which, given an NSC object, returns a string representing
            the style to apply to the corresponding row in each table.

            Default: None

        show : bool
            Whether to display the generated tables via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in each table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Arguments to forward to each :class:`rich.table.Table` constructor.

        Returns
        -------
        tables : dict[:class:`.NscObjectType` | str, :class:`rich.table.Table`]
            A dictionary mapping each object type (and a special key ``"*"`` for the base
            object data) to the corresponding generated rich table.
        """
        return cast(
            dict[NscObjectType | str, _rich_Table],
            self._tabulate_base(
                enable_cmaps=enable_cmaps,
                strip_zero_columns=strip_zero_columns,
                overflow=overflow,
                categories={"sources": SourceObjectData, "flat_rect_detectors": BaseDetectorRectangleObjectData},
                row_styler=row_styler,
                show=show,
                double_fmt=double_fmt,
                **kwargs,
            ),
        )


_Ty_SequenceSpec = str | Sequence[object]
_Ty_SequenceSortType = Literal[
    "flux",
    "size",
    "num_diffractions",
    "ghost_order",
    "tir_order",
    "mean_path_length",
    "num_rays",
    "unique_count",
    "image_object_number",
]


@dataclass(frozen=True)
class NscSequenceElement(BaseFrozenData):
    """Immutable wrapper around one sequence element."""

    object_number: int
    """The object number of the sequence element."""
    face_number: int
    """The face number of the sequence element."""
    diffraction_order_x: int | None = None
    """The x diffraction order of the sequence element."""
    diffraction_order_y: int | None = None
    """The y diffraction order of the sequence element."""

    @property
    def has_diffraction(self) -> bool:
        """Whether any diffraction order is defined for this element."""
        return self.has_diffraction_x or self.has_diffraction_y

    @property
    def has_diffraction_x(self) -> bool:
        """Whether an x diffraction order is defined."""
        return self.diffraction_order_x is not None

    @property
    def has_diffraction_y(self) -> bool:
        """Whether a y diffraction order is defined."""
        return self.diffraction_order_y is not None

    @property
    def filter_str(self) -> str:
        """The filter string representation of this sequence element."""
        base = f"{self.object_number}.{self.face_number}"
        if self.has_diffraction:
            if self.has_diffraction_x and self.has_diffraction_y:
                return f"{base}/({self.diffraction_order_x},{self.diffraction_order_y})"
            elif self.has_diffraction_x:
                return f"{base}/({self.diffraction_order_x},*)"
            else:  # has_diffraction_y
                return f"{base}/(*,{self.diffraction_order_y})"
        return base

    @classmethod
    def from_api(cls, sequence_element) -> "NscSequenceElement":
        """Create an immutable wrapper from a raw ZOS-API SequenceElement."""
        if sequence_element is None:
            raise ValueError("Expected a valid sequence element, got None")

        diffraction_order_x = sequence_element.DiffractionOrderX
        diffraction_order_y = sequence_element.DiffractionOrderY

        return cls(
            object_number=int(sequence_element.ObjectNumber),
            face_number=int(sequence_element.FaceNumber),
            diffraction_order_x=None if diffraction_order_x is None else int(diffraction_order_x),
            diffraction_order_y=None if diffraction_order_y is None else int(diffraction_order_y),
        )

    def to_api(self):
        """Convert this immutable wrapper to a ZOS-API SequenceElement instance."""
        from ..utilities.net import get_zosapi_symbol

        SequenceElement = get_zosapi_symbol("Tools.Sequences.SequenceElement")
        if self.diffraction_order_x is None and self.diffraction_order_y is None:
            return SequenceElement(self.object_number, self.face_number)

        return SequenceElement(
            self.object_number,
            self.face_number,
            self.diffraction_order_x,
            self.diffraction_order_y,
        )


class NscSequence:
    """A mutable view onto one sequence entry in :class:`.NscSequenceList`."""

    def __init__(self, owner: "NscSequenceList", index: int, generation: int):
        """Initialize the sequence view."""
        self.__owner = weakref.ref(owner)
        self.__index = int(index)
        self.__generation = int(generation)

    @property
    @raise_if_owner_destroyed("sequence list", "sequence")
    def owner(self) -> "NscSequenceList":
        """The :class:`.NscSequenceList` which owns this sequence view."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    @property
    def is_stale(self) -> bool:
        """Whether this sequence view is stale due to structural list changes."""
        try:
            return self.__generation != self.owner._view_generation
        except RuntimeError:
            return True

    def _assert_not_stale(self):
        if self.is_stale:
            raise RuntimeError(
                "This sequence view is stale because the sequence list structure has changed. "
                "Retrieve a fresh sequence from opsys.sequences before continuing."
            )

    @property
    def index(self) -> int:
        """Zero-based index in the owning sequence list."""
        self._assert_not_stale()
        return self.__index

    @property
    def index1(self) -> int:
        """One-based index in the owning sequence list."""
        return self.index + 1

    def _snapshot(self):
        self._assert_not_stale()
        return self.owner._get_sequence_copy(self.__index)

    @property
    def name(self) -> str:
        """Name of the sequence."""
        return str(self._snapshot().Name)

    @name.setter
    def name(self, value: str):
        self.rename(value)

    @property
    def is_enabled(self) -> bool:
        """Whether the sequence is currently enabled."""
        return bool(self._snapshot().IsEnabled)

    @is_enabled.setter
    def is_enabled(self, value: bool):
        self.owner.set_enabled(self.index, value)

    @property
    def is_valid(self) -> bool:
        """Whether the sequence is currently valid."""
        return bool(self._snapshot().IsValid)

    @property
    def is_complete(self) -> bool:
        """Whether the sequence is complete, meaning it ends at a detector."""
        return bool(self._snapshot().IsComplete)

    @property
    def is_resolved(self) -> bool:
        """Whether the sequence has been resolved, such that the physical data are available."""
        return bool(self._snapshot().IsResolved)

    @property
    def flux(self) -> RealQuantityTy:
        """Total ending flux of the sequence."""
        return to_quantity(float(self._snapshot().Flux), self.owner.opsys.system_data.units.source_units)

    @property
    def mean_path_length(self) -> RealQuantityTy:
        """Mean path length of contributing rays."""
        return lens_quantity(float(self._snapshot().MeanPathLength), opsys=self.owner.opsys)

    @property
    def num_rays(self) -> int:
        """Number of rays contributing to this sequence."""
        return int(self._snapshot().NumRays)

    @property
    def num_diffractive_events(self) -> int:
        """Number of diffractive events in the sequence."""
        return int(self._snapshot().NumDiffractiveEvents)

    @property
    def num_diffractive_elements(self) -> int:
        """Number of diffractive elements in the sequence."""
        return int(self._snapshot().NumDiffractiveElements)

    @property
    def has_defined_stop(self) -> bool:
        """Whether the sequence has an explicitly defined stop element."""
        return bool(self._snapshot().HasDefinedStop)

    @property
    def has_ghost_order(self) -> bool:
        """Whether a ghost order value is resolved."""
        return bool(self._snapshot().HasGhostOrder)

    @property
    def ghost_order(self) -> int:
        """Ghost order of the sequence (or -1 when unresolved)."""
        return int(self._snapshot().GhostOrder)

    @property
    def has_tir_order(self) -> bool:
        """Whether a TIR order value is resolved."""
        return bool(self._snapshot().HasTIROrder)

    @property
    def tir_order(self) -> int:
        """TIR order of the sequence (or -1 when unresolved)."""
        return int(self._snapshot().TIROrder)

    @property
    def requires_splitting(self) -> bool:
        """Whether the sequence requires ray splitting to be enabled for correct ray tracing."""
        return (
            self.is_resolved and (self.ghost_order > 0 or self.num_diffractive_events > 0)
        ) or self.num_diffractive_elements > 0

    @property
    def are_all_elements_unique(self) -> bool:
        """Whether all sequence elements are unique."""
        return bool(self._snapshot().AreAllElementsUnique)

    @property
    def num_elements(self) -> int:
        """Number of elements in this sequence."""
        return int(self._snapshot().NumberOfElements)

    @property
    def source(self) -> NscSequenceElement:
        """Source sequence element, wrapped as :class:`.NscSequenceElement`."""
        return self._wrap_element(self._snapshot().Source)

    @property
    def stop(self) -> NscSequenceElement | None:
        """Stop sequence element, wrapped as :class:`.NscSequenceElement` when present."""
        stop = self._snapshot().Stop
        return None if stop is None else self._wrap_element(stop)

    @property
    def image(self) -> NscSequenceElement:
        """Image sequence element, wrapped as :class:`.NscSequenceElement`."""
        return self._wrap_element(self._snapshot().Image)

    @staticmethod
    def _wrap_element(sequence_element) -> NscSequenceElement:
        return NscSequenceElement.from_api(sequence_element)

    @property
    def elements(self) -> tuple[NscSequenceElement, ...]:
        """Elements of the sequence as immutable wrapper values."""
        return tuple(self._wrap_element(element) for element in self._snapshot().Elements)

    def get_element_at(self, index: int) -> NscSequenceElement:
        """Get one sequence element from the snapshot by zero-based index."""
        if index < 0:
            index += len(self)
        if index < 0 or index >= len(self):
            raise IndexError(f"Element index {index} is out of range for sequence of size {len(self)}")
        return self._wrap_element(self._snapshot().GetElementAt(index))

    def snapshot(self):
        """Return the underlying :class:`ISequence` snapshot copy."""
        return self._snapshot()

    def rename(self, new_name: str):
        """Rename this sequence."""
        self.owner.rename(self.index, new_name)

    def enable(self):
        """Enable this sequence."""
        return self.owner.enable(self.index)

    def disable(self):
        """Disable this sequence."""
        return self.owner.disable(self.index)

    def replace(self, sequence: _Ty_SequenceSpec):
        """Replace this sequence with new sequence content."""
        self.owner.replace(self.index, sequence)

    def offset_object_numbers(self, start_at_object: int, off: int, end_at_object: int | None = None) -> int:
        """Offset object numbers in this sequence."""
        return self.owner.offset_object_numbers(
            self.index,
            start_at_object=start_at_object,
            off=off,
            end_at_object=end_at_object,
        )

    def add_to_group(self, group_name: str):
        """Add this sequence to a named group."""
        self.owner.add_sequence_to_group(group_name, self.index)

    def remove_from_group(self, group_name: str):
        """Remove this sequence from a named group."""
        self.owner.remove_sequence_from_group(group_name, self.index)

    def delete(self):
        """Delete this sequence from its owner list."""
        self.owner.delete(self.index)

    def __len__(self) -> int:
        """Get the number of elements in the sequence."""
        return self.num_elements

    def __iter__(self) -> Iterator[NscSequenceElement]:
        """Iterate through sequence elements from a snapshot."""
        return iter(self.elements)

    def __getitem__(self, key: int) -> NscSequenceElement:
        """Get a sequence element by index."""
        return self.get_element_at(key)

    def __str__(self) -> str:
        """Make a string representation of the sequence content."""
        return ", ".join(element.filter_str for element in self.elements)

    def __repr__(self) -> str:
        """Make a representation of the sequence view."""
        return f"<NscSequence name={self.name!r}, index={self.index}>"


class NscSequenceGroup:
    """Pythonic wrapper around a named sequence group."""

    def __init__(self, owner: "NscSequenceList", name: str):
        """Initialize the group wrapper."""
        self.__owner = weakref.ref(owner)
        self.__name = str(name)

    @property
    @raise_if_owner_destroyed("sequence list", "sequence group")
    def owner(self) -> "NscSequenceList":
        """The :class:`.NscSequenceList` which owns this group wrapper."""
        return self.__owner()  # pyright: ignore[reportReturnType]

    def _snapshot(self):
        with self.owner._selector_context() as selector:
            return selector.GetSequenceGroup(self.__name)

    @property
    def name(self) -> str:
        """Current name of the sequence group."""
        return self.__name

    @property
    def names(self) -> tuple[str, ...]:
        """Names of sequences currently contained in this group."""
        return tuple(str(sequence.Name) for sequence in self._snapshot().Sequences)

    @property
    def sequences(self) -> tuple[NscSequence, ...]:
        """Live sequence views for all group members."""
        return tuple(self.owner.find(name) for name in self.names)

    def get(self, key: int | str, default: NscSequence | None = None) -> NscSequence | None:
        """Retrieve one sequence from this group by index or sequence name."""
        try:
            if isinstance(key, str):
                if key not in self:
                    return default
                return self.owner.find(key)

            names = self.names
            index = int(key)
            if index < 0:
                index += len(names)
            if index < 0 or index >= len(names):
                return default
            return self.owner.find(names[index])
        except (IndexError, KeyError, TypeError):
            return default

    def add(self, sequence: int | str | NscSequence):
        """Add one sequence to this group."""
        self.owner.add_sequence_to_group(self.__name, self.owner._resolve_sequence_ref(sequence))

    def remove(self, sequence: int | str | NscSequence):
        """Remove one sequence from this group.

        Raises
        ------
        KeyError
            If the specified sequence is not currently in this group.
        """
        sequence_name = self.owner._resolve_sequence_name(sequence)
        if sequence_name not in self:
            raise KeyError(f"Sequence '{sequence_name}' is not in group '{self.__name}'")

        self.owner.remove_sequence_from_group(self.__name, self.owner._resolve_sequence_ref(sequence))

    def discard(self, sequence: int | str | NscSequence):
        """Remove one sequence from this group if present."""
        try:
            self.remove(sequence)
        except KeyError:
            pass

    def rename(self, new_name: str):
        """Rename this group."""
        self.owner.rename_group(self.__name, new_name)
        self.__name = str(new_name)

    def delete(self):
        """Delete this group."""
        self.owner.remove_group(self.__name)

    def __len__(self) -> int:
        """Get the number of sequences currently in this group."""
        return int(self._snapshot().NumberOfSequences)

    def __iter__(self) -> Iterator[NscSequence]:
        """Iterate live sequence views in this group."""
        return iter(self.sequences)

    # fmt: off
    @overload
    def __getitem__(self, key: int | str) -> NscSequence: ...
    @overload
    def __getitem__(self, key: slice) -> list[NscSequence]: ...
    # fmt: on

    def __getitem__(self, key: int | str | slice) -> NscSequence | list[NscSequence]:
        """Get one group sequence by index or name, or many via slicing."""
        if isinstance(key, str):
            if key not in self:
                raise KeyError(f"Sequence '{key}' is not in group '{self.__name}'")
            return self.owner.find(key)

        names = self.names
        if isinstance(key, slice):
            return [self.owner.find(name) for name in names[key]]

        try:
            index = int(key)
        except (TypeError, ValueError) as ex:
            raise TypeError(f"Expected key to be int | str | slice, got {type(key)}") from ex

        if index < 0:
            index += len(names)
        if index < 0 or index >= len(names):
            raise IndexError(f"Group index {index} out of range for {len(names)} sequence(s)")

        return self.owner.find(names[index])

    def __contains__(self, item: object) -> bool:
        """Whether a sequence (or sequence name) is currently in this group."""
        group_names = set(self.names)
        if isinstance(item, str):
            return item in group_names

        if isinstance(item, NscSequence):
            if item.is_stale:
                return False
            return item.name in group_names

        return False

    def __repr__(self) -> str:
        """Make a representation of the sequence group."""
        return f"<NscSequenceGroup name={self.__name!r}, size={len(self)}>"

    def tabulate(
        self,
        max_rows: int | None = None,
        filter_fn: Callable[[NscSequence], bool] | None = None,
        overflow: "OverflowMethod" = "fold",
        show: bool = True,
        double_fmt: str = ".5g",
        **kwargs,
    ) -> _rich_Table:
        """Create a rich table of sequences currently in this group.

        Parameters
        ----------
        max_rows : int | None
            Optional limit for the number of displayed sequences after filtering.

            Default: None

        filter_fn : Callable[[:class:`.NscSequence`], bool] | None
            Optional predicate used to include only matching sequences.

            Default: None

        overflow : {"fold", "crop", "ellipsis", "ignore"}
            The overflow handling method for each table column.

            Default: "fold"

        show : bool
            Whether to display the generated table via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for floating point values in the table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Additional arguments forwarded to :class:`rich.table.Table`.

        Returns
        -------
        table : :class:`rich.table.Table`
            The generated rich table.
        """
        names = set(self.names)

        def _group_filter(sequence: NscSequence) -> bool:
            if sequence.name not in names:
                return False
            if filter_fn is None:
                return True
            return bool(filter_fn(sequence))

        return self.owner.tabulate(
            max_rows=max_rows,
            filter_fn=_group_filter,
            overflow=overflow,
            show=show,
            double_fmt=double_fmt,
            title=f"Sequences in group '{self.__name}'",
            **kwargs,
        )


class NscSequenceList:
    """Pythonic mutable wrapper around the NSC Sequence Selector list."""

    @requires_zos(version="25R2", license=LicenseType.PremiumEdition, feature_name="Sequence Selector")
    def __init__(self, opsys: "NscSystem"):
        """Initialize the sequence list wrapper."""
        self.__opsys = weakref.ref(opsys)
        self.__session_tool = None
        self.__session_depth = 0
        self.__view_generation = 0

    @property
    @raise_if_owner_destroyed("optical system", "sequence list")
    def opsys(self) -> "NscSystem":
        """The :class:`.NscSystem` which owns this sequence list."""
        return self.__opsys()  # pyright: ignore[reportReturnType]

    @property
    def _view_generation(self) -> int:
        return self.__view_generation

    def _mark_structural_change(self):
        self.__view_generation += 1

    def _open_selector_tool(self):
        from ..enums.tools import ToolType
        from ..tools.tool import Tool

        if sqs_tools := self.opsys.get_open_tools(ToolType.SequenceSelector):
            return sqs_tools[0]

        return Tool(ToolType.SequenceSelector, opsys=self.opsys)

    @contextmanager
    def _selector_context(self):
        if self.__session_tool is not None:
            yield self.__session_tool.TheTool
            return

        with self._open_selector_tool() as tool:
            yield tool.TheTool

    @contextmanager
    def open_session(self):
        """Keep the underlying sequence selector tool open within a context block."""
        if self.__session_tool is None:
            self.__session_tool = self._open_selector_tool()

        self.__session_depth += 1
        try:
            yield self
        finally:
            self.__session_depth -= 1
            if self.__session_depth == 0 and self.__session_tool is not None:
                self.__session_tool.close()
                self.__session_tool = None

    def _normalize_index(self, index: int, count: int | None = None) -> int:
        try:
            index = int(index)
        except (TypeError, ValueError) as ex:
            raise TypeError(f"Expected index to be an integer, got {type(index)}") from ex

        if count is None:
            count = len(self)

        if index < 0:
            index += count
        if index < 0 or index >= count:
            raise IndexError(f"Sequence index {index} out of range for {count} sequence(s)")
        return index

    def _resolve_sequence_index(self, key: int | str | NscSequence, count: int | None = None) -> int:
        """Resolve a sequence key (index or name) to a zero-based index."""
        if isinstance(key, NscSequence):
            if key.owner is not self:
                raise ValueError("Cannot use a sequence from another sequence list")
            if key.is_stale:
                raise RuntimeError("Cannot resolve stale sequence view; retrieve a fresh sequence before continuing")
            return self._normalize_index(key.index, count=count)

        if isinstance(key, str):
            index = self.index_of_name(key)
            if index is None:
                raise KeyError(f"No sequence named '{key}' exists")
            return index

        return self._normalize_index(key, count=count)

    def _resolve_sequence_ref(self, sequence: int | str | NscSequence, count: int | None = None) -> int:
        """Resolve a sequence ref (index, name, or view) to a zero-based index."""
        if isinstance(sequence, NscSequence):
            if sequence.owner is not self:
                raise ValueError("Sequence view does not belong to this sequence list")
            if sequence.is_stale:
                raise RuntimeError("Cannot resolve stale sequence view; retrieve a fresh sequence before continuing")
            return self._normalize_index(sequence.index, count=count)

        return self._resolve_sequence_index(sequence, count=count)

    def _resolve_sequence_name(self, sequence: int | str | NscSequence) -> str:
        """Resolve a sequence ref to a current sequence name."""
        if isinstance(sequence, str):
            return sequence
        if isinstance(sequence, NscSequence):
            return sequence.name
        return self._new_sequence_view(self._resolve_sequence_index(sequence)).name

    def _to_api_sequence_spec(self, sequence: _Ty_SequenceSpec):
        """Convert immutable sequence element wrappers to API sequence elements when needed."""
        if isinstance(sequence, str):
            return sequence

        converted = []
        for element in sequence:
            if isinstance(element, NscSequenceElement):
                converted.append(element.to_api())
            else:
                converted.append(element)
        return converted

    def _new_sequence_view(self, index: int) -> NscSequence:
        return NscSequence(self, index=index, generation=self.__view_generation)

    def _get_sequence_copy(self, index: int):
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._normalize_index(index, count=count)
            return selector.GetSequenceAt(index)

    @staticmethod
    def _format_bool(value: bool) -> str:
        return "Yes" if value else "No"

    @staticmethod
    def _format_float(value: float, double_fmt: str) -> str:
        return f"{float(value):{double_fmt}}"

    def _iter_filtered_sequences(
        self,
        max_rows: int | None = None,
        filter_fn: Callable[[NscSequence], bool] | None = None,
        source_sequences: Sequence[NscSequence] | None = None,
    ) -> Iterator[NscSequence]:
        if max_rows is not None and max_rows < 0:
            raise ValueError("Expected max_rows to be >= 0 or None")
        if max_rows == 0:
            return

        shown = 0
        sequences: Iterator[NscSequence]
        if source_sequences is None:
            sequences = iter(self)
        else:
            sequences = iter(source_sequences)

        for sequence in sequences:
            if filter_fn is not None and not filter_fn(sequence):
                continue
            yield sequence
            shown += 1
            if max_rows is not None and shown >= max_rows:
                break

    def _new_sequence_table(
        self,
        title: str,
        overflow: "OverflowMethod" = "fold",
        **kwargs,
    ) -> _rich_Table:
        table = _rich_Table(title=title, **kwargs)
        table.add_column("#", justify="right", no_wrap=True, overflow=overflow)
        table.add_column("Name", overflow=overflow)
        table.add_column("Sequence", overflow=overflow)
        flux_units = self.opsys.system_data.units.source_units
        table.add_column(f"Flux [{flux_units:~P}]", justify="right", no_wrap=True, overflow=overflow)
        lens_units = self.opsys.lens_units
        table.add_column(f"Mean Path Length [{lens_units:~P}]", justify="right", no_wrap=True, overflow=overflow)
        table.add_column("Ghost Order", justify="right", no_wrap=True, overflow=overflow)
        table.add_column("TIR Events", justify="right", no_wrap=True, overflow=overflow)
        return table

    def _add_sequence_table_row(self, table: _rich_Table, sequence: NscSequence, double_fmt: str):
        snapshot = sequence.snapshot()

        ghost_order = "-"
        if bool(snapshot.HasGhostOrder):
            ghost_order = str(int(snapshot.GhostOrder))

        tir_order = "-"
        if bool(snapshot.HasTIROrder):
            tir_order = str(int(snapshot.TIROrder))

        prestyle = "italic" if snapshot.IsComplete else ""
        table.add_row(
            str(sequence.index1),
            str(snapshot.Name),
            str(sequence),
            self._format_float(float(snapshot.Flux), double_fmt),
            self._format_float(float(snapshot.MeanPathLength), double_fmt),
            ghost_order,
            tir_order,
            style=prestyle + (" on red" if not snapshot.IsValid else (" on grey46" if not snapshot.IsEnabled else "")),
        )

    def __len__(self) -> int:
        """Get the number of sequences."""
        with self._selector_context() as selector:
            return int(selector.NumberOfSequences)

    def __iter__(self) -> Iterator[NscSequence]:
        """Iterate sequence views for the current sequence list snapshot."""
        count = len(self)
        return (self._new_sequence_view(i) for i in range(count))

    # fmt: off
    @overload
    def __getitem__(self, key: int | str) -> NscSequence: ...
    @overload
    def __getitem__(self, key: slice) -> list[NscSequence]: ...
    # fmt: on

    def __getitem__(self, key: int | str | slice) -> NscSequence | list[NscSequence]:
        """Retrieve one sequence view or a list of sequence views."""
        if isinstance(key, slice):
            count = len(self)
            return [self._new_sequence_view(i) for i in range(*key.indices(count))]

        return self._new_sequence_view(self._resolve_sequence_index(key))

    def __setitem__(self, key: int | str, sequence: _Ty_SequenceSpec):
        """Replace an existing sequence at index with new sequence content."""
        self.replace(self._resolve_sequence_index(key), sequence)

    def __delitem__(self, key: int | str | slice):
        """Delete one or more sequences by index."""
        if isinstance(key, slice):
            indices = list(range(*key.indices(len(self))))
            if not indices:
                return
            if indices == list(range(indices[0], indices[-1] + 1)):
                self.delete_range(indices[0], indices[-1] + 1)
            else:
                self.delete_many(indices)
            return

        self.delete(self._resolve_sequence_index(key))

    def __contains__(self, item: object) -> bool:
        """Whether a sequence name or sequence view exists in this list."""
        if isinstance(item, str):
            return self.contains_name(item)

        if isinstance(item, NscSequence):
            if item.owner is not self or item.is_stale:
                return False
            return 0 <= item.index < len(self)

        return False

    def __repr__(self) -> str:
        """Make a representation of the sequence list."""
        return f"<NscSequenceList size={len(self)}>"

    @property
    def number_of_groups(self) -> int:
        """Get the number of currently defined groups."""
        with self._selector_context() as selector:
            return int(selector.NumberOfGroups)

    @property
    def group_names(self) -> tuple[str, ...]:
        """Names of all currently defined groups."""
        with self._selector_context() as selector:
            return tuple(str(name) for name in selector.GroupNames)

    @property
    def groups(self) -> tuple[NscSequenceGroup, ...]:
        """All currently defined sequence groups as wrapped objects."""
        return tuple(NscSequenceGroup(self, name) for name in self.group_names)

    @property
    def names(self) -> tuple[str, ...]:
        """Names of all sequences in current order."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            return tuple(str(selector.GetSequenceAt(i).Name) for i in range(count))

    def contains_name(self, name: str) -> bool:
        """Whether a sequence with the given name exists."""
        with self._selector_context() as selector:
            return bool(selector.ContainsSequenceName(name))

    def index_of_name(self, name: str) -> int | None:
        """Index of sequence with matching name, or None if not present."""
        with self._selector_context() as selector:
            idx = int(selector.GetIndexOfSequenceByName(name))
            return None if idx < 0 else idx

    def get(self, key: int | str, default: NscSequence | None = None) -> NscSequence | None:
        """Retrieve a sequence by index or name, returning default on miss."""
        try:
            if isinstance(key, str):
                index = self.index_of_name(key)
                if index is None:
                    return default
                return self._new_sequence_view(index)

            return self._new_sequence_view(self._resolve_sequence_index(key))
        except (IndexError, KeyError, TypeError):
            return default

    def find(self, name: str) -> NscSequence:
        """Find a sequence by name, raising KeyError if not found."""
        index = self.index_of_name(name)
        if index is None:
            raise KeyError(f"No sequence named '{name}' exists")
        return self._new_sequence_view(index)

    def clear_sequences(self):
        """Remove all sequences while preserving groups."""
        with self._selector_context() as selector:
            selector.ClearSequences()
        self._mark_structural_change()

    def clear_all(self):
        """Remove all sequences and groups."""
        with self._selector_context() as selector:
            selector.ClearAll()
        self._mark_structural_change()

    def clear(self):
        """Alias for :meth:`.NscSequenceList.clear_sequences`."""
        self.clear_sequences()

    def delete(self, index: int | str | NscSequence):
        """Delete one sequence at the given index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            try:
                selector.DeleteSequence(index)
            except Exception as ex:
                raise RuntimeError(f"Failed to delete sequence at index {index}: {ex}")
        self._mark_structural_change()

    def delete_many(self, indices: Sequence[int]) -> int:
        """Delete multiple sequences by index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            normalized = sorted(set(self._normalize_index(index, count=count) for index in indices))
            deleted = int(selector.DeleteSequences(make_dotnet_list(*normalized, dtype=int)))

        if deleted > 0:
            self._mark_structural_change()
        return deleted

    def delete_range(self, start: int, end: int) -> int:
        """Delete sequences in zero-based range [start, end)."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            start, end, _ = slice(start, end).indices(count)
            deleted = int(selector.DeleteSequenceRange(start, end))

        if deleted > 0:
            self._mark_structural_change()
        return deleted

    def delete_invalid_sequences(self) -> int:
        """Delete all currently invalid sequences."""
        with self._selector_context() as selector:
            deleted = int(selector.DeleteInvalidSequences())

        if deleted > 0:
            self._mark_structural_change()
        return deleted

    def delete_incomplete_sequences(self) -> int:
        """Delete all currently incomplete sequences."""
        with self._selector_context() as selector:
            deleted = int(selector.DeleteIncompleteSequences())

        if deleted > 0:
            self._mark_structural_change()
        return deleted

    def delete_sequences_below_flux(self, min_flux: ConvertableToRealScalarQuantityTy) -> int:
        """Delete sequences with flux values lower than ``min_flux``.

        Parameters
        ----------
        min_flux : :class:`pint.Quantity` | float | int | str
            Minimum flux threshold below which sequences are deleted.

            If a value is specified without units, it is assumed to be in the source units of the system.

        Returns
        -------
        int
            Number of sequences deleted.
        """
        min_flux = float(to_quantity(min_flux, self.opsys.system_data.units.source_units).m)
        with self._selector_context() as selector:
            deleted = int(selector.DeleteSequencesBelowFlux(min_flux))

        if deleted > 0:
            self._mark_structural_change()
        return deleted

    def rename(self, index: int | str | NscSequence, new_name: str):
        """Rename a sequence at the specified index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            try:
                selector.RenameSequence(index, new_name)
            except Exception as ex:
                raise RuntimeError(f"Failed to rename sequence at index {index} to '{new_name}': {ex}")

    def enable(self, index: int | str | NscSequence) -> bool:
        """Enable a sequence at the specified index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            return bool(selector.EnableSequence(index))

    def disable(self, index: int | str | NscSequence) -> bool:
        """Disable a sequence at the specified index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            return bool(selector.DisableSequence(index))

    def set_enabled(self, index: int | str | NscSequence, value: bool) -> bool:
        """Set sequence enabled state at index."""
        return self.enable(index) if value else self.disable(index)

    def replace(self, index: int | str | NscSequence, sequence: _Ty_SequenceSpec):
        """Replace sequence content at index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            try:
                selector.ReplaceSequence(index, self._to_api_sequence_spec(sequence))
            except Exception as ex:
                raise RuntimeError(f"Failed to replace sequence at index {index}: {ex}")

    def add_sequence(self, sequence: _Ty_SequenceSpec) -> NscSequence:
        """Append a new sequence and return a view to the appended entry."""
        with self._selector_context() as selector:
            new_index = int(selector.NumberOfSequences)
            try:
                selector.AddSequence(self._to_api_sequence_spec(sequence))
            except Exception as ex:
                raise RuntimeError(f"Failed to add new sequence: {ex}")

        self._mark_structural_change()
        return self._new_sequence_view(new_index)

    def append(self, sequence: _Ty_SequenceSpec) -> NscSequence:
        """Alias for :meth:`.NscSequenceList.add_sequence`."""
        return self.add_sequence(sequence)

    def extend(self, sequences: Sequence[_Ty_SequenceSpec]):
        """Append multiple sequences in order."""
        for sequence in sequences:
            self.add_sequence(sequence)

    def load_sequences(self, file_path: Path | str):
        """Load sequence data from a file, replacing current sequences."""
        with self._selector_context() as selector:
            try:
                selector.LoadSequences(str(file_path))
            except Exception as ex:
                raise RuntimeError(f"Failed to load sequences from file '{file_path}': {ex}")
        self._mark_structural_change()

    def insert_sequences_from_file(self, file_path: Path | str):
        """Insert sequence data from a file, appending to current list."""
        with self._selector_context() as selector:
            try:
                selector.InsertSequencesFromFile(str(file_path))
            except Exception as ex:
                raise RuntimeError(f"Failed to insert sequences from file '{file_path}': {ex}")
        self._mark_structural_change()

    def save_sequences(self, file_path: Path | str, formatted: bool = False):
        """Save all current sequences to disk."""
        with self._selector_context() as selector:
            try:
                selector.SaveSequences(str(file_path), formatted)
            except Exception as ex:
                raise RuntimeError(f"Failed to save sequences to file '{file_path}': {ex}")

    def offset_object_numbers(
        self,
        index: int | str | NscSequence,
        start_at_object: int,
        off: int,
        end_at_object: int | None = None,
    ) -> int:
        """Offset object numbers in a sequence at index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            if end_at_object is None:
                return int(selector.OffsetObjectNumbersInSequence(index, start_at_object, off))
            return int(selector.OffsetObjectNumbersInSequence(index, start_at_object, end_at_object, off))

    def sort(self, sort_type: _Ty_SequenceSortType, reverse: bool = False):
        """Sort sequences according to one of the built-in sequence-selector sort modes.

        Parameters
        ----------
        sort_type : Literal[
            "flux",
            "size",
            "num_diffractions",
            "ghost_order",
            "tir_order",
            "mean_path_length",
            "num_rays",
            "unique_count",
            "image_object_number",
        ]
            The sort mode to apply.

        reverse : bool
            Whether to sort in descending order.

            Default: False
        """
        method_names = {
            "flux": ("SortByAscendingFlux", "SortByDescendingFlux"),
            "size": ("SortByAscendingSize", "SortByDescendingSize"),
            "num_diffractions": ("SortByAscendingNumDiffractions", "SortByDescendingNumDiffractions"),
            "ghost_order": ("SortByAscendingGhostOrder", "SortByDescendingGhostOrder"),
            "tir_order": ("SortByAscendingTIROrder", "SortByDescendingTIROrder"),
            "mean_path_length": ("SortByAscendingMeanPathLength", "SortByDescendingMeanPathLength"),
            "num_rays": ("SortByAscendingNumRays", "SortByDescendingNumRays"),
            "unique_count": ("SortByAscendingUniqueCount", "SortByDescendingUniqueCount"),
            "image_object_number": ("SortByAscendingImageObjectNumber", "SortByDescendingImageObjectNumber"),
        }.get(sort_type)

        if method_names is None:
            raise ValueError(f"Invalid sort_type '{sort_type}'")

        method_name = method_names[1] if reverse else method_names[0]

        with self._selector_context() as selector:
            getattr(selector, method_name)()
        self._mark_structural_change()

    def reset_default_sequence_names(self):
        """Reset names of non-custom sequences to default format."""
        with self._selector_context() as selector:
            selector.ResetDefaultSequenceNames()

    def reset_all_sequence_names(self):
        """Reset all sequence names to default format."""
        with self._selector_context() as selector:
            selector.ResetAllSequenceNames()

    def get_group_name_at(self, index: int) -> str:
        """Get group name at zero-based group index."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfGroups)
            if index < 0:
                index += count
            if index < 0 or index >= count:
                raise IndexError(f"Group index {index} out of range for {count} group(s)")
            return str(selector.GetGroupNameAt(index))

    def get_group(self, name: str, default: NscSequenceGroup | None = None) -> NscSequenceGroup | None:
        """Retrieve a sequence group wrapper by name, or default if not present."""
        return NscSequenceGroup(self, name) if name in self.group_names else default

    def get_sequence_group(self, group_name: str) -> NscSequenceGroup:
        """Get a wrapped sequence group object for the named group."""
        if group_name not in self.group_names:
            raise KeyError(f"No sequence group named '{group_name}' exists")
        return NscSequenceGroup(self, group_name)

    def make_new_group(self, group_name: str):
        """Create a new empty sequence group."""
        with self._selector_context() as selector:
            selector.MakeNewGroup(group_name)

    def add_sequence_to_group(self, group_name: str, index: int | str | NscSequence):
        """Add one sequence to a named group."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            selector.AddSequenceToGroup(group_name, index)

    def add_sequences_to_group(self, group_name: str, indices: Sequence[int]):
        """Add multiple sequences to a named group."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            normalized = tuple(self._normalize_index(index, count=count) for index in indices)
            selector.AddSequencesToGroup(group_name, make_dotnet_list(*normalized, dtype=int))

    def remove_sequence_from_group(self, group_name: str, index: int | str | NscSequence):
        """Remove one sequence from a named group."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            index = self._resolve_sequence_index(index, count=count)
            selector.RemoveSequenceFromGroup(group_name, index)

    def remove_sequences_from_group(self, group_name: str, indices: Sequence[int]):
        """Remove multiple sequences from a named group."""
        with self._selector_context() as selector:
            count = int(selector.NumberOfSequences)
            normalized = tuple(self._normalize_index(index, count=count) for index in indices)
            selector.RemoveSequencesFromGroup(group_name, make_dotnet_list(*normalized, dtype=int))

    def merge_sequence_groups(self, group_name_a: str, group_name_b: str):
        """Merge group B into group A."""
        with self._selector_context() as selector:
            selector.MergeSequenceGroups(group_name_a, group_name_b)

    def merge_sequence_groups_many(self, group_names: Sequence[str]):
        """Merge many groups into the first group name in the sequence."""
        with self._selector_context() as selector:
            selector.MergeSequenceGroups(make_dotnet_list(*group_names, dtype=str))

    def rename_group(self, group_name: str, new_name: str):
        """Rename a sequence group."""
        with self._selector_context() as selector:
            selector.RenameGroup(group_name, new_name)

    def remove_group(self, group_name: str):
        """Remove a named sequence group."""
        with self._selector_context() as selector:
            selector.RemoveGroup(group_name)

    def remove_all_groups(self) -> int:
        """Remove all groups, returning the number removed."""
        with self._selector_context() as selector:
            return int(selector.RemoveAllGroups())

    def apply_automatic_grouping(self):
        """Apply built-in automatic grouping to all sequences."""
        with self._selector_context() as selector:
            selector.ApplyAutomaticGrouping()

    def tabulate(
        self,
        max_rows: int | None = None,
        filter_fn: Callable[[NscSequence], bool] | None = None,
        overflow: "OverflowMethod" = "fold",
        show: bool = True,
        double_fmt: str = ".5g",
        title: str | None = None,
        **kwargs,
    ) -> _rich_Table:
        """Create a rich table of sequences in the current sequence list.

        Parameters
        ----------
        max_rows : int | None
            Optional limit for the number of displayed sequences after filtering.

            Default: None

        filter_fn : Callable[[:class:`.NscSequence`], bool] | None
            Optional predicate used to include only matching sequences.

            Default: None

        overflow : {"fold", "crop", "ellipsis", "ignore"}
            The overflow handling method for each table column.

            Default: "fold"

        show : bool
            Whether to display the generated table via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for floating point values in the table.

            Default: ``".5g"``

        title : str | None
            Optional title for the generated table.

            Default: None, such that a default title is used.

        kwargs: Keyword Arguments
            Additional arguments forwarded to :class:`rich.table.Table`.

        Returns
        -------
        table : :class:`rich.table.Table`
            The generated rich table.
        """
        from rich import box as _rich_Box

        kwargs.setdefault("box", _rich_Box.SIMPLE)
        table = self._new_sequence_table(
            title=title or f"Sequences in '{self.opsys.name}'",
            overflow=overflow,
            **kwargs,
        )

        with self.open_session():
            for sequence in self._iter_filtered_sequences(max_rows=max_rows, filter_fn=filter_fn):
                self._add_sequence_table_row(table, sequence, double_fmt=double_fmt)

        if show:
            import rich

            rich.print(table)

        return table
