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

"""Base surface type and associated logic."""

import abc
from contextlib import contextmanager
from dataclasses import dataclass, field
import logging
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Generator, Literal, Optional, Union, cast, overload
import warnings

import numpy as np

from .. import Quantity
from .._typing import TypeVar
from ..component import Component, ComponentData
from ..enums import SurfaceType
from ..enums.apertures import SurfaceApertureType, _Ty_SurfaceApertureType
from ..env import logdetail
from ..parameter.base import _ParameterInfo
from ..parameter.coating import CoatingParameter
from ..parameter.material import MaterialParameter
from ..parameter.radius import ConicParameter, SeqCurvatureAuxParameter, SeqRadiusOfCurvParameter
from ..parameter.sdia import ChipZoneParameter, ClearSDIAParameter, MechSDIAParameter
from ..parameter.tce import TCEParameter
from ..parameter.thickness import ThicknessParameter
from ..utilities._type_aliases import (
    BooleanArrayTy,
    ConvertableToRealScalarQuantityTy,
    DoubleArrayQuantityTy,
    RealFlexTy,
    RealQuantityMaybeArrayTy,
    RealQuantityTy,
    RealValueOrQuantityTy,
)
from ..utilities.math import curv_from_radius, radius_from_curv
from ..utilities.misc import has_path
from ..utilities.net import get_zosapi_symbol
from ..utilities.plotting import auto_plot_pv_mesh_data, auto_process_plotter
from ..utilities.strings import indent, quoted
from ..utilities.units import dimensionless_quantity, get_lens_units, lens_quantity, to_quantity, value_magnitude
from .apertures import (
    BaseApertureSettings,
    CircularApertureSettings,
    CircularObscurationSettings,
    EllipticalApertureSettings,
    EllipticalObscurationSettings,
    FloatingApertureSettings,
    RectangularApertureSettings,
    RectangularObscurationSettings,
    SpiderApertureSettings,
    UserDefinedApertureSettings,
    UserDefinedObscurationSettings,
    _wrap_aperture_settings,
)
from .pop import PhysicalOpticsSurfaceSettings

if TYPE_CHECKING:
    from matplotlib.colors import Colormap
    from pyvista import Plotter
    from pyvista.jupyter import JupyterBackendOptions

    from ..enums.surfaces import _Ty_ProxySurfaceTypes
    from ..opsys.seq import SeqSystem
    from .abcd import ABCDSurface
    from .asphere import (
        AlternateEvenAsphere,
        AlternateOddAsphere,
        EvenAsphere,
        ExtendedEvenAsphere,
        ExtendedOddAsphere,
        OddAsphere,
        QTypeAsphere,
    )
    from .atmospheric import AtmosphericSurface
    from .blackbox import BlackBoxSurface
    from .coordbrk import CoordinateBreak
    from .fresnel import CylinderFresnelSurface, ExtendedFresnelSurface, FresnelSurface, GeneralizedFresnelSurface
    from .geometries import TiltedSurface
    from .grating import DiffractionGratingSurface
    from .gridsag import GridSagSurface
    from .irregular import IrregularSurface
    from .paraxial import ParaxialSurface, ParaxialXYSurface
    from .polarizers import JonesMatrixSurface, MuellerMatrixSurface
    from .polynomial import ExtendedPolynomialSurface, PolynomialSurface
    from .spline import CubicSpline, ExtendedCubicSpline
    from .standard import BiconicSurface, Standard
    from .zernike import ZernikeStandardSag

logger = logging.getLogger(__name__)


@dataclass(init=False, frozen=True)
class SurfaceData(ComponentData, abc.ABC):
    """Data common to all sequential surfaces."""

    radius: RealQuantityTy = Quantity(math.inf, "mm")
    """The radius of curvature of the surface."""
    curv: RealQuantityTy = Quantity(0.0, "1/mm")
    """The curvature (reciprocal of the radius of curvature) of the surface."""
    conic: RealQuantityTy = Quantity(0.0)
    """The conic constant of the surface."""
    thickness: RealQuantityTy = Quantity(0.0, "mm")
    """The thickness of the surface."""
    material: str = ""
    """Material name applied to the surface."""
    coating: str = ""
    """Coating name applied to the surface."""
    clear_sdia: RealQuantityTy = Quantity(0.0, "mm")
    """The clear semi-diameter of the surface."""
    mech_sdia: RealQuantityTy = Quantity(0.0, "mm")
    """The mechanical semi-diameter of the surface."""
    chip_zone: RealQuantityTy = Quantity(0.0, "mm")
    """The chip zone of the surface."""
    tce: RealQuantityTy = Quantity(0.0, "1/MK")
    """The thermal coefficient of expansion (TCE) of the surface."""

    _surf_type: ClassVar[Optional[SurfaceType]] = None

    _name_formatter = {
        **ComponentData._name_formatter,
        "curv": "Curvature",
        "clear_sdia": "Clear SDIA",
        "mech_sdia": "Mech SDIA",
        "tce": "TCE",
    }

    _value_formatter = {
        **ComponentData._value_formatter,
        "coating": lambda v: quoted(v) if v and v.casefold() != "none" else None,
    }

    _auxiliary_properties = ComponentData._auxiliary_properties + ("curv",)

    def __init__(
        self,
        *,
        radius: ConvertableToRealScalarQuantityTy = math.inf,
        curv: ConvertableToRealScalarQuantityTy = 0.0,
        conic: RealValueOrQuantityTy = 0.0,
        thickness: ConvertableToRealScalarQuantityTy = 0.0,
        material: str = "",
        coating: str = "",
        clear_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        mech_sdia: ConvertableToRealScalarQuantityTy = 0.0,
        chip_zone: ConvertableToRealScalarQuantityTy = 0.0,
        tce: ConvertableToRealScalarQuantityTy = 0.0,
    ):
        """Initialize the surface data.

        Parameters
        ----------
        radius : :class:`pint.Quantity` | float | int | str
            Radius of curvature of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: infinity, meaning a flat surface.

        curv : :class:`pint.Quantity` | float | int | str
            Curvature (reciprocal of radius of curvature) of the surface.

            If a value is specified without units, it is assumed to be in 1 / :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0, meaning a flat surface.

        conic : float
            Conic constant of the surface.

            Default: 0.0, meaning a spherical surface.

        thickness : :class:`pint.Quantity` | float | int | str
            Thickness of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        material : str
            Material name applied to the surface.

            Default: "", meaning no material is applied.

        coating : str
            Coating name applied to the surface.

            Default: "", meaning no coating is applied.

        clear_sdia : :class:`pint.Quantity` | float | int | str
            Clear semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        mech_sdia : :class:`pint.Quantity` | float | int | str
            Mechanical semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        chip_zone : :class:`pint.Quantity` | float | int | str
            Chip zone semi-diameter of the surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the :attr:`.ZOS.primary_system`.

            Default: 0.0.

        tce : :class:`pint.Quantity` | float | int | str
            Thermal coefficient of expansion of the surface.

            If a value is specified without units, it is assumed to be in 1/MK.

            Default: 0.0.
        """
        curv = cast(RealQuantityTy, to_quantity(curv, get_lens_units() ** -1))
        radius = cast(RealQuantityTy, lens_quantity(radius))

        if curv.m != 0 and not math.isinf(radius.m):
            raise ValueError("Cannot specify both curv and radius arguments!")
        using_curv = curv.m != 0

        # Note: have to use use object.__setattr__ here to bypass immutability
        #       otherwise enforced by using frozen=True in dataclass declaration
        object.__setattr__(self, "radius", radius if not using_curv else radius_from_curv(curv))
        object.__setattr__(self, "curv", curv if using_curv else curv_from_radius(radius))
        object.__setattr__(self, "conic", dimensionless_quantity(conic))
        object.__setattr__(self, "thickness", lens_quantity(thickness))
        object.__setattr__(self, "material", material)
        object.__setattr__(self, "coating", coating)
        object.__setattr__(self, "clear_sdia", lens_quantity(clear_sdia))
        object.__setattr__(self, "mech_sdia", lens_quantity(mech_sdia))
        object.__setattr__(self, "chip_zone", lens_quantity(chip_zone))
        object.__setattr__(self, "tce", to_quantity(tce, "1/MK"))

    @property
    def surf_type(self) -> SurfaceType:
        """Retrieve the :class:`.SurfaceType` literal."""
        return self._surf_type or getattr(self, "data_type")

    @property
    def description(self) -> str:
        """A brief description of the surface data."""
        rs = self.format_value("radius", spec=".3f")
        ts = self.format_value("thickness", spec=".3f")
        ms = self.format_value("material")
        return f"[{self.surf_type.name}]: r = {rs}, z = {ts}, material = {ms}"


