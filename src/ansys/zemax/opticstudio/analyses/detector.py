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

"""Detector-specific non-sequential Detector Viewer analyses."""

from abc import abstractmethod
from contextlib import contextmanager
import importlib
import logging
from numbers import Integral
from pathlib import Path
from typing import ClassVar, Generator, Generic, Iterable, Literal, Sequence, TypedDict, TypeVar, Unpack

from .. import Unit
from .._setting_info import _NscDetectorSettingInfo, _SettingInfo
from ..enums.analyses import AnalysisType
from ..nsc_objects import NscObject
from ..nsc_objects.detectors.polar import DetectorPolarObject
from ..nsc_objects.detectors.rectangle import DetectorColorObject, DetectorRectangleObject
from ..opsys import NscSystem, SeqSystem
from ..results.outputs.analyses.detector import (
    BaseDetectorViewerOutput,
    DetectorColorViewerOutput,
    DetectorPolarViewerOutput,
    DetectorRectangleViewerOutput,
    DetectorViewerExecMetadata,
)
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.net import getsettingsinterface
from ..utilities.refs import resolve_opsys
from .analysis import Analysis
from .nscmtf import _convert_zrd_file, _validate_zrd_file

logger = logging.getLogger(__name__)

_TY_RECTANGLE_DATA = Literal[
    "irradiance",
    "coherent irradiance",
    "phase",
    "intensity",
    "radiance position",
    "radiance angle",
]
_TY_COLOR_DATA = Literal["irradiance", "intensity"]
_TY_POLAR_DATA = Literal["intensity"]
_TY_MAP_DISPLAY = Literal["grey scale", "inverse grey scale", "false color", "inverse false color"]
_TY_COLOR_DISPLAY = Literal[
    "grey scale",
    "inverse grey scale",
    "false color",
    "inverse false color",
    "true color",
    "spectrum",
]
_TY_POLAR_DISPLAY = Literal[
    "grey scale",
    "inverse grey scale",
    "false color",
    "inverse false color",
    "true color",
    "directivity full",
    "directivity half",
]
_TY_MAP_SCALE = Literal["linear", "log 5", "log 10", "log 15"]
_TY_POLAR_SCALE = Literal["linear", "log 5", "log 10", "log 15", "normalized"]


class _CommonViewerOptions(TypedDict, total=False):
    smoothing: int | None
    plot_min: float | None
    plot_max: float | None
    zrd_file: str | Path | None
    ray_filter: str | None


class _ImageViewerOptions(_CommonViewerOptions, total=False):
    contrast: int | None
    output_file: str | Path | None
    suppress_frame: bool | None


class _RectangleViewerOptions(_ImageViewerOptions, total=False):
    data_type: _TY_RECTANGLE_DATA | None
    show_as: _TY_MAP_DISPLAY | None
    scale: _TY_MAP_SCALE | None


class _ColorViewerOptions(_ImageViewerOptions, total=False):
    data_type: _TY_COLOR_DATA | None
    show_as: _TY_COLOR_DISPLAY | None
    scale: _TY_MAP_SCALE | None


class _PolarViewerOptions(_CommonViewerOptions, total=False):
    data_type: _TY_POLAR_DATA | None
    show_as: _TY_POLAR_DISPLAY | None
    scale: _TY_POLAR_SCALE | None
    angle_list: Sequence[int] | None


class _LookupViewerOptions(_ImageViewerOptions, total=False):
    data_type: _TY_RECTANGLE_DATA | None
    show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY | None
    scale: _TY_POLAR_SCALE | None
    angle_list: Sequence[int] | None


_MAP_DISPLAY_FLAGS = {"grey scale": 0, "inverse grey scale": 1, "false color": 2, "inverse false color": 3}
_MAP_SCALE_FLAGS = {"linear": 0, "log 5": 1, "log 10": 2, "log 15": 3}
_DIRECTIVITY_SCALE_FLAGS = {"linear": 0, "normalized": 1}
_SUPPORTED_DETECTORS = (DetectorRectangleObject, DetectorColorObject, DetectorPolarObject)
T_Detector = TypeVar("T_Detector", DetectorRectangleObject, DetectorColorObject, DetectorPolarObject)
T_ViewerOutput = TypeVar("T_ViewerOutput", bound=BaseDetectorViewerOutput, covariant=True)


