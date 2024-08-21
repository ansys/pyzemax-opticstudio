"""MTF analysis classes."""

from contextlib import contextmanager
from typing import Iterable, Literal

from .. import Quantity
from ..enums.analyses import AnalysisType
from ..results.output import MultiSeriesOutput, SingleSeriesOutput
from ..surfaces import Surface
from ..sysdata.field import Field
from ..sysdata.wavelength import Wavelength
from ..task import ConfigSettingsView, SettingInfo
from ..utilities.settings import _generate_settings, _validate_field, _validate_surf, _validate_wave
from ..utilities.units import to_quantity
from .analysis import Analysis


def _validate_mtftype(value, *_):
    aliases = {
        "modulation": "Modulation",
        "mod": "Modulation",
        "real": "Real",
        "imaginary": "Imaginary",
        "imag": "Imaginary",
        "phase": "Phase",
        "square": "SquareWave",
    }
    value = aliases.get(value) or value
    expect = set(aliases.values())
    if value not in expect:
        raise ValueError(
            f"mtf_type must be one of: {expect}, or one of the "
            f"aliases to these: {aliases.keys()}"
        )
    return value


def _validate_sampling(value, *_):
    expect = (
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
    )
    if value not in expect:
        raise ValueError(f"sampling must be one of: {expect}")
    return value


def _validate_maxfreq(value, opsys, *_):
    if value < 0:
        raise ValueError("max_freq cannot be negative!")
    return to_quantity(value, opsys.system_data.units.mtf_units).m


def _convert_maxfreq(value, opsys, *_):
    return to_quantity(value, opsys.system_data.units.mtf_units)


