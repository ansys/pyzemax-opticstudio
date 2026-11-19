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

"""Sequential optical system wrapper class and associated logic."""

from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise
import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Generator, Literal, Optional, Sequence, Union, cast, overload

import numpy as np
from rich.table import Table as _rich_Table

from .._typing import TypeVar
from ..enums import SurfaceType
from ..enums.apertures import PupilApodizationType, SurfaceApertureType, SystemApertureType, _Ty_SystemApertureType
from ..enums.fields import FieldType
from ..env import logdetail, logtrace, temp_action_system_status_log_verbosity, tighten_log_level
from ..seqspecs import BaseCementedLensElementSpec, DoubletLensElement, FlatStopElement
from ..seqspecs import Gap as GapSpec
from ..seqspecs import SingletLensElement
from ..surfaces import Surface, SurfaceData
from ..surfaces._mapper import wrap_surface
from ..sysdata import SeqSystemData
from ..sysdata.field import Field, SystemFields
from ..sysdata.wavelength import Wavelength
from ..utilities._type_aliases import (
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    DoubleArrayTy,
    RealFlexTy,
    RealMaybeArrayTy,
    RealQuantityTy,
)
from ..utilities.data import BaseFrozenData
from ..utilities.misc import timed_op
from ..utilities.net import get_zosapi_symbol, raise_if_disconnected
from ..utilities.plotting import auto_plot_output_2D_data, auto_process_figure, get_fig_ax
from ..utilities.strings import indent, quoted
from ..utilities.units import array_lens_quantity, lens_quantity, to_quantity
from .base import OpticalSystem

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d import Axes3D
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions
    from rich.console import OverflowMethod

    from ..analyses import SeqSystemAnalyses
    from ..enums.surfaces import _Ty_ProxySurfaceTypes
    from ..results.outputs.analyses.seqsrt import SingleRayTraceOutput
    from ..results.outputs.tools.tracing import StructuredMultiRayCollection, StructuredRaySegmentArray
    from ..surfaces.abcd import ABCDData, ABCDSurface
    from ..surfaces.asphere import (
        AlternateEvenAsphere,
        AlternateEvenAsphereData,
        AlternateOddAsphere,
        AlternateOddAsphereData,
        EvenAsphere,
        EvenAsphereData,
        ExtendedEvenAsphere,
        ExtendedEvenAsphereData,
        ExtendedOddAsphere,
        ExtendedOddAsphereData,
        OddAsphere,
        OddAsphereData,
        QTypeAsphere,
        QTypeAsphereData,
    )
    from ..surfaces.atmospheric import AtmosphericData, AtmosphericSurface
    from ..surfaces.blackbox import BlackBoxSurface, BlackBoxSurfaceData
    from ..surfaces.coordbrk import CoordinateBreak, CoordinateBreakData
    from ..surfaces.fresnel import (
        CylinderFresnelSurface,
        CylinderFresnelSurfaceData,
        ExtendedFresnelSurface,
        ExtendedFresnelSurfaceData,
        FresnelSurface,
        FresnelSurfaceData,
        GeneralizedFresnelSurface,
        GeneralizedFresnelSurfaceData,
    )
    from ..surfaces.geometries import TiltedSurface, TiltedSurfaceData
    from ..surfaces.grating import DiffractionGratingData, DiffractionGratingSurface
    from ..surfaces.gridsag import GridSagData, GridSagSurface
    from ..surfaces.irregular import IrregularData, IrregularSurface
    from ..surfaces.paraxial import ParaxialData, ParaxialSurface, ParaxialXYData, ParaxialXYSurface
    from ..surfaces.polarizers import (
        JonesMatrixSurface,
        JonesMatrixSurfaceData,
        MuellerMatrixSurface,
        MuellerMatrixSurfaceData,
    )
    from ..surfaces.polynomial import (
        ExtendedPolynomialSurface,
        ExtendedPolynomialSurfaceData,
        PolynomialSurface,
        PolynomialSurfaceData,
    )
    from ..surfaces.spline import CubicSpline, CubicSplineData, ExtendedCubicSpline, ExtendedCubicSplineData
    from ..surfaces.standard import BiconicData, BiconicSurface, Standard, StandardData
    from ..surfaces.surface import ProxySurface
    from ..surfaces.zernike import ZernikeStandardSag, ZernikeStandardSagData
    from ..tools import SeqSystemTools
    from ..tools.convert_to_nsc import _TY_HIGH_FIDELITY_RESOLUTION
    from .nsc import NscSystem


logger = logging.getLogger(__name__)

_Ty_Constructable = (
    SurfaceData | BaseCementedLensElementSpec | GapSpec | FlatStopElement | ConvertableToRealScalarQuantityTy
)


def _coerce_gap_spec(item: GapSpec | ConvertableToRealScalarQuantityTy) -> GapSpec:
    """Normalize a gap token into an explicit :class:`.GapSpec`."""
    if isinstance(item, GapSpec):
        return item
    try:
        return GapSpec(item)
    except Exception as e:
        raise TypeError(f"Cannot coerce {item} into a Gap construction spec") from e


@dataclass(frozen=True)
class SeqFirstOrderData(BaseFrozenData):
    """First order data describing a sequential lens system."""

    efl: RealQuantityTy
    """Effective focal length of the system."""
    parax_wfnum: float
    """Paraxial working f/# of the system."""
    real_wfnum: float
    """Real working f/# of the system."""
    parax_im_height: RealQuantityTy
    """Paraxial image height of the system."""
    parax_magnif: float
    """Paraxial magnification of the system."""

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "efl": "Effective Focal Length",
        "parax_wfnum": "Paraxial Working f/#",
        "real_wfnum": "Real Working f/#",
        "parax_im_height": "Paraxial Image Height",
        "parax_magnif": "Paraxial Magnification",
    }

    _short_value_formatter = {
        **BaseFrozenData._short_value_formatter,
        "efl": ".5f~P",
        "parax_wfnum": ".5f",
        "real_wfnum": ".5f",
        "parax_im_height": ".5f~P",
        "parax_magnif": ".5f",
    }


@dataclass(frozen=True)
class SeqPupilData(BaseFrozenData):
    """Pupil data describing a sequential lens system."""

    aperture_type: SystemApertureType
    """Type of the system aperture."""
    aperture_value: RealQuantityTy
    """Value of the system aperture."""
    entrance_diameter: RealQuantityTy
    """Diameter of the entrance pupil."""
    entrance_position: RealQuantityTy
    """Position of the entrance pupil."""
    exit_diameter: RealQuantityTy
    """Diameter of the exit pupil."""
    exit_position: RealQuantityTy
    """Position of the exit pupil."""
    apodization_type: PupilApodizationType | None
    """Type of the pupil apodization, if any."""
    apodization_factor: float
    """Factor of the pupil apodization."""

    _name_formatter = {
        **BaseFrozenData._name_formatter,
        "entrance_diameter": "Entrance Pupil Diameter",
        "entrance_position": "Entrance Pupil Position",
        "exit_diameter": "Exit Pupil Diameter",
        "exit_position": "Exit Pupil Position",
    }

    _value_formatter = {
        **BaseFrozenData._value_formatter,
        "aperture_type": lambda v: v.name,
        "apodization_type": lambda v: v.name if v is not None else "None",
    }


@dataclass(frozen=True)
class SeqDrawRayTraceOptionsBase(BaseFrozenData):
    """Base options for the automatic ray trace visualization in :meth:`.SeqSystem.draw`."""

    field: Field | Literal["all"] = "all"
    """Field for the ray trace, or 'all' for all fields."""
    wave: Wavelength | Literal["all", "primary"] = "primary"
    """Wavelength for the ray trace, or 'all' for all wavelengths, or 'primary' for the primary wavelength."""
    ray_trace_type: Literal["real", "paraxial"] = "real"
    """Type of the ray trace, either 'real' or 'paraxial'."""
    use_polarization: bool = False
    """Whether to use polarization in the ray trace."""

    @abstractmethod
    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        ...


@dataclass(frozen=True)
class SeqDrawHexapolarRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the hexapolar ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rings: int = 6
    """Number of rings in the hexapolar ray trace pattern."""
    rays_per_ring: int = 6
    """Number of rays per ring in the hexapolar ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the hexapolar ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        rings = np.arange(1, self.num_rings + 1)
        rays_per_ring = self.rays_per_ring * rings
        radii = rings / self.num_rings
        angles = np.concatenate([np.linspace(0, 2 * np.pi, n, endpoint=False) for n in rays_per_ring])
        repeated_radii = np.repeat(radii, rays_per_ring)
        px = repeated_radii * np.cos(angles)
        py = repeated_radii * np.sin(angles)
        return px, py


@dataclass(frozen=True)
class SeqDrawXYFanRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the xy-fan ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays_per_axis: int = 11
    """Number of rays per axis in the xy-fan ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the xy-fan ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        axis_coords = np.linspace(-1, 1, self.num_rays_per_axis)
        px = np.concatenate([axis_coords, np.zeros_like(axis_coords)])
        py = np.concatenate([np.zeros_like(axis_coords), axis_coords])
        return px, py


@dataclass(frozen=True)
class SeqDrawXFanRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the x-fan ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays: int = 21
    """Number of rays in the x-fan ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the x-fan ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        px = np.linspace(-1, 1, self.num_rays)
        py = np.zeros_like(px)
        return px, py


@dataclass(frozen=True)
class SeqDrawYFanRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the y-fan ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays: int = 21
    """Number of rays in the y-fan ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the y-fan ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        py = np.linspace(-1, 1, self.num_rays)
        px = np.zeros_like(py)
        return px, py


