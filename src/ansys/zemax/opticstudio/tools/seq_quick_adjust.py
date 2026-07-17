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

"""Sequential mode quick adjust optimization tool related classes."""

from contextlib import contextmanager
import logging
from typing import Iterable, Literal

from .._setting_info import _SettingInfo, _SurfaceSettingInfo
from ..enums.tools import ToolType
from ..parameter.radius import SeqRadiusOfCurvParameter
from ..parameter.thickness import ThicknessParameter
from ..results.outputs.tools.seq_quick_adjust import (
    SeqQuickAdjustExecMetadata,
    SeqQuickAdjustOutput,
)
from ..surfaces import Surface
from ..task import SettingsView, Task
from ..utilities.misc import filter_none_to_dict
from ..utilities.refs import get_owning_opsys
from .tool import Tool

logger = logging.getLogger(__name__)

_TY_CRITERION_TYPE = Literal["spot", "xspot", "yspot", "angular", "xangular", "yangular"]


def _validate_criterion(value, *_):
    if isinstance(value, str):
        match value.casefold():
            case "spot":
                return "SpotSizeRadial"
            case "xspot":
                return "SpotSizeXOnly"
            case "yspot":
                return "SpotSizeYOnly"
            case "angular":
                return "AngularRadial"
            case "xangular":
                return "AngularXOnly"
            case "yangular":
                return "AngularYOnly"

    raise ValueError(f"Expected criterion to be one of: {_TY_CRITERION_TYPE.__args__}")


def _convert_criterion(value, *_):
    match value:
        case "SpotSizeRadial":
            return "spot"
        case "SpotSizeXOnly":
            return "xspot"
        case "SpotSizeYOnly":
            return "yspot"
        case "AngularRadial":
            return "angular"
        case "AngularXOnly":
            return "xangular"
        case "AngularYOnly":
            return "yangular"


def _validate_parameter(value, opsys, sview: SettingsView):
    if isinstance(value, str):
        for surf in opsys:
            for param in surf.iter_params():
                if param.name == value:
                    value = param
                    break

    if not isinstance(value, (SeqRadiusOfCurvParameter, ThicknessParameter)):
        raise TypeError(f"Expected parameter to be a SeqRadiusOfCurvParameter or ThicknessParameter, got {type(value)}")

    if get_owning_opsys(value) is not opsys:
        raise ValueError("The parameter is associated with a different optical system than the task!")

    sview.AdjustSurface = value.owner.number
    return "Radius" if isinstance(value, SeqRadiusOfCurvParameter) else "Thickness"


def _convert_parameter(value, opsys, sview: SettingsView):
    match value:
        case "Radius":
            return opsys[sview.AdjustSurface].radius
        case "Thickness":
            return opsys[sview.AdjustSurface].thickness


