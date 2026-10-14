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

"""Export to Speos Lens System tool related classes."""

from contextlib import contextmanager
import logging
import math
from pathlib import Path
from typing import Generator, Iterable, Literal

from .. import Quantity
from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.export_to_speos_lens_system import (
    ExportToSpeosLensSystemExecMetadata,
    ExportToSpeosLensSystemOutput,
)
from ..task import SettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict
from ..utilities.reqs import suggest_package
from ..utilities.units import to_quantity
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_SENSOR_SIZE = ConvertableToRealScalarQuantityTy | Literal["auto"]
_TY_SAMPLE_SIZE = Literal[
    "32x32",
    "64x64",
    "128x128",
    "256x256",
    "512x512",
    "1024x1024",
    "2048x2048",
    "4096x4096",
    "8192x8192",
    "16384x16384",
]


def _validate_output_file(value, opsys, *_):
    if isinstance(value, str) and value.strip().casefold() == "default":
        value = opsys.filepath.with_suffix(".OPTDistortion")

    filepath = Path(value).resolve()
    if filepath.suffix.casefold() != ".optdistortion":
        filepath = filepath.with_suffix(".OPTDistortion")

    return filepath


def _convert_output_file(value, opsys, *_):
    if value is None or not str(value).strip():
        return opsys.filepath.with_suffix(".OPTDistortion").resolve()

    filepath = Path(value).resolve()
    if filepath.suffix.casefold() != ".optdistortion":
        filepath = filepath.with_suffix(".OPTDistortion")

    return filepath


def _validate_sensor_size(value, opsys, *_):
    if isinstance(value, str) and value.strip().casefold() == "auto":
        # Manual default: 2 * sqrt(semi_diam_image^2 / 2) = sqrt(2) * semi_diam_image.
        value = math.sqrt(2.0) * float(opsys.image_surface.clear_sdia.value.to("mm").m)

    value = to_quantity(value, "mm").m
    if value <= 0:
        raise ValueError("Sensor size must be greater than zero.")
    return value


def _convert_sensor_size(value, *_):
    return to_quantity(value, "mm")


def _validate_positive_int(value, *_):
    value = int(value)
    if value < 1:
        raise ValueError("Expected a positive integer value.")
    return value


def _validate_configuration(value, *_):
    value = int(value)
    if value < 0:
        raise ValueError("configuration must be >= 0. Use 0 for current configuration.")
    return value


def _validate_sample_size(value, *_):
    if isinstance(value, str):
        value = value.strip()
        if value.upper().startswith("S_"):
            value = value[2:]

        value = value.lower()
        if value in _TY_SAMPLE_SIZE.__args__:
            return f"S_{value}"

    raise ValueError(f"Expected sample_size to be one of: {_TY_SAMPLE_SIZE.__args__}")


def _convert_sample_size(value, *_):
    return str(value).removeprefix("S_").lower()