def _resolve_detector(opsys, detector=None, family=None):
    if not isinstance(opsys, NscSystem):
        raise TypeError("Detector Viewer requires a non-sequential optical system.")
    if detector is None:
        matches = (obj for obj in opsys if isinstance(obj, family or _SUPPORTED_DETECTORS))
        detector = next(matches, None)
        if detector is None:
            label = family.__name__ if family else "Rectangle, Color, or Polar"
            raise ValueError(f"No {label} detector is available in system '{opsys.name}'.")
    detector = _NscDetectorSettingInfo._validate_nsc_object(detector, opsys)
    if not isinstance(detector, family or _SUPPORTED_DETECTORS):
        label = family.__name__ if family else "Rectangle, Color, or Polar"
        raise ValueError(f"Expected a {label} detector; got {type(detector).__name__}.")
    return detector


class _FamilyDetectorSettingInfo(_NscDetectorSettingInfo):
    @staticmethod
    def _validate_nsc_object(obj, opsys_, *_):
        return _resolve_detector(opsys_, obj, _[0].owner._detector_type)

    @staticmethod
    def _convert_nsc_object(obj, opsys_, *_):
        obj = _NscDetectorSettingInfo._convert_nsc_object(obj, opsys_, *_)
        return _resolve_detector(opsys_, obj, _[0].owner._detector_type)


def _validate_database(value, opsys, *_):
    if value is None or value == "":
        return ""
    filepath = Path(_validate_zrd_file(value, opsys))
    if filepath.parent != opsys.filepath.parent.resolve():
        raise ValueError("Detector Viewer requires the ZRD file to be beside the optical system file.")
    # Absolute paths silently disable database filtering in the native viewer.
    return filepath.name


def _validate_output_file(value, *_):
    return str(Path(value).expanduser().resolve()) if value else ""


def _convert_output_file(value, *_):
    return Path(value) if value else None


def _validate_angle_list(value, *_):
    angles = tuple(value)
    if not 1 <= len(angles) <= 5 or any(
        not isinstance(angle, Integral) or not 0 <= int(angle) <= 360 for angle in angles
    ):
        raise ValueError("Expected one to five integer directivity angles between 0 and 360 degrees.")
    System = importlib.import_module("System")
    return System.Array[System.UInt16]([len(angles), *angles, *([0] * (10 - len(angles)))])


def _convert_angle_list(value, *_):
    return tuple(int(value[i]) for i in range(1, int(value[0]) + 1))


def _enum_flag(value, enum):
    return int(getattr(enum, value)) if isinstance(value, str) else int(value)


def _validate_choice(value, table, setting):
    if isinstance(value, str):
        key = value.strip().casefold()
        if key in table:
            return table[key]
    raise ValueError(f"Expected {setting} to be one of: {tuple(table)}.")


def _convert_choice(value, enum, table, setting):
    flag = _enum_flag(value, enum)
    for name, candidate in table.items():
        if candidate == flag:
            return name
    raise ValueError(f"Native {setting} value {flag} is unsupported for this detector viewer.")


def _validate_data_type(value, _, sview):
    return _validate_choice(value, sview.owner._data_types, "data_type")


def _convert_data_type(value, _, sview):
    return _convert_choice(value, type(sview.owner.TheSettings.DataType), sview.owner._data_types, "data_type")


def _validate_show_as(value, _, sview):
    return _validate_choice(value, sview.owner._display_types, "show_as")


def _convert_show_as(value, _, sview):
    return _convert_choice(value, type(sview.owner.TheSettings.ShowAs), sview.owner._display_types, "show_as")


def _scale_flags(show_as):
    return _DIRECTIVITY_SCALE_FLAGS if show_as.startswith("directivity") else _MAP_SCALE_FLAGS


def _validate_scale(value, _, sview):
    return _validate_choice(value, _scale_flags(sview.show_as), "scale")


def _convert_scale(value, _, sview):
    return _convert_choice(value, type(sview.owner.TheSettings.Scale), _scale_flags(sview.show_as), "scale")


def _validate_smoothing(value, *_):
    if not isinstance(value, Integral) or int(value) < 0:
        raise ValueError("Expected smoothing to be a non-negative integer.")
    return int(value)


def _base_source_units(source_units):
    for unit in ("W", "lm", "J"):
        if source_units.dimensionality == Unit(unit).dimensionality:
            return Unit(unit)
    raise ValueError(f"Unsupported source units: {source_units}.")


