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

"""Export CAD tool related classes."""

from contextlib import contextmanager
import logging
import math
from pathlib import Path
from typing import Generator, Iterable, Literal, cast

from .. import Quantity
from .._setting_info import _convert_lensquantity, _SettingInfo, _validate_lensquantity
from ..enums.tools import ToolType
from ..nsc_objects import NscObject
from ..results.outputs.tools.export_to_cad import ExportToCADExecMetadata, ExportToCADOutput
from ..surfaces import Surface
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.refs import get_owning_opsys
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_CAD_FILE_TYPE = Literal["step", "iges", "sat", "stl"]
_TY_RAY_PATTERN = Literal[
    "xy-fan",
    "x-fan",
    "y-fan",
    "ring",
    "list",
    "random",
    "grid",
    "solid-ring",
    "solid-beam",
]
_TY_CONFIGURATION_MODE = Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"]
_TY_ANGULAR_TOLERANCE = Literal["low", "medium", "high", "presentation"]
_TY_COMP = Surface | NscObject | str | int | Literal["auto"]


def _file_type_to_ext(file_type: str) -> str:
    match file_type.strip().upper():
        case "STEP":
            return ".step"
        case "IGES":
            return ".igs"
        case "SAT":
            return ".sat"
        case "STL":
            return ".stl"
        case _:
            return ".step"


def _validate_output_file(value, opsys, sview: SettingsView):
    file_type = getattr(sview, "file_type", "step")
    ext = _file_type_to_ext(str(file_type))

    if isinstance(value, str) and value.strip().casefold() == "default":
        value = opsys.filepath.with_suffix(ext)

    filepath = Path(value).resolve()
    if not filepath.suffix:
        filepath = filepath.with_suffix(ext)

    return filepath


def _convert_output_file(value, *_):
    return Path(value).resolve()


def _validate_file_type(value, *_):
    if isinstance(value, str):
        match value.strip().casefold():
            case "step":
                return "STEP"
            case "iges":
                return "IGES"
            case "sat":
                return "SAT"
            case "stl":
                return "STL"

        value = value.strip().upper()
        if value in {"STEP", "IGES", "SAT", "STL"}:
            return value

    raise ValueError("Expected file_type to be one of: step, iges, sat, stl")


def _convert_file_type(value, *_):
    return str(value).lower()


def _validate_ray_pattern(value, *_):
    if isinstance(value, str):
        match value.strip().casefold():
            case "xy-fan":
                return "XYFan"
            case "x-fan":
                return "XFan"
            case "y-fan":
                return "YFan"
            case "ring":
                return "Ring"
            case "list":
                return "List"
            case "random":
                return "Random"
            case "grid":
                return "Grid"
            case "solid-ring":
                return "SolidRing"
            case "solid-beam":
                return "SolidBeam"

        value = value.strip()
        if value in {"XYFan", "XFan", "YFan", "Ring", "List", "Random", "Grid", "SolidRing", "SolidBeam"}:
            return value

    raise ValueError(
        "Expected ray_pattern to be one of: xy-fan, x-fan, y-fan, ring, list, random, grid, solid-ring, solid-beam"
    )


def _convert_ray_pattern(value, *_):
    match str(value):
        case "XYFan":
            return "xy-fan"
        case "XFan":
            return "x-fan"
        case "YFan":
            return "y-fan"
        case "Ring":
            return "ring"
        case "List":
            return "list"
        case "Random":
            return "random"
        case "Grid":
            return "grid"
        case "SolidRing":
            return "solid-ring"
        case "SolidBeam":
            return "solid-beam"
        case _:
            return str(value)


def _validate_layer(value, *_):
    value = int(value)
    if value < 0 or value > 20:
        raise ValueError("Layer index must be in the range [0, 20].")
    return value


def _validate_positive_int(value, *_):
    value = int(value)
    if value < 1:
        raise ValueError("Expected a positive integer value.")
    return value


def _validate_nonnegative_int(value, *_):
    value = int(value)
    if value < 0:
        raise ValueError("Expected a non-negative integer value.")
    return value


def _validate_component(value, opsys, *, is_first: bool):
    if isinstance(value, str) and value.strip().casefold() == "auto":
        if opsys.is_seq:
            return 0 if is_first else opsys.image_surface.number
        return 1 if is_first else opsys.num_objects

    if opsys.is_seq:
        if isinstance(value, str) and not value.strip().lstrip("+-").isdigit():
            value = opsys[value]

        if isinstance(value, Surface):
            if get_owning_opsys(value) is not opsys:
                raise ValueError("The given surface belongs to a different optical system.")
            value = value.number

        ivalue = int(value)
        min_val = 0 if is_first else 1
        if ivalue < min_val:
            part = "first" if is_first else "last"
            raise ValueError(f"{part}_comp for sequential systems must be >= {min_val}.")
        return ivalue
    else:
        if isinstance(value, str) and not value.strip().lstrip("+-").isdigit():
            value = opsys[value]

        if isinstance(value, NscObject):
            if get_owning_opsys(value) is not opsys:
                raise ValueError("The given NSC object belongs to a different optical system.")
            value = value.number

        ivalue = int(value)
        if ivalue < 1:
            part = "first" if is_first else "last"
            raise ValueError(f"{part}_comp for non-sequential systems must be >= 1.")

    return ivalue


def _validate_first_comp(value, opsys, *_):
    return _validate_component(value, opsys, is_first=True)


def _validate_last_comp(value, opsys, *_):
    return _validate_component(value, opsys, is_first=False)


def _callback_first_comp(value, sview):
    if sview.owner.opsys.is_seq:
        sview.owner.TheTool.FirstSurface = int(value)
    else:
        sview.owner.TheTool.FirstObject = int(value)
    return False