@dataclass(frozen=True)
class SeqDrawRingRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the ring ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays: int = 30
    """Number of rays in the ring ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the ring ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        angles = np.linspace(0, 2 * np.pi, self.num_rays, endpoint=False)
        px = np.cos(angles)
        py = np.sin(angles)
        return px, py


@dataclass(frozen=True, init=False)
class SeqDrawListRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the list ray trace visualization in :meth:`.SeqSystem.draw`."""

    pupilxy: Optional[DoubleArrayTy] = None
    """Pupil coordinates for the ray trace pattern, if any."""
    x0: Optional[DoubleArrayQuantityTy] = None
    """Starting x coordinates for the rays, if any."""
    y0: Optional[DoubleArrayQuantityTy] = None
    """Starting y coordinates for the rays, if any."""
    z0: Optional[DoubleArrayQuantityTy] = None
    """Starting z coordinates for the rays, if any."""
    l0: Optional[DoubleArrayTy] = None
    """Starting l direction cosines for the rays, if any."""
    m0: Optional[DoubleArrayTy] = None
    """Starting m direction cosines for the rays, if any."""
    n0: Optional[DoubleArrayTy] = None
    """Starting n direction cosines for the rays, if any."""

    def __init__(
        self,
        *,
        pupilxy: Optional[DoubleArrayTy] = None,
        x0: Optional[RealFlexTy] = None,
        y0: Optional[RealFlexTy] = None,
        z0: Optional[RealFlexTy] = None,
        l0: Optional[RealMaybeArrayTy] = None,
        m0: Optional[RealMaybeArrayTy] = None,
        n0: Optional[RealMaybeArrayTy] = None,
        **kwargs,
    ):
        """Initialize the list ray trace options, converting inputs to the appropriate array and quantity types.

        Parameters
        ----------
        pupilxy : :class:`numpy.ndarray` | None
            Pupil coordinates for the ray trace pattern, as a 2xN array with the first row being the x coordinates
            and the second row being the y coordinates.

            Default: None

        x0 : :class:`pint.Quantity` | float | int | :class:`~numpy.ndarray` | None
            Starting x coordinates for the rays, if any.

        y0 : :class:`pint.Quantity` | float | int | :class:`~numpy.ndarray` | None
            Starting y coordinates for the rays, if any.

        z0 : :class:`pint.Quantity` | float | int | :class:`~numpy.ndarray` | None
            Starting z coordinates for the rays, if any.

        l0 : float | int | :class:`~numpy.ndarray` | None
            Starting l direction cosines for the rays, if any.

        m0 : float | int | :class:`~numpy.ndarray` | None
            Starting m direction cosines for the rays, if any.

        n0 : float | int | :class:`~numpy.ndarray` | None
            Starting n direction cosines for the rays, if any.

        **kwargs : Any
            Additional keyword arguments passed to the base class initializer.
        """
        super().__init__(**kwargs)
        if pupilxy is not None:
            _pupilxy = np.atleast_2d(np.asarray(pupilxy))
            if _pupilxy.shape[0] == 2:
                _pupilxy_norm = _pupilxy
            elif _pupilxy.shape[1] == 2:
                _pupilxy_norm = _pupilxy.T
            else:
                _pupilxy_norm = _pupilxy.reshape(2, -1)
        else:
            _pupilxy_norm = None
        object.__setattr__(self, "pupilxy", _pupilxy_norm)
        object.__setattr__(self, "x0", array_lens_quantity(x0) if x0 is not None else None)
        object.__setattr__(self, "y0", array_lens_quantity(y0) if y0 is not None else None)
        object.__setattr__(self, "z0", array_lens_quantity(z0) if z0 is not None else None)
        object.__setattr__(self, "l0", np.atleast_1d(l0) if l0 is not None else None)
        object.__setattr__(self, "m0", np.atleast_1d(m0) if m0 is not None else None)
        object.__setattr__(self, "n0", np.atleast_1d(n0) if n0 is not None else None)

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the list ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinate arrays of the pupil for the ray trace pattern.
        """
        if self.pupilxy is not None:
            px, py = self.pupilxy
        else:
            px = np.array([])
            py = np.array([])
        return px, py

    def generate_direct_arrays(
        self,
    ) -> tuple[DoubleArrayTy, DoubleArrayTy, DoubleArrayTy, DoubleArrayTy, DoubleArrayTy, DoubleArrayTy]:
        """Generate the direct ray definition arrays for the list ray trace pattern.

        Returns
        -------
        tuple[
            :class:`numpy.ndarray`, :class:`numpy.ndarray`, :class:`numpy.ndarray`,
            :class:`numpy.ndarray`, :class:`numpy.ndarray`, :class:`numpy.ndarray`,
        ]
            The starting x, y, z coordinates and l, m, n direction cosines of the direct rays for the ray trace pattern.
        """
        x0 = self.x0.m if self.x0 is not None else np.array([])
        y0 = self.y0.m if self.y0 is not None else np.array([])
        z0 = self.z0.m if self.z0 is not None else np.array([])
        l0 = self.l0 if self.l0 is not None else np.array([])
        m0 = self.m0 if self.m0 is not None else np.array([])
        n0 = self.n0 if self.n0 is not None else np.array([])
        return x0, y0, z0, l0, m0, n0


@dataclass(frozen=True)
class SeqDrawRandomRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the random ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays: int = 100
    """The number of random rays to generate for the ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the random ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinates of the pupil for the random ray trace pattern.
        """
        px = np.random.uniform(-1, 1, self.num_rays)
        py = np.random.uniform(-1, 1, self.num_rays)
        return px, py


@dataclass(frozen=True)
class SeqDrawGridRayTraceOptions(SeqDrawRayTraceOptionsBase):
    """Options for the grid ray trace visualization in :meth:`.SeqSystem.draw`."""

    num_rays_per_axis: int = 11
    """The number of rays to generate along each axis for the grid ray trace pattern."""

    def generate_pupil_arrays(self) -> tuple[DoubleArrayTy, DoubleArrayTy]:
        """Generate the pupil coordinate arrays for the grid ray trace pattern.

        Returns
        -------
        tuple[:class:`numpy.ndarray`, :class:`numpy.ndarray`]
            The x and y coordinates of the pupil for the grid ray trace pattern.
        """
        axis_coords = np.linspace(-1, 1, self.num_rays_per_axis)
        px, py = np.meshgrid(axis_coords, axis_coords)
        return px.flatten(), py.flatten()


T_SeqDrawRayTraceOptions = TypeVar("T_SeqDrawRayTraceOptions", bound=SeqDrawRayTraceOptionsBase)


class SeqSystem(OpticalSystem[Surface, SurfaceData, SeqSystemData]):
    """A sequential optical system.

    See :ref:`working_with_seq_sys` for details and examples on using this class.
    """

    _reserved_comp_names = {
        "object": "object_surface",
        "stop": "stop_surface",
        "image": "image_surface",
    }

    def _init_data(self):
        self._sysdata = SeqSystemData(self.TheSystem.SystemData, self)
        self._refresh_all_containers()

    def _check_index(self, index: int) -> int:
        if index < 0 or index >= self.num_surfaces:
            raise ValueError(f"Index {index} is not in surface range [0, {self.num_surfaces})")

        return index

    def _refresh_container(self):
        super()._refresh_container()

        LDE = self.LDE
        with temp_action_system_status_log_verbosity("Off"):
            for i in range(LDE.NumberOfSurfaces):
                LDERow = LDE.GetSurfaceAt(i)
                if LDERow is None:
                    raise RuntimeError(f"Could not retrieve LDE Row number: {i}")

                self._append_component(wrap_surface(LDERow, self))
        self._auto_check_status("StructuralChanges")

    def __str__(self) -> str:
        """Make a string representation of all surfaces in the system, in order."""
        return (
            super().__str__()
            + "\n\nFirst Order Data\n"
            + indent(str(self.first_order_data))
            + "\n\nPupil Data\n"
            + indent(str(self.pupil_data))
        )

    @property
    def analyses(self) -> "SeqSystemAnalyses":
        """An interface to open and run sequential analyses on the optical system."""
        from ..analyses import SeqSystemAnalyses

        return SeqSystemAnalyses(self)

    @property
    def is_afocal(self) -> bool:
        """Whether the system is in afocal imaging mode."""
        return self.system_data.is_afocal

    @property
    def is_seq(self) -> Literal[True]:
        """Whether the system is in sequential mode."""
        return True

    @property
    def aperture_type(self) -> SystemApertureType:
        """Get and set the aperture type definition for this system.

        This is a short-hand for :attr:`.SystemAperture.aper_type`, which is
        accessed in long-form via ``opsys.system_data.aperture.aper_type``.
        """
        return self.system_data.aperture.aper_type

    @aperture_type.setter
    def aperture_type(self, value: SystemApertureType | _Ty_SystemApertureType):
        self.system_data.aperture.aper_type = value

    @property
    def aperture_value(self) -> RealQuantityTy:
        """Get and set the system aperture value for this system.

        This is a short-hand for :attr:`.SystemAperture.value`, which is
        accessed in long-form via ``opsys.system_data.aperture.value``.
        """
        return self.system_data.aperture.value

    @aperture_value.setter
    def aperture_value(self, value: ConvertableToRealScalarQuantityTy):
        self.system_data.aperture.value = value

    @property
    def available_coatings(self) -> tuple[str, ...]:
        """Get the names of all coatings that can be applied to surfaces in this system."""
        ToolSettings = self.LDE.GetTool_AddCoatingsToAllSurfaces()
        return tuple(str(s) for s in ToolSettings.AvailableCoatings)

    @property
    def fields(self) -> SystemFields:
        """Get the fields container for this system, which holds all field definitions.

        This is a short-hand for :attr:`.SystemFields`, which is accessed in long-form via
        ``opsys.system_data.fields``.
        """
        return self.system_data.fields

    @property
    def field_type(self) -> FieldType:
        """Get and set the field type definition used by all fields in this system.

        This is a short-hand for :attr:`.SystemFields.field_type`, which is
        accessed in long-form via ``opsys.system_data.fields.field_type``.
        """
        return self.system_data.fields.field_type

    @field_type.setter
    def field_type(self, value: FieldType | str):
        self.system_data.fields.field_type = value

    @property
    def first_order_data(self) -> SeqFirstOrderData:
        """First order data associated with the system."""
        efl, pwfn, rwfn, pih, pm = self.LDE.GetFirstOrderData()
        return SeqFirstOrderData(
            efl=lens_quantity(float(efl), opsys=self),
            parax_wfnum=pwfn,
            real_wfnum=rwfn,
            parax_im_height=lens_quantity(float(pih), opsys=self),
            parax_magnif=pm,
        )

    @property
    def pupil_data(self) -> SeqPupilData:
        """Pupil data associated with the system."""
        (
            aperture_type,
            aperture_value,
            entrance_diameter,
            entrance_position,
            exit_diameter,
            exit_position,
            apodization_type,
            apodization_factor,
        ) = self.LDE.GetPupil()
        return SeqPupilData(
            aperture_type=SystemApertureType(int(aperture_type)),
            aperture_value=lens_quantity(float(aperture_value), opsys=self),
            entrance_diameter=lens_quantity(float(entrance_diameter), opsys=self),
            entrance_position=lens_quantity(float(entrance_position), opsys=self),
            exit_diameter=lens_quantity(float(exit_diameter), opsys=self),
            exit_position=lens_quantity(float(exit_position), opsys=self),
            apodization_type=(PupilApodizationType(int(apodization_type)) if int(apodization_type) != 0 else None),
            apodization_factor=apodization_factor,
        )

    @property
    def global_ref_surface(self) -> Surface:
        """Get or set the surface that is currently set as the global reference surface.

        When setting this property, the value can be given as:
            - a :class:`.Surface` instance directly (for example, ``opsys.stop_surface``)
            - a string representing the surface name (for example, "stop")
            - an integer surface number (0-based indexing)
        """
        GCRS = self.system_data.aperture.TheAperture.GCRS
        selected_surface_number = int(GCRS.GetSelectedSurface())
        return self[selected_surface_number]

    @global_ref_surface.setter
    def global_ref_surface(self, surface: Surface | str | int):
        if isinstance(surface, Surface):
            surf = surface
        elif isinstance(surface, (int, str)):
            surf = self[surface]
        else:
            raise TypeError(f"Invalid type for 'surface': {type(surface)}")

        GCRS = self.system_data.aperture.TheAperture.GCRS
        if bool(GCRS.SetSelectedSurface(surf.number)):
            logdetail(logger, "Set global reference surface to: %s", surf.description)
        else:
            raise RuntimeError(f"Failed to set global reference surface to: {surf.description}")

    @property
    def image_surface(self) -> Surface:
        """Get the Image surface."""
        return self[self.num_surfaces - 1]

    @property
    def front_surface(self) -> Surface:
        """Get the surface immediately after the Object surface."""
        return self[1]

    @property
    def last_surface(self) -> Surface:
        """Get the surface immediately before the Image surface."""
        return self[self.num_surfaces - 2]

    @property
    def num_surfaces(self) -> int:
        """Number of surfaces in the system."""
        return len(self)

    @property
    def object_surface(self) -> Surface:
        """Get the Object surface."""
        return self[0]

    @property
    def stop_surface(self) -> Surface:
        """Get the Stop surface."""
        return next(filter(lambda s: s.is_stop, self))

    @property
    def system_data(self) -> SeqSystemData:
        """Get the wrapped system explorer data."""
        return super().system_data

    @property
    def has_infinite_conjugate(self) -> bool:
        """Whether the system has an infinite conjugate object surface."""
        return self.object_surface.is_inf_thick

    @property
    def tools(self) -> "SeqSystemTools":
        """An interface to open and run sequential tools on the optical system."""
        from ..tools import SeqSystemTools

        return SeqSystemTools(self)

    @property
    @raise_if_disconnected
    def LDE(self):
        """The underlying Lens Data Editor object.

        Type: ``ZOSAPI.Editors.LDE.ILensDataEditor``
        """
        return self.TheSystem.LDE

    @staticmethod
    def _change_LDERow_type(LDERow, surf_type: SurfaceType):
        if surf_type.value != int(LDERow.Type):
            prev_type = SurfaceType(int(LDERow.Type))
            LDERow.ChangeType(LDERow.GetSurfaceTypeSettings(type(LDERow.Type)(surf_type.value)))
            logtrace(
                logger,
                "Changed surface type of LDERow number %d from %s -> %s",
                LDERow.SurfaceNumber,
                prev_type.name,
                surf_type.name,
            )

    def apodization(self, px: RealMaybeArrayTy, py: RealMaybeArrayTy) -> RealMaybeArrayTy:
        """Get the apodization factor(s) at the given normalized pupil coordinates.

        Parameters
        ----------
        px : float | :class:`numpy.ndarray`
            Normalized pupil x-coordinate(s) (in range [-1, 1]).

        py : float | :class:`numpy.ndarray`
            Normalized pupil y-coordinate(s) (in range [-1, 1]).

        Returns
        -------
        apod_factor : float | :class:`numpy.ndarray`
            The apodization factor(s) of ray(s) at the given pupil coordinates.
        """

        def _compute_apod(px_, py_):
            return float(self.LDE.GetApodization(float(px_), float(py_)))

        compute_apod = np.vectorize(_compute_apod)
        return compute_apod(px, py)

    def apodization_map(self, nx: int, ny: int) -> DoubleArrayTy:
        """Get a 2D map of apodization factors across the pupil.

        Parameters
        ----------
        nx : int
            Number of points in the x-direction.

        ny : int
            Number of points in the y-direction.

        Returns
        -------
        apod_map : :class:`numpy.ndarray`
            A 2D array of shape (nx, ny) containing the apodization factors across the pupil.
        """
        X, Y = np.mgrid[-1 : 1 : nx * 1j, -1 : 1 : ny * 1j]
        return cast(DoubleArrayTy, self.apodization(X, Y))

    # fmt: off
    # Overloads keyed on specific SurfaceType enums
    @overload
    def append(self, surf_type: Literal[SurfaceType.ABCD, "ABCD"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ABCDSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Atmospheric, "Atmospheric"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AtmosphericSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Standard, "Standard"], *, data: None = ..., key: str | None = ..., **kwargs) -> "Standard": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Biconic, "Biconic"], *, data: None = ..., key: str | None = ..., **kwargs) -> "BiconicSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "BlackBoxSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DiffractionGratingSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Irregular, "Irregular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "IrregularSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CoordinateBreak": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.CubicSpline, "CubicSpline"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CubicSpline": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedCubicSpline": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EvenAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.AlternateEven, "AlternateEven"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AlternateEvenAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedEvenAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.OddAsphere, "OddAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "OddAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.AlternateOdd, "AlternateOdd"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AlternateOddAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedOddAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Fresnel, "Fresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "FresnelSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedFresnelSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CylinderFresnelSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "QTypeAsphere": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ZernikeStandardSag": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.GridSag, "GridSag"], *, data: None = ..., key: str | None = ..., **kwargs) -> "GridSagSurface": ... # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Paraxial, "Paraxial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ParaxialSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ParaxialXYSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"], *, data: None = ..., key: str | None = ..., **kwargs) -> "JonesMatrixSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MuellerMatrixSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Polynomial, "Polynomial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "PolynomialSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedPolynomialSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "GeneralizedFresnelSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: Literal[SurfaceType.Tilted, "Tilted"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TiltedSurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: "_Ty_ProxySurfaceTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxySurface": ...  # noqa: E501
    @overload
    def append(self, surf_type: SurfaceType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> Surface: ... # noqa: E501
    # Overloads keyed on specific SurfaceData subclasses
    @overload
    def append(self, *, data: "ABCDData", key: str | None = ..., **kwargs) -> "ABCDSurface": ...
    @overload
    def append(self, *, data: "AtmosphericData", key: str | None = ..., **kwargs) -> "AtmosphericSurface": ...
    @overload
    def append(self, *, data: "StandardData", key: str | None = ..., **kwargs) -> "Standard": ...
    @overload
    def append(self, *, data: "BiconicData", key: str | None = ..., **kwargs) -> "BiconicSurface": ...  # noqa: E501
    @overload
    def append(self, *, data: "BlackBoxSurfaceData", key: str | None = ..., **kwargs) -> "BlackBoxSurface": ...  # noqa: E501
    @overload
    def append(self, *, data: "DiffractionGratingData", key: str | None = ..., **kwargs) -> "DiffractionGratingSurface": ...  # noqa: E501
    @overload
    def append(self, *, data: "IrregularData", key: str | None = ..., **kwargs) -> "IrregularSurface": ...
    @overload
    def append(self, *, data: "CoordinateBreakData", key: str | None = ..., **kwargs) -> "CoordinateBreak": ...
    @overload
    def append(self, *, data: "CubicSplineData", key: str | None = ..., **kwargs) -> "CubicSpline": ...
    @overload
    def append(self, *, data: "ExtendedCubicSplineData", key: str | None = ..., **kwargs) -> "ExtendedCubicSpline": ...
    @overload
    def append(self, *, data: "EvenAsphereData", key: str | None = ..., **kwargs) -> "EvenAsphere": ...
    @overload
    def append(self, *, data: "AlternateEvenAsphereData", key: str | None = ..., **kwargs) -> "AlternateEvenAsphere": ...  # noqa: E501
    @overload
    def append(self, *, data: "ExtendedEvenAsphereData", key: str | None = ..., **kwargs) -> "ExtendedEvenAsphere": ...  # noqa: E501
    @overload
    def append(self, *, data: "OddAsphereData", key: str | None = ..., **kwargs) -> "OddAsphere": ...
    @overload
    def append(self, *, data: "AlternateOddAsphereData", key: str | None = ..., **kwargs) -> "AlternateOddAsphere": ...  # noqa: E501
    @overload
    def append(self, *, data: "ExtendedOddAsphereData", key: str | None = ..., **kwargs) -> "ExtendedOddAsphere": ...  # noqa: E501
    @overload
    def append(self, *, data: "FresnelSurfaceData", key: str | None = ..., **kwargs) -> "FresnelSurface": ...  # noqa: E501
    @overload
    def append(self, *, data: "CylinderFresnelSurfaceData", key: str | None = ..., **kwargs) -> "CylinderFresnelSurface": ... # noqa: E501
    @overload
    def append(self, *, data: "ExtendedFresnelSurfaceData", key: str | None = ..., **kwargs) -> "ExtendedFresnelSurface": ... # noqa: E501
    @overload
    def append(self, *, data: "QTypeAsphereData", key: str | None = ..., **kwargs) -> "QTypeAsphere": ...
    @overload
    def append(self, *, data: "ZernikeStandardSagData", key: str | None = ..., **kwargs) -> "ZernikeStandardSag": ...
    @overload
    def append(self, *, data: "GridSagData", key: str | None = ..., **kwargs) -> "GridSagSurface": ...
    @overload
    def append(self, *, data: "ParaxialData", key: str | None = ..., **kwargs) -> "ParaxialSurface": ...
    @overload
    def append(self, *, data: "ParaxialXYData", key: str | None = ..., **kwargs) -> "ParaxialXYSurface": ...
    @overload
    def append(self, *, data: "JonesMatrixSurfaceData", key: str | None = ..., **kwargs) -> "JonesMatrixSurface": ...
    @overload
    def append(self, *, data: "MuellerMatrixSurfaceData", key: str | None = ..., **kwargs) -> "MuellerMatrixSurface": ... # noqa: E501
    @overload
    def append(self, *, data: "PolynomialSurfaceData", key: str | None = ..., **kwargs) -> "PolynomialSurface": ...
    @overload
    def append(self, *, data: "ExtendedPolynomialSurfaceData", key: str | None = ..., **kwargs) -> "ExtendedPolynomialSurface": ... # noqa: E501
    @overload
    def append(self, *, data: "GeneralizedFresnelSurfaceData", key: str | None = ..., **kwargs) -> "GeneralizedFresnelSurface": ... # noqa: E501
    @overload
    def append(self, *, data: "TiltedSurfaceData", key: str | None = ..., **kwargs) -> "TiltedSurface": ...
    # fmt: on

    def append(
        self,
        surf_type: SurfaceType | str | None = None,
        data: SurfaceData | None = None,
        before_image: bool = True,
        key: str | None = None,
        **kwargs,
    ) -> Surface:
        """Append a new surface at the end of the optical system.

        If neither ``surf_type`` nor ``data`` are specified, then the surface type of the added
        surface defaults to a :class:`.Standard` surface.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str | None
            Optional type of surface to add. Use this alongside the relevant ``kwargs`` to
            add a specific surface.

            Default: None, which results in a :class:`.Standard` surface being added if ``data`` is also None.

        data : :class:`.SurfaceData` | None
            Optional surface specific data. Specifying this changes the added surface
            type to correspond to the type associated with the surface data. This is an
            alternative to giving ``surf_type`` and ``kwargs``.

            Default: None

        before_image : bool
            Whether to insert the new surface before the Image surface (default) or after it (such that
            the appended surface becomes the new Image surface).

            Default: True

        key : str | None
            Optional alias / key to assign to the surface.

            Default: None

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified ``surf_type`` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was added.

        Raises
        ------
        ValueError
            If both ``surf_type`` and ``data`` are given as not-None arguments.

        RuntimeError
            If the surface could not be added via the underlying ZOS-API.

        Examples
        --------
        Add a :class:`.Standard` surface with default values:
        >>> opsys.append()

        Add a :class:`.Biconic` surface by specifying the surface type and relevant parameters:
        >>> opsys.append("Biconic", radius_x=10, radius_y=11, thickness=2.5)
        or
        >>> opsys.append(data=zmx.surfaces.BiconicData(radius_x=10, radius_y=11, thickness=2.5))

        Add a surface with units explicitly given in the parameters:
        >>> opsys.append(radius="5.5 cm", thickness=zmx.Quantity(1, "inch"))

        Add a surface with the same data (a copy) of an existing surface:
        >>> opsys.append(data=opsys.front_surface.getdata())

        Modify a surface after appending it:
        >>> surf = opsys.append("EvenAspheric", curv=0.1, conic=-0.5)
        >>> surf.coeffs = {4: 1e-5, 6: -2e-6}  # sets r^4 and r^6 even aspheric coefficients
        """
        if before_image:
            return self.insert(self.image_surface.number, surf_type=surf_type, data=data, key=key, **kwargs)

        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = SurfaceType[surf_type]
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard
        surf_type.verify_version()

        LDERow = self.LDE.AddSurface()
        if LDERow is None:
            raise RuntimeError(f"Failed to add {surf_type.name} surface to system '{self.name}'")

        logtrace(logger, "Added LDERow object to system '%s'", self.name)
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        if data is not None:
            with tighten_log_level("WARNING"):
                clear_sdia = surf.clear_sdia
                if clear_sdia.is_enabled and clear_sdia.value.m == 0.0 and clear_sdia.is_solvable:
                    try:
                        clear_sdia.solver.automatic()
                    except Exception as e:
                        logger.warning("Failed to automatically solve clear SDIA: %s", e)

                mech_sdia = surf.mech_sdia
                if mech_sdia.is_enabled and mech_sdia.value.m == 0.0 and mech_sdia.is_solvable:
                    try:
                        mech_sdia.solver.automatic()
                    except Exception as e:
                        logger.warning("Failed to automatically solve mech SDIA: %s", e)

        logger.info("Added a new %s surface at the end of system '%s'", surf_type.name, self.name)
        return self._append_component(surf, key=key)

    def add_fold_mirror(
        self,
        surf: Surface | str | int,
        tilt_about: Literal["x", "y"],
        reflect_angle: ConvertableToRealScalarQuantityTy,
    ):
        """Make the specified surface a fold mirror.

        Parameters
        ----------
        surf : :class:`.Surface` | str | int
            The surface to be made a fold mirror. This should be a dummy surface already located at the
            desired fold position in the system.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "dummy fold")
                - an integer surface number (0-based indexing)

        tilt_about : {"x", "y"}
            The axis about which the mirror is tilted.

        reflect_angle : :class:`pint.Quantity` | float | int | str
            The angle between the incident and reflected beam.
        """
        if isinstance(surf, Surface):
            surf = surf.number
        else:
            surf = self[surf].number

        match tilt_about:
            case "x":
                tilt = get_zosapi_symbol("Editors.LDE.TiltType.XTilt")
            case "y":
                tilt = get_zosapi_symbol("Editors.LDE.TiltType.YTilt")
            case _:
                raise ValueError(f"Invalid tilt axis '{tilt_about}'. Must be 'x' or 'y'.")

        angle = to_quantity(reflect_angle, "deg")

        status = self.LDE.RunTool_AddFoldMirror(surf, tilt, angle.m)
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Add Fold Mirror tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(
            f"Added a fold mirror at surface {surf}, in system '{self.name}', "
            f"tilted about {tilt_about} with reflection angle {angle:~P}"
        )

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Add Fold Mirror "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def remove_fold_mirror(self, surf: Surface | str | int):
        """Remove the fold mirror from the system.

        Parameters
        ----------
        surf : :class:`.Surface` | str | int
            The surface to remove the fold mirror from.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "dummy fold")
                - an integer surface number (0-based indexing)
        """
        if isinstance(surf, Surface):
            surf = surf.number
        else:
            surf = self[surf].number

        status = self.LDE.RunTool_DeleteFoldMirror(surf)
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Delete Fold Mirror tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(f"Removed fold mirror from surface {surf}, in system '{self.name}'")

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Delete Fold Mirror "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def apply_coating(self, coating_name: str | None) -> list[Surface]:
        """Apply a coating to all surfaces with air-glass boundaries in the system.

        Parameters
        ----------
        coating_name : str | None
            The name of the coating to apply. Must be one of the coatings returned by
            :attr:`.available_coatings`. If ``None`` or empty string is given, then any
            existing coatings are removed.

        Returns
        -------
        changed_surfs : list[:class:`.Surface`]
            A list of all surfaces which had the coating applied (i.e., those with air-glass boundaries).

        Raises
        ------
        ValueError
            If the specified coating name is not in the list of available coatings.
        """
        if not coating_name:
            coating_name = "None"

        if coating_name not in self.available_coatings:
            raise ValueError(
                f"Coating '{coating_name}' is not in the list of available coatings for system '{self.name}'. "
                f"Available coatings are: {', '.join(self.available_coatings)}"
            )

        prev_coatings = [surf.coating.value for surf in self]

        ToolSettings = self.LDE.GetTool_AddCoatingsToAllSurfaces()
        ToolSettings.CoatingToAdd = coating_name
        self.LDE.RunTool_AddCoatingsToAllSurfaces(ToolSettings)

        changed_surfs: list[Surface] = []
        for surf, prev_coat in zip(self, prev_coatings):
            if surf.coating.value != prev_coat:
                changed_surfs.append(surf)
                surf.coating._mark_changed(check_status=False)

        if changed_surfs:
            if coating_name == "None":
                logger.info(
                    "Removed coatings from the following surfaces in system '%s': %s",
                    self.name,
                    ", ".join(quoted(surf.name) for surf in changed_surfs),
                )
            else:
                logger.info(
                    "Applied coating '%s' to the following surfaces in system '%s': %s",
                    coating_name,
                    self.name,
                    ", ".join(quoted(surf.name) for surf in changed_surfs),
                )
            self._auto_check_status(severity="MajorValueChanges")

        return changed_surfs

    def remove_coatings(self) -> list[Surface]:
        """Remove coatings from all surfaces with air-glass boundaries in the system.

        .. note::

            This method is equivalent to calling :meth:`.apply_coating` with ``None`` as the argument.

        Returns
        -------
        changed_surfs : list[:class:`.Surface`]
            A list of all surfaces which had coatings removed.
        """
        return self.apply_coating(None)

    # fmt: off
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ABCD, "ABCD"]) -> "ABCDSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Atmospheric, "Atmospheric"]) -> "AtmosphericSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Standard, "Standard"]) -> "Standard": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Biconic, "Biconic"]) -> "BiconicSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"]) -> "BlackBoxSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"]) -> "DiffractionGratingSurface": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Irregular, "Irregular"]) -> "IrregularSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"]) -> "CoordinateBreak": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.CubicSpline, "CubicSpline"]) -> "CubicSpline": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"]) -> "ExtendedCubicSpline": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"]) -> "EvenAsphere": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.AlternateEven, "AlternateEven"]) -> "AlternateEvenAsphere": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"]) -> "ExtendedEvenAsphere": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.OddAsphere, "OddAsphere"]) -> "OddAsphere": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.AlternateOdd, "AlternateOdd"]) -> "AlternateOddAsphere": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"]) -> "ExtendedOddAsphere": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Fresnel, "Fresnel"]) -> "FresnelSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"]) -> "ExtendedFresnelSurface": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"]) -> "QTypeAsphere": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"]) -> "ZernikeStandardSag": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.GridSag, "GridSag"]) -> "GridSagSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Paraxial, "Paraxial"]) -> "ParaxialSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"]) -> "ParaxialXYSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"]) -> "JonesMatrixSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"]) -> "MuellerMatrixSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Polynomial, "Polynomial"]) -> "PolynomialSurface": ...
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"]) -> "ExtendedPolynomialSurface": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"]) -> "GeneralizedFresnelSurface": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"]) -> "CylinderFresnelSurface": ... # noqa: E501
    @overload
    def find_type(self, surf_type: Literal[SurfaceType.Tilted, "Tilted"]) -> "TiltedSurface": ...
    @overload
    def find_type(self, surf_type: "_Ty_ProxySurfaceTypes") -> "ProxySurface": ...
    @overload
    def find_type(self, surf_type: SurfaceType | str) -> Surface: ...
    # fmt: on

    def find_type(self, surf_type: SurfaceType | str):
        """Find the first surface of the specified type in the system.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            The type of surface to find.

        Returns
        -------
        surface : :class:`.Surface`
            The first surface of the specified type.

        Raises
        ------
        StopIteration
            If no surface of the specified type is found.

        Examples
        --------
        Find the first :class:`.FresnelSurface` in the system:
        >>> opsys.find_type(zmx.SurfaceType.Fresnel)

        Find the first surface of type :class:`.EvenAsphere` using a string:
        >>> opsys.find_type("EvenAspheric")
        """
        if isinstance(surf_type, str):
            surf_type = SurfaceType[surf_type]

        for surf in self:
            if surf.surf_type == surf_type:
                return surf

        raise StopIteration(f"No surface of type '{surf_type.name}' found in system '{self.name}'")

    # fmt: off
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ABCD, "ABCD"]) -> Generator["ABCDSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Atmospheric, "Atmospheric"]) -> Generator["AtmosphericSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Standard, "Standard"]) -> Generator["Standard", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Biconic, "Biconic"]) -> Generator["BiconicSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"]) -> Generator["BlackBoxSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"]) -> Generator["DiffractionGratingSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Irregular, "Irregular"]) -> Generator["IrregularSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"]) -> Generator["CoordinateBreak", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.CubicSpline, "CubicSpline"]) -> Generator["CubicSpline", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"]) -> Generator["ExtendedCubicSpline", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"]) -> Generator["EvenAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.AlternateEven, "AlternateEven"]) -> Generator["AlternateEvenAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"]) -> Generator["ExtendedEvenAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.OddAsphere, "OddAsphere"]) -> Generator["OddAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.AlternateOdd, "AlternateOdd"]) -> Generator["AlternateOddAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"]) -> Generator["ExtendedOddAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Fresnel, "Fresnel"]) -> Generator["FresnelSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"]) -> Generator["ExtendedFresnelSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"]) -> Generator["CylinderFresnelSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"]) -> Generator["QTypeAsphere", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"]) -> Generator["ZernikeStandardSag", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.GridSag, "GridSag"]) -> Generator["GridSagSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Paraxial, "Paraxial"]) -> Generator["ParaxialSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"]) -> Generator["ParaxialXYSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"]) -> Generator["JonesMatrixSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"]) -> Generator["MuellerMatrixSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Polynomial, "Polynomial"]) -> Generator["PolynomialSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"]) -> Generator["ExtendedPolynomialSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"]) -> Generator["GeneralizedFresnelSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: Literal[SurfaceType.Tilted, "Tilted"]) -> Generator["TiltedSurface", None, None]: ... # noqa: E501
    @overload
    def filter_type(self, surf_type: "_Ty_ProxySurfaceTypes") -> Generator["ProxySurface", None, None]: ...
    @overload
    def filter_type(self, surf_type: SurfaceType | str) -> Generator[Surface, None, None]: ...
    # fmt: on

    def filter_type(self, surf_type: SurfaceType | str):
        """Filter surfaces of the specified type in the system.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            The type of surface to filter.

        Yields
        ------
        surface : :class:`.Surface`
            Each surface of the specified type in the system is yielded one at a time.

        Examples
        --------
        Filter all :class:`.QTypeAsphere` surfaces in the system:
        >>> qtype_aspheres = list(opsys.filter_type(zmx.SurfaceType.QTypeAsphere))

        Filter all surfaces of type :class:`.CoordinateBreak` using a string:
        >>> coord_breaks = list(opsys.filter_type("CoordinateBreak"))
        """
        if isinstance(surf_type, str):
            surf_type = SurfaceType[surf_type]

        for surf in self:
            if surf.surf_type == surf_type:
                yield surf

    def get_boundary_surfaces(self) -> list[Surface]:
        """Get a list of all surfaces in the system which have an air-glass boundary.

        Returns
        -------
        boundary_surfs : list[:class:`.Surface`]
            A list of all surfaces in the system which have an air-glass boundary.
        """
        return [
            surf2
            for surf1, surf2 in pairwise(self)
            if (not surf1.has_material and surf2.has_material) or (surf1.has_material and not surf2.has_material)
        ]

    def get_field(self, key: str | int | Callable[[Field], bool]) -> Field | None:
        """Get the :class:`.Field` object pointed to by key.

        Exactly equivalent to ``opsys.system_data.fields.get(key)``.

        Parameters
        ----------
        key : str | int | Callable[[:class:`.Field`], bool]
            The alias name, field number, or a unary predicate. If the latter is used, this
            function must take a single :class:`.Field` instance and return a bool - the
            result is such that the first field for which this predicate is true is returned.

        Returns
        -------
        field : :class:`.Field` | None
            The field object, or ``None`` if ``key`` was invalid.
        """
        return self.system_data.fields.get(key)

    # fmt: off
    # Overloads keyed on specific SurfaceType enums
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ABCD, "ABCD"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ABCDSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Atmospheric, "Atmospheric"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AtmosphericSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Standard, "Standard"], *, data: None = ..., key: str | None = ..., **kwargs) -> "Standard": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Biconic, "Biconic"], *, data: None = ..., key: str | None = ..., **kwargs) -> "BiconicSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"], *, data: None = ..., key: str | None = ..., **kwargs) -> "BlackBoxSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"], *, data: None = ..., key: str | None = ..., **kwargs) -> "DiffractionGratingSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Irregular, "Irregular"], *, data: None = ..., key: str | None = ..., **kwargs) -> "IrregularSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CoordinateBreak": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.CubicSpline, "CubicSpline"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CubicSpline": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedCubicSpline": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"], *, data: None = ..., key: str | None = ..., **kwargs) -> "EvenAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.AlternateEven, "AlternateEven"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AlternateEvenAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedEvenAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.OddAsphere, "OddAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "OddAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.AlternateOdd, "AlternateOdd"], *, data: None = ..., key: str | None = ..., **kwargs) -> "AlternateOddAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedOddAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Fresnel, "Fresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "FresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "CylinderFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"], *, data: None = ..., key: str | None = ..., **kwargs) -> "QTypeAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ZernikeStandardSag": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.GridSag, "GridSag"], *, data: None = ..., key: str | None = ..., **kwargs) -> "GridSagSurface": ... # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Paraxial, "Paraxial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ParaxialSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ParaxialXYSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"], *, data: None = ..., key: str | None = ..., **kwargs) -> "JonesMatrixSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"], *, data: None = ..., key: str | None = ..., **kwargs) -> "MuellerMatrixSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Polynomial, "Polynomial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "PolynomialSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"], *, data: None = ..., key: str | None = ..., **kwargs) -> "ExtendedPolynomialSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"], *, data: None = ..., key: str | None = ..., **kwargs) -> "GeneralizedFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: Literal[SurfaceType.Tilted, "Tilted"], *, data: None = ..., key: str | None = ..., **kwargs) -> "TiltedSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: "_Ty_ProxySurfaceTypes", *, data: None = ..., key: str | None = ..., **kwargs) -> "ProxySurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, surf_type: SurfaceType | str = ..., *, data: None = ..., key: str | None = ..., **kwargs) -> Surface: ... # noqa: E501
    # Overloads keyed on specific SurfaceData subclasses
    @overload
    def insert(self, index: int, *, data: "ABCDData", key: str | None = ..., **kwargs) -> "ABCDSurface": ...
    @overload
    def insert(self, index: int, *, data: "AtmosphericData", key: str | None = ..., **kwargs) -> "AtmosphericSurface": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "StandardData", key: str | None = ..., **kwargs) -> "Standard": ...
    @overload
    def insert(self, index: int, *, data: "BiconicData", key: str | None = ..., **kwargs) -> "BiconicSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "BlackBoxSurfaceData", key: str | None = ..., **kwargs) -> "BlackBoxSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "DiffractionGratingData", key: str | None = ..., **kwargs) -> "DiffractionGratingSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "IrregularData", key: str | None = ..., **kwargs) -> "IrregularSurface": ...
    @overload
    def insert(self, index: int, *, data: "CoordinateBreakData", key: str | None = ..., **kwargs) -> "CoordinateBreak": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "CubicSplineData", key: str | None = ..., **kwargs) -> "CubicSpline": ...
    @overload
    def insert(self, index: int, *, data: "ExtendedCubicSplineData", key: str | None = ..., **kwargs) -> "ExtendedCubicSpline": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "EvenAsphereData", key: str | None = ..., **kwargs) -> "EvenAsphere": ...
    @overload
    def insert(self, index: int, *, data: "AlternateEvenAsphereData", key: str | None = ..., **kwargs) -> "AlternateEvenAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "ExtendedEvenAsphereData", key: str | None = ..., **kwargs) -> "ExtendedEvenAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "OddAsphereData", key: str | None = ..., **kwargs) -> "OddAsphere": ...
    @overload
    def insert(self, index: int, *, data: "AlternateOddAsphereData", key: str | None = ..., **kwargs) -> "AlternateOddAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "ExtendedOddAsphereData", key: str | None = ..., **kwargs) -> "ExtendedOddAsphere": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "FresnelSurfaceData", key: str | None = ..., **kwargs) -> "FresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "CylinderFresnelSurfaceData", key: str | None = ..., **kwargs) -> "CylinderFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "ExtendedFresnelSurfaceData", key: str | None = ..., **kwargs) -> "ExtendedFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "QTypeAsphereData", key: str | None = ..., **kwargs) -> "QTypeAsphere": ...
    @overload
    def insert(self, index: int, *, data: "ZernikeStandardSagData", key: str | None = ..., **kwargs) -> "ZernikeStandardSag": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "GridSagData", key: str | None = ..., **kwargs) -> "GridSagSurface": ...
    @overload
    def insert(self, index: int, *, data: "ParaxialData", key: str | None = ..., **kwargs) -> "ParaxialSurface": ...
    @overload
    def insert(self, index: int, *, data: "ParaxialXYData", key: str | None = ..., **kwargs) -> "ParaxialXYSurface": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "JonesMatrixSurfaceData", key: str | None = ..., **kwargs) -> "JonesMatrixSurface": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "MuellerMatrixSurfaceData", key: str | None = ..., **kwargs) -> "MuellerMatrixSurface": ... # noqa: E501
    @overload
    def insert(self, index: int, *, data: "PolynomialSurfaceData", key: str | None = ..., **kwargs) -> "PolynomialSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "ExtendedPolynomialSurfaceData", key: str | None = ..., **kwargs) -> "ExtendedPolynomialSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "GeneralizedFresnelSurfaceData", key: str | None = ..., **kwargs) -> "GeneralizedFresnelSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: "TiltedSurfaceData", key: str | None = ..., **kwargs) -> "TiltedSurface": ...  # noqa: E501
    @overload
    def insert(self, index: int, *, data: SurfaceData | None = ..., key: str | None = ..., **kwargs) -> Surface: ... # noqa: E501
    # fmt: on

    def insert(
        self,
        index: int,
        surf_type: SurfaceType | str | None = None,
        data: SurfaceData | None = None,
        key: str | None = None,
        **kwargs,
    ) -> Surface:
        """Insert a new surface at the specified index of the optical system.

        If neither ``surf_type`` nor ``data`` are specified, then the surface type of the inserted
        surface defaults to a :class:`.Standard` surface.

        Parameters
        ----------
        index : int
            Surface number at which to insert the new surface.

        surf_type : :class:`.SurfaceType` | str | None
            Optional type of surface to add. Use this alongside the relevant ``kwargs`` to
            add a specific surface.

            Default: None, which results in a :class:`.Standard` surface being added if ``data`` is also None.

        data : :class:`.SurfaceData` | None
            Optional surface specific data. Specifying this changes the inserted surface
            type to correspond to the type associated with the surface data.

            Default: None

        key : str | None
            Optional alias / key to assign to the surface.

            Default: None

        kwargs : Keyword Arguments
            Keyword arguments to use alongside the specified ``surf_type`` for setting
            surface specific data for the added surface.

        Returns
        -------
        surface : :class:`.Surface`
            The surface which was inserted.

        Raises
        ------
        ValueError
            If ``index`` is a number which is not in the expected range.

            If both ``surf_type`` and ``data`` are given as not-None arguments.

        RuntimeError
            If the surface could not be inserted via the underlying ZOS-API.
        """
        self._check_index(index)

        if surf_type and data:
            raise ValueError("Cannot specify both 'surf_type' and 'data'!")

        if surf_type:
            if isinstance(surf_type, str):
                surf_type = SurfaceType[surf_type]
        else:
            surf_type = data.surf_type if data else SurfaceType.Standard
        surf_type.verify_version()

        LDERow = self.LDE.InsertNewSurfaceAt(index)
        if LDERow is None:
            raise RuntimeError(
                f"Failed to insert {surf_type.name} surface at index {index} of system '{self.name}'",
            )

        logtrace(
            logger,
            "Inserted LDERow object at index %d of system '%s'",
            index,
            self.name,
        )
        self._change_LDERow_type(LDERow, surf_type)

        surf = wrap_surface(LDERow, self).setdata(data, **kwargs)  # pyright: ignore[reportArgumentType]
        if data is not None:
            with tighten_log_level("WARNING"):
                clear_sdia = surf.clear_sdia
                if clear_sdia.is_enabled and clear_sdia.value.m == 0.0 and clear_sdia.is_solvable:
                    try:
                        clear_sdia.solver.automatic()
                    except Exception as e:
                        logger.warning("Failed to automatically solve clear SDIA: %s", e)

                mech_sdia = surf.mech_sdia
                if mech_sdia.is_enabled and mech_sdia.value.m == 0.0 and mech_sdia.is_solvable:
                    try:
                        mech_sdia.solver.automatic()
                    except Exception as e:
                        logger.warning("Failed to automatically solve mech SDIA: %s", e)

        logger.info("Inserted a new %s surface at index %d of system '%s'", surf_type.name, index, self.name)
        return self._insert_component(surf, key=key)

    def _insert_construction_items(
        self,
        index: int,
        items: Sequence[_Ty_Constructable],
        global_ref: str | int | None = None,
    ) -> tuple[Surface, ...]:
        """Insert a mixed stream of construction items at a specific index."""
        self._check_index(index)
        if index == 0:
            raise ValueError("Cannot insert construction items before the Object surface")

        created: list[Surface] = []
        current_index = index
        prev_surface = self[index - 1]
        orig_start_surf_thickness = prev_surface.thickness.value
        try:
            stop_surf = self.stop_surface
            if stop_surf.number <= index:
                orig_stop_data = stop_surf.getdata()
            else:
                orig_stop_data = None
        except StopIteration:
            orig_stop_data = None

        stop_explicitly_defined = sum(isinstance(item, FlatStopElement) for item in items)
        if stop_explicitly_defined > 1:
            logger.warning(
                "Multiple stop surfaces are defined in the construction items. Only the last one will be set as the "
                "stop surface in the system.",
            )

        with tighten_log_level("WARNING"):
            try:
                for item in items:
                    if isinstance(item, BaseCementedLensElementSpec):
                        for key, surf_data in item.surfaces.items():
                            skey = None if key.startswith("__*_") else key
                            surf = self.insert(current_index, data=surf_data, key=skey)
                            created.append(surf)
                            current_index = surf.number + 1
                            prev_surface = surf

                            if key == item.stop_surface:
                                if stop_explicitly_defined:
                                    logger.warning(
                                        "Stop surface '%s' of lens element '%s' is being overridden by an explicit "
                                        "stop surface definition in the construction items.",
                                        key,
                                        item,
                                    )
                                else:
                                    try:
                                        surf.set_as_stop()
                                    except RuntimeError as ex:
                                        logger.warning(str(ex))

                        prev_surface = self[current_index - 1]
                        continue

                    if isinstance(item, FlatStopElement):
                        surf = self.insert(current_index, data=item.data)
                        try:
                            surf.set_as_stop()
                        except RuntimeError as ex:
                            logger.warning(str(ex))
                        created.append(surf)
                        current_index = surf.number + 1
                        prev_surface = surf
                        continue

                    if isinstance(item, SurfaceData):
                        surf = self.insert(current_index, data=item)
                        created.append(surf)
                        current_index = surf.number + 1
                        prev_surface = surf
                        continue

                    gap = _coerce_gap_spec(item)
                    prev_surface.thickness.value = gap.thickness
            except Exception as ex:
                for surf in reversed(created):
                    self.remove(surf)
                self[index - 1].thickness.value = orig_start_surf_thickness
                if orig_stop_data is not None:
                    restored_stop = self.insert(self.image_surface.number, data=orig_stop_data)
                    if not restored_stop.is_stop:
                        try:
                            restored_stop.set_as_stop()
                        except RuntimeError as ex_rs:
                            logger.warning(str(ex_rs))
                raise RuntimeError(
                    f"Failed to construct optical stack at index {index} of system '{self.name}'. All changes "
                    f"have been rolled back. Original error: {ex}",
                ) from ex

        if global_ref is not None:
            if isinstance(global_ref, str):
                if global_ref == "auto":
                    if self.has_infinite_conjugate and created:
                        self.global_ref_surface = created[0]
                    else:
                        self.global_ref_surface = self.object_surface
                else:
                    self.global_ref_surface = self[global_ref]
            elif isinstance(global_ref, int):
                if global_ref < 0 or global_ref >= len(created):
                    raise ValueError(f"Integer 'global_ref' must be in the range [0, {len(created) - 1}]")
                self.global_ref_surface = created[global_ref]
            else:
                raise TypeError(f"Invalid type for 'global_ref': {type(global_ref)}")

        logdetail(
            logger,
            "Constructed optical stack, with %d surfaces, after surface %d:\n%s",
            len(created),
            index - 1,
            "\n\n".join(str(surf) for surf in created),
        )
        return tuple(created)

    def append_many(self, *items: _Ty_Constructable) -> tuple[Surface, ...]:
        """Append a mixed stream of construction items before the Image surface.

        Parameters
        ----------
        items : :class:`.SurfaceData` | :class:`.BaseCementedLensElementSpec` | :class:`.FlatStopElement`
        | :class:`.GapSpec` | :class:`pint.Quantity` | float | int | str
            Ordered construction items.

            Valid value types include:
                - :class:`.SurfaceData`: inserts a single surface.
                - Subclass of :class:`.BaseCementedLensElementSpec`: inserts a multi-surface lens element.
                - :class:`.FlatStopElement`: inserts a flat standard surface which is set as the stop.
                - :class:`.GapSpec`: updates the thickness of the previously existing or newly created surface.
                - :class:`pint.Quantity` | float | int | str: interpreted as a gap thickness and updates the
                  previously existing or newly created surface.

        Returns
        -------
        surfaces : tuple[:class:`.Surface`, ...]
            The surfaces created for the construction items.
        """
        return self._insert_construction_items(self.image_surface.number, items)

    def insert_many(self, index: int, *items: _Ty_Constructable) -> tuple[Surface, ...]:
        """Insert a mixed stream of construction items at a specific index.

        Parameters
        ----------
        items : :class:`.SurfaceData` | :class:`.BaseCementedLensElementSpec` | :class:`.FlatStopElement`
        | :class:`.GapSpec` | :class:`pint.Quantity` | float | int | str
            Ordered construction items.

            Valid value types include:
                - :class:`.SurfaceData`: inserts a single surface.
                - Subclass of :class:`.BaseCementedLensElementSpec`: inserts a multi-surface lens element.
                - :class:`.FlatStopElement`: inserts a flat standard surface which is set as the stop.
                - :class:`.GapSpec`: updates the thickness of the previously existing or newly created surface.
                - :class:`pint.Quantity` | float | int | str: interpreted as a gap thickness and updates the
                  previously existing or newly created surface.

        Returns
        -------
        surfaces : tuple[:class:`.Surface`, ...]
            The surfaces created for the construction items.
        """
        return self._insert_construction_items(index, items)

    # fmt: off
    @overload
    def append_element(self, element: SingletLensElement) -> tuple[Surface, Surface]: ...
    @overload
    def append_element(self, element: DoubletLensElement) -> tuple[Surface, Surface, Surface]: ...
    @overload
    def append_element(self, element: BaseCementedLensElementSpec) -> tuple[Surface, ...]: ...
    # fmt: on

    def append_element(self, element) -> tuple[Surface, ...]:
        """Append a multi-surface lens element before the Image surface.

        Parameters
        ----------
        element : :class:`.BaseCementedLensElementSpec`
            The lens element to append.

        Returns
        -------
        surfaces : tuple[:class:`.Surface`, ...]
            The surfaces created for the lens element.
        """
        return self.append_many(element)

    # fmt: off
    @overload
    def insert_element(self, index: int, element: SingletLensElement) -> tuple[Surface, Surface]: ...
    @overload
    def insert_element(self, index: int, element: DoubletLensElement) -> tuple[Surface, Surface, Surface]: ...
    @overload
    def insert_element(self, index: int, element: BaseCementedLensElementSpec) -> tuple[Surface, ...]: ...
    # fmt: on

    def insert_element(self, index, element) -> tuple[Surface, ...]:
        """Insert a multi-surface lens element at a specific index.

        Parameters
        ----------
        index : int
            The index at which to insert the lens element.

        element : :class:`.BaseCementedLensElementSpec`
            The lens element to insert.

        Returns
        -------
        surfaces : tuple[:class:`.Surface`, ...]
            The surfaces created for the lens element.
        """
        return self.insert_many(index, element)

    def construct(self, *items: _Ty_Constructable, global_ref: str | int | None = "auto") -> tuple[Surface, ...]:
        """Construct a sequential surface stack from construction items.

        .. note::

            This method removes all surfaces between the Object and Image surfaces before
            constructing the new stack, effectively replacing the existing optical system.
            The Object and Image surfaces remain unchanged.

            If you want to construct a stack without removing existing surfaces, use :meth:`insert_many`
            or :meth:`append_many` instead.

        Parameters
        ----------
        items : :class:`.SurfaceData` | :class:`.BaseCementedLensElementSpec` | :class:`.FlatStopElement`
        | :class:`.GapSpec` | :class:`pint.Quantity` | float | int | str
            Ordered construction items.

            Valid value types include:
                - :class:`.SurfaceData`: inserts a single surface.
                - Subclass of :class:`.BaseCementedLensElementSpec`: inserts a multi-surface lens element.
                - :class:`.FlatStopElement`: inserts a flat standard surface which is set as the stop.
                - :class:`.GapSpec`: updates the thickness of the previously existing or newly created surface.
                - :class:`pint.Quantity` | float | int | str: interpreted as a gap thickness and updates the
                  previously existing or newly created surface.

        global_ref : str | int | None
            Optional reference for the global coordinate system. If ``"auto"``, the global
            coordinate system is set to the first surface of the stack if the system has
            an infinite conjugate, or to the Object surface otherwise. If an integer is provided,
            it is interpreted as an index into the newly created surfaces. If a string is
            provided, it is interpreted as a key for one of the newly created surfaces.

            If ``None``, the global coordinate system is not changed.

            Default: ``"auto"``

        Returns
        -------
        stack : tuple[:class:`.Surface`, ...]
            The created surfaces.
        """
        with tighten_log_level("WARNING"):
            while self.num_surfaces > 2:
                self.remove(1)

        created = self._insert_construction_items(1, items, global_ref=global_ref)
        if created and not any(surf.is_stop for surf in created):
            try:
                created[0].set_as_stop()
            except RuntimeError as ex:
                logger.warning(str(ex))

        return created

    def make_double_pass(self, mirror_surf: Surface | str | int):
        """Make the system a double-pass system by adding a mirror at the specified surface.

        Parameters
        ----------
        mirror_surf : :class:`.Surface` | str | int
            The surface to place the mirror at.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "mirror surf")
                - an integer surface number (0-based indexing)

        Raises
        ------
        RuntimeError
            If the execution of the Make Double Pass tool failed.
        """
        if isinstance(mirror_surf, Surface):
            mirror_surf = mirror_surf.number
        else:
            mirror_surf = self[mirror_surf].number

        dur, status = timed_op(lambda: self.LDE.RunTool_MakeDoublePass(mirror_surf))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Make Double Pass tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(f"System '{self.name}' made double-pass at surface index {mirror_surf} in {dur:.3f~#P}")

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Make Double Pass "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def make_focal(self, focal_length: ConvertableToRealScalarQuantityTy):
        """Scale the lens system to the desired focal length.

        Parameters
        ----------
        focal_length : :class:`pint.Quantity` | float | int | str
            The desired focal length.

        Raises
        ------
        RuntimeError
            If the execution of the Make Focal tool failed.
        """
        fl_quantity = lens_quantity(focal_length, opsys=self)
        dur, status = timed_op(lambda: self.LDE.RunTool_MakeFocal(float(fl_quantity.m)))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Make Focal tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(f"System '{self.name}' scaled to focal length {fl_quantity:~P} in {dur:.3f~#P}")

    def convert_to_nsc(
        self,
        *,
        save_before_convert: bool | Literal["auto"] = "auto",
        ignore_err: bool = True,
        to_global_coords: bool = False,
        stop_mech_hwidth: ConvertableToRealScalarQuantityTy | Literal["auto", "none"] = "auto",
        overfill_factor: float = 1.0,
        high_fidelity_resolution: "_TY_HIGH_FIDELITY_RESOLUTION" = "65x65",
    ) -> "NscSystem":
        """Convert the full sequential system to a non-sequential system.

        .. note::

            This method dynamically converts this :class:`.SeqSystem` object to a :class:`.NscSystem` object, as
            the underlying system is in non-sequential mode.

        Parameters
        ----------
        save_before_convert : bool | "auto"
            Whether to save the system before converting. If ``"auto"``, the system
            is saved if it has unsaved changes.

            Default: "auto"

        ignore_err : bool
            Whether errors generated by the conversion are ignored.

            Default: True

        to_global_coords : bool
            Whether to convert surface positions to global coordinates.

            Default: False

        stop_mech_hwidth : Quantity | str | {"auto", "none"}
            The mechanical half-width of the stop in the NSC system.

            Default: "auto", which sets the stop mechanical half-width to 1.1x the
            current stop diameter of the sequential system.

        overfill_factor : float
            The overfill factor for sources in the NSC system.

            Default: 1.0

        high_fidelity_resolution : {"33x33", "65x65", "129x129", "257x257", "513x513", "1025x1025", "2049x2049"}
            The high fidelity resolution for surface to Grid Sag Surface object conversion.

            Default: "65x65"

        Returns
        -------
        opsys : :class:`.NscSystem`
            The converted non-sequential system.
        """
        if save_before_convert == "auto":
            save_before_convert = self.has_unsaved_changes
        if save_before_convert:
            self.save()

        return self.tools.run_convert_to_nsc(
            first_surf="object",
            last_surf="image",
            convert_system=True,
            create_sources_detectors=True,
            ignore_err=ignore_err,
            to_global_coords=to_global_coords,
            stop_mech_hwidth=stop_mech_hwidth,
            overfill_factor=overfill_factor,
            high_fidelity_resolution=high_fidelity_resolution,
        ).opsys

    @overload
    def plot_apodization_map(  # pyright: ignore[reportOverlappingOverload]
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["image", "contour", "contourf"] = "image",
        cmap: str | None = None,
        show: bool = True,
        **surface_kwargs,
    ) -> tuple["Figure", "Axes"]: ...

    @overload
    def plot_apodization_map(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["surface"] = "surface",
        cmap: str | None = None,
        show: bool = True,
        **surface_kwargs,
    ) -> tuple["Figure", "Axes3D"]: ...

    @auto_process_figure()
    def plot_apodization_map(
        self,
        fig: Optional["Figure"] = None,
        header: str | bool = True,
        title: str | bool = True,
        nx: int = 129,
        ny: int = 129,
        plot_type: Literal["image", "surface", "contour", "contourf"] = "image",
        cmap: Optional[Union[str, "Colormap"]] = None,
        show: bool = True,
        **surface_kwargs,
    ):
        """Plot the apodization map for the system pupil.

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            Figure in which to plot the apodization map. If ``None``, a new figure is created.

            Default: None

        header : str | bool
            Header text to display above the plot. If ``True``, a default header is used.
            If ``False``, no header is displayed.

            Default: ``True``

        title : str | bool
            Title for the plot. If ``True``, a default title is used.
            If ``False``, no title is displayed.

            Default: ``True``

        nx : int
            Number of points in the x-direction.

            Default: 129

        ny : int
            Number of points in the y-direction.

            Default: 129

        plot_type : {"image", "surface", "contour", "contourf"}
            Type of plot to create.

            Default: "image"

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        show : bool
            Whether to display the figure immediately. This argument is effectively ignored when
            in an IPython environment such as a Jupyter Notebook, as plots are automatically
            shown anyway after the execution of a cell.

            Default: ``True``

        surface_kwargs : Keyword Arguments
            Additional keyword arguments to pass to the surface plotting function.

        Returns
        -------
        fig : :class:`matplotlib.figure.Figure`
            The figure object containing the plot.

        ax : :class:`matplotlib.axes.Axes`
            The axes object containing the plot.
        """
        from matplotlib.axes import Axes

        fig, ax = get_fig_ax(fig)
        assert isinstance(ax, Axes)

        X, Y = np.mgrid[-1 : 1 : nx * 1j, -1 : 1 : ny * 1j]
        Z = self.apodization_map(nx, ny)
        extent = [-1, 1, -1, 1]
        ax, _ = auto_plot_output_2D_data(
            {
                "z": Z,
                "extent": extent,
                "mesh": (X, Y),
                "xmin": -1,
                "xmax": 1,
                "ymin": -1,
                "ymax": 1,
                "zlabel": "Apodization Factor",
            },
            ax,
            plot_type=plot_type,
            cmap=cmap,
            **surface_kwargs,
        )

        ax.set_xlabel("Normalized Pupil X Coordinate")
        ax.set_ylabel("Normalized Pupil Y Coordinate")

        if title == True:
            title = f"Apodization Map for System '{self.name}'"
        if title:
            ax.set_title(title)

        return fig, ax

    def remove(self, comp: Surface | str | int) -> SurfaceData:
        """Remove a surface from the system.

        .. hint::

            You can also use the ``del`` statement on the system to remove a surface. For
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
        surface : :class:`.Surface` | str | int
            The surface, surface name, or number of the surface, to remove.

        Returns
        -------
        data : :class:`.SurfaceData`
            A copy of the data associated with the removed surface.

        Raises
        ------
        ValueError
            If ``surface`` is a number which is not in the expected range.

        RuntimeError
            If the surface could not be removed via the underlying ZOS-API.
        """
        surface = comp
        if isinstance(surface, Surface):
            surface = surface.number
        else:
            surface = self[surface].number

        index = self._check_index(surface)
        data = self._comps[index].getdata()

        if not self.LDE.RemoveSurfaceAt(surface):
            raise RuntimeError(f"Failed to remove surface number {surface} from system '{self.name}'")

        logger.info("Removed surface number %d (%s) from system '%s'", surface, data.description, self.name)
        return self._remove_component(surface, data)

    def convert_semi_diameters(
        self,
        to_aperture_type: Literal["circular", "floating", "maximum"],
        remove_vignetting_factors: bool = False,
    ) -> list[Surface]:
        """Convert all surfaces which do not already have apertures to the specified aperture type.

        Parameters
        ----------
        to_aperture_type : {"circular", "floating", "maximum"}
            The type of aperture to convert to.

            - "circular": converts semi-diameters to circular apertures.
            - "floating": converts semi-diameters to floating apertures.
            - "maximum": converts semi-diameters to apertures with maximum required size for all rays
                         to pass without vignetting across all configurations.

        remove_vignetting_factors : bool
            Whether to automatically zero the vignetting factors of all defined fields after
            converting the semi-diameters to apertures.

            Default: False

        Returns
        -------
        surfs : list[:class:`.Surface`]
            A list of surfaces that were converted to the specified aperture type.

        Raises
        ------
        ValueError
            If an invalid aperture type is specified for conversion.
        """
        no_prev_aper_surfs = [
            surf for surf in self if not surf.has_aperture and not surf.is_object and not surf.is_image
        ]

        match to_aperture_type.lower():
            case "circular":
                self.LDE.RunTool_ConvertSemiDiametersToCircularApertures()
            case "floating":
                self.LDE.RunTool_ConvertSemiDiametersToFloatingApertures()
            case "maximum":
                self.LDE.RunTool_ConvertSemiDiametersToMaximumApertures()
            case _:
                raise ValueError(
                    f"Invalid aperture type '{to_aperture_type}' specified for conversion! "
                    "Must be one of: 'circular', 'floating', or 'maximum'."
                )

        converted: list[Surface] = []
        for surf in no_prev_aper_surfs:
            surf._refresh_aperture()
            if surf.has_aperture:
                converted.append(surf)

        if converted:
            logger.info(
                "Converted semi-diameters to %s apertures on the following surfaces in system '%s': %s",
                to_aperture_type.lower(),
                self.name,
                ", ".join(quoted(surf.name) for surf in converted),
            )

        if remove_vignetting_factors:
            self.fields.clear_vignetting()

        return converted

    def remove_apertures(self) -> list[Surface]:
        """Switches off all surface apertures in the system.

        Returns
        -------
        removed_apertures : list[:class:`.Surface`]
            A list of surfaces from which apertures were removed.
        """
        no_prev_aper_surfs = [surf.number for surf in self if not surf.has_aperture]

        removed: list[Surface] = []
        self.LDE.RunTool_RemoveAllApertures()

        for surf in self:
            surf._refresh_aperture()
            if surf.number not in no_prev_aper_surfs and not surf.has_aperture:
                removed.append(surf)

        if removed:
            logger.info(
                "Removed apertures from the following surfaces in system '%s': %s",
                self.name,
                ", ".join(quoted(surf.name) for surf in removed),
            )

        if fl_aper_surfs := [surf for surf in self if surf.aperture_type == SurfaceApertureType.FloatingAperture]:
            logger.info(
                "Floating apertures remain on the following surfaces in system '%s', as these apertures were "
                "previously added automatically due to the surfaces having user-defined semi-diameter(s): %s",
                self.name,
                ", ".join(quoted(surf.name) for surf in fl_aper_surfs),
            )

        return removed

    def replace_vignetting_with_apertures(self):
        """Switches off vignetting factors for all fields and places apertures on surfaces."""
        self.LDE.RunTool_ReplaceVignettingWithApertures()

    def reverse_elements(self, first: Surface | str | int, last: Surface | str | int):
        """Reverse the order of a range of surfaces in the system.

        Parameters
        ----------
        first : :class:`.Surface` | str | int
            First surface in range to reverse.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "lens a")
                - an integer surface number (0-based indexing)

        last : :class:`.Surface` | str | int
            Last surface in range to reverse.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "lens b")
                - an integer surface number (0-based indexing)

        Raises
        ------
        RuntimeError
            If the execution of the Reverse Elements tool failed.
        """
        if isinstance(first, Surface):
            first = first.number
        else:
            first = self[first].number
        if isinstance(last, Surface):
            last = last.number
        else:
            last = self[last].number

        dur, status = timed_op(lambda: self.LDE.RunTool_ReverseElements(first, last))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Reverse Elements tool, on system '{self.name}', failed with message: {status.Text}"
            )
        logger.info(f"Reversed surfaces {first} to {last} in system '{self.name}' in {dur:.3f~#P}")

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Reverse Elements "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def transform_elements(
        self,
        first: Surface | str | int,
        last: Surface | str | int,
        order: Literal["decenter -> tilt", "tilt -> decenter"] = "decenter -> tilt",
        use_global_coords: bool = False,
        dec_x: ConvertableToRealScalarQuantityTy = 0,
        dec_y: ConvertableToRealScalarQuantityTy = 0,
        tilt_x: ConvertableToRealScalarQuantityTy = 0,
        tilt_y: ConvertableToRealScalarQuantityTy = 0,
        tilt_z: ConvertableToRealScalarQuantityTy = 0,
        pivot_x: ConvertableToRealScalarQuantityTy = 0,
        pivot_y: ConvertableToRealScalarQuantityTy = 0,
        pivot_z: ConvertableToRealScalarQuantityTy = 0,
    ):
        """Apply coordinate transformations to a range of surfaces via the Tilt/Decenter Element tool.

        Parameters
        ----------
        first : :class:`.Surface` | str | int
            First surface in range to transform.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "lens a")
                - an integer surface number (0-based indexing)

        last : :class:`.Surface` | str | int
            Last surface in range to transform.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[3]``)
                - a string representing the surface name (for example, "lens b")
                - an integer surface number (0-based indexing)

        order : {"decenter -> tilt", "tilt -> decenter"}
            Order of coordinate transformation operations.

            Default: "decenter -> tilt", such that decenter is applied first then tilt.

        use_global_coords : bool
            Whether to use global coordinates.

            Default: False

        dec_x : :class:`pint.Quantity` | float | int | str
            Decenter in x-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of this optical system.

            Default: 0

        dec_y : :class:`pint.Quantity` | float | int | str
            Decenter in y-direction.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of this optical system.

            Default: 0

        tilt_x : :class:`pint.Quantity` | float | int | str
            Tilt angle about the x-axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        tilt_y : :class:`pint.Quantity` | float | int | str
            Tilt angle about the y-axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        tilt_z : :class:`pint.Quantity` | float | int | str
            Tilt angle about the z-axis.

            If a value is specified without units, it is assumed to be in degrees.

            Default: 0

        pivot_x : :class:`pint.Quantity` | float | int | str
            Point of rotation x-coordinate (either local or global depending on ``global_coords``).

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of this optical system.

            Default: 0

        pivot_y : :class:`pint.Quantity` | float | int | str
            Point of rotation y-coordinate (either local or global depending on ``global_coords``).

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of this optical system.

            Default: 0

        pivot_z : :class:`pint.Quantity` | float | int | str
            Point of rotation z-coordinate (either local or global depending on ``global_coords``).

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of this optical system.

            Default: 0

        Raises
        ------
        ValueError
            If ``order`` is not one of the expected options.

        RuntimeError
            If the execution of the Tilt/Decenter Element tool failed.
        """
        if isinstance(first, Surface):
            first = first.number
        else:
            first = self[first].number
        if isinstance(last, Surface):
            last = last.number
        else:
            last = self[last].number

        dec_x = lens_quantity(dec_x, opsys=self)
        dec_y = lens_quantity(dec_y, opsys=self)
        dec = lens_quantity(np.array([dec_x.m, dec_y.m], dtype=np.float64), opsys=self)

        tilt_x = to_quantity(tilt_x, "deg")
        tilt_y = to_quantity(tilt_y, "deg")
        tilt_z = to_quantity(tilt_z, "deg")
        tilt = to_quantity(np.array([tilt_x.m, tilt_y.m, tilt_z.m], dtype=np.float64), "deg")

        pivot_x = lens_quantity(pivot_x, opsys=self)
        pivot_y = lens_quantity(pivot_y, opsys=self)
        pivot_z = lens_quantity(pivot_z, opsys=self)
        pivot = lens_quantity(np.array([pivot_x.m, pivot_y.m, pivot_z.m], dtype=np.float64), opsys=self)

        ptype = "global" if use_global_coords else "local"
        match order.replace(" ", "").lower():
            case "decenter->tilt":
                order_type = get_zosapi_symbol("Editors.LDE.TiltDecenterOrderType.Decenter_Tilt")
                logger.info(
                    f"Applying following transform to surfaces {first} to {last}:\n"
                    f"    Decenter: {dec:~P}\n"
                    f"    Tilt: {tilt:~P}\n"
                    f"about the Pivot point: {pivot:~P} in {ptype} coordinates."
                )
            case "tilt->decenter":
                order_type = get_zosapi_symbol("Editors.LDE.TiltDecenterOrderType.Tilt_Decenter")
                logger.info(
                    f"Applying following transform to surfaces {first} to {last}:\n"
                    f"    Tilt: {tilt:~P}\n"
                    f"    Decenter: {dec:~P}\n"
                    f"about the Pivot point: {pivot:~P} in {ptype} coordinates."
                )
            case _:
                raise ValueError(
                    f"Expected order to be either 'decenter -> tilt' or 'tilt -> decenter', but got {order}"
                )

        ToolSettings = self.LDE.GetTool_TiltDecenterElements()
        ToolSettings.FirstSurface = first
        ToolSettings.LastSurface = last
        ToolSettings.Order = order_type
        ToolSettings.UseGlobalCoordinates = use_global_coords
        ToolSettings.DecenterX, ToolSettings.DecenterY = dec.m
        ToolSettings.TiltX, ToolSettings.TiltY, ToolSettings.TiltZ = tilt.m
        ToolSettings.PivotX, ToolSettings.PivotY, ToolSettings.PivotZ = pivot.m

        dur, status = timed_op(lambda: self.LDE.RunTool_TiltDecenterElements(ToolSettings))
        if status and status.ErrorCode != get_zosapi_symbol("Analysis.ErrorType.Success"):
            raise RuntimeError(
                f"Execution of Tilt/Decenter Element tool, on system '{self.name}', "
                f"failed with message: {status.Text}"
            )
        logger.info(
            f"Applied Tilt/Decenter Element tool to surfaces {first} to {last}, "
            f"of system '{self.name}', in {dur:.3f~#P}",
        )

        self._refresh_container()
        logger.warning(
            "Any previous Surface references have been invalidated for system '%s'. This is due "
            "to the LDE potentially being significantly altered by the Tilt/Decenter Element "
            "tool, resulting in a required refresh of the internal Surface list.",
            self.name,
        )

    def draw(
        self,
        plotter: Optional["Plotter"] = None,
        title: str | bool = True,
        color: str | None = "gray",
        color_by: Literal["surface", "object"] | None = None,
        cmap: Optional[Union[str, "Colormap"]] = None,
        surface_opacity: float | dict[int, float] | None = 0.85,
        rays: Optional[
            Union[
                "StructuredMultiRayCollection",
                "StructuredRaySegmentArray",
                Sequence[Union["StructuredRaySegmentArray", "StructuredMultiRayCollection"]],
                "SingleRayTraceOutput",
                Sequence["SingleRayTraceOutput"],
                T_SeqDrawRayTraceOptions,
            ]
        ] = SeqDrawHexapolarRayTraceOptions(num_rings=6, rays_per_ring=6),
        ray_color: str = "gold",
        ray_color_by: Literal["segment", "wavelength", "field"] | None = "segment",
        ray_cmap: Optional[Union[str, "Colormap"]] = None,
        ray_opacity: float = 1.0,
        ray_line_width: float = 1.0,
        ray_render_lines_as_tubes: bool = True,
        ray_tube_radius: float | None = None,
        ray_split_on_level_reset: bool = True,
        ray_max: int | None = None,
        mark_ray_intercepts: bool | Literal["only"] = False,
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

            See :ref:`visualize_seq_systems` for more details and examples on using this method.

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

        color_by : {"surface", "object"} | None
            The attribute to color surface meshes by.

            Default: None, which colors all meshes the same color specified by ``color``.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            The colormap to use for surface mesh coloring. Ignored if ``color_by`` is None. The default
            colormap is defined by the underlying plotting library.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        surface_opacity : float | dict[int, float] | None
            The opacity of the surfaces.

            - If a float, this opacity is applied to all surfaces.
            - If a dict, keys are surface numbers and values are per-surface opacity fractions.
                The key ``-1`` acts as a default for surfaces not explicitly listed.

            Default: 0.85

        rays : ray-like data or ray trace options
            The rays to visualize. This can be any of the following:

            - A single :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray`.
            - A sequence of :class:`StructuredMultiRayCollection` or :class:`StructuredRaySegmentArray` objects, for
              visualizing multiple ray sets in the same plot.
            - A :class:`SingleRayTraceOutput` or a sequence of these outputs, using
              ``DirectionCosines`` ray data. Both real and paraxial paths are traced and drawn.
              These outputs cannot be mixed with structured ray data in the same sequence.
            - A subclass instance of :class:`SeqDrawRayTraceOptionsBase`, which is used to generate rays via
              an automatic ray trace of the system using the specified options.
            - Or ``None``, to only visualize the system geometry without any rays.

            .. hint::

                See section "Specify ray patterns" in :ref:`visualize_seq_systems` for more details and examples.

            Default: A hexapolar ray trace with 6 rings and 6 rays per ring, generated via
            :class:`SeqDrawHexapolarRayTraceOptions`.

        ray_color : str
            The color of the rays. Ignored if ``ray_color_by`` is specified.

            Default: "gold", though this is ignored if ``ray_color_by`` is not changed from the default "segment".

        ray_color_by : {"segment", "wavelength", "field"} | None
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

        Raises
        ------
        TypeError
            If a ray sequence contains unsupported elements or mixes single-ray trace
            outputs with structured ray data.
        ValueError
            If a single-ray trace output does not contain ``DirectionCosines`` ray data.
        """
        if title == True:
            title = self.title or f"Visualization of '{self.filepath.name}'"
        with tighten_log_level("WARNING"):
            from ..results.outputs.analyses.seqsrt import SingleRayTraceOutput
            from ..results.outputs.tools.tracing import StructuredMultiRayCollection, StructuredRaySegmentArray

            if isinstance(rays, SingleRayTraceOutput):
                rays = [rays]
            if isinstance(rays, Sequence):
                single_ray_outputs: list[SingleRayTraceOutput] = []
                structured_rays: list[StructuredMultiRayCollection | StructuredRaySegmentArray] = []
                for i, ray in enumerate(rays):
                    if isinstance(ray, SingleRayTraceOutput):
                        single_ray_outputs.append(ray)
                    elif isinstance(ray, (StructuredMultiRayCollection, StructuredRaySegmentArray)):
                        structured_rays.append(ray)
                    else:
                        raise TypeError(
                            f"Expected rays[{i}] to be a SingleRayTraceOutput, StructuredMultiRayCollection, "
                            f"or StructuredRaySegmentArray, got {type(ray).__name__}."
                        )

                if single_ray_outputs and structured_rays:
                    raise TypeError("Cannot mix SingleRayTraceOutput objects with structured ray data.")
                if any(r.metadata.ray_trace_type != "DirectionCosines" for r in single_ray_outputs):
                    raise ValueError("Unsupported ray trace type found in rays.")

                for r in single_ray_outputs:
                    wavelength = next(w for w in self.wavelengths if w.getdata() == r.metadata.wavelength)
                    index = 1 if self.object_surface.is_inf_thick else 0

                    structured_rays.append(
                        self.tools.run_full_sequential_ray_path(
                            pupil=False,
                            start_surf="object",
                            wave=wavelength,
                            x=r.real_ray_data.x[index],  # pyright: ignore[reportIndexIssue]
                            y=r.real_ray_data.y[index],  # pyright: ignore[reportIndexIssue]
                            z=r.real_ray_data.z[index],  # pyright: ignore[reportIndexIssue]
                            l=r.real_ray_data.l[index],
                            m=r.real_ray_data.m[index],
                            n=r.real_ray_data.n[index],
                            ray_trace_type="real",
                        ).ray_data
                    )
                    structured_rays.append(
                        self.tools.run_full_sequential_ray_path(
                            pupil=False,
                            start_surf="object",
                            wave=wavelength,
                            x=r.paraxial_ray_data.x[index],  # pyright: ignore[reportIndexIssue]
                            y=r.paraxial_ray_data.y[index],  # pyright: ignore[reportIndexIssue]
                            z=r.paraxial_ray_data.z[index],  # pyright: ignore[reportIndexIssue]
                            l=r.paraxial_ray_data.l[index],
                            m=r.paraxial_ray_data.m[index],
                            n=r.paraxial_ray_data.n[index],
                            ray_trace_type="paraxial",
                        ).ray_data
                    )
                rays_ = structured_rays
            elif isinstance(rays, SeqDrawRayTraceOptionsBase):
                gen_rays: dict[int, "StructuredMultiRayCollection"] = {}
                px, py = rays.generate_pupil_arrays()
                if px.size > 0 and py.size > 0:
                    gen_rays = {
                        field.number: self.tools.run_full_sequential_ray_path(
                            pupil=True,
                            wave=rays.wave,
                            field=field,
                            px=px,
                            py=py,
                            ray_trace_type=rays.ray_trace_type,
                            polarization=rays.use_polarization,
                        ).ray_data
                        for field in (self.fields if rays.field == "all" else (rays.field,))
                    }

                if isinstance(rays, SeqDrawListRayTraceOptions):
                    direct = rays.generate_direct_arrays()
                    if any(arr.size > 0 for arr in direct):
                        x, y, z, l, m, n = direct
                        gen_rays[-1] = self.tools.run_full_sequential_ray_path(
                            pupil=False,
                            start_surf="object",
                            wave=rays.wave,
                            x=x,
                            y=y,
                            z=z,
                            l=l,
                            m=m,
                            n=n,
                            ray_trace_type=rays.ray_trace_type,
                            polarization=rays.use_polarization,
                        ).ray_data

                rays_ = gen_rays if gen_rays else None
            else:
                rays_ = rays

            return self.tools.run_shaded_model_visualization_export().pvplot(
                plotter=plotter,
                title=title,
                color=color,
                color_by=color_by,
                cmap=cmap,
                surface_opacity=surface_opacity,
                rays=rays_,
                ray_color=ray_color,
                ray_color_by=ray_color_by if ray_color_by != "field" else "source",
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
        mode: Literal["cross-section"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        num_rays: int = 7,
        field: Field | str | int = "all",
        wave: Wavelength | str | int = "primary",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        only_marginal_chief: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    @overload # noqa: E301
    def static_draw(
        self,
        mode: Literal["3d layout"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        num_rays: int = 7,
        field: Field | str | int = "all",
        wave: Wavelength | str | int = "primary",
        ray_pattern: Literal["xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"] = "xy-fan",
        hide_faces: bool = False,
        hide_edges: bool = False,
        hide_xbars: bool = False,
        draw_paraxial_pupils: bool = False,
        draw_real_entrance_pupils: bool | Literal[4, 8, 16, 32] = False,
        draw_real_exit_pupils: bool | Literal[4, 8, 16, 32] = False,
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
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
        num_rays: int = 7,
        field: Field | str | int = "all",
        wave: Wavelength | str | int = "primary",
        ray_pattern: Literal["xy-fan", "x-fan", "y-fan", "ring", "list", "random", "grid", "solid-ring"] = "xy-fan",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        split_nsc_rays: bool = False,
        scatter_nsc_rays: bool = False,
        angular_segments: Literal[8, 16, 32, 64, 128] = 32,
        radial_segments: Literal[8, 16, 32, 64, 128] = 16,
        camera_elev: ConvertableToRealScalarQuantityTy = 45,
        camera_azim: ConvertableToRealScalarQuantityTy = 35,
        camera_roll: ConvertableToRealScalarQuantityTy = -30,
        opacity: Literal["ignore", "consider", "50%"] = "50%",
        brightness: ConvertableToRealScalarQuantityTy = "50%",
        draw_section: ConvertableToRealScalarQuantityTy = "100%",
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
    ) -> tuple["Figure", "Axes"]: ...
    # fmt: on

    def static_draw(
        self,
        mode: Literal["cross-section", "3d layout", "shaded model"],
        *,
        fig: Optional["Figure"] = None,
        resolution: tuple[int, int] = (1280, 720),
        num_rays: int = 7,
        field: Field | str | int | Literal["all"] = "all",
        wave: Wavelength | str | int | Literal["all"] = "primary",
        fletch_rays: bool = False,
        delete_vignetted: bool = False,
        surf_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        ray_line_thickness: Literal["thinnest", "thin", "standard", "thick", "thickest"] = "standard",
        color_rays_by: Literal["fields", "wavelength"] = "fields",
        invert: bool | Literal["auto"] = "auto",
        save_path: Optional[Path | str] = None,
        title: str | bool = True,
        show: bool = True,
        **kwargs,
    ) -> tuple["Figure", "Axes"]:
        """Generate a layout image of the system in the specified mode (cross-section, 3D layout or shaded model).

        Parameters
        ----------
        fig : :class:`matplotlib.figure.Figure` | None
            The figure in which to plot the layout. If ``None``, a new figure is created.

            Default: None

        resolution : tuple[int, int]
            The resolution of the exported layout image, in pixels, as a tuple of (x_pixels, y_pixels).

            Default: (1280, 720)

        num_rays : int
            The number of rays, per field and wavelength, to use for the layout export.

            Default: 7

        field : :class:`.Field` | str | int | {"all"}
            The field to use for the analysis.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)
                - the string "all" to indicate all fields should be used

            Default: "all", such that all fields in the system are considered.

        wave : :class:`.Wavelength` | str | int | {"all"}
            The wavelength to use for the analysis.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)
                - the string "all" to indicate all wavelengths should be used

            Default: "primary", such that the primary wavelength in the system is used.

        fletch_rays : bool
            Whether to fletch rays in the layout export.

            Default: False

        delete_vignetted : bool
            Whether to delete vignetted rays in the layout export.

            Default: False

        surf_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The surface line thickness for the layout export.

            Default: "standard"

        ray_line_thickness : {"thinnest", "thin", "standard", "thick", "thickest"}
            The ray line thickness for the layout export.

            Default: "standard"

        color_rays_by : {"fields", "wavelength"}
            The setting for coloring rays by fields or wavelength in the layout export.

            Default: "fields"

        invert : bool | "auto"
            Whether to automatically invert the layout image colors. If "auto", the image is
            inverted if the plotting mode is set to "dark" in matplotlib.

            Default: "auto"

        save_path : pathlib.Path | str
            Optional path at which to save the generated layout image. If ``None``, the
            image is not saved to disk.

            Default: None

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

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
                case "cross-section":
                    out = self.tools.run_cross_section_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        num_rays=num_rays,
                        field=field,
                        wave=wave,
                        fletch_rays=fletch_rays,
                        delete_vignetted=delete_vignetted,
                        only_marginal_chief=kwargs.get("only_marginal_chief", False),
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                    )
                case "3d layout":
                    out = self.tools.run_3d_layout_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        num_rays=num_rays,
                        field=field,
                        wave=wave,
                        ray_pattern=kwargs.get("ray_pattern", "xy-fan"),
                        hide_faces=kwargs.get("hide_faces", False),
                        hide_edges=kwargs.get("hide_edges", False),
                        hide_xbars=kwargs.get("hide_xbars", False),
                        draw_paraxial_pupils=kwargs.get("draw_paraxial_pupils", False),
                        draw_real_entrance_pupils=kwargs.get("draw_real_entrance_pupils", False),
                        draw_real_exit_pupils=kwargs.get("draw_real_exit_pupils", False),
                        fletch_rays=fletch_rays,
                        delete_vignetted=delete_vignetted,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=kwargs.get("split_nsc_rays", False),
                        scatter_nsc_rays=kwargs.get("scatter_nsc_rays", False),
                        camera_elev=kwargs.get("camera_elev", 45),
                        camera_azim=kwargs.get("camera_azim", 35),
                        camera_roll=kwargs.get("camera_roll", -30),
                    )
                case "shaded model":
                    out = self.tools.run_shaded_model_export(
                        output_file=out_file,
                        xpixels=xpixels,
                        ypixels=ypixels,
                        num_rays=num_rays,
                        field=field,
                        wave=wave,
                        ray_pattern=kwargs.get("ray_pattern", "xy-fan"),
                        fletch_rays=fletch_rays,
                        delete_vignetted=delete_vignetted,
                        surf_line_thickness=surf_line_thickness,
                        ray_line_thickness=ray_line_thickness,
                        color_rays_by=color_rays_by,
                        split_nsc_rays=kwargs.get("split_nsc_rays", False),
                        scatter_nsc_rays=kwargs.get("scatter_nsc_rays", False),
                        angular_segments=kwargs.get("angular_segments", 32),
                        radial_segments=kwargs.get("radial_segments", 16),
                        camera_elev=kwargs.get("camera_elev", 45),
                        camera_azim=kwargs.get("camera_azim", 35),
                        camera_roll=kwargs.get("camera_roll", -30),
                        opacity=kwargs.get("opacity", "50%"),
                        brightness=kwargs.get("brightness", "50%"),
                        draw_section=kwargs.get("draw_section", "100%"),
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
        row_styler: Optional[Callable[[Surface], str]] = None,
        show: bool = True,
        double_fmt=".5g",
        **kwargs,
    ) -> dict[SurfaceType | str, _rich_Table]:
        """Construct tables of the surface data.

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

        row_styler : Callable[[:class:`.Surface`], str] | None
            A function which takes a :class:`.Surface` instance and returns a string
            representing the style to apply to the corresponding row in each table.

            If ``None``, a default styling scheme is used, where the Object,
            Image, and Stop surfaces are highlighted.

            Default: None

        show : bool
            Whether to display the generated table(s) via a :func:`rich.print` call.

            Default: True

        double_fmt : str
            The format specifier for displaying floating point values in each table.

            Default: ``".5g"``

        kwargs: Keyword Arguments
            Arguments to forward to each :class:`rich.table.Table` constructor.

        Returns
        -------
        tables : dict[:class:`.SurfaceType` | str, :class:`rich.table.Table`]
            A dictionary mapping each surface type (and a special key ``"*"`` for the base
            surface data) to the corresponding generated rich table.
        """
        if row_styler is None:

            def _row_styler(surf: Surface) -> str:
                if surf.is_object:
                    return "bold"
                elif surf.is_image:
                    return "bold"
                elif surf.is_stop:
                    return "italic"
                return ""

            row_styler = _row_styler

        return cast(
            dict[SurfaceType | str, _rich_Table],
            self._tabulate_base(
                enable_cmaps=enable_cmaps,
                strip_zero_columns=strip_zero_columns,
                overflow=overflow,
                row_styler=row_styler,
                show=show,
                double_fmt=double_fmt,
                **kwargs,
            ),
        )