class BaseDetectorViewerAnalysis(Analysis[T_ViewerOutput], Generic[T_Detector, T_ViewerOutput]):
    """Shared NSC Detector Viewer lifecycle and physically meaningful settings.

    Each concrete viewer validates its detector family and data/display choices.
    Opening a viewer does not trace rays or alter detector recording settings.
    Cross sections are obtained from the tailored output's ``z[y, x]`` array.
    """

    _only_enabled_for = "nsc"
    _detector_type: ClassVar[type[NscObject]]
    _data_types: ClassVar[dict[str, int]]
    _display_types: ClassVar[dict[str, int]]
    _setting_metadata = {
        "detector": _FamilyDetectorSettingInfo("Detector"),
        "show_as": _SettingInfo("ShowAs", validator=_validate_show_as, converter=_convert_show_as),
        "data_type": _SettingInfo("DataType", validator=_validate_data_type, converter=_convert_data_type),
        "scale": _SettingInfo("Scale", validator=_validate_scale, converter=_convert_scale),
        "smoothing": _SettingInfo("Smoothing", validator=_validate_smoothing),
        "plot_min": _SettingInfo("PlotScaleMinimum"),
        "plot_max": _SettingInfo("PlotScaleMaximum"),
        "zrd_file": _SettingInfo("RayDatabaseFilename", validator=_validate_database, converter=_convert_zrd_file),
        "ray_filter": _SettingInfo("Filter"),
    }

    def __init__(
        self,
        opsys: NscSystem | str | None = None,
        *,
        detector: T_Detector | str | int | None = None,
        existing_analysis_handle=None,
    ):
        """Open a viewer for the corresponding detector family.

        Parameters
        ----------
        opsys : NscSystem | str | None
            System instance or registered system name. Default: None, using the
            primary system.
        detector : detector object | str | int | None
            Matching detector object, object name, or 1-based object number.
            Default: None, selecting the first matching detector in editor order.
        existing_analysis_handle : Any
            Native analysis handle to wrap without changing its settings.
            Default: None, opening a new viewer with false-color, linear defaults.

        Raises
        ------
        TypeError
            If the system is not non-sequential.
        ValueError
            If the detector is unavailable, belongs to another system, or is from
            a different family.
        """
        system = resolve_opsys(opsys)
        if existing_analysis_handle is not None:
            settings = getsettingsinterface(AnalysisType.DetectorViewer)(existing_analysis_handle.GetSettings())
            selected = system[settings.Detector.GetDetectorNumber()]
        else:
            selected = detector
        obj = _resolve_detector(system, selected, self._detector_type)
        super().__init__(
            AnalysisType.DetectorViewer,
            system,
            defer_sview_init=True,
            existing_analysis_handle=existing_analysis_handle,
        )
        if existing_analysis_handle is None:
            self.TheSettings.Detector.SetDetectorNumber(obj.number)
            self.TheSettings.ShowAs = type(self.TheSettings.ShowAs)(2)
            self.TheSettings.DataType = type(self.TheSettings.DataType)(next(iter(self._data_types.values())))
            self.TheSettings.Scale = type(self.TheSettings.Scale)(0)
            self.TheSettings.RayDatabaseFilename = ""
            self.TheSettings.Filter = ""
        self._initialize(self.TheSettings, has_interface=True, support_cfg_files=True)

    @property
    def detector(self) -> T_Detector:
        """Selected detector; reassignment must preserve this viewer's family."""
        return self.settings_view.detector

    @detector.setter
    def detector(self, value: T_Detector | str | int):
        self.settings_view.detector = value

    @property
    def smoothing(self) -> int:
        """Number of detector smoothing passes; zero disables smoothing."""
        return self.settings_view.smoothing

    @smoothing.setter
    def smoothing(self, value: int):
        self.settings_view.smoothing = value

    @property
    def plot_min(self) -> float:
        """Minimum native plot value; both limits zero enable automatic scaling."""
        return self.settings_view.plot_min

    @plot_min.setter
    def plot_min(self, value: float):
        self.settings_view.plot_min = value

    @property
    def plot_max(self) -> float:
        """Maximum native plot value, in the selected physical data units."""
        return self.settings_view.plot_max

    @plot_max.setter
    def plot_max(self, value: float):
        self.settings_view.plot_max = value

    @property
    def zrd_file(self) -> Path | None:
        """Existing ray database, or None for in-memory detector data.

        The database must be beside the system file. Assigning None or an empty
        string clears the selection; "default" selects the matching system ZRD.
        """
        return self.settings_view.zrd_file

    @zrd_file.setter
    def zrd_file(self, value: str | Path | None):
        self.settings_view.zrd_file = value

    @property
    def ray_filter(self) -> str:
        """Ray filter applied to the selected ZRD; execution requires a database."""
        return self.settings_view.ray_filter

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    def _settings_kwargs(self, kwargs):
        unknown = set(kwargs).difference(self._setting_metadata)
        if unknown:
            raise TypeError(f"Unsupported {type(self).__name__} settings: {', '.join(sorted(unknown))}.")
        kwargs = filter_none_to_dict(**kwargs)
        mode = kwargs.get("show_as", self.settings_view.show_as)
        _validate_choice(mode, self._display_types, "show_as")
        mode = mode.strip().casefold()
        if "scale" in kwargs:
            _validate_choice(kwargs["scale"], _scale_flags(mode), "scale")
        # Display is applied before settings whose native interpretation depends on it.
        return {name: kwargs[name] for name in self._setting_metadata if name in kwargs}

    def _settings(self, lock, detector, kwargs) -> ConfigSettingsView:
        super().settings(lock=lock, **self._settings_kwargs(dict(detector=detector, **kwargs)))
        return self.settings_view

    @contextmanager
    def _temp_settings(self, lock, detector, kwargs):
        with super().temp_settings(lock=lock, **self._settings_kwargs(dict(detector=detector, **kwargs))):
            yield self.settings_view

    def _pre_run_hook(self, **kwargs):
        if self.ray_filter and self.zrd_file is None:
            raise ValueError("A ray_filter requires a selected zrd_file.")
        if self.settings_view.show_as == "spectrum" and not self.detector.TheRow.TypeData.RecordSpectralData:
            raise ValueError("Spectrum display requires RecordSpectralData to be enabled before tracing rays.")
        if self.settings_view.show_as == "spectrum" and (self.settings_view.output_file or self.settings_view.contrast):
            raise ValueError("Image export and contrast enhancement are unavailable for spectrum display.")
        if (
            self._setting_metadata.get("contrast")
            and self.settings_view.contrast
            and self.settings_view.scale != "linear"
        ):
            raise ValueError("Contrast enhancement requires linear scaling.")

    @Task._wraps_run
    def run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> T_ViewerOutput:
        """Execute with temporary settings and cache the tailored result.

        Parameters
        ----------
        name : str | None
            Name assigned to the output. Default: None.
        show_progress : bool
            Request progress reporting. The native analysis API does not support
            active reporting and logs a warning when enabled. Default: False.
        kwargs : keyword arguments
            Concrete viewer settings. None leaves the current value unchanged.

        Returns
        -------
        BaseDetectorViewerOutput
            Cached data usable after the viewer closes.

        Raises
        ------
        ValueError
            If a required database/recording capability or valid combination is
            missing.
        """
        results, base_meta = self._base_run(show_progress=show_progress, **kwargs)
        stg = self.get_last_settings()
        units = self.opsys.system_data.units
        source_base = _base_source_units(units.source_units)
        data_type, mode = stg["data_type"], stg["show_as"]
        coordinate_units = units.lens_units
        value_units = units.analysis_units * source_base / Unit("W")
        if self._detector_type is DetectorColorObject:
            value_units = source_base / units.lens_units**2
        if self._detector_type is DetectorPolarObject or data_type in ("intensity", "radiance angle"):
            coordinate_units = Unit("degrees")
        if data_type == "phase":
            value_units = Unit("degrees")
        elif data_type == "intensity":
            value_units = units.source_units / Unit("sr")
        elif data_type in ("radiance position", "radiance angle"):
            value_units /= Unit("sr")
        if mode == "spectrum":
            coordinate_units, value_units = Unit("um"), units.source_units
        elif mode.startswith("directivity") and stg["scale"] == "normalized":
            value_units = Unit("")
        meta = DetectorViewerExecMetadata(
            **base_meta.asdict(),
            detector_info=stg["detector"].get_basic_info(),
            data_type=data_type,
            show_as=mode,
            scale=stg["scale"],
            smoothing=stg["smoothing"],
            coordinate_units=coordinate_units,
            value_units=Unit(str(value_units)),
            lens_units=units.lens_units,
            source_units=units.source_units,
            zrd_file=stg["zrd_file"],
            ray_filter=stg["ray_filter"],
        )
        return self._make_output(results, meta, name)

    @abstractmethod
    def _make_output(self, results, metadata: DetectorViewerExecMetadata, name: str | None) -> T_ViewerOutput:
        pass


