# pyright: reportReturnType=false

"""Coating RTA analysis classes."""


from .._setting_info import _SURF_SETTING_INFO, _SettingInfo, _WAVE_SETTING_INFO
from ..sysdata.wavelength import Wavelength
from ..enums.analyses import AnalysisType
from ..surfaces import Surface
from .analysis import Analysis, T_Out
from ..results.outputs.analyses.coatings import SEQRTAAngleExecMetadata, SEQReflectionVsAngleOutput
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict

def _validate_angle(value, *_):
    value = float(value)
    if value < 0 or value > 90:
        raise ValueError("angle should be in [0, 90]")
    return value


def _convert_angle(value, *_):
    return float(value)

class BaseSEQCoatingRTAAnalysis(Analysis[T_Out]):
    """Base class for coating RTA analyses."""

    _setting_metadata = {
        "surf": _SURF_SETTING_INFO,
        "wave": _WAVE_SETTING_INFO,
        "min_angle": _SettingInfo("MinAngle", validator=_validate_angle, converter=_convert_angle),
        "max_angle": _SettingInfo("MaxAngle", validator=_validate_angle, converter=_convert_angle),
    }

    _only_enabled_for = "seq"

    @property
    def surf(self) -> Surface:
        """Which surface is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def min_angle(self) -> float:
        """Minimum angle of incidence evaluated."""
        return self.settings_view.min_angle
    
    @min_angle.setter
    def min_angle(self, value: float):
        self.settings_view.min_angle = value

    @property
    def max_angle(self) -> float:
        """Maximum angle of incidence evaluated."""
        return self.settings_view.max_angle
    
    @max_angle.setter
    def max_angle(self, value: float):
        self.settings_view.max_angle = value

    @property
    def angle_range(self) -> tuple[float, float]:
        """Range of angles evaluated."""
        return self.min_angle, self.max_angle
    
    @angle_range.setter
    def angle_range(self, value: tuple[float, float]):
        min_angle, max_angle = value
        self.min_angle = min_angle
        self.max_angle = max_angle

class SEQReflectionVsAngleAnalysis(BaseSEQCoatingRTAAnalysis[SEQReflectionVsAngleOutput]):
    """Class for reflection vs angle output of coating RTA analyses."""

    def __init__(self, opsys=None, **kwargs):
        """Construct the FFT Through Focus MTF analysis."""
        super().__init__(AnalysisType.ReflectionvsAngle, opsys, **kwargs)

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        surf: Surface | int | str | None = None,
        wave: Wavelength | int | str | None = None,
        min_angle: float | None = None,
        max_angle: float | None = None,
        **_,
    ) -> SEQReflectionVsAngleOutput:
        
        from ..opsys.seq import SeqSystem

        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                surf=surf,
                wave=wave,
                min_angle=min_angle,
                max_angle=max_angle,
            ),
        )

        settings_cache = self.get_last_settings()
        stg_surf: Surface = settings_cache["surf"]
        stg_wave: Wavelength = settings_cache["wave"]
        
        opsys: SeqSystem = self.opsys # pyright: ignore[reportAssignmentType]
        meta = SEQRTAAngleExecMetadata(
            **base_meta.asdict(),
            surf_info=stg_surf,
            wave=stg_wave,
        )