class FftMtfAnalysis(Analysis):
    """A sequential mode FFT-MTF analysis."""

    _setting_metadata = {
        "surf": SettingInfo("Surface", validator=_validate_surf),
        "field": SettingInfo("Field", validator=_validate_field),
        "wave": SettingInfo("Wavelength", validator=_validate_wave),
        "mtf_type": SettingInfo("Type", validator=_validate_mtftype),
        "sampling": SettingInfo("SampleSize", validator=_validate_sampling),
        "show_diff_lim": SettingInfo("ShowDiffractionLimit"),
        "use_pol": SettingInfo("UsePolarization"),
        "max_freq": SettingInfo(
            "MaximumFrequency", validator=_validate_maxfreq, converter=_convert_maxfreq
        ),
    }

    _only_enabled_for = "seq"

    def __init__(self, opsys=None):
        """Construct the FFT-MTF analysis."""
        super().__init__(AnalysisType.FftMtf, opsys)

    @property
    def surf(self) -> Surface:
        """Surface at which MTF is evaluated."""
        return self.settings_view.surf

    @surf.setter
    def surf(self, value: Surface | int | str):
        self.settings_view.surf = value

    @property
    def field(self) -> Field:
        """Field used in the calculation."""
        return self.settings_view.field

    @field.setter
    def field(self, value: Wavelength | int | str):
        self.settings_view.field = value

    @property
    def wave(self) -> Wavelength:
        """Wavelength used in the calculation."""
        return self.settings_view.wave

    @wave.setter
    def wave(self, value: Wavelength | int | str):
        self.settings_view.wave = value

    @property
    def mtf_type(self) -> str:
        """Type of response."""
        return self.settings_view.mtf_type

    @mtf_type.setter
    def mtf_type(self, value: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]):
        self.settings_view.mtf_type = value

    @property
    def sampling(
        self,
    ) -> Literal[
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
    ]:
        """Resolution of ray grid used to sample the pupil."""
        return self.settings_view.sampling

    @sampling.setter
    def sampling(
        self,
        value: Literal[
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
        ],
    ):
        self.settings_view.sampling = value

    @property
    def show_diff_lim(self) -> bool:
        """Whether diffraction limited data will be computed."""
        return self.settings_view.show_diff_lim

    @show_diff_lim.setter
    def show_diff_lim(self, value: bool):
        self.settings_view.show_diff_lim = value

    @property
    def use_pol(self) -> bool:
        """Whether polarization is considered in the calculation."""
        return self.settings_view.use_pol

    @use_pol.setter
    def use_pol(self, value: bool):
        self.settings_view.use_pol = value

    @property
    def max_freq(self) -> Quantity:
        """The maximum frequency."""
        return self.settings_view.max_freq

    @max_freq.setter
    def max_freq(self, value: Quantity | float):
        self.settings_view.max_freq = value

    def run(
        self,
        key: str = None,
        label: str = None,
        show_progress: bool = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
        sampling: Literal[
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ) -> MultiSeriesOutput | SingleSeriesOutput:
        """Execute the FFT-MTF analysis with the specified settings.

        Any settings specified here will be reset to their values prior to this method call
        on completion. To keep setting values, use the :meth:`.FftMtfAnalysis.settings`
        method, or the corresponding properties of this class.

        Parameters
        ----------
        key : str | None
            An optional key to assign to the :class:`.Output` object generated from
            this run call. This can be used to conveniently access the results when
            storing the outputs in a :class:`.Solution` instance. If this is not
            specified, but ``label`` is, then the ``key`` will be set equal to the
            ``label``.

        label : str | None
            An optional label to assign to the :class:`.Output` object generated from
            this run call. If the output is stored in a :class:`.Solution` instance,
            then this label is grabbed when performing the automated plotting from that
            object. If this is not specified, but ``key`` is, then the ``label`` will
            be set equal to the ``key``.

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.surf` is used.

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.field` is used.

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.wave` is used.

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.mtf_type` is used.

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.sampling` is used.

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.show_diff_lim` is used.

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.use_pol` is used.

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, such that the current value as given by :attr:`.FftMtfAnalysis.max_freq` is used.

        Returns
        -------
        out : :class:`.MultiSeriesOutput` | :class:`.SingleSeriesOutput`
            An object containing the results from the analysis execution. This will be of type
            :class:`.MultiSeriesOutput` if `field` is "all" *or* if `show_diff_lim` is true,
            otherwise it will be of type :class:`.SingleSeriesOutput`.
        """
        return super().run(
            key,
            label,
            show_progress=show_progress,
            **_generate_settings(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

    def settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
        sampling: Literal[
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ) -> ConfigSettingsView:
        """Specify / retrieve values for the FFT-MTF analysis settings.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically. If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        Returns
        -------
        values : dict[str, Any]
            A dict of all the setting names and their corresponding values. Includes aliases
            as keys.
        """
        return super().settings(
            lock,
            **_generate_settings(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        )

    @contextmanager
    def temp_settings(
        self,
        lock: bool | str | Iterable[str] = False,
        surf: Surface | int | str = None,
        field: Field | int | str = None,
        wave: Wavelength | int | str = None,
        mtf_type: Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"] = None,
        sampling: Literal[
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
        ] = None,
        show_diff_lim: bool = None,
        use_pol: bool = None,
        max_freq: Quantity | float = None,
    ):
        """Use temporary settings in a context-managed scope.

        Parameters
        ----------
        lock : bool | str | Iterable[str]
            Optional flag, setting name or sequence of setting names to lock. If this is set
            to ``True``, then all the specified settings will be locked.

            Default: False

        surf : :class:`.Surface` | int | str
            Surface at which the MTF is to be evaluated. This can be a :class:`.Surface`
            instance (as grabbed from the :class:`.SeqSystem`), an integer corresponding
            to the surface number, or a string  corresponding to a surface alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        field : :class:`.Field` | int | str
            Field number to be used in the calculation. This can be a :class:`.Field`
            instance, an integer corresponding to the field number, or a string corresponding
            to a field alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        wave : :class:`.Wave` | int | str
            Wavelength number to be used in the calculation. This can be a :class:`.Wavelength`
            instance, an integer corresponding to the wave number, or a string corresponding
            to a wavelength alias / name.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        mtf_type : Literal["Modulation", "Real", "Imaginary", "Phase", "SquareWave"]
            Type of response, can be any of: "Modulation", "Real", "Imaginary", "Phase", "SquareWave".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        sampling : str
            Size of the ray grid used to sample the pupil. Can be any of: "32x32", "64x64", "128x128",
            "256x256", "512x512", "1024x1024", "2048x2048", "4096x4096", "8192x8192", "16384x16384".

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        show_diff_lim : bool
            Whether to also compute the diffraction-limited MTF data.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        use_pol : bool
            Whether to enable polarization considerations in the calculations.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).

        max_freq : :class:`pint.Quantity` | float
            The maximum frequency. If not given then this will be determined automatically.  If a value is given
            then it will automatically get converted to the :attr:`.SystemUnits.mtf_units` of the associated
            optical system.

            Default: None, meaning this setting will not updated (unless it is modified
            via an entry in the `cfg_file`).
        """
        with super().temp_settings(
            lock,
            **_generate_settings(
                surf=surf,
                field=field,
                wave=wave,
                mtf_type=mtf_type,
                sampling=sampling,
                show_diff_lim=show_diff_lim,
                use_pol=use_pol,
                max_freq=max_freq,
            ),
        ):
            yield