_IMAGE_SETTINGS = {
    "contrast": _SettingInfo("Contrast"),
    "output_file": _SettingInfo("OutFile", validator=_validate_output_file, converter=_convert_output_file),
    "suppress_frame": _SettingInfo("SuppressFrame"),
}


class _FlatDetectorViewerAnalysis(BaseDetectorViewerAnalysis[T_Detector, T_ViewerOutput]):
    @property
    def contrast(self) -> int:
        """Native contrast enhancement; only available with linear scaling."""
        return self.settings_view.contrast

    @contrast.setter
    def contrast(self, value: int):
        self.settings_view.contrast = value

    @property
    def output_file(self) -> Path | None:
        """Optional BMP/JPG/PNG image export; an empty string disables export."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: str | Path | None):
        self.settings_view.output_file = value

    @property
    def suppress_frame(self) -> bool:
        """Whether to omit the frame from the native detector display."""
        return self.settings_view.suppress_frame

    @suppress_frame.setter
    def suppress_frame(self, value: bool):
        self.settings_view.suppress_frame = value


class DetectorRectangleViewerAnalysis(
    _FlatDetectorViewerAnalysis[DetectorRectangleObject, DetectorRectangleViewerOutput]
):
    """Viewer for Rectangle-detector irradiance, phase, intensity, and radiance maps."""

    _detector_type = DetectorRectangleObject
    _data_types = {
        "irradiance": 0,
        "coherent irradiance": 1,
        "phase": 2,
        "intensity": 3,
        "radiance position": 4,
        "radiance angle": 5,
    }
    _display_types = _MAP_DISPLAY_FLAGS
    _setting_metadata = {**BaseDetectorViewerAnalysis._setting_metadata, **_IMAGE_SETTINGS}

    @property
    def data_type(self) -> _TY_RECTANGLE_DATA:
        """Physical map mode: incoherent/coherent irradiance, phase, intensity, or radiance."""
        return self.settings_view.data_type

    @data_type.setter
    def data_type(self, value: _TY_RECTANGLE_DATA):
        self.settings_view.data_type = value

    @property
    def show_as(self) -> _TY_MAP_DISPLAY:
        """Grey/false-color map display, optionally inverted."""
        return self.settings_view.show_as

    @show_as.setter
    def show_as(self, value: _TY_MAP_DISPLAY):
        self.settings_view.show_as = value

    @property
    def scale(self) -> _TY_MAP_SCALE:
        """Linear or logarithmic scaling spanning 5, 10, or 15 decades."""
        return self.settings_view.scale

    @scale.setter
    def scale(self, value: _TY_MAP_SCALE):
        self.settings_view.scale = value

    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorRectangleObject | str | int | None = None,
        **kwargs: Unpack[_RectangleViewerOptions],
    ) -> DetectorRectangleViewerOutput:
        """Execute a Rectangle viewer with temporary detector-specific settings.

        Parameters
        ----------
        name : str | None
            Name assigned to the output. Default: None.
        show_progress : bool
            Request unsupported native progress reporting, logging a warning when
            enabled. Default: False.
        detector : DetectorRectangleObject | str | int | None
            Rectangle detector object, name, or 1-based number. Default: None,
            retaining the current detector.
        kwargs : keyword arguments
            The physical data/display choices and image controls described by
            :meth:`settings`. All default to None, preserving current values.

        Returns
        -------
        DetectorRectangleViewerOutput
            Cached physical map and wavelength-dependent spatial beam statistics.

        Raises
        ------
        ValueError
            If detector ownership/family, a setting combination, or a ray-database
            prerequisite is invalid.
        TypeError
            If an unsupported setting, including a cross-section setting, is given.
        """
        return super().run(name, show_progress=show_progress, detector=detector, **kwargs)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorRectangleObject | str | int | None = None,
        **kwargs: Unpack[_RectangleViewerOptions],
    ) -> ConfigSettingsView:
        """Update or retrieve Rectangle-viewer settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock; True locks supplied settings. Default: False.
        detector : DetectorRectangleObject | str | int | None
            Same-family detector object, name, or 1-based number. Default: None.
        data_type : str | None
            "irradiance" (incoherent), "coherent irradiance", "phase" (degrees),
            "intensity" (angle space), "radiance position", or "radiance angle".
            Photometric/energy units produce illuminance/fluence equivalents.
        show_as : str | None
            "grey scale", "inverse grey scale", "false color", or "inverse false color".
        scale : str | None
            "linear", "log 5", "log 10", or "log 15".
        smoothing : int | None
            Non-negative number of smoothing passes.
        plot_min, plot_max : float | None
            Native plot limits; both zero enable automatic scaling.
        zrd_file : str | pathlib.Path | None
            Existing ZRD beside the system file; "default" selects its matching
            database and "" selects in-memory data.
        ray_filter : str | None
            Ray expression applied to the selected database.
        contrast : int | None
            Native nonlinear contrast enhancement; requires linear scaling.
        output_file : str | pathlib.Path | None
            Optional BMP/JPG/PNG export; "" disables export.
        suppress_frame : bool | None
            Omit the native display frame.

        Returns
        -------
        ConfigSettingsView
            Current settings. All optional settings default to None, leaving their
            current values unchanged. New viewers use irradiance/false color/linear.

        Raises
        ------
        ValueError
            If a detector, data/display choice, or database is invalid.
        TypeError
            If an unsupported setting, including a cross-section setting, is given.
        """
        return self._settings(lock, detector, kwargs)

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorRectangleObject | str | int | None = None,
        **kwargs: Unpack[_RectangleViewerOptions],
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily apply Rectangle settings and restore values/locks on exit.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock for this scope. Default: False.
        detector : DetectorRectangleObject | str | int | None
            Matching detector object, name, or number. Default: None (unchanged).
        kwargs : keyword arguments
            Rectangle settings described by :meth:`settings`, with the same
            unchanged None defaults.

        Yields
        ------
        settings : ConfigSettingsView
            Current settings within the context-managed scope. Previous values and
            lock state are restored even when the body raises an exception.
        """
        with self._temp_settings(lock, detector, kwargs) as view:
            yield view

    def _make_output(self, results, metadata, name) -> DetectorRectangleViewerOutput:
        return DetectorRectangleViewerOutput(results, metadata, name=name)