def _callback_last_comp(value, sview):
    if sview.owner.opsys.is_seq:
        sview.owner.TheTool.LastSurface = int(value)
    else:
        sview.owner.TheTool.LastObject = int(value)
    return False


def _convert_first_comp(value, opsys, sview):
    if opsys.is_seq:
        return opsys[int(value)]
    return opsys[int(sview.owner.TheTool.FirstObject)]


def _convert_last_comp(value, opsys, sview):
    if opsys.is_seq:
        return opsys[int(value)]
    return opsys[int(sview.owner.TheTool.LastObject)]


def _validate_spline_segments(value, *_):
    if isinstance(value, str):
        value = value.strip()
        if value.lstrip("+-").isdigit():
            value = int(value)
        elif value.upper().startswith("N_"):
            tail = value[2:]
            if tail.isdigit() and int(tail) > 0:
                return f"N_{int(tail):03d}"
            raise ValueError("Invalid spline_segments enum name.")
        else:
            raise ValueError("Expected spline_segments to be a positive int or enum-like value N_XXX.")

    if isinstance(value, int):
        if value <= 0:
            raise ValueError("spline_segments must be > 0.")
        return f"N_{value:03d}"

    raise ValueError("Expected spline_segments to be a positive int or enum-like value N_XXX.")


def _convert_spline_segments(value, *_):
    value = str(value)
    if value.startswith("N_") and value[2:].isdigit():
        return int(value[2:])
    return value


def _validate_tolerance(value, opsys, *_):
    if isinstance(value, str):
        sval = value.strip()
        if sval in {"N_TenEMinus4", "N_TenEMinus5", "N_TenEMinus6", "N_TenEMinus7"}:
            return sval
        try:
            value = float(_validate_lensquantity(sval, opsys))
        except ValueError as ex:
            raise ValueError("Expected tolerance as float (e.g. 1e-4) or enum name N_TenEMinusX.") from ex

    try:
        fval = float(_validate_lensquantity(value, opsys))
    except (TypeError, ValueError) as ex:
        raise ValueError("Expected tolerance as float (e.g. 1e-4) or enum name N_TenEMinusX.") from ex

    if fval <= 0:
        raise ValueError("tolerance must be greater than zero.")

    exp = int(round(-math.log10(fval)))
    if exp in (4, 5, 6, 7) and math.isclose(fval, 10 ** (-exp), rel_tol=0.0, abs_tol=1e-15):
        return f"N_TenEMinus{exp}"

    raise ValueError("tolerance must be one of: 1e-4, 1e-5, 1e-6, 1e-7.")


def _convert_tolerance(value, opsys, *_):
    sval = str(value)
    if sval.startswith("N_TenEMinus"):
        exp = int(sval.replace("N_TenEMinus", ""))
        return _convert_lensquantity(10.0 ** (-exp), opsys)
    return _convert_lensquantity(float(value), opsys)


def _validate_file_version(value, *_):
    if value is None:
        return None

    if isinstance(value, str) and value.strip().casefold() in {"unchanged", "current", "auto"}:
        return None

    return str(value)


def _callback_file_version(value, *_):
    return value is not None


def _validate_angular_tolerance(value, *_):
    if isinstance(value, str):
        match value.strip().casefold():
            case "low":
                return "Low"
            case "medium":
                return "Medium"
            case "high":
                return "High"
            case "presentation":
                return "Presentation"
            case _:
                return value.strip()

    raise ValueError("Expected angular_tolerance to be a string value.")


def _convert_angular_tolerance(value, *_):
    value = str(value)
    match value:
        case "Low":
            return "low"
        case "Medium":
            return "medium"
        case "High":
            return "high"
        case "Presentation":
            return "presentation"
        case _:
            return value


def _validate_wave_field(value, *_):
    if isinstance(value, str) and value.strip().casefold() == "all":
        return "all"

    ivalue = int(value)
    if ivalue < 1:
        raise ValueError("Expected a positive integer index or 'all'.")
    return ivalue


def _callback_wavelength(value, sview):
    if value == "all":
        sview.owner.TheTool.SetWavelengthAll()
        return False
    return True


def _callback_field(value, sview):
    if value == "all":
        sview.owner.TheTool.SetFieldAll()
        return False
    return True


def _convert_wave_field(value, *_):
    ivalue = int(value)
    return "all" if ivalue <= 0 else ivalue


