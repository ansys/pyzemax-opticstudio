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
from typing import ClassVar, Generator, Generic, Iterable, Literal, Sequence, TypeVar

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


_MAP_DISPLAY_FLAGS = {"grey scale": 0, "inverse grey scale": 1, "false color": 2, "inverse false color": 3}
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


def _check_normalize(value, show_as):
    if not isinstance(value, bool):
        raise TypeError("normalize must be a bool.")
    if value and not show_as.startswith("directivity"):
        raise ValueError("normalize=True is only supported for Polar directivity displays.")


def _validate_normalize(value, _, sview):
    _check_normalize(value, sview.show_as)
    return int(value)


def _convert_normalize(value, _, sview):
    return sview.show_as.startswith("directivity") and _enum_flag(value, type(sview.owner.TheSettings.Scale)) == 1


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
    Scalar maps are always linear. Use NumPy operations on the output magnitudes
    for logarithmic values, masking non-positive values before taking logarithms.
    """

    _only_enabled_for = "nsc"
    _detector_type: ClassVar[type[NscObject]]
    _data_types: ClassVar[dict[str, int]]
    _display_types: ClassVar[dict[str, int]]
    _setting_metadata = {
        "detector": _FamilyDetectorSettingInfo("Detector"),
        "show_as": _SettingInfo("ShowAs", validator=_validate_show_as, converter=_convert_show_as),
        "data_type": _SettingInfo("DataType", validator=_validate_data_type, converter=_convert_data_type),
        "smoothing": _SettingInfo("Smoothing", validator=_validate_smoothing),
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
        if "normalize" in self._setting_metadata:
            _check_normalize(kwargs.get("normalize", self.settings_view.normalize), mode)
        # Display is applied before normalization, whose native interpretation depends on it.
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
        normalized = self.settings_view.normalize if "normalize" in self._setting_metadata else False
        scale = int(normalized)
        if int(self.TheSettings.Scale) != scale:
            if not normalized:
                logger.warning(
                    "Resetting Detector Viewer Scale setting to 'Linear'. For logarithmic values, apply a NumPy "
                    "operation to the returned data magnitudes, for example `np.log10(out.z.m)`, masking "
                    "non-positive values as needed."
                )
            self.TheSettings.Scale = type(self.TheSettings.Scale)(scale)

    @Task._wraps_run
    def _run(self, name: str | None = None, *, show_progress: bool = False, **kwargs) -> T_ViewerOutput:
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
        elif stg.get("normalize", False):
            value_units = Unit("")
        meta = DetectorViewerExecMetadata(
            **base_meta.asdict(),
            detector_info=stg["detector"].get_basic_info(),
            data_type=data_type,
            show_as=mode,
            normalized=stg.get("normalize", False),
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

    # Concrete viewers deliberately narrow the generic Analysis/Task keyword surface.
    def run(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorRectangleObject | str | int | None = None,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_MAP_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> DetectorRectangleViewerOutput:
        """Execute the Rectangle Detector Viewer analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API analyses do not support active progress reporting;
            enabling this flag logs a warning.

            Default: False

        detector : :class:`.DetectorRectangleObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorRectangleObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, such that the current value of this setting is used.

        data_type : {"irradiance", "coherent irradiance", "phase", "intensity", "radiance position", "radiance angle"}
            Physical quantity to display. "irradiance" selects incoherent irradiance; "coherent irradiance" includes
            interference; "phase" returns coherent phase in degrees. "intensity" uses angle space, and "radiance
            position" / "radiance angle" select the corresponding radiance domain. Photometric and energy source
            units produce the illuminance, luminance, or fluence equivalents.

            Default: None, such that the current value of this setting is used.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color".

            Default: None, such that the current value of this setting is used.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, such that the current value of this setting is used.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, such that the current value of this setting is used.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, such that the current value of this setting is used.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, such that the current value of this setting is used.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        :class:`.DetectorRectangleViewerOutput`
            An object containing the results from the analysis execution. All data is cached and remains usable
            after the native viewer is closed.

        Notes
        -----
        Supplied settings apply only to this execution; current viewer settings are restored afterward.
        Scalar maps always use linear scaling. For logarithmic values, apply NumPy operations such as
        ``np.log10(out.z.m)`` to the returned magnitudes, masking non-positive values first.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        return self._run(
            name,
            show_progress=show_progress,
            detector=detector,
            data_type=data_type,
            show_as=show_as,
            smoothing=smoothing,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            contrast=contrast,
            output_file=output_file,
            suppress_frame=suppress_frame,
        )

    def settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorRectangleObject | str | int | None = None,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_MAP_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Rectangle Detector Viewer analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

            Default: False

        detector : :class:`.DetectorRectangleObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorRectangleObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "coherent irradiance", "phase", "intensity", "radiance position", "radiance angle"}
            Physical quantity to display. "irradiance" selects incoherent irradiance; "coherent irradiance" includes
            interference; "phase" returns coherent phase in degrees. "intensity" uses angle space, and "radiance
            position" / "radiance angle" select the corresponding radiance domain. Photometric and energy source
            units produce the illuminance, luminance, or fluence equivalents.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color".

            Default: None, meaning this setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, meaning this setting is not updated.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, meaning this setting is not updated.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, meaning this setting is not updated.

        Returns
        -------
        :class:`.ConfigSettingsView`
            A view of the current settings for the Rectangle Detector Viewer analysis.

        Notes
        -----
        """
        return self._settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                contrast=contrast,
                output_file=output_file,
                suppress_frame=suppress_frame,
            ),
        )

    @contextmanager
    def temp_settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorRectangleObject | str | int | None = None,
        data_type: _TY_RECTANGLE_DATA | None = None,
        show_as: _TY_MAP_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

            Default: False

        detector : :class:`.DetectorRectangleObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorRectangleObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "coherent irradiance", "phase", "intensity", "radiance position", "radiance angle"}
            Physical quantity to display. "irradiance" selects incoherent irradiance; "coherent irradiance" includes
            interference; "phase" returns coherent phase in degrees. "intensity" uses angle space, and "radiance
            position" / "radiance angle" select the corresponding radiance domain. Photometric and energy source
            units produce the illuminance, luminance, or fluence equivalents.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color".

            Default: None, meaning this setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, meaning this setting is not updated.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, meaning this setting is not updated.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        :class:`.ConfigSettingsView`
            A view object of the underlying settings.

        Notes
        -----
        Previous setting values and lock state are restored on exit from the scope, including when an exception is
        raised.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        with self._temp_settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                contrast=contrast,
                output_file=output_file,
                suppress_frame=suppress_frame,
            ),
        ) as view:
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

    def run(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorColorObject | str | int | None = None,
        data_type: _TY_COLOR_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> DetectorColorViewerOutput:
        """Execute the Color Detector Viewer analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API analyses do not support active progress reporting;
            enabling this flag logs a warning.

            Default: False

        detector : :class:`.DetectorColorObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorColorObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, such that the current value of this setting is used.

        data_type : {"irradiance", "intensity"}
            Physical quantity to display: "irradiance" in position space or "intensity" in angle space. The
            "spectrum" display returns flux per wavelength bin, independently of this map setting.

            Default: None, such that the current value of this setting is used.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Color
            detectors also support "true color" and "spectrum".

            Default: None, such that the current value of this setting is used.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, such that the current value of this setting is used.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, such that the current value of this setting is used.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, such that the current value of this setting is used.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, such that the current value of this setting is used.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        :class:`.DetectorColorViewerOutput`
            An object containing the results from the analysis execution. All data is cached and remains usable
            after the native viewer is closed.

        Notes
        -----
        Supplied settings apply only to this execution; current viewer settings are restored afterward.
        Scalar maps always use linear scaling. For logarithmic values, apply NumPy operations such as
        ``np.log10(out.z.m)`` to the returned magnitudes, masking non-positive values first.
        Spectrum display requires RecordSpectralData to have been enabled before the ray trace. The viewer does not
        change recording flags or retrace the system automatically.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        return self._run(
            name,
            show_progress=show_progress,
            detector=detector,
            data_type=data_type,
            show_as=show_as,
            smoothing=smoothing,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            contrast=contrast,
            output_file=output_file,
            suppress_frame=suppress_frame,
        )

    def settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorColorObject | str | int | None = None,
        data_type: _TY_COLOR_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Color Detector Viewer analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

            Default: False

        detector : :class:`.DetectorColorObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorColorObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "intensity"}
            Physical quantity to display: "irradiance" in position space or "intensity" in angle space. The
            "spectrum" display returns flux per wavelength bin, independently of this map setting.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Color
            detectors also support "true color" and "spectrum".

            Default: None, meaning this setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, meaning this setting is not updated.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, meaning this setting is not updated.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, meaning this setting is not updated.

        Returns
        -------
        :class:`.ConfigSettingsView`
            A view of the current settings for the Color Detector Viewer analysis.

        Notes
        -----
        Spectrum display requires RecordSpectralData to have been enabled before the ray trace. The viewer does not
        change recording flags or retrace the system automatically.
        """
        return self._settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                contrast=contrast,
                output_file=output_file,
                suppress_frame=suppress_frame,
            ),
        )

    @contextmanager
    def temp_settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorColorObject | str | int | None = None,
        data_type: _TY_COLOR_DATA | None = None,
        show_as: _TY_COLOR_DISPLAY | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        contrast: int | None = None,
        output_file: str | Path | None = None,
        suppress_frame: bool | None = None,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

            Default: False

        detector : :class:`.DetectorColorObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorColorObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"irradiance", "intensity"}
            Physical quantity to display: "irradiance" in position space or "intensity" in angle space. The
            "spectrum" display returns flux per wavelength bin, independently of this map setting.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Color
            detectors also support "true color" and "spectrum".

            Default: None, meaning this setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        contrast : int
            Native nonlinear contrast enhancement for Rectangle/Color detector maps.
            Unavailable for spectra. Zero disables enhancement.

            Default: None, meaning this setting is not updated.

        output_file : str | pathlib.Path
            Optional BMP, JPG, or PNG image export for Rectangle/Color detectors. An empty string disables export.
            Image export is unavailable for spectra.

            Default: None, meaning this setting is not updated.

        suppress_frame : bool
            Whether to suppress the native Rectangle/Color detector display frame.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        :class:`.ConfigSettingsView`
            A view object of the underlying settings.

        Notes
        -----
        Previous setting values and lock state are restored on exit from the scope, including when an exception is
        raised.
        Spectrum display requires RecordSpectralData to have been enabled before the ray trace. The viewer does not
        change recording flags or retrace the system automatically.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        with self._temp_settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                contrast=contrast,
                output_file=output_file,
                suppress_frame=suppress_frame,
            ),
        ) as view:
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
        "normalize": _SettingInfo("Scale", validator=_validate_normalize, converter=_convert_normalize),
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
    def normalize(self) -> bool:
        """Whether to normalize Polar directivity to a dimensionless peak of one.

        True is only valid for directivity displays. Map/image data always uses
        the native linear scale.
        """
        return self.settings_view.normalize

    @normalize.setter
    def normalize(self, value: bool):
        self.settings_view.normalize = value

    @property
    def angle_list(self) -> tuple[int, ...]:
        """One to five integer azimuths in degrees for directivity displays."""
        return self.settings_view.angle_list

    @angle_list.setter
    def angle_list(self, value: Sequence[int]):
        self.settings_view.angle_list = value

    def run(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: DetectorPolarObject | str | int | None = None,
        data_type: _TY_POLAR_DATA | None = None,
        show_as: _TY_POLAR_DISPLAY | None = None,
        normalize: bool | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> DetectorPolarViewerOutput:
        """Execute the Polar Detector Viewer analysis with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to request progress reporting. ZOS-API analyses do not support active progress reporting;
            enabling this flag logs a warning.

            Default: False

        detector : :class:`.DetectorPolarObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorPolarObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, such that the current value of this setting is used.

        data_type : {"intensity"}
            Physical quantity to display. Polar detectors support intensity data only.

            Default: None, such that the current value of this setting is used.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Polar
            detectors also support "true color", "directivity full", and "directivity half".

            Default: None, such that the current value of this setting is used.

        normalize : bool
            Whether to normalize Polar directivity values using the native normalized scale. Only directivity
            displays support True; map/image displays reject normalization. Normalized values are dimensionless.

            Default: None, meaning the current normalization setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing. Polar smoothing
            preserves total power.

            Default: None, such that the current value of this setting is used.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, such that the current value of this setting is used.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, such that the current value of this setting is used.

        angle_list : Sequence[int]
            One to five integer azimuth angles between 0 and 360 degrees for Polar directivity. Each angle produces
            one intensity column in the result.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        :class:`.DetectorPolarViewerOutput`
            An object containing the results from the analysis execution. All data is cached and remains usable
            after the native viewer is closed.

        Notes
        -----
        Supplied settings apply only to this execution; current viewer settings are restored afterward.
        Scalar maps always use linear scaling. For logarithmic values, apply NumPy operations such as
        ``np.log10(out.z.m)`` to the returned magnitudes, masking non-positive values first.
        Polar full/half directivity displays can return the same scan samples; all returned data is preserved.
        Normalized directivity values are dimensionless.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        return self._run(
            name,
            show_progress=show_progress,
            detector=detector,
            data_type=data_type,
            show_as=show_as,
            normalize=normalize,
            smoothing=smoothing,
            zrd_file=zrd_file,
            ray_filter=ray_filter,
            angle_list=angle_list,
        )

    def settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorPolarObject | str | int | None = None,
        data_type: _TY_POLAR_DATA | None = None,
        show_as: _TY_POLAR_DISPLAY | None = None,
        normalize: bool | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Polar Detector Viewer analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

            Default: False

        detector : :class:`.DetectorPolarObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorPolarObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"intensity"}
            Physical quantity to display. Polar detectors support intensity data only.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Polar
            detectors also support "true color", "directivity full", and "directivity half".

            Default: None, meaning this setting is not updated.

        normalize : bool
            Whether to normalize Polar directivity values using the native normalized scale. Only directivity
            displays support True; map/image displays reject normalization. Normalized values are dimensionless.

            Default: None, meaning the current normalization setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing. Polar smoothing
            preserves total power.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        angle_list : Sequence[int]
            One to five integer azimuth angles between 0 and 360 degrees for Polar directivity. Each angle produces
            one intensity column in the result.

            Default: None, meaning this setting is not updated.

        Returns
        -------
        :class:`.ConfigSettingsView`
            A view of the current settings for the Polar Detector Viewer analysis.

        Notes
        -----
        Polar full/half directivity displays can return the same scan samples; all returned data is preserved.
        Normalized directivity values are dimensionless.
        """
        return self._settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                normalize=normalize,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                angle_list=angle_list,
            ),
        )

    @contextmanager
    def temp_settings(  # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        lock: bool | str | Iterable[str] = False,
        detector: DetectorPolarObject | str | int | None = None,
        data_type: _TY_POLAR_DATA | None = None,
        show_as: _TY_POLAR_DISPLAY | None = None,
        normalize: bool | None = None,
        smoothing: int | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        angle_list: Sequence[int] | None = None,
    ) -> Generator[ConfigSettingsView, None, None]:
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

            Default: False

        detector : :class:`.DetectorPolarObject` | str | int
            Detector to use in the calculation. The detector must belong to this optical system.

            This can be given as:

                - a :class:`.DetectorPolarObject` instance directly (for example, ``opsys[5]``)
                - a string representing the object name (for example, "Sensor")
                - an integer object number (1-based indexing)

            Reassignment must preserve this viewer's detector family.

            Default: None, meaning this setting is not updated.

        data_type : {"intensity"}
            Physical quantity to display. Polar detectors support intensity data only.

            Default: None, meaning this setting is not updated.

        show_as : str
            Display mode. Use "grey scale", "inverse grey scale", "false color", or "inverse false color". Polar
            detectors also support "true color", "directivity full", and "directivity half".

            Default: None, meaning this setting is not updated.

        normalize : bool
            Whether to normalize Polar directivity values using the native normalized scale. Only directivity
            displays support True; map/image displays reject normalization. Normalized values are dimensionless.

            Default: None, meaning the current normalization setting is not updated.

        smoothing : int
            Number of detector smoothing passes. Must be non-negative; zero disables smoothing. Polar smoothing
            preserves total power.

            Default: None, meaning this setting is not updated.

        zrd_file : str | pathlib.Path
            ZRD ray database to read. The file must be beside the optical system file; relative paths resolve in
            that directory. "default" selects the ZRD matching the system filename. An empty string selects the
            current in-memory detector data.

            Default: None, meaning this setting is not updated.

        ray_filter : str
            Ray filter applied when reading the selected database. A non-empty filter requires zrd_file.

            Default: None, meaning this setting is not updated.

        angle_list : Sequence[int]
            One to five integer azimuth angles between 0 and 360 degrees for Polar directivity. Each angle produces
            one intensity column in the result.

            Default: None, meaning this setting is not updated.

        Yields
        ------
        :class:`.ConfigSettingsView`
            A view object of the underlying settings.

        Notes
        -----
        Previous setting values and lock state are restored on exit from the scope, including when an exception is
        raised.
        Polar full/half directivity displays can return the same scan samples; all returned data is preserved.
        Normalized directivity values are dimensionless.
        Cross-section display settings are not supported. Obtain row or column data by slicing the output's
        quantity-wrapped ``z[y, x]`` array.
        """
        with self._temp_settings(
            lock,
            detector,
            dict(
                data_type=data_type,
                show_as=show_as,
                normalize=normalize,
                smoothing=smoothing,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                angle_list=angle_list,
            ),
        ) as view:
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