T_SurfData = TypeVar("T_SurfData", bound=SurfaceData, covariant=True, default=SurfaceData)


class Surface(Component[T_SurfData], abc.ABC):
    """Abstract base type for a sequential mode surface."""

    data_class_type = SurfaceData

    _type_name = "Surface"

    _api_editor_name = "LDE"
    _api_row_getter = "LDE.GetSurfaceAt"

    _param_metadata = {
        **Component._param_metadata,
        "radius": _ParameterInfo(SeqRadiusOfCurvParameter, "RadiusCell"),
        "curv": _ParameterInfo(SeqCurvatureAuxParameter, "RadiusCell"),
        "thickness": _ParameterInfo(ThicknessParameter, "ThicknessCell"),
        "material": _ParameterInfo(MaterialParameter, "MaterialCell"),
        "coating": _ParameterInfo(CoatingParameter, "CoatingCell"),
        "clear_sdia": _ParameterInfo(ClearSDIAParameter, "SemiDiameterCell"),
        "chip_zone": _ParameterInfo(ChipZoneParameter, "ChipZoneCell"),
        "conic": _ParameterInfo(ConicParameter, "ConicCell"),
        "mech_sdia": _ParameterInfo(MechSDIAParameter, "MechanicalSemiDiameterCell"),
        "tce": _ParameterInfo(TCEParameter, "TCECell"),
    }

    def __init__(self, Row, owner):
        """Initialize the surface."""
        super().__init__(Row, owner)

        self._refresh_aperture()
        self.__physical_optics_settings = PhysicalOpticsSurfaceSettings(self)

    def _refresh_aperture(self):
        self.__aperture = _wrap_aperture_settings(self)

    def __str__(self) -> str:
        """Make a string representation of the surface, containing associated surface data."""
        base_str = super().__str__()
        if self.has_aperture and self.aperture_type != SurfaceApertureType.FloatingAperture:
            aper_str = f"\n\n{indent(self.aperture)}"
        else:
            aper_str = ""
        return base_str + aper_str

    def _on_add(self):
        """Perform necessary operations after the component is added to the system."""
        super()._on_add()
        try:
            if avail_import_files := list(self.get_available_import_files()):
                logdetail(
                    logger,
                    "Surface '%s' has the following available import files in directory '%s': %s",
                    self.name,
                    self.default_import_directory,
                    ", ".join(quoted(str(file.name)) for file in avail_import_files),
                )
        except Exception as e:
            logger.warning(
                "Failed to retrieve available import files for surface '%s' after adding it to the system! "
                "Error was: %s",
                self.name,
                e,
            )

    def _on_type_change(self):
        """Perform necessary operations after the component type is changed."""
        super()._on_type_change()
        try:
            if avail_import_files := list(self.get_available_import_files()):
                logdetail(
                    logger,
                    "Surface '%s' has the following available import files in directory '%s': %s",
                    self.name,
                    self.default_import_directory,
                    ", ".join(quoted(str(file.name)) for file in avail_import_files),
                )
        except Exception as e:
            logger.warning(
                "Failed to retrieve available import files for surface '%s' after changing its type! " "Error was: %s",
                self.name,
                e,
            )

    @property
    def _special_str(self) -> str:
        if self.is_object:
            return " (OBJECT)"
        if self.is_image:
            return " (IMAGE)"
        if self.is_stop:
            return " (STOP)"
        return super()._special_str

    @property
    def _extra_type_info_str(self) -> str:
        if self.has_aperture:
            return f" ({self.aperture_type.name})"  # pyright: ignore[reportOptionalMemberAccess]
        return super()._extra_type_info_str

    @property
    def aperture(self) -> Optional[BaseApertureSettings]:
        """The aperture settings for this surface, if any."""
        if pickup_surf := self.aperture_pickup_from:
            return pickup_surf.aperture
        return self.__aperture

    @property
    def physical_optics_settings(self) -> PhysicalOpticsSurfaceSettings:
        """The physical optics propagation settings for this surface."""
        return self.__physical_optics_settings

    @property
    def aperture_pickup_from(self) -> Optional["Surface"]:
        """The surface from which this surface picks up its aperture, if any.

        When setting this property, the value can be given as:
            - a :class:`.Surface` instance directly (for example, ``opsys[4]``)
            - a string representing the surface name (for example, "custom surf name")
            - an integer surface number (0-based indexing)
        """
        if self.TheLDERow.ApertureData.IsPickedUp:
            return self.opsys[self.TheLDERow.ApertureData.PickupFrom]
        return None

    @aperture_pickup_from.setter
    def aperture_pickup_from(self, value: Union["Surface", int, str, None]):
        if value is None:
            self.TheLDERow.ApertureData.SetPickupNone()
            logdetail(logger, "Set surface '%s' to not pick up aperture from any other surface", self.name)
            self._refresh_aperture()
        else:
            if isinstance(value, Surface):
                surf_num = value.number
            elif isinstance(value, str):
                surf_num = self.opsys[value].number
            else:
                surf_num = int(value)

            self.TheLDERow.ApertureData.PickupFrom = surf_num
            if self.TheLDERow.ApertureData.PickupFrom == surf_num:
                logdetail(
                    logger,
                    "Set surface '%s' to pick up aperture from surface: %s",
                    self.name,
                    self.opsys[surf_num].description,
                )
                self.opsys._auto_check_status("MajorValueChanges")
            else:
                raise RuntimeError(
                    f"Failed to set surface '{self.name}' to pick up aperture from surface number {surf_num}!"
                )

            self.__aperture = None

    @property
    def aperture_type(self) -> SurfaceApertureType | None:
        """The type of aperture on this surface, if any."""
        at = int(self.TheLDERow.ApertureData.CurrentType)
        if at == 0:
            return None
        return SurfaceApertureType(at)

    @property
    def chip_zone(self) -> ChipZoneParameter:
        """Chip zone value."""
        return self._chip_zone

    @chip_zone.setter
    def chip_zone(self, value: ConvertableToRealScalarQuantityTy):
        self._chip_zone.value = value

    @property
    def clear_sdia(self) -> ClearSDIAParameter:
        """Clear semi-diameter of the surface."""
        return self._clear_sdia

    @clear_sdia.setter
    def clear_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._clear_sdia.value = value

    @property
    def coating(self) -> CoatingParameter:
        """Coating applied to the surface."""
        return self._coating

    @coating.setter
    def coating(self, value: str):
        self._coating.value = value

    @property
    def conic(self) -> ConicParameter:
        """Conic constant value."""
        return self._conic

    @conic.setter
    def conic(self, value: RealValueOrQuantityTy):
        self._conic.value = value

    @property
    def curv(self) -> SeqCurvatureAuxParameter:
        """Curvature (reciprocal of radius of curvature) of the surface.

        .. note::

            This is an "auxiliary" parameter, as there is no underlying cell in the
            LDE corresponding to curvature. Instead, :attr:`.Parameter.TheCell` property
            of this parameter is the same as for the :attr:`.Surface.radius` (i.e., the
            radius cell). The :attr:`.CurvatureAuxParameter.value` property applies the
            reciprocal to the value of the underlying cell to get / set the radius from
            the curvature.

            In short, this parameter exists as a convenient way for you to work with
            curvatures instead of radius of curvatures if you so desire.
        """
        return self._curv

    @curv.setter
    def curv(self, value: ConvertableToRealScalarQuantityTy):
        self._curv.value = value

    @property
    def data_type(self) -> SurfaceType:
        """The :class:`.SurfaceType` literal corresponding to this surface."""
        return SurfaceType(int(self.TheLDERow.Type))

    @property
    def default_import_directory(self) -> Path:
        """The default directory from which import files are listed for this surface."""
        return Path(str(self.TheLDERow.ImportData.DefaultImportDirectory))

    @property
    def disable_clear_sdia_margins(self) -> bool:
        """Whether to disable margins on clear semi-diameter values."""
        return bool(self.TheLDERow.ApertureData.DisableClearSemiDiameterMarginsForThisSurface)

    @disable_clear_sdia_margins.setter
    def disable_clear_sdia_margins(self, value: bool):
        value = bool(value)
        self.TheLDERow.ApertureData.DisableClearSemiDiameterMarginsForThisSurface = value
        if value:
            logdetail(
                logger,
                "Disabled clear semi-diameter margins for surface '%s'. This means that the sdia_margin and ",
                "sdia_margin_pct values on the system aperture will not be applied to the clear semi-diameter "
                "of this surface.",
                self.name,
            )

    @property
    def has_aperture(self) -> bool:
        """Whether an aperture has been applied to the surface."""
        return self.aperture is not None

    @property
    def has_coating(self) -> bool:
        """Whether a coating has been applied to the surface."""
        return bool(self.coating)

    @property
    def has_finite_extent(self) -> bool:
        """Whether the surface has a finite transverse size."""
        return not math.isinf(self.clear_sdia) and not math.isinf(self.mech_sdia)

    @property
    def has_material(self) -> bool:
        """Whether a material has been applied to the surface."""
        return bool(self.material)

    @property
    def is_composite(self) -> bool:
        """Get or set whether this surface is treated as a composite surface."""
        return bool(self.TheLDERow.CompositeData.IsCompositeSurface)

    @is_composite.setter
    def is_composite(self, value: bool):
        was_composite = self.is_composite
        flag = bool(value)
        self.TheLDERow.CompositeData.IsCompositeSurface = flag
        if self.is_composite != flag:
            raise RuntimeError(f"Failed to set surface '{self.name}' composite state to {flag}!")

        if self.is_composite:
            if not was_composite:
                logdetail(logger, "Set surface '%s' to be a composite surface", self.name)
            else:
                logger.warning("Surface '%s' is already a composite surface", self.name)
        else:
            if was_composite:
                logdetail(logger, "Set surface '%s' to not be a composite surface", self.name)
            else:
                logger.warning("Surface '%s' is already not a composite surface", self.name)

    @property
    def is_flat(self) -> bool:
        """Whether the surface is flat (i.e., has infinite-valued :attr:`.Surface.radius`)."""
        return not self.radius.is_enabled or math.isinf(self.radius)

    @property
    def is_ignored(self) -> bool:
        """Whether the surface is currently being ignored."""
        return bool(self.TheLDERow.TypeData.IgnoreSurface)

    @property
    def is_image(self) -> bool:
        """Whether this is the image surface."""
        return bool(self.TheLDERow.IsImage)

    @property
    def is_inf_thick(self) -> bool:
        """Whether the surface is infinitely thick."""
        return math.isinf(self.thickness)

    @property
    def is_object(self) -> bool:
        """Whether this is the object surface."""
        return bool(self.TheLDERow.IsObject)

    @property
    def is_stop(self) -> bool:
        """Whether this is the stop surface."""
        return bool(self.TheLDERow.IsStop)

    @property
    def material(self) -> MaterialParameter:
        """Material applied to the surface."""
        return self._material

    @material.setter
    def material(self, value: str):
        self._material.value = value

    @property
    def mech_sdia(self) -> MechSDIAParameter:
        """Mechanical semi-diameter of the surface."""
        return self._mech_sdia

    @mech_sdia.setter
    def mech_sdia(self, value: ConvertableToRealScalarQuantityTy):
        self._mech_sdia.value = value

    @property
    def opsys(self) -> "SeqSystem":
        """The :class:`.SeqSystem` which owns this surface."""
        return super().opsys  # pyright: ignore[reportReturnType]

    @property
    def radius(self) -> SeqRadiusOfCurvParameter:
        """Radius of curvature of the surface."""
        return self._radius

    @radius.setter
    def radius(self, value: ConvertableToRealScalarQuantityTy):
        self._radius.value = value

    @property
    def surf_type(self) -> SurfaceType:
        """The :class:`.SurfaceType` literal corresponding to this surface."""
        return self.data_type

    @property
    def tce(self) -> TCEParameter:
        """TCE value."""
        return self._tce

    @tce.setter
    def tce(self, value: ConvertableToRealScalarQuantityTy):
        self._tce.value = value

    @property
    def thickness(self) -> ThicknessParameter:
        """Thickness of the surface."""
        return self._thickness

    @thickness.setter
    def thickness(self, value: ConvertableToRealScalarQuantityTy):
        self._thickness.value = value

    @property
    def TheLDERow(self):
        """The underlying LDE row object.

        Type: ``ZOSAPI.Editors.LDE.ILDERow``
        """
        return self.TheRow

    # fmt: off
    @overload
    def _std_sag(self, x: RealFlexTy | str, y: RealFlexTy | str, return_xy: Literal[True]) -> tuple[RealQuantityMaybeArrayTy, RealQuantityMaybeArrayTy, RealQuantityMaybeArrayTy]: ... # noqa: E501
    @overload
    def _std_sag(self, x: RealFlexTy | str, y: RealFlexTy | str, return_xy: Literal[False] = False) -> RealQuantityMaybeArrayTy: ... # noqa: E501
    # fmt: on

    def _std_sag(
        self,
        x: RealFlexTy | str,
        y: RealFlexTy | str,
        return_xy: bool = False,
    ):
        opsys = self.opsys
        x = lens_quantity(x, opsys=opsys).m
        y = lens_quantity(y, opsys=opsys).m
        r2 = x**2 + y**2
        R = float(self.radius)
        k = float(self.conic)
        z = r2 / (R * (1 + np.sqrt(1 - (1 + k) * r2 / R**2)))

        if return_xy:
            return (
                cast(RealQuantityMaybeArrayTy, lens_quantity(x, opsys=opsys)),
                cast(RealQuantityMaybeArrayTy, lens_quantity(y, opsys=opsys)),
                cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys)),
            )
        return cast(RealQuantityMaybeArrayTy, lens_quantity(z, opsys=opsys))

    def _std_sag_mask(self, nx: int, ny: int) -> BooleanArrayTy:
        sd = float(self.clear_sdia)
        X, Y = np.mgrid[-sd : sd : nx * 1j, -sd : sd : ny * 1j]
        aper_mask: BooleanArrayTy | None = None
        if aperture := self.aperture:
            match aperture.aperture_type:
                case SurfaceApertureType.CircularAperture:
                    aper = aperture.infer_as(SurfaceApertureType.CircularAperture)
                    rmin = float(aper.min_radius)
                    rmax = float(aper.max_radius)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    R2 = (X - dx) ** 2 + (Y - dy) ** 2
                    aper_mask = (R2 >= rmin**2) & (R2 <= rmax**2)
                case SurfaceApertureType.CircularObscuration:
                    aper = aperture.infer_as(SurfaceApertureType.CircularObscuration)
                    rmin = float(aper.min_radius)
                    rmax = float(aper.max_radius)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    R2 = (X - dx) ** 2 + (Y - dy) ** 2
                    aper_mask = (R2 <= rmin**2) | (R2 >= rmax**2)
                case SurfaceApertureType.EllipticalAperture:
                    aper = aperture.infer_as(SurfaceApertureType.EllipticalAperture)
                    hx = float(aper.half_width_x)
                    hy = float(aper.half_width_y)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    aper_mask = (X - dx) ** 2 / hx**2 + (Y - dy) ** 2 / hy**2 <= 1
                case SurfaceApertureType.EllipticalObscuration:
                    aper = aperture.infer_as(SurfaceApertureType.EllipticalObscuration)
                    hx = float(aper.half_width_x)
                    hy = float(aper.half_width_y)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    aper_mask = (X - dx) ** 2 / hx**2 + (Y - dy) ** 2 / hy**2 >= 1
                case SurfaceApertureType.RectangularAperture:
                    aper = aperture.infer_as(SurfaceApertureType.RectangularAperture)
                    hwx = float(aper.half_width_x)
                    hwy = float(aper.half_width_y)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    aper_mask = (np.abs(X - dx) <= hwx) & (np.abs(Y - dy) <= hwy)
                case SurfaceApertureType.RectangularObscuration:
                    aper = aperture.infer_as(SurfaceApertureType.RectangularObscuration)
                    hwx = float(aper.half_width_x)
                    hwy = float(aper.half_width_y)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    aper_mask = (np.abs(X - dx) >= hwx) | (np.abs(Y - dy) >= hwy)
                case SurfaceApertureType.Spider:
                    aper = aperture.infer_as(SurfaceApertureType.Spider)
                    w_arm = float(aper.arm_width)
                    num_arms = int(aper.num_arms)
                    dx = float(aper.decenter_x)
                    dy = float(aper.decenter_y)
                    theta = np.arctan2(Y - dy, X - dx)
                    phi = np.pi / num_arms
                    aper_mask = np.abs(np.mod(theta, 2 * phi) - phi) >= np.arctan2(w_arm, 2 * np.hypot(X - dx, Y - dy))
                case SurfaceApertureType.FloatingAperture:
                    pass
                case _:
                    logger.warning(
                        "Aperture type '%s', on surface '%s', is not currently supported for sag mask generation. "
                        "Please use the Surface Sag analysis for built-in support of masking with arbitrary "
                        "apertures on surfaces.",
                        aperture.aperture_type.name,  # pyright: ignore[reportOptionalMemberAccess]
                        self.name,
                    )

        if aper_mask is not None:
            return aper_mask & ((X**2 + Y**2) <= sd**2)
        return (X**2 + Y**2) <= sd**2

    # fmt: off
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ABCD, "ABCD"]) -> "ABCDSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Atmospheric, "Atmospheric"]) -> "AtmosphericSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Standard, "Standard"]) -> "Standard": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Biconic, "Biconic"]) -> "BiconicSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"]) -> "BlackBoxSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"]) -> "CoordinateBreak": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.CubicSpline, "CubicSpline"]) -> "CubicSpline": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"]) -> "ExtendedCubicSpline": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"]) -> "EvenAsphere": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.AlternateEven, "AlternateEvenAsphere"]) -> "AlternateEvenAsphere": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"]) -> "ExtendedEvenAsphere": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.OddAsphere, "OddAsphere"]) -> "OddAsphere": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.AlternateOdd, "AlternateOddAsphere"]) -> "AlternateOddAsphere": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"]) -> "ExtendedOddAsphere": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Fresnel, "Fresnel"]) -> "FresnelSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"]) -> "ExtendedFresnelSurface": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"]) -> "CylinderFresnelSurface": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"]) -> "QTypeAsphere": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"]) -> "ZernikeStandardSag": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.GridSag, "GridSag"]) -> "GridSagSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"]) -> "DiffractionGratingSurface": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Irregular, "Irregular"]) -> "IrregularSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Paraxial, "Paraxial"]) -> "ParaxialSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"]) -> "ParaxialXYSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"]) -> "JonesMatrixSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"]) -> "MuellerMatrixSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Polynomial, "Polynomial"]) -> "PolynomialSurface": ...
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"]) -> "ExtendedPolynomialSurface": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"]) -> "GeneralizedFresnelSurface": ... # noqa: E501
    @overload
    def infer_as(self, surf_type: Literal[SurfaceType.Tilted, "Tilted"]) -> "TiltedSurface": ...
    @overload
    def infer_as(self, surf_type: "_Ty_ProxySurfaceTypes") -> "ProxySurface": ...
    # fmt: on

    def infer_as(self, surf_type: SurfaceType | str):  # pyright: ignore[reportInconsistentOverload]
        """Infer this surface as a more specific surface type, if possible.

        This does not change the underlying surface type or class of this surface object, it only returns the
        surface itself with no modifications or any other operations. It primarily exists as a convenience method
        for type hinting purposes. For example, if you have a surface object that you know is actually a
        :class:`.EvenAsphere` but is currently typed as a :class:`.Surface`, you can call
        ``surf.infer_as(zmx.SurfaceType.EvenAspheric)`` to get an object of type :class:`.EvenAsphere` which
        has the appropriate type hints for aspheric-specific parameters and methods.

        Parameters
        ----------
        surf_type : :class:`.SurfaceType` | str
            The surface type to infer as.

        Returns
        -------
        surface : :class:`.Surface`
            This surface object (``self``), but with type hints corresponding to the inferred surface type.
        """
        return self

    # fmt: off
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ABCD, "ABCD"]) -> "ABCDSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Atmospheric, "Atmospheric"]) -> "AtmosphericSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Standard, "Standard"]) -> "Standard": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Biconic, "Biconic"]) -> "BiconicSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"]) -> "BlackBoxSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"]) -> "CoordinateBreak": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.CubicSpline, "CubicSpline"]) -> "CubicSpline": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"]) -> "ExtendedCubicSpline": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"]) -> "EvenAsphere": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.AlternateEven, "AlternateEvenAsphere"]) -> "AlternateEvenAsphere": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"]) -> "ExtendedEvenAsphere": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.OddAsphere, "OddAsphere"]) -> "OddAsphere": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.AlternateOdd, "AlternateOddAsphere"]) -> "AlternateOddAsphere": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"]) -> "ExtendedOddAsphere": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Fresnel, "Fresnel"]) -> "FresnelSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"]) -> "ExtendedFresnelSurface": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"]) -> "CylinderFresnelSurface": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"]) -> "QTypeAsphere": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"]) -> "ZernikeStandardSag": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.GridSag, "GridSag"]) -> "GridSagSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"]) -> "DiffractionGratingSurface": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Irregular, "Irregular"]) -> "IrregularSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Paraxial, "Paraxial"]) -> "ParaxialSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"]) -> "ParaxialXYSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"]) -> "JonesMatrixSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"]) -> "MuellerMatrixSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Polynomial, "Polynomial"]) -> "PolynomialSurface": ...
    @overload
    def change_type(self, new_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"]) -> "ExtendedPolynomialSurface": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"]) -> "GeneralizedFresnelSurface": ... # noqa: E501
    @overload
    def change_type(self, new_type: Literal[SurfaceType.Tilted, "Tilted"]) -> "TiltedSurface": ...
    @overload
    def change_type(self, new_type: "_Ty_ProxySurfaceTypes") -> "ProxySurface": ...
    @overload
    def change_type(self, new_type: SurfaceType | str) -> "Surface": ...
    # fmt: on

    def change_type(self, new_type: SurfaceType | str):  # pyright: ignore[reportInconsistentOverload]
        """Change the surface type of this surface.

        .. note::

            This dynamically changes the class of the instance to the type corresponding
            to the new surface type. For example, if ``surf`` is a :class:`.Standard` instance,
            and you call ``surf.change_type(zmx.SurfaceType.EvenAspheric)`` then ``surf``
            becomes a :class:`.EvenAsphere` instance on completion of the call.

        Parameters
        ----------
        new_type : :class:`.SurfaceType` | str
            The surface type to change to.

        Returns
        -------
        surface : :class:`.Surface`
            This surface object, with the type changed to the new surface type.

        Raises
        ------
        RuntimeError
            If the underlying LDE row fails to change to the new surface type for any reason.

        See Also
        --------
        :meth:`.Surface.temp_change_type`
             For changing the surface type temporarily within a context managed block.
        """
        from ._mapper import get_surface_class

        if isinstance(new_type, str):
            new_type = SurfaceType[new_type]

        old_type = self.surf_type
        if old_type == new_type:
            warnings.warn(f"Surface {self.name} is already of type {new_type.name}")
        else:
            Row = self.TheLDERow
            if Row.ChangeType(Row.GetSurfaceTypeSettings(type(Row.Type)(new_type.value))):
                old_param_names = set(self._param_metadata.keys())
                self.__class__ = get_surface_class(new_type)  # pyright: ignore[reportAttributeAccessIssue]
                self._init_params(old_param_names=old_param_names)
                logdetail(logger, "Changed type of surface '%s' from %s -> %s", self.name, old_type.name, new_type.name)
                self._on_type_change()
            else:
                raise RuntimeError(f"Failed to change surface '{self.name}' to type {new_type.name}!")

        return self

    # fmt: off
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ABCD, "ABCD"]) -> Generator["ABCDSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Atmospheric, "Atmospheric"]) -> Generator["AtmosphericSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Standard, "Standard"]) -> Generator["Standard", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Biconic, "Biconic"]) -> Generator["BiconicSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.BlackBoxLens, "BlackBoxLens"]) -> Generator["BlackBoxSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.CoordinateBreak, "CoordinateBreak"]) -> Generator["CoordinateBreak", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.CubicSpline, "CubicSpline"]) -> Generator["CubicSpline", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ExtendedCubicSpline, "ExtendedCubicSpline"]) -> Generator["ExtendedCubicSpline", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.EvenAspheric, "EvenAspheric"]) -> Generator["EvenAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.AlternateEven, "AlternateEvenAsphere"]) -> Generator["AlternateEvenAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ExtendedAsphere, "ExtendedAsphere"]) -> Generator["ExtendedEvenAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.OddAsphere, "OddAsphere"]) -> Generator["OddAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.AlternateOdd, "AlternateOddAsphere"]) -> Generator["AlternateOddAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ExtendedOddAsphere, "ExtendedOddAsphere"]) -> Generator["ExtendedOddAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Fresnel, "Fresnel"]) -> Generator["FresnelSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ExtendedFresnel, "ExtendedFresnel"]) -> Generator["ExtendedFresnelSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.CylinderFresnel, "CylinderFresnel", "CylinderFrensel"]) -> Generator["CylinderFresnelSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.QTypeAsphere, "QTypeAsphere"]) -> Generator["QTypeAsphere", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ZernikeStandardSag, "ZernikeStandardSag"]) -> Generator["ZernikeStandardSag", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.GridSag, "GridSag"]) -> Generator["GridSagSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.DiffractionGrating, "DiffractionGrating"]) -> Generator["DiffractionGratingSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Irregular, "Irregular"]) -> Generator["IrregularSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Paraxial, "Paraxial"]) -> Generator["ParaxialSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ParaxialXY, "ParaxialXY"]) -> Generator["ParaxialXYSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.JonesMatrix, "JonesMatrix"]) -> Generator["JonesMatrixSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.MuellerMatrix, "MuellerMatrix"]) -> Generator["MuellerMatrixSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Polynomial, "Polynomial"]) -> Generator["PolynomialSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.ExtendedPolynomial, "ExtendedPolynomial"]) -> Generator["ExtendedPolynomialSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.GeneralizedFresnel, "GeneralizedFresnel"]) -> Generator["GeneralizedFresnelSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal[SurfaceType.Tilted, "Tilted"]) -> Generator["TiltedSurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: Literal["_Ty_ProxySurfaceTypes"]) -> Generator["ProxySurface", None, None]: ... # noqa: E501
    @overload
    @contextmanager
    def temp_change_type(self, new_type: SurfaceType | str) -> Generator["Surface", None, None]: ... # noqa: E501
    # fmt: on

    @contextmanager
    def temp_change_type(self, new_type: SurfaceType | str):
        """Temporarily change the surface type of this surface within a context manager.

        Parameters
        ----------
        new_type : :class:`.SurfaceType` | str
            The surface type to temporarily change to.

        Yields
        ------
        surface : :class:`.Surface`
            This surface object, with the type temporarily changed to the new surface type.

        See Also
        --------
        :meth:`.Surface.change_type`
             For changing the surface type.
        """
        orig_type = self.surf_type
        orig_data = self.getdata()
        try:
            yield self.change_type(new_type)
        finally:
            self.change_type(orig_type)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning)
                self.setdata(orig_data)

    # fmt: off
    @overload
    def change_aperture_type(self, new_type: None) -> None: ...
    @overload
    def change_aperture_type(self, new_type: Literal[SurfaceApertureType.FloatingAperture, "FloatingAperture"]) -> FloatingApertureSettings: ... # noqa: E501
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.CircularAperture, "CircularAperture"],
        *,
        min_radius: ConvertableToRealScalarQuantityTy | None=..., max_radius: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> CircularApertureSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.CircularObscuration, "CircularObscuration"],
        *,
        min_radius: ConvertableToRealScalarQuantityTy | None=..., max_radius: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> CircularObscurationSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.EllipticalAperture, "EllipticalAperture"],
        *,
        half_width_x: ConvertableToRealScalarQuantityTy | None=..., half_width_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> EllipticalApertureSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.EllipticalObscuration, "EllipticalObscuration"],
        *,
        half_width_x: ConvertableToRealScalarQuantityTy | None=..., half_width_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> EllipticalObscurationSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.RectangularAperture, "RectangularAperture"],
        *,
        half_width_x: ConvertableToRealScalarQuantityTy | None=..., half_width_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> RectangularApertureSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.RectangularObscuration, "RectangularObscuration"],
        *,
        half_width_x: ConvertableToRealScalarQuantityTy | None=..., half_width_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> RectangularObscurationSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.Spider, "Spider"],
        *,
        arm_width: ConvertableToRealScalarQuantityTy | None=..., num_arms: int | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> SpiderApertureSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.UserAperture, "UserAperture"],
        *,
        filename: str | None=..., scale_factor: RealValueOrQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> UserDefinedApertureSettings: ...
    @overload # noqa: E301
    def change_aperture_type(
        self, new_type: Literal[SurfaceApertureType.UserObscuration, "UserObscuration"],
        *,
        filename: str | None=..., scale_factor: RealValueOrQuantityTy | None=..., # noqa: E501
        decenter_x: ConvertableToRealScalarQuantityTy | None=..., decenter_y: ConvertableToRealScalarQuantityTy | None=..., # noqa: E501
    ) -> UserDefinedObscurationSettings: ...
    # fmt: on

    def change_aperture_type(self, new_type: SurfaceApertureType | _Ty_SurfaceApertureType | None, **kwargs):
        """Change the aperture type on this surface.

        Parameters
        ----------
        new_type : :class:`.SurfaceApertureType` | str | None
            The new aperture type to apply to this surface. If ``None`` or ``"None"``, any existing aperture on the
            surface is removed.

        kwargs : Keyword Arguments
            Additional keyword arguments to set on the aperture settings after changing the aperture type. The
            available keyword arguments depend on the aperture type being applied. For example, if applying a
            circular aperture type, the available keyword arguments are ``min_radius``, ``max_radius``,
            ``decenter_x``, and ``decenter_y``. If a provided keyword argument is not applicable to the aperture type
            being applied, it is ignored with a warning.

        Returns
        -------
        aperture_settings : :class:`.BaseApertureSettings` | None
            The aperture settings object for this surface after changing the aperture type, or ``None`` if no aperture
            is present on the surface.

        Raises
        ------
        RuntimeError
            If the aperture type fails to change for any reason, or if the aperture type cannot be changed due to an
            existing aperture pickup dependency. In the latter case, clear the aperture pickup first, via
            ``surf.aperture_pickup_from = None``, before changing the aperture type.
        """
        if isinstance(new_type, str):
            if new_type.casefold() == "none":
                new_type = None
            else:
                new_type = SurfaceApertureType[new_type]

        if pickup_surf := self.aperture_pickup_from:
            raise RuntimeError(
                f"Cannot change aperture type on surface '{self.name}' because it is currently picking up its "
                f"aperture from surface: {pickup_surf.description}. Clear the aperture pickup first, via "
                "`surf.aperture_pickup_from = None`, before changing the aperture type."
            )

        prev_aper_type = self.aperture_type
        if prev_aper_type == new_type:
            msg = f"Surface '{self.name}' already has aperture type {new_type}, "
            if kwargs:
                msg += "but the aperture settings will still be updated with the provided keyword arguments."
            else:
                msg += "and no new settings were provided, so doing nothing."
            warnings.warn(msg)
        else:
            ApertureSettings = self.TheLDERow.ApertureData.CreateApertureTypeSettings(
                get_zosapi_symbol("Editors.LDE.SurfaceApertureTypes")(new_type.value if new_type is not None else 0)
            )
            if self.TheLDERow.ApertureData.ChangeApertureTypeSettings(ApertureSettings):
                logdetail(
                    logger,
                    "Changed aperture type of surface '%s' from %s -> %s",
                    self.name,
                    prev_aper_type.name if prev_aper_type is not None else "None",
                    new_type.name if new_type is not None else "None",
                )
                self._refresh_aperture()
            else:
                raise RuntimeError(f"Failed to change aperture type of surface '{self.name}' to {new_type}!")

        for key, value in kwargs.items():
            if hasattr(self.aperture, key):
                setattr(self.aperture, key, value)
            else:
                warnings.warn(f"Aperture type {new_type} does not have a '{key}' setting, ignoring this argument.")

        if isinstance(self.aperture, (UserDefinedApertureSettings, UserDefinedObscurationSettings)):
            logdetail(
                logger,
                "Available UDA file names for '%s': %s",
                self.name,
                ", ".join(quoted(name) for name in self.aperture.get_available_filenames()),
            )

        return self.aperture

    def enable(self):
        """Enable this surface."""
        if not self.TheLDERow.TypeData.IgnoreSurface:
            warnings.warn(f"Surface {self.name} is already enabled")
        else:
            self.TheLDERow.TypeData.IgnoreSurface = False

    def flatten(self):
        """Flatten the surface, setting the :attr:`.Surface.radius` to infinite."""
        for param in self.iter_params():
            if isinstance(param, SeqRadiusOfCurvParameter):
                param.value = math.inf

    def ignore(self):
        """Ignore this surface."""
        if self.TheLDERow.TypeData.IgnoreSurface:
            warnings.warn(f"Surface {self.name} is already being ignored")
        else:
            self.TheLDERow.TypeData.IgnoreSurface = True

    def get_available_import_files(self, directory: Path | None = None) -> Generator[Path, None, None]:
        """Get the available filenames for import for this surface, if any.

        Parameters
        ----------
        directory : pathlib.Path | None
            An optional directory to filter the available import files by. If provided, only available
            import files within this directory are yielded. If ``None``, then the default import
            file directory for this surface type is used.

        Yields
        ------
        filename : pathlib.Path
            The path to an available import file for this surface. The specific files available depend
            on the surface type.
        """
        ImportData = self.TheLDERow.ImportData
        if directory is None:
            directory = Path(str(ImportData.DefaultImportDirectory))

        if not directory.is_dir():
            raise ValueError(f"Provided directory '{directory}' does not exist or is not a directory!")

        for file in ImportData.GetImportFiles(str(directory)):
            yield Path(file)

    def import_data_file(self, filename: Path | str):
        """Import surface data from a file.

        The specific file formats supported depend on the surface type. Use
        :meth:`.Surface.get_available_import_files` to query the available import files for this surface.

        Parameters
        ----------
        filename : pathlib.Path | str
            The path to the file to import. If a string is provided that does not contain any path components, it
            is treated as a filename within the :attr:`.Surface.default_import_directory`.

        Raises
        ------
        ValueError
            If the provided filename does not exist or is not a file, or if the provided file is not in the list of
            available import files for this surface.
        """
        ImportData = self.TheLDERow.ImportData
        filename = Path(filename)
        if not has_path(filename):
            filename = Path(str(ImportData.DefaultImportDirectory)) / filename

        if not filename.is_file():
            raise ValueError(f"Provided filename '{filename}' does not exist or is not a file!")

        available_files = list(self.get_available_import_files(filename.parent))
        if filename not in available_files:
            raise ValueError(
                f"Provided filename '{filename}' is not in the list of available import files for this surface! "
                f"Available files are: {', '.join(quoted(str(file)) for file in available_files)}"
            )

        if bool(ImportData.ImportDataFile(str(filename))):
            logdetail(logger, "Successfully imported data from file '%s' to surface '%s'", filename, self.name)
        else:
            raise RuntimeError(f"Failed to import data from file '{filename}' to surface '{self.name}'!")

    def copy_import_data_from(self, other: Union["Surface", int, str]):
        """Copy import data settings from another surface.

        Parameters
        ----------
        other : :class:`.Surface` | str | int
            The surface to copy the import data settings from.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys[4]``)
                - a string representing the surface name (for example, "custom surf name")
                - an integer surface number (0-based indexing)

        Raises
        ------
        KeyError
            If a surface with the specified index or name does not exist in the system.
        RuntimeError
            If copying the import data settings fails for any reason.
        """
        if isinstance(other, (int, str)):
            other = self.opsys[other]

        if bool(self.TheLDERow.ImportData.CopyImportDataFrom(other.TheLDERow.ImportData)):
            logdetail(
                logger,
                "Successfully copied import data settings from surface '%s' to surface '%s'",
                other.name,
                self.name,
            )
        else:
            raise RuntimeError(
                f"Failed to copy import data settings from surface '{other.name}' to surface '{self.name}'!"
            )

    def auto_set_composite_off_axis_transforms(self):
        """Automatically set the composite surface off-axis tilt and decenter."""
        if not self.is_composite:
            warnings.warn(f"Surface '{self.name}' is not a composite surface!")
            return

        self.TheLDERow.CompositeData.SetOffAxisTiltAndDecenter()
        logdetail(
            logger,
            "Automatically set composite off-axis transforms for surface '%s'",
            self.name,
        )

    def make_composite(self, set_transforms: bool = True):
        """Set the surface to be a composite surface.

        Parameters
        ----------
        set_transforms : bool
            Whether to automatically set the composite off-axis transforms via
            :meth:`.Surface.auto_set_composite_off_axis_transforms` after setting
            the surface to be a composite.

            Default: True
        """
        self.is_composite = True
        if set_transforms:
            self.auto_set_composite_off_axis_transforms()

    def make_mirror(self):
        """Set the surface material to mirror."""
        self.material = "MIRROR"

    def remove_aperture(self):
        """Remove the aperture on the surface."""
        if self.aperture_pickup_from is not None:
            self.aperture_pickup_from = None
        self.change_aperture_type(None)

    def remove_coating(self):
        """Remove the coating applied to the surface."""
        self.coating.clear()

    def remove_material(self):
        """Remove the material applied to the surface."""
        self.material.clear()

    def remove_stop(self):
        """Remove stop attribute from the surface."""
        if not self.is_stop:
            warnings.warn("This surface is not the stop surface, doing nothing.")
        else:
            self.TheLDERow.IsStop = False

    @auto_process_plotter()
    def plot_sag(
        self,
        plotter: Optional["Plotter"] = None,
        nx: int = 257,
        ny: int = 257,
        offset: ConvertableToRealScalarQuantityTy = 0.0,
        title: str | bool = True,
        cmap: Optional[Union[str, "Colormap"]] = None,
        show_edges: bool = False,
        show_scalar_bar: bool = True,
        lighting: bool = True,
        off_screen: bool | None = None,
        show: bool = True,
        jupyter_backend: Optional["JupyterBackendOptions"] = None,
        **kwargs,
    ) -> "Plotter":
        """Plot the sag profile of the surface using PyVista.

        Parameters
        ----------
        plotter : :class:`pyvista.Plotter` | None
            An existing PyVista plotter to add the mesh to. If ``None``, a new plotter
            is created.

            Default: None

        nx, ny : int
            Resolution of the sag map grid in x and y directions, respectively.

            Default: (257, 257)

        offset : :class:`pint.Quantity` | float | int | str
            An offset to apply to the sag values, as a quantity in lens units or a value that can be converted to
            such a quantity.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system which owns this surface.

            Default: 0.0

        title : str | bool
            A custom Axes title string, or flag indicating whether to use default title.

            Default: True, such that the default title is used.

        cmap : str | :class:`matplotlib.colors.Colormap` | None
            Name of a colormap, or a colormap object itself.

            Default: None, such that the default in ``matplotlib.rcParams["image.cmap"]`` is used.

        show_edges : bool
            Whether to show the mesh edges.

            Default: False

        show_scalar_bar : bool
            Whether to display the scalar bar (colorbar).

            Default: True

        lighting : bool
            Whether to enable lighting on the surface.

            Default: True

        off_screen : bool | None
            Whether to create the plotter in off-screen mode. If ``None``, uses PyVista's
            global off-screen setting (for example, set via the ``PYVISTA_OFF_SCREEN``
            environment variable).

            Default: None

        show : bool
            Whether to display the plotter window. Set to ``False`` if you want to
            further customise the plotter before displaying.

            Default: True

        kwargs : Keyword Arguments
            Additional keyword arguments passed to :meth:`pyvista.Plotter.add_mesh`.

        Returns
        -------
        plotter : :class:`pyvista.Plotter`
            The PyVista plotter object.
        """
        import pyvista as pv

        if plotter is None:
            plotter = pv.Plotter(off_screen=off_screen)

        X, Y, Z = self.sag_map(nx, ny, return_xy_grid=True)
        if offset != 0.0:
            Z += lens_quantity(offset, opsys=self.opsys)

        plotter = auto_plot_pv_mesh_data(
            {
                "z": Z.m,
                "mesh": (X.m, Y.m),
                "zlabel": f"Sag [{Z.u}]",
            },
            plotter,
            cmap=cmap,
            show_edges=show_edges,
            show_scalar_bar=show_scalar_bar,
            lighting=lighting,
            **kwargs,
        )
        plotter.show_grid(
            xtitle=f"X [{X.u}]",
            ytitle=f"Y [{Y.u}]",
            ztitle=f"Sag [{Z.u}]",
        )  # pyright: ignore[reportCallIssue]

        if title == True:
            title = f"Sag Profile of Surface '{self.name}' ({self.data_type.name})"
        if title:
            plotter.add_title(title, font_size=10)

        return plotter

    def sag(self, x: RealFlexTy | str, y: RealFlexTy | str) -> RealQuantityMaybeArrayTy:
        """Sag of the surface, as measured from the vertex along the local z-axis.

        Parameters
        ----------
        x : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            X coordinate(s) to compute sag at.

        y : :class:`pint.Quantity` | float | :class:`numpy.ndarray`
            Y coordinate(s) to compute sag at.

        Returns
        -------
        z : :class:`pint.Quantity`
            The sag value(s) as a quantity in lens units.
        """
        opsys = self.opsys

        def _compute_sag(x_, y_):
            _, z, _ = opsys.LDE.GetSag(self.number, x_, y_)
            return z

        compute_sag = np.vectorize(_compute_sag)

        x_ = lens_quantity(x, opsys=opsys).m
        y_ = lens_quantity(y, opsys=opsys).m

        return lens_quantity(compute_sag(x_, y_), opsys=opsys)

    @overload
    def sag_map(
        self, nx: int, ny: int, return_xy_grid: Literal[True]
    ) -> tuple[DoubleArrayQuantityTy, DoubleArrayQuantityTy, DoubleArrayQuantityTy]: ...

    @overload
    def sag_map(self, nx: int, ny: int, return_xy_grid: Literal[False] = False) -> DoubleArrayQuantityTy: ...

    def sag_map(self, nx: int, ny: int, return_xy_grid: bool = False):
        """Sag profile of the surface, across its full extent as defined by :attr:`.Surface.clear_sdia`.

        Parameters
        ----------
        nx : int
            Resolution of grid in x-direction.

        ny : int
            Resolution of grid in y-direction.

        return_xy_grid : bool
            Whether to return the X and Y coordinate grids along with the sag values. If ``True``,
            the method returns a tuple ``(X, Y, Z)``; otherwise, it returns only ``Z``.

        Returns
        -------
        Z : pint.Quantity
            A quantity with a :class:`numpy.ndarray` magnitude of shape ``(nx, ny)``, in lens units.
        """
        if nx <= 0 or ny <= 0:
            raise ValueError("nx, ny arguments must be positive integers")
        sd = float(self.clear_sdia)
        X, Y = np.mgrid[-sd : sd : nx * 1j, -sd : sd : ny * 1j]
        Z = cast(DoubleArrayQuantityTy, self.sag(X, Y))

        mask = self.sag_mask(nx, ny)
        if mask is not None:
            Z.m[~mask] = np.nan

        if return_xy_grid:
            opsys = self.opsys
            X = lens_quantity(X, opsys=opsys)
            Y = lens_quantity(Y, opsys=opsys)
            return X, Y, Z
        return Z

    def sag_mask(self, nx: int, ny: int) -> BooleanArrayTy | None:
        """Boolean mask indicating valid sag points on the surface across its full extent.

        If the surface class does not define a mask, then ``None`` is returned.

        Parameters
        ----------
        nx : int
            Resolution of grid in x-direction.

        ny : int
            Resolution of grid in y-direction.

        Returns
        -------
        mask : :class:`numpy.ndarray` | None
            A boolean array of shape ``(nx, ny)`` indicating valid sag points on the grid, or
            ``None`` if no mask is defined for this surface type.
        """
        return None

    def set_as_stop(self):
        """Set this surface to be the stop surface."""
        if self.is_stop:
            warnings.warn("This surface is already the stop surface.")
        else:
            if not self.TheLDERow.TypeData.CanBeStop:
                raise RuntimeError(f"Surface '{self.name}' cannot be the stop surface!")

            self.TheLDERow.IsStop = True
            if self.is_stop:
                logdetail(logger, "Set surface '%s' as the stop surface.", self.name)
                self.opsys._auto_check_status("StructuralChanges")
            else:
                raise RuntimeError(f"Failed to set surface '{self.name}' as the stop surface!")


