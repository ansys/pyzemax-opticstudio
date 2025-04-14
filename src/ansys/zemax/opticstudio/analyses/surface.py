"""Surface analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

import numpy as np

from .._setting_info import (
    _SURF_SETTING_INFO,
    _SettingInfo,
)
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.surface import SurfacePhaseExecMetadata, SurfacePhaseOutput
from ..surfaces import Surface
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis


_TY_SAMPLING = Literal[
    "33x33",
    "65x65",
    "129x129",
    "257x257",
    "513x513",
    "1025x1025",
    "2049x2049",
    "4097x4097",
    "8193x8193",
    "16385x16385",
]

def _validate_sampling(value, *_):
    if value not in _TY_SAMPLING.__args__:
        raise ValueError(f"Expected sampling to be one of: {_TY_SAMPLING.__args__}")
    return f"S_{value}"


def _convert_sampling(value, *_):
    return value.removeprefix("S_")


class SurfacePhaseAnalysis(Analysis):
    """A sequential mode surface phase map analysis."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "sampling": _SettingInfo(
            "Sampling", validator=_validate_sampling, converter=_convert_sampling
        ),
        "remove_piston": _SettingInfo("RemovePiston"),
        "remove_tilt_x": _SettingInfo("RemoveTiltX"),
        "remove_tilt_y": _SettingInfo("RemoveTiltY"),
        "remove_power": _SettingInfo("RemovePower"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Construct the Surface Phase analysis."""
        super().__init__(AnalysisType.SurfacePhase, opsys)

    @property
    def surf(self) -> Surface:
        """Surface at which the wavefront is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def sampling(self) -> _TY_SAMPLING:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(self, value: _TY_SAMPLING):
        self.settings_view.sampling = value

    @property
    def remove_piston(self) -> bool:
        """Whether to remove piston from the data."""
        return self.settings_view.remove_piston

    @remove_piston.setter
    def remove_piston(self, value: bool):
        self.settings_view.remove_piston = value

    @property
    def remove_tilt_x(self) -> bool:
        """Whether to remove tilt x from the data."""
        return self.settings_view.remove_tilt_x

    @remove_tilt_x.setter
    def remove_tilt_x(self, value: bool):
        self.settings_view.remove_tilt_x = value

    @property
    def remove_tilt_y(self) -> bool:
        """Whether to remove tilt x from the data."""
        return self.settings_view.remove_tilt_y

    @remove_tilt_y.setter
    def remove_tilt_y(self, value: bool):
        self.settings_view.remove_tilt_y = value

    @property
    def remove_power(self) -> bool:
        """Whether to remove power from the data."""
        return self.settings_view.remove_power

    @remove_power.setter
    def remove_power(self, value: bool):
        self.settings_view.remove_power = value

    @Task._wraps_run
    def run(
        self,
        name: str = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,

    ):        
        """TODO: Add SurfacePhaseOutput and SurfacePhaseExecMetaData"""

        settings_cache = {
            "surf": None,
            "remove_piston": None,
            "remove_tilt_x": None,
            "remove_tilt_y": None,
            "remove_power": None,
        }

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            settings_cache=settings_cache,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )

        surf: Surface = settings_cache["surf"]

        meta = SurfacePhaseExecMetadata(
            **base_meta.asdict(),
            surf_info=surf.get_basic_info(),
            remove_piston=settings_cache["remove_piston"],
            remove_tilt_x=settings_cache["remove_tilt_x"],
            remove_tilt_y=settings_cache["remove_tilt_y"],
            remove_power=settings_cache["remove_power"],
        )

        return SurfacePhaseOutput(TheResults, meta, name=name)

        
    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ) -> ConfigSettingsView:
        return super().settings(
            lock,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        )
    
    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        sampling: _TY_SAMPLING = None,
        remove_piston: bool = None,
        remove_tilt_x: bool = None,
        remove_tilt_y: bool = None,
        remove_power: bool = None,
    ):
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                surf=surf,
                sampling=sampling,
                remove_piston=remove_piston,
                remove_tilt_x=remove_tilt_x,
                remove_tilt_y=remove_tilt_y,
                remove_power=remove_power,
            ),
        ):
            yield