class ExportToSpeosLensSystemTool(Tool):
    """A wrapper around the OpticStudio Export to Speos Lens System tool."""

    _setting_metadata = {
        "output_file": _SettingInfo(
            "OPTDistortionFilename",
            validator=_validate_output_file,
            converter=_convert_output_file,
        ),
        "sensor_width": _SettingInfo(
            "SensorWidth",
            validator=_validate_sensor_size,
            converter=_convert_sensor_size,
        ),
        "sensor_height": _SettingInfo(
            "SensorHeight",
            validator=_validate_sensor_size,
            converter=_convert_sensor_size,
        ),
        "skip_system_reversal": _SettingInfo("SkipSystemReversal"),
        "assume_radial_symmetry": _SettingInfo("AssumeRadialSymmetry"),
        "sample_points": _SettingInfo("SamplePoints", validator=_validate_positive_int),
        "x_sampling": _SettingInfo("XSampling", validator=_validate_positive_int),
        "y_sampling": _SettingInfo("YSampling", validator=_validate_positive_int),
        "sample_size": _SettingInfo("SampleSize", validator=_validate_sample_size, converter=_convert_sample_size),
        "configuration": _SettingInfo("Configuration", validator=_validate_configuration),
    }

    _only_enabled_for = "seq"

    @suggest_package(
        "ansys-speos-core",
        reason="This may enable more streamlined workflows when using both OpticStudio and Speos together via Python.",
    )
    def __init__(self, opsys=None):
        """Initialize the tool."""
        super().__init__(ToolType.ExportToSpeosLensSystem, opsys=opsys)

    @property
    def output_file(self) -> Path:
        """Output .OPTDistortion file path."""
        return self.settings_view.output_file

    @output_file.setter
    def output_file(self, value: Path | str):
        self.settings_view.output_file = value

    @property
    def sensor_width(self) -> RealQuantityTy:
        """Width of the sensor."""
        return self.settings_view.sensor_width

    @sensor_width.setter
    def sensor_width(self, value: _TY_SENSOR_SIZE):
        self.settings_view.sensor_width = value

    @property
    def sensor_height(self) -> RealQuantityTy:
        """Height of the sensor."""
        return self.settings_view.sensor_height

    @sensor_height.setter
    def sensor_height(self, value: _TY_SENSOR_SIZE):
        self.settings_view.sensor_height = value

    @property
    def skip_system_reversal(self) -> bool:
        """Whether automatic system reversal is skipped."""
        return self.settings_view.skip_system_reversal

    @skip_system_reversal.setter
    def skip_system_reversal(self, value: bool):
        self.settings_view.skip_system_reversal = value

    @property
    def assume_radial_symmetry(self) -> bool:
        """Whether radial sensor sampling is assumed for axially symmetric systems."""
        return self.settings_view.assume_radial_symmetry

    @assume_radial_symmetry.setter
    def assume_radial_symmetry(self, value: bool):
        self.settings_view.assume_radial_symmetry = value

    @property
    def sample_points(self) -> int:
        """Number of radial sensor sample points (R Sensor Sampling)."""
        return self.settings_view.sample_points

    @sample_points.setter
    def sample_points(self, value: int):
        self.settings_view.sample_points = value

    @property
    def x_sampling(self) -> int:
        """Number of sensor sample points along X."""
        return self.settings_view.x_sampling

    @x_sampling.setter
    def x_sampling(self, value: int):
        self.settings_view.x_sampling = value

    @property
    def y_sampling(self) -> int:
        """Number of sensor sample points along Y."""
        return self.settings_view.y_sampling

    @y_sampling.setter
    def y_sampling(self, value: int):
        self.settings_view.y_sampling = value

    @property
    def sample_size(self) -> _TY_SAMPLE_SIZE:
        """Ray sampling grid used to compute transferred parameters."""
        return self.settings_view.sample_size

    @sample_size.setter
    def sample_size(self, value: _TY_SAMPLE_SIZE):
        self.settings_view.sample_size = value

    @property
    def configuration(self) -> int:
        """Configuration index used by the tool (0 uses current configuration)."""
        return self.settings_view.configuration

    @configuration.setter
    def configuration(self, value: int):
        self.settings_view.configuration = value

    @property
    def file_format_version(self) -> Literal[2, 3]:
        """The OPTDistortion file format version."""
        return int(self.TheTool.FileFormatVersion)  # pyright: ignore[reportReturnType]

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        output_file: Path | str | None = None,
        sensor_width: _TY_SENSOR_SIZE | None = None,
        sensor_height: _TY_SENSOR_SIZE | None = None,
        skip_system_reversal: bool | None = None,
        assume_radial_symmetry: bool | None = None,
        sample_points: int | None = None,
        x_sampling: int | None = None,
        y_sampling: int | None = None,
        sample_size: _TY_SAMPLE_SIZE | None = None,
        configuration: int | None = None,
        **_,
    ) -> ExportToSpeosLensSystemOutput:
        r"""Execute Export to Speos Lens System with the specified settings.

        Parameters
        ----------
        name : str
            Name to assign to the resulting output object.

            Default: None

        show_progress : bool
            Whether to display a progress bar during execution.

            Default: False

        output_file : pathlib.Path | str
            Output .OPTDistortion file path. If set to "default", the current lens file name/path is used
            with an .OPTDistortion extension.

            Default: None, such that the current value of this setting is used.

        sensor_width : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor width. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, such that the current value of this setting is used.

        sensor_height : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor height. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, such that the current value of this setting is used.

        skip_system_reversal : bool
            If True, skip automatic system reversal before export.

            Default: None, such that the current value of this setting is used.

        assume_radial_symmetry : bool
            If True, use radial sensor sampling for axially symmetric systems.

            Default: None, such that the current value of this setting is used.

        sample_points : int
            Number of radial sample points (R Sensor Sampling).

            Default: None, such that the current value of this setting is used.

        x_sampling : int
            Number of sample points along X at the sensor.

            Default: None, such that the current value of this setting is used.

        y_sampling : int
            Number of sample points along Y at the sensor.

            Default: None, such that the current value of this setting is used.

        sample_size : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384"}
            Ray sampling grid used to compute transferred parameters.

            Default: None, such that the current value of this setting is used.

        configuration : int
            Configuration index used by the tool. ``0`` selects current configuration.

            Default: None, such that the current value of this setting is used.

        Returns
        -------
        out : :class:`.ExportToSpeosLensSystemOutput`
            Output object containing execution metadata and file helpers.
        """
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                output_file=output_file,
                sensor_width=sensor_width,
                sensor_height=sensor_height,
                skip_system_reversal=skip_system_reversal,
                assume_radial_symmetry=assume_radial_symmetry,
                sample_points=sample_points,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                sample_size=sample_size,
                configuration=configuration,
            ),
        )

        settings_cache = self.get_last_settings()
        out_file: Path = settings_cache["output_file"]
        if out_file.is_file():
            logger.info("Successfully exported to Speos Lens System file: '%s'", out_file)
        else:
            raise RuntimeError(f"Export to Speos Lens System failed. Expected output file not generated: '{out_file}'")

        meta = ExportToSpeosLensSystemExecMetadata(
            **base_meta.asdict(),
            output_file=settings_cache["output_file"],
            output_file_size=Quantity(out_file.stat().st_size, "byte"),
            sensor_width=settings_cache["sensor_width"],
            sensor_height=settings_cache["sensor_height"],
            configuration=settings_cache["configuration"],
            file_format_version=self.file_format_version,
        )

        return ExportToSpeosLensSystemOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        sensor_width: _TY_SENSOR_SIZE | None = None,
        sensor_height: _TY_SENSOR_SIZE | None = None,
        skip_system_reversal: bool | None = None,
        assume_radial_symmetry: bool | None = None,
        sample_points: int | None = None,
        x_sampling: int | None = None,
        y_sampling: int | None = None,
        sample_size: _TY_SAMPLE_SIZE | None = None,
        configuration: int | None = None,
        **_,
    ) -> SettingsView:
        r"""Specify / retrieve values for the Export to Speos Lens System settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        output_file : pathlib.Path | str
            Output .OPTDistortion file path. If set to "default", the current lens file name/path is used
            with an .OPTDistortion extension.

            Default: None, meaning this setting will not be updated.

        sensor_width : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor width. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, meaning this setting will not be updated.

        sensor_height : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor height. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, meaning this setting will not be updated.

        skip_system_reversal : bool
            If True, skip automatic system reversal before export.

            Default: None, meaning this setting will not be updated.

        assume_radial_symmetry : bool
            If True, use radial sensor sampling for axially symmetric systems.

            Default: None, meaning this setting will not be updated.

        sample_points : int
            Number of radial sample points (R Sensor Sampling).

            Default: None, meaning this setting will not be updated.

        x_sampling : int
            Number of sample points along X at the sensor.

            Default: None, meaning this setting will not be updated.

        y_sampling : int
            Number of sample points along Y at the sensor.

            Default: None, meaning this setting will not be updated.

        sample_size : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384"}
            Ray sampling grid used to compute transferred parameters.

            Default: None, meaning this setting will not be updated.

        configuration : int
            Configuration index used by the tool. ``0`` selects current configuration.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                sensor_width=sensor_width,
                sensor_height=sensor_height,
                skip_system_reversal=skip_system_reversal,
                assume_radial_symmetry=assume_radial_symmetry,
                sample_points=sample_points,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                sample_size=sample_size,
                configuration=configuration,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        output_file: Path | str | None = None,
        sensor_width: _TY_SENSOR_SIZE | None = None,
        sensor_height: _TY_SENSOR_SIZE | None = None,
        skip_system_reversal: bool | None = None,
        assume_radial_symmetry: bool | None = None,
        sample_points: int | None = None,
        x_sampling: int | None = None,
        y_sampling: int | None = None,
        sample_size: _TY_SAMPLE_SIZE | None = None,
        configuration: int | None = None,
        **_,
    ) -> Generator[SettingsView, None, None]:
        r"""Use temporary Export to Speos Lens System settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.temp_settings`.

        output_file : pathlib.Path | str
            Output .OPTDistortion file path. If set to "default", the current lens file name/path is used
            with an .OPTDistortion extension.

            Default: None, meaning this setting will not be updated.

        sensor_width : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor width. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, meaning this setting will not be updated.

        sensor_height : :class:`pint.Quantity` | float | int | str | "auto"
            Sensor height. If set to "auto", the value is computed as :math:`\sqrt{2} \times \text{semi\_diam\_image}`.

            Default: None, meaning this setting will not be updated.

        skip_system_reversal : bool
            If True, skip automatic system reversal before export.

            Default: None, meaning this setting will not be updated.

        assume_radial_symmetry : bool
            If True, use radial sensor sampling for axially symmetric systems.

            Default: None, meaning this setting will not be updated.

        sample_points : int
            Number of radial sample points (R Sensor Sampling).

            Default: None, meaning this setting will not be updated.

        x_sampling : int
            Number of sample points along X at the sensor.

            Default: None, meaning this setting will not be updated.

        y_sampling : int
            Number of sample points along Y at the sensor.

            Default: None, meaning this setting will not be updated.

        sample_size : {"32x32", "64x64", "128x128", "256x256", "512x512", "1024x1024", "2048x2048",
        "4096x4096", "8192x8192", "16384x16384"}
            Ray sampling grid used to compute transferred parameters.

            Default: None, meaning this setting will not be updated.

        configuration : int
            Configuration index used by the tool. ``0`` selects current configuration.

            Default: None, meaning this setting will not be updated.

        Yields
        ------
        :class:`.SettingsView`
            A view object of the underlying settings.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                output_file=output_file,
                sensor_width=sensor_width,
                sensor_height=sensor_height,
                skip_system_reversal=skip_system_reversal,
                assume_radial_symmetry=assume_radial_symmetry,
                sample_points=sample_points,
                x_sampling=x_sampling,
                y_sampling=y_sampling,
                sample_size=sample_size,
                configuration=configuration,
            ),
        ) as settings_view:
            yield settings_view