class DetectorColorViewerAnalysis(_FlatDetectorViewerAnalysis[DetectorColorObject, DetectorColorViewerOutput]):
    """Viewer for Color-detector irradiance/intensity maps, RGB images, and spectra."""

    _detector_type = DetectorColorObject
    _data_types = {"irradiance": 0, "intensity": 1}
    _display_types = {**_MAP_DISPLAY_FLAGS, "true color": 4, "spectrum": 7}
    _setting_metadata = {**BaseDetectorViewerAnalysis._setting_metadata, **_IMAGE_SETTINGS}

    @property
    def data_type(self) -> _TY_COLOR_DATA:
        """Irradiance in position space or intensity in angle space."""
        return self.settings_view.data_type

    @data_type.setter
    def data_type(self, value: _TY_COLOR_DATA):
        self.settings_view.data_type = value

    @property
    def show_as(self) -> _TY_COLOR_DISPLAY:
        """Scalar map, true-color image, or wavelength-bin spectrum display."""
        return self.settings_view.show_as

    @show_as.setter
    def show_as(self, value: _TY_COLOR_DISPLAY):
        self.settings_view.show_as = value

    @property
    def scale(self) -> _TY_MAP_SCALE:
        """Linear or logarithmic native display scaling."""
        return self.settings_view.scale

    @scale.setter
    def scale(self, value: _TY_MAP_SCALE):
        self.settings_view.scale = value

    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorColorObject | str | int | None = None,
        **kwargs: Unpack[_ColorViewerOptions],
    ) -> DetectorColorViewerOutput:
        """Execute a Color viewer with temporary map/image/spectrum settings.

        Parameters
        ----------
        name : str | None
            Output name. Default: None.
        show_progress : bool
            Request unsupported native progress reporting. Default: False.
        detector : DetectorColorObject | str | int | None
            Color detector object, name, or 1-based number. Default: None (unchanged).
        kwargs : keyword arguments
            Irradiance/intensity selection, display mode, and image controls
            described by :meth:`settings`. None defaults preserve current values.

        Returns
        -------
        DetectorColorViewerOutput
            Cached scalar map, normalized RGB pixels, or wavelength-bin flux.

        Raises
        ------
        ValueError
            If a detector/setting is invalid, a filter lacks a database, or spectrum
            display lacks recorded spectral data.

        Notes
        -----
        Recording must be enabled before the ray trace. This method never changes
        recording flags or retraces the optical system automatically. Image export
        and contrast enhancement are unavailable in spectrum mode.
        """
        return super().run(name, show_progress=show_progress, detector=detector, **kwargs)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorColorObject | str | int | None = None,
        **kwargs: Unpack[_ColorViewerOptions],
    ) -> ConfigSettingsView:
        """Update or retrieve Color-viewer settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock; True locks supplied settings. Default: False.
        detector : DetectorColorObject | str | int | None
            Color detector object, name, or 1-based number. Default: None.
        data_type : str | None
            "irradiance" (position space) or "intensity" (angle space).
        show_as : str | None
            Grey/false-color maps and their inverse variants, "true color", or
            "spectrum" (flux per wavelength bin).
        scale : str | None
            "linear", "log 5", "log 10", or "log 15".
        smoothing : int | None
            Non-negative number of detector smoothing passes.
        plot_min, plot_max : float | None
            Native plot limits; both zero enable automatic scaling.
        zrd_file : str | pathlib.Path | None
            Existing database beside the system file, "default", or "" for memory.
        ray_filter : str | None
            Filter expression; execution requires a selected database.
        contrast : int | None
            Native contrast enhancement; requires linear scaling.
        output_file : str | pathlib.Path | None
            Optional BMP/JPG/PNG export, or "" to disable export.
        suppress_frame : bool | None
            Whether to omit the native frame.

        Returns
        -------
        ConfigSettingsView
            Current settings. Optional keywords default to None (unchanged).
            New viewers use irradiance/false color/linear.

        Notes
        -----
        Spectrum mode requires the detector's RecordSpectralData flag and a trace
        recorded with that flag enabled. It returns flux, not irradiance, regardless
        of misleading native series labels.
        """
        return self._settings(lock, detector, kwargs)

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorColorObject | str | int | None = None,
        **kwargs: Unpack[_ColorViewerOptions],
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily apply Color settings and restore them on context exit.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock for this scope. Default: False.
        detector : DetectorColorObject | str | int | None
            Matching detector object, name, or number. Default: None (unchanged).
        kwargs : keyword arguments
            Color settings described by :meth:`settings`; optional values default
            to None, retaining their current values.

        Yields
        ------
        settings : ConfigSettingsView
            Scoped settings. Previous values and locks are restored on normal or
            exceptional context exit.
        """
        with self._temp_settings(lock, detector, kwargs) as view:
            yield view

    def _make_output(self, results, metadata, name) -> DetectorColorViewerOutput:
        return DetectorColorViewerOutput(results, metadata, name=name)


class DetectorPolarViewerAnalysis(BaseDetectorViewerAnalysis[DetectorPolarObject, DetectorPolarViewerOutput]):
    """Viewer for Polar-detector intensity maps, RGB maps, and directivity curves."""

    _detector_type = DetectorPolarObject
    _data_types = {"intensity": 0}
    _display_types = {**_MAP_DISPLAY_FLAGS, "true color": 4, "directivity full": 6, "directivity half": 7}
    _setting_metadata = {
        **BaseDetectorViewerAnalysis._setting_metadata,
        "angle_list": _SettingInfo("AngleList", validator=_validate_angle_list, converter=_convert_angle_list),
    }

    @property
    def data_type(self) -> _TY_POLAR_DATA:
        """Polar intensity; Rectangle/Color data modes are not accepted."""
        return self.settings_view.data_type

    @data_type.setter
    def data_type(self, value: _TY_POLAR_DATA):
        self.settings_view.data_type = value

    @property
    def show_as(self) -> _TY_POLAR_DISPLAY:
        """Angular scalar/RGB map or full/half directivity display."""
        return self.settings_view.show_as

    @show_as.setter
    def show_as(self, value: _TY_POLAR_DISPLAY):
        self.settings_view.show_as = value

    @property
    def scale(self) -> _TY_POLAR_SCALE:
        """Map scaling, or "linear"/"normalized" for directivity curves."""
        return self.settings_view.scale

    @scale.setter
    def scale(self, value: _TY_POLAR_SCALE):
        self.settings_view.scale = value

    @property
    def angle_list(self) -> tuple[int, ...]:
        """One to five integer azimuths in degrees for directivity displays."""
        return self.settings_view.angle_list

    @angle_list.setter
    def angle_list(self, value: Sequence[int]):
        self.settings_view.angle_list = value

    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorPolarObject | str | int | None = None,
        **kwargs: Unpack[_PolarViewerOptions],
    ) -> DetectorPolarViewerOutput:
        """Execute a Polar viewer with temporary angular/directivity settings.

        Parameters
        ----------
        name : str | None
            Output name. Default: None.
        show_progress : bool
            Request unsupported native progress reporting. Default: False.
        detector : DetectorPolarObject | str | int | None
            Polar detector object, name, or 1-based number. Default: None (unchanged).
        kwargs : keyword arguments
            Intensity display, scaling, smoothing, directivity azimuths, and
            database settings described by :meth:`settings`. None leaves values
            unchanged.

        Returns
        -------
        DetectorPolarViewerOutput
            Cached angular map/RGB data or labeled directivity columns. Normalized
            directivity is dimensionless.

        Raises
        ------
        ValueError
            If a detector, display/scale combination, angle list, or database
            prerequisite is invalid.
        TypeError
            If Rectangle-only image controls or removed cross sections are supplied.
        """
        return super().run(name, show_progress=show_progress, detector=detector, **kwargs)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorPolarObject | str | int | None = None,
        **kwargs: Unpack[_PolarViewerOptions],
    ) -> ConfigSettingsView:
        """Update or retrieve Polar-viewer settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock; True locks supplied settings. Default: False.
        detector : DetectorPolarObject | str | int | None
            Polar detector object, name, or 1-based number. Default: None.
        data_type : {"intensity"} | None
            Physical intensity data; this detector has no irradiance/phase modes.
        show_as : str | None
            Grey/false-color maps and inverse variants, "true color",
            "directivity full", or "directivity half".
        scale : str | None
            Maps accept "linear", "log 5", "log 10", or "log 15". Directivity
            accepts "linear" or "normalized".
        angle_list : Sequence[int] | None
            One to five directivity azimuths between 0 and 360 degrees.
        smoothing : int | None
            Non-negative number of smoothing passes; the native Polar smoothing
            rescales data to preserve total power.
        plot_min, plot_max : float | None
            Native display limits; both zero enable automatic scaling.
        zrd_file : str | pathlib.Path | None
            Existing database beside the system file, "default", or "" for memory.
        ray_filter : str | None
            Ray filter; execution requires a selected database.

        Returns
        -------
        ConfigSettingsView
            Current settings. Optional keywords default to None (unchanged).
            New viewers use intensity/false color/linear.

        Notes
        -----
        Contrast, frame suppression, image export, and cross-section settings are
        deliberately absent. Full/half native displays can expose the same scan
        samples; the output preserves all returned data.
        """
        return self._settings(lock, detector, kwargs)

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorPolarObject | str | int | None = None,
        **kwargs: Unpack[_PolarViewerOptions],
    ) -> Generator[ConfigSettingsView, None, None]:
        """Temporarily apply Polar settings and restore them on context exit.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Settings to lock for this scope. Default: False.
        detector : DetectorPolarObject | str | int | None
            Matching detector object, name, or number. Default: None (unchanged).
        kwargs : keyword arguments
            Polar settings described by :meth:`settings`, using its unchanged None
            defaults.

        Yields
        ------
        settings : ConfigSettingsView
            Settings for this scope; previous values and locks are restored even
            if the context body raises an exception.
        """
        with self._temp_settings(lock, detector, kwargs) as view:
            yield view

    def _make_output(self, results, metadata, name) -> DetectorPolarViewerOutput:
        return DetectorPolarViewerOutput(results, metadata, name=name)


_VIEWER_CLASSES = {
    DetectorRectangleObject: DetectorRectangleViewerAnalysis,
    DetectorColorObject: DetectorColorViewerAnalysis,
    DetectorPolarObject: DetectorPolarViewerAnalysis,
}


def _get_detector_viewer_class(opsys, detector=None, existing_analysis_handle=None):
    if existing_analysis_handle is not None:
        settings = getsettingsinterface(AnalysisType.DetectorViewer)(existing_analysis_handle.GetSettings())
        number = int(settings.Detector.GetDetectorNumber())
        if not isinstance(opsys, NscSystem) or not 1 <= number <= opsys.num_objects:
            return Analysis
        detector = opsys[number]
        viewer = _VIEWER_CLASSES.get(type(detector))
        if (
            viewer is None
            or int(settings.ShowAs) not in viewer._display_types.values()
            or int(settings.DataType) not in viewer._data_types.values()
        ):
            return Analysis
        return viewer
    obj = _resolve_detector(opsys, detector)
    return _VIEWER_CLASSES[type(obj)]


def _open_detector_viewer(
    opsys: SeqSystem | NscSystem | str | None = None,
    *,
    detector=None,
) -> DetectorRectangleViewerAnalysis | DetectorColorViewerAnalysis | DetectorPolarViewerAnalysis:
    system = resolve_opsys(opsys)
    obj = _resolve_detector(system, detector)
    return _VIEWER_CLASSES[type(obj)](opsys=system, detector=obj)


def _run_detector_viewer(opsys=None, name: str | None = None, *, detector=None, **kwargs):
    with _open_detector_viewer(opsys, detector=detector) as viewer:
        return viewer.run(name=name, **kwargs)