@dataclass(init=False, frozen=True)
class ProxySurfaceData(SurfaceData):
    """Data associated with a not-yet-implemented surface class."""

    data_type: SurfaceType
    """The type of the surface."""
    proxy_data: dict[str, Any] = field(default_factory=dict)
    """Dictionary of data specific to this surface type."""

    def __init__(self, data_type: SurfaceType, proxy_data: dict[str, Any], **kwargs):
        """Initialize the proxy surface data.

        Parameters
        ----------
        data_type : :class:`.SurfaceType`
            The type of the surface.

        proxy_data : dict[str, Any]
            Dictionary of data specific to this surface type.

        **kwargs
            Additional keyword arguments passed to the base class initializer.
        """
        super().__init__(**kwargs)
        object.__setattr__(self, "data_type", data_type)
        object.__setattr__(self, "proxy_data", proxy_data)


class ProxySurface(Surface[ProxySurfaceData]):
    """A proxy surface class for surfaces that are not yet implemented.

    This allows for the creation of surface objects for all surface types, even if a specific surface class has not
    yet been implemented for a given surface type. The proxy surface has limited functionality, but can be
    used for basic operations such as changing surface types and accessing common properties.
    """

    data_class_type = ProxySurfaceData

    def __getattr__(self, name: str):
        """Redirect attribute access to the underlying data."""
        if name == "TheData":
            return super().__getattribute__(name)
        TheData = self.TheData
        if hasattr(TheData, name):
            return getattr(TheData, name)
        raise AttributeError(f"'{self.__class__.__name__}' object data has no attribute '{name}'")

    def __setattr__(self, key, value):
        """Redirect attribute access to the underlying data."""
        if not key.startswith("_") and hasattr(self.TheData, key):
            setattr(self.TheData, key, value_magnitude(value))
            logdetail(logger, "Set attribute '%s' on data of proxy surface '%s' to: %s", key, self.name, value)
        else:
            return super().__setattr__(key, value)

    def _skip_setdata_member(self, name: str) -> bool:
        return super()._skip_setdata_member(name) or name == "data_type"

    @property
    def proxy_data(self) -> dict[str, Any]:
        """Dictionary of proxy data specific to this surface type."""
        exclude = ("Type", "Row", "IsValid", "Id")
        TheData = self.TheData
        return {
            key: getattr(TheData, key)
            for key in dir(TheData)
            if key[0].isupper() and "Cell" not in key and not callable(getattr(TheData, key)) and key not in exclude
        }

    @proxy_data.setter
    def proxy_data(self, new_proxy_data: dict[str, Any]):
        TheData = self.TheData
        for key, value in new_proxy_data.items():
            if hasattr(TheData, key):
                setattr(TheData, key, value_magnitude(value))
                logdetail(logger, "Set proxy data attribute '%s' on surface '%s' to: %s", key, self.name, value)
            else:
                warnings.warn(
                    f"Proxy data for surface type {self.data_type} has no attribute '{key}', ignoring this item."
                )
