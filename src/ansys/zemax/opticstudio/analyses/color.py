# pyright: reportReturnType=false

"""Color aberration type analysis classes."""

from contextlib import contextmanager
from typing import Iterable

from .._setting_info import _SettingInfo
from ..enums.analyses import AnalysisType
from ..results.outputs.analyses.color import LateralColorExecMetadata, LateralColorOutput
from ..task import ConfigSettingsView, Task
from ..utilities.misc import filter_none_to_dict
from .analysis import Analysis


class LateralColorAnalysis(Analysis[LateralColorOutput]):
    """A sequential mode lateral color analysis."""

    _setting_metadata = {
        "all_waves": _SettingInfo("AllWavelengths"),
        "use_real_rays": _SettingInfo("UseRealRays"),
        "include_airy_disk": _SettingInfo("ShowAiryDisk"),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None, **kwargs):
        """Construct the Lateral Color analysis."""
        super().__init__(AnalysisType.LateralColor, opsys, **kwargs)

    @property
    def all_waves(self) -> bool:
        """Whether to compute lateral color for all wavelengths.

        If False, then the difference between the shortest and longest wavelength rays will be used.
        """
        return self.settings_view.all_waves

    @all_waves.setter
    def all_waves(self, value: bool):
        self.settings_view.all_waves = value

    @property
    def use_real_rays(self) -> bool:
        """Whether to use real or paraxial rays."""
        return self.settings_view.use_real_rays

    @use_real_rays.setter
    def use_real_rays(self, value: bool):
        self.settings_view.use_real_rays = value

    @property
    def include_airy_disk(self) -> bool:
        """Whether to include the Airy disk radius in the results data."""
        return self.settings_view.include_airy_disk

    @include_airy_disk.setter
    def include_airy_disk(self, value: bool):
        self.settings_view.include_airy_disk = value

    @Task._wraps_run
    def run(
        self,
        name: str | None = None,
        *,
        show_progress: bool = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ) -> LateralColorOutput:
        """Execute the Lateral Color analysis with the specified settings.

        Parameters
        ----------
        all_waves : bool
            Whether to compute lateral color for all wavelengths.

            If False, then the difference between the shortest and longest wavelength rays will be used.

            Default: None, such that the current value as given by :attr:`.LateralColorAnalysis.all_waves`
            is used.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, such that the current value as given by :attr:`.LateralColorAnalysis.use_real_rays`
            is used.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: None, such that the current value as given by :attr:`.LateralColorAnalysis.include_airy_disk`
            is used.

        Returns
        -------
        out : :class:`LateralColorOutput`
            An object containing the results from the analysis execution.
        """
        TheResults, base_meta = self._base_run(
            show_progress=show_progress,
            **filter_none_to_dict(
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            ),
        )

        settings_cache = self.get_last_settings()
        all_waves = settings_cache["all_waves"]
        if settings_cache["all_waves"]:
            mode = "Polychromatic"
            waves = {wav.name: wav.getdata() for wav in self.opsys.system_data.wavelengths}
        else:
            mode = "Shortest-Longest Wavelengths Difference"
            short_wave = self.opsys.system_data.wavelengths.minimum
            long_wave = self.opsys.system_data.wavelengths.maximum
            waves = {wav.name: wav.getdata() for wav in (short_wave, long_wave)}

        meta = LateralColorExecMetadata(
            **base_meta.asdict(),
            mode=mode,
            waves=waves,
            units=(
                self.opsys.system_data.units.afocal_units
                if self.opsys.system_data.is_afocal  # pyright: ignore[reportAttributeAccessIssue]
                else self.opsys.lens_units
            ),
            included_airy=settings_cache["include_airy_disk"],
        )
        return LateralColorOutput(TheResults, meta, name=name)

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the Lateral Color analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        all_waves : bool
            Whether to compute lateral color for all wavelengths.

            If False, then the difference between the shortest and longest wavelength rays will be used.

            Default: None, meaning this setting will not updated.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, meaning this setting will not updated.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: None, meaning this setting will not updated.

        Returns
        -------
        settings : :class:`.ConfigSettingsView`
            A view object of the underlying settings.
        """
        return super().settings(
            lock,
            **filter_none_to_dict(
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        all_waves: bool | None = None,
        use_real_rays: bool | None = None,
        include_airy_disk: bool | None = None,
        **_,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            See :meth:`.Task.settings`.

        all_waves : bool
            Whether to compute lateral color for all wavelengths.

            If False, then the difference between the shortest and longest wavelength rays will be used.

            Default: None, meaning this setting will not updated.

        use_real_rays : bool
            Whether to use real or paraxial rays.

            Default: None, meaning this setting will not updated.

        include_airy_disk : bool
            Whether to include the Airy disk radius in the results data.

            Default: None, meaning this setting will not updated.
        """
        with super().temp_settings(
            lock,
            **filter_none_to_dict(
                all_waves=all_waves,
                use_real_rays=use_real_rays,
                include_airy_disk=include_airy_disk,
            ),
        ) as settings_view:
            yield settings_view
