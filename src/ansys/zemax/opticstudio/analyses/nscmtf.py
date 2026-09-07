# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""NSC MTF analysis classes."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, cast

from .._setting_info import _NscDetectorSettingInfo, _SettingInfo
from ..enums.analyses import AnalysisType
from ..nsc_objects import NscObject
from ..results.outputs.analyses.mtf import NscGeometricMtfExecMetadata, NscGeometricMtfOutput
from ..task import ConfigSettingsView, Task
from ..utilities._type_aliases import ConvertableToRealScalarQuantityTy, RealQuantityTy
from ..utilities.misc import filter_none_to_dict, has_path
from .analysis import Analysis
from .mtf import _convert_maxfreq, _validate_maxfreq


def _validate_zrd_file(value, opsys, *_):
    if value is None:
        return ""

    if isinstance(value, str) and value.casefold() == "default":
        value = opsys.filepath

    filepath = Path(value).with_suffix(".ZRD")
    if not filepath.is_absolute():
        filepath = opsys.filepath.parent / filepath
    filepath = filepath.resolve()
    if not filepath.is_file():
        raise FileNotFoundError(f"The file '{filepath}' could not be found.")

    return str(filepath)


def _convert_zrd_file(value, opsys, *_):
    if not value:
        return None

    value = Path(value)
    if not has_path(value):
        value = opsys.filepath.parent / value
    return value.with_suffix(".ZRD").resolve()


class NscGeometricMtfAnalysis(Analysis[NscGeometricMtfOutput]):
    """A non-sequential mode Geometric MTF analysis."""

    _setting_metadata = {
        "detector": _NscDetectorSettingInfo("Detector"),
        "zrd_file": _SettingInfo(
            "RayDatabaseFilename",
            validator=_validate_zrd_file,
            converter=_convert_zrd_file,
        ),
        "ray_filter": _SettingInfo("Filter"),
        "max_freq": _SettingInfo("MaximumFrequency", validator=_validate_maxfreq, converter=_convert_maxfreq),
    }

    _only_enabled_for = "nsc"

    def __init__(self, opsys=None, **kwargs):
        """Construct the NSC Geometric MTF analysis."""
        super().__init__(AnalysisType.NSCGeometricMtf, opsys, **kwargs)

    @property
    def detector(self) -> NscObject:
        """Detector used in the calculation."""
        return cast(NscObject, self.settings_view.detector)

    @detector.setter
    def detector(self, value: NscObject | int | str):
        self.settings_view.detector = value

    @property
    def zrd_file(self) -> str | None:
        """ZRD ray database file used in the calculation."""
        return cast(str | None, self.settings_view.zrd_file)

    @zrd_file.setter
    def zrd_file(self, value: str | Path):
        self.settings_view.zrd_file = value

    @property
    def ray_filter(self) -> str:
        """Ray filter applied to the ray database."""
        return cast(str, self.settings_view.ray_filter)

    @ray_filter.setter
    def ray_filter(self, value: str):
        self.settings_view.ray_filter = value

    @property
    def max_freq(self) -> RealQuantityTy:
        """The maximum frequency."""
        return cast(RealQuantityTy, self.settings_view.max_freq)

    @max_freq.setter
    def max_freq(self, value: ConvertableToRealScalarQuantityTy):
        self.settings_view.max_freq = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        detector: NscObject | int | str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> NscGeometricMtfOutput:
        """Execute the NSC Geometric MTF analysis with the specified settings.

        Parameters
        ----------
        detector : :class:`NscObject` | int | str | None, optional
            Detector to use in the calculation.

            Default: None, such that the current setting is used.

        zrd_file : str | Path | None, optional
            ZRD ray database file to use.

            Default: None, such that the current setting is used.

        ray_filter : str | None, optional
            Ray filter to apply when reading the `zrd_file`.

            Default: None, such that the current setting is used.

        max_freq : ConvertableToRealScalarQuantityTy | None, optional
            Maximum frequency for the analysis.

            Default: None, such that the current setting is used.

        Returns
        -------
        out : :class:`NscGeometricMtfOutput`
            An object containing the results from the analysis execution.
        """
        from ..opsys.nsc import NscSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                detector=detector,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                max_freq=max_freq,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_detector: NscObject = settings_cache["detector"]

        opsys: NscSystem = self.opsys  # pyright: ignore[reportAssignmentType]
        detector_info = stg_detector.get_basic_info()
        meta = NscGeometricMtfExecMetadata(
            **base_meta.asdict(),
            fields={stg_detector.name: detector_info},
            waves={},
            used_pol=False,
            mtf_units=opsys.system_data.units.mtf_units,
            detector_info=detector_info,
            zrd_file=settings_cache["zrd_file"],
            ray_filter=settings_cache["ray_filter"],
        )
        return NscGeometricMtfOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: NscObject | int | str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the NSC Geometric MTF analysis settings.

        Parameters
        ----------
        detector : :class:`NscObject` | int | str | None, optional
            Detector to use in the calculation.

            Default: None, meaning this setting will not be updated.

        zrd_file : str | Path | None, optional
            ZRD ray database file to use.

            Default: None, meaning this setting will not be updated.

        ray_filter : str | None, optional
            Ray filter to apply when reading the `zrd_file`.

            Default: None, meaning this setting will not be updated.

        max_freq : ConvertableToRealScalarQuantityTy | None, optional
            Maximum frequency for the analysis.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`ConfigSettingsView`
            A view of the current settings for the NSC Geometric MTF analysis.
        """
        return cast(
            ConfigSettingsView,
            super().settings(
                lock=lock,
                **filter_none_to_dict(
                    detector=detector,
                    zrd_file=zrd_file,
                    ray_filter=ray_filter,
                    max_freq=max_freq,
                ),
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        detector: NscObject | int | str | None = None,
        zrd_file: str | Path | None = None,
        ray_filter: str | None = None,
        max_freq: ConvertableToRealScalarQuantityTy | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        detector : :class:`NscObject` | int | str | None, optional
            Detector to use in the calculation.

            Default: None, meaning this setting will not be updated.

        zrd_file : str | Path | None, optional
            ZRD ray database file to use.

            Default: None, meaning this setting will not be updated.

        ray_filter : str | None, optional
            Ray filter to apply when reading the `zrd_file`.

            Default: None, meaning this setting will not be updated.

        max_freq : ConvertableToRealScalarQuantityTy | None, optional
            Maximum frequency for the analysis.

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                detector=detector,
                zrd_file=zrd_file,
                ray_filter=ray_filter,
                max_freq=max_freq,
            ),
        ) as settings_view:
            yield settings_view
