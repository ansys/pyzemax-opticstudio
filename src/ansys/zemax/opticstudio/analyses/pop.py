# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Physical optics propagation analyses."""

from collections.abc import Generator, Iterable, Mapping
from contextlib import AbstractContextManager, contextmanager
import logging
import math
from numbers import Integral
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Literal, cast, overload

from .. import Unit
from .._setting_info import _FieldSettingInfo, _SettingInfo, _SurfaceSettingInfo, _WavelengthSettingInfo
from ..enums.analyses import AnalysisType
from ..env import logdetail
from ..results.outputs.analyses.pop import PhysicalOpticsPropagationExecMetadata, PhysicalOpticsPropagationOutput
from ..results.outputs.base import BaseExecMetadata
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict, has_path, timed_op
from ..utilities.net import get_zosapi_symbol
from ..utilities.strings import quoted, suggest_matches
from ..utilities.units import dimensionless_quantity, lens_quantity, to_quantity
from .analysis import Analysis

logger = logging.getLogger(__name__)

_TY_BEAM = Literal[
    "gaussian_waist",
    "gaussian_angle",
    "gaussian_size_angle",
    "top_hat",
    "file",
    "dll",
    "multimode",
    "astigmatic_gaussian",
]
_TY_FIBER = Literal[
    "gaussian_waist",
    "gaussian_angle",
    "gaussian_size_angle",
    "top_hat",
    "file",
    "dll",
    "astigmatic_gaussian",
]
_TY_DATA = Literal[
    "irradiance",
    "ex_irradiance",
    "ey_irradiance",
    "phase",
    "ex_phase",
    "ey_phase",
    "transfer_magnitude",
    "transfer_phase",
]
_TY_PROJECTION = Literal["along_beam", "along_normal", "along_local_z"]
_TY_PARAMETERS = Mapping[str | int, float]


def _enum_setting[T](name: str, choices: Mapping[T, str]) -> _SettingInfo:
    def _validate(value, *_):
        if value not in choices:
            raise ValueError(f"Expected {name} to be one of: {tuple(choices)}")
        return choices[value]

    def _convert(value, *_):
        for alias, api_name in choices.items():
            if value == api_name:
                return alias
        raise ValueError(f"Unrecognized {name} value from ZOS-API: {value!r}")

    return _SettingInfo(name, validator=_validate, converter=_convert)


_BEAM_TYPES = {
    "gaussian_waist": "GaussianWaist",
    "gaussian_angle": "GaussianAngle",
    "gaussian_size_angle": "GaussianSizeAngle",
    "top_hat": "TopHat",
    "file": "File",
    "dll": "DLL",
    "multimode": "Multimode",
    "astigmatic_gaussian": "AstigmaticGaussian",
}

_BEAM_PARAMETERS = {
    "gaussian_waist": (
        "waist_x",
        "waist_y",
        "decenter_x",
        "decenter_y",
        "aperture_x",
        "aperture_y",
        "order_x",
        "order_y",
    ),
    "gaussian_angle": ("angle_x", "angle_y", "decenter_x", "decenter_y"),
    "gaussian_size_angle": ("size_x", "size_y", "angle_x", "angle_y", "decenter_x", "decenter_y"),
    "top_hat": ("waist_x", "waist_y", "decenter_x", "decenter_y"),
    "file": (),
    "dll": (),
    "multimode": ("seed", "scale"),
    "astigmatic_gaussian": ("waist_x", "waist_y", "waist_position_x", "waist_position_y", "decenter_x", "decenter_y"),
}


def _validate_sampling(value: int | str) -> int:
    original = value
    if isinstance(value, str):
        parts = value.casefold().split("x")
        if len(parts) == 2 and parts[0] != parts[1]:
            raise ValueError("Each POP sampling setting specifies one axis, not a rectangular grid.")
        if len(parts) > 2 or not parts[0].isdigit():
            raise ValueError(f"Invalid POP sampling: {original!r}")
        value = int(parts[0])
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError("POP sampling must be an integer or a square sampling string.")
    if value < 32 or value > 2**30 or value & (value - 1):
        raise ValueError("POP sampling must be a power of two from 32 through 1,073,741,824.")
    return int(value)


def _validate_length(value, opsys, *_):
    value = lens_quantity(value, opsys).m
    if not math.isfinite(value):
        raise ValueError("POP lengths must be finite.")
    return value


def _convert_length(value, opsys, *_):
    return lens_quantity(value, opsys)


def _validate_power(value, opsys, sview):
    if value == "auto":
        if sview.beam_type != "file":
            raise ValueError("POP total_power can only be set to 'auto' for file beam types.")

        return sview.owner.read_power_from_file().m
    return _convert_power(value, opsys).m


def _convert_power(value, opsys, *_):
    return to_quantity(value, opsys.system_data.units.source_units)


def _validate_irradiance(value, opsys, sview):
    if value == "auto":
        if sview.beam_type != "file":
            raise ValueError("POP peak_irradiance can only be set to 'auto' for file beam types.")

        return sview.owner.read_power_from_file().m
    return _convert_irradiance(value, opsys).m


def _convert_irradiance(value, opsys, *_):
    return to_quantity(value, opsys.system_data.units.source_units / opsys.lens_units**2)


def _validate_fiber_tilt(value, *_):
    return _convert_fiber_tilt(value).m


def _convert_fiber_tilt(value, *_):
    return to_quantity(value, "deg")


def _validate_width(value, opsys, *_):
    if value == "auto":
        return 1.0  # arbitrary return as it will be auto-calculated later
    value = _validate_length(value, opsys)
    if value <= 0:
        raise ValueError("POP beam widths must be positive.")
    return value


def _validate_beam_filename(value, *_):
    value = str(value)
    if value and (value in (".", "..") or Path(value).name != value or re.search(r'[<>:"/\\|?*]', value)):
        raise ValueError("Output beam files require a filename only, not a path.")
    return value


def _validate_pop_input_file(value, opsys, sview, *, fiber=False):
    from ..launcher import get_zos

    if value == "":
        return ""
    file_types = {
        "file": (Path("POP") / "BEAMFILES", ".zbf"),
        "dll": (Path("DLL") / "PhysicalOptics", ".dll"),
    }
    if not fiber:
        file_types["multimode"] = (Path("POP") / "BEAMFILES", ".zmm")
    file_type = sview.fiber_type if fiber else sview.beam_type
    if file_type in file_types:
        file_types = {file_type: file_types[file_type]}
    # Built-in modes retain file selections, including during settings restoration.
    roots = []
    if project_directory := opsys.project_directory:
        roots.append(project_directory)
    roots.append(get_zos().data_dir)
    available = []
    for root in roots:
        for relative_directory, extension in file_types.values():
            directory = root / relative_directory
            if directory.is_dir():
                available.extend(
                    file.resolve()
                    for file in directory.iterdir()
                    if file.is_file() and file.suffix.casefold() == extension
                )
    if not has_path(value):
        default_directory = roots[0] / next(iter(file_types.values()))[0]
        value = next(
            (file for file in available if file.name.casefold() == str(value).casefold()),
            default_directory / value,
        )
    value = Path(value).expanduser().resolve()
    if value not in available:
        label = "fiber" if fiber else "beam"
        msg = f"Input {label} file '{value}' is invalid."
        if close_matches := suggest_matches(value.name, [file.name for file in available]):
            msg += " " + close_matches
        msg += f"\n\nAvailable {label} files are: " + ", ".join(quoted(file) for file in available)
        raise ValueError(msg)
    return value.name


def _validate_beam_file(value, opsys, sview):
    return _validate_pop_input_file(value, opsys, sview)


def _validate_fiber_file(value, opsys, sview):
    return _validate_pop_input_file(value, opsys, sview, fiber=True)


def _read_pop_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    return raw.decode("mbcs")


def _validate_start_surf(value, opsys, *_):
    if isinstance(value, str) and value == "entrance_pupil":
        return 0
    return _SurfaceSettingInfo._validate_surf(value, opsys)


def _convert_start_surf(value, opsys, *_):
    number = int(value.GetSurfaceNumber())
    return opsys[number] if number else "entrance_pupil"


class _PopSettingsView(ConfigSettingsView):
    def update(self, lock=False, cfg_file=None, **kwargs):
        ordered = {}
        for key in ("beam_type", "beam_file", "fiber_type", "fiber_file"):
            if key in kwargs:
                ordered[key] = kwargs.pop(key)
        ordered.update(kwargs)
        return super().update(lock=lock, cfg_file=cfg_file, **ordered)

    def load(self, cfg_file: str | Path):
        super().load(cfg_file)
        cast(PhysicalOpticsPropagationAnalysis, self.owner)._extended_sampling.clear()

    def reset(self):
        super().reset()
        cast(PhysicalOpticsPropagationAnalysis, self.owner)._extended_sampling.clear()

    def save(self, cfg_file: str | Path):
        if cast(PhysicalOpticsPropagationAnalysis, self.owner)._extended_sampling:
            raise ValueError("CFG files cannot store extended POP sampling; export the settings as JSON instead.")
        super().save(cfg_file)


