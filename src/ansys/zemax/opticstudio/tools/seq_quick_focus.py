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

# pyright: reportReturnType=false

"""Sequential mode quick focus optimization tool related classes."""

from contextlib import contextmanager
import logging
from typing import Iterable, Literal

from .._setting_info import _SettingInfo
from ..enums.tools import ToolType
from ..results.outputs.tools.seq_quick_focus import (
    SeqQuickFocusExecMetadata,
    SeqQuickFocusOutput,
)
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_CRITERION_TYPE = Literal["spot", "xspot", "yspot", "wavefront"]


def _validate_criterion(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "spot":
                return "SpotSizeRadial"
            case "xspot":
                return "SpotSizeXOnly"
            case "yspot":
                return "SpotSizeYOnly"
            case "wavefront":
                return "RMSWavefront"

    raise ValueError(f"Expected criterion to be one of: {_TY_CRITERION_TYPE.__args__}")


def _convert_criterion(value, *_):
    match value:
        case "SpotSizeRadial":
            return "spot"
        case "SpotSizeXOnly":
            return "xspot"
        case "SpotSizeYOnly":
            return "yspot"
        case "RMSWavefront":
            return "wavefront"


class SeqQuickFocusTool(Tool):
    """A sequential quick focus optimizer tool."""

    _setting_metadata = {
        "criterion": _SettingInfo("Criterion", validator=_validate_criterion, converter=_convert_criterion),
        "use_centroid": _SettingInfo("UseCentroid"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.QuickFocus, opsys)

    @property
    def criterion(self) -> _TY_CRITERION_TYPE:
        """The optimization criterion.

        Options are:

        - "spot": Spot size radial (default)
        - "xspot": Spot size X only
        - "yspot": Spot size Y only
        - "wavefront": RMS wavefront

        """
        return self.settings_view.criterion

    @criterion.setter
    def criterion(self, value: _TY_CRITERION_TYPE):
        self.settings_view.criterion = value

    @property
    def use_centroid(self) -> bool:
        """Whether to use centroid in spot size calculation."""
        return self.settings_view.use_centroid

    @use_centroid.setter
    def use_centroid(self, value: bool):
        self.settings_view.use_centroid = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        criterion: _TY_CRITERION_TYPE | None = None,
        use_centroid: bool | None = None,
        **_,
    ) -> SeqQuickFocusOutput:
        """Execute the Quick Focus with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        criterion : {'spot', 'xspot', 'yspot', 'wavefront'}
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: None, such that the current value as given by :attr:`.SeqQuickFocus.criterion` is used.

        use_centroid : bool
            Whether to use centroid in spot size calculation.

            Default: None, such that the current value as given by :attr:`.SeqQuickFocus.use_centroid` is used.

        Returns
        -------
        out : :class:`.SeqQuickFocusOutput`
            The output object containing information about the optimization.
        """
        rear_thickness = self.opsys.last_surface.thickness
        initial_bfl = rear_thickness.value

        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(criterion=criterion, use_centroid=use_centroid),
        )

        final_bfl = rear_thickness.value
        if initial_bfl != final_bfl:
            rear_thickness._mark_changed()

        logger.info(f"Quick Focus adjusted back surface thickness from {initial_bfl:~#P} to {final_bfl:~#P}.")
        settings_cache = self.get_last_settings()
        meta = SeqQuickFocusExecMetadata(
            **base_meta.asdict(),
            criterion=settings_cache["criterion"],
            use_centroid=settings_cache["use_centroid"],
            initial_back_thickness=initial_bfl,
            final_back_thickness=final_bfl,
        )
        return SeqQuickFocusOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        criterion: _TY_CRITERION_TYPE | None = None,
        use_centroid: bool | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Quick Focus settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        criterion : {'spot', 'xspot', 'yspot', 'wavefront}, optional
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: None, meaning this setting will not be updated.

        use_centroid : bool, optional
            Whether to use centroid in spot size calculation.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(criterion=criterion, use_centroid=use_centroid),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        criterion: _TY_CRITERION_TYPE | None = None,
        use_centroid: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        criterion : {'spot', 'xspot', 'yspot', 'wavefront}, optional
            The optimization criterion.

            Options are:

            - "spot": Spot size radial (default)
            - "xspot": Spot size X only
            - "yspot": Spot size Y only
            - "wavefront": RMS wavefront

            Default: None, meaning this setting will not be updated.

        use_centroid : bool, optional
            Whether to use centroid in spot size calculation.

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(criterion=criterion, use_centroid=use_centroid),
        ) as settings_view:
            yield settings_view