class ExportToCADTool(Tool):
    """A wrapper around the OpticStudio Export CAD tool."""

    _setting_metadata = {
        "output_file": _SettingInfo("OutputFileName", validator=_validate_output_file, converter=_convert_output_file),
        "file_type": _SettingInfo("FileType", validator=_validate_file_type, converter=_convert_file_type),
        "first_comp": _SettingInfo(
            "FirstSurface",
            validator=_validate_first_comp,
            converter=_convert_first_comp,
            callback=_callback_first_comp,
        ),
        "last_comp": _SettingInfo(
            "LastSurface",
            validator=_validate_last_comp,
            converter=_convert_last_comp,
            callback=_callback_last_comp,
        ),
        "num_rays": _SettingInfo("NumberOfRays", validator=_validate_nonnegative_int),
        "wavelength": _SettingInfo(
            "Wavelength",
            validator=_validate_wave_field,
            converter=_convert_wave_field,
            callback=_callback_wavelength,
        ),
        "field": _SettingInfo(
            "Field",
            validator=_validate_wave_field,
            converter=_convert_wave_field,
            callback=_callback_field,
        ),
        "ray_pattern": _SettingInfo("RayPattern", validator=_validate_ray_pattern, converter=_convert_ray_pattern),
        "ray_layer": _SettingInfo("RayLayer", validator=_validate_layer),
        "lens_layer": _SettingInfo("LensLayer", validator=_validate_layer),
        "delete_vignetted": _SettingInfo("DeleteVignetted"),
        "surfaces_as_solids": _SettingInfo("SurfacesAsSolids"),
        "export_dummy_surfaces": _SettingInfo("ExportDummySurfaces"),
        "dummy_thickness": _SettingInfo(
            "DummyThickness", validator=_validate_lensquantity, converter=_convert_lensquantity
        ),
        "spline_segments": _SettingInfo(
            "SplineSegments", validator=_validate_spline_segments, converter=_convert_spline_segments
        ),
        "tolerance": _SettingInfo("Tolerance", validator=_validate_tolerance, converter=_convert_tolerance),
        "angular_tolerance": _SettingInfo(
            "AngularTolerance", validator=_validate_angular_tolerance, converter=_convert_angular_tolerance
        ),
        "scatter_nsc_rays": _SettingInfo("ScatterNSCRays"),
        "split_nsc_rays": _SettingInfo("SplitNSCRays"),
        "use_polarization": _SettingInfo("UsePolarization"),
        "ray_filter": _SettingInfo("RayFilter"),
        "auto_name_faces": _SettingInfo("AutoNameFaces"),
        "file_version": _SettingInfo("FileVersion", validator=_validate_file_version, callback=_callback_file_version),
        "export_ray_footprint": _SettingInfo("ExportRayFootprint"),
        "ray_footprint_layer": _SettingInfo("RayFootprintLayer", validator=_validate_layer),
        "export_chief_ray": _SettingInfo("ExportChiefRay"),
    }

    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.ExportCAD, opsys=opsys)

    @property
    def output_file(self) -> Path:
        """The output CAD file path."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: Path | str):
        self.settings_view.output_file = value

    @property
    def file_type(self) -> _TY_CAD_FILE_TYPE:
        """The output CAD file type.

        This can be any of: "step", "iges", "sat", "stl".
        """
        return self.settings_view.file_type

    @file_type.setter
    def file_type(self, value: _TY_CAD_FILE_TYPE):
        self.settings_view.file_type = value

    @property
    def first_comp(self) -> Surface | NscObject:
        """The first exported component (:class:`.Surface` for sequential, :class:`.NscObject` for non-sequential)."""
        return self.settings_view.first_comp

    @first_comp.setter
    def first_comp(self, value: _TY_COMP):
        self.settings_view.first_comp = value

    @property
    def last_comp(self) -> Surface | NscObject:
        """The last exported component (:class:`.Surface` for sequential, :class:`.NscObject` for non-sequential)."""
        return self.settings_view.last_comp

    @last_comp.setter
    def last_comp(self, value: _TY_COMP):
        self.settings_view.last_comp = value

    @property
    def first_surface(self) -> Surface:
        """Compatibility alias for ``first_comp`` in sequential mode."""
        if self.opsys.is_nsc:
            raise ValueError("first_surface is only available for sequential systems.")
        return cast(Surface, self.first_comp)

    @first_surface.setter
    def first_surface(self, value: Surface | str | int):
        if self.opsys.is_nsc:
            raise ValueError("first_surface is only available for sequential systems.")
        self.first_comp = value

    @property
    def last_surface(self) -> Surface:
        """Compatibility alias for ``last_comp`` in sequential mode."""
        if self.opsys.is_nsc:
            raise ValueError("last_surface is only available for sequential systems.")
        return cast(Surface, self.last_comp)

    @last_surface.setter
    def last_surface(self, value: Surface | str | int):
        if self.opsys.is_nsc:
            raise ValueError("last_surface is only available for sequential systems.")
        self.last_comp = value

    @property
    def first_object(self) -> NscObject:
        """Compatibility alias for ``first_comp`` in non-sequential mode."""
        if self.opsys.is_seq:
            raise ValueError("first_object is only available for non-sequential systems.")
        return cast(NscObject, self.first_comp)

    @first_object.setter
    def first_object(self, value: NscObject | str | int):
        if self.opsys.is_seq:
            raise ValueError("first_object is only available for non-sequential systems.")
        self.first_comp = value

    @property
    def last_object(self) -> NscObject:
        """Compatibility alias for ``last_comp`` in non-sequential mode."""
        if self.opsys.is_seq:
            raise ValueError("last_object is only available for non-sequential systems.")
        return cast(NscObject, self.last_comp)

    @last_object.setter
    def last_object(self, value: NscObject | str | int):
        if self.opsys.is_seq:
            raise ValueError("last_object is only available for non-sequential systems.")
        self.last_comp = value

    @property
    def num_rays(self) -> int:
        """The number of rays to export."""
        return self.settings_view.num_rays

    @num_rays.setter
    def num_rays(self, value: int):
        self.settings_view.num_rays = value

    @property
    def wavelength(self) -> int | Literal["all"]:
        """The wavelength to export."""
        return self.settings_view.wavelength

    @wavelength.setter
    def wavelength(self, value: int | Literal["all"]):
        self.settings_view.wavelength = value

    @property
    def field(self) -> int | Literal["all"]:
        """The field to export."""
        return self.settings_view.field

    @field.setter
    def field(self, value: int | Literal["all"]):
        self.settings_view.field = value

    @property
    def ray_pattern(self) -> _TY_RAY_PATTERN:
        """The ray pattern to export."""
        return self.settings_view.ray_pattern

    @ray_pattern.setter
    def ray_pattern(self, value: _TY_RAY_PATTERN):
        self.settings_view.ray_pattern = value

    @property
    def ray_layer(self) -> int:
        """Layer of the output file to place rays."""
        return self.settings_view.ray_layer

    @ray_layer.setter
    def ray_layer(self, value: int):
        self.settings_view.ray_layer = value

    @property
    def lens_layer(self) -> int:
        """Layer of the output file to place lenses."""
        return self.settings_view.lens_layer

    @lens_layer.setter
    def lens_layer(self, value: int):
        self.settings_view.lens_layer = value

    @property
    def delete_vignetted(self) -> bool:
        """Whether to delete vignetted rays."""
        return self.settings_view.delete_vignetted

    @delete_vignetted.setter
    def delete_vignetted(self, value: bool):
        self.settings_view.delete_vignetted = value

    @property
    def surfaces_as_solids(self) -> bool:
        """Whether to export sequential surfaces as solids."""
        return self.settings_view.surfaces_as_solids

    @surfaces_as_solids.setter
    def surfaces_as_solids(self, value: bool):
        self.settings_view.surfaces_as_solids = value

    @property
    def export_dummy_surfaces(self) -> bool:
        """Whether to export dummy surfaces."""
        return self.settings_view.export_dummy_surfaces

    @export_dummy_surfaces.setter
    def export_dummy_surfaces(self, value: bool):
        self.settings_view.export_dummy_surfaces = value

    @property
    def dummy_thickness(self) -> RealQuantityTy:
        """The thickness of dummy surfaces to export."""
        return self.settings_view.dummy_thickness

    @dummy_thickness.setter
    def dummy_thickness(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.dummy_thickness = value

    @property
    def spline_segments(self) -> int:
        """The number of segments to use when exporting spline entities."""
        return self.settings_view.spline_segments

    @spline_segments.setter
    def spline_segments(self, value: int | str):
        self.settings_view.spline_segments = value

    @property
    def tolerance(self) -> RealQuantityTy:
        """The approximate accuracy of the exported objects in lens units."""
        return self.settings_view.tolerance

    @tolerance.setter
    def tolerance(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.tolerance = value

    @property
    def angular_tolerance(self) -> _TY_ANGULAR_TOLERANCE:
        """The approximate angular accuracy of the exported objects.

        This can be any of: "low", "medium", "high", "presentation".
        """
        return self.settings_view.angular_tolerance

    @angular_tolerance.setter
    def angular_tolerance(self, value: _TY_ANGULAR_TOLERANCE | str):
        self.settings_view.angular_tolerance = value

    @property
    def scatter_nsc_rays(self) -> bool:
        """Whether to scatter non-sequential rays."""
        return self.settings_view.scatter_nsc_rays

    @scatter_nsc_rays.setter
    def scatter_nsc_rays(self, value: bool):
        self.settings_view.scatter_nsc_rays = value

    @property
    def split_nsc_rays(self) -> bool:
        """Whether to split non-sequential rays."""
        return self.settings_view.split_nsc_rays

    @split_nsc_rays.setter
    def split_nsc_rays(self, value: bool):
        self.settings_view.split_nsc_rays = value

    @property
    def use_polarization(self) -> bool:
        """Whether to use polarization."""
        return self.settings_view.use_polarization

    @use_polarization.setter
    def use_polarization(self, value: bool):
        self.settings_view.use_polarization = value

    @property
    def ray_filter(self) -> str:
        """The non-sequential ray filter to apply."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    @property
    def auto_name_faces(self) -> bool:
        """Whether to automatically name faces."""
        return self.settings_view.auto_name_faces

    @auto_name_faces.setter
    def auto_name_faces(self, value: bool):
        self.settings_view.auto_name_faces = value

    @property
    def file_version(self) -> str:
        """The file version to use for the exported CAD file."""
        return self.settings_view.file_version

    @file_version.setter
    def file_version(self, value: str | None):
        self.settings_view.file_version = value

    @property
    def export_ray_footprint(self) -> bool:
        """Whether to export the ray footprint."""
        return self.settings_view.export_ray_footprint

    @export_ray_footprint.setter
    def export_ray_footprint(self, value: bool):
        self.settings_view.export_ray_footprint = value

    @property
    def ray_footprint_layer(self) -> int:
        """The layer of the output file to place the ray footprint."""
        return self.settings_view.ray_footprint_layer

    @ray_footprint_layer.setter
    def ray_footprint_layer(self, value: int):
        self.settings_view.ray_footprint_layer = value

    @property
    def export_chief_ray(self) -> bool:
        """Whether to export the chief ray."""
        return self.settings_view.export_chief_ray

    @export_chief_ray.setter
    def export_chief_ray(self, value: bool):
        self.settings_view.export_chief_ray = value

    @property
    def can_change_surface(self) -> bool:
        """Whether the surface range can be changed."""
        return bool(self.TheTool.CanChangeSurface)

    @property
    def sequential_settings_enabled(self) -> bool:
        """Whether sequential-only settings are currently enabled."""
        return bool(self.TheTool.SequentialSettingsEnabled)

    def set_current_configuration(self):
        """Set export to use current configuration."""
        self.TheTool.SetCurrentConfiguration()

    def set_single_configuration(self, config_number: int):
        """Set export to a single configuration number."""
        self.TheTool.SetSingleConfiguration(int(config_number))

    def set_configuration_all_by_file(self):
        """Set export to all configurations by separate files."""
        self.TheTool.SetConfigurationAllByFile()

    def set_configuration_all_by_layer(self):
        """Set export to all configurations by separate layers."""
        self.TheTool.SetConfigurationAllByLayer()

    def set_configuration_all_at_once(self):
        """Set export to all configurations in one layer."""
        self.TheTool.SetConfigurationAllAtOnce()

    def _resolve_component_kwargs(
        self,
        first_comp: _TY_COMP | None,
        last_comp: _TY_COMP | None,
        first_surface: Surface | str | int | None,
        last_surface: Surface | str | int | None,
        first_object: int | None,
        last_object: int | None,
    ) -> tuple[_TY_COMP | None, _TY_COMP | None]:
        if first_comp is not None and (first_surface is not None or first_object is not None):
            raise ValueError("Do not pass first_comp together with first_surface/first_object.")

        if last_comp is not None and (last_surface is not None or last_object is not None):
            raise ValueError("Do not pass last_comp together with last_surface/last_object.")

        resolved_first = first_comp
        resolved_last = last_comp

        if resolved_first is None:
            resolved_first = first_surface if self.opsys.is_seq else first_object

        if resolved_last is None:
            resolved_last = last_surface if self.opsys.is_seq else last_object

        return resolved_first, resolved_last

    @staticmethod
    def _component_index(value) -> int:
        if isinstance(value, (Surface, NscObject)):
            return value.number
        return int(value)

    def _apply_configuration_mode(
        self,
        configuration_mode: _TY_CONFIGURATION_MODE | None,
        configuration: int | None,
    ) -> tuple[Literal["current", "single", "all-by-file", "all-by-layer", "all-at-once"], int | None]:
        if configuration_mode == "single":
            if configuration is None:
                raise ValueError("configuration must be provided when configuration_mode='single'.")
            self.set_single_configuration(configuration)
            return "single", int(configuration)

        if configuration_mode == "all-by-file":
            self.set_configuration_all_by_file()
            return "all-by-file", None

        if configuration_mode == "all-by-layer":
            self.set_configuration_all_by_layer()
            return "all-by-layer", None

        if configuration_mode == "all-at-once":
            self.set_configuration_all_at_once()
            return "all-at-once", None

        if configuration is not None:
            self.set_single_configuration(configuration)
            return "single", int(configuration)

        self.set_current_configuration()
        return "current", None

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        file_type: _TY_CAD_FILE_TYPE | None = None,
        configuration_mode: _TY_CONFIGURATION_MODE | None = None,
        configuration: int | None = None,
        first_comp: _TY_COMP | None = None,
        last_comp: _TY_COMP | None = None,
        first_surface: Surface | str | int | None = None,
        last_surface: Surface | str | int | None = None,
        first_object: int | None = None,
        last_object: int | None = None,
        wavelength: int | Literal["all"] | None = None,
        field: int | Literal["all"] | None = None,
        num_rays: int | None = None,
        ray_pattern: _TY_RAY_PATTERN | None = None,
        ray_layer: int | None = None,
        lens_layer: int | None = None,
        delete_vignetted: bool | None = None,
        surfaces_as_solids: bool | None = None,
        export_dummy_surfaces: bool | None = None,
        dummy_thickness: ConvertableToRealScalarQuantityTy | None = None,
        spline_segments: int | str | None = None,
        tolerance: ConvertableToRealScalarQuantityTy | None = None,
        angular_tolerance: _TY_ANGULAR_TOLERANCE | str | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        use_polarization: bool | None = None,
        ray_filter: str | None = None,
        auto_name_faces: bool | None = None,
        file_version: str | None = None,
        export_ray_footprint: bool | None = None,
        ray_footprint_layer: int | None = None,
        export_chief_ray: bool | None = None,
        **_,
    ) -> ExportToCADOutput:
        """Execute the CAD export with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        output_file : pathlib.Path | str
            The path of the exported CAD file.

            If no file extension is specified, the extension is determined from ``file_type``.

            Default: None, such that the current value of this setting is used.

        file_type : {'step', 'iges', 'sat', 'stl'}
            The output CAD file type.

            Default: None, such that the current value of this setting is used.

        configuration_mode : {'current', 'single', 'all-by-file', 'all-by-layer', 'all-at-once'}
            The configuration export mode.

            If ``configuration_mode`` is ``'single'``, ``configuration`` must also be specified. If
            ``configuration`` is specified without ``configuration_mode``, the single-configuration mode is used.

            Default: None, such that the current configuration is used unless ``configuration`` is specified.

        configuration : int
            The configuration number to export when using single-configuration mode.

            Default: None, such that the current configuration is used unless ``configuration_mode`` requires it.

        first_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The first component to export.

            For sequential systems this corresponds to ``first_surface``. For non-sequential systems this corresponds
            to ``first_object``.

            Default: None, such that the current value of this setting is used.

        last_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The last component to export.

            For sequential systems this corresponds to ``last_surface``. For non-sequential systems this corresponds
            to ``last_object``.

            Default: None, such that the current value of this setting is used.

        first_surface : :class:`.Surface` | str | int
            Compatibility alias for ``first_comp`` in sequential mode.

            Default: None, such that the current value of this setting is used.

        last_surface : :class:`.Surface` | str | int
            Compatibility alias for ``last_comp`` in sequential mode.

            Default: None, such that the current value of this setting is used.

        first_object : int
            Compatibility alias for ``first_comp`` in non-sequential mode.

            Default: None, such that the current value of this setting is used.

        last_object : int
            Compatibility alias for ``last_comp`` in non-sequential mode.

            Default: None, such that the current value of this setting is used.

        wavelength : int | {'all'}
            The wavelength to export.

            Default: None, such that the current value of this setting is used.

        field : int | {'all'}
            The field to export.

            Default: None, such that the current value of this setting is used.

        num_rays : int
            The number of rays to export.

            Default: None, such that the current value of this setting is used.

        ray_pattern : {'xy-fan', 'x-fan', 'y-fan', 'ring', 'list', 'random', 'grid', 'solid-ring', 'solid-beam'}
            The ray pattern to export.

            Default: None, such that the current value of this setting is used.

        ray_layer : int
            Layer of the output file to place rays.

            Default: None, such that the current value of this setting is used.

        lens_layer : int
            Layer of the output file to place lenses.

            Default: None, such that the current value of this setting is used.

        delete_vignetted : bool
            Whether to delete vignetted rays.

            Default: None, such that the current value of this setting is used.

        surfaces_as_solids : bool
            Whether to export sequential surfaces as solids.

            Default: None, such that the current value of this setting is used.

        export_dummy_surfaces : bool
            Whether to export dummy surfaces.

            Default: None, such that the current value of this setting is used.

        dummy_thickness : :class:`pint.Quantity` | float | int | str
            The thickness of dummy surfaces to export.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        spline_segments : int | str
            The number of segments to use when exporting spline entities.

            Default: None, such that the current value of this setting is used.

        tolerance : :class:`pint.Quantity` | float | int | str
            The approximate accuracy of the exported objects in lens units.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, such that the current value of this setting is used.

        angular_tolerance : {'low', 'medium', 'high', 'presentation'}
            The approximate angular accuracy of the exported objects.

            Default: None, such that the current value of this setting is used.

        split_nsc_rays : bool
            Whether to split non-sequential rays.

            Default: None, such that the current value of this setting is used.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential rays.

            Default: None, such that the current value of this setting is used.

        use_polarization : bool
            Whether to use polarization.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            The non-sequential ray filter to apply.

            Default: None, such that the current value of this setting is used.

        auto_name_faces : bool
            Whether to automatically name faces.

            Default: None, such that the current value of this setting is used.

        file_version : str
            The file version to use for the exported CAD file.

            Default: None, such that the current value of this setting is used.

        export_ray_footprint : bool
            Whether to export the ray footprint.

            Default: None, such that the current value of this setting is used.

        ray_footprint_layer : int
            The layer of the output file to place the ray footprint.

            Default: None, such that the current value of this setting is used.

        export_chief_ray : bool
            Whether to export the chief ray.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ExportToCADOutput`
            The output object containing information about the exported CAD file.
        """
        first_comp, last_comp = self._resolve_component_kwargs(
            first_comp,
            last_comp,
            first_surface,
            last_surface,
            first_object,
            last_object,
        )

        settings_kwargs = filter_none_to_dict(
            file_type=file_type,
            output_file=output_file,
            first_comp=first_comp,
            last_comp=last_comp,
            num_rays=num_rays,
            wavelength=wavelength,
            field=field,
            ray_pattern=ray_pattern,
            ray_layer=ray_layer,
            lens_layer=lens_layer,
            delete_vignetted=delete_vignetted,
            surfaces_as_solids=surfaces_as_solids,
            export_dummy_surfaces=export_dummy_surfaces,
            dummy_thickness=dummy_thickness,
            spline_segments=spline_segments,
            tolerance=tolerance,
            angular_tolerance=angular_tolerance,
            split_nsc_rays=split_nsc_rays,
            scatter_nsc_rays=scatter_nsc_rays,
            use_polarization=use_polarization,
            ray_filter=ray_filter,
            auto_name_faces=auto_name_faces,
            file_version=file_version,
            export_ray_footprint=export_ray_footprint,
            ray_footprint_layer=ray_footprint_layer,
            export_chief_ray=export_chief_ray,
        )

        with self.temp_settings(lock=True, **settings_kwargs):
            config_mode_used, config_num_used = self._apply_configuration_mode(configuration_mode, configuration)
            base_meta = self._base_run(show_progress=show_progress)
            settings_cache = self.get_last_settings()

        out_file: Path = settings_cache["output_file"]
        if out_file.is_file():
            logger.info("Successfully exported CAD file to: '%s'", out_file)
        else:
            raise RuntimeError(f"Export CAD did not produce the expected output file: '{out_file}'")

        first_comp_idx = self._component_index(settings_cache["first_comp"])
        last_comp_idx = self._component_index(settings_cache["last_comp"])

        meta = ExportToCADExecMetadata(
            **base_meta.asdict(),
            output_file=out_file,
            file_type=settings_cache["file_type"],
            file_size=Quantity(out_file.stat().st_size, "byte"),
            configuration_mode=config_mode_used,
            configuration=config_num_used,
            wavelength=settings_cache["wavelength"],
            field=settings_cache["field"],
            first_surface=(first_comp_idx if self.opsys.is_seq else None),
            last_surface=(last_comp_idx if self.opsys.is_seq else None),
            first_object=(first_comp_idx if self.opsys.is_nsc else None),
            last_object=(last_comp_idx if self.opsys.is_nsc else None),
        )

        return ExportToCADOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        file_type: _TY_CAD_FILE_TYPE | None = None,
        first_comp: _TY_COMP | None = None,
        last_comp: _TY_COMP | None = None,
        first_surface: Surface | str | int | None = None,
        last_surface: Surface | str | int | None = None,
        first_object: int | None = None,
        last_object: int | None = None,
        num_rays: int | None = None,
        wavelength: int | Literal["all"] | None = None,
        field: int | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN | None = None,
        ray_layer: int | None = None,
        lens_layer: int | None = None,
        delete_vignetted: bool | None = None,
        surfaces_as_solids: bool | None = None,
        export_dummy_surfaces: bool | None = None,
        dummy_thickness: ConvertableToRealScalarQuantityTy | None = None,
        spline_segments: int | str | None = None,
        tolerance: ConvertableToRealScalarQuantityTy | None = None,
        angular_tolerance: _TY_ANGULAR_TOLERANCE | str | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        use_polarization: bool | None = None,
        ray_filter: str | None = None,
        auto_name_faces: bool | None = None,
        file_version: str | None = None,
        export_ray_footprint: bool | None = None,
        ray_footprint_layer: int | None = None,
        export_chief_ray: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Export CAD settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        output_file : pathlib.Path | str
            The path of the exported CAD file.

            If no file extension is specified, the extension is determined from ``file_type``.

            Default: None, meaning this setting will not be updated.

        file_type : {'step', 'iges', 'sat', 'stl'}
            The output CAD file type.

            Default: None, meaning this setting will not be updated.

        first_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The first component to export.

            For sequential systems this corresponds to ``first_surface``. For non-sequential systems this corresponds
            to ``first_object``.

            Default: None, meaning this setting will not be updated.

        last_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The last component to export.

            For sequential systems this corresponds to ``last_surface``. For non-sequential systems this corresponds
            to ``last_object``.

            Default: None, meaning this setting will not be updated.

        first_surface : :class:`.Surface` | str | int
            Compatibility alias for ``first_comp`` in sequential mode.

            Default: None, meaning this setting will not be updated.

        last_surface : :class:`.Surface` | str | int
            Compatibility alias for ``last_comp`` in sequential mode.

            Default: None, meaning this setting will not be updated.

        first_object : int
            Compatibility alias for ``first_comp`` in non-sequential mode.

            Default: None, meaning this setting will not be updated.

        last_object : int
            Compatibility alias for ``last_comp`` in non-sequential mode.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays to export.

            Default: None, meaning this setting will not be updated.

        wavelength : int | {'all'}
            The wavelength to export.

            Default: None, meaning this setting will not be updated.

        field : int | {'all'}
            The field to export.

            Default: None, meaning this setting will not be updated.

        ray_pattern : {'xy-fan', 'x-fan', 'y-fan', 'ring', 'list', 'random', 'grid', 'solid-ring', 'solid-beam'}
            The ray pattern to export.

            Default: None, meaning this setting will not be updated.

        ray_layer : int
            Layer of the output file to place rays.

            Default: None, meaning this setting will not be updated.

        lens_layer : int
            Layer of the output file to place lenses.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays.

            Default: None, meaning this setting will not be updated.

        surfaces_as_solids : bool
            Whether to export sequential surfaces as solids.

            Default: None, meaning this setting will not be updated.

        export_dummy_surfaces : bool
            Whether to export dummy surfaces.

            Default: None, meaning this setting will not be updated.

        dummy_thickness : :class:`pint.Quantity` | float | int | str
            The thickness of dummy surfaces to export.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, meaning this setting will not be updated.

        spline_segments : int | str
            The number of segments to use when exporting spline entities.

            Default: None, meaning this setting will not be updated.

        tolerance : :class:`pint.Quantity` | float | int | str
            The approximate accuracy of the exported objects in lens units.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, meaning this setting will not be updated.

        angular_tolerance : {'low', 'medium', 'high', 'presentation'}
            The approximate angular accuracy of the exported objects.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential rays.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential rays.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether to use polarization.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The non-sequential ray filter to apply.

            Default: None, meaning this setting will not be updated.

        auto_name_faces : bool
            Whether to automatically name faces.

            Default: None, meaning this setting will not be updated.

        file_version : str
            The file version to use for the exported CAD file.

            Default: None, meaning this setting will not be updated.

        export_ray_footprint : bool
            Whether to export the ray footprint.

            Default: None, meaning this setting will not be updated.

        ray_footprint_layer : int
            The layer of the output file to place the ray footprint.

            Default: None, meaning this setting will not be updated.

        export_chief_ray : bool
            Whether to export the chief ray.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        first_comp, last_comp = self._resolve_component_kwargs(
            first_comp,
            last_comp,
            first_surface,
            last_surface,
            first_object,
            last_object,
        )

        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                file_type=file_type,
                output_file=output_file,
                first_comp=first_comp,
                last_comp=last_comp,
                num_rays=num_rays,
                wavelength=wavelength,
                field=field,
                ray_pattern=ray_pattern,
                ray_layer=ray_layer,
                lens_layer=lens_layer,
                delete_vignetted=delete_vignetted,
                surfaces_as_solids=surfaces_as_solids,
                export_dummy_surfaces=export_dummy_surfaces,
                dummy_thickness=dummy_thickness,
                spline_segments=spline_segments,
                tolerance=tolerance,
                angular_tolerance=angular_tolerance,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                use_polarization=use_polarization,
                ray_filter=ray_filter,
                auto_name_faces=auto_name_faces,
                file_version=file_version,
                export_ray_footprint=export_ray_footprint,
                ray_footprint_layer=ray_footprint_layer,
                export_chief_ray=export_chief_ray,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        file_type: _TY_CAD_FILE_TYPE | None = None,
        first_comp: _TY_COMP | None = None,
        last_comp: _TY_COMP | None = None,
        first_surface: Surface | str | int | None = None,
        last_surface: Surface | str | int | None = None,
        first_object: int | None = None,
        last_object: int | None = None,
        num_rays: int | None = None,
        wavelength: int | Literal["all"] | None = None,
        field: int | Literal["all"] | None = None,
        ray_pattern: _TY_RAY_PATTERN | None = None,
        ray_layer: int | None = None,
        lens_layer: int | None = None,
        delete_vignetted: bool | None = None,
        surfaces_as_solids: bool | None = None,
        export_dummy_surfaces: bool | None = None,
        dummy_thickness: ConvertableToRealScalarQuantityTy | None = None,
        spline_segments: int | str | None = None,
        tolerance: ConvertableToRealScalarQuantityTy | None = None,
        angular_tolerance: _TY_ANGULAR_TOLERANCE | str | None = None,
        split_nsc_rays: bool | None = None,
        scatter_nsc_rays: bool | None = None,
        use_polarization: bool | None = None,
        ray_filter: str | None = None,
        auto_name_faces: bool | None = None,
        file_version: str | None = None,
        export_ray_footprint: bool | None = None,
        ray_footprint_layer: int | None = None,
        export_chief_ray: bool | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        """Use temporary Export CAD settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        output_file : pathlib.Path | str
            The path of the exported CAD file.

            If no file extension is specified, the extension is determined from ``file_type``.

            Default: None, meaning this setting will not be updated.

        file_type : {'step', 'iges', 'sat', 'stl'}
            The output CAD file type.

            Default: None, meaning this setting will not be updated.

        first_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The first component to export.

            For sequential systems this corresponds to ``first_surface``. For non-sequential systems this corresponds
            to ``first_object``.

            Default: None, meaning this setting will not be updated.

        last_comp : :class:`.Surface` | :class:`.NscObject` | str | int | {'auto'}
            The last component to export.

            For sequential systems this corresponds to ``last_surface``. For non-sequential systems this corresponds
            to ``last_object``.

            Default: None, meaning this setting will not be updated.

        first_surface : :class:`.Surface` | str | int
            Compatibility alias for ``first_comp`` in sequential mode.

            Default: None, meaning this setting will not be updated.

        last_surface : :class:`.Surface` | str | int
            Compatibility alias for ``last_comp`` in sequential mode.

            Default: None, meaning this setting will not be updated.

        first_object : int
            Compatibility alias for ``first_comp`` in non-sequential mode.

            Default: None, meaning this setting will not be updated.

        last_object : int
            Compatibility alias for ``last_comp`` in non-sequential mode.

            Default: None, meaning this setting will not be updated.

        num_rays : int
            The number of rays to export.

            Default: None, meaning this setting will not be updated.

        wavelength : int | {'all'}
            The wavelength to export.

            Default: None, meaning this setting will not be updated.

        field : int | {'all'}
            The field to export.

            Default: None, meaning this setting will not be updated.

        ray_pattern : {'xy-fan', 'x-fan', 'y-fan', 'ring', 'list', 'random', 'grid', 'solid-ring', 'solid-beam'}
            The ray pattern to export.

            Default: None, meaning this setting will not be updated.

        ray_layer : int
            Layer of the output file to place rays.

            Default: None, meaning this setting will not be updated.

        lens_layer : int
            Layer of the output file to place lenses.

            Default: None, meaning this setting will not be updated.

        delete_vignetted : bool
            Whether to delete vignetted rays.

            Default: None, meaning this setting will not be updated.

        surfaces_as_solids : bool
            Whether to export sequential surfaces as solids.

            Default: None, meaning this setting will not be updated.

        export_dummy_surfaces : bool
            Whether to export dummy surfaces.

            Default: None, meaning this setting will not be updated.

        dummy_thickness : :class:`pint.Quantity` | float | int | str
            The thickness of dummy surfaces to export.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, meaning this setting will not be updated.

        spline_segments : int | str
            The number of segments to use when exporting spline entities.

            Default: None, meaning this setting will not be updated.

        tolerance : :class:`pint.Quantity` | float | int | str
            The approximate accuracy of the exported objects in lens units.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the system associated with this tool instance.

            Default: None, meaning this setting will not be updated.

        angular_tolerance : {'low', 'medium', 'high', 'presentation'}
            The approximate angular accuracy of the exported objects.

            Default: None, meaning this setting will not be updated.

        split_nsc_rays : bool
            Whether to split non-sequential rays.

            Default: None, meaning this setting will not be updated.

        scatter_nsc_rays : bool
            Whether to scatter non-sequential rays.

            Default: None, meaning this setting will not be updated.

        use_polarization : bool
            Whether to use polarization.

            Default: None, meaning this setting will not be updated.

        ray_filter : str
            The non-sequential ray filter to apply.

            Default: None, meaning this setting will not be updated.

        auto_name_faces : bool
            Whether to automatically name faces.

            Default: None, meaning this setting will not be updated.

        file_version : str
            The file version to use for the exported CAD file.

            Default: None, meaning this setting will not be updated.

        export_ray_footprint : bool
            Whether to export the ray footprint.

            Default: None, meaning this setting will not be updated.

        ray_footprint_layer : int
            The layer of the output file to place the ray footprint.

            Default: None, meaning this setting will not be updated.

        export_chief_ray : bool
            Whether to export the chief ray.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        first_comp, last_comp = self._resolve_component_kwargs(
            first_comp,
            last_comp,
            first_surface,
            last_surface,
            first_object,
            last_object,
        )

        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                file_type=file_type,
                output_file=output_file,
                first_comp=first_comp,
                last_comp=last_comp,
                num_rays=num_rays,
                wavelength=wavelength,
                field=field,
                ray_pattern=ray_pattern,
                ray_layer=ray_layer,
                lens_layer=lens_layer,
                delete_vignetted=delete_vignetted,
                surfaces_as_solids=surfaces_as_solids,
                export_dummy_surfaces=export_dummy_surfaces,
                dummy_thickness=dummy_thickness,
                spline_segments=spline_segments,
                tolerance=tolerance,
                angular_tolerance=angular_tolerance,
                split_nsc_rays=split_nsc_rays,
                scatter_nsc_rays=scatter_nsc_rays,
                use_polarization=use_polarization,
                ray_filter=ray_filter,
                auto_name_faces=auto_name_faces,
                file_version=file_version,
                export_ray_footprint=export_ray_footprint,
                ray_footprint_layer=ray_footprint_layer,
                export_chief_ray=export_chief_ray,
            ),
        ) as settings_view:
            yield settings_view