class SeqQuickAdjustTool(Tool):
    """A sequential quick adjust optimizer tool."""

    _setting_metadata = {
        "parameter": _SettingInfo("SurfaceParameter", validator=_validate_parameter, converter=_convert_parameter),
        "criterion": _SettingInfo("Criterion", validator=_validate_criterion, converter=_convert_criterion),
        "evaluation_surface": _SettingInfo(
            "EvaluateSurface",
            validator=lambda surf, opsys, *_: _SurfaceSettingInfo._validate_surf(surf, opsys, *_).number,
            converter=_SurfaceSettingInfo._convert_surf,
        ),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Construct the tool."""
        super().__init__(ToolType.QuickAdjust, opsys)

    @property
    def parameter(self) -> SeqRadiusOfCurvParameter | ThicknessParameter:
        """The parameter to be adjusted."""
        return self.settings_view.parameter

    @parameter.setter
    def parameter(self, value: SeqRadiusOfCurvParameter | ThicknessParameter):
        self.settings_view.parameter = value

    @property
    def criterion(self) -> _TY_CRITERION_TYPE:
        """The optimization criterion.

        Options are:

        - "spot": Spot size radial (default)
        - "xspot": Spot size X only
        - "yspot": Spot size Y only
        - "angular": Angular size radial
        - "xangular": Angular size X only
        - "yangular": Angular size Y only
        """
        return self.settings_view.criterion

    @criterion.setter
    def criterion(self, value: _TY_CRITERION_TYPE):
        self.settings_view.criterion = value

    @property
    def evaluation_surface(self) -> Surface:
        """The evaluation surface for the quick adjust calculation."""
        return self.settings_view.evaluation_surface

    @evaluation_surface.setter
    def evaluation_surface(self, value: Surface | int | str):
        self.settings_view.evaluation_surface = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        parameter: SeqRadiusOfCurvParameter | ThicknessParameter | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        evaluation_surface: Surface | int | str | None = None,
        **_,
    ) -> SeqQuickAdjustOutput:
        """Execute the Quick Adjust with the specified settings.

        Parameters
        ----------
        show_progress : bool
            Whether to display a progress bar of the progress.

            Default: False

        parameter : :class:`.SeqRadiusOfCurvParameter` | :class:`.ThicknessParameter`
            The parameter to be adjusted.

            Default: None, such that the current value as given by :attr:`.SeqQuickAdjustTool.parameter` is used.

        criterion : {'spot', 'xspot', 'yspot', 'angular', 'xangular', 'yangular'}
            The optimization criterion.

            Options are:
              - "spot": Spot size radial
              - "xspot": Spot size X only
              - "yspot": Spot size Y only
              - "angular": Angular size radial
              - "xangular": Angular size X only
              - "yangular": Angular size Y only

            Default: None, such that the current value as given by :attr:`.SeqQuickAdjustTool.criterion` is used.

        evaluation_surface : :class:`.Surface` | int | str
            The evaluation surface for the quick adjust calculation.

            Default: None, such that the current value as given by :attr:`.SeqQuickAdjustTool.evaluation_surface`
            is used.

        Returns
        -------
        out : :class:`.SeqQuickAdjustOutput`
            The results from the execution.
        """
        param = parameter if parameter is not None else self.parameter
        initial_pvalue = param.value if param is not None else self.parameter.value
        base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(parameter=parameter, criterion=criterion, evaluation_surface=evaluation_surface),
        )
        final_pvalue = param.value if param is not None else self.parameter.value
        if initial_pvalue != final_pvalue:
            param._mark_changed()

        logger.info(f"Quick Adjust adjusted {param.name} from {initial_pvalue:~#P} to {final_pvalue:~#P}")

        settings_cache = self.get_last_settings()
        meta = SeqQuickAdjustExecMetadata(
            **base_meta.asdict(),
            parameter=param.name,
            criterion=settings_cache["criterion"],
            initial_value=initial_pvalue,
            final_value=final_pvalue,
        )
        return SeqQuickAdjustOutput(meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        parameter: SeqRadiusOfCurvParameter | ThicknessParameter | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        evaluation_surface: Surface | int | str | None = None,
        **_,
    ) -> SettingsView:
        """Specify / retrieve values for the Quick Adjust settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.settings`.

        parameter : :class:`.SeqRadiusOfCurvParameter` | :class:`.ThicknessParameter`
            The parameter to be adjusted.

            Default: None, meaning this setting will not be updated.

        criterion : {'spot', 'xspot', 'yspot', 'angular', 'xangular', 'yangular'}, optional
            The optimization criterion.

            Options are:
              - "spot": Spot size radial
              - "xspot": Spot size X only
              - "yspot": Spot size Y only
              - "angular": Angular size radial
              - "xangular": Angular size X only
              - "yangular": Angular size Y only

            Default: None, meaning this setting will not be updated.

        evaluation_surface : :class:`.Surface` | int | str, optional
            The evaluation surface for the quick adjust calculation.

            Default: None, meaning this setting will not be updated.

        Returns
        -------
        settings : :class:`.SettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock=lock,
            **filter_none_to_dict(
                parameter=parameter,
                criterion=criterion,
                evaluation_surface=evaluation_surface,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        parameter: SeqRadiusOfCurvParameter | ThicknessParameter | None = None,
        criterion: _TY_CRITERION_TYPE | None = None,
        evaluation_surface: Surface | int | str | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str], optional
            See :meth:`.Task.temp_settings`.

        parameter : :class:`.SeqRadiusOfCurvParameter` | :class:`.ThicknessParameter`
            The parameter to be adjusted.

            Default: None, meaning this setting will not be updated.

        criterion : {'spot', 'xspot', 'yspot', 'angular', 'xangular', 'yangular'}, optional
            The optimization criterion.

            Options are:
              - "spot": Spot size radial
              - "xspot": Spot size X only
              - "yspot": Spot size Y only
              - "angular": Angular size radial
              - "xangular": Angular size X only
              - "yangular": Angular size Y only

            Default: None, meaning this setting will not be updated.

        evaluation_surface : :class:`.Surface` | int | str, optional
            The evaluation surface for the quick adjust calculation.

            Default: None, meaning this setting will not be updated.
        """
        with super().temp_settings(
            lock=lock,
            **filter_none_to_dict(
                parameter=parameter,
                criterion=criterion,
                evaluation_surface=evaluation_surface,
            ),
        ) as settings_view:
            yield settings_view