def _run_detector_viewer(
    opsys: SeqSystem | NscSystem | str | None = None,
    name: str | None = None,
    *,
    detector: DetectorRectangleObject | DetectorColorObject | DetectorPolarObject | str | int | None = None,
    show_progress: bool = False,
    data_type: _TY_RECTANGLE_DATA | None = None,
    show_as: _TY_COLOR_DISPLAY | _TY_POLAR_DISPLAY = "false color",
    normalize: bool | None = None,
    smoothing: int = 0,
    zrd_file: str | Path | None = None,
    ray_filter: str | None = None,
    contrast: int | None = None,
    output_file: str | Path | None = None,
    suppress_frame: bool | None = None,
    angle_list: Sequence[int] | None = None,
) -> DetectorRectangleViewerOutput | DetectorColorViewerOutput | DetectorPolarViewerOutput:
    with _open_detector_viewer(opsys, detector=detector) as viewer:
        settings: dict[str, object] = {
            "data_type": next(iter(viewer._data_types)) if data_type is None else data_type,
            "show_as": show_as,
            "smoothing": smoothing,
            "zrd_file": "" if zrd_file is None else zrd_file,
            "ray_filter": "" if ray_filter is None else ray_filter,
        }
        if isinstance(viewer, DetectorPolarViewerAnalysis):
            image_settings = {
                "contrast": contrast,
                "output_file": output_file,
                "suppress_frame": suppress_frame,
            }
            unsupported = [key for key, value in image_settings.items() if value is not None]
            if unsupported:
                raise TypeError(f"Unsupported Polar Detector Viewer settings: {', '.join(unsupported)}.")
            settings["normalize"] = False if normalize is None else normalize
            settings["angle_list"] = (0, 90) if angle_list is None else angle_list
        else:
            if normalize is not None:
                raise TypeError("normalize is only supported for Polar Detector Viewers.")
            if angle_list is not None:
                raise TypeError("angle_list is only supported for Polar Detector Viewers.")
            settings.update(
                contrast=0 if contrast is None else contrast,
                output_file="" if output_file is None else output_file,
                suppress_frame=False if suppress_frame is None else suppress_frame,
            )
        return viewer._run(name=name, show_progress=show_progress, **settings)