class PhysicalOpticsPropagationAnalysis(Analysis[PhysicalOpticsPropagationOutput]):
    """Sequential physical optics propagation, including automatic high sampling.

    ``x_sampling`` and ``y_sampling`` use the normal analysis up to 16,384.
    Larger values transparently use ``RunHighSamplingPOP``. Extended sampling
    survives JSON export/import, but cannot be represented by an ordinary CFG.
    Power uses system source units; irradiance uses source units per square lens unit.
    fiber tilts use degrees. Omitted settings retain their current values.
    """

    _only_enabled_for = "seq"
    _settings_view_cls = _PopSettingsView
    _unreadable_settings = ("x_sampling", "y_sampling", "beam_parameters", "fiber_parameters")
    _setting_metadata = {
        "start_surf": _SettingInfo(
            "StartSurface",
            needs_special_setter="Surface",
            validator=_validate_start_surf,
            converter=_convert_start_surf,
        ),
        "end_surf": _SurfaceSettingInfo("EndSurface"),
        "field": _FieldSettingInfo("Field", allow_all=False),
        "wave": _WavelengthSettingInfo("Wavelength", allow_all=False),
        "surface_to_beam": _SettingInfo("SurfaceToBeam", validator=_validate_length, converter=_convert_length),
        "use_pol": _SettingInfo("UsePolarization"),
        "separate_xy": _SettingInfo("SeparateXY"),
        "use_disk_storage": _SettingInfo("UseDiskStorage"),
        "beam_type": _enum_setting("BeamType", _BEAM_TYPES),
        "beam_file": _SettingInfo("BeamTypeFilename", validator=_validate_beam_file),
        "beam_parameters": _SettingInfo("BeamParameters"),
        "x_sampling": _SettingInfo("XSampling"),
        "y_sampling": _SettingInfo("YSampling"),
        "x_width": _SettingInfo("XWidth", validator=_validate_width, converter=_convert_length),
        "y_width": _SettingInfo("YWidth", validator=_validate_width, converter=_convert_length),
        "use_total_power": _SettingInfo("UseTotalPower"),
        "use_peak_irradiance": _SettingInfo("UsePeakIrradiance"),
        "total_power": _SettingInfo("TotalPower", validator=_validate_power, converter=_convert_power),
        "peak_irradiance": _SettingInfo(
            "PeakIrradiance", validator=_validate_irradiance, converter=_convert_irradiance
        ),
        "data_type": _enum_setting(
            "DataType",
            {
                "irradiance": "Irradiance",
                "ex_irradiance": "EXIrradiance",
                "ey_irradiance": "EYIrradiance",
                "phase": "Phase",
                "ex_phase": "EXPhase",
                "ey_phase": "EYPhase",
                "transfer_magnitude": "TransferMagnitude",
                "transfer_phase": "TransferPhase",
            },
        ),
        "projection": _enum_setting(
            "Project",
            {
                "along_beam": "AlongBeam",
                "along_normal": "AlongNormal",
                "along_local_z": "AlongLocalZ",
            },
        ),
        "zoom": _enum_setting("ZoomIn", {1: "NoZoom", 2: "X2", 4: "X4", 8: "X8", 16: "X16"}),
        "zero_phase_level": _SettingInfo("ZeroPhaseLevel"),
        "save_output_beam": _SettingInfo("SaveOutputBeam"),
        "output_beam_file": _SettingInfo("OutputBeamFile", validator=_validate_beam_filename),
        "save_beam_at_all_surfaces": _SettingInfo("SaveBeamAtAllSurfaces"),
        "compute_fiber_coupling": _SettingInfo("ComputeFiberCouplingIntegral"),
        "ignore_fiber_pol": _SettingInfo("IgnoreFiberPolarization"),
        "fiber_type": _enum_setting("FiberType", {k: v for k, v in _BEAM_TYPES.items() if k != "multimode"}),
        "fiber_file": _SettingInfo("FiberTypeFilename", validator=_validate_fiber_file),
        "fiber_parameters": _SettingInfo("FiberParameters"),
        "fiber_position": _enum_setting(
            "FiberPosition",
            {
                "chief_ray": "ChiefRay",
                "surface_vertex": "SurfaceVertex",
            },
        ),
        "fiber_tilt_about_x": _SettingInfo("TiltAboutX", validator=_validate_fiber_tilt, converter=_convert_fiber_tilt),
        "fiber_tilt_about_y": _SettingInfo("TiltAboutY", validator=_validate_fiber_tilt, converter=_convert_fiber_tilt),
    }

    def __init__(self, opsys=None, **kwargs):
        """Initialize a POP analysis or wrap an existing POP handle."""
        self._extended_sampling: dict[str, int] = {}
        super().__init__(AnalysisType.PhysicalOpticsPropagation, opsys, **kwargs)
        self.TheSettings.ShowAs = get_zosapi_symbol("Analysis.PhysicalOptics.POPShowAsTypes.FalseColor")

    def _get_sampling(self, axis: str) -> int:
        if axis in self._extended_sampling:
            return self._extended_sampling[axis]
        return int(str(getattr(self.TheSettings, axis)).removeprefix("S_").split("x")[0])

    def _set_sampling(self, axis: str, value: int | str):
        alias = "x_sampling" if axis == "XSampling" else "y_sampling"
        if alias in self.settings_view.locked:
            logger.warning("The setting '%s' is locked and will not be updated.", alias)
            return
        value = _validate_sampling(value)
        if value > 16384:
            # Extended sizes only exist on RunHighSamplingPOP, not on IAS settings.
            self._extended_sampling[axis] = value
        else:
            setattr(self.TheSettings, axis, get_zosapi_symbol(f"Analysis.SampleSizes.S_{value}x{value}"))
            self._extended_sampling.pop(axis, None)

    @property
    def x_sampling(self) -> int:
        """Number of samples along X, including high-sampling sizes."""
        return self._get_sampling("XSampling")

    @x_sampling.setter
    def x_sampling(self, value: int | str):
        self._set_sampling("XSampling", value)

    @property
    def y_sampling(self) -> int:
        """Number of samples along Y, including high-sampling sizes."""
        return self._get_sampling("YSampling")

    @y_sampling.setter
    def y_sampling(self, value: int | str):
        self._set_sampling("YSampling", value)

    def _get_parameters(self, fiber: bool) -> dict[str, float]:
        settings = self.TheSettings
        count = int(settings.NumberOfFiberParameters if fiber else settings.NumberOfParameters)
        get_name = settings.GetFiberParameterName if fiber else settings.GetParameterName
        get_value = settings.GetFiberParameterValue if fiber else settings.GetParameterValue
        return {
            re.sub(r"\W+", "_", str(get_name(i)).strip().casefold()).strip("_"): float(get_value(i))
            for i in range(count)
        }

    def _set_parameters(self, values: _TY_PARAMETERS, fiber: bool):
        alias = "fiber_parameters" if fiber else "beam_parameters"
        if alias in self.settings_view.locked:
            logger.warning("The setting '%s' is locked and will not be updated.", alias)
            return
        if not isinstance(values, Mapping):
            raise TypeError("Beam and fiber parameters must be a mapping of names or zero-based indices to values.")
        names = tuple(self._get_parameters(fiber))
        updates = {}
        for key, value in values.items():
            if isinstance(key, str):
                name = re.sub(r"\W+", "_", key.strip().casefold()).strip("_")
                if name not in names:
                    raise ValueError(f"Unknown POP parameter {key!r}; expected one of {names}.")
                index = names.index(name)
            elif isinstance(key, Integral) and not isinstance(key, bool) and 0 <= key < len(names):
                index = int(key)
            else:
                raise ValueError(f"Invalid POP parameter index {key!r}; expected 0 through {len(names) - 1}.")
            value = float(value)
            if not math.isfinite(value):
                raise ValueError(f"POP parameter {key!r} must be finite.")
            updates[index] = value
        setter = self.TheSettings.SetFiberParameterValue if fiber else self.TheSettings.SetParameterValue
        for index, value in updates.items():
            setter(index, value)

    @property
    def beam_parameters(self) -> dict[str, float]:
        """Initial beam parameters by normalized name, in API-defined units."""
        return self._get_parameters(False)

    @beam_parameters.setter
    def beam_parameters(self, value: _TY_PARAMETERS):
        self._set_parameters(value, False)

    def _prepare_beam_parameters(
        self,
        beam_type: _TY_BEAM | None,
        beam_parameters: _TY_PARAMETERS | None,
        **values: ConvertableToRealScalarQuantityTy | None,
    ) -> _TY_PARAMETERS | None:
        supplied = {name: value for name, value in values.items() if value is not None}
        if not supplied and beam_parameters is None:
            return None
        if "beam_parameters" in self.settings_view.locked:
            logger.warning("The setting 'beam_parameters' is locked and will not be updated.")
            return None
        effective_type = self.beam_type if beam_type is None or "beam_type" in self.settings_view.locked else beam_type
        if effective_type not in _BEAM_PARAMETERS:
            raise ValueError(f"Unknown POP beam type: {effective_type!r}")
        if beam_parameters is not None and effective_type != "dll":
            raise ValueError("beam_parameters is only supported for DLL beams; use the named beam arguments instead.")
        allowed = _BEAM_PARAMETERS[effective_type]
        if invalid := supplied.keys() - set(allowed):
            raise ValueError(
                f"Beam type {effective_type!r} does not support {sorted(invalid)}; "
                f"available named parameters are {allowed}."
            )
        if beam_parameters is not None:
            return beam_parameters
        parameters: dict[str | int, float] = {}
        for name, value in supplied.items():
            api_name = name
            if name in ("angle_x", "angle_y"):
                converted = to_quantity(value, "deg").m
                api_name += "_deg"
            elif name in ("order_x", "order_y", "seed"):
                if isinstance(value, bool) or not isinstance(value, Integral):
                    raise TypeError(f"{name} must be an integer.")
                converted = int(value)
            elif name == "scale":
                converted = dimensionless_quantity(value).m
            else:
                converted = lens_quantity(value, self.opsys).m
            if not math.isfinite(converted):
                raise ValueError(f"Beam parameter {name!r} must be finite.")
            parameters[api_name] = float(converted)
        return parameters

    @property
    def fiber_parameters(self) -> dict[str, float]:
        """Fiber mode parameters by normalized name, in API-defined units."""
        return self._get_parameters(True)

    @fiber_parameters.setter
    def fiber_parameters(self, value: _TY_PARAMETERS):
        self._set_parameters(value, True)

    @property
    def start_surf(self) -> Surface | Literal["entrance_pupil"]:
        """Starting surface, or ``"entrance_pupil"``."""
        return cast(Surface | Literal["entrance_pupil"], self.settings_view.start_surf)

    @start_surf.setter
    def start_surf(self, value: Surface | str | int):
        self.settings_view.start_surf = value

    @property
    def end_surf(self) -> Surface:
        """Surface just after which propagation terminates."""
        return cast(Surface, self.settings_view.end_surf)

    @end_surf.setter
    def end_surf(self, value: Surface | str | int):
        self.settings_view.end_surf = value

    @property
    def field(self) -> Field:
        """Field defining the chief ray and initial beam alignment."""
        return cast(Field, self.settings_view.field)

    @field.setter
    def field(self, value: Field | str | int):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Single wavelength used for propagation."""
        return cast(Wavelength, self.settings_view.wave)

    @wave.setter
    def wave(self, value: Wavelength | str | int):
        self.settings_view.wave = value

    @property
    def beam_type(self) -> _TY_BEAM:
        """Type of the initial beam; changing it changes available parameters."""
        return cast(_TY_BEAM, self.settings_view.beam_type)

    @beam_type.setter
    def beam_type(self, value: _TY_BEAM):
        self.settings_view.beam_type = value
        logdetail(logger, "Beam type set to '%s', available file names: %s", value, self.get_beam_files())

    @property
    def fiber_type(self) -> _TY_FIBER:
        """Type of the receiving fiber mode."""
        return cast(_TY_FIBER, self.settings_view.fiber_type)

    @fiber_type.setter
    def fiber_type(self, value: _TY_FIBER):
        self.settings_view.fiber_type = value
        logdetail(logger, "Fiber type set to '%s', available file names: %s", value, self.get_fiber_files())

    @property
    def data_type(self) -> _TY_DATA:
        """Irradiance, phase, or final-surface transfer data."""
        return cast(_TY_DATA, self.settings_view.data_type)

    @data_type.setter
    def data_type(self, value: _TY_DATA):
        self.settings_view.data_type = value

    @property
    def x_width(self) -> RealQuantityTy:
        """Initial X extent of the beam array, in lens units."""
        return cast(RealQuantityTy, self.settings_view.x_width)

    @x_width.setter
    def x_width(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.x_width = value

    @property
    def y_width(self) -> RealQuantityTy:
        """Initial Y extent of the beam array, in lens units."""
        return cast(RealQuantityTy, self.settings_view.y_width)

    @y_width.setter
    def y_width(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.y_width = value

    @property
    def surface_to_beam(self) -> RealQuantityTy:
        """Distance from the starting surface to the initial beam, in lens units."""
        return cast(RealQuantityTy, self.settings_view.surface_to_beam)

    @surface_to_beam.setter
    def surface_to_beam(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.surface_to_beam = value

    @property
    def use_pol(self) -> bool:
        """Whether to propagate polarization components."""
        return bool(self.settings_view.use_pol)

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def separate_xy(self) -> bool:
        """Whether to propagate X and Y independently for astigmatic beams."""
        return bool(self.settings_view.separate_xy)

    @separate_xy.setter
    def separate_xy(self, value: bool):
        self.settings_view.separate_xy = value

    @property
    def compute_fiber_coupling(self) -> bool:
        """Whether to compute the overlap with the receiving fiber mode."""
        return bool(self.settings_view.compute_fiber_coupling)

    @compute_fiber_coupling.setter
    def compute_fiber_coupling(self, value: bool):
        self.settings_view.compute_fiber_coupling = value

    @property
    def use_disk_storage(self) -> bool:
        """Whether to trade execution speed for reduced memory usage."""
        return bool(self.settings_view.use_disk_storage)

    @use_disk_storage.setter
    def use_disk_storage(self, value: bool):
        self.settings_view.use_disk_storage = value

    @property
    def beam_file(self) -> str:
        """Filename defining an input beam; setters validate names or paths in POP input folders."""
        return str(self.settings_view.beam_file)

    @beam_file.setter
    def beam_file(self, value: str | Path):
        self.settings_view.beam_file = value

    @property
    def fiber_file(self) -> str:
        """Filename defining a receiving mode; setters validate names or paths in POP input folders."""
        return str(self.settings_view.fiber_file)

    @fiber_file.setter
    def fiber_file(self, value: str | Path):
        self.settings_view.fiber_file = value

    @property
    def total_power(self) -> RealQuantityTy:
        """Initial beam power in system source units."""
        return self.settings_view.total_power

    @total_power.setter
    def total_power(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.total_power = value

    @property
    def peak_irradiance(self) -> RealQuantityTy:
        """Initial peak irradiance in source-power units per square lens unit."""
        return self.settings_view.peak_irradiance

    @peak_irradiance.setter
    def peak_irradiance(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.peak_irradiance = value

    @property
    def use_total_power(self) -> bool:
        """Whether initial beam normalization uses total power."""
        return bool(self.settings_view.use_total_power)

    @use_total_power.setter
    def use_total_power(self, value: bool):
        self.settings_view.use_total_power = value

    @property
    def use_peak_irradiance(self) -> bool:
        """Whether initial beam normalization uses peak irradiance."""
        return bool(self.settings_view.use_peak_irradiance)

    @use_peak_irradiance.setter
    def use_peak_irradiance(self, value: bool):
        self.settings_view.use_peak_irradiance = value

    @property
    def projection(self) -> _TY_PROJECTION:
        """Projection of the output plane; ZBF files always use the beam plane."""
        return cast(_TY_PROJECTION, self.settings_view.projection)

    @projection.setter
    def projection(self, value: _TY_PROJECTION):
        self.settings_view.projection = value

    @property
    def zoom(self) -> Literal[1, 2, 4, 8, 16]:
        """Native display zoom factor."""
        return cast(Literal[1, 2, 4, 8, 16], self.settings_view.zoom)

    @zoom.setter
    def zoom(self, value: Literal[1, 2, 4, 8, 16]):
        self.settings_view.zoom = value

    @property
    def zero_phase_level(self) -> float:
        """Relative irradiance below which phase is reported as zero."""
        return float(self.TheSettings.ZeroPhaseLevel)

    @zero_phase_level.setter
    def zero_phase_level(self, value: float):
        self.settings_view.zero_phase_level = value

    @property
    def save_output_beam(self) -> bool:
        """Whether to write the complex beam to a ZBF file."""
        return bool(self.settings_view.save_output_beam)

    @save_output_beam.setter
    def save_output_beam(self, value: bool):
        self.settings_view.save_output_beam = value

    @property
    def output_beam_file(self) -> str:
        """Output beam filename, stored by OpticStudio in its POP beamfiles folder."""
        return str(self.settings_view.output_beam_file)

    @output_beam_file.setter
    def output_beam_file(self, value: str | Path):
        self.settings_view.output_beam_file = value

    @property
    def save_beam_at_all_surfaces(self) -> bool:
        """Whether to save a separately suffixed beam file at each propagated surface."""
        return bool(self.settings_view.save_beam_at_all_surfaces)

    @save_beam_at_all_surfaces.setter
    def save_beam_at_all_surfaces(self, value: bool):
        self.settings_view.save_beam_at_all_surfaces = value

    @property
    def ignore_fiber_pol(self) -> bool:
        """Whether to treat the receiving fiber mode as unpolarized."""
        return bool(self.settings_view.ignore_fiber_pol)

    @ignore_fiber_pol.setter
    def ignore_fiber_pol(self, value: bool):
        self.settings_view.ignore_fiber_pol = value

    @property
    def fiber_position(self) -> Literal["chief_ray", "surface_vertex"]:
        """Reference position of the receiving fiber mode."""
        return cast(Literal["chief_ray", "surface_vertex"], self.settings_view.fiber_position)

    @fiber_position.setter
    def fiber_position(self, value: Literal["chief_ray", "surface_vertex"]):
        self.settings_view.fiber_position = value

    @property
    def fiber_tilt_about_x(self) -> RealQuantityTy:
        """Fiber mode tilt about X, in degrees."""
        return self.settings_view.fiber_tilt_about_x

    @fiber_tilt_about_x.setter
    def fiber_tilt_about_x(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.fiber_tilt_about_x = value

    @property
    def fiber_tilt_about_y(self) -> RealQuantityTy:
        """Fiber mode tilt about Y, in degrees."""
        return self.settings_view.fiber_tilt_about_y

    @fiber_tilt_about_y.setter
    def fiber_tilt_about_y(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.fiber_tilt_about_y = value

    def auto_calculate_beam_sampling(self):
        """Calculate initial array widths using the native automatic calculation."""
        if self._extended_sampling:
            nx, ny = self.x_sampling, self.y_sampling
            beam_parameters = self.beam_parameters
            if (waist_x := beam_parameters.get("waist_x")) and (waist_y := beam_parameters.get("waist_y")):
                self.settings_view.unlock("x_width", "y_width")
                self.x_width = waist_x * math.sqrt(math.pi * nx)
                self.y_width = waist_y * math.sqrt(math.pi * ny)
            else:
                raise ValueError(
                    "Cannot auto-calculate array widths in high-sampling mode without beam waist parameters."
                )
        else:
            self.TheSettings.AutoCalculateBeamSampling()

    def read_power_from_file(self) -> RealQuantityTy:
        """Read total power and peak irradiance from the selected input beam file.

        Returns
        -------
        pint.Quantity
            The total power if :attr:`.PhysicalOpticsPropagationAnalysis.use_total_power` is True,
            otherwise the peak irradiance.
        """
        self.TheSettings.ReadPowerFromFile()
        return self.total_power if self.use_total_power else self.peak_irradiance

    def get_beam_files(self, beam_type: Literal["file", "dll", "multimode"] | None = None) -> tuple[str, ...]:
        """Return files available for the given input beam type.

        Parameters
        ----------
        beam_type : {"file", "dll", "multimode"} | None
            The type of input beam to query.

            Default: None, which uses the current beam type.

        Returns
        -------
        tuple[str, ...]
            A tuple of available beam file names for the specified beam type.
        """
        prev_beam_type = self.beam_type
        if beam_type is not None:
            self.beam_type = beam_type
        try:
            files = tuple(str(name) for name in self.TheSettings.GetBeamTypeFiles())
        finally:
            if beam_type is not None:
                self.beam_type = prev_beam_type
        return files

    def get_fiber_files(self, fiber_type: Literal["file", "dll"] | None = None) -> tuple[str, ...]:
        """Return files available for the given receiving fiber type.

        Parameters
        ----------
        fiber_type : {"file", "dll"} | None
            The type of receiving fiber to query.

            Default: None, which uses the current fiber type.

        Returns
        -------
        tuple[str, ...]
            A tuple of available fiber file names for the specified fiber type.
        """
        prev_fiber_type = self.fiber_type
        if fiber_type is not None:
            self.fiber_type = fiber_type
        try:
            files = tuple(str(name) for name in self.TheSettings.GetFiberTypeFiles())
        finally:
            if fiber_type is not None:
                self.fiber_type = prev_fiber_type
        return files

    def _run_high_sampling(self, show_progress: bool):
        from ..launcher import get_zos

        zos = get_zos()
        self._cache_settings()
        logger.info(
            "Running high-sampling POP (%dx%d) on system '%s'",
            self.x_sampling,
            self.y_sampling,
            self.opsys.name,
        )
        if show_progress:
            logger.warning("ZOS-API does not support active progress reporting for high-sampling POP.")
        if self.settings_view.save_output_beam and not self.settings_view.output_beam_file:
            raise ValueError("Saving a POP output beam requires a nonempty output_beam_file.")
        with TemporaryDirectory(prefix="pyzemax_pop_") as tmp:
            cfg, text_file = Path(tmp) / "pop.cfg", Path(tmp) / "pop.txt"
            if not self.TheSettings.SaveTo(str(cfg)):
                raise RuntimeError(f"Could not save high-sampling POP settings to '{cfg}'.")
            duration, status = timed_op(
                lambda: self.opsys.TheSystem.Analyses.RunHighSamplingPOP(
                    str(cfg),
                    get_zosapi_symbol(f"Analysis.POPSampling.S_{self.x_sampling}"),
                    get_zosapi_symbol(f"Analysis.POPSampling.S_{self.y_sampling}"),
                    str(text_file),
                    self.settings_view.output_beam_file if self.settings_view.save_output_beam else "",
                    self.settings_view.save_beam_at_all_surfaces,
                )
            )
            if status is None or status.ErrorCode != zos.ZOSAPI.Analysis.ErrorType.Success:
                message = status.Text if status is not None else "No execution status was returned."
                raise RuntimeError(f"High-sampling POP failed on system '{self.opsys.name}': {message}")
            if not text_file.is_file():
                raise RuntimeError("High-sampling POP did not produce its requested text results.")
            text = _read_pop_text(text_file)
        logger.info(f"High-sampling POP on system '{self.opsys.name}' completed in {duration:.3f~#P}")
        meta = BaseExecMetadata(
            zos_version=zos.version,
            zos_license=zos.license_type.name,
            lens_file=self.opsys.filepath,
            system_title=self.opsys.title,
            system_author=self.opsys.author,
            system_descr=self.opsys.description,
            exec_time=duration,
        )
        return text, meta

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["gaussian_waist"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["gaussian_angle"],
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["gaussian_size_angle"],
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["top_hat"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["file"],
        beam_file: str | Path | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["dll"],
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["multimode"],
        beam_file: str | Path | None = None,
        seed: int | None = None,
        scale: float | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        beam_type: Literal["astigmatic_gaussian"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @overload
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> PhysicalOpticsPropagationOutput: ...

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        seed: int | None = None,
        scale: float | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> PhysicalOpticsPropagationOutput:
        """Execute the Physical Optics Propagation analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API does not support
            active progress reporting for POP; enabling this logs a warning.

            Default: False

        start_surf : :class:`.Surface` | str | int
            Surface at which propagation starts.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.front_surface``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string ``"entrance_pupil"`` to start at the entrance pupil

            Default: None, such that the current value of this setting is used.

        end_surf : :class:`.Surface` | str | int
            Surface just after which propagation terminates.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, such that the current value of this setting is used.

        field : :class:`.Field` | str | int
            Field whose chief ray aligns the initial beam.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        wave : :class:`.Wavelength` | str | int
            Propagation wavelength of the beam.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Default: None, such that the current value of this setting is used.

        surface_to_beam : :class:`pint.Quantity` | float | int | str
            Distance from the starting surface to the initial beam position.

            Negative distances place the beam to the left of the starting surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        use_pol : bool
            Whether to propagate X and Y polarization components. An input
            beam file can also determine the polarization state. Unpolarized
            input can produce zero phase even when this option is enabled.

            Default: None, such that the current value of this setting is used.

        separate_xy : bool
            Whether to propagate X and Y independently, for example for
            astigmatic beams or cylindrical optics.

            Default: None, such that the current value of this setting is used.

        use_disk_storage : bool
            Whether to use disk storage to reduce memory requirements, at
            the cost of slower propagation.

            Default: None, such that the current value of this setting is used.

        beam_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "multimode", "astigmatic_gaussian"}
            Initial beam distribution. The selected type determines the
            available beam parameters.

            Default: None, such that the current value of this setting is used.

        beam_file : str | pathlib.Path
            Beam, DLL, or multimode filename for the selected beam type.
            See :meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files`.

            Default: None, such that the current value of this setting is used.

        beam_parameters : Mapping[str | int, float]
            Dynamic DLL beam parameters only. Keys are DLL-defined names or
            zero-based indices, and values use the DLL's native units. Built-in
            beam types use the individual named beam arguments instead.

            Default: None, such that the current value of this setting is used.

        x_sampling : int | str
            Number of X samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, such that the current value of this setting is used.

        y_sampling : int | str
            Number of Y samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, such that the current value of this setting is used.

        x_width : :class:`pint.Quantity` | float | int | str
            Positive initial X extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        y_width : :class:`pint.Quantity` | float | int | str
            Positive initial Y extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        use_total_power : bool
            Whether to normalize the initial beam by total power rather
            than peak irradiance.

            Default: None, such that the current value of this setting is used.

        total_power : :class:`pint.Quantity` | float | int | str
            Initial beam power in system source units, used when ``use_total_power`` is enabled.

            Quantities are converted to system source units; bare numbers use those units.

            Default: None, such that the current value of this setting is used.

        use_peak_irradiance : bool
            Whether to normalize the initial beam by peak irradiance
            rather than total power.

            Default: None, such that the current value of this setting is used.

        peak_irradiance : :class:`pint.Quantity` | float | int | str
            Initial peak irradiance in source-power units per square lens
            unit, used when ``use_peak_irradiance`` is enabled. The detector-analysis
            area-unit setting does not change POP irradiance units.

            Quantities are converted to source-power units per square lens unit;
            bare numbers use those units.

            Default: None, such that the current value of this setting is used.

        data_type : {"irradiance", "ex_irradiance", "ey_irradiance", "phase", "ex_phase", "ey_phase", "transfer_magnitude", "transfer_phase"}
            Data to calculate. Phase is in radians relative to the pilot-beam
            reference plane or sphere, not absolute optical path. Transfer
            magnitude and phase describe the final surface only.

            Default: None, such that the current value of this setting is used.

        projection : {"along_beam", "along_normal", "along_local_z"}
            Viewing direction for the output plane. Saved ZBF beam files
            always use the plane normal to the beam.

            Default: None, such that the current value of this setting is used.

        zoom : {1, 2, 4, 8, 16}
            Native display magnification. Use 1 for no zoom.

            Default: None, such that the current value of this setting is used.

        zero_phase_level : float
            Relative irradiance threshold below which phase is set to zero
            to suppress meaningless phase values in low-irradiance regions.

            Default: None, such that the current value of this setting is used.

        save_output_beam : bool
            Whether to save the complex beam at the end surface. A nonempty
            ``output_beam_file`` is required when enabled.

            Default: None, such that the current value of this setting is used.

        output_beam_file : str | pathlib.Path
            Output beam filename, not a directory or full path. OpticStudio
            writes user-requested files in its POP beamfiles folder. These
            files remain after the run and are not removed by the wrapper.

            Default: None, such that the current value of this setting is used.

        save_beam_at_all_surfaces : bool
            Whether to save surface-suffixed beam files at each propagated
            surface. Requires ``save_output_beam`` and ``output_beam_file``.

            Default: None, such that the current value of this setting is used.

        compute_fiber_coupling : bool
            Whether to calculate the overlap integral with the receiving mode
            and report system, receiver, and combined coupling efficiencies.

            Default: None, such that the current value of this setting is used.

        ignore_fiber_pol : bool
            Whether to treat the receiving mode as unpolarized, even if the
            propagated beam is polarized.

            Default: None, such that the current value of this setting is used.

        fiber_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "astigmatic_gaussian"}
            Receiving mode distribution, which determines the available parameters.

            Default: None, such that the current value of this setting is used.

        fiber_file : str | pathlib.Path
            Data or DLL filename defining the receiving mode for the selected
            fiber type. See :meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files`.

            Default: None, such that the current value of this setting is used.

        fiber_parameters : Mapping[str | int, float]
            Receiving mode parameters in the selected type's API-defined
            units. Keys accept normalized names, native names, or zero-based
            indices. Only supplied values are changed, after applying the
            fiber type and file.

            Default: None, such that the current value of this setting is used.

        fiber_position : {"chief_ray", "surface_vertex"}
            Reference position of the receiving fiber mode.

            Default: None, such that the current value of this setting is used.

        fiber_tilt_about_x : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about X relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        fiber_tilt_about_y : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about Y relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic beams, or X half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic beams, or Y half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        decenter_x : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        decenter_y : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: None, such that the current value of this setting is used.

        order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: None, such that the current value of this setting is used.

        angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, such that the current value of this setting is used.

        size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        seed : int
            Integer seed for the multimode beam's random-number generator.

            Default: None, such that the current value of this setting is used.

        scale : float
            Dimensionless multimode transverse scale factor. Zero leaves the beam file's transverse dimensions
            unchanged.

            Default: None, such that the current value of this setting is used.

        waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.PhysicalOpticsPropagationOutput`
            Owned grid, cached text, and available beam, fiber-coupling, and
            pilot-beam data. Parsed results remain usable after closing the analysis.

        Notes
        -----
        High-sampling output has the precision of the native text export and
        does not have a ``TheResults`` handle. Large grids can require substantial
        memory, execution time, and temporary disk space. Extended sampling
        settings can be exported as JSON, but not as an ordinary CFG file.
        """
        if int(self.TheSettings.ShowAs) > 5:
            logger.warning(
                "The POP ShowAs modes (CrossX, CrossY, Encircled, Ensquared, EnslittedX, EnslittedY) are not "
                "yet supported by this class, defaulting to FalseColor to ensure grid-based output.",
            )
            self.TheSettings.ShowAs = get_zosapi_symbol("Analysis.PhysicalOptics.POPShowAsTypes.FalseColor")
        if int(self.TheSettings.LogScale) != 0:
            logger.warning(
                "Resetting LogScale setting to 'Linear'. To retrieve results with a logarithmic scale, simply "
                "apply the corresponding NumPy operation to the retrieved data. For example, `np.log10(out.z)`, "
                "where `out` is the returned `PhysicalOpticsPropagationOutput` object from this method."
            )
            self.TheSettings.LogScale = get_zosapi_symbol("Analysis.PhysicalOptics.POPScaleTypes.Linear")

        with self.temp_settings(
            lock=True,
            **filter_none_to_dict(
                start_surf=start_surf,
                end_surf=end_surf,
                field=field,
                wave=wave,
                surface_to_beam=surface_to_beam,
                use_pol=use_pol,
                separate_xy=separate_xy,
                use_disk_storage=use_disk_storage,
                beam_type=beam_type,
                beam_file=beam_file,
                beam_parameters=beam_parameters,
                waist_x=waist_x,
                waist_y=waist_y,
                decenter_x=decenter_x,
                decenter_y=decenter_y,
                aperture_x=aperture_x,
                aperture_y=aperture_y,
                order_x=order_x,
                order_y=order_y,
                angle_x=angle_x,
                angle_y=angle_y,
                size_x=size_x,
                size_y=size_y,
                seed=seed,
                scale=scale,
                waist_position_x=waist_position_x,
                waist_position_y=waist_position_y,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                x_width=x_width,
                y_width=y_width,
                use_total_power=use_total_power,
                total_power=total_power,
                use_peak_irradiance=use_peak_irradiance,
                peak_irradiance=peak_irradiance,
                data_type=data_type,
                projection=projection,
                zoom=zoom,
                zero_phase_level=zero_phase_level,
                save_output_beam=save_output_beam,
                output_beam_file=output_beam_file,
                save_beam_at_all_surfaces=save_beam_at_all_surfaces,
                compute_fiber_coupling=compute_fiber_coupling,
                ignore_fiber_pol=ignore_fiber_pol,
                fiber_type=fiber_type,
                fiber_file=fiber_file,
                fiber_parameters=fiber_parameters,
                fiber_position=fiber_position,
                fiber_tilt_about_x=fiber_tilt_about_x,
                fiber_tilt_about_y=fiber_tilt_about_y,
            ),
        ):
            if self.save_output_beam and not self.output_beam_file.strip():
                raise ValueError("Saving a POP output beam requires a nonempty output_beam_file.")
            high_sampling = max(self.x_sampling, self.y_sampling) > 16384
            if high_sampling:
                text, base_meta = self._run_high_sampling(show_progress)
                results = None
            else:
                results, base_meta = self._base_run(show_progress=show_progress)
                with TemporaryDirectory(prefix="pyzemax_pop_") as tmp:
                    text_file = Path(tmp) / "pop.txt"
                    if not results.GetTextFile(str(text_file)):
                        raise RuntimeError("Could not export POP text results.")
                    text = _read_pop_text(text_file)
            settings = self.get_last_settings()
            start = settings["start_surf"]
            meta = PhysicalOpticsPropagationExecMetadata(
                **base_meta.asdict(),
                start_surf=start if isinstance(start, str) else start.get_basic_info(),
                end_surf=settings["end_surf"].get_basic_info(),
                field={settings["field"].name: settings["field"].getdata()},
                wave={settings["wave"].name: settings["wave"].getdata()},
                x_sampling=settings["x_sampling"],
                y_sampling=settings["y_sampling"],
                beam_type=settings["beam_type"],
                data_type=settings["data_type"],
                beam_parameters=settings["beam_parameters"],
                fiber_parameters=settings["fiber_parameters"] if settings["compute_fiber_coupling"] else None,
                fiber_type=settings["fiber_type"] if settings["compute_fiber_coupling"] else None,
                projection=settings["projection"],
                x_width=settings["x_width"],
                y_width=settings["y_width"],
                surface_to_beam=settings["surface_to_beam"],
                used_pol=settings["use_pol"],
                separate_xy=settings["separate_xy"],
                lens_units=self.opsys.lens_units,
                power_units=self.opsys.system_data.units.source_units,
                irradiance_units=Unit(
                    f"({self.opsys.system_data.units.source_units}) / ({self.opsys.lens_units}) ** 2"
                ),
            )
            return PhysicalOpticsPropagationOutput(results, meta, text=text, name=name)

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_waist"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_angle"],
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_size_angle"],
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["top_hat"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["file"],
        beam_file: str | Path | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["dll"],
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["multimode"],
        beam_file: str | Path | None = None,
        seed: int | None = None,
        scale: float | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["astigmatic_gaussian"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    @overload
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> ConfigSettingsView: ...

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        seed: int | None = None,
        scale: float | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Physical Optics Propagation analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If True,
            all settings supplied in this call are locked. See :meth:`.Task.settings`.

            Default: False

        start_surf : :class:`.Surface` | str | int
            Surface at which propagation starts.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.front_surface``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string ``"entrance_pupil"`` to start at the entrance pupil

            Default: None, meaning this setting is not updated.

        end_surf : :class:`.Surface` | str | int
            Surface just after which propagation terminates.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        field : :class:`.Field` | str | int
            Field whose chief ray aligns the initial beam.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Only one field can be specified; ``"all"`` is not supported.

            Default: None, meaning this setting is not updated.

        wave : :class:`.Wavelength` | str | int
            Propagation wavelength of the beam.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Only one wavelength can be specified; ``"all"`` is not supported.

            Default: None, meaning this setting is not updated.

        surface_to_beam : :class:`pint.Quantity` | float | int | str
            Distance from the starting surface to the initial beam position.

            Negative distances place the beam to the left of the starting surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        use_pol : bool
            Whether to propagate X and Y polarization components. An input
            beam file can also determine the polarization state. Unpolarized
            input can produce zero phase even when this option is enabled.

            Default: None, meaning this setting is not updated.

        separate_xy : bool
            Whether to propagate X and Y independently, for example for
            astigmatic beams or cylindrical optics.

            Default: None, meaning this setting is not updated.

        use_disk_storage : bool
            Whether to use disk storage to reduce memory requirements, at
            the cost of slower propagation.

            Default: None, meaning this setting is not updated.

        beam_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "multimode", "astigmatic_gaussian"}
            Initial beam distribution. The selected type determines the
            available beam parameters.

            Default: None, meaning this setting is not updated.

        beam_file : str | pathlib.Path
            Beam, DLL, or multimode filename for the selected beam type.
            See :meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files`.

            Default: None, meaning this setting is not updated.

        beam_parameters : Mapping[str | int, float]
            Dynamic DLL beam parameters only. Keys are DLL-defined names or
            zero-based indices, and values use the DLL's native units. Built-in
            beam types use the individual named beam arguments instead.

            Default: None, meaning this setting is not updated.

        x_sampling : int | str
            Number of X samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, meaning this setting is not updated.

        y_sampling : int | str
            Number of Y samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, meaning this setting is not updated.

        x_width : :class:`pint.Quantity` | float | int | str
            Positive initial X extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        y_width : :class:`pint.Quantity` | float | int | str
            Positive initial Y extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        use_total_power : bool
            Whether to normalize the initial beam by total power rather
            than peak irradiance.

            Default: None, meaning this setting is not updated.

        total_power : :class:`pint.Quantity` | float | int | str
            Initial beam power in system source units, used when ``use_total_power`` is enabled.

            Quantities are converted to system source units; bare numbers use those units.

            Default: None, meaning this setting is not updated.

        use_peak_irradiance : bool
            Whether to normalize the initial beam by peak irradiance
            rather than total power.

            Default: None, meaning this setting is not updated.

        peak_irradiance : :class:`pint.Quantity` | float | int | str
            Initial peak irradiance in source-power units per square lens
            unit, used when ``use_peak_irradiance`` is enabled. The detector-analysis
            area-unit setting does not change POP irradiance units.

            Quantities are converted to source-power units per square lens unit;
            bare numbers use those units.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "ex_irradiance", "ey_irradiance", "phase", "ex_phase", "ey_phase", "transfer_magnitude", "transfer_phase"}
            Data to calculate. Phase is in radians relative to the pilot-beam
            reference plane or sphere, not absolute optical path. Transfer
            magnitude and phase describe the final surface only.

            Default: None, meaning this setting is not updated.

        projection : {"along_beam", "along_normal", "along_local_z"}
            Viewing direction for the output plane. Saved ZBF beam files
            always use the plane normal to the beam.

            Default: None, meaning this setting is not updated.

        zoom : {1, 2, 4, 8, 16}
            Native display magnification. Use 1 for no zoom.

            Default: None, meaning this setting is not updated.

        zero_phase_level : float
            Relative irradiance threshold below which phase is set to zero
            to suppress meaningless phase values in low-irradiance regions.

            Default: None, meaning this setting is not updated.

        save_output_beam : bool
            Whether to save the complex beam at the end surface. A nonempty
            ``output_beam_file`` is required when enabled.

            Default: None, meaning this setting is not updated.

        output_beam_file : str | pathlib.Path
            Output beam filename, not a directory or full path. OpticStudio
            writes user-requested files in its POP beamfiles folder. These
            files remain after the run and are not removed by the wrapper.

            Default: None, meaning this setting is not updated.

        save_beam_at_all_surfaces : bool
            Whether to save surface-suffixed beam files at each propagated
            surface. Requires ``save_output_beam`` and ``output_beam_file``.

            Default: None, meaning this setting is not updated.

        compute_fiber_coupling : bool
            Whether to calculate the overlap integral with the receiving mode
            and report system, receiver, and combined coupling efficiencies.

            Default: None, meaning this setting is not updated.

        ignore_fiber_pol : bool
            Whether to treat the receiving mode as unpolarized, even if the
            propagated beam is polarized.

            Default: None, meaning this setting is not updated.

        fiber_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "astigmatic_gaussian"}
            Receiving mode distribution, which determines the available parameters.

            Default: None, meaning this setting is not updated.

        fiber_file : str | pathlib.Path
            Data or DLL filename defining the receiving mode for the selected
            fiber type. See :meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files`.

            Default: None, meaning this setting is not updated.

        fiber_parameters : Mapping[str | int, float]
            Receiving mode parameters in the selected type's API-defined
            units. Keys accept normalized names, native names, or zero-based
            indices. Only supplied values are changed, after applying the
            fiber type and file.

            Default: None, meaning this setting is not updated.

        fiber_position : {"chief_ray", "surface_vertex"}
            Reference position of the receiving fiber mode.

            Default: None, meaning this setting is not updated.

        fiber_tilt_about_x : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about X relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        fiber_tilt_about_y : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about Y relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic beams, or X half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic beams, or Y half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        decenter_x : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        decenter_y : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: None, meaning this setting is not updated.

        order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: None, meaning this setting is not updated.

        angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        seed : int
            Integer seed for the multimode beam's random-number generator.

            Default: None, meaning this setting is not updated.

        scale : float
            Dimensionless multimode transverse scale factor. Zero leaves the beam file's transverse dimensions
            unchanged.

            Default: None, meaning this setting is not updated.

        waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A readable and writable view of the underlying settings.
        """
        super().settings(
            lock=lock,
            **filter_none_to_dict(
                start_surf=start_surf,
                end_surf=end_surf,
                field=field,
                wave=wave,
                surface_to_beam=surface_to_beam,
                use_pol=use_pol,
                separate_xy=separate_xy,
                use_disk_storage=use_disk_storage,
                beam_type=beam_type,
                beam_file=beam_file,
                beam_parameters=self._prepare_beam_parameters(
                    beam_type,
                    beam_parameters,
                    waist_x=waist_x,
                    waist_y=waist_y,
                    decenter_x=decenter_x,
                    decenter_y=decenter_y,
                    aperture_x=aperture_x,
                    aperture_y=aperture_y,
                    order_x=order_x,
                    order_y=order_y,
                    angle_x=angle_x,
                    angle_y=angle_y,
                    size_x=size_x,
                    size_y=size_y,
                    seed=seed,
                    scale=scale,
                    waist_position_x=waist_position_x,
                    waist_position_y=waist_position_y,
                ),
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                x_width=x_width,
                y_width=y_width,
                use_total_power=use_total_power,
                total_power=total_power,
                use_peak_irradiance=use_peak_irradiance,
                peak_irradiance=peak_irradiance,
                data_type=data_type,
                projection=projection,
                zoom=zoom,
                zero_phase_level=zero_phase_level,
                save_output_beam=save_output_beam,
                output_beam_file=output_beam_file,
                save_beam_at_all_surfaces=save_beam_at_all_surfaces,
                compute_fiber_coupling=compute_fiber_coupling,
                ignore_fiber_pol=ignore_fiber_pol,
                fiber_type=fiber_type,
                fiber_file=fiber_file,
                fiber_parameters=fiber_parameters,
                fiber_position=fiber_position,
                fiber_tilt_about_x=fiber_tilt_about_x,
                fiber_tilt_about_y=fiber_tilt_about_y,
            ),
        )
        if x_width == "auto" or y_width == "auto":
            prev_x_width = self.x_width
            prev_y_width = self.y_width
            self.auto_calculate_beam_sampling()
            if x_width is not None and x_width != "auto":
                self.x_width = prev_x_width
            if y_width is not None and y_width != "auto":
                self.y_width = prev_y_width
        return self.settings_view

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_waist"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_angle"],
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["gaussian_size_angle"],
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["top_hat"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["file"],
        beam_file: str | Path | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["dll"],
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["multimode"],
        beam_file: str | Path | None = None,
        seed: int | None = None,
        scale: float | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        beam_type: Literal["astigmatic_gaussian"],
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @overload
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
    ) -> AbstractContextManager[ConfigSettingsView]: ...

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        *,
        start_surf: Surface | str | int | None = None,
        end_surf: Surface | str | int | None = None,
        field: Field | str | int | None = None,
        wave: Wavelength | str | int | None = None,
        surface_to_beam: ConvertableToRealScalarQuantityTy | None = None,
        use_pol: bool | None = None,
        separate_xy: bool | None = None,
        use_disk_storage: bool | None = None,
        beam_type: _TY_BEAM | None = None,
        beam_file: str | Path | None = None,
        beam_parameters: _TY_PARAMETERS | None = None,
        x_sampling: int | str | None = None,
        y_sampling: int | str | None = None,
        x_width: ConvertableToRealScalarQuantityTy | None = None,
        y_width: ConvertableToRealScalarQuantityTy | None = None,
        use_total_power: bool | None = None,
        total_power: ConvertableToRealScalarQuantityTy | None = None,
        use_peak_irradiance: bool | None = None,
        peak_irradiance: ConvertableToRealScalarQuantityTy | None = None,
        data_type: _TY_DATA | None = None,
        projection: _TY_PROJECTION | None = None,
        zoom: Literal[1, 2, 4, 8, 16] | None = None,
        zero_phase_level: float | None = None,
        save_output_beam: bool | None = None,
        output_beam_file: str | Path | None = None,
        save_beam_at_all_surfaces: bool | None = None,
        compute_fiber_coupling: bool | None = None,
        ignore_fiber_pol: bool | None = None,
        fiber_type: _TY_FIBER | None = None,
        fiber_file: str | Path | None = None,
        fiber_parameters: _TY_PARAMETERS | None = None,
        fiber_position: Literal["chief_ray", "surface_vertex"] | None = None,
        fiber_tilt_about_x: ConvertableToRealScalarQuantityTy | None = None,
        fiber_tilt_about_y: ConvertableToRealScalarQuantityTy | None = None,
        waist_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_y: ConvertableToRealScalarQuantityTy | None = None,
        decenter_x: ConvertableToRealScalarQuantityTy | None = None,
        decenter_y: ConvertableToRealScalarQuantityTy | None = None,
        aperture_x: ConvertableToRealScalarQuantityTy | None = None,
        aperture_y: ConvertableToRealScalarQuantityTy | None = None,
        order_x: int | None = None,
        order_y: int | None = None,
        angle_x: ConvertableToRealScalarQuantityTy | None = None,
        angle_y: ConvertableToRealScalarQuantityTy | None = None,
        size_x: ConvertableToRealScalarQuantityTy | None = None,
        size_y: ConvertableToRealScalarQuantityTy | None = None,
        seed: int | None = None,
        scale: float | None = None,
        waist_position_x: ConvertableToRealScalarQuantityTy | None = None,
        waist_position_y: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary Physical Optics Propagation settings in a context-managed scope.

        All settings are restored on exit, including after an exception. Any
        locks acquired within the scope are also released.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Flag, setting name, or sequence of setting names to lock. If True,
            all settings supplied in this call are locked for the scope.
            See :meth:`.Task.temp_settings`.

            Default: False

        start_surf : :class:`.Surface` | str | int
            Surface at which propagation starts.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.front_surface``)
                - a string representing the surface name (for example, "front")
                - an integer surface number (0-based indexing)
                - the string ``"entrance_pupil"`` to start at the entrance pupil

            Default: None, meaning this setting is not updated.

        end_surf : :class:`.Surface` | str | int
            Surface just after which propagation terminates.

            This can be given as:

                - a :class:`.Surface` instance directly (for example, ``opsys.image_surface``)
                - a string representing the surface name (for example, "image")
                - an integer surface number (0-based indexing)

            Default: None, meaning this setting is not updated.

        field : :class:`.Field` | str | int
            Field whose chief ray aligns the initial beam.

            This can be given as:

                - a :class:`.Field` instance directly (for example, ``opsys.fields.maximum_y``)
                - a string representing the field name (for example, "custom field name")
                - an integer field number (1-based indexing)

            Only one field can be specified; ``"all"`` is not supported.

            Default: None, meaning this setting is not updated.

        wave : :class:`.Wavelength` | str | int
            Propagation wavelength of the beam.

            This can be given as:

                - a :class:`.Wavelength` instance directly (for example, ``opsys.wavelengths.primary``)
                - a string representing the wavelength name (for example, "primary")
                - an integer wavelength number (1-based indexing)

            Only one wavelength can be specified; ``"all"`` is not supported.

            Default: None, meaning this setting is not updated.

        surface_to_beam : :class:`pint.Quantity` | float | int | str
            Distance from the starting surface to the initial beam position.

            Negative distances place the beam to the left of the starting surface.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        use_pol : bool
            Whether to propagate X and Y polarization components. An input
            beam file can also determine the polarization state. Unpolarized
            input can produce zero phase even when this option is enabled.

            Default: None, meaning this setting is not updated.

        separate_xy : bool
            Whether to propagate X and Y independently, for example for
            astigmatic beams or cylindrical optics.

            Default: None, meaning this setting is not updated.

        use_disk_storage : bool
            Whether to use disk storage to reduce memory requirements, at
            the cost of slower propagation.

            Default: None, meaning this setting is not updated.

        beam_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "multimode", "astigmatic_gaussian"}
            Initial beam distribution. The selected type determines the
            available beam parameters.

            Default: None, meaning this setting is not updated.

        beam_file : str | pathlib.Path
            Beam, DLL, or multimode filename for the selected beam type.
            See :meth:`.PhysicalOpticsPropagationAnalysis.get_beam_files`.

            Default: None, meaning this setting is not updated.

        beam_parameters : Mapping[str | int, float]
            Dynamic DLL beam parameters only. Keys are DLL-defined names or
            zero-based indices, and values use the DLL's native units. Built-in
            beam types use the individual named beam arguments instead.

            Default: None, meaning this setting is not updated.

        x_sampling : int | str
            Number of X samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, meaning this setting is not updated.

        y_sampling : int | str
            Number of Y samples, as a power of two from 32 through
            1,073,741,824. Accepts integers or strings such as ``"256"``. If either axis
            exceeds 16,384, execution automatically uses ``RunHighSamplingPOP``.

            Default: None, meaning this setting is not updated.

        x_width : :class:`pint.Quantity` | float | int | str
            Positive initial X extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        y_width : :class:`pint.Quantity` | float | int | str
            Positive initial Y extent of the beam array, not the beam waist.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        use_total_power : bool
            Whether to normalize the initial beam by total power rather
            than peak irradiance.

            Default: None, meaning this setting is not updated.

        total_power : :class:`pint.Quantity` | float | int | str
            Initial beam power in system source units, used when ``use_total_power`` is enabled.

            Quantities are converted to system source units; bare numbers use those units.

            Default: None, meaning this setting is not updated.

        use_peak_irradiance : bool
            Whether to normalize the initial beam by peak irradiance
            rather than total power.

            Default: None, meaning this setting is not updated.

        peak_irradiance : :class:`pint.Quantity` | float | int | str
            Initial peak irradiance in source-power units per square lens
            unit, used when ``use_peak_irradiance`` is enabled. The detector-analysis
            area-unit setting does not change POP irradiance units.

            Quantities are converted to source-power units per square lens unit;
            bare numbers use those units.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "ex_irradiance", "ey_irradiance", "phase", "ex_phase", "ey_phase", "transfer_magnitude", "transfer_phase"}
            Data to calculate. Phase is in radians relative to the pilot-beam
            reference plane or sphere, not absolute optical path. Transfer
            magnitude and phase describe the final surface only.

            Default: None, meaning this setting is not updated.

        projection : {"along_beam", "along_normal", "along_local_z"}
            Viewing direction for the output plane. Saved ZBF beam files
            always use the plane normal to the beam.

            Default: None, meaning this setting is not updated.

        zoom : {1, 2, 4, 8, 16}
            Native display magnification. Use 1 for no zoom.

            Default: None, meaning this setting is not updated.

        zero_phase_level : float
            Relative irradiance threshold below which phase is set to zero
            to suppress meaningless phase values in low-irradiance regions.

            Default: None, meaning this setting is not updated.

        save_output_beam : bool
            Whether to save the complex beam at the end surface. A nonempty
            ``output_beam_file`` is required when enabled.

            Default: None, meaning this setting is not updated.

        output_beam_file : str | pathlib.Path
            Output beam filename, not a directory or full path. OpticStudio
            writes user-requested files in its POP beamfiles folder. These
            files remain after the run and are not removed by the wrapper.

            Default: None, meaning this setting is not updated.

        save_beam_at_all_surfaces : bool
            Whether to save surface-suffixed beam files at each propagated
            surface. Requires ``save_output_beam`` and ``output_beam_file``.

            Default: None, meaning this setting is not updated.

        compute_fiber_coupling : bool
            Whether to calculate the overlap integral with the receiving mode
            and report system, receiver, and combined coupling efficiencies.

            Default: None, meaning this setting is not updated.

        ignore_fiber_pol : bool
            Whether to treat the receiving mode as unpolarized, even if the
            propagated beam is polarized.

            Default: None, meaning this setting is not updated.

        fiber_type : {"gaussian_waist", "gaussian_angle", "gaussian_size_angle", "top_hat", "file", "dll", "astigmatic_gaussian"}
            Receiving mode distribution, which determines the available parameters.

            Default: None, meaning this setting is not updated.

        fiber_file : str | pathlib.Path
            Data or DLL filename defining the receiving mode for the selected
            fiber type. See :meth:`.PhysicalOpticsPropagationAnalysis.get_fiber_files`.

            Default: None, meaning this setting is not updated.

        fiber_parameters : Mapping[str | int, float]
            Receiving mode parameters in the selected type's API-defined
            units. Keys accept normalized names, native names, or zero-based
            indices. Only supplied values are changed, after applying the
            fiber type and file.

            Default: None, meaning this setting is not updated.

        fiber_position : {"chief_ray", "surface_vertex"}
            Reference position of the receiving fiber mode.

            Default: None, meaning this setting is not updated.

        fiber_tilt_about_x : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about X relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        fiber_tilt_about_y : :class:`pint.Quantity` | float | int | str
            Receiving mode tilt about Y relative to the beam, in degrees.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        waist_x : :class:`pint.Quantity` | float | int | str
            X waist radius for Gaussian-waist or astigmatic beams, or X half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        waist_y : :class:`pint.Quantity` | float | int | str
            Y waist radius for Gaussian-waist or astigmatic beams, or Y half-width for top-hat beams.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        decenter_x : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along X.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        decenter_y : :class:`pint.Quantity` | float | int | str
            Initial beam decenter along Y.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        aperture_x : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along X. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        aperture_y : :class:`pint.Quantity` | float | int | str
            Gaussian-waist truncation aperture along Y. Zero disables truncation.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        order_x : int
            Gaussian-waist Hermite mode order along X. The fundamental mode has order zero.

            Default: None, meaning this setting is not updated.

        order_y : int
            Gaussian-waist Hermite mode order along Y. The fundamental mode has order zero.

            Default: None, meaning this setting is not updated.

        angle_x : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along X for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        angle_y : :class:`pint.Quantity` | float | int | str
            Far-field divergence half-angle in air along Y for Gaussian-angle and Gaussian-size-angle beams.

            If a value is specified without units, it is assumed to be in degrees.

            Default: None, meaning this setting is not updated.

        size_x : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along X, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        size_y : :class:`pint.Quantity` | float | int | str
            Initial Gaussian-size-angle beam radius along Y, not its waist radius.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        seed : int
            Integer seed for the multimode beam's random-number generator.

            Default: None, meaning this setting is not updated.

        scale : float
            Dimensionless multimode transverse scale factor. Zero leaves the beam file's transverse dimensions
            unchanged.

            Default: None, meaning this setting is not updated.

        waist_position_x : :class:`pint.Quantity` | float | int | str
            Astigmatic X-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        waist_position_y : :class:`pint.Quantity` | float | int | str
            Astigmatic Y-waist position relative to the initial beam. Negative positions place the waist to the left.

            If a value is specified without units, it is assumed to be in the :attr:`.OpticalSystem.lens_units`
            of the associated optical system.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        settings : :class:`.ConfigSettingsView`
            The settings view for use within the context-managed scope.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                start_surf=start_surf,
                end_surf=end_surf,
                field=field,
                wave=wave,
                surface_to_beam=surface_to_beam,
                use_pol=use_pol,
                separate_xy=separate_xy,
                use_disk_storage=use_disk_storage,
                beam_type=beam_type,
                beam_file=beam_file,
                beam_parameters=self._prepare_beam_parameters(
                    beam_type,
                    beam_parameters,
                    waist_x=waist_x,
                    waist_y=waist_y,
                    decenter_x=decenter_x,
                    decenter_y=decenter_y,
                    aperture_x=aperture_x,
                    aperture_y=aperture_y,
                    order_x=order_x,
                    order_y=order_y,
                    angle_x=angle_x,
                    angle_y=angle_y,
                    size_x=size_x,
                    size_y=size_y,
                    seed=seed,
                    scale=scale,
                    waist_position_x=waist_position_x,
                    waist_position_y=waist_position_y,
                ),
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                x_width=x_width,
                y_width=y_width,
                use_total_power=use_total_power,
                total_power=total_power,
                use_peak_irradiance=use_peak_irradiance,
                peak_irradiance=peak_irradiance,
                data_type=data_type,
                projection=projection,
                zoom=zoom,
                zero_phase_level=zero_phase_level,
                save_output_beam=save_output_beam,
                output_beam_file=output_beam_file,
                save_beam_at_all_surfaces=save_beam_at_all_surfaces,
                compute_fiber_coupling=compute_fiber_coupling,
                ignore_fiber_pol=ignore_fiber_pol,
                fiber_type=fiber_type,
                fiber_file=fiber_file,
                fiber_parameters=fiber_parameters,
                fiber_position=fiber_position,
                fiber_tilt_about_x=fiber_tilt_about_x,
                fiber_tilt_about_y=fiber_tilt_about_y,
            ),
        ):
            if x_width == "auto" or y_width == "auto":
                prev_x_width = self.x_width
                prev_y_width = self.y_width
                self.auto_calculate_beam_sampling()
                if x_width is not None and x_width != "auto":
                    self.x_width = prev_x_width
                if y_width is not None and y_width != "auto":
                    self.y_width = prev_y_width

            yield self.settings_view